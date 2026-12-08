---
name: python-call-tracing
description: "Trace likely Python call sites and caller scopes without executing repository code."
---

# Python Call Tracing

Implicitly invoke this skill when tracing Python call paths, investigating a failing symbol, or estimating the impact of a Python API change where the host supports skill activation.

1. Identify the exact symbol and project root. Confirm its definition with `find_symbols` or source inspection before interpreting references.
2. Use `find_python_callers` for bounded static call-site candidates, then inspect each returned path and line in current source.
3. Use caller scope to build a candidate path toward the entry point; repeat for enclosing functions only as needed rather than dumping a whole-repository graph.
4. Treat direct-name matches as likely references, not proof of binding. Attribute-name matches can refer to unrelated classes or objects. Aliases, decorators, reflection, dynamic dispatch, generated code and external callers may be missed.
5. Cross-check important edges against imports, types, tests and runtime behavior. The tool parses source only and does not execute project code.
6. Report verified edges separately from inferred edges. Keep the final trace limited to relevant callers, evidence and unresolved dynamic behavior.
