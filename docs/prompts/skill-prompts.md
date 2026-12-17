# Skill demonstration in Kiro IDE

These are planned prompts. Record the real runs separately. Use the workspace that contains `.kiro/skills/shift-rule-boundary-builder/SKILL.md`. Open a fresh IDE chat, type `/`, select the Skill and append the text after its name. Use the default agent and keep changes supervised.

## First run

```text
/shift-rule-boundary-builder Compact R3. E1, 8 h minimum. A ends 14:00 UTC. B starts 21:59:59, 22:00:00 or 22:00:01 UTC the same day. Include the plain verdict line, display rounding, REQ IDs and a negative test. Write only docs/verification/kiro-rest.md. Under 220 words.
```

If the IDE answers in chat, save its response verbatim to that file. Keep the original visible in Kiro. Review the response against the exact seconds, then follow [the verification guide](../verification/m-skill.md).

## Reuse in another context

```text
/shift-rule-boundary-builder Compact R2. E1 has A 08:00–16:00, B 09:00–10:00, C 11:00–12:00 UTC on one day. Show every overlapping pair, then move C to 16:00–17:00. Trace the regression test. Write only docs/verification/kiro-overlap.md. Under 180 words.
```

Use a separate chat for the second run. A short response target limits output length only. Kiro also loads context and may bill for additional work. Check the account usage between runs. Never paste credentials into prompts.
