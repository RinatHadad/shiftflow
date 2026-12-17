# Skill verification • pending Kiro IDE runs

## Why this Skill

Each change to a scheduling policy affects assignments, publication and handoff approval. A generic test generator can miss a Sunday boundary, count displayed hours instead of elapsed time or conflate a finding with a rejected request. The [workspace Skill](../../.kiro/skills/shift-rule-boundary-builder/SKILL.md) reuses one case format and points to the approved criteria for each workflow. Project steering owns the rules. The Skill is a development aid with no runtime permissions.

## How to reproduce

1. Record the Git revision, local changes, tester, date and Kiro IDE version. Use the [two demonstration prompts](../prompts/skill-prompts.md). Keep the prompt and original output together. Remove account details from captures.
2. Review the first result before prompting for corrections. Run the checker below from the repository root and retain actual output and exit status.
3. Compare overlap pairs independently. A overlaps B and C initially. Moving C to 16:00 leaves only A/B. A neighbour-only implementation misses A/C in the initial set. Review the design difference in platform §10.2 and rule-engine §3.3.
4. Have a teammate replay one case. Record any real discrepancy, decision and rerun. If there was no discrepancy, record that. Keep generated proposals distinct from executed tests.

```sh
python3 .kiro/skills/shift-rule-boundary-builder/scripts/check_rest.py 8 28799 28800 28801 < docs/verification/kiro-rest.md
```

| Review item | Status | Evidence to attach |
| --- | --- | --- |
| R3 in Kiro | Pending | Original result, proof of invocation, manual calculation, checker output |
| R2 reuse in Kiro | Pending | Original result, changed pair, linked criterion and task |
| Peer review | Pending | Reviewer, decision, any corrections and rerun |
| Release checks | Pending | Secret scan, dependency audits, clean startup or precise blockers per platform requirements |

At 28,799 seconds the rule fails even though display rounding gives 8.00 hours. At 28,800 and 28,801 seconds it passes. These are expected values. Replace pending entries only after verification. Refresh the source map and examples when a cited specification changes.
