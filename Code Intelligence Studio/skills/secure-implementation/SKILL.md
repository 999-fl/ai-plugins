---
name: secure-implementation
description: "Implement features with threat modelling and secure defaults."
---

# Secure Implementation

Define assets, trust boundaries, actors, entry points and abuse cases. Validate inputs at boundaries; enforce authorization server-side; use parameterized queries; encode outputs by context; protect secrets; constrain file paths; use least privilege; and make security-relevant failures explicit. Check SSRF, injection, path traversal, deserialization, race conditions, insecure defaults and sensitive logging where applicable. Avoid security theatre and unsupported severity claims. Add regression tests for each fixed weakness.
