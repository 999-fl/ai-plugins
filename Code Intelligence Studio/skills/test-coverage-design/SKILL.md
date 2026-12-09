---
name: test-coverage-design
description: "Design practical unit, integration, regression and failure-path tests from source behavior and project conventions."
---
# Test coverage design

1. Inspect test layout, test-runner configuration, public APIs and existing fixtures.
2. Map each behavior to normal, boundary, invalid-input, error-path and regression cases.
3. Prefer deterministic tests with isolated temporary resources and no network dependency.
4. Include concurrency, state cleanup and permission boundaries when relevant.
5. Use existing project conventions; avoid inventing a test framework or claiming coverage without running it.
6. After changes, run the narrowest relevant tests first, then the full suite when practical.
