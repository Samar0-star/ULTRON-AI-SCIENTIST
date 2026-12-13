#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests for ULTRON Terminal UI & CLI Dashboard
"""

import time
import pytest
from backend.ui.terminal_dashboard import (
    UltronDashboardState,
    UltronTerminalDashboard,
    AgentRecord,
    HypothesisRecord,
    EpistemicEventRecord,
    DashboardLogHandler
)
import logging


def test_dashboard_state_initialization():
    state = UltronDashboardState(
        mission_id="test-mission-01",
        prompt="Investigate binding kinetics",
        domain="biology",
        mode="discovery",
        runtime_hours=8.0,
        max_parallel=6
    )
    assert state.mission_id == "test-mission-01"
    assert state.domain == "biology"
    assert state.mode == "discovery"
    assert state.runtime_hours == 8.0
    assert state.max_parallel == 6
    assert "00h" in state.get_elapsed_str()
    assert ("08h" in state.get_remaining_str() or "07h 59m" in state.get_remaining_str())


def test_agent_spawning_and_numbering():
    state = UltronDashboardState(
        mission_id="test-mission-02",
        prompt="Design neural architecture",
        domain="ml",
        mode="research",
        runtime_hours=4.0,
        max_parallel=4
    )
    dash = UltronTerminalDashboard(state, force_stream=True)
    
    # Spawn first agent
    a1 = dash.register_agent_spawn("Agent-001", "task-101", "Search arXiv for ViT attention pruning")
    assert a1.agent_num == 1
    assert a1.worker_id == "Agent-001"
    assert a1.role == "LiteratureHarvester"
    assert a1.status == "RUNNING"
    assert state.total_spawned == 1

    # Spawn second agent
    a2 = dash.register_agent_spawn("Agent-002", "task-102", "Load skempi_v2.csv and filter binding affinity")
    assert a2.agent_num == 2
    assert a2.worker_id == "Agent-002"
    assert a2.role == "BiophysicalModeler"
    assert state.total_spawned == 2

    # Update status
    dash.update_agent_status("Agent-001", "COMPLETED", "30 papers parsed")
    assert a1.status == "COMPLETED"
    assert a1.result_preview == "30 papers parsed"
    assert state.completed_tasks == 1


def test_epistemic_regulator_and_hypothesis_tracking():
    state = UltronDashboardState(
        mission_id="test-mission-03",
        prompt="Hypothesis testing",
        domain="physics",
        mode="discovery",
        runtime_hours=6.0,
        max_parallel=5
    )
    dash = UltronTerminalDashboard(state, force_stream=True)

    # Record hypothesis
    dash.record_hypothesis(
        hyp_id="H-01",
        statement="Plasma beta limits correlate with triangularity",
        confidence=0.65,
        status="IN_TESTING",
        welch_z=1.20,
        equation="beta_N = I_p / (a * B_0)"
    )
    assert "H-01" in state.hypotheses
    h = state.hypotheses["H-01"]
    assert h.confidence == 0.65
    assert h.welch_z == 1.20
    assert h.status == "IN_TESTING"

    # Epistemic event
    dash.record_epistemic_event(
        action_type="WELCH_Z_CONFLICT",
        target_id="H-01",
        details="Significant divergence detected",
        welch_z=2.88
    )
    assert len(state.epistemic_events) == 1
    assert state.epistemic_events[0].action_type == "WELCH_Z_CONFLICT"
    assert state.epistemic_events[0].welch_z == 2.88

    # Update hypothesis upon surviving falsification
    dash.record_hypothesis(
        hyp_id="H-01",
        statement="Plasma beta limits correlate with triangularity",
        confidence=0.92,
        status="FALSIFICATION_SURVIVED",
        welch_z=0.31
    )
    assert h.confidence == 0.92
    assert h.status == "FALSIFICATION_SURVIVED"


def test_thinking_and_log_handler():
    state = UltronDashboardState(
        mission_id="test-mission-04",
        prompt="Test thinking",
        domain="chemistry",
        mode="discovery",
        runtime_hours=2.0,
        max_parallel=2
    )
    dash = UltronTerminalDashboard(state, force_stream=True)
    
    dash.set_thinking("Analyzing Gibbs free energy landscape...", "THERMODYNAMICS")
    assert state.current_phase == "THERMODYNAMICS"
    assert "Gibbs" in state.current_thinking

    # Test DashboardLogHandler
    handler = DashboardLogHandler(dash)
    logger = logging.getLogger("test_logger_ultron")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    logger.info("[SEED] Successfully committed 25 facts to World Model.")
    assert state.facts_harvested >= 25
    assert state.current_phase == "KNOWLEDGE_HARVEST"


def test_render_components_generate_valid_rich_objects():
    state = UltronDashboardState(
        mission_id="test-mission-05",
        prompt="Test rich layouts",
        domain="biology",
        mode="discovery",
        runtime_hours=5.0,
        max_parallel=3
    )
    dash = UltronTerminalDashboard(state, force_stream=True)

    header = dash.render_header()
    assert header is not None

    thinking = dash.render_thinking_bar()
    assert thinking is not None

    fleet = dash.render_swarm_fleet()
    assert fleet is not None

    epistemic = dash.render_epistemic_regulator()
    assert epistemic is not None

    layout = dash.render_layout()
    assert layout is not None


def test_experimentation_cleanroom_and_pow():
    state = UltronDashboardState(
        mission_id="test-mission-06",
        prompt="Verify binding mutation",
        domain="biology",
        mode="discovery",
        runtime_hours=4.0,
        max_parallel=4
    )
    dash = UltronTerminalDashboard(state, force_stream=True)

    dash.record_experiment(
        exp_id="EXP-01",
        hyp_id="H-01",
        dataset="skempi_v2.csv",
        shape="(1420, 18)",
        ast_check="PASS",
        initial_hash="e3b0c44298fc1c14",
        final_hash="8f9b2d1033a1e2f9",
        p_val=0.00021,
        cohens_d=0.684,
        ci="[0.42, 0.95]",
        status="POW_VERIFIED"
    )

    assert "EXP-01" in state.experiments
    exp = state.experiments["EXP-01"]
    assert exp.p_value == 0.00021
    assert exp.cohens_d == 0.684
    assert exp.ast_check == "PASS"
    assert state.pow_verifications == 1
    assert state.experiments_executed == 1

    cleanroom = dash.render_experiment_cleanroom()
    assert cleanroom is not None


def test_gnn_oracle_and_tribunal():
    state = UltronDashboardState(
        mission_id="test-mission-07",
        prompt="Topological link prediction",
        domain="biology",
        mode="discovery",
        runtime_hours=6.0,
        max_parallel=4
    )
    dash = UltronTerminalDashboard(state, force_stream=True)

    dash.update_gnn_oracle(
        nodes=142,
        edges=384,
        auc=0.892,
        predictions=["Lys417-Asp30 electrostatic salt-bridge predicted"]
    )
    assert state.gnn.active_nodes == 142
    assert state.gnn.active_edges == 384
    assert state.gnn.link_pred_auc == 0.892
    assert len(state.gnn.dream_predictions) == 1

    dash.update_tribunal(
        hyp_id="H-01",
        stat_vote="APPROVED",
        phys_vote="APPROVED",
        skeptic_vote="APPROVED",
        noise_survival=0.94,
        verdict="APPROVED"
    )
    assert "H-01" in state.tribunal
    t = state.tribunal["H-01"]
    assert t.statistician_vote == "APPROVED"
    assert t.noise_survival == 0.94

    gnn_trib_table = dash.render_gnn_and_tribunal()
    assert gnn_trib_table is not None


def test_plan_task_recording():
    state = UltronDashboardState(
        mission_id="test-mission-08",
        prompt="Strategic plan decomposition",
        domain="physics",
        mode="discovery",
        runtime_hours=5.0,
        max_parallel=4
    )
    dash = UltronTerminalDashboard(state, force_stream=True)

    dash.record_plan_task(
        task_id="TASK-01",
        title="Parse plasma boundary parameters",
        assigned_agent="DataResolver",
        dependencies="None",
        status="COMPLETED",
        feasibility="APPROVED"
    )
    dash.record_plan_task(
        task_id="TASK-02",
        title="Formulate magnetohydrodynamic Hamiltonian",
        assigned_agent="PlanCreator",
        dependencies="TASK-01",
        status="IN_PROGRESS",
        feasibility="APPROVED"
    )

    assert len(state.plan_tasks) == 2
    assert state.plan_tasks[0].task_id == "TASK-01"
    assert state.plan_tasks[0].status == "COMPLETED"
    assert state.plan_tasks[1].dependencies == "TASK-01"

    table = dash.render_plan_tasks()
    assert table is not None


def test_render_cycle_progress_bar_and_thinking_stream():
    state = UltronDashboardState(
        mission_id="test-mission-09",
        prompt="Test progress bar",
        domain="chemistry",
        mode="discovery",
        runtime_hours=10.0,
        max_parallel=4
    )
    state.current_cycle = 5
    state.max_cycles = 25
    dash = UltronTerminalDashboard(state, force_stream=True)

    pct = state.get_cycle_progress_percent()
    assert pct == 20.0
    bar_str = state.get_cycle_progress_bar_str(width=20)
    assert "█" in bar_str
    assert "░" in bar_str

    prog_panel = dash.render_cycle_progress_bar()
    assert prog_panel is not None

    dash.set_thinking("Deriving potential energy manifold...", "HYPOTHESIS_FORMATION", "HypothesisGenerator")
    assert state.stage_index == 3
    assert state.active_agent == "HypothesisGenerator"
    assert len(state.thinking_stream) == 1

    stage_panel = dash.render_stage_and_thinking()
    assert stage_panel is not None


def test_render_active_stage_content_transitions():
    state = UltronDashboardState(
        mission_id="test-mission-10",
        prompt="Test phasic transitions",
        domain="biology",
        mode="discovery",
        runtime_hours=8.0,
        max_parallel=4
    )
    dash = UltronTerminalDashboard(state, force_stream=True)

    # Phase 1: Knowledge Seed
    dash.set_active_stage(1, "KNOWLEDGE_SEED", "LiteratureHarvester")
    content_p1 = dash.render_active_stage_content()
    assert content_p1 is not None

    # Phase 2: Plan
    dash.set_active_stage(2, "STRATEGIC_PLANNING", "PlanCreator")
    content_p2 = dash.render_active_stage_content()
    assert content_p2 is not None

    # Phase 3: Hypothesis
    dash.set_active_stage(3, "HYPOTHESIS_FORMATION", "HypothesisGenerator")
    content_p3 = dash.render_active_stage_content()
    assert content_p3 is not None

    # Phase 4: Swarm
    dash.set_active_stage(4, "SWARM_EXPERIMENTATION", "ExperimentAgent")
    content_p4 = dash.render_active_stage_content()
    assert content_p4 is not None

    # Phase 5: GNN
    dash.set_active_stage(5, "GNN_TRIBUNAL_AUDIT", "GNNOracle")
    content_p5 = dash.render_active_stage_content()
    assert content_p5 is not None

    # Phase 6: Epistemic
    dash.set_active_stage(6, "EPISTEMIC_SYNTHESIS", "EpistemicRegulator")
    content_p6 = dash.render_active_stage_content()
    assert content_p6 is not None


def test_survivor_tier_and_discovery_orchestrator_integration():
    state = UltronDashboardState(
        mission_id="test-mission-11",
        prompt="Test survivor tier",
        domain="biology",
        mode="discovery",
        runtime_hours=12.0,
        max_parallel=6
    )
    dash = UltronTerminalDashboard(state, force_stream=True)
    handler = DashboardLogHandler(dash)
    logger = logging.getLogger("test_discovery_logger")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    logger.info("[SURVIVOR TIER] Promoted: resilient -> structural (Rigor: 0.92, Attacks: 4)")
    assert state.survivor_tier == "STRUCTURAL"

    metrics = dash.render_metrics_bar()
    assert metrics is not None

