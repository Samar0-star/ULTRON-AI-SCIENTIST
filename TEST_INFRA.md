# Test Infrastructure & Test Design Methodology

## ULTRON AI Scientist Modernization E2E Test Suite

### 1. Executive Summary & Objective
This document outlines the testing architecture, formal test design methodology, and operational framework for the ULTRON AI Scientist modernization. The test suite verifies the elimination of 2024-era theatrical stubs, context and data un-choking for frontier models, pruning of disconnected legacy scaffolding, and mathematical/concurrency preservation of the core parallel swarm and epistemic engines.

Testing follows an **opaque-box, requirement-driven strategy**, deriving expected behaviors directly from `ORIGINAL_REQUEST.md` and `PROJECT.md`. All tests are isolated, deterministic, and runnable natively via standard `pytest`.

---

### 2. Test Design Methodologies

The test architecture is constructed using four formal software testing methodologies:

```
+-----------------------------------------------------------------------------+
|                            TEST DESIGN METHODOLOGY                          |
+-----------------------------------------------------------------------------+
| 1. Category-Partition Method (Ostrand & Balcer)                             |
|    - Systematic decomposition of functional parameters into equivalence     |
|      classes, boundary partitions, and error domains.                       |
| 2. Boundary Value Analysis (BVA)                                            |
|    - Systematic stress testing at exact upper, lower, and off-by-one limits  |
|      (0, 1, N-1, N, N+1, extreme capacity).                                 |
| 3. Pairwise Combinations (All-Pairs Testing)                                |
|    - Cross-subsystem combinatorial verification covering mutual             |
|      dependencies and interface contracts.                                 |
| 4. Real-World Application Scenarios                                         |
|    - End-to-end multi-step autonomous discovery cycles reflecting           |
|      full production execution pipelines.                                   |
+-----------------------------------------------------------------------------+
```

#### 2.1. Category-Partition Method
Each requirement (R1, R2, R3, R4) is decomposed into functional units, input categories, and parameter partitions:

| Requirement | Functional Unit | Input Category | Partitions |
|---|---|---|---|
| **R1: Branding & Stubs** | Kernel Statistical Engine | Two-sample t-test data | `valid binary group`, `multiclass group (>2)`, `single group`, `empty df`, `missing target` |
| **R1: Branding & Stubs** | AutoML File Output | Experiment ID & Results | `standard uuid`, `alphanumeric string`, `path traversal attempt (../)`, `empty id` |
| **R1: Branding & Stubs** | Class & Config Aliases | Module Exports | `modernized name`, `backward-compatible alias`, `standard env var`, `legacy env var` |
| **R2: Context Un-Choking** | Skill Injector | Asset Size & Code Examples | `empty asset`, `<2,000 chars`, `>4,000 chars`, `1 example`, `3 examples`, `5 examples`, `>5 examples` |
| **R2: Context Un-Choking** | Viz AI Coder | Column Count & JSON Size | `0 cols`, `10 cols`, `1,000 cols`, `1,001 cols`, `1,500 cols`, `sample JSON <=100K`, `sample JSON >100K` |
| **R2: Context Un-Choking** | Central Router | Serialized List Length | `empty list`, `10 items`, `200 items`, `500 items`, `nested structures` |
| **R3: Scaffolding Cleanup** | Core Persistence | Storage Backend | `SQLite WAL active`, `direct sqlite3 connection`, `no alembic dependency`, `no database.py dependency` |
| **R3: Scaffolding Cleanup** | Import Tree | Module Imports | `backend.tools`, `backend.core`, `backend.discovery`, `backend.orchestration`, `backend.epistemic` |
| **R3: Scaffolding Cleanup** | Configuration | Config Flags | `clean core flags`, `absence of dead jarvis/viz flags`, `llm_manager embedding contract` |
| **R4: Swarm & Math** | Swarm Concurrency | Task Queue & Worker State | `1 task`, `multiple parallel tasks`, `active_tasks tracking`, `worker checkout registration` |
| **R4: Swarm & Math** | Timeout Scavenger | Worker Elapsed Time | `<900s (healthy)`, `>900s (hung)`, `mixed healthy & hung workers` |
| **R4: Swarm & Math** | Epistemic Engine | Hypothesis Trajectory | `stagnant (>3 cycles)`, `decaying confidence`, `falsified hypothesis`, `causal-safe merge` |
| **R4: Swarm & Math** | Causal World Model | Graph Operations | `node creation`, `causal edge insertion`, `simulate intervention`, `safe rollback on delete` |
| **R4: Swarm & Math** | Sandboxed Execution | Python AST Payload | `pure math/data science AST`, `os.system / subprocess AST (blocked)`, `syntax error AST` |

#### 2.2. Boundary Value Analysis (BVA)
BVA targets the critical capacity constraints un-choked during the modernization:

1. **Columns Cap**:
   - Boundary at `1,000` columns: Test with 10, 999, 1000, 1001, and 1500 columns.
   - Assert: Prompt contains capped summary (`cols[:1000]`), and prompt text does not leak `df.columns` (Bug #12).
2. **Sample JSON Size**:
   - Boundary at `100,000` characters: Test with 10K, 99K, 100K, and 120K characters.
   - Assert: JSON within 100,000 chars is fully preserved; exceeds 100,000 chars truncated with clean marker.
3. **Stdout Capture**:
   - Boundary at `10,000` characters: Test with 1K, 9.9K, 10K, and 20K characters.
   - Assert: Up to 10,000 chars captured without runtime crash or buffer overflow.
4. **Skill Technical Assets**:
   - Boundary at `2,000` and `4,000` characters: Test with assets >4,000 chars (e.g. 5,000 to 10,000 chars).
   - Assert: Assets are not chopped at 2,000 chars and do NOT contain `[... truncated ...]` markers.
5. **List Serialization**:
   - Boundary at `10` and `200` items: Test with 15, 250, and 500 items.
   - Assert: Lists with 15 and 250 items are not capped to 10 items.
6. **Swarm Scavenger Timeout**:
   - Boundary at `900.0` seconds: Test with worker running at 899s vs 901s.
   - Assert: 899s worker is kept intact; 901s worker is cancelled and re-enqueued.

#### 2.3. Pairwise Combinations (All-Pairs Testing)
Pairwise verification guarantees that sub-systems communicate across modernized interface contracts without impedance mismatches:

| Pair # | Interaction Component A | Interaction Component B | Interface Verified |
|---|---|---|---|
| P1 | `skill_injector` | `viz_ai_coder` | Injected plotting skills supply context for high-capacity visual prompts |
| P2 | `central_router` | `ml_model_builder_tool` | Router dispatches spec to AutoML builder, verifies results dict & isolated paths |
| P3 | `swarm_manager` | `kernel` (hypothesis testing) | Concurrent workers execute parallel statistical tests without cross-task contamination |
| P4 | `world_model` | `epistemic_regulator` | Direct SQLite causal graph queried for hypothesis stagnation & belief auditing |
| P5 | `sandbox` | `epistemic / discovery` | AST validation enforces security policy before executing scientific verification code |
| P6 | `llm_manager` | `central_router` | Routing model fallback and configuration parameters interoperability |

#### 2.4. Real-World Application Scenarios
End-to-end integration scenarios mirroring full research campaigns:
- **Autonomous Discovery Cycle**: Hypothesis generation -> Causal graph node insertion -> Experiment specification -> Sandboxed execution & result capture -> Epistemic audit & confidence update.
- **High-Concurrency Multi-Worker Research Execution**: SwarmManager instantiating multiple workers, executing tasks through queue, streaming results, handling individual task errors, and maintaining peer health.
- **AutoML Discovery Pipeline**: Multi-algorithm model exploration with cross-validation and metric persistence in `results/experiments/{id}/`.
- **Publication Visualization Pipeline**: Multi-dimensional scientific dataset ingestion, structured statistical summary, Plotly figure code synthesis prompt generation, and format validation.

---

### 3. Test Suite Hierarchy (Tiers 1 to 4)

```
tests/e2e/
├── conftest.py                       # Test fixtures, mock environments, temp dir managers
├── test_tier1_feature_coverage.py    # Tier 1: Feature Coverage (R1, R2, R3, R4) [>=20 tests]
├── test_tier2_boundary_corner.py     # Tier 2: Boundary & Corner Cases [>=20 tests]
├── test_tier3_cross_feature.py       # Tier 3: Cross-Feature Combinations [>=10 tests]
└── test_tier4_real_world.py          # Tier 4: Real-World Scenarios [>=5 tests]
```

#### Tier 1: Feature Coverage Matrix (Minimum 5 per requirement)
- **R1: Theatrical Branding & Stub Elimination**
  1. `test_r1_kernel_hypothesis_test_interface`: Verifies `execute_hypothesis_test` (and alias) runs t-test.
  2. `test_r1_ml_model_builder_isolated_results_directory`: Verifies results saved strictly to `results/experiments/{id}/`.
  3. `test_r1_ml_model_builder_root_dump_prevention`: Verifies no `godzilla_sample_data.csv` or mock files in repo root.
  4. `test_r1_ml_builder_class_and_alias_exports`: Verifies `AutomatedMLBuilder`, `AutomatedMLForge`, `GodzillaMLForge`.
  5. `test_r1_central_router_naming_and_alias`: Verifies `CentralRouter` and `CentralRouterBeast` aliases & `get_router`.
  6. `test_r1_environment_variable_standardization`: Verifies `ULTRON_DEBUG_MODE` with legacy fallback.
- **R2: Context & Data Un-Choking**
  1. `test_r2_skill_injector_untruncated_technical_assets`: Verifies assets >4,000 chars without truncation markers.
  2. `test_r2_skill_injector_code_examples_capacity`: Verifies up to 5 code examples injected.
  3. `test_r2_skill_injector_subfile_limits`: Verifies surgical resource discovery supports >=3 subfiles.
  4. `test_r2_viz_ai_coder_column_cap_and_leak_prevention`: Verifies 1,000 column cap and prompt leak fix.
  5. `test_r2_viz_ai_coder_generous_sample_json_and_stdout`: Verifies 100K JSON and 10K stdout support.
  6. `test_r2_central_router_list_unchoking`: Verifies serialization does not cap lists to 10 items.
  7. `test_r2_immutable_directories_preserved`: Verifies `backend/skills/` and `templates/` intact.
- **R3: Dead Infrastructure & Scaffolding Cleanup**
  1. `test_r3_direct_sqlite_persistence_independent_of_alembic`: Verifies SQLite WAL persistence without alembic.
  2. `test_r3_clean_imports_across_core_packages`: Verifies no broken imports across all core modules.
  3. `test_r3_llm_manager_embedding_contract`: Verifies `EMBEDDING_MODEL` and `EMBEDDING_DIM` contract.
  4. `test_r3_socket_bridge_collaboration_independence`: Verifies socket bridge runs without `backend.collaboration`.
  5. `test_r3_config_sanitization`: Verifies config loads cleanly without dead jarvis/viz flags.
  6. `test_r3_model_pull_script_import_guard`: Verifies `pull_models.py` has main entry guard.
- **R4: Swarm, Core Engine & Mathematical Preservation**
  1. `test_r4_swarm_worker_signature_and_active_tasks`: Verifies `_worker` signature and active task registration.
  2. `test_r4_swarm_timeout_scavenger_isolates_hung_worker`: Verifies scavenger cancels only hung worker.
  3. `test_r4_epistemic_regulator_zero_token_audit`: Verifies deterministic rule-based hypothesis audits.
  4. `test_r4_world_model_causal_dag_and_intervention`: Verifies DAG traversal and simulated intervention.
  5. `test_r4_gnn_oracle_graph_representation_and_link_prediction`: Verifies GNN encoder and link prediction.
  6. `test_r4_sandboxed_execution_ast_security_and_execution`: Verifies AST security filters and execution.

---

### 4. Operational Guidelines & Test Execution

#### 4.1. Execution Commands
Run the complete E2E test suite:
```bash
python3 -m pytest tests/e2e/ -v
```

Run specific test tiers:
```bash
python3 -m pytest tests/e2e/test_tier1_feature_coverage.py -v
python3 -m pytest tests/e2e/test_tier2_boundary_corner.py -v
python3 -m pytest tests/e2e/test_tier3_cross_feature.py -v
python3 -m pytest tests/e2e/test_tier4_real_world.py -v
```

Verify native regression and unit suite:
```bash
python3 -m pytest scratch/tests/ scratch/test_temperature_fix.py -v
```

Syntax & Compilation gate:
```bash
python3 -m compileall -q -x 'document-skills' backend/
```

#### 4.2. Isolation & Anti-Pollution Mandate
- Tests MUST NOT generate files in the project root.
- Tests MUST use `tmp_path` or isolated directories inside `results/experiments/{id}/`.
- Any monkeypatched environment variables must be restored upon test teardown.
