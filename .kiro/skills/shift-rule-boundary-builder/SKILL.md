---
name: shift-rule-boundary-builder
description: Generate or review traceable ShiftFlow scheduling boundary tables, negative test cases and EARS criteria for R1_ROLE_MATCH, R2_NO_OVERLAP, R3_MIN_REST, R4_WEEKLY_CAP or an explicitly cited lifecycle, handoff, override, holiday or reporting boundary. Use during spec and test review.
---

# ShiftFlow boundary builder

1. Identify the requested rule, employee scope, applicable policy and units. Default to the project's policy only when the request calls for defaults. Read the matching section in `.kiro/steering/business-rules.md` and the cited criterion and design section via [the source map](references/source-map.md). If the inputs cannot determine an outcome, ask one focused question. Report contradictions before proposing a spec change.
2. For a threshold, choose an input below, exactly on and above the limit at the precision allowed by the spec. For categories, vary membership or eligibility. Keep unrelated fields fixed. Include one realistic failure that a plausible implementation mistake would miss. For negative inputs distinguish invalid input from a valid shift that violates policy.
3. Derive expectations independently of implementation. Subtract aware UTC instants before rounding. Apply the business zone for local dates. Keep a domain finding separate from an HTTP refusal, warning or audit consequence. Include those effects only for the operation and state requested.
4. Use [the case template](assets/cases.md). Match the existing parent and criterion IDs and the owning task. Give each distinct outcome one candidate EARS sentence and a test name. Label proposed changes. Never allocate new approved IDs. Report any missing coverage or disagreement with a supplied table. In compact mode give the four-column table plus short trace lines, without a preamble.
5. For a compact R3 evidence run, also output a single line `R3 verdicts: ...` listing PASS or FAIL for the three ordered, non-overlapping gaps only. FAIL means the minimum-rest rule is violated. The reviewer can independently check that line after the run using `scripts/check_rest.py` as described in the source map.

Use synthetic IDs only. Return results in chat unless asked for a specific output file. No shell, network, credentials, live employee data, or application changes are needed. Never mark tests as executed or tasks as complete from a proposed table.
