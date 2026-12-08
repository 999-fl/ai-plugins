"""Additional bounded engineering intelligence tools (read-only)."""
from __future__ import annotations
import ast, json, re, subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from . import core

TEXT_EXT = {'.py','.pyi','.js','.jsx','.mjs','.cjs','.ts','.tsx','.go','.rs','.java','.kt','.kts','.cs','.rb','.php','.swift','.c','.h','.cpp','.hpp','.html','.htm','.vue','.svelte','.sql','.sh','.yaml','.yml','.toml','.ini','.md'}

def _root(project_root=None): return core._root(project_root)
def _files(root): return list(core._walk(root))
def _rel(p,root): return p.relative_to(root).as_posix()
def _read(p):
    try: return core._read_text(p)
    except (OSError, ValueError): return ""
def _matches(root, suffixes=None, names=None):
    for p in core._walk(root):
        if (suffixes and p.suffix.lower() in suffixes) or (names and p.name in names): yield p

def inspect_ci_security(project_root: str|None=None, max_findings: int=200) -> dict[str,Any]:
    root=_root(project_root); findings=[]; workflows=0
    rules=[(r'^\s*permissions:\s*write-all\b','high','Workflow grants write-all permissions'),(r'^\s*pull_request_target\s*:','high','Privileged pull_request_target trigger'),(r'uses:\s*[^\s@]+@v\d+(?:\s|$)','medium','GitHub Action is pinned to a mutable version tag'),(r'persist-credentials:\s*true','medium','Checkout persists credentials'),(r'\b(contents|packages|id-token|pull-requests):\s*write\b','medium','Workflow requests a write permission'),(r'workflow_run\s*:','medium','workflow_run trigger requires careful artifact trust review')]
    for p in _matches(root,{'.yml','.yaml'}):
        if '.github/workflows/' not in p.as_posix(): continue
        workflows+=1
        for n,line in enumerate(_read(p).splitlines(),1):
            for pat,sev,msg in rules:
                if re.search(pat,line,re.I):
                    findings.append({'severity':sev,'finding':msg,'file':_rel(p,root),'line':n,'evidence':core.redact(line.strip()[:180])})
                    if len(findings)>=max(1,min(int(max_findings),500)): return {'workflow_files':workflows,'findings':findings,'count':len(findings),'truncated':True,'method':'Static YAML line heuristics; inspect reusable workflows and effective permissions manually.'}
    return {'workflow_files':workflows,'findings':findings,'count':len(findings),'truncated':False,'method':'Static YAML line heuristics; not a complete GitHub Actions security audit.'}

def inspect_sql_migrations(project_root: str|None=None, max_items: int=300) -> dict[str,Any]:
    root=_root(project_root); rows=[]
    pats=[(r'\bDROP\s+(TABLE|COLUMN|INDEX)\b','high','Destructive DROP statement'),(r'\bTRUNCATE\b','high','TRUNCATE statement'),(r'\bALTER\s+TABLE\b','info','Schema alteration'),(r'\bADD\s+CONSTRAINT\b','info','Constraint addition'),(r'\bNOT\s+NULL\b','medium','NOT NULL constraint may fail on populated tables'),(r'\bCREATE\s+INDEX\b(?![^;]*\bCONCURRENTLY\b)','low','Index creation may lock a production table'),(r'\bBEGIN\b|\bCOMMIT\b','info','Transaction marker')]
    for p in _matches(root,{'.sql'}):
        if not any(x in p.as_posix().lower() for x in ('migration','migrate','schema','alembic','prisma')): continue
        for n,line in enumerate(_read(p).splitlines(),1):
            for pat,sev,msg in pats:
                if re.search(pat,line,re.I): rows.append({'severity':sev,'finding':msg,'file':_rel(p,root),'line':n,'evidence':core.redact(line.strip()[:180])})
                if len(rows)>=max(1,min(int(max_items),1000)): return {'items':rows,'count':len(rows),'truncated':True,'note':'SQL pattern scan only; transaction, data volume, lock behavior and rollback safety need database-specific review.'}
    return {'items':rows,'count':len(rows),'truncated':False,'note':'SQL pattern scan only; no database was contacted.'}

def inspect_lockfile_alignment(project_root: str|None=None) -> dict[str,Any]:
    root=_root(project_root); present={p.name for p in _files(root)}
    pairs=[('package.json',['package-lock.json','npm-shrinkwrap.json','pnpm-lock.yaml','yarn.lock']),('pyproject.toml',['uv.lock','poetry.lock','pdm.lock']),('Cargo.toml',['Cargo.lock']),('go.mod',['go.sum']),('composer.json',['composer.lock']),('Gemfile',['Gemfile.lock']),('mix.exs',['mix.lock'])]
    rows=[]
    for manifest,locks in pairs:
        if manifest in present:
            found=[x for x in locks if x in present]
            rows.append({'manifest':manifest,'lockfiles_found':found,'lockfile_missing':not bool(found),'expected_candidates':locks})
    return {'ecosystems':rows,'count':len(rows),'note':'Top-level filename check only; monorepos and nested packages may have separate lockfiles.'}

def inspect_test_quality(project_root: str|None=None, max_files: int=300) -> dict[str,Any]:
    root=_root(project_root); rows=[]; totals=Counter()
    pats=('test_*.py','*_test.py','*.test.*','*.spec.*','*Test.java','*Tests.java')
    for p in _files(root):
        n=p.name
        if not (any(p.match(x) for x in pats) or 'tests' in p.parts or '__tests__' in p.parts): continue
        if p.suffix.lower() not in TEXT_EXT: continue
        text=_read(p); lines=text.splitlines()
        counts={'assertions':len(re.findall(r'\bassert\b|expect\s*\(|assert[A-Z_]\w*\s*\(',text)), 'skips':len(re.findall(r'\b(skip|skipif|xfail|TODO)\b|@Disabled|@Ignore',text,re.I)), 'tests':len(re.findall(r'\b(def\s+test\w*|async\s+def\s+test\w*|it\s*\(|test\s*\(|@Test)\b',text))}
        rows.append({'file':_rel(p,root),'lines':len(lines),**counts}); totals.update(counts)
        if len(rows)>=max(1,min(int(max_files),1000)): break
    return {'files':rows,'file_count':len(rows),'totals':dict(totals),'note':'Lexical indicators only; assertion counts do not measure test effectiveness or coverage.'}

def inspect_environment_contract(project_root: str|None=None) -> dict[str,Any]:
    root=_root(project_root); declared=set(); referenced=set(); samples=[]
    for p in _files(root):
        rel=_rel(p,root); name=p.name.lower()
        if name.startswith('.env') or name.endswith('.env.example'):
            samples.append(rel)
            for line in _read(p).splitlines():
                m=re.match(r'\s*([A-Za-z_][A-Za-z0-9_]*)\s*=',line)
                if m: declared.add(m.group(1))
        elif p.suffix.lower() in TEXT_EXT:
            txt=_read(p)
            for pat in (r'process\.env\.([A-Za-z_][A-Za-z0-9_]*)',r'os\.environ(?:\.get)?\s*\(?\s*[\'\"]([A-Za-z_][A-Za-z0-9_]*)',r'getenv\s*\(\s*[\'\"]([A-Za-z_][A-Za-z0-9_]*)',r'ENV\s*\[\s*[\'\"]([A-Za-z_][A-Za-z0-9_]*)'):
                referenced.update(re.findall(pat,txt))
    return {'env_sample_files':samples,'declared_names':sorted(declared),'referenced_names':sorted(referenced),'referenced_but_undeclared':sorted(referenced-declared),'declared_but_unreferenced':sorted(declared-referenced),'values_returned':False,'note':'Names only; dynamic lookups and framework-specific configuration may be missed.'}

def inspect_web_accessibility(project_root: str|None=None, max_findings: int=250) -> dict[str,Any]:
    root=_root(project_root); findings=[]
    for p in _matches(root,{'.html','.htm','.jsx','.tsx','.vue','.svelte'}):
        txt=_read(p)
        checks=[(r'<img\b(?![^>]*\balt\s*=)[^>]*>','medium','Image element without an explicit alt attribute'),(r'<button\b[^>]*>\s*</button>','medium','Button appears to have no text label'),(r'<input\b(?![^>]*\baria-label\s*=)(?![^>]*\bid\s*=)[^>]*>','low','Input may lack an accessible name'),(r'target\s*=\s*[\'\"]_blank[\'\"](?![^>]*\brel\s*=)','medium','New-tab link may be missing rel=noopener'),(r'<a\b[^>]*>\s*</a>','medium','Anchor appears to have no accessible text')]
        for pat,sev,msg in checks:
            for m in re.finditer(pat,txt,re.I|re.S):
                line=txt.count('\n',0,m.start())+1; findings.append({'severity':sev,'finding':msg,'file':_rel(p,root),'line':line,'evidence':core.redact(m.group(0)[:160])})
                if len(findings)>=max(1,min(int(max_findings),1000)): return {'findings':findings,'count':len(findings),'truncated':True,'note':'Static markup heuristics; dynamic labels, component props and accessibility tree are not evaluated.'}
    return {'findings':findings,'count':len(findings),'truncated':False,'note':'Static markup heuristics; run an accessibility engine for authoritative results.'}

def inspect_dead_code_candidates(project_root: str|None=None, max_items: int=200) -> dict[str,Any]:
    root=_root(project_root); py=[]; texts=[]
    for p in _files(root):
        if p.suffix.lower() in {'.py','.pyi'}:
            try: tree=ast.parse(_read(p))
            except SyntaxError: continue
            for n in ast.walk(tree):
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and not n.name.startswith('_'):
                    py.append({'name':n.name,'kind':'class' if isinstance(n,ast.ClassDef) else 'function','file':_rel(p,root),'line':n.lineno})
        elif p.suffix.lower() in {'.js','.jsx','.ts','.tsx'}: texts.append((p,_read(p)))
    corpus='\n'.join(t for _,t in texts)
    candidates=[]
    for item in py:
        # Count symbol names in all Python sources; declaration itself contributes one.
        hits=0
        for p in _matches(root,{'.py','.pyi'}): hits += len(re.findall(r'\b'+re.escape(item['name'])+r'\b',_read(p)))
        if hits<=1: candidates.append({**item,'reference_count':hits,'confidence':'low','reason':'Only declaration occurrence found across Python files'})
    for p,txt in texts:
        for pat,kind in [(r'\bfunction\s+([A-Za-z_$][\w$]*)','function'),(r'\bclass\s+([A-Za-z_$][\w$]*)','class')]:
            for m in re.finditer(pat,txt):
                name=m.group(1); hits=len(re.findall(r'\b'+re.escape(name)+r'\b',corpus))
                if hits<=1: candidates.append({'name':name,'kind':kind,'file':_rel(p,root),'line':txt.count('\n',0,m.start())+1,'reference_count':hits,'confidence':'low','reason':'Only declaration occurrence found across JS/TS files'})
        if len(candidates)>=max(1,min(int(max_items),500)): break
    return {'candidates':candidates[:max(1,min(int(max_items),500))],'count':len(candidates),'note':'Heuristic only: reflection, decorators, dependency injection, routes, exports, dynamic imports and external consumers can make apparently unused code live.'}

def inspect_release_readiness(project_root: str|None=None) -> dict[str,Any]:
    root=_root(project_root); versions=[]; changelogs=[]; ci=[]; tests=0
    for p in _files(root):
        if p.name in {'pyproject.toml','package.json','Cargo.toml'}:
            txt=_read(p)
            if p.name=='package.json':
                try: v=json.loads(txt).get('version')
                except Exception: v=None
            else:
                m=re.search(r'^version\s*=\s*[\'\"]([^\'\"]+)',txt,re.M); v=m.group(1) if m else None
            if v: versions.append({'file':_rel(p,root),'version':v})
        if p.name.lower().startswith(('changelog','changes','release')) or p.name=='CHANGELOG.md': changelogs.append(_rel(p,root))
        if '.github/workflows/' in p.as_posix(): ci.append(_rel(p,root))
        if (p.name.startswith('test_') or '.test.' in p.name or '.spec.' in p.name) and p.is_file(): tests+=1
    distinct=sorted({x['version'] for x in versions})
    checks={'version_metadata_present':bool(versions),'version_consistent':len(distinct)<=1,'changelog_present':bool(changelogs),'ci_workflow_present':bool(ci),'test_files_present':tests>0}
    return {'checks':checks,'versions':versions,'changelogs':changelogs[:50],'ci_workflows':ci[:100],'test_file_count':tests,'ready':all(checks.values()),'note':'Repository metadata checklist only; does not build, sign, publish, or prove release readiness.'}

def inspect_large_files(project_root: str|None=None, min_bytes: int=1000000, max_items: int=100) -> dict[str,Any]:
    root=_root(project_root); rows=[]; threshold=max(1024,min(int(min_bytes),100_000_000))
    for p in _files(root):
        size=p.stat().st_size
        if size>=threshold: rows.append({'file':_rel(p,root),'bytes':size,'extension':p.suffix.lower()})
    rows.sort(key=lambda x:x['bytes'],reverse=True)
    return {'threshold_bytes':threshold,'files':rows[:max(1,min(int(max_items),500))],'count':len(rows),'truncated':len(rows)>max(1,min(int(max_items),500))}

def inspect_migration_inventory(project_root: str|None=None) -> dict[str,Any]:
    root=_root(project_root); rows=[]
    for p in _files(root):
        low=p.as_posix().lower()
        if any(k in low for k in ('migration','migrations','alembic/versions','prisma/migrations','db/migrate')):
            rows.append({'path':_rel(p,root),'bytes':p.stat().st_size,'kind':'directory-entry-file'})
    rows.sort(key=lambda x:x['path'])
    return {'migration_files':rows[:1000],'count':len(rows),'note':'Path-based inventory; ordering and execution state depend on the migration framework.'}

def inspect_i18n_parity(project_root: str|None=None) -> dict[str,Any]:
    root=_root(project_root); groups=defaultdict(dict)
    for p in _matches(root,{'.json'}):
        if any(k in p.as_posix().lower() for k in ('locale','locales','i18n','translations','messages')):
            try: obj=json.loads(_read(p))
            except Exception: continue
            def flatten(x,prefix=''):
                out=set()
                if isinstance(x,dict):
                    for k,v in x.items(): out |= flatten(v,f'{prefix}.{k}' if prefix else k)
                else: out.add(prefix)
                return out
            # group by parent directory, compare files in that directory
            groups[p.parent][p.name]=flatten(obj)
    results=[]
    for parent,files in groups.items():
        if len(files)<2: continue
        union=set().union(*files.values()); common=set.intersection(*files.values()) if files else set()
        results.append({'directory':_rel(parent,root),'files':sorted(files),'key_counts':{k:len(v) for k,v in files.items()},'missing_by_file':{k:sorted(union-v)[:300] for k,v in files.items() if union-v},'shared_key_count':len(common)})
    return {'groups':results,'count':len(results),'note':'JSON translation-key comparison only; plural forms, ICU messages and non-JSON catalogs are not interpreted.'}

def inspect_project_health(project_root: str|None=None) -> dict[str,Any]:
    root=_root(project_root)
    return {'project':core.inspect_project(str(root)),'lockfiles':inspect_lockfile_alignment(str(root)),'environment':inspect_environment_contract(str(root)),'release':inspect_release_readiness(str(root)),'tests':inspect_test_quality(str(root),100),'ci_security':inspect_ci_security(str(root),100),'sql_migrations':inspect_sql_migrations(str(root),100),'note':'Composite triage snapshot; all included checks are bounded heuristics and read-only.'}

FUNCTIONS={
'inspect_ci_security':inspect_ci_security,'inspect_sql_migrations':inspect_sql_migrations,'inspect_lockfile_alignment':inspect_lockfile_alignment,
'inspect_test_quality':inspect_test_quality,'inspect_environment_contract':inspect_environment_contract,'inspect_web_accessibility':inspect_web_accessibility,
'inspect_dead_code_candidates':inspect_dead_code_candidates,'inspect_release_readiness':inspect_release_readiness,'inspect_large_files':inspect_large_files,
'inspect_migration_inventory':inspect_migration_inventory,'inspect_i18n_parity':inspect_i18n_parity,'inspect_project_health':inspect_project_health}
SCHEMAS={
'inspect_ci_security':{'project_root':'string','max_findings':'integer'},'inspect_sql_migrations':{'project_root':'string','max_items':'integer'},
'inspect_lockfile_alignment':{'project_root':'string'},'inspect_test_quality':{'project_root':'string','max_files':'integer'},
'inspect_environment_contract':{'project_root':'string'},'inspect_web_accessibility':{'project_root':'string','max_findings':'integer'},
'inspect_dead_code_candidates':{'project_root':'string','max_items':'integer'},'inspect_release_readiness':{'project_root':'string'},
'inspect_large_files':{'project_root':'string','min_bytes':'integer','max_items':'integer'},'inspect_migration_inventory':{'project_root':'string'},
'inspect_i18n_parity':{'project_root':'string'},'inspect_project_health':{'project_root':'string'}}
DESCRIPTIONS={
'inspect_ci_security':'Read-only static review of GitHub Actions workflow permissions, triggers, mutable action refs and credential persistence.',
'inspect_sql_migrations':'Find potentially risky SQL migration statements with file and line evidence; no database access.',
'inspect_lockfile_alignment':'Check whether common package manifests have corresponding lockfiles.',
'inspect_test_quality':'Inventory test files and count lexical test/assert/skip indicators; not a coverage score.',
'inspect_environment_contract':'Compare environment variable names referenced in source with names declared in sample env files; never returns values.',
'inspect_web_accessibility':'Find common static HTML/JSX accessibility warning patterns; not a replacement for an accessibility engine.',
'inspect_dead_code_candidates':'Find likely unreferenced top-level functions/classes using approximate reference counts; false positives are expected.',
'inspect_release_readiness':'Check version metadata, changelog, CI and test-file presence without publishing or building.',
'inspect_large_files':'Find unusually large repository files to guide performance and packaging review.',
'inspect_migration_inventory':'List migration-related files and directories using path heuristics.',
'inspect_i18n_parity':'Compare nested JSON translation keys across locale files in the same directory.',
'inspect_project_health':'Run a bounded read-only composite project triage using several specialist checks.'}

def _schema(fields):
    types={'string':'string','integer':'integer'}
    return {'type':'object','properties':{k:{'type':types[v]} for k,v in fields.items()},'required':[]}
def list_tools():
    return [{'name':n,'description':DESCRIPTIONS[n],'inputSchema':_schema(SCHEMAS[n])} for n in FUNCTIONS]
def call_tool(name,arguments=None):
    if name not in FUNCTIONS: raise ValueError('Unknown orchestration tool: '+str(name))
    return core._safe(FUNCTIONS[name](**(arguments or {})))
