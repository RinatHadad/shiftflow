# Kiro evidence and optional Beta replay

The [17 December guided Kiro IDE session](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/docs/verification/kiro-rest-review.md) used the Skill files directly. The guide contained the expected verdicts. Kiro wrote the rest-boundary response and ran the checker. The human operator did not select the slash command. Codex prepared the Beta code and ran the application tests. The separate proposed Kiro coding prompt below has not been run. The Beta starts and its checks run without a model account.

## 1. Open the project

The Beta runs independently. For this exercise use a checkout containing both the Beta and the [Skill from PR #1](https://github.com/RinatHadad/shiftflow/pull/1). Open the repository root in Kiro IDE and check for `.kiro/skills/shift-rule-boundary-builder/SKILL.md`, `backend/` and `frontend/`. Use a fresh supervised chat for the [first Skill prompt](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/docs/prompts/skill-prompts.md) and save the output and screenshot.

## 2. Verify the Skill before using its result

From the repository root in Kiro's terminal run the following command. It requires only Python 3.

```sh
python3 .kiro/skills/shift-rule-boundary-builder/scripts/check_rest.py 8 28799 28800 28801 < docs/verification/kiro-rest.md
```

Review REQ-RULE-03.2 through 03.4, REQ-RULE-06.5 and the proposed negative case by hand. Check Kiro usage again before a further prompt. The [second Skill prompt](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/docs/prompts/skill-prompts.md) demonstrates reuse on R2.

## 3. Optional follow-up exercise in Kiro

If the first Skill output is verified, open a fresh Kiro chat. Limit context to the files in the request. A short answer can still incur costs from file reads, tools and context. Run the command in the IDE terminal yourself after reviewing the diff.

```text
Use docs/verification/kiro-rest.md and backend/app/domain/rules.py. Add only backend/tests/unit/test_kiro_rest.py. For REQ-RULE-03.2–03.4 and 06.5 create a pytest for 8 hours minus one microsecond and exactly 8 hours. Use aware UTC shifts and literal expectations. Check finding, slot IDs, limit and displayed hours. No application edits or tool runs. Summarize in 40 words.
```

From the project root with a configured backend environment, run `cd backend && .venv/bin/python -m pytest -q tests/unit/test_kiro_rest.py`. On a fresh clone, run `cd backend && uv run --frozen pytest -q tests/unit/test_kiro_rest.py`. Inspect the test with a teammate. A gap of 28,799.999999 seconds fails even when displayed as 8.00. A gap of 28,800 seconds passes. This adds microsecond coverage beyond the existing second-level tests. If Kiro suggests changing the rule to fit the display value, preserve that suggestion and explain the correction. Keep the test only if it is useful and correct.

## 4. Preserve the evidence

- **28 December 2026** — [Skill evidence log](https://github.com/RinatHadad/shiftflow/blob/9fd3ec68b3abc14c57a66866d897498565a66320/docs/verification/m-skill.md), actual Kiro invocation and output, assets, independent result, reuse and rationale.
- **4 January 2027** — [Beta record](../verification/m-beta.md), reviewed diff, test transcript, runnable revision, current task status, setup, known issues and remaining work.
- Keep private data, tokens and cookies out of saved prompts and screenshots. Document which parts were produced by each assistant and which checks the team personally replayed. Do not attribute the original Beta to Kiro.
