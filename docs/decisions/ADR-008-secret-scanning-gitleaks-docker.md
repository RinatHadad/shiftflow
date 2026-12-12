# ADR-008: Secret scanning with gitleaks through Docker

- **Status:** Accepted
- **Date:** 2026-12-12
- **Owner spec:** platform (`.kiro/specs/platform/design.md`, section 10); required by NFR-SEC-02.5 and the change control of `tech.md`

## Context

Before each Milestone Tag the repository, including its Git history, must contain no Secret (NFR-SEC-02.4). The team works on Windows laptops and already needs Docker for the application. Adding a scanner must not add a Python or Node dependency (`tech.md`, "Dependency & Licensing Policy").

## Decision

Run gitleaks from its official container image through Docker. Two scans per tag:

1. **History:** `gitleaks git` over the repository (all commits reachable from the tag).
2. **Working tree:** `gitleaks dir` over the tracked files.

Example (PowerShell, from the repository root; image tag pinned at the first use and written to the Verification Record):

```text
docker run --rm -v "${PWD}:/repo" ghcr.io/gitleaks/gitleaks:<pinned-tag> git /repo --redact
docker run --rm -v "${PWD}:/repo" ghcr.io/gitleaks/gitleaks:<pinned-tag> dir /repo --redact
```

A finding blocks the tag until the secret is removed from the history or rotated and the false positive is allow-listed in a committed `.gitleaks.toml` with a comment. The command, the image tag, the exit code and the verdict go into `docs/verification/<tag>.md`. The command is also added to `README.md`.

## Alternatives considered

1. **trufflehog.** Verifies findings against provider APIs. Rejected: verification sends found values to external services, which conflicts with the rule that no secret leaves the project, and it is heavier to run.
2. **`detect-secrets` as a Python pre-commit dependency.** Runs before each commit. Rejected for the milestone check: it adds a Python dependency that needs a decision under `tech.md`, and it scans files rather than the whole history by default. It may be added later as a commit hook.
3. **Repository-host secret scanning.** No local work. Rejected: depends on the hosting plan and cannot be run offline or recorded in a Verification Record in the same way.
4. **Manual review only.** No tool. Rejected: not repeatable and weak against history.

## Consequences

- The scan needs Docker and, on first use, internet access to pull the image; it is not part of the offline test suite (NFR-REL-02 covers tests only).
- The `.env.example` placeholders start with `replace_with_` and are covered by an allow-list entry only if the scanner flags them.
- Result files are Verification Records, not build artifacts.

## Requirements involved

NFR-SEC-02.1 to NFR-SEC-02.5.
