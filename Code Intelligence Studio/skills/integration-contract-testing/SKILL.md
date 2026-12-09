---
name: integration-contract-testing
description: "Verify contracts between services, libraries and external providers under real failure conditions."
---

# Integration Contract Testing

## Purpose
Verify contracts between services, libraries and external providers under real failure conditions.

## Evidence to collect
Inventory producers/consumers, request and event schemas, auth scopes, timeouts, retry policies, version support, test environments and provider sandbox limitations.

## Domain procedure
Create consumer/provider contract fixtures from observed behavior. Check required/optional fields, enums, error shapes, pagination, idempotency, ordering and compatibility. Stub only boundaries; keep at least one test against a realistic provider contract.

## Verification
Test valid and invalid payloads, old/new schema versions, timeout, 429/5xx, duplicate request, malformed response and provider drift. Fail CI when a breaking contract changes without an explicit version or migration.

## Deliverables
Deliver contract inventory, fixture provenance, compatibility report and regression suite. Mark mocks as mocks; do not imply they prove provider availability.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
