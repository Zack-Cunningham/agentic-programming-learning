---
name: config-review
description: review validator code changes for missing tests, unsafe file access, and unsupported claims. use when asked to review changes to the configuration validator.
---

# Configuration Validator Review

## Purpose

Review changes to the configuration validator to identify
potential problems before the changes are accepted.

## Instructions

1. Read docs/capstone-spec.md to understand the
   project's requirements and acceptance criteria.

2. Examine the files changed in the current work.

3. Compare the changes against the requirements
   documented in capstone-spec.md.

4. Identify missing tests, particularly for:
   - Malformed XML
   - Malformed JSON
   - Missing CSV columns
   - Duplicate asset IDs
   - Blank asset IDs
   - Unknown asset types
   - Invalid default mappings
   - XML/CSV ID mismatches
   - Duplicate lookup types
   - Unsafe file paths
   - Missing input files

5. Check whether file access is restricted to
   the sample-data directory.

6. Identify claims about functionality that are
   not supported by code or test evidence.

7. Do not modify files during the review.

8. Produce a review using exactly these headings:

## Missing tests

List missing test cases or state "None identified."

## Unsafe access

Identify potential unsafe file access or state
"None identified."

## Unsupported claims

Identify functionality claims that are not
supported by evidence or state "None identified."

## Recommendation

Provide a clear recommendation explaining whether
the changes are ready to accept or require further work.