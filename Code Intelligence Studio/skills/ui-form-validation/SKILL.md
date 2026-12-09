---
name: ui-form-validation
description: "Make form validation accessible, consistent and resistant to invalid or ambiguous submissions."
---

# Ui Form Validation

## Purpose
Make form validation accessible, consistent and resistant to invalid or ambiguous submissions.

## Evidence to collect
Inventory fields, constraints, server rules, input types, dependent fields, async validation, error placement, focus behavior and submit lifecycle.

## Domain procedure
Define normalization, required/optional semantics, locale-aware formats, cross-field rules, server authority, duplicate-submit protection and safe error messages. Never rely solely on client-side validation.

## Verification
Test empty, malformed, boundary, Unicode, pasted, autofill, keyboard, screen-reader, async race, server rejection and repeated submit cases. Ensure errors persist until corrected and are associated with fields.

## Deliverables
Deliver field contract, validation matrix, accessible error behavior and client/server tests. Do not expose internal validation details or treat hidden fields as trusted.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
