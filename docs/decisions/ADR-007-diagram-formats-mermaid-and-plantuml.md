# ADR-007: Diagram formats (Mermaid in specs, PlantUML for system diagrams)

- **Status:** Accepted
- **Date:** 2026-12-12
- **Owner spec:** platform (`.kiro/specs/platform/design.md`)

## Context

The repository already holds PlantUML sources and rendered PNG files for the use case, deployment and domain class diagrams in `docs/diagrams/`, with one shared visual style. `business-rules.md` uses Mermaid state diagrams inline. Feature designs need many small diagrams (ER, sequence, state) that reviewers read next to the text and that change often.

## Decision

- **System-level diagrams** (use case, deployment, domain class, component) are PlantUML files in `docs/diagrams/` with the same `skinparam` style as `deployment.puml`. A rendered PNG is committed next to each source.
- **Diagrams inside `design.md` files** (entity-relationship, sequence, state) are Mermaid code blocks in the Markdown file, so the diagram changes in the same commit and review as the text it explains.
- Each design file names the diagram sources it refers to by relative path.

## Alternatives considered

1. **Mermaid everywhere.** One tool and no render step. Rejected: the existing diagrams and their style are PlantUML, and re-drawing the deployment and class diagrams in Mermaid gives less layout control for component and deployment views.
2. **PlantUML everywhere.** One tool and uniform look. Rejected: Markdown viewers used by the team (the Kiro IDE preview and GitHub) render Mermaid inline but not PlantUML, so small diagrams in specs would need a separate render step and an image file for each edit.
3. **Drawing tools (draw.io, images only).** Free layout. Rejected: binary files cannot be reviewed as a text diff and cannot be generated or corrected by Kiro.

## Consequences

- Two syntaxes to know. The split is simple: file in `docs/diagrams/` is PlantUML, block in a spec is Mermaid.
- PNG export of `component.puml` must be done by the team like the other diagrams (the PlantUML renderer is not part of the build).
- Mermaid diagrams must stay small enough to read; larger system views go to PlantUML.

## Requirements involved

None of the functional requirements. Supports the documentation rules of `spec-conventions.md` ("Design & Tasks Traceability Conventions") and the diagram list in `structure.md`.
