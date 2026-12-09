---
name: database-index-review
description: "Tune database indexes against real query patterns and write costs."
---

# Database Index Review

## Purpose
Tune database indexes against real query patterns and write costs.

## Evidence to collect
Collect schema, cardinality, null distribution, query frequency, execution plans, sort/filter/join predicates, write volume and existing index definitions.

## Domain procedure
Find sequential scans, redundant/overlapping indexes, low-selectivity columns, expression mismatches, missing composite order, partial-index opportunities and index-only scan candidates. Consider write amplification, lock duration and storage footprint.

## Verification
Compare EXPLAIN/ANALYZE before and after on representative data. Test skew, empty/small tables, pagination, concurrent writes and migration duration. Verify query result equivalence and rollback.

## Deliverables
Deliver query-plan evidence, proposed DDL, expected read/write trade-offs, migration lock risk and post-deploy metrics. Never add indexes solely because a column is frequently mentioned.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
