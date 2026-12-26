# Minimum rest in Kiro IDE

**17 December 2026 · Kiro IDE 1.7.43 · [Original response](kiro-rest.md)**

The operator pasted a guide containing the [compact R3 prompt](../prompts/skill-prompts.md) into Kiro chat. The guide also included the expected decisions. This was a guided exercise. Kiro accessed the [workspace Skill](../../.kiro/skills/shift-rule-boundary-builder/SKILL.md) and its assets directly. No slash command was selected.

## Recorded actions

Codex verified these [seven successful operations](evidence/kiro-r3-events.jsonl) in the local ShiftFlow session. The times below are completion times in UTC. The Skill files matched `9f629b1`. The template, source map and checker paths are relative to the Skill folder.

| UTC | Action | File or command |
| --- | --- | --- |
| 16:43:56 | Read | `SKILL.md` |
| 16:43:57 | Read | `scripts/check_rest.py` |
| 16:43:58 | Read | `assets/cases.md` |
| 16:43:58 | Read | `references/source-map.md` |
| 16:44:07 | Read | `.kiro/specs/rule-engine/requirements.md` |
| 16:45:28 | Saved | `docs/verification/kiro-rest.md` |
| 16:45:33 | Ran | `check_rest.py 8 28799 28800 28801` |

The original response matches Kiro’s file write byte for byte. SHA-256 digest `b96f84ed0842ddf31e9a5f2677c0ee148d6d67f287f0d0fd5aafdac8eb9c671d`.

## Independent check

A ends at 14:00 UTC. The eight-hour threshold is 28,800 seconds. Codex checked the [requirements](../../.kiro/specs/rule-engine/requirements.md) and ran these cases against the [Beta rule engine](https://github.com/RinatHadad/shiftflow/blob/af33a4b9b100954c4ff013373dc8470806dac0d1/backend/app/domain/rules.py).

| B starts | Seconds after A ends | Observed result |
| --- | ---: | --- |
| 21:59:59 | 28,799 | R3 violation. Measured hours round to 8.00. |
| 22:00:00 | 28,800 | Pass |
| 22:00:01 | 28,801 | Pass |
| 13:59:59 | −1 | R2 overlap. R3 excluded. |
| 14:00:00 | 0 | R3 violation. No overlap. |

**Accepted with corrections.** The original negative case gives B two start times. Only 13:59:59 produces a one-second overlap. At 21:59:59 rest is one second short. The two passing gaps would round to 8.00 hours but have no R3 finding to display. The original is preserved unchanged.

```sh
python3 .kiro/skills/shift-rule-boundary-builder/scripts/check_rest.py 8 28799 28800 28801 < docs/verification/kiro-rest.md
```

Kiro and Codex both ran the checker. Codex recorded exit 0 and `All three R3 decisions match the exact elapsed gaps.` It checks only the verdict line. Six related Beta cases passed for T-RULE-07, REQ-RULE-03.2–03.4, 03.7 and 06.5.

From the separate Beta checkout with its test dependencies installed, run

```sh
cd backend
.venv/bin/python -m pytest -q tests/unit/test_rules.py::test_req_rule_03_exact_rest tests/unit/test_acceptance.py::test_req_rule_03_7_overlapping_pair_is_not_evaluated_for_rest
```


## Independent terminal check on 26 December 2026

[Live terminal screenshot](evidence/check-rest-terminal.png) · [Plain-text transcript](evidence/check-rest-terminal.txt)

Codex ran the two commands in a local Bash terminal displayed by xterm.js. The screenshot and text below come from the same run. Python's discovery mode loads the tests directly from the hidden `.kiro` directory. It avoids the empty module name produced by passing that relative path directly to `python3 -m unittest`. Test durations can vary on replay.

```text
shiftflow $ python3 -m unittest discover -s .kiro/skills/shift-rule-boundary-builder/scripts -p test_check_rest.py -v
test_contradictory_verdicts (test_check_rest.CheckRestTest) ... ok
test_exact_decisions_in_longer_response (test_check_rest.CheckRestTest) ... ok
test_invalid_threshold_or_order (test_check_rest.CheckRestTest) ... ok
test_no_verdict (test_check_rest.CheckRestTest) ... ok
test_rounded_hours_used_by_mistake (test_check_rest.CheckRestTest) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.321s

OK
shiftflow $ echo exit $?
exit 0
shiftflow $ python3 .kiro/skills/shift-rule-boundary-builder/scripts/check_rest.py 8 28799 28800 28801 < docs/verification/kiro-rest.md
All three R3 decisions match the exact elapsed gaps.
shiftflow $ echo exit $?
exit 0
shiftflow $
```
