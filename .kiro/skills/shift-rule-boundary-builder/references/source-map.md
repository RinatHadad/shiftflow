# Where to look

Use only the row for the requested operation. Paths begin at `.kiro/specs/<spec>/`. Read the matching section of requirements.md, design.md and tasks.md. Resolve policy from steering or the explicit scenario. Recheck references when a source changes.

| Scope | Source | Tests to consider |
| --- | --- | --- |
| Role match | rule-engine §3.2, REQ-RULE-01, T-RULE-05 | Held, missing, no roles. Job qualification is separate from system permissions. |
| Overlap | rule-engine §3.3, REQ-RULE-02, T-RULE-06 | Touching, intersecting, nested non-adjacent intervals, different employees. Check all pairs. |
| Rest | rule-engine §3.4, REQ-RULE-03, T-RULE-07 | Nearest non-overlapping neighbours on either side. Exclude overlapping pairs. Cross midnight and Sunday. |
| Weekly cap | rule-engine §3.5, REQ-RULE-04, T-RULE-08 | Sum elapsed durations in each local start week. Test overnight and both clock changes. |
| Scope and display | rule-engine §§2.1, 3.6, REQ-RULE-05 and 06, T-RULE-03 and 09 | Isolate a candidate while keeping adjacent context. Round only the reported hours. |
| Lifecycle and slot duration | weekly-schedule §§3.3, 4.2, T-SCHED-03 to 05 | Deadline, last slot ending after Saturday, 24-hour maximum. |
| Offer expiry | shift-handoffs §7.1, REQ-HANDOFF-15, T-HANDOFF-03 | One second before, at and after start. |
| Emergency actions | emergency-override §10.1, T-OVER-02 | Past versus future slot, state and requested action. |
| Holidays | public-holidays §§5, 6.1, T-HOL-03 and 05 | Local start date, cache age and failed retrieval. |
| Hours | hours-summary §4.6, T-REPORT-03 and 04 | Published cap snapshot, elapsed time and DST. |

## Independent R3 check

A reviewer can run the standard-library helper from the project root with a local text capture of a compact Skill response. Example for a policy of eight hours and exact gaps of 28,799, 28,800 and 28,801 seconds follows.

```sh
python3 .kiro/skills/shift-rule-boundary-builder/scripts/check_rest.py 8 28799 28800 28801 < docs/verification/kiro-rest.md
```

It checks the three decisions only. Review the trace links, EARS, exclusion of overlapping shifts and display rounding separately. The checker uses integer seconds and never calls the application.
