# Architecture Decision Records

Immutable, numbered records. To change a decision, add a new ADR and mark the old one `Superseded by NNNN`. Use [`TEMPLATE.md`](TEMPLATE.md).

| # | Decision | Status |
|---|---|---|
| [0001](0001-monorepo.md) | Single monorepo | Accepted |
| [0002](0002-local-first-single-user.md) | Local-first, single-user MVP | Accepted |
| [0003](0003-preview-export-parity.md) | Preview/export parity via dual implementation and golden vectors | Accepted |
| [0004](0004-effect-model.md) | Effect model: motion layer plus fade layer | Accepted |
| [0005](0005-render-job-execution.md) | Render jobs run as separate OS processes | Accepted |
| [0006](0006-read-only-lyrics-with-offset.md) | Lyrics read-only; one global offset nudge | Accepted |
| [0007](0007-dependencies.md) | Dependency choices | Accepted (amended by 0010) |
| [0008](0008-storage-and-retention.md) | Local storage layout and retention | Accepted |
| [0009](0009-output-presets.md) | User-selectable output presets (video screen size) | Accepted |
| [0010](0010-test-tooling.md) | Test tooling (httpx2, Vitest + jsdom) | Accepted |
| [0011](0011-api-conventions.md) | API conventions: versioned routes, camelCase, error envelope, health | Accepted |
| [0012](0012-lrc-parsing-rules.md) | LRC parsing: lenient on noise, strict on corrupt timing | Accepted |
| [0013](0013-asset-uploads.md) | Asset upload validation and handling | Accepted |
| [0014](0014-frontend-architecture.md) | Frontend architecture: file-based routing, split stores, audio clock | Accepted |
| [0015](0015-export-pipeline.md) | Export pipeline details | Accepted |
| [0016](0016-animation-contract-v1.md) | Animation contract v1 and an independent reference implementation | Accepted |
| [0017](0017-effects-implementation.md) | Effects implementation in preview and exporter | Accepted |
