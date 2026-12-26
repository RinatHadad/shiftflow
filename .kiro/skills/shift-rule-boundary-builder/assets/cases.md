# Boundary case format

State the active policy, scope, time zone and input precision once.

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| Canonical code | Short unique name | Synthetic values and units | Exact decision and observable fields |

Below the table, link each outcome to its existing criterion, task and a candidate test. Use the test naming convention from platform design §13.5. Keep the first test docstring line for the exact IDs.

## Example of one reviewed expectation

| Rule | Case | Input | Expected |
| --- | --- | --- | --- |
| R1_ROLE_MATCH | Required role absent | E1 holds Cashier, slot S1 requires Barista | One R1 violation for E1 and S1, with neither hours field |

REQ-RULE-01.1 and REQ-RULE-01.3 · T-RULE-05 · `test_req_rule_01_1_missing_role`

Candidate EARS wording — WHEN E1 is evaluated for S1 without the required job role, THE ShiftFlow System SHALL report one R1_ROLE_MATCH violation for E1 and S1.

Distinguish source requirements, proposed wording and actual execution evidence.
