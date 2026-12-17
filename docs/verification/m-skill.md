# Skill verification for 28 December 2026

## Why this Skill

Each change to a scheduling policy affects assignments, publication and handoff approval. A generic test generator can miss a Sunday boundary, count displayed hours instead of elapsed time or conflate a finding with a rejected request. The [workspace Skill](../../.kiro/skills/shift-rule-boundary-builder/SKILL.md) reuses one case format and points to the approved criteria for each workflow. Project steering owns the rules. The Skill is a development aid with no runtime permissions.

## Kiro IDE evidence

On 17 December 2026 Kiro read the Skill and its supporting assets and wrote the [original minimum-rest response](kiro-rest.md). The [verification note](kiro-rest-review.md) records the tool actions, exact-second checks and a correction to the negative example. All three primary decisions passed. The original answer remains unchanged.

## Evidence from the boundary review

On 17 December 2026 Codex used the Skill at `c8aa73d446bd714efdb81788369ea000d9766e24` for an [R2 overlap review](skill-overlap-review.md). A single shift can overlap two shorter shifts that never overlap each other. The review added one-second checks to the existing move-to-16:00 example. All three new Beta cases passed. The record includes the inputs, the independently derived outcomes, a link to the tested revision and the exact command.

The Skill contributed the boundary table and test design. Codex implemented and ran the R2 tests. Human review remains open.

## Check the checker

Run this from the Skill checkout with Python 3. No service or package installation is needed.

```sh
python3 .kiro/skills/shift-rule-boundary-builder/scripts/test_check_rest.py -v
```

Five tests passed on 17 December. The checker accepted one correct verdict line, rejected a decision based on display rounding, and rejected missing lines, duplicate lines and invalid gap sequences. These fixtures use synthetic strings. The checker only evaluates the three decisions, so review the calculation, rule references and test idea separately.

## How to reproduce in Kiro

1. Record the Git revision, local changes, tester, date and Kiro IDE version. Start with the [short R3 prompt](../prompts/skill-prompts.md). One prompt is enough for the initial recording. Check the remaining credit allowance before any optional R2 run. Keep the prompt and original output together. Remove account details from captures.
2. Review the first result before prompting for corrections. The command below checks the saved original. To check a replay instead, change its input to `docs/verification/kiro-rest-replay.md`. Retain the output and exit status.
3. Compare overlap pairs independently. A overlaps B and C initially. Moving C to 16:00 leaves only A/B. A neighbour-only implementation misses A/C in the initial set. The original platform §10.2 and rule-engine §3.3 differed. [Beta PR #2](https://github.com/RinatHadad/shiftflow/pull/2) updates the platform text.
4. Have a teammate replay one case. Record any real discrepancy, decision and rerun. If there was no discrepancy, record that. Keep generated proposals distinct from executed tests.

```sh
python3 .kiro/skills/shift-rule-boundary-builder/scripts/check_rest.py 8 28799 28800 28801 < docs/verification/kiro-rest.md
```

| Review item | Status | Evidence or remaining check |
| --- | --- | --- |
| Codex Skill review | Passed | [R2 cases and execution](skill-overlap-review.md) |
| R3 in Kiro | Reviewed with corrections | [Original](kiro-rest.md) and [verified session actions and results](kiro-rest-review.md) |
| R2 reuse in Kiro | Optional, pending | Original result, changed pair, linked criterion and task |
| Peer review | Pending | Reviewer, decision, any corrections and rerun |
| Branch checks | Passed on the revision below | Offline checker tests and both secret scans |
| Combined release | Pending | Repeat on the actual candidate after review. Keep the release hash with each result. |

## Branch checks

On 17 December 2026 Codex ran the checker tests above on `aa0153e1c6fc719d4ef440caf45e2669c8f786b0` and ran the commands below. Both Gitleaks 8.24.3 runs exited 0 with `no leaks found`. The history tool reported 43 commits scanned. See [ADR-008](../decisions/ADR-008-secret-scanning-gitleaks-docker.md).

```sh
export_dir=$(mktemp -d)
git archive HEAD | tar -x -C "$export_dir"
docker run --rm --network none -v "$PWD/.git:/repo/.git:ro" ghcr.io/gitleaks/gitleaks:v8.24.3 git /repo --log-opts=HEAD --redact
docker run --rm --network none -v "$export_dir:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.24.3 dir /repo --redact
```

The Skill branch has no application stack or Python or npm lockfiles. Its checker uses the Python standard library. [The separate Beta run](https://github.com/RinatHadad/shiftflow/pull/2) covers app startup and dependency audits. The combined revision needs its own check before tagging.

## Maintenance

Refresh the source map and examples when a cited specification changes. Review narrative examples separately from the three decisions checked by the script.
