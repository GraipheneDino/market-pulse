# 03 · Repository structure and conventions

**Status:** PROPOSED (2026-12-16). Existing files are kept where they are. Nothing below has been created yet except `docs/planning/`, `docs/decisions/`, `CLAUDE.md` and `.claude/skills/`.

## 1. Proposed layout

```text
market-pulse/
├── CLAUDE.md                     # Claude Code project instructions (minimal)
├── README.md                     # existing; update links after docs recovery
├── CONTEXT.md                    # existing agent operating rules (Codex era)
├── PRD.md                        # existing; PROPOSED move → docs/PRD.md once Git tracks the move
├── pyproject.toml                # Phase 2: package metadata, deps, ruff/mypy/pytest config
├── uv.lock                       # Phase 2: lockfile (tool choice D-031)
├── .env.example                  # names of required env vars, no values
├── .gitignore                    # existing; already ignores data, models, secrets
├── .claude/skills/               # Claude Code skills (this pack)
├── .agents/skills/               # existing Codex skill pack (kept; see CLAUDE.md routing)
│
├── configs/
│   ├── forecast.yaml             # existing Phase 0 pilot policy (frozen, hash-tracked)
│   ├── universe.yaml             # existing Phase 0 roster (frozen, hash-tracked)
│   ├── contract/                 # v2 target + cutoff contract, versioned files
│   ├── sources/                  # one file per source: endpoints, licence ref, staleness SLA
│   ├── timestamp_rules/          # Class A/B/C rule versions
│   ├── features/                 # feature registry (one YAML per feature group)
│   ├── splits/                   # frozen partition definitions + SHA-256
│   └── experiments/              # one config per pre-registered experiment
│
├── src/marketpulse/
│   ├── core/                     # time & calendar, identity, config models, errors, logging
│   ├── ingest/                   # adapters: fnspid/, market/, news/; snapshot store
│   ├── validate/                 # pandera schemas, semantic checks, reports
│   ├── classify/                 # timestamp classification
│   ├── storage/                  # parquet/duckdb IO, manifests
│   ├── news/                     # dedup, relevance, sentiment, embeddings
│   ├── features/                 # market/, news/, registry loader
│   ├── targets/                  # range, gap, thresholds, events
│   ├── splits/                   # partitioning, walk-forward, embargo
│   ├── models/                   # baselines/, ml/, quantile/, calibration/
│   ├── evaluation/               # metrics, calibration diagnostics, comparison tests, shift
│   ├── registry/                 # model registry wrapper
│   ├── inference/                # forecast assembly, status rules, prediction store
│   ├── api/                      # FastAPI app, routers, response schemas
│   └── monitoring/               # freshness, drift, alarms
├── app/                          # Streamlit dashboard (API client only)
│
├── tests/
│   ├── unit/                     # mirrors src/ layout
│   ├── integration/              # multi-component on fixture snapshots
│   ├── pit/                      # leakage suite: truncation, perturbation, boundary, DST
│   ├── contract/                 # API schema tests
│   └── fixtures/                 # tiny hand-built CSV/Parquet + expected outputs
│
├── experiments/
│   ├── preregistrations/         # one .md per experiment, written BEFORE running
│   └── runs/                     # gitignored; MLflow / run manifests
├── manifests/                    # tracked: JSON snapshot manifests (hashes, counts), no data
├── data/                         # gitignored: raw/ staged/ curated/ features/ labels/ datasets/ predictions/
├── docs/
│   ├── PRD.md                    # (after move)
│   ├── planning/                 # this pack
│   ├── decisions/                # DECISION_LOG.md (+ ADR files if an entry grows large)
│   ├── specs/                    # data dictionary, prediction schema, feature catalogue (generated)
│   └── phase-0/                  # restore here if the lost files are recovered (D-002)
├── reports/
│   ├── audits/                   # existing + FNSPID audit outputs
│   └── experiments/              # result reports, one per pre-registration
├── scripts/                      # thin CLI entry points only; logic lives in src/
└── notebooks/                    # exploration only; never a source of truth or a pipeline step
```

## 2. Conventions

| Area | Convention |
|---|---|
| **Source code** | Python 3.11 (installed: 3.11.9). `src/` layout, package `marketpulse`. Type hints everywhere, `mypy --strict` on `src/`. Format and lint with `ruff`. Pure functions for transforms. IO only in `ingest/`, `storage/` and `api/`. No module-level side effects. |
| **Interfaces** | `typing.Protocol` for source adapters, models (`fit`, `predict`, `predict_quantiles`, `predict_proba`) and stores. Pydantic models for configs and API schemas. |
| **Errors and logging** | The exception hierarchy in [architecture §3.4](02_ARCHITECTURE.md). Structured JSON logging through the stdlib `logging` module with a JSON formatter, so no extra dependency. Never log secrets or article bodies. |
| **Configuration** | Versioned files under `configs/`. Each has `id`, `version` and `status`, and its SHA-256 is recorded in every run manifest. Secrets come only from environment variables (`MARKETPULSE_*`) and are loaded through one settings object. New configs use real YAML. The existing JSON-in-`.yaml` files stay untouched because they are hash-frozen. |
| **Tests** | `pytest`. Unit tests per module. Integration tests on fixture snapshots. A **pit/** leakage suite that is mandatory for every feature and target. Contract tests for the API. Coverage reported, but the leakage suite is the gate, not a coverage percentage. Tests never touch network or real data. Network tests are marked and skipped by default. |
| **Documentation** | Decisions → `docs/decisions/DECISION_LOG.md`. Specs → `docs/specs/`. Results → `reports/`. Every report states dates, n, data snapshot and code version. |
| **Data versioning** | Raw snapshots are immutable and content-addressed. A JSON manifest goes in `manifests/`, tracked in Git: source, retrieval time, file hashes, row counts, licence reference. Derived tables record their parent manifests. No DVC initially (D-032). Revisit if more than one machine needs the data. |
| **Model artifacts** | Never committed. Stored under `experiments/runs/` (MLflow artifact store), referenced by registry id plus artifact hash. |
| **Experiment tracking** | Phase 2–3: JSON run manifests. Phase 4+: MLflow tracking with a SQLite backend (D-020). A run without a linked pre-registration is labelled `exploratory` and cannot be cited as evidence for H1–H5. |
| **API development** | FastAPI under `src/marketpulse/api`. Versioned prefix `/api/v1`. Response models in Pydantic. OpenAPI schema snapshot-tested. Read-only. |
| **Frontend development** | Streamlit in `app/`, talking only to the API through a small typed client. No business logic in the UI. Page-level tests use stubbed API responses. |
| **Dependencies** | Add a dependency only with a stated purpose in the decision log (PRD §12.3 **REQ**). Pin through the lockfile. Optional extras: `[nlp]` (transformers, torch), `[app]` (streamlit), `[track]` (mlflow). |
| **Notebooks** | Allowed for exploration. Must not be imported. Any finding used as evidence is re-implemented in `src/` with tests. |
| **Version control** | Initialise Git **first** (D-001). Small commits. No data, keys or licensed text in commits. |
