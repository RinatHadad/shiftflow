# R3 Compact Evidence — 8 h Minimum Rest, E1 Same-Day Boundary

**Policy:** minimum rest 8 hours (default, REQ-RULE-07.2). Gaps measured as elapsed UTC seconds (REQ-RULE-05.11). `measured_hours` and `limit_hours` rounded to 2 d.p. (REQ-RULE-06.5).

**Scope:** E1 single pair. A ends 14:00:00 UTC. B starts 21:59:59, 22:00:00 or 22:00:01 UTC same day. No overlap, so R3 applies (REQ-RULE-03.7).

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| R3_MIN_REST | 1 s below limit | A ends 14:00:00, B starts 21:59:59 (28 799 s) | FAIL — `measured_hours` 8.00, `limit_hours` 8 |
| R3_MIN_REST | Exact limit | A ends 14:00:00, B starts 22:00:00 (28 800 s) | PASS — no R3 violation |
| R3_MIN_REST | 1 s above limit | A ends 14:00:00, B starts 22:00:01 (28 801 s) | PASS — no R3 violation |

R3 verdicts: FAIL PASS PASS

## Display-rounding note

28 799 ÷ 3 600 = 7.9997̄ h, which rounds to **8.00**. The UI therefore shows 8.00 h for a gap that is one second short of the limit. The violation is real; only the display is rounded (REQ-RULE-06.5). Cases 2 and 3 both display 8.00 h and pass.

## Trace

REQ-RULE-03.2 — gap < limit → violation · REQ-RULE-03.3 — gap ≥ limit → no violation · REQ-RULE-03.4 — `measured_hours` and `limit_hours` required on violation · REQ-RULE-06.5 — round to 2 d.p.

T-RULE-07 · `test_r3_one_second_below_limit`, `test_r3_exact_limit`, `test_r3_one_second_above_limit`

Candidate EARS — WHEN the gap between A.end and B.start of the same Employee is less than the configured minimum rest hours, THE ShiftFlow System SHALL report one R3_MIN_REST violation with `measured_hours` set to the gap in hours (rounded to 2 d.p.) and `limit_hours` set to the configured minimum.

## Negative test

**Case:** A ends 14:00:00, B starts 21:59:59 and the two shifts overlap by one second (B.start 13:59:59, B.end after 14:00:00). Expected: R2_NO_OVERLAP violation for the pair; R3_MIN_REST NOT evaluated (REQ-RULE-03.7). Confirms the overlap-exclusion guard is not bypassed at the one-second boundary.
