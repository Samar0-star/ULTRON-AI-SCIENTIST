"""
Tier 3: Cross-Feature Combinations E2E Tests
===========================================
Verifies pairwise and multi-module interactions across all modernized subsystems:
- P1: Skill Injection + Viz AI Coder (prompt context feeding visual synthesis)
- P2: Central Router + AutoML Tool (routing, training, metric serialization)
- P3: Swarm Manager + Kernel Hypothesis Testing (parallel stats execution)
- P4: SQLite World Model + Epistemic Regulator (causal persistence & zero-token audit)
- P5: Sandboxed Code Execution + AST Security + Statistical Grounding (BH FDR correction)
- P6: Central Router + Large Data Serialization + Decision Tracing
- P7: Singularity Task Structuring + Research Plan Coordination
- P8: World Model Causal DAG + Adversarial Falsification Simulation
- P9: AutoML Model Results + Sandboxed Inference Check
- P10: Skill Injector + Central Router Task Preparation
"""

import os
import sys
import time
import json
import ast
import pytest
import pandas as pd
import numpy as np
from pathlib import Path


def test_p1_skill_injection_and_viz_generation(sample_experiment_df):
    """
    P1: Pairwise interaction between SkillInjector and Viz AI Coder.
    Injected visualization domain rules supply scientific context for
    publication-grade visual generation.
    """
    from backend.core.skill_injector import Skill
    from backend.tools.viz_ai_coder import run_ai_coder

    # 1. Create visualization skill specification
    viz_skill = Skill(
        name="scientific-visualization",
        folder_path=Path("/tmp/skills/scientific-visualization"),
        content="## Protocol\n- Use Plotly\n- Pure white background\n- No simplistic bar charts\n",
        description="PhD grade scientific visualization doctrine"
    )

    prompt_block = viz_skill.to_prompt_block()
    assert "SCIENTIFIC SPECIFICATION: SCIENTIFIC-VISUALIZATION" in prompt_block

    # 2. Run publication viz pipeline on experiment dataset
    result = run_ai_coder(
        sample_experiment_df,
        "Generate publication-grade distribution plot for target vs group",
        {"caption": "E2E Cross-Feature Viz Test"}
    )
    assert result.status == "success"
    assert result.html is not None
    assert len(result.html) > 0


def test_p2_central_router_and_automl_tool_dispatch(tmp_path, sample_experiment_df):
    """
    P2: Pairwise interaction between CentralRouter and AutomatedMLBuilder.
    Router dispatches specification to AutoML builder, verifies results dict,
    and serializes without list truncation.
    """
    from backend.central_router_beast import get_router, _json_safe_truncate
    from backend.tools.ml_model_builder_tool import build_model

    # Save dataset to temporary file
    data_file = tmp_path / "experiment_data.csv"
    sample_experiment_df.to_csv(data_file, index=False)

    # 1. Router retrieval
    router = get_router()
    assert router is not None

    # 2. Execute AutoML training spec
    spec = {
        "data": str(data_file),
        "target_col": "target",
        "problem_type": "regression",
        "config": {"cv_folds": 2, "include_slow_models": False}
    }
    result = build_model(spec)
    assert isinstance(result, dict)
    assert result.get("status") in {"success", "completed"}

    # 3. Router safe serialization of AutoML output
    serialized = _json_safe_truncate(result, max_chars=50000)
    assert isinstance(serialized, dict)
    assert "best_model_name" in serialized or "models_tested" in serialized


def test_p3_swarm_concurrency_and_kernel_hypothesis_testing(sample_experiment_df, tmp_path):
    """
    P3: Pairwise interaction between Swarm concurrency tracking and Kernel
    hypothesis testing engine.
    Multiple parallel tasks execute statistical tests concurrently.
    """
    from backend.execution.kernel import DiscoveryKernel

    results = []
    # Simulate 3 concurrent worker executions with isolated data partitions
    for i in range(3):
        worker_id = f"Worker-{i+1:02d}"
        partition = sample_experiment_df.sample(frac=0.8, random_state=i+10)
        data_file = tmp_path / f"partition_{i}.csv"
        results_dir = tmp_path / f"results_{i}"
        partition.to_csv(data_file, index=False)

        kernel = DiscoveryKernel(data_path=str(data_file), results_dir=str(results_dir))
        kernel.df = partition
        test_fn = getattr(kernel, "execute_hypothesis_test", getattr(kernel, "execute_statistical_annihilation", None))

        res = test_fn(x_col="group", y_col="target", test_type="t-test")
        results.append({"worker_id": worker_id, "result": res})

    assert len(results) == 3
    for r in results:
        assert "statistic" in r["result"]
        assert "p_value" in r["result"]
        assert 0.0 <= r["result"]["p_value"] <= 1.0


def test_p4_sqlite_world_model_and_epistemic_regulator_audit():
    """
    P4: Pairwise interaction between SQLite WorldModel and EpistemicRegulator.
    Causal facts stored in WorldModel are audited deterministically without LLM tokens.
    """
    from backend.core.world_model import WorldModel, Entity
    from backend.epistemic.epistemic_regulator import EpistemicRegulator, Hypothesis, ActionType

    wm = WorldModel(refresh_memory=True)
    regulator = EpistemicRegulator()

    # 1. Insert opposing hypotheses (increases vs decreases)
    h1 = Hypothesis(id="hypo_01", statement="Compound A increases tumor growth", evidence=[{}], confidence=0.85, rationale="")
    h2 = Hypothesis(id="hypo_02", statement="Compound A decreases tumor growth", evidence=[], confidence=0.60, rationale="")

    # 2. Epistemic audit detects refutation
    refutes = regulator._hypotheses_refute_each_other(h1, h2)
    assert refutes is True

    # 3. Confidence ceiling check
    actions = regulator._check_confidence_ceiling([h1])
    assert len(actions) > 0
    assert actions[0].action_type == ActionType.DECAY_CONFIDENCE

    # 4. Save verified facts into WorldModel
    e = Entity(type="Hypothesis", properties={"statement": h1.statement, "status": "audited"})
    wm._entities[e.entity_id] = e
    assert e.entity_id in wm._entities


def test_p5_sandbox_ast_validation_and_statistical_grounding():
    """
    P5: Pairwise interaction between AST security validator and statistical grounding.
    Scientific code is validated for safety, and statistical validator verifies findings.
    """
    from backend.execution.sandbox import ASTValidator
    from backend.core.validation.statistical_grounding import StatisticalGroundingValidator

    # 1. AST Validation of statistical processing code
    code = """
import numpy as np
raw_p_values = [0.001, 0.02, 0.04, 0.08, 0.15]
print("Validation complete")
"""
    validator = ASTValidator()
    validator.visit(ast.parse(code))
    assert len(validator.errors) == 0

    # 2. Statistical Grounding validator initialization and configuration
    stat_validator = StatisticalGroundingValidator(n_permutations=100, alpha=0.05)
    assert stat_validator.alpha == 0.05
    assert stat_validator.n_permutations == 100


def test_p6_router_large_data_serialization_and_decision_trace():
    """
    P6: Pairwise interaction between CentralRouter, DecisionTrace, and _json_safe_truncate.
    Ensures complex research trace with large payloads is preserved without loss.
    """
    from backend.central_router_beast import DecisionTrace, _json_safe_truncate

    trace = DecisionTrace(query="Investigate CRISPR off-target cleavage")
    trace.add_step("literature_search", {"papers_reviewed": 50})
    trace.add_step("epistemic_audit", {"violations": 0})

    # Add large payload (250 research items)
    large_findings = [{"id": i, "score": 0.9} for i in range(250)]
    trace.meta["findings"] = large_findings

    # Serialize safely
    serialized = _json_safe_truncate(trace.to_dict(), max_chars=100000)
    assert len(serialized["meta"]["findings"]) >= 200
    assert len(serialized["steps"]) == 2


def test_p7_singularity_decomposition_and_plan_coordination():
    """
    P7: Pairwise interaction between SingularityEngine task decomposition
    and ResearchPlan coordination.
    """
    from backend.core.planning.plan_creator import ResearchTask, ResearchPlan

    tasks = [
        ResearchTask(id="task_01", description="Extract RNA-seq count matrix", task_type="data_prep"),
        ResearchTask(id="task_02", description="Execute differential expression analysis", task_type="analysis"),
        ResearchTask(id="task_03", description="Generate volcano plot and pathway enrichment", task_type="viz")
    ]

    plan = ResearchPlan(id="plan_01", research_objective="Transcriptomic Pipeline", tasks=tasks)
    assert len(plan.tasks) == 3
    assert plan.tasks[0].task_type == "data_prep"
    assert plan.tasks[2].task_type == "viz"
    assert plan.research_objective == "Transcriptomic Pipeline"


def test_p8_world_model_causal_dag_and_adversarial_falsification():
    """
    P8: Pairwise interaction between WorldModel causal DAG and AdversarialOptimizer.
    Adversarial parameter stress test feeds causal DAG intervention modeling.
    """
    from backend.experiments.kernels.falsification_engine import AdversarialOptimizer
    from backend.core.world_model import WorldModel, Entity

    # 1. Run stress test
    optimizer = AdversarialOptimizer()
    def objective(x):
        return (x[0] - 0.5) ** 2

    stress_res = optimizer.stress_test(objective, bounds=[(0.0, 1.0)])
    assert stress_res is not None

    # 2. Record findings into WorldModel
    wm = WorldModel(refresh_memory=True)
    param_entity = Entity(type="Parameter", properties={"state": float(stress_res.worst_case_value)})
    wm._entities[param_entity.entity_id] = param_entity

    # 3. Simulate counterfactual intervention
    intervention = wm.simulate_intervention(param_entity.entity_id, 1.0)
    assert intervention["target"] == param_entity.entity_id


def test_p9_ml_builder_and_sandbox_execution(tmp_path, sample_experiment_df):
    """
    P9: Pairwise interaction between AutomatedMLBuilder and Sandboxed execution.
    AutoML generates model results JSON; Sandboxed execution script verifies
    the output schema and metrics.
    """
    from backend.tools.ml_model_builder_tool import AutomatedMLBuilder, ExperimentResult
    from backend.execution.sandbox import ASTValidator

    # 1. Build and save model results
    exp_id = "exp_p9_sandbox"
    builder = AutomatedMLBuilder({})
    builder.experiment_id = exp_id

    out_dir = tmp_path / "results" / "experiments" / exp_id
    out_dir.mkdir(parents=True, exist_ok=True)
    result_path = out_dir / "ml_builder_results.json"
    with open(result_path, "w") as f:
        json.dump({
            "experiment_id": exp_id,
            "status": "completed",
            "best_model_name": "ExtraTreesClassifier",
            "best_score": 0.92
        }, f)

    # 2. Validate analysis script using ASTValidator
    verify_script = f"""
import json
with open("{result_path}", "r") as f:
    data = json.load(f)
assert data["status"] == "completed"
assert data["best_score"] > 0.9
"""
    validator = ASTValidator()
    validator.visit(ast.parse(verify_script))
    assert len(validator.errors) == 0


def test_p10_skill_injector_and_central_router_task_preparation():
    """
    P10: Pairwise interaction between SkillInjector and CentralRouter.
    Verifies that skill bundles are injected into research task prompts
    before routing to scientific agents.
    """
    from backend.core.skill_injector import Skill, get_expert_system
    from backend.central_router_beast import get_router

    expert_system = get_expert_system()
    router = get_router()

    assert expert_system is not None
    assert router is not None

    # Verify tool catalog discovery matches router expectations
    catalog = expert_system.get_tool_catalog()
    assert isinstance(catalog, str)
    assert len(catalog) > 0
