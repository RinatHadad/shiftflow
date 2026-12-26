# R4 weekly cap at one-second precision

**26 December 2026 · Independent Codex review using the [Skill](../../../.kiro/skills/shift-rule-boundary-builder/SKILL.md) and [case format](../../../.kiro/skills/shift-rule-boundary-builder/assets/cases.md).** This run used the Beta rule engine locally. It provides no evidence of an IDE invocation.

## Cases and observed results

For one synthetic employee, take the week starting Sunday 3 January 2027 in Asia/Jerusalem. Three shifts start in that week and last 17 hours, 17 hours and 8 hours plus the indicated offset. Evaluate R4 alone. A cap of 42 hours equals 151,200 elapsed seconds.

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| R4_WEEKLY_CAP | One second below | 41:59:59 | No violation |
| R4_WEEKLY_CAP | Exact limit | 42:00:00 | No violation |
| R4_WEEKLY_CAP | One second above | 42:00:01 | One violation with all three slot IDs. The measurement rounds to 42.00 hours. |

The [requirements](../../../.kiro/specs/rule-engine/requirements.md) cover start-week attribution (04.1), the strict threshold (04.3–04.4), finding fields (04.5–04.7) and rounding (06.5). See [design §3.5](../../../.kiro/specs/rule-engine/design.md) and [T-RULE-08](../../../.kiro/specs/rule-engine/tasks.md).

A comparison using rounded hours would miss the last case. A comparison using `>=` would reject the middle case. Both errors are exposed by this test.

## Reproduce the executed check

From the separate [Beta](https://github.com/RinatHadad/shiftflow/tree/d2317ec39b0752896dc541d532c4706d58e0965e) after installing the locked test dependencies, run the following.

```sh
cd backend
.venv/bin/python - <<'PY'
from decimal import Decimal
from tests.unit.test_acceptance import week, zone
from app.domain.rules import check_weekly_cap

for offset in (-1, 0, 1):
    spans = week(offset)
    seconds = sum(int((s.end - s.start).total_seconds()) for s in spans)
    assert seconds == 151200 + offset
    findings = check_weekly_cap(spans, 42, zone)
    assert len(findings) == int(offset > 0)
    if findings:
        v, = findings
        assert v.measured_hours == Decimal("42.00") and v.limit_hours == 42
        assert set(v.shift_slot_ids) == {s.slot_id for s in spans}
    print(seconds, "seconds", len(findings), "findings",
          findings[0].measured_hours if findings else "no displayed value")
PY
```

The assertions passed. The output was

```text
151199 seconds 0 findings no displayed value
151200 seconds 0 findings no displayed value
151201 seconds 1 findings 42.00
```
