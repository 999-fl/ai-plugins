---
name: python-import-graph
description: "Trace Python module imports, package boundaries, public exports and circular dependencies without importing project code."
---
# Python import graph

1. Inspect the project tree and identify Python source roots and package __init__.py files.
2. Use inspect_python_imports on relevant files, then detect_python_import_cycles for a bounded graph overview.
3. Check relative import resolution against the package layout; static results are approximate.
4. Inspect __all__ and public definitions before proposing API changes.
5. Distinguish a real import cycle from a harmless package re-export or type-checking-only import.
6. Validate conclusions against tests or runtime behavior when execution is explicitly authorized.
