# Shift Rule Boundary Builder

**ShiftFlow · Skill milestone · 28 December 2026**

## Why this Skill

ShiftFlow checks scheduling rules at assignment, publication and handoff approval. A one-second difference can change the decision even when two displayed values look identical. The [Skill](../../.kiro/skills/shift-rule-boundary-builder/SKILL.md) gives the team one way to propose boundary cases, trace them to existing requirements and test the cases independently. Its [case template](../../.kiro/skills/shift-rule-boundary-builder/assets/cases.md) separates inputs from expected outcomes. The [source map](../../.kiro/skills/shift-rule-boundary-builder/references/source-map.md) points to the relevant specification and task for each rule.

## Evidence of use

| Check | Source and result |
| --- | --- |
| Guided Kiro IDE run, 17 December | The operator pasted a guide containing the [R3 prompt](../prompts/skill-prompts.md) and expected decisions. Kiro read the Skill files directly and saved the [original response](kiro-rest.md). No slash command was selected in this run. The [filtered session events](evidence/kiro-r3-events.jsonl) record five reads, the file write and the checker result. |
| Independent review | The [R3 review](kiro-rest-review.md) explains why a gap of 28,799 seconds fails even though it displays as 8.00 hours. The reviewer corrected a separate example that gave two different start times for the same shift. The original file remains unchanged. |
| Offline tests, 26 December | [Terminal screenshot](evidence/check-rest-terminal.png) and [plain text](evidence/check-rest-terminal.txt). Five tests and the check of the saved verdicts both exited 0. |
| Reuse on other rules | The [R2 overlap review](skill-overlap-review.md) exposed the need to test nested shifts. The [R4 weekly cap check](evidence/r4-weekly-cap.md) exercised a 42-hour limit down to the second. Codex performed these checks locally. |

The session extract pairs Kiro tool requests with successful results by call ID. It retains UTC times, operation names, project-relative paths and the checker output. The SHA-256 of the file write was computed from the saved text. Account details, machine paths, session IDs and unrelated messages are omitted.

## Reproduce the independent checks

Run from the folder containing `.kiro` and `docs`. Only Python 3 is required.

```sh
python3 -m unittest discover -s .kiro/skills/shift-rule-boundary-builder/scripts -p test_check_rest.py -v
python3 .kiro/skills/shift-rule-boundary-builder/scripts/check_rest.py 8 28799 28800 28801 < docs/verification/kiro-rest.md
```

The [tests](../../.kiro/skills/shift-rule-boundary-builder/scripts/test_check_rest.py) cover correct input, missing and contradictory verdicts, invalid thresholds or ordering and a rounded-hours error. The [checker](../../.kiro/skills/shift-rule-boundary-builder/scripts/check_rest.py) validates the verdict line only. Review the calculations, prose, requirement references and negative examples separately. On 26 December the six R3 and three R2 application cases also passed on [Beta revision d2317ec](https://github.com/RinatHadad/shiftflow/tree/d2317ec39b0752896dc541d532c4706d58e0965e).

## Optional replay and maintenance

Open the project root in Kiro IDE. Select `/shift-rule-boundary-builder` from the slash menu and use the [short replay instructions](../prompts/skill-prompts.md). Save a new response separately. A replay may consume credits.

Use synthetic shifts and identifiers only. The Skill needs no credentials or production data. Refresh the source map after a requirement changes. Check generated examples against the current criteria before accepting them. Team review and comparison of the remaining feature tables are still open.

Record the IDE version, revision, date, prompt and original output for any new run. Remove account details before sharing screenshots. The [17 December branch checks](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/docs/verification/m-skill.md#branch-checks) document the earlier secret scans. Repeat the scans on the combined release before tagging.
