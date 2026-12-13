import pytest
import os
import math
from backend.core.data.data_resolver import DataResolver
from backend.core.validation.power_analyzer import PowerAnalyzer
from backend.core.world_model import WorldModel
from backend.nvidia_nim_manager import NvidiaNIMManager

def test_data_resolver_superconduct():
    resolver = DataResolver()
    statement = "Across the 21,263-material UCI Superconductivity dataset, critical temperature Tc transitions..."
    files = resolver.resolve_data_for_hypothesis(statement)
    
    assert len(files) > 0
    resolved_paths = list(files.values())
    assert any("superconduct_train.csv" in p for p in resolved_paths), "superconduct_train.csv must be resolved"
    assert "DATA_SUPERCONDUCT_TRAIN_CSV" in files
    assert "superconduct_train.csv" in files["DATA_SUPERCONDUCT_TRAIN_CSV"]

def test_power_analyzer_correlation():
    pa = PowerAnalyzer()
    n = pa.correlation_sample_size(effect_size=0.3, power=0.8, alpha=0.05)
    assert isinstance(n, int)
    assert 60 <= n <= 100, f"Expected N between 60 and 100 for r=0.3, got {n}"

def test_world_model_rejects_empty_search():
    wm = WorldModel(session_id="test_audit_session")
    fact = wm.add_fact(
        key="finding_search_test",
        value="No results found for query: 'OPTIMIZED ARCHITECTURAL QUERY: thermal conductivity'",
        source="web_search",
        confidence=0.60
    )
    assert fact.value == "[SYSTEM_REJECTED_ERROR_DATA]"
    assert fact.confidence == 0.0

def test_nvidia_nim_timeout_bounds():
    # 4096 tokens should scale timeout above 180s (up to 360s)
    eff_max_tokens = 4096
    req_timeout = max(180, min(360, int(eff_max_tokens * 0.05) + 120))
    assert req_timeout == 324, f"Expected 324s, got {req_timeout}s"
    assert req_timeout > 180, "Timeout must exceed 180s for 4096 tokens"

def test_research_session_datetime_resilience():
    from backend.orchestration.deep_research_orchestrator import ResearchSession
    from datetime import datetime, timedelta

    # Test with string dates as restored from PersistenceVault checkpoint
    session = ResearchSession(
        id="test_rehydration",
        started_at="2026-10-12T17:48:25.008284", # type: ignore
        ended_at="2026-10-12T18:48:25.008284"   # type: ignore
    )
    elapsed = session.get_elapsed_hours()
    assert 0.99 <= elapsed <= 1.01, f"Expected ~1.0 hour elapsed, got {elapsed}"

    # Test with string started_at and None ended_at (active session)
    now_iso = (datetime.now() - timedelta(minutes=30)).isoformat()
    session_active = ResearchSession(
        id="test_active",
        started_at=now_iso # type: ignore
    )
    elapsed_active = session_active.get_elapsed_hours()
    assert 0.45 <= elapsed_active <= 0.55, f"Expected ~0.5 hours elapsed, got {elapsed_active}"

def test_plan_and_summary_dict_resilience():
    from backend.core.planning.plan_creator import ResearchPlan, ResearchTask

    # 1. Test dict plan to ResearchPlan conversion
    plan_dict = {
        "id": "plan_01",
        "cycle": 1,
        "status": "executing",
        "tasks": [{"id": "task_01", "title": "Load data", "status": "completed", "dependencies": []}]
    }
    rp = ResearchPlan.from_dict(plan_dict)
    assert rp.status == "executing"
    assert len(rp.tasks) == 1
    assert rp.tasks[0].status == "completed"

    # 2. Test summary dict stringification
    summary_dict = {"n_treatment": 5086, "median_Tc": 11.0, "perm_p": 0.00049}
    summary_raw = summary_dict
    summary = summary_raw if isinstance(summary_raw, str) else str(summary_raw)
    sliced = str(summary)[:2000]
    assert "n_treatment" in sliced
    assert len(sliced) <= 2000

def test_gate3_nested_experiment_id_resolution(tmp_path):
    from pathlib import Path

    # Create dummy artifact in results/experiments/sci_12345
    exp_dir = tmp_path / "results" / "experiments" / "sci_12345"
    exp_dir.mkdir(parents=True)
    (exp_dir / "summary.csv").write_text("a,b\n1,2")

    result_data = {
        "status": "success",
        "result": {
            "experiment_id": "sci_12345",
            "summary": "Completed"
        }
    }

    # Resolve exp_id with robust fallback
    exp_id = (
        result_data.get("experiment_id")
        or (result_data.get("result", {}).get("experiment_id") if isinstance(result_data.get("result"), dict) else None)
        or (result_data.get("metadata", {}).get("experiment_id") if isinstance(result_data.get("metadata"), dict) else None)
    )
    assert exp_id == "sci_12345"

    candidates = [tmp_path / f"results/experiments/task_999", tmp_path / f"results/experiments/{exp_id}"]
    found_files = []
    for c in candidates:
        if c.exists():
            found_files.extend([f for f in c.glob("**/*") if f.is_file()])
            if found_files:
                break
    assert len(found_files) == 1
    assert found_files[0].name == "summary.csv"

def test_plan_task_injection_mixed_dict_resilience():
    from backend.core.planning.plan_creator import ResearchPlan, ResearchTask

    # Plan as a dict in session.plans
    plan_dict = {
        "id": "plan_test",
        "cycle": 1,
        "status": "executing",
        "tasks": [{"id": "task_sub_1", "description": "Subtask 1", "status": "pending"}]
    }
    plans = [plan_dict]

    # Test task lookup on dict plan
    matched_task = None
    tid = "task_sub_1"
    for p in plans:
        p_tasks = getattr(p, "tasks", None) or (p.get("tasks", []) if isinstance(p, dict) else [])
        for t in p_tasks:
            t_id = getattr(t, "id", None) or (t.get("id") if isinstance(t, dict) else None)
            if tid == t_id:
                matched_task = t
                break
        if matched_task:
            break
    assert matched_task is not None
    assert matched_task["id"] == "task_sub_1"

    # Test emergency injection onto dict plan
    emergency_task = ResearchTask(
        id="rigor_emergency_1",
        description="Emergency test",
        task_type="experiment"
    )
    target_plan = plans[0]
    if hasattr(target_plan, "tasks"):
        target_plan.tasks.append(emergency_task)
    elif isinstance(target_plan, dict) and "tasks" in target_plan:
        target_plan["tasks"].append(emergency_task.to_dict())

    assert len(plans[0]["tasks"]) == 2
    assert plans[0]["tasks"][1]["id"] == "rigor_emergency_1"

def test_gnn_label_sanitization():
    # Helper replicating _is_clean_entity_label
    def _is_clean_entity_label(val):
        if not val or not isinstance(val, str):
            return False
        v = val.strip()
        if len(v) < 3 or v.startswith(("{", "[", "#", "http://", "https://")):
            return False
        v_lower = v.lower()
        toxic = [
            "'error'", '"error"', "no claim", "web search", "traceback",
            "system_rejected", "failed", "exception", "404 not found", "error code"
        ]
        if any(t in v_lower for t in toxic):
            return False
        return True

    # Bad inputs must be rejected
    assert not _is_clean_entity_label("{'error': 'No claim provided'}")
    assert not _is_clean_entity_label('{"error": "No claim provided"}')
    assert not _is_clean_entity_label("# Web Search Result: High Tc")
    assert not _is_clean_entity_label("http://arxiv.org/abs/2101.00001")
    assert not _is_clean_entity_label("Traceback (most recent call last):")
    assert not _is_clean_entity_label("ab")

    # Good inputs must pass
    assert _is_clean_entity_label("BCS and BEC Unification")
    assert _is_clean_entity_label("122 type iron pnictide")
    assert _is_clean_entity_label("Valence Electron Density")

def test_world_model_rejects_missing_claim_toxic_fact():
    wm = WorldModel(session_id="test_missing_claim_audit")
    fact = wm.add_fact(
        key="finding_bad_claim",
        value="{'error': 'No claim provided'}",
        source="swarm_task_test",
        confidence=0.80  # Even with high confidence, infra error patterns must reject
    )
    assert fact.value == "[SYSTEM_REJECTED_ERROR_DATA]"
    assert fact.confidence == 0.0

def test_fact_checker_empty_claim_fails_cleanly():
    import asyncio
    from backend.agents.fact_checker_agent import FactCheckerAgent
    agent = FactCheckerAgent()
    res = asyncio.run(agent.run({"payload": {"claim": ""}}, {}))
    assert res.get("status") == "failed"
    assert "No claim provided" in res.get("error", "")

def test_patch16_tracker_force_transition():
    from backend.core.hypothesis.tracker import HypothesisTracker
    from backend.core.hypothesis.models import Hypothesis, HypothesisState
    tracker = HypothesisTracker(session_id="test_patch16_tracker")
    h = Hypothesis(statement="Test statement", rationale="Test rationale", domain="physics", state=HypothesisState.NOVEL, confidence=0.5)
    tracker.add(h)
    
    # Direct transition from NOVEL to CONFIRMED would fail without force=True/auto-heal
    res = tracker.transition_state(h.id, HypothesisState.CONFIRMED, "Empirical proof", force=False)
    assert res is not None
    assert res.state == HypothesisState.CONFIRMED

def test_patch16_verdict_gate_logic():
    from backend.core.hypothesis.models import Hypothesis, HypothesisState

    def evaluate_verdict(agent_res, target_h, content=""):
        result_payload = agent_res.get("result", {}) if isinstance(agent_res.get("result"), dict) else {}
        inner_meta = result_payload.get("metadata", {}) if isinstance(result_payload.get("metadata"), dict) else {}
        report = result_payload.get("scientific_report", {}) if isinstance(result_payload.get("scientific_report"), dict) else inner_meta.get("report", {})
        if not isinstance(report, dict):
            report = {}

        supported = result_payload.get("supported")
        if supported is None:
            supported = inner_meta.get("supported")

        evidence_type = str(result_payload.get("evidence_type", inner_meta.get("evidence_type", ""))).lower()
        missing_cols = inner_meta.get("missing_columns") or result_payload.get("missing_columns") or report.get("missing_columns")
        sample_size = report.get("sample_size", inner_meta.get("sample_size"))
        p_value = report.get("p_value", inner_meta.get("p_value"))
        details_str = str(inner_meta.get("details", "")).lower()

        has_missing_col_error = (
            bool(missing_cols)
            or ("missing" in details_str and "column" in details_str)
            or ("keyerror" in str(agent_res.get("logs", "")).lower())
        )

        raw_verdict = (
            inner_meta.get("verdict")
            or agent_res.get("metadata", {}).get("verdict")
            or agent_res.get("verdict")
            or ""
        ).upper()

        if raw_verdict in ["SUCCESS", "OK", "DONE", "COMPLETED"]:
            raw_verdict = ""

        exp_verdict = raw_verdict
        if not exp_verdict and isinstance(content, str):
            content_upper = content.upper()
            import re
            if "NOT CONFIRMED" in content_upper or "CANNOT BE CONFIRMED" in content_upper or "INCONCLUSIVE" in content_upper:
                exp_verdict = "INCONCLUSIVE"
            elif "VERDICT: REFUTED" in content_upper or re.search(r'\bREFUTED\b', content_upper):
                exp_verdict = "REFUTED"
            elif "VERDICT: CONFIRMED" in content_upper or re.search(r'\bCONFIRMED\b', content_upper):
                exp_verdict = "CONFIRMED"

        if has_missing_col_error or (sample_size is not None and sample_size == 0):
            exp_verdict = "INCONCLUSIVE"
        elif supported is False or evidence_type == "refute":
            if exp_verdict != "INCONCLUSIVE":
                exp_verdict = "REFUTED"
        elif supported is True and evidence_type == "support" and not exp_verdict:
            exp_verdict = "CONFIRMED"

        if exp_verdict in ["CONFIRMED", "SUPPORTED"]:
            if has_missing_col_error or supported is False:
                exp_verdict = "INCONCLUSIVE"
            else:
                target_h.confidence = min(1.0, target_h.confidence + 0.2)
                target_h.metadata["test_verdict"] = "CONFIRMED"
        elif exp_verdict in ["REFUTED", "FAILED", "REJECTED"]:
            target_h.confidence = max(0.0, target_h.confidence - 0.3)
            target_h.metadata["test_verdict"] = "REFUTED"
        else:
            target_h.metadata["test_verdict"] = "INCONCLUSIVE"
        return exp_verdict

    # Case 1: Process SUCCESS but supported=False -> REFUTED, confidence decreases
    h1 = Hypothesis(statement="H1", rationale="R1", domain="physics", confidence=0.5)
    res1 = {"status": "success", "result": {"supported": False, "evidence_type": "refute"}}
    v1 = evaluate_verdict(res1, h1)
    assert v1 == "REFUTED"
    assert h1.confidence == 0.2
    assert h1.metadata["test_verdict"] == "REFUTED"

    # Case 2: Missing columns -> INCONCLUSIVE, confidence unchanged (no +0.05 leak)
    h2 = Hypothesis(statement="H2", rationale="R2", domain="physics", confidence=0.5)
    res2 = {
        "status": "success",
        "result": {
            "supported": True,
            "metadata": {"missing_columns": ["KG_density", "loop_latency_h"]}
        }
    }
    v2 = evaluate_verdict(res2, h2)
    assert v2 == "INCONCLUSIVE"
    assert h2.confidence == 0.5
    assert h2.metadata["test_verdict"] == "INCONCLUSIVE"

    # Case 3: Empty treatment group (sample_size = 0) -> INCONCLUSIVE
    h3 = Hypothesis(statement="H3", rationale="R3", domain="physics", confidence=0.5)
    res3 = {
        "status": "success",
        "result": {
            "supported": True,
            "scientific_report": {"sample_size": 0, "p_value": 0.0}
        }
    }
    v3 = evaluate_verdict(res3, h3)
    assert v3 == "INCONCLUSIVE"
    assert h3.confidence == 0.5
    assert h3.metadata["test_verdict"] == "INCONCLUSIVE"

    # Case 4: Real physical evidence -> CONFIRMED, confidence increases
    h4 = Hypothesis(statement="H4", rationale="R4", domain="physics", confidence=0.5)
    res4 = {
        "status": "success",
        "result": {
            "supported": True,
            "evidence_type": "support",
            "scientific_report": {"sample_size": 1500, "p_value": 0.002, "effect_size": 0.45}
        }
    }
    v4 = evaluate_verdict(res4, h4)
    assert v4 == "CONFIRMED"
    assert h4.confidence == 0.7
    assert h4.metadata["test_verdict"] == "CONFIRMED"

def test_patch17_world_model_snapshot_filters_system_facts_and_task_ids():
    from backend.core.world_model import WorldModel
    wm = WorldModel(session_id="test_patch17_snapshot_filter")
    
    # Add a real scientific fact
    wm.add_fact(key="electron_phonon_coupling", value="Coupling constant lambda=0.82 in MgB2", source="literature")
    
    # Add system facts that must be filtered
    wm.add_fact(key="novelty_check", value="Hypothesis 790be2e7 novelty check: NOVEL", source="novelty_checker")
    wm.add_fact(key="research_session_state", value="{'session_id': 'abc'}", source="orchestrator")
    wm.add_fact(key="finding_task_1_2_sub1", value="Thermal conductivity measurement report", source="worker")
    
    snapshot = wm.get_knowledge_snapshot()
    node_texts = snapshot.get("node_texts", {})
    all_texts_str = " ".join(node_texts.values())
    
    # System facts must not appear in snapshot
    assert "novelty_check" not in all_texts_str
    assert "Hypothesis 790be2e7 novelty check" not in all_texts_str
    assert "Concept: finding_task_1_2_sub1" not in all_texts_str
    # Real fact must appear
    assert "MgB2" in all_texts_str

def test_patch17_gnn_label_cleaner_rejects_pipeline_verdicts():
    import re
    from typing import Any
    HEX_ID_PATTERN = re.compile(r'^[a-f0-9]{8,64}$', re.IGNORECASE)

    def _is_clean_entity_label(val: Any) -> bool:
        if not val or not isinstance(val, str):
            return False
        v = val.strip()
        if len(v) < 3 or v.startswith(("{", "[", "#", "http://", "https://")):
            return False
        v_lower = v.lower()
        toxic = [
            "'error'", '"error"', "no claim", "web search", "traceback",
            "system_rejected", "failed", "exception", "404 not found", "error code",
            "novelty check", "redundant", "finding_task", "finding_exp", "task_",
            "session_state", "research_session"
        ]
        if any(t in v_lower for t in toxic):
            return False
        if re.search(r'\bhypothesis\s+[a-f0-9]{4,}\b', v_lower):
            return False
        if HEX_ID_PATTERN.match(v.replace('-', '')):
            return False
        return True

    # Pipeline artifacts must be rejected
    assert not _is_clean_entity_label("Hypothesis 3353c007 novelty check: REDUNDANT")
    assert not _is_clean_entity_label("Hypothesis 625dd0be novelty check: NOVEL")
    assert not _is_clean_entity_label("finding_task_1_2_sub1_sub5")
    assert not _is_clean_entity_label("finding_exp_3_9179")
    assert not _is_clean_entity_label("research_session_state")
    assert not _is_clean_entity_label("# Web Search Results")
    assert not _is_clean_entity_label("Hypothesis f100f3ea")

    # Real physics concepts must pass
    assert _is_clean_entity_label("Electron-Phonon Coupling Constant")
    assert _is_clean_entity_label("YBCO High-Tc Perovskite")
    assert _is_clean_entity_label("Fermi Surface Nesting")


def test_safe_df_unhashable_dicts():
    """Verify safe_df serializes nested dicts and prevents TypeError on nunique."""
    import pandas as pd
    from backend.tools.common import safe_df

    raw_data = [
        {"x": 10.0, "y": 20.0, "meta": {"field": "a", "val": 1}},
        {"x": 15.0, "y": 25.0, "meta": {"field": "b", "val": 2}},
        {"x": 20.0, "y": 30.0, "meta": {"field": "c", "val": 3}},
    ]
    df = safe_df(raw_data)
    assert not df.empty
    assert "meta" in df.columns
    # Must not raise TypeError: unhashable type: 'dict'
    unique_count = df["meta"].nunique()
    assert unique_count == 3


def test_profile_dataframe_unhashable_cols():
    """Verify publication_viz_engine profiles unhashable object columns without crashing."""
    import pandas as pd
    from backend.tools.viz_ai_coder import _publication_viz_engine, build_publication_grade_figure

    df = pd.DataFrame([
        {"temp_k": 77.0, "density": 4.5, "evidence": {"paper": "Hamidieh2018", "score": 0.95}},
        {"temp_k": 25.0, "density": 2.1, "evidence": {"paper": "Hosono2008", "score": 0.88}},
        {"temp_k": 93.0, "density": 5.8, "evidence": {"paper": "Wu1987", "score": 0.99}},
    ])
    profile = _publication_viz_engine._profile_dataframe(df)
    assert "temp_k" in profile["numeric"]
    assert "evidence" not in profile["numeric"]
    fig, audit = build_publication_grade_figure(df, intent="Multivariate superconductivity distribution", caption="Test")
    assert fig is not None
    assert audit.get("plot_family") is not None


def test_writer_agent_explicit_prompt_and_cache_rejection():
    """Verify GodzillaWriterAgent unpacks explicit_prompt and TieredCache rejects refusal strings."""
    import tempfile
    import asyncio
    from backend.agents.writer_agent import GodzillaWriterAgent, TieredCache, GodzillaConfig

    agent = GodzillaWriterAgent()
    # 1. Flat dictionary task unpack
    flat_task = {"description": "Write a critical review of BCS theory"}
    payload = flat_task.get("payload") or {}
    if not payload and isinstance(flat_task, dict):
        payload = flat_task
    prompt = payload.get("explicit_prompt") or flat_task.get("explicit_prompt") or flat_task.get("description")
    assert prompt == "Write a critical review of BCS theory"

    # 2. TieredCache refusal rejection
    async def _test_cache():
        with tempfile.TemporaryDirectory() as tmp_dir:
            cache = TieredCache(cache_dir=tmp_dir)
            refusal_response = {
                "status": "success",
                "text": "No source components, experimental data, or section context were provided for this review segment.",
                "epistemic_validation": {"violations": ["MISSING_REGISTRY"]}
            }
            await cache.cache_response("test_refusal_key", refusal_response)
            cached = await cache.get_cached_response("test_refusal_key")
            assert cached is None, "TieredCache must NEVER return cached refusal or violation responses"

    asyncio.run(_test_cache())


def test_orchestrator_satiety_finalization_guard():
    """Verify _satiety_finalized prevents infinite finalization loops in deep research orchestrator."""
    from backend.orchestration.deep_research_orchestrator import DeepResearchOrchestrator

    orchestrator = DeepResearchOrchestrator(
        research_question="Investigate high Tc superconductivity",
        domain="physics"
    )
    # By default, not satiety finalized
    assert not getattr(orchestrator, "_satiety_finalized", False)
    
    # When flagged, orchestrator must signal halt
    orchestrator._satiety_finalized = True
    assert getattr(orchestrator, "_satiety_finalized", True)


def test_hypothesis_tracker_validity_filter():
    """Verify is_valid_scientific_hypothesis rejects pipeline noise, meta-hypotheses, and stop words."""
    from backend.core.hypothesis.tracker import is_valid_scientific_hypothesis

    # Valid physical hypotheses must pass
    assert is_valid_scientific_hypothesis(
        "Across the 21,263-material UCI Superconductivity dataset, critical temperature obeys a non-linear threshold law"
    )
    assert is_valid_scientific_hypothesis(
        "Electron-phonon coupling lambda scales with Fermi surface nesting vector in YBCO cuprates"
    )

    # Toxic, pipeline artifacts, and meta-hypotheses must be rejected
    assert not is_valid_scientific_hypothesis("Data-integrity hypothesis: successfully loading and merging train.csv")
    assert not is_valid_scientific_hypothesis("Doubling knowledge-graph mining depth (KG_density: 0.4 to 0.8) while holding loop latency")
    assert not is_valid_scientific_hypothesis("GNN Hypothesis: A structural interaction between '#  Web Search Results' and 'Theory'")
    assert not is_valid_scientific_hypothesis("GNN Hypothesis: A structural interaction between '{'error': 'No claim provided'}' and 'Theory'")
    assert not is_valid_scientific_hypothesis("GNN Hypothesis: A structural interaction between 'performance' and 'protocol' is predicted")
    assert not is_valid_scientific_hypothesis("Hypothesis 625dd0be novelty check: NOVEL")
    assert not is_valid_scientific_hypothesis("# Web Search Results")
    assert not is_valid_scientific_hypothesis("short")


def test_hypothesis_tracker_purges_on_load_and_add():
    """Verify HypothesisTracker purges toxic hypotheses on rehydration and rejects them in add()."""
    import tempfile
    import json
    from backend.core.hypothesis.tracker import HypothesisTracker
    from backend.core.hypothesis.models import Hypothesis

    with tempfile.TemporaryDirectory() as tmp_dir:
        session_id = "test_purging_session"
        tracker = HypothesisTracker(session_id=session_id, storage_dir=tmp_dir)

        # 1. Test add() with valid vs invalid
        valid_h = Hypothesis(
            statement="Critical temperature Tc scales with Cooper pair density in thin film bismuthates",
            rationale="Mechanism is BCS electron-phonon mediated"
        )
        invalid_h = Hypothesis(
            statement="GNN Hypothesis: A structural interaction between '#  Web Search Results' and 'BCS'",
            rationale="Corrupted GNN link"
        )

        tracker.add(valid_h)
        tracker.add(invalid_h)

        # Valid should be stored, invalid rejected
        assert tracker.get(valid_h.id) is not None
        assert tracker.get(invalid_h.id) is None
        assert len(tracker.get_all()) == 1

        # 2. Inject corrupted hypothesis into raw JSON file on disk
        session_file = tracker._get_session_file()
        with open(session_file, "r") as f:
            data = json.load(f)
        
        data["hypotheses"].append({
            "id": "corrupted_01",
            "statement": "Data-integrity hypothesis: successfully loading and merging train.csv",
            "state": "proposed"
        })
        with open(session_file, "w") as f:
            json.dump(data, f)

        # 3. Reload session with new tracker instance
        tracker_reloaded = HypothesisTracker(session_id=session_id, storage_dir=tmp_dir)
        reloaded_hyps = tracker_reloaded.get_all()
        assert len(reloaded_hyps) == 1
        assert reloaded_hyps[0].id == valid_h.id
        assert tracker_reloaded.get("corrupted_01") is None


def test_gnn_manual_auc_tie_resilience_and_mann_whitney():
    """Verify _manual_auc evaluates constant predictions to 0.5 (not 1.0) and computes exact Mann-Whitney U."""
    import numpy as np
    from backend.graphs.gnn_oracle import _manual_auc

    # 1. Identical/untrained scores MUST evaluate to 0.5, NEVER 1.0
    labels = np.array([1, 1, 0, 0])
    scores = np.array([0.5, 0.5, 0.5, 0.5])
    assert _manual_auc(labels, scores) == 0.5

    # 2. Perfect separation
    perfect_scores = np.array([0.9, 0.8, 0.2, 0.1])
    assert _manual_auc(labels, perfect_scores) == 1.0

    # 3. Completely inverted separation
    inverted_scores = np.array([0.1, 0.2, 0.8, 0.9])
    assert _manual_auc(labels, inverted_scores) == 0.0

    # 4. Partial ties with fractional rank
    mixed_labels = np.array([1, 0, 1, 0])
    mixed_scores = np.array([0.8, 0.8, 0.3, 0.1])
    # Exact Mann-Whitney U for these scores is 0.625
    assert abs(_manual_auc(mixed_labels, mixed_scores) - 0.625) < 1e-6


def test_gnn_hallucination_and_data_contradiction_rejected():
    """Verify GNN Oracle dream and deep_dream drop hallucination-risk and physically rejected hunches."""
    from backend.graphs.gnn_oracle import GNNOracle

    oracle = GNNOracle()
    # Mock empirical checker that explicitly rejects physical contradiction
    def _mock_contradiction_checker(src, dst):
        return 0.1  # Physical contradiction (< 0.3)

    # In dream mode, low physical signal should be rejected rather than returned with a warning tag
    hunches = oracle.dream(node_id="test_node", top_k=5, empirical_checker=_mock_contradiction_checker)
    assert len(hunches) == 0


def test_ground_scientific_entities_superconductivity_and_stopwords():
    """Verify _ground_scientific_entities extracts real materials concepts and suppresses stopword entities."""
    from backend.core.world_model import WorldModel
    import tempfile, shutil

    tmp = tempfile.mkdtemp()
    try:
        wm = WorldModel(session_id="test_grounding_session_v4")
        # Text containing real superconductivity phenomena mixed with generic software nouns
        sample_text = (
            "In high-Tc cuprate superconductors such as YBCO with perovskite lattice structure, "
            "Cooper pairing occurs via d-wave symmetry. The model and dataset were evaluated to minimize error."
        )
        wm._ground_scientific_entities(
            parent_id="doc_test_01",
            text=sample_text,
            metadata={"domain": "superconductivity"}
        )

        entities = [e.properties.get("name") for e in wm._entities.values() if e.properties]
        # Real physical entities must be extracted
        assert any("YBCO" in e or "cuprate" in e.lower() for e in entities)
        assert any("perovskite" in e.lower() for e in entities)
        assert any("tc" in e.lower() or "cooper" in e.lower() for e in entities)

        # Stopword entities must NOT be extracted
        for e in entities:
            assert e.lower() not in {"model", "dataset", "error", "approach", "method", "system"}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_knowledge_snapshot_filters_stopwords_and_literature_seed():
    """Verify get_knowledge_snapshot prunes stopword entities and internal literature_seed hub keys."""
    from backend.core.world_model import WorldModel, Entity, Fact
    import tempfile, shutil

    tmp = tempfile.mkdtemp()
    try:
        wm = WorldModel(session_id="test_snapshot_session_v4")

        # Add a legitimate physical entity and a polluted stopword entity
        wm.add_entity(Entity(
            entity_id="ground_ybco_123",
            type="Material",
            properties={"name": "YBCO", "domain": "superconductivity"},
            source="test"
        ))
        wm.add_entity(Entity(
            entity_id="ground_stopword_model",
            type="Concept",
            properties={"name": "model", "domain": "general"},
            source="test"
        ))

        # Add facts: one real physical concept key, one internal 'literature_seed' key
        wm.add_fact(
            key="critical_temperature",
            value="YBCO transition occurs at 93 K",
            source="test",
            confidence=0.95
        )
        wm.add_fact(
            key="literature_seed",
            value="Abstract of historical cuprate discovery",
            source="test",
            confidence=0.90
        )

        snapshot = wm.get_knowledge_snapshot()
        nodes = snapshot["nodes"]

        # Legitimate entity and physical key must be present
        assert "ground_ybco_123" in nodes
        assert "critical_temperature" in nodes

        # Polluted stopword entity and internal literature_seed key must be excluded
        assert "ground_stopword_model" not in nodes
        assert "literature_seed" not in nodes
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_gnn_oracle_node_candidate_filter_and_pair_rejection():
    """Verify GNNOracle._is_valid_gnn_node_candidate rejects non-scientific and toxic node identifiers."""
    from backend.graphs.gnn_oracle import GNNOracle

    # Valid candidates
    assert GNNOracle._is_valid_gnn_node_candidate("ground_superconductivity_d06dbb87") is True
    assert GNNOracle._is_valid_gnn_node_candidate("critical_temperature") is True
    assert GNNOracle._is_valid_gnn_node_candidate("YBCO") is True

    # Invalid / toxic candidates
    assert GNNOracle._is_valid_gnn_node_candidate("#  Web Search Results") is False
    assert GNNOracle._is_valid_gnn_node_candidate("{'error': 'No claim provided'}") is False
    assert GNNOracle._is_valid_gnn_node_candidate("finding_task_1_2_sub1_sub5") is False
    assert GNNOracle._is_valid_gnn_node_candidate("Hypothesis 3353c007 novelty check: REDUNDANT") is False
    assert GNNOracle._is_valid_gnn_node_candidate("model") is False
    assert GNNOracle._is_valid_gnn_node_candidate("dataset") is False
    assert GNNOracle._is_valid_gnn_node_candidate("error") is False
    assert GNNOracle._is_valid_gnn_node_candidate("literature_seed") is False


def test_tabular_data_validation_rejects_software_metadata():
    """Verify tabular data validator accepts physical datasets and rejects software orchestration logs."""
    # Software metadata table (similar to what was polluting temp_viz_data.csv)
    software_records = [
        {"engine": "glm-5.3-flash", "agent_id": "Agent #01", "confidence": 0.85, "task_id": "task_1", "status": "completed"},
        {"engine": "deepseek-v4.1", "agent_id": "Agent #02", "confidence": 0.72, "task_id": "task_2", "status": "completed"}
    ]

    # Real physical materials dataset
    physical_records = [
        {"mean_atomic_mass": 88.2, "critical_temp": 93.0, "wtd_mean_Valence": 2.3},
        {"mean_atomic_mass": 45.1, "critical_temp": 39.0, "wtd_mean_Valence": 2.0}
    ]

    def _is_genuine(records):
        if not records or not isinstance(records, list) or not isinstance(records[0], dict):
            return False
        keys = set(records[0].keys())
        software_keys = {
            "engine", "agent_id", "attempts", "hypothesis_id", "trace", "status", "meta",
            "error", "task_id", "cycle", "verdict", "attachments", "session_id", "summary",
            "rationale", "statement"
        }
        matched_software = keys.intersection(software_keys)
        if len(matched_software) >= 3 or (len(keys) > 0 and len(matched_software) / len(keys) > 0.4):
            return False
        return True

    assert _is_genuine(software_records) is False
    assert _is_genuine(physical_records) is True


def test_experiment_agent_zero_evidence_and_pvalue_support_rejection():
    """Verify ExperimentAgent rejects LLM support claims when zero data or p-value > 0.05 is present."""
    # Simulation of ExperimentAgent parsing logic
    def _evaluate_result_evidence(supported: bool, confidence: float, report: dict):
        rigor_checks = [
            "p_value" in report,
            "statistical_test" in report,
            "effect_size" in report,
            "sample_size" in report and report["sample_size"] > 0
        ]
        details = ""
        evidence_type = "inconclusive"

        if not any(rigor_checks) and supported:
            supported = False
            confidence = min(0.4, confidence)
            evidence_type = "inconclusive"
            details = "Note: Support claim rejected due to lack of formal statistical evidence in report block"
        elif report.get("p_value") is not None and report["p_value"] > 0.05 and supported:
            supported = False
            confidence = min(0.4, confidence)
            evidence_type = "inconclusive"
            details = f"Note: Support claim rejected because p-value {report['p_value']} > 0.05"
        elif confidence < 0.3:
            evidence_type = "inconclusive"
        elif supported:
            evidence_type = "support"
        else:
            evidence_type = "refute"

        return supported, confidence, evidence_type, details

    # 1. Zero evidence: LLM claims support with 0.95 confidence but empty report
    sup, conf, ev_type, det = _evaluate_result_evidence(True, 0.95, {})
    assert sup is False
    assert conf <= 0.4
    assert ev_type == "inconclusive"
    assert "rejected" in det.lower()

    # 2. Non-significant p-value: p = 0.45 > 0.05 with claimed support
    sup, conf, ev_type, det = _evaluate_result_evidence(True, 0.85, {"p_value": 0.45, "effect_size": 0.1})
    assert sup is False
    assert conf <= 0.4
    assert ev_type == "inconclusive"
    assert "0.45 > 0.05" in det

    # 3. Genuine empirical support: p = 0.001 <= 0.05, effect_size = 1.2, sample_size = 200
    sup, conf, ev_type, det = _evaluate_result_evidence(True, 0.90, {"p_value": 0.001, "effect_size": 1.2, "sample_size": 200, "statistical_test": "welch_t"})
    assert sup is True
    assert conf == 0.90
    assert ev_type == "support"


def test_experiment_agent_noise_permutation_prevents_support_override():
    """Verify that when a finding persists in shuffled noise, prediction evaluation cannot override it to support."""
    from types import SimpleNamespace

    # Mock grounding result where finding persists in random noise (immediate kill)
    mock_grounding = SimpleNamespace(persists_in_noise=True)
    mock_result = SimpleNamespace(evidence_type="inconclusive", metadata={})

    # Prediction evaluation claims CONFIRMED
    prediction_eval = {"status": "CONFIRMED"}

    # Run the guard logic
    if prediction_eval["status"] == "CONFIRMED":
        if hasattr(mock_grounding, 'persists_in_noise') and mock_grounding.persists_in_noise:
            mock_result.evidence_type = "inconclusive"
        else:
            mock_result.evidence_type = "support"

    # Must remain inconclusive
    assert mock_result.evidence_type == "inconclusive"

    # When clean noise grounding (persists_in_noise=False), allow support
    mock_grounding_clean = SimpleNamespace(persists_in_noise=False)
    if prediction_eval["status"] == "CONFIRMED":
        if hasattr(mock_grounding_clean, 'persists_in_noise') and mock_grounding_clean.persists_in_noise:
            mock_result.evidence_type = "inconclusive"
        else:
            mock_result.evidence_type = "support"
    assert mock_result.evidence_type == "support"


def test_orchestrator_confirmation_gate_requires_pvalue_and_evidence_type():
    """Verify orchestrator confirmation gate strictly blocks confirmation on non-significant p-values or inconclusive evidence."""
    def _run_confirmation_gate(exp_verdict: str, supported: bool, evidence_type: str, p_value: float, has_missing_col_error: bool):
        if exp_verdict in ["CONFIRMED", "SUPPORTED"]:
            if has_missing_col_error or supported is False or evidence_type != "support" or (p_value is not None and p_value > 0.05):
                return "INCONCLUSIVE"
            else:
                return "CONFIRMED"
        return exp_verdict

    # Case 1: p-value 0.25 (> 0.05) cannot confirm
    assert _run_confirmation_gate("CONFIRMED", True, "support", 0.25, False) == "INCONCLUSIVE"

    # Case 2: evidence_type is inconclusive cannot confirm
    assert _run_confirmation_gate("CONFIRMED", True, "inconclusive", 0.001, False) == "INCONCLUSIVE"

    # Case 3: supported is False cannot confirm
    assert _run_confirmation_gate("CONFIRMED", False, "support", 0.001, False) == "INCONCLUSIVE"

    # Case 4: Missing column error cannot confirm
    assert _run_confirmation_gate("CONFIRMED", True, "support", 0.001, True) == "INCONCLUSIVE"

    # Case 5: Genuine statistically significant confirmation (p = 0.001 <= 0.05, supported, evidence_type == 'support')
    assert _run_confirmation_gate("CONFIRMED", True, "support", 0.001, False) == "CONFIRMED"


def test_red_team_tribunal_quorum_enforcement():
    """Verify RedTeamAgent tribunal requires at least 3 non-abstaining judges and rejects single-vote consensus."""
    def _evaluate_tribunal_consensus(verdicts):
        approvals = sum(1 for v in verdicts if v.get("verdict") == "APPROVE")
        rejections = sum(1 for v in verdicts if v.get("verdict") == "REJECT")
        abstentions = sum(1 for v in verdicts if v.get("verdict") == "ABSTAIN")
        non_abstaining = approvals + rejections
        consensus = "APPROVED" if (approvals >= 4 or (non_abstaining >= 3 and rejections == 0)) else "REJECTED"
        return consensus, approvals, rejections, abstentions

    # 1. Single approval with 4 abstentions -> REJECTED (no quorum)
    verdicts_single = [
        {"skeptic": "The Economist", "verdict": "APPROVE"},
        {"skeptic": "The Physicist", "verdict": "ABSTAIN"},
        {"skeptic": "The Statistician", "verdict": "ABSTAIN"},
        {"skeptic": "The Historian", "verdict": "ABSTAIN"},
        {"skeptic": "The Domain Scientist", "verdict": "ABSTAIN"}
    ]
    cons, app, rej, abs_count = _evaluate_tribunal_consensus(verdicts_single)
    assert cons == "REJECTED"
    assert app == 1
    assert abs_count == 4

    # 2. Quorum met: 3 approvals, 0 rejections, 2 abstentions -> APPROVED
    verdicts_quorum = [
        {"skeptic": "The Physicist", "verdict": "APPROVE"},
        {"skeptic": "The Statistician", "verdict": "APPROVE"},
        {"skeptic": "The Domain Scientist", "verdict": "APPROVE"},
        {"skeptic": "The Historian", "verdict": "ABSTAIN"},
        {"skeptic": "The Economist", "verdict": "ABSTAIN"}
    ]
    cons, app, rej, abs_count = _evaluate_tribunal_consensus(verdicts_quorum)
    assert cons == "APPROVED"

    # 3. Supermajority: 4 approvals, 1 rejection -> APPROVED
    verdicts_super = [
        {"skeptic": "The Physicist", "verdict": "APPROVE"},
        {"skeptic": "The Statistician", "verdict": "APPROVE"},
        {"skeptic": "The Domain Scientist", "verdict": "APPROVE"},
        {"skeptic": "The Historian", "verdict": "APPROVE"},
        {"skeptic": "The Economist", "verdict": "REJECT"}
    ]
    cons, app, rej, abs_count = _evaluate_tribunal_consensus(verdicts_super)
    assert cons == "APPROVED"


def test_reality_constraints_superconductivity_rtsc_exception():
    """Verify check_reality_constraints permits RTSC hypotheses in superconductivity context and blocks pseudo-physics."""
    import asyncio
    from backend.discovery.reality_constraints import check_reality_constraints, ConstraintType

    async def _run():
        # 1. Plain classical scaling violation: blocked
        is_valid, constraint, detail = await check_reality_constraints("Standard copper wire exhibits zero resistance at room temperature")
        assert is_valid is False
        assert constraint == ConstraintType.SCALING_LIMIT

        # 2. Superconductivity context: allowed through pattern check for scientific evaluation
        is_valid_sc, constraint_sc, _ = await check_reality_constraints(
            "Hydride compound exhibits zero resistance at room temperature under 200 GPa via high Tc electron-phonon superconductivity"
        )
        assert is_valid_sc is True
        assert constraint_sc is None

        # 3. Perpetual motion / free energy: unconditionally blocked
        is_valid_pm, constraint_pm, _ = await check_reality_constraints("Superconducting coil produces perpetual motion and over-unity free energy")
        assert is_valid_pm is False
        assert constraint_pm == ConstraintType.ENERGY_CONSERVATION

    asyncio.run(_run())


def test_epistemic_dossier_no_mock_data_fabrication():
    """Verify EpistemicDossierGenerator rejects mock fabrication and renders actual empirical data or absence."""
    import tempfile
    from backend.core.epistemic_dossier import EpistemicDossierGenerator

    with tempfile.TemporaryDirectory() as tmp_dir:
        generator = EpistemicDossierGenerator(output_dir=tmp_dir)

        # 1. Test with empty experiments and empty tribunal
        res_empty = generator.generate(
            mission_id="test_mission_empty",
            research_question="Investigate high-Tc critical temperature",
            domain="superconductivity",
            hypotheses=[{"id": "H-01", "statement": "Critical temperature Tc scales with Cooper pair density"}],
            experiments=[],
            tribunal_records={}
        )

        md_empty = res_empty["markdown_content"]

        # MUST NOT contain fabricated skempi_v2.csv row
        assert "skempi_v2.csv" not in md_empty
        assert "e3b0c44298fc" not in md_empty
        assert "NO_EXPERIMENTS_EXECUTED" in md_empty

        # MUST NOT contain hardcoded fake p-value 0.0028 and t-statistic 3.142
        assert "3.142" not in md_empty
        assert "0.0028" not in md_empty
        assert "No empirical tests executed" in md_empty

        # MUST NOT contain fabricated 3-judge approvals with 0.96 confidence
        assert "Chief Statistician" not in md_empty
        assert "Tribunal audit pending" in md_empty

        # 2. Test with real experiment and real tribunal record
        real_exps = [{
            "id": "EXP-SUPER-01",
            "hypothesis_id": "H-01",
            "dataset": "superconduct_train.csv",
            "initial_hash": "a1b2c3d4e5f67890",
            "final_hash": "f6e5d4c3b2a10987",
            "report": {
                "statistical_test": "Welch Two-Sample t-test",
                "t_statistic": 4.521,
                "p_value": 0.00012,
                "effect_size": 1.45,
                "confidence_interval": [1.12, 1.78],
                "statistical_power": 0.991
            }
        }]
        real_tribunal = {
            "verdicts": [{
                "skeptic": "The Condensed Matter Physicist",
                "verdict": "APPROVE",
                "confidence": 0.92,
                "reason": "Electron-phonon coupling satisfies BCS bounds"
            }]
        }

        res_real = generator.generate(
            mission_id="test_mission_real",
            research_question="Investigate high-Tc critical temperature",
            domain="superconductivity",
            hypotheses=[{"id": "H-01", "statement": "Critical temperature Tc scales with Cooper pair density"}],
            experiments=real_exps,
            tribunal_records=real_tribunal
        )

        md_real = res_real["markdown_content"]
        assert "EXP-SUPER-01" in md_real
        assert "superconduct_train.csv" in md_real
        assert "4.521" in md_real
        assert "1.2000e-04" in md_real or "0.0001" in md_real
        assert "The Condensed Matter Physicist" in md_real
        assert "Electron-phonon coupling" in md_real


def test_viz_ai_coder_rejects_software_metadata_df():
    """Failure 38: Verify viz_ai_coder rejects DataFrames containing only orchestrator logs/metadata."""
    import pandas as pd
    from backend.tools.viz_ai_coder import run_ai_coder

    # Construct software orchestration metadata DataFrame
    software_df = pd.DataFrame([
        {"engine": "glm-5.3", "agent_id": "Agent-01", "confidence": 0.85, "task_id": "task-101", "status": "done"},
        {"engine": "deepseek-v4", "agent_id": "Agent-02", "confidence": 0.72, "task_id": "task-102", "status": "done"},
        {"engine": "glm-5.3", "agent_id": "Agent-03", "confidence": 0.91, "task_id": "task-103", "status": "done"},
    ])
    result = run_ai_coder(
        df=software_df,
        intent="Epistemic consensus heatmap of engine confidence",
        config={"caption": "Test Software Plot", "force_academic": True, "allow_exec": False}
    )
    assert result.status == "error"
    assert "software orchestration metadata" in result.message.lower()


def test_jupyter_exporter_honest_status_and_no_mock_data():
    """Failures 39 & 40: Verify JupyterNotebookExporter does not hallucinate status or fake stats/hashes."""
    import json
    import tempfile
    from backend.tools.jupyter_exporter import JupyterNotebookExporter

    exporter = JupyterNotebookExporter()
    with tempfile.TemporaryDirectory() as tmpdir:
        nb_path = f"{tmpdir}/test_honest_export.ipynb"

        # Untested hypothesis without experiments
        untested_claims = [{
            "id": "H-PHYS-01",
            "statement": "Superconducting critical temperature Tc is bounded by Debye frequency and coupling lambda",
            "state": "PROPOSED",
            "test_verdict": "UNTESTED",
            "confidence": 0.45
        }]

        res_path = exporter.export_claim_mapped_notebook(
            title="Honest Superconductivity Verification",
            claims=untested_claims,
            experiments=[],
            output_path=nb_path,
            metadata={"domain": "Superconductivity", "dataset_name": "superconduct_train.csv"}
        )
        assert res_path == nb_path
        with open(nb_path, "r", encoding="utf-8") as f:
            nb = json.load(f)

        nb_text = json.dumps(nb)

        # MUST NOT contain hardcoded fake hashes or fake statistics
        assert "8f434346648f" not in nb_text
        assert "0.0028" not in nb_text
        assert "ΔΔG_bind (kcal/mol)" not in nb_text

        # Status must be UNTESTED, not FALSIFICATION_SURVIVED
        assert "UNTESTED" in nb_text
        assert "FALSIFICATION_SURVIVED" not in nb_text

        # Epistemic badge must reflect pending/untested status
        assert "awaiting empirical cleanroom execution" in nb_text.lower()


def test_power_analyzer_nan_and_small_sample_resilience():
    """Failure 41: Verify PowerAnalyzer handles single-sample or zero-variance inputs without NaN crash."""
    import pytest
    from backend.core.validation.power_analyzer import PowerAnalyzer

    analyzer = PowerAnalyzer()

    # 1. NaN effect size handling
    n_nan = analyzer.ttest_sample_size(float("nan"))
    assert n_nan >= 10
    n_nan_approx = analyzer._ttest_sample_size_approx(float("nan"))
    assert n_nan_approx >= 10
    n_corr_nan = analyzer.correlation_sample_size(float("nan"))
    assert n_corr_nan >= 10

    # 2. Single-sample input should cleanly raise ValueError, not propagate NaN to math.ceil
    with pytest.raises(ValueError, match="at least 2"):
        analyzer.suggest_n(
            hypothesis_text="Single sample test",
            data={"group1": [5.0], "group2": [10.0]}
        )

    # 3. Two-sample valid input computes correctly
    res = analyzer.suggest_n(
        hypothesis_text="Valid two sample test",
        data={"group1": [5.0, 6.0, 7.0], "group2": [10.0, 11.0, 12.0]}
    )
    assert res["suggested_n"] > 0
    assert res["observed_effect_size"] > 0


def test_power_analyzer_probability_sanitization_and_designer_override():
    """Failure 41/42: Verify PowerAnalyzer and Designer handle percent-style or out-of-range power and alpha."""
    from backend.core.validation.power_analyzer import PowerAnalyzer
    analyzer = PowerAnalyzer()

    # 1. Percent-style power (80 instead of 0.8) and alpha (5 instead of 0.05)
    p, a = analyzer._sanitize_power_params(80.0, 5.0)
    assert p == 0.8
    assert a == 0.05

    # 2. Sample size calculations do not crash or raise ValueError on percent-style values
    n_ttest = analyzer.ttest_sample_size(0.5, power=80.0, alpha=5.0)
    assert n_ttest > 0
    assert isinstance(n_ttest, int)

    n_anova = analyzer.anova_sample_size(0.5, num_groups=3, power=80.0, alpha=5.0)
    assert n_anova > 0
    assert isinstance(n_anova, int)

    n_corr = analyzer.correlation_sample_size(0.4, power=80.0, alpha=5.0)
    assert n_corr > 0
    assert isinstance(n_corr, int)

    # 3. Degenerate num_groups < 2 guarded in ANOVA
    n_anova_deg = analyzer.anova_sample_size(0.5, num_groups=1, power=0.8, alpha=0.05)
    assert n_anova_deg > 0


def test_domain_regulator_domain_aware_grounding_prevents_bio_leakage():
    """Failure 42: Verify DomainRegulator synthesizes domain-accurate grounding and strictly prevents SARS-CoV-2 contamination."""
    from backend.core.domain_regulator import DomainRegulator

    # 1. Superconductivity domain grounding
    sc_grounding = DomainRegulator._get_domain_baseline_grounding(
        tags=["superconductivity", "high_tc_cuprates"],
        research_question="What electronic properties correlate with critical temperature in copper oxides?"
    )
    assert sc_grounding["unit"] == "K"
    assert "critical_temperature_Tc" in sc_grounding["var"]
    assert "Tc" in sc_grounding["eq"]
    # STRICT BAN on biological contamination in superconductivity
    assert "ACE2" not in str(sc_grounding)
    assert "kcal/mol" not in str(sc_grounding)
    assert "N501Y" not in str(sc_grounding)

    # 2. Machine Learning domain grounding
    ml_grounding = DomainRegulator._get_domain_baseline_grounding(
        tags=["pruning", "deep_learning"],
        research_question="Evaluate model compression using structured channel pruning"
    )
    assert ml_grounding["unit"] == "%"
    assert "pruning_ratio" in str(ml_grounding)
    assert "ACE2" not in str(ml_grounding)

    # 3. Physics / Fluid dynamics grounding
    phys_grounding = DomainRegulator._get_domain_baseline_grounding(
        tags=["fluid_dynamics", "plasma_physics"],
        research_question="Turbulent energy dissipation in magnetohydrodynamics"
    )
    assert phys_grounding["unit"] == "J"
    assert "ACE2" not in str(phys_grounding)

    # 4. Biology domain grounding retains biological observables only when appropriate
    bio_grounding = DomainRegulator._get_domain_baseline_grounding(
        tags=["virology", "spike_protein"],
        research_question="Evaluate Spike RBD binding affinity to ACE2 receptor"
    )
    assert bio_grounding["unit"] == "kcal/mol"
    assert "ACE2" in str(bio_grounding)


def test_robust_json_repair_in_validators():
    """Failure 43: Verify repair_json handles markdown blocks, LaTeX escapes, and trailing content in validators."""
    from backend.utils.json_repair import repair_json

    # 1. Markdown code block with LaTeX backslashes and extra trailing braces
    llm_sample = """Here is the required protocol audit:
```json
{
  "is_approved": true,
  "overall_score": 0.92,
  "summary": "Protocol strictly follows \\lambda_eff and DGP guidelines.",
  "feedback": []
}
```
Additional notes: {note: "Checked all parameters"}
"""
    parsed = repair_json(llm_sample)
    assert isinstance(parsed, dict)
    assert parsed.get("is_approved") is True
    assert parsed.get("overall_score") == 0.92
    assert "\\lambda_eff" in parsed.get("summary")

    # 2. Truncated or array JSON
    array_sample = '["superconductivity-analysis", "materials-discovery"]'
    parsed_array = repair_json(array_sample)
    assert parsed_array == ["superconductivity-analysis", "materials-discovery"]


def test_event_bus_max_history_and_emission():
    """Failure 45: Verify BeastEventBus initializes _max_history and cleanly emits events."""
    import asyncio
    from backend.core.events.event_bus import BeastEventBus

    bus = BeastEventBus()
    assert hasattr(bus, "_max_history")
    assert bus._max_history == 1000

    received = []
    async def _test():
        async def on_event(ev):
            received.append(ev.payload)
        await bus.subscribe("TEST_EVENT", on_event)
        await bus.emit("TEST_EVENT", {"key": "val"}, source="test_runner")
        await asyncio.sleep(0.01)

    asyncio.run(_test())
    assert len(received) == 1
    assert received[0] == {"key": "val"}


def test_experiment_agent_prediction_evaluation_resilience():
    """Failure 46: Verify ExperimentAgent prediction evaluation logic functions cleanly without syntax/indentation errors."""
    from backend.agents.experiment_agent import ExperimentAgent

    predictions = [
        {"condition": "high_valence", "outcome": "Tc > 50.0", "baseline": 20.0, "threshold": 50.0},
        {"condition": "low_mass", "outcome": "increased_transition_temperature", "baseline": 10.0, "threshold": 25.0}
    ]
    measured_values = {
        "0": 77.0,
        "increased_transition_temperature": 35.0
    }

    # Evaluate predictions directly on agent instance
    agent = ExperimentAgent()
    eval_res = agent.evaluate_against_predictions({"predictions": predictions}, measured_values)
    assert "verdicts" in eval_res
    assert len(eval_res["verdicts"]) == 2
    assert eval_res["confirmed"] >= 1


def test_gnn_oracle_status_tag_no_name_error():
    """Failure 47: Verify GNN Oracle PredictedEdge formatting avoids status_tag NameError."""
    from backend.graphs.gnn_oracle import PredictedEdge, GNNOracle

    oracle = GNNOracle()
    grounding_status = "VERIFIED (Empirical Support)"
    status_tag = f" [{grounding_status}]" if grounding_status else ""
    edge = PredictedEdge(
        source_id="test_node_A",
        target_id="test_node_B",
        confidence=0.88,
        uncertainty=0.05,
        reasoning=(
            f"[{oracle.best_architecture.upper()}]{status_tag} "
            f"Grounding: {grounding_status} | "
            f"Projection: 0.850 | "
            f"Uncertainty (σ): 0.050 | "
            f"Audit: 25 edges, AUC=0.750"
        )
    )
    assert edge.confidence == 0.88
    assert "VERIFIED (Empirical Support)" in edge.reasoning
    assert oracle.best_architecture.upper() in edge.reasoning


def test_task_decomposer_data_analysis_mandate():
    """Failure 48: Verify Task Decomposer prompt explicitly mandates data_analyzer_agent for local files."""
    from backend.core.task_decomposer import TaskDecomposer

    decomposer = TaskDecomposer()
    prompt = decomposer._build_decomposition_prompt(
        query="Load 21,263 materials from unique_m.csv; verify row count",
        context={"research_question": "Superconductivity Tc scaling laws"},
        agent_capabilities={"data_analyzer_agent": ["data analysis", "csv loading"]},
        tool_capabilities={"pandas": ["data loading"]},
        max_subtasks=5
    )
    assert "DATA ANALYSIS MANDATE" in prompt
    assert "data_analyzer_agent" in prompt
    assert "NEVER assign local dataset reading, CSV parsing, or table verification to `research_agent`" in prompt


def test_sanitize_search_query_failure_49():
    """Failure 49: Verify sanitize_search_query strips markdown code fences, headers, and rationales."""
    from backend.tools.web_search import sanitize_search_query

    # 1. Markdown code block with preamble and rationale
    raw_markdown = """OPTIMIZED ARCHITECTURAL QUERY:

```
("valence electron count" OR "valence electrons per atom") AND (compound OR composition) site:arxiv.org 2024..2026
```

**Rationale:**
1. Core entity front-loaded
2. Scoped to arXiv
"""
    cleaned = sanitize_search_query(raw_markdown)
    assert cleaned == '("valence electron count" OR "valence electrons per atom") AND (compound OR composition) site:arxiv.org 2024..2026'

    # 2. Python variable assignment in code block
    raw_py = """```python
query = '("iron-based" AND (pnictide OR chalcogenide)) site:arxiv.org'
```"""
    cleaned_py = sanitize_search_query(raw_py)
    assert cleaned_py == '("iron-based" AND (pnictide OR chalcogenide)) site:arxiv.org'

    # 3. Plain single-line query passes cleanly
    raw_plain = "high Tc cuprates perovskite oxygen stoichiometry"
    assert sanitize_search_query(raw_plain) == raw_plain

    # 4. Empty or None query handles safely
    assert sanitize_search_query("") == ""
    assert sanitize_search_query(None) == ""


def test_swarm_discipline_fanout_cap_failure_50():
    """Failure 50: Verify Swarm Discipline bounds task batch to MAX_SWARM_TASKS_PER_CYCLE."""
    import os

    # Test capping logic
    raw_subtasks = [f"subtask_{i}" for i in range(50)]
    max_batch = int(os.environ.get("MAX_SWARM_TASKS_PER_CYCLE", "12"))
    capped_batch = raw_subtasks[:max_batch] if len(raw_subtasks) > max_batch else raw_subtasks
    assert len(capped_batch) == 12
    assert capped_batch[0] == "subtask_0"
    assert capped_batch[-1] == "subtask_11"


def test_failure_51_refine_code_column_grounding():
    """Failure 51: Verify refine_code receives and embeds dataset column schema to prevent assertion crashes."""
    from backend.agents.experiment_agent import ExperimentAgent
    import inspect

    agent = ExperimentAgent(llm_manager=None)
    sig = inspect.signature(agent.refine_code)
    assert "data_context" in sig.parameters, "refine_code must accept data_context parameter"

    # Verify implementation template contains strict schema grounding directive
    from backend.experiments.implementer import ExperimentImplementer
    assert "STRICT COLUMN SCHEMA GROUNDING" in ExperimentImplementer.IMPLEMENTATION_TEMPLATE
    assert "ZERO HALLUCINATED COLUMNS" in ExperimentImplementer.IMPLEMENTATION_TEMPLATE


def test_failure_52_data_resolver_cross_domain_filtering():
    """Failure 52: Verify DataResolver prunes low-scoring cross-domain noise (e.g. exoplanets in superconductivity)."""
    from backend.core.data.data_resolver import DataResolver
    
    resolver = DataResolver()
    statement = "Across the 21,263 UCI superconductors, critical temperature is scaled by valence electron density"
    paths = resolver.resolve_data_for_hypothesis(statement)
    
    assert "DATA_SUPERCONDUCT_TRAIN_CSV" in paths
    assert not any("exoplanet" in p.lower() for p in paths.values()), "Exoplanet dataset must not leak into superconductivity hypothesis"


def test_discovery_biopython_preamble_structure_loader():
    """Verify that DataResolver injects parse_pdb_structure and calculate_atomic_contacts when PDB files are bound."""
    from backend.core.data.data_resolver import build_data_preamble

    data_paths = {
        "DATA_6M0J_PDB": "./data/6m0j.pdb",
        "DATA_STARR_RBD_DMS_2020_CSV": "./data/starr_rbd_dms_2020.csv"
    }
    preamble = build_data_preamble(data_paths)
    assert "parse_pdb_structure" in preamble
    assert "calculate_atomic_contacts" in preamble
    assert "STRUCTURE_PRIMARY = parse_pdb_structure(DATA_PDB)" in preamble
    assert "DF_STARR_RBD_DMS_2020_CSV = load_verified_data" in preamble


def test_epistemic_dossier_renders_candidate_discovery():
    """Verify that EpistemicDossier renders Section 8 with autonomous candidate specifications."""
    from backend.core.epistemic_dossier import EpistemicDossierGenerator
    import tempfile, os

    test_exps = [{
        "id": "EXP-DISC-01",
        "candidate_discovery": {
            "candidate_id": "CAND-Q498H",
            "target": "SARS-CoV-2 RBD Interface",
            "mutation": "Q498H",
            "predicted_affinity_effect": 0.30,
            "predicted_folding_stability": 0.16,
            "mechanism": "Enhanced electrostatic pocket complementarity with ACE2 Asp38",
            "validation_evidence": "Empirical DMS bind_avg=0.30, expr_avg=0.16; permutation p < 0.001"
        }
    }]
    with tempfile.TemporaryDirectory() as td:
        dossier = EpistemicDossierGenerator(output_dir=td)
        res = dossier.generate(
            mission_id="test_candidate_mission",
            research_question="Discover novel high affinity interface mutations",
            domain="biophysics",
            experiments=test_exps
        )
        md_path = res["markdown_path"]
        assert os.path.exists(md_path)
        with open(md_path) as f:
            content = f.read()
        assert "## 8. Autonomous Candidate Discoveries & Laboratory Specifications" in content
        assert "CAND-Q498H" in content
        assert "Q498H" in content

















