"""Advanced, bounded repository intelligence tools (read-only unless stated)."""
from __future__ import annotations
import ast, json, os, re, subprocess, tomllib, xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from . import core

MAX_FILES = 5000
MAX_TEXT = 12000


def _root(project_root: str | None = None) -> Path:
    return core._root(project_root)

def _text(path: Path) -> str:
    return core._read_text(path)

def _git(root: Path, args: list[str], timeout: int = 8) -> tuple[int, str, str]:
    try:
        p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=timeout, check=False)
        return p.returncode, p.stdout, p.stderr
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, "", type(e).__name__

def inspect_tree(project_root: str | None = None, max_entries: int = 500) -> dict[str, Any]:
    root = _root(project_root); rows=[]
    for p in core._walk(root):
        rows.append({"path":p.relative_to(root).as_posix(),"kind":"file","bytes":p.stat().st_size})
        if len(rows)>=max(1,min(int(max_entries),2000)):
            return {"entries":rows,"count":len(rows),"truncated":True,"root":str(root)}
    return {"entries":rows,"count":len(rows),"truncated":False,"root":str(root)}

def read_project_files(paths: list[str], project_root: str | None = None) -> dict[str, Any]:
    if not isinstance(paths,list) or not paths: raise ValueError("paths must be a non-empty list.")
    if len(paths)>20: raise ValueError("At most 20 files may be read per call.")
    root=_root(project_root); out=[]; total=0
    for rel in paths:
        p=core._resolve_file(root,str(rel)); content=_text(p); remaining=max(0,50000-total)
        clipped=content[:remaining]; total+=len(clipped)
        out.append({"path":p.relative_to(root).as_posix(),"content":core.redact(clipped),"truncated":len(clipped)<len(content)})
        if total>=50000: break
    return {"files":out,"bytes_returned":total,"limit_bytes":50000}

def inspect_test_inventory(project_root: str | None = None) -> dict[str, Any]:
    root=_root(project_root); found=[]
    pats=("test_*.py","*_test.py","*.test.js","*.test.jsx","*.test.ts","*.test.tsx","*.spec.js","*.spec.ts","*_test.go","*Tests.java","*Test.java")
    for p in core._walk(root):
        n=p.name
        if (n.startswith("test_") and p.suffix==".py") or any(p.match(x) for x in pats) or "tests" in p.parts or "__tests__" in p.parts:
            found.append({"path":p.relative_to(root).as_posix(),"bytes":p.stat().st_size})
    return {"test_files":found[:1000],"count":len(found),"truncated":len(found)>1000,"note":"File-name and directory heuristics; this does not prove tests are discovered or executed."}

def inspect_coverage_report(path: str = "coverage.xml", project_root: str | None = None) -> dict[str, Any]:
    root=_root(project_root); p=core._resolve_file(root,path)
    try: doc=ET.parse(p).getroot()
    except ET.ParseError as e: return {"parsed":False,"error":str(e)[:300]}
    files=[]
    for node in doc.findall(".//class"):
        files.append({"filename":node.attrib.get("filename"),"line_rate":node.attrib.get("line-rate"),"branch_rate":node.attrib.get("branch-rate")})
    rate=doc.attrib.get("line-rate")
    return {"parsed":True,"line_rate":rate,"branch_rate":doc.attrib.get("branch-rate"),"files":files[:500],"file_count":len(files),"source":"local coverage XML; no tests were run"}

def inspect_api_surface(project_root: str | None = None, max_routes: int = 300) -> dict[str, Any]:
    root=_root(project_root); routes=[]
    patterns=[(r"@(?:app|router|api)\.(get|post|put|patch|delete|options|head)\s*\(\s*['\"]([^'\"]+)","python-decorator"),
              (r"\b(?:app|router)\.(get|post|put|patch|delete|options)\s*\(\s*['\"]([^'\"]+)","js-route"),
              (r"\b(method|methods)\s*[:=]\s*['\"]?(GET|POST|PUT|PATCH|DELETE)['\"]?[^\n]{0,120}?\bpath\s*[:=]\s*['\"]([^'\"]+)","config-route")]
    for p in core._walk(root):
        if p.suffix.lower() not in {".py",".js",".jsx",".ts",".tsx",".mjs",".cjs"}: continue
        try: lines=_text(p).splitlines()
        except (OSError,ValueError): continue
        for i,line in enumerate(lines,1):
            for pat,kind in patterns[:2]:
                m=re.search(pat,line,re.I)
                if m:
                    groups=m.groups(); method,path=(groups[0].upper(),groups[1])
                    routes.append({"method":method,"path":path,"file":p.relative_to(root).as_posix(),"line":i,"detection":kind})
                    if len(routes)>=max(1,min(int(max_routes),1000)): return {"routes":routes,"count":len(routes),"truncated":True,"note":"Heuristic route extraction; verify framework semantics and dynamically registered routes."}
    return {"routes":routes,"count":len(routes),"truncated":False,"note":"Heuristic route extraction; verify framework semantics and dynamically registered routes."}

def inspect_config_surface(project_root: str | None = None) -> dict[str, Any]:
    root=_root(project_root); rows=[]; names={".env.example",".env.sample",".env.template","config.toml","settings.toml","appsettings.json","pyproject.toml","package.json","docker-compose.yml","docker-compose.yaml"}
    for p in core._walk(root):
        if p.name in names or p.suffix.lower() in {".ini",".toml"} and ("config" in p.name or "settings" in p.name):
            try: txt=_text(p)
            except (OSError,ValueError): continue
            keys=[]
            for i,line in enumerate(txt.splitlines(),1):
                m=re.match(r"\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*[:=]",line)
                if m: keys.append({"key":m.group(1),"line":i})
            rows.append({"path":p.relative_to(root).as_posix(),"keys":keys[:300],"key_count":len(keys)})
    return {"config_files":rows,"count":len(rows),"values_returned":False,"note":"Only key names and line numbers are returned; values are intentionally omitted."}

def inspect_docker_security(project_root: str | None = None) -> dict[str, Any]:
    root=_root(project_root); names={"Dockerfile","docker-compose.yml","docker-compose.yaml","compose.yml","compose.yaml"}; findings=[]; scanned=[]
    rules=[(r"\bUSER\s+root\b|\bUSER\s+0\b","high","Container explicitly runs as root"),(r"\bprivileged\s*:\s*true","high","Privileged container enabled"),(r"\bnetwork_mode\s*:\s*host","medium","Host networking enabled"),(r"\bADD\s+https?://","medium","Remote URL used with ADD"),(r"\bFROM\s+[^\s:]+\s*$","low","Base image is not pinned by tag or digest"),(r"\b--no-check-certificate\b|\bStrictHostKeyChecking=no\b","high","TLS/SSH host verification disabled"),(r"\blatest\b","low","Mutable latest image tag used")]
    for p in core._walk(root):
        if p.name not in names: continue
        scanned.append(p.relative_to(root).as_posix())
        try: lines=_text(p).splitlines()
        except (OSError,ValueError): continue
        for i,line in enumerate(lines,1):
            for pat,sev,title in rules:
                if re.search(pat,line,re.I): findings.append({"severity":sev,"title":title,"file":p.relative_to(root).as_posix(),"line":i,"evidence":core.redact(line.strip()[:180])})
    return {"files_scanned":scanned,"findings":findings[:300],"count":len(findings),"note":"Static heuristics only; confirm effective container configuration."}

def inspect_package_scripts(project_root: str | None = None) -> dict[str, Any]:
    root=_root(project_root); rows=[]
    for p in core._walk(root):
        if p.name=="package.json":
            try: obj=json.loads(_text(p))
            except (ValueError,OSError): continue
            rows.append({"path":p.relative_to(root).as_posix(),"scripts":obj.get("scripts",{}),"package_manager":obj.get("packageManager"),"engines":obj.get("engines",{})})
    return {"packages":rows,"count":len(rows)}

def inspect_todo_debt(project_root: str | None = None, max_items: int = 300) -> dict[str, Any]:
    root=_root(project_root); items=[]; pat=re.compile(r"\b(TODO|FIXME|XXX|HACK|BUG)\b\s*[:\-]?\s*(.*)",re.I)
    for p in core._walk(root):
        if p.suffix.lower() not in core.EXTENSIONS: continue
        try: lines=_text(p).splitlines()
        except (OSError,ValueError): continue
        for i,line in enumerate(lines,1):
            m=pat.search(line)
            if m:
                items.append({"tag":m.group(1).upper(),"note":core.redact(m.group(2).strip()[:220]),"file":p.relative_to(root).as_posix(),"line":i})
                if len(items)>=max(1,min(int(max_items),1000)): return {"items":items,"count":len(items),"truncated":True}
    return {"items":items,"count":len(items),"truncated":False}

def inspect_change_impact(paths: list[str] | None = None, project_root: str | None = None, max_references: int = 200) -> dict[str, Any]:
    root=_root(project_root)
    if not paths:
        rc,out,err=_git(root,["diff","--name-only","HEAD"])
        if rc: return {"available":False,"error":err[:200]}
        paths=[x for x in out.splitlines() if x]
    paths=[str(x) for x in paths[:30]]; results=[]
    for target in paths:
        name=Path(target).stem
        if not name: continue
        refs=[]
        for p in core._walk(root):
            if p.suffix.lower() not in core.EXTENSIONS or p.as_posix().endswith(target): continue
            try: lines=_text(p).splitlines()
            except (OSError,ValueError): continue
            for i,line in enumerate(lines,1):
                if re.search(r"(?<![\w])"+re.escape(name)+r"(?![\w])",line):
                    refs.append({"file":p.relative_to(root).as_posix(),"line":i,"text":core.redact(line.strip()[:180])})
                    if len(refs)>=max(1,min(int(max_references),500)): break
            if len(refs)>=max_references: break
        results.append({"changed_path":target,"basename_reference_count":len(refs),"references":refs,"warning":"Name-based references are approximate and may include false positives or miss dynamic links."})
    return {"targets":results,"count":len(results)}

def inspect_file_history(path: str, project_root: str | None = None, limit: int = 20) -> dict[str, Any]:
    root=_root(project_root); rc,out,err=_git(root,["log",f"-{max(1,min(int(limit),100))}","--date=short","--format=%h%x09%ad%x09%an%x09%s","--",path])
    if rc: return {"available":False,"error":core.redact(err[:300])}
    commits=[]
    for line in out.splitlines():
        x=line.split("\t",3)
        if len(x)==4: commits.append({"hash":x[0],"date":x[1],"author":core.redact(x[2]),"subject":core.redact(x[3])})
    return {"available":True,"path":path,"commits":commits,"count":len(commits),"read_only":True}

def inspect_dependency_risk(project_root: str | None = None) -> dict[str, Any]:
    root=_root(project_root); rows=[]
    for p in core._walk(root):
        if p.name not in {"requirements.txt","pyproject.toml","package.json","Cargo.toml","go.mod"}: continue
        try:
            txt=_text(p); deps=[]
            if p.name=="requirements.txt": deps=[x.strip() for x in txt.splitlines() if x.strip() and not x.lstrip().startswith(("#","-"))]
            elif p.name=="package.json":
                obj=json.loads(txt); deps=[f"{k}@{v}" for group in ("dependencies","devDependencies","optionalDependencies") for k,v in obj.get(group,{}).items()]
            elif p.name=="pyproject.toml":
                obj=tomllib.loads(txt); deps=list(obj.get("project",{}).get("dependencies",[]))
            elif p.name=="Cargo.toml":
                obj=tomllib.loads(txt); deps=[f"{k}={v}" for group in ("dependencies","dev-dependencies","build-dependencies") for k,v in obj.get(group,{}).items()]
            else: deps=[x.strip() for x in txt.splitlines() if x.strip() and not x.strip().startswith("//") and (x.strip().startswith("require ") or x.strip().startswith("\t"))]
            flags=[]
            for d in deps:
                if re.search(r"\*|latest|>=\s*0(?:\.0)?(?:\.0)?(?:\s|$)",d,re.I): flags.append({"dependency":d[:180],"risk":"unbounded-or-wide-range"})
                elif re.search(r"(==|=|~|\^|\s)\d",d): continue
                else: flags.append({"dependency":d[:180],"risk":"version-constraint-not-obvious"})
            rows.append({"manifest":p.relative_to(root).as_posix(),"dependency_count":len(deps),"potential_risks":flags[:200]})
        except (ValueError,KeyError,TypeError,OSError): rows.append({"manifest":p.relative_to(root).as_posix(),"parsed":False})
    return {"manifests":rows,"count":len(rows),"network_accessed":False,"note":"This is a pinning/constraint hygiene check, not a CVE or malware scan."}

def inspect_docs_links(project_root: str | None = None, max_broken: int = 200) -> dict[str, Any]:
    root=_root(project_root); docs=[p for p in core._walk(root) if p.suffix.lower() in {".md",".mdx"}]; broken=[]; checked=0
    pat=re.compile(r"\[[^\]]*\]\(([^)]+)\)|(?:href|src)=[\"']([^\"']+)")
    for p in docs:
        try: lines=_text(p).splitlines()
        except (OSError,ValueError): continue
        for i,line in enumerate(lines,1):
            for m in pat.finditer(line):
                url=m.group(1) or m.group(2)
                if not url or url.startswith(("http://","https://","mailto:","#","data:")): continue
                target=(p.parent/url.split("#",1)[0]).resolve()
                checked+=1
                if not target.is_relative_to(root) or not target.exists():
                    broken.append({"file":p.relative_to(root).as_posix(),"line":i,"target":url[:240]})
                    if len(broken)>=max(1,min(int(max_broken),500)): return {"markdown_files":len(docs),"local_links_checked":checked,"broken_links":broken,"truncated":True}
    return {"markdown_files":len(docs),"local_links_checked":checked,"broken_links":broken,"count":len(broken),"truncated":False}

def inspect_duplicate_blocks(project_root: str | None = None, min_lines: int = 6, max_findings: int = 100) -> dict[str, Any]:
    root=_root(project_root); index=defaultdict(list); size=max(3,min(int(min_lines),20))
    for p in core._walk(root):
        if p.suffix.lower() not in core.EXTENSIONS: continue
        try: lines=_text(p).splitlines()
        except (OSError,ValueError): continue
        clean=[re.sub(r"\s+"," ",x.strip()) for x in lines]
        for i in range(max(0,len(clean)-size+1)):
            block=clean[i:i+size]
            if sum(bool(x) for x in block)<size-1: continue
            digest=hash(tuple(block)); index[digest].append({"file":p.relative_to(root).as_posix(),"start_line":i+1,"sample":"\n".join(block)[:180]})
    groups=[v for v in index.values() if len(v)>1]
    groups=groups[:max(1,min(int(max_findings),300))]
    return {"duplicate_candidates":groups,"count":len(groups),"min_lines":size,"note":"Exact normalized line-window matches; generated code and semantically equivalent duplication may be missed."}

def inspect_python_import_graph(project_root: str | None = None) -> dict[str, Any]:
    root=_root(project_root); modules={}; edges=[]
    for p in core._walk(root):
        if p.suffix not in {".py",".pyi"}: continue
        rel=p.relative_to(root).with_suffix(""); mod=".".join(rel.parts)
        try: tree=ast.parse(_text(p))
        except (SyntaxError,OSError,ValueError): continue
        imports=[]
        for n in ast.walk(tree):
            if isinstance(n,ast.Import): imports.extend(a.name for a in n.names)
            elif isinstance(n,ast.ImportFrom): imports.append(("."*n.level)+(n.module or ""))
        modules[mod]=imports
        for imp in imports: edges.append({"from":mod,"to":imp})
    return {"modules":len(modules),"edges":edges[:3000],"edge_count":len(edges),"note":"Static import declarations only; runtime/dynamic imports are not included."}

def inspect_error_handling(project_root: str | None = None, max_findings: int = 200) -> dict[str, Any]:
    root=_root(project_root); findings=[]
    rules=[(r"except\s*:\s*$","high","Bare Python exception handler"),(r"except\s+Exception\s*:\s*$","medium","Broad Python exception handler"),(r"catch\s*\([^)]*\)\s*\{\s*\}","high","Empty catch block"),(r"catch\s*\([^)]*\)\s*\{[^}]*\breturn\b[^}]*\}","medium","Catch block may suppress an error")]
    for p in core._walk(root):
        if p.suffix.lower() not in core.EXTENSIONS: continue
        try: lines=_text(p).splitlines()
        except (OSError,ValueError): continue
        for i,line in enumerate(lines,1):
            for pat,sev,title in rules:
                if re.search(pat,line): findings.append({"severity":sev,"title":title,"file":p.relative_to(root).as_posix(),"line":i,"evidence":core.redact(line.strip()[:180])})
                if len(findings)>=max(1,min(int(max_findings),500)): return {"findings":findings,"count":len(findings),"truncated":True}
    return {"findings":findings,"count":len(findings),"truncated":False,"note":"Lexical heuristics; inspect surrounding control flow before changing code."}

def inspect_json_toml(project_root: str | None = None) -> dict[str, Any]:
    root=_root(project_root); results=[]
    for p in core._walk(root):
        if p.suffix.lower() not in {".json",".toml"}: continue
        try:
            raw=_text(p)
            if p.suffix.lower()==".json": json.loads(raw)
            else: tomllib.loads(raw)
            results.append({"path":p.relative_to(root).as_posix(),"valid":True})
        except (ValueError,tomllib.TOMLDecodeError) as e: results.append({"path":p.relative_to(root).as_posix(),"valid":False,"error":str(e)[:300]})
    return {"files":results[:1000],"count":len(results),"invalid_count":sum(not x["valid"] for x in results)}

ADVANCED_FUNCTIONS={
 "inspect_tree":inspect_tree,"read_project_files":read_project_files,"inspect_test_inventory":inspect_test_inventory,
 "inspect_coverage_report":inspect_coverage_report,"inspect_api_surface":inspect_api_surface,"inspect_config_surface":inspect_config_surface,
 "inspect_docker_security":inspect_docker_security,"inspect_package_scripts":inspect_package_scripts,"inspect_todo_debt":inspect_todo_debt,
 "inspect_change_impact":inspect_change_impact,"inspect_file_history":inspect_file_history,"inspect_dependency_risk":inspect_dependency_risk,
 "inspect_docs_links":inspect_docs_links,"inspect_duplicate_blocks":inspect_duplicate_blocks,"inspect_python_import_graph":inspect_python_import_graph,
 "inspect_error_handling":inspect_error_handling,"inspect_json_toml":inspect_json_toml,
}
ADVANCED_SCHEMAS={
 "inspect_tree":{"project_root":"string","max_entries":"integer"},"read_project_files":{"paths":"array","project_root":"string"},
 "inspect_test_inventory":{"project_root":"string"},"inspect_coverage_report":{"path":"string","project_root":"string"},
 "inspect_api_surface":{"project_root":"string","max_routes":"integer"},"inspect_config_surface":{"project_root":"string"},
 "inspect_docker_security":{"project_root":"string"},"inspect_package_scripts":{"project_root":"string"},
 "inspect_todo_debt":{"project_root":"string","max_items":"integer"},"inspect_change_impact":{"paths":"array","project_root":"string","max_references":"integer"},
 "inspect_file_history":{"path":"string","project_root":"string","limit":"integer"},"inspect_dependency_risk":{"project_root":"string"},
 "inspect_docs_links":{"project_root":"string","max_broken":"integer"},"inspect_duplicate_blocks":{"project_root":"string","min_lines":"integer","max_findings":"integer"},
 "inspect_python_import_graph":{"project_root":"string"},"inspect_error_handling":{"project_root":"string","max_findings":"integer"},
 "inspect_json_toml":{"project_root":"string"},
}
ADVANCED_DESCRIPTIONS={
 "inspect_tree":"Bounded project file inventory with sizes and relative paths.","read_project_files":"Read up to 20 project-relative files in one call with path validation, redaction and a combined output cap.",
 "inspect_test_inventory":"Find likely test files and test directories; does not claim tests were discovered or run.","inspect_coverage_report":"Parse an existing local coverage.xml report; never runs tests or fabricates coverage.",
 "inspect_api_surface":"Heuristically extract common Python and JavaScript/TypeScript route declarations with file/line evidence.","inspect_config_surface":"Inventory configuration file names and key names only; never returns config values.",
 "inspect_docker_security":"Static Dockerfile/Compose checks for common risky settings; heuristic, not a container scan.","inspect_package_scripts":"Read package.json scripts, package manager and engine constraints without executing scripts.",
 "inspect_todo_debt":"Find TODO/FIXME/XXX/HACK/BUG markers with file and line evidence.","inspect_change_impact":"Find approximate references to changed file basenames or supplied paths; read-only and heuristic.",
 "inspect_file_history":"Read recent Git history for one project-relative path; no repository mutation.","inspect_dependency_risk":"Check local dependency version constraints for broad/unbounded declarations; no CVE database or network lookup.",
 "inspect_docs_links":"Check relative local Markdown links and assets for missing targets; external URLs are not fetched.","inspect_duplicate_blocks":"Find exact normalized repeated source line windows; heuristic clone candidates, not semantic duplication.",
 "inspect_python_import_graph":"Build a static Python import edge list using AST; dynamic imports are not represented.","inspect_error_handling":"Flag common broad/empty error-handler patterns for manual review; lexical heuristic only.",
 "inspect_json_toml":"Parse local JSON and TOML files and report syntax validity without changing them.",
}

def list_tools() -> list[dict[str,Any]]:
    return [{"name":n,"description":ADVANCED_DESCRIPTIONS[n],"inputSchema":_schema(ADVANCED_SCHEMAS[n])} for n in ADVANCED_FUNCTIONS]

def _schema(fields:dict[str,str])->dict[str,Any]:
    types={"string":"string","integer":"integer","array":"array"}; props={}; required=[]
    for k,v in fields.items():
        props[k]={"type":types[v]}
        if (k == "paths" and fields is ADVANCED_SCHEMAS.get("read_project_files")) or (k == "path" and fields is ADVANCED_SCHEMAS.get("inspect_file_history")):
            required.append(k)
    return {"type":"object","properties":props,"required":required}

def call_tool(name:str,arguments:dict[str,Any]|None=None)->Any:
    if name not in ADVANCED_FUNCTIONS: raise ValueError(f"Unknown advanced tool: {name}")
    return core._safe(ADVANCED_FUNCTIONS[name](**(arguments or {})))
