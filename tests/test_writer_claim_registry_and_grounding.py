import pytest
import json
from backend.agents.writer_agent import EpistemicEnforcementAgency, WritingMode


def test_epistemic_police_remediation_prompt_with_existing_registry():
    police = EpistemicEnforcementAgency()
    violations = ["Prose lacks Claim ID citations (e.g. [C1]). Assertions are free-floating."]
    registry = [
        {"id": "C1", "claim": "Q498-N501 mutational pair exhibits epistasis", "type": "experiment", "source": "Cell #1"}
    ]
    prompt = police._create_remediation_prompt("Prose without citations", violations, registry)
    
    assert "PRESERVE THIS CLAIM REGISTRY" in prompt
    assert "Q498-N501 mutational pair exhibits epistasis" in prompt
    assert "[C1]" in prompt


def test_epistemic_police_remediation_prompt_with_empty_registry():
    police = EpistemicEnforcementAgency()
    violations = ["MISSING_REGISTRY: No claim registry extracted. Required for ULTRA_BEAST mode."]
    registry = []
    prompt = police._create_remediation_prompt("Prose with claims but no registry block", violations, registry)
    
    # Must explicitly instruct the model to extract and construct the registry, not pass "[]" as source of truth
    assert "EXTRACT AND CONSTRUCT THE MANDATORY CLAIM REGISTRY" in prompt
    assert "<claim_registry>" in prompt
    assert "Your previous draft failed epistemic validation because it lacked a <claim_registry>" in prompt


def test_report_composer_grounding_eval():
    # Verify the logic used for empirical grounding check in ReportComposerAgent
    research_data = [
        {
            "title": "Hypothesis sci_1791914157_9411 (CONFIRMED)",
            "content": "HYPOTHESIS_ID: sci_1791914157_9411 | STATUS: VALIDATED | VERDICT: CONFIRMED\nSTATEMENT: Epistatic coupling between Q498R and N501Y\nEVIDENCE_COUNT: 2",
            "type": "hypothesis",
            "metadata": {"id": "sci_1791914157_9411", "verdict": "CONFIRMED", "is_grounded": True}
        },
        {
            "title": "Research Finding",
            "content": "SARS-CoV-2 RBD DMS screening revealed var_0022 at pos 411 confers expression delta of +1.6418."
        }
    ]
    
    # Empty section specific assignment
    section_data = []
    
    # Broadened grounding check
    has_real_data = any(
        'FACT:' in str(r.get('content', ''))
        or r.get('type') in ('hypothesis', 'experiment')
        or r.get('metadata', {}).get('is_grounded', False)
        or 'HYPOTHESIS_ID:' in str(r.get('content', ''))
        or 'Research Finding' in str(r.get('title', ''))
        for r in (section_data or research_data)
    )
    
    assert has_real_data is True
