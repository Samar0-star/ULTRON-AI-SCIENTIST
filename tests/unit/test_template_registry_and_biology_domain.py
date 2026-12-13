"""
Unit tests for ULTRON Template Registry, Auto-Discovery, and Biology Domain Bundles.
Validates strict natural science domain isolation, zero ML leakage, and biophysical protocol generation.
"""

import pytest
from backend.experiments.templates import (
    get_all_templates,
    get_templates_by_domain,
    find_applicable_templates,
    get_registry_stats,
    DOMAIN_BUNDLES,
    TEMPLATE_REGISTRY,
)
from backend.experiments.templates.base import TemplateCustomizationParams
from backend.experiments.templates.biology import (
    BiophysicalMutationalBindingTemplate,
    StructuralInterfaceBiophysicsTemplate,
    EmpiricalBiostatisticsTemplate,
)


def test_biology_templates_registered():
    """Verify biology domain templates are registered in global registry and domain bundle."""
    stats = get_registry_stats()
    assert stats["total_templates"] >= 20
    assert "biology" in DOMAIN_BUNDLES
    assert len(DOMAIN_BUNDLES["biology"]) >= 3
    
    expected_bio = [
        "biophysical_mutational_binding",
        "structural_interface_biophysics",
        "empirical_biostatistics",
    ]
    for name in expected_bio:
        assert name in TEMPLATE_REGISTRY
        assert any(t.name == name for t in DOMAIN_BUNDLES["biology"])


def test_chemistry_and_general_templates_registered():
    """Verify chemistry and general data analysis templates are cleanly registered."""
    assert "ultron_apex_chemistry" in TEMPLATE_REGISTRY
    assert "t_test_comparison" in TEMPLATE_REGISTRY
    assert "correlation_analysis" in TEMPLATE_REGISTRY
    assert "regression_analysis" in TEMPLATE_REGISTRY
    assert len(DOMAIN_BUNDLES.get("general", [])) >= 3


def test_domain_alias_resolution():
    """Verify biological aliases map correctly without ML leakage."""
    for alias in ["biology", "biophysics", "biochemistry", "sars", "spike"]:
        templates = get_templates_by_domain(alias)
        assert len(templates) > 0
        domains = {t.domain.lower() for t in templates}
        assert "machine_learning" not in domains
        assert "computer_science" not in domains
        assert "biology" in domains


def test_find_applicable_templates_strict_domain_isolation():
    """Verify that a SARS-CoV-2 biophysical hypothesis never selects ML or CS templates."""
    hypothesis = (
        "Investigate thermodynamic and electrostatic determinants of SARS-CoV-2 "
        "Spike RBD interface mutations (N501Y, K417N, E484K) complexed with human ACE2 "
        "using SKEMPI-v2 empirical database and 6LZG crystallographic interface"
    )
    
    candidates = find_applicable_templates(
        hypothesis,
        top_k=3,
        use_llm=False,
        domain="biology"
    )
    
    assert len(candidates) > 0
    candidate_names = [c.name for c in candidates]
    candidate_domains = [c.domain.lower() for c in candidates]
    
    # Assert zero ML/CS contamination
    assert "machine_learning" not in candidate_domains
    assert "computer_science" not in candidate_domains
    for name in candidate_names:
        assert not name.startswith("ml_")
        assert not name.startswith("cs_")
        
    # Assert at least one biophysical or structural template selected
    assert any(
        name in ["biophysical_mutational_binding", "structural_interface_biophysics", "empirical_biostatistics"]
        for name in candidate_names
    )


def test_protocol_generation_biology():
    """Verify biology templates generate valid protocols without mock data dependencies."""
    bio_template = BiophysicalMutationalBindingTemplate()
    params = TemplateCustomizationParams(
        hypothesis="SARS-CoV-2 N501Y increases ACE2 binding affinity by optimizing aromatic contact",
        hypothesis_id="hyp_test_001",
    )
    protocol = bio_template.generate_protocol(params)
    assert protocol.hypothesis_id == "hyp_test_001"
    assert protocol.domain == "biology"
    assert len(protocol.steps) == 2
    assert any("skempi" in step.description.lower() for step in protocol.steps)

    struct_template = StructuralInterfaceBiophysicsTemplate()
    struct_protocol = struct_template.generate_protocol(params)
    assert struct_protocol.hypothesis_id == "hyp_test_001"
    assert struct_protocol.domain == "biology"
    assert len(struct_protocol.steps) == 2
    assert any("6lzg" in step.description.lower() or "pdb" in step.description.lower() for step in struct_protocol.steps)
