---
name: python-packaging-review
description: "Make Python packages installable, importable and reproducible across supported environments."
---

# Python Packaging Review

## Purpose
Make Python packages installable, importable and reproducible across supported environments.

## Evidence to collect
Inspect pyproject/setup metadata, package discovery, package data, entry points, optional extras, Python classifiers, wheel/sdist contents and build backend.

## Domain procedure
Check source layout, namespace/package inclusion, dynamic version source, dependency bounds, extras isolation, license/readme inclusion and console script targets. Detect files that work in a checkout but are missing from wheels.

## Verification
Build wheel and sdist from clean source, inspect archive listings, install each into clean virtual environments, run imports/CLI and test optional extras independently.

## Deliverables
Deliver packaging metadata fixes, artifact file list, clean-install logs and version consistency report. Do not infer package contents from the source tree alone.

## Safety and quality rules
- Keep secrets and private data out of logs and reports.
- Separate observed facts, assumptions and unresolved risks.
- Prefer small, reversible changes and preserve user work.
- Never claim a runtime, compliance or production result without evidence.
