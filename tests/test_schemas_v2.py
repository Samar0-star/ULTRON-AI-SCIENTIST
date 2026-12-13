# tests/test_schemas_v2.py
"""
Unit tests for ULTRON Mid-2027 structured output schemas.
Validates Pydantic serialization, field constraints, type enums,
and confidence thresholds designed for hallucination defense.
"""
import pytest
from pydantic import ValidationError

from backend.core.schemas.orchestration import (
    HypothesisUpdate,
    AnalysisResult,
    StrategicAudit,
    ConsensusVerdict,
    TaskDecomposition,
    RoutingDecision,
)
from backend.core.schemas.agents import (
    FactCheckResult,
    DocumentExtraction,
    MLCodeResult,
    SummaryResult,
    AnalysisOutput,
)
from backend.core.schemas.meta import (
    CognitiveModeDecision,
    NoveltyAssessment,
    TestabilityAssessment,
    StructuralImpactAssessment,
)

def test_hypothesis_update_valid():
    update = HypothesisUpdate(
        hypothesis_id="hyp_001",
        action="confirm",
        confidence=0.95,
        reason="Empirical p-value < 0.001 across all 2000 bootstrap iterations"
    )
    assert update.hypothesis_id == "hyp_001"
    assert update.action == "confirm"
    assert update.confidence == 0.95

def test_hypothesis_update_invalid_action():
    with pytest.raises(ValidationError):
        HypothesisUpdate(
            hypothesis_id="hyp_001",
            action="destroy_everything",  # Not in Literal
            reason="testing invalid"
        )

def test_hypothesis_update_confidence_bounds():
    with pytest.raises(ValidationError):
        HypothesisUpdate(
            hypothesis_id="hyp_001",
            action="refute",
            confidence=1.5,  # Exceeds 1.0
            reason="invalid confidence"
        )

def test_strategic_audit():
    audit = StrategicAudit(
        directive="PIVOT",
        confidence=0.88,
        reasoning="Local optima reached in classical density search",
        prune_targets=["task_12", "task_15"],
        pivot_suggestion="Investigate topological invariants"
    )
    assert audit.directive == "PIVOT"
    assert len(audit.prune_targets) == 2
    assert audit.pivot_suggestion is not None

def test_consensus_verdict():
    verdict = ConsensusVerdict(
        verdict="YES",
        confidence=0.92,
        dissenting_reasons=["Minority agent noted potential temperature confounder"]
    )
    assert verdict.verdict == "YES"
    assert len(verdict.dissenting_reasons) == 1

def test_fact_check_result():
    fc = FactCheckResult(
        verdict="verified",
        confidence=0.99,
        supporting_sources=["arXiv:2401.12345", "10.1038/s41586-024-00000"],
        explanation="Directly confirmed by independent experimental replication"
    )
    assert fc.verdict == "verified"
    assert len(fc.supporting_sources) == 2

def test_document_extraction():
    doc = DocumentExtraction(
        title="Scaling Laws for Neural Language Models",
        authors=["Kaplan et al."],
        methodology="Empirical power-law fitting across compute scales",
        key_findings=["Loss scales as a power-law with compute, dataset size, and parameter count"],
        statistical_results=[{"metric": "alpha_N", "value": 0.076}],
        limitations=["Evaluated primarily on autoregressive cross-entropy loss"]
    )
    assert doc.title.startswith("Scaling Laws")
    assert len(doc.key_findings) == 1

def test_cognitive_mode_decision():
    mode_dec = CognitiveModeDecision(
        mode="SNIPER_FOCUS",
        branching_factor=1,
        exploration_rate=0.1,
        confidence=0.91,
        reasoning="Key anomaly identified; isolating causal mechanism",
        search_depth_limit=7
    )
    assert mode_dec.mode == "SNIPER_FOCUS"
    assert mode_dec.branching_factor == 1

def test_cognitive_mode_decision_invalid_mode():
    with pytest.raises(ValidationError):
        CognitiveModeDecision(
            mode="CHAOS_MODE",  # Invalid
            reasoning="testing"
        )

def test_novelty_assessment():
    novelty = NoveltyAssessment(
        is_novel=True,
        novelty_score=0.85,
        confidence=0.82,
        closest_prior_work="Smith et al. 2023",
        divergence_description="Introduces non-Hermitian operator instead of standard Hamiltonian"
    )
    assert novelty.is_novel is True
    assert novelty.novelty_score == 0.85

def test_testability_assessment():
    testability = TestabilityAssessment(
        is_testable=True,
        testability_score=0.95,
        confidence=0.90,
        falsification_criteria="Falsified if anomalous Hall conductivity is zero within +- 0.05 e^2/h",
        required_data=["transverse_voltage", "magnetic_field", "sample_thickness"]
    )
    assert testability.is_testable is True
    assert len(testability.required_data) == 3
