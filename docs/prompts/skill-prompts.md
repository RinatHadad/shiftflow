# Skill demonstration in Kiro IDE

The [recorded R3 run](../verification/kiro-rest-review.md) used the prompt text within a longer guide pasted into chat. The task excerpt below preserves its original wording. The guide also explained how to check the expected answers.

## R3 task excerpt

```text
Compact R3. E1, 8 h minimum. A ends 14:00 UTC. B starts 21:59:59, 22:00:00 or 22:00:01 UTC the same day. Include the plain verdict line, display rounding, REQ IDs and a negative test. Write only docs/verification/kiro-rest.md. Under 220 words.
```

## Optional replay

In a fresh Kiro IDE chat, select `/shift-rule-boundary-builder` and append the task above. Change the requested output to `docs/verification/kiro-rest-replay.md` before sending to preserve the original. If the IDE replies in chat only, save it verbatim to the replay file. Use that file with the [checker](../verification/m-skill.md).

## Reuse in another context

```text
/shift-rule-boundary-builder Compact R2. E1 has A 08:00–16:00, B 09:00–10:00, C 11:00–12:00 UTC on one day. Show every overlapping pair, then move C to 16:00–17:00. Trace the regression test. Write only docs/verification/kiro-overlap.md. Under 180 words.
```

Use a separate chat for the second run. A short response target limits output length only. Kiro also loads context and may bill for additional work. Check the account usage between runs. Never paste credentials into prompts.
