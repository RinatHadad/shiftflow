# A boundary review that changed a test

**17 December 2026 · Codex applying the project Skill · [Separate Kiro IDE evidence](kiro-rest-review.md)**

Codex used the [instructions](../../.kiro/skills/shift-rule-boundary-builder/SKILL.md), [source map](../../.kiro/skills/shift-rule-boundary-builder/references/source-map.md) and [case format](../../.kiro/skills/shift-rule-boundary-builder/assets/cases.md) at `c8aa73d` to review the [second scenario](../prompts/skill-prompts.md). The inputs below are synthetic. No model account or live scheduling data is needed to replay the calculations.

## What the review found

[Platform §10.2](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/.kiro/specs/platform/design.md) originally limited overlap checks to neighbours. That misses A/C because B sorts between them. [Rule-engine §3.3](../../.kiro/specs/rule-engine/design.md) checks all intersecting pairs. The Beta had already corrected that description and tested moving C from 11:00 to 16:00. Applying the Skill exposed an additional gap in the test, the single second on each side of 16:00.

## Result

Use R2 alone for E1 on 3 January 2027 UTC, precision one second. A runs 08:00–16:00, B runs 09:00–10:00. C lasts one hour throughout. Each pair below means one finding containing both IDs, without hours fields. Rest is evaluated separately.

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| R2_NO_OVERLAP | Nested | C starts 11:00:00 | A/B and A/C |
| R2_NO_OVERLAP | One second inside | C starts 15:59:59 | A/B and A/C |
| R2_NO_OVERLAP | Touching | C starts 16:00:00 | A/B only |
| R2_NO_OVERLAP | One second outside | C starts 16:00:01 | A/B only |

[Steering](../../.kiro/steering/business-rules.md) requires two strict comparisons. At 15:59:59, C starts before A ends and A starts before C ends. At 16:00:00 the first comparison becomes false. B ends at 10:00 in all four cases. A neighbour-only scan incorrectly drops A/C in the first two cases. Using `<=` would add a false A/C finding in the third.

The following are proposed examples for [REQ-RULE-02.1 to 02.4](../../.kiro/specs/rule-engine/requirements.md) and [T-RULE-06](../../.kiro/specs/rule-engine/tasks.md), with no changes to approved criteria.

- WHEN E1’s C starts before A ends and after B ends, THE ShiftFlow System SHALL report A/B and A/C.
- WHEN E1’s C starts at or after A’s end, THE ShiftFlow System SHALL report only A/B.

## What was executed

[Beta test source](https://github.com/RinatHadad/shiftflow/blob/28a24a55159799107dd06252462481a1fd4d39be/backend/tests/unit/test_acceptance.py) · `test_req_rule_02_1_nested_then_touching_utc`

From the Beta checkout with backend dependencies installed, run the following command.

```sh
cd backend
.venv/bin/python -m pytest -q tests/unit/test_acceptance.py -k nested_then_touching_utc
```

**Observed on the Mac** — three passed, 40 deselected. Each of the three parameter values checks the original nested case before moving C. This verifies the pair calculation. It makes no assertion about publication, rest or a live IDE invocation.
