# Lyra documentation

Every document lives in its own folder under `docs/`. Start here.

| Folder | What it holds | Versioning |
|---|---|---|
| [`spec/`](spec/) | Original product specification (`LYRA_SPEC.md`) | Historical input; not edited. Where it disagrees with an ADR, the ADR wins. |
| [`decisions/`](decisions/) | Architecture Decision Records (ADRs) | Numbered and immutable — supersede, don't rewrite |
| [`plan/`](plan/) | Agreed implementation plan | `implementation-plan-vN.md`; new version when scope changes |
| [`glossary/`](glossary/) | Agreed project vocabulary | Living document; record changes in its changelog |
| [`api/`](api/) | Endpoint reference: requests, responses, error codes | Living document; changelog at the bottom |
| [`frontend/`](frontend/) | Frontend structure, adding pages, state/clock rules, keyboard, testing | Living document; changelog at the bottom |
| [`lrc-parsing/`](lrc-parsing/) | Exact LRC parser behaviour: formats, offset sign, breaks, ties, end times | Living document; changelog at the bottom |
| [`rendering/`](rendering/) | Export pipeline: timing, layout, ffmpeg command, verification, job lifecycle | Living document; changelog at the bottom |
| [`known-issues/`](known-issues/) | Deferred fixes and accepted risks, with the trigger for fixing each | Living document; changelog at the bottom |
| [`setup/`](setup/) | Prerequisites, environment variables, run commands | Living document; kept current with the code |
| [`animation-contract/`](animation-contract/) | Effect formulas, timing, rounding and text-layout rules shared by preview and export | `vN.md`; a change of output = new version + regenerated golden vectors (rules in its README) |

## Conventions

- **Versioned docs** (plan, animation contract) are never edited in place once agreed, except for typos. A change in meaning creates `vN+1`, and the older version gets a "Superseded by" note at the top.
- **ADRs** follow [`decisions/TEMPLATE.md`](decisions/TEMPLATE.md). To reverse a decision, add a new ADR and mark the old one `Superseded by NNNN`.
- **Living docs** (setup, glossary) are updated in the same commit as the code change that affects them.
- When adding a new document, give it its own folder and add a row to the table above.
