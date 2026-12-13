# Project: ULTRON AI Scientist Modernization

## Architecture
- **Discovery Engine**: Autonomous scientific hypothesis generation (`backend/discovery/`), experiment design (`backend/experiments/designer.py`), code generation (`backend/experiments/implementer.py`), and sandboxed execution (`backend/execution/sandbox.py`).
- **Epistemic Regulation**: Zero-token mathematical validation (`backend/epistemic/epistemic_regulator.py`), causal knowledge graph persistence (`backend/core/world_model.py` using direct SQLite WAL), and graph neural architecture evaluation (`backend/graphs/gnn_oracle.py`).
- **Orchestration & Swarm**: Recursive micro-orchestration (`backend/orchestration/singularity.py`), high-concurrency worker pool with isolated task tracking (`backend/orchestration/swarm_manager.py`), centralized task routing (`backend/central_router_beast.py`), and telemetry tracing (`backend/orchestration/beast_tracer.py`).
- **Tools & Model Zoo**: Automated machine learning (`backend/tools/ml_model_builder_tool.py`), dynamic visualization coding (`backend/tools/viz_ai_coder.py`), surgical skill injection (`backend/core/skill_injector.py`), and scientific web search (`backend/tools/web_search.py`).
- **Testing Infrastructure**: Opaque-box E2E test suite (Tiers 1-4) and native unit/regression suites in `scratch/tests/` and `scratch/test_temperature_fix.py`.

## Code Layout
- `backend/core/`: Core engine components (`world_model.py`, `skill_injector.py`, `events/`).
- `backend/orchestration/`: Swarm coordination (`swarm_manager.py`), task recursion (`singularity.py`), deep research orchestration (`deep_research_orchestrator.py`).
- `backend/epistemic/`: Deterministic scientific regulators (`epistemic_regulator.py`, `assumption_graph.py`, `falsification_engine.py`).
- `backend/execution/`: Execution clean room (`sandbox.py`, `kernel.py`).
- `backend/experiments/`: Experiment protocol design and synthesis (`designer.py`, `implementer.py`, `templates/` [IMMUTABLE]).
- `backend/tools/`: Scientific tools (`ml_model_builder_tool.py`, `viz_ai_coder.py`, `web_search.py`, `table_extractor.py`, `pdf_reader.py`).
- `backend/skills/`: Domain skill packs [IMMUTABLE].
- `results/`: Isolated execution artifacts and experiment run directories (`results/experiments/{experiment_id}/`).
- `tests/e2e/`: Requirement-driven opaque-box E2E test suite.
- `scratch/tests/`: Native 40-test unit and regression verification suite.

## Feature Inventory
| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | Dead Alembic Migration Scaffolding | Remove `backend/alembic/` and `backend/alembic.ini` (0 migrations, disconnected) | M1 | Survey 1 |
| 2 | Dead Database Scaffolding | Remove `backend/database.py` and broken `backend/migrate_db.py` | M1 | Survey 1 |
| 3 | Dead Empty Directories | Remove `backend/integration/`, `backend/code_exec/`, `backend/viz_outputs/` | M1 | Survey 1 |
| 4 | Code Executor Tool Cleanup | Prune lines 18-25 in `code_executor_tool.py` that created `backend/code_exec/` | M1 | Survey 1 |
| 5 | Dead Config Flags | Remove unused `enable_jarvis_mode` and `enable_visualization` from `backend/config.py` | M1 | Survey 1 |
| 6 | LLM Manager Missing Exports | Export `EMBEDDING_MODEL` and `EMBEDDING_DIM` in `backend/llm_manager.py` | M1 | Survey 3 |
| 7 | Socket Bridge Dead Import | Clean/fix `backend/core/events/socket_bridge.py` missing `backend.collaboration` | M1 | Survey 3 |
| 8 | Model Pull Script Guard | Add `if __name__ == "__main__":` guard to `backend/tools/scripts/pull_models.py` | M1 | Survey 3 |
| 9 | Skill Injector Context Un-Choking | Eliminate 2,000-char truncation on sub-assets in `_build_injection_text`; support >4,000 chars without `[... truncated ...]` markers | M2 | Survey 2 |
| 10 | Skill Injector Code Examples Un-Choking | Increase injected code examples from `[:1]` to `[:5]` in `_build_injection_text` | M2 | Survey 2 |
| 11 | Skill Injector Subfile Limits | Relax 2-3 subfile limits in `_resolve_surgical_resources` and `_agentic_subfile_retrieve` | M2 | Survey 2 |
| 12 | Viz AI Coder Prompt Leak Bug | Fix line 278 leak `{", ".join(df.columns)}` -> `{", ".join(cols)}` to respect 1,000 cols cap | M2 | Survey 2 |
| 13 | Viz AI Coder High-Capacity Specs | Support 1,000 columns, 100K char sample JSON, and 10K char stdout | M2 | Survey 2 |
| 14 | Central Router List Un-Choking | Remove 10/200 item list capping in `_json_safe_truncate`; support large research data safely | M2 | Survey 2 |
| 15 | Central Router Missing Export | Export `get_router_instance = get_router` to resolve latent import failure in `research_agent.py` | M2 | Survey 2 |
| 16 | Strict Immutable Directory Boundary | Ensure `backend/skills/` and `backend/experiments/templates/` remain untouched | M2, M3, M4 | Survey 1, 2 |
| 17 | Theatrical Tags Elimination | Remove `[GODZILLA]`, `[TITAN]`, `[BEAST]`, `[NUCLEAR]` across code, logs, docstrings | M3 | Survey 1 |
| 18 | Class Names Professionalization | Rename theatrical classes (`GodzillaWriterAgent`, `CentralRouterBeast`, etc.) with backward compatibility aliases | M3 | Survey 1 |
| 19 | Environment Variables Standardization | Modernize env vars (`GODZILLA_DEBUG_MODE` -> `ULTRON_DEBUG_MODE`, etc.) with fallback support | M3 | Survey 1 |
| 20 | Statistical Annihilation Replacement | Rename `execute_statistical_annihilation` to `execute_hypothesis_test` in `kernel.py` with alias | M3 | Survey 1 |
| 21 | ML Model Builder Root Dump Fix | Stop dumping `godzilla_sample_data.csv` in repo root from `__main__`; use in-memory/tempfile | M3 | Survey 1, 3 |
| 22 | ML Model Builder Isolated Dirs | Enforce saving results to `results/experiments/{experiment_id}/` | M3 | Survey 1 |
| 23 | ML Model Builder Forge Exports | Export `AutomatedMLBuilder`, `AutomatedMLForge`, and `GodzillaMLForge` alias to fix `adversarial_executor.py` | M3 | Survey 1 |
| 24 | Root Cache & Loose Files Cleanup | Remove root `.godzilla_cache/`, `debug_viz_last.txt`, and `ULTRON_V260_QWEN397B_PULSE.log` | M3 | Survey 1, 3 |
| 25 | Swarm Isolated Worker Tracking Defect | Fix `_worker` signature in `swarm_manager.py:278` and register tasks into `active_tasks` on checkout | M4 | Survey 2 |
| 26 | Swarm Isolated Timeout Scavenger | Ensure timeout scavenger cancels/re-enqueues only hung worker without dropping healthy peers | M4 | Survey 2 |
| 27 | Core Engine Preservation | Protect `singularity.py`, `epistemic_regulator.py`, SQLite `world_model.py`, `gnn_oracle.py`, `designer.py`, `implementer.py`, `sandbox.py` | M4 | Survey 2 |
| 28 | 52 Confirmed Bug Fixes Preservation | Maintain all 52 confirmed bug fixes across epistemic, orchestration, and execution systems | M4 | Survey 2 |
| 29 | Opaque-Box E2E Test Suite Creation | Design & implement 4-tier requirement-driven E2E test suite; publish `TEST_INFRA.md` & `TEST_READY.md` | E2E Testing Track | Survey 3 |
| 30 | Final E2E Suite Validation (Phase 1) | Pass 100% of Tiers 1-4 E2E tests | M5 | Survey 3 |
| 31 | Adversarial Hardening (Phase 2) | Challenger-driven Tier 5 adversarial stress testing and verification | M5 | Survey 3 |
| 32 | Acceptance Criteria Final Gate | Complete verification of all 6 acceptance criteria from ORIGINAL_REQUEST.md | M5 | Survey 3 |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Dead Infrastructure & Scaffolding Cleanup | Features 1, 2, 3, 4, 5, 6, 7, 8: Remove alembic, database.py, dead dirs, dead config flags; fix llm_manager exports & socket_bridge | none | DONE |
| M2 | Context & Data Un-Choking | Features 9, 10, 11, 12, 13, 14, 15, 16: Un-choke skill_injector, viz_ai_coder prompt leak & caps, central_router serialization | M1 | IN_PROGRESS |
| M3 | Theatrical Branding & Stub Elimination | Features 17, 18, 19, 20, 21, 22, 23, 24: Remove theatrical tags, rename classes/env vars with aliases, fix ml_model_builder_tool & root dumps | M1 | PLANNED |
| M4 | Swarm Concurrency & Mathematical Preservation | Features 25, 26, 27, 28: Fix swarm_manager isolated worker tracking; preserve core engines & 52 bug fixes | M1, M2, M3 | PLANNED |
| M5 | Final Acceptance & E2E Validation | Features 30, 31, 32: 100% pass E2E tests (Tiers 1-4), Tier 5 adversarial hardening, verify 6 acceptance criteria | M1, M2, M3, M4, TEST_READY.md | PLANNED |
| E2E | E2E Testing Track (Parallel) | Feature 29: Design & implement opaque-box test suite (Tiers 1-4); publish TEST_INFRA.md & TEST_READY.md | none | IN_PROGRESS |

## Interface Contracts
### `backend/llm_manager.py` ↔ `backend/tools/` & `backend/memory/`
- `EMBEDDING_MODEL: str`: Name of the default embedding model (e.g. `"sentence-transformers/all-MiniLM-L6-v2"`).
- `EMBEDDING_DIM: int`: Dimension of the embeddings (e.g. `384`).
- Error handling: Fallbacks provided if optional dependencies are not loaded.

### `backend/core/skill_injector.py` ↔ Agent Discovery & Execution Pipeline
- `inject_bundle(...) -> str`: Returns full, un-truncated markdown prompt block containing technical documentation, asset files (>4,000 characters without truncation markers), and up to 5 complete code examples.

### `backend/tools/viz_ai_coder.py` ↔ Visualization Pipeline
- `generate_visualization(df: pd.DataFrame, intent: str, ...) -> VizResult`: Caps column summaries to 1,000 columns and interpolates only `cols` into LLM prompts; supports up to 100,000 char sample JSON; captures up to 10,000 char stdout.

### `backend/central_router_beast.py` ↔ Agent Task Routing
- `class CentralRouter:` (aliased as `CentralRouterBeast`): Routes tasks without arbitrary list truncation (<2,000 items).
- `get_router() -> CentralRouter` (aliased as `get_router_instance`): Singleton router retrieval.

### `backend/tools/ml_model_builder_tool.py` ↔ `backend/discovery/adversarial_executor.py`
- `AutomatedMLBuilder(config: dict)`: Primary AutoML model training class.
- Aliases: `AutomatedMLForge = AutomatedMLBuilder`, `GodzillaMLForge = AutomatedMLBuilder`.
- Artifact destination: `results/experiments/{experiment_id}/ml_builder_results.json`.
- Zero file writes to current process working directory or repo root.

### `backend/orchestration/swarm_manager.py` ↔ Parallel Task Execution
- `_worker(self, worker_id: str, session_id: str, queue: asyncio.Queue, results_queue: asyncio.Queue, on_event: Optional[Any] = None, active_tasks: Optional[Dict[str, Any]] = None)`
- Concurrency isolation: Tracks checkout in `active_tasks[worker_id] = (time.time(), task)`. Timeout loop cancels and re-enqueues only the hung worker without terminating healthy peers.
