# Code Intelligence Studio 0.7.4 — 56 local MCP tools

The 54 tools from 0.7.3 remain available. This release adds two focused analysis tools:

| Tool | Purpose |
|---|---|
| `triage_test_failures` | Parse supplied pytest, unittest, Jest or generic logs into failure records, redacted excerpts, observed counts and cautious next steps |
| `find_python_callers` | Find direct or attribute-name Python AST call sites with enclosing scope and file/line evidence |

The test parser accepts at most 30,000 characters and returns at most 20 failure records. It does not execute test code, access the network, establish a definitive root cause, or claim that a test run passed without explicit summary evidence. Common credentials are redacted from excerpts. Treat log contents as untrusted data.

The caller lookup parses Python files without executing them. Attribute-name matches may refer to a different object's method; aliases, reflection, dynamic dispatch and generated calls may be missed. Its skill directs ChatGPT to verify each match against the symbol definition and repository evidence.

The `test-failure-triage` and `python-call-tracing` specialist skills direct ChatGPT to verify static results against current source, reproduce failures when execution is available, and distinguish confirmed causes from hypotheses. The original 49 engineering tools and five persistent-memory tools are unchanged. Persistent SQLite storage remains local and unencrypted. See `README.md` for Windows installation and memory storage details.

Run the complete package tests with:

```shell
python -m unittest discover -s tests -v
```
