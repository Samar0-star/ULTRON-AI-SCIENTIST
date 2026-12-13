import os
import asyncio
import pytest
from backend.core.data.data_resolver import DataResolver
from backend.core.world_model import WorldModel, Entity, Relationship


def test_data_resolver_biophysics_bonding():
    """Verify DataResolver properly resolves skempi_v2.csv and PDBs for N501Y hypothesis."""
    resolver = DataResolver()
    statement = (
        "The N501Y-mediated affinity gain (ΔΔG ≈ −1.2 kcal/mol vs Kd_wt = 15 nM) is mediated "
        "by nonadditive thermodynamic coupling between RBD residue 501 and ACE2 Tyr41, "
        "such that double-mutant cycle coupling ε = RT·ln[(Kd_double·Kd_wt)/(Kd_501Y·Kd_Y41A)] >= +0.6 kcal/mol."
    )
    resolved = resolver.resolve_data_for_hypothesis(statement)
    assert len(resolved) > 0, "DataResolver should resolve physical datasets"
    
    # Must include SKEMPI-v2 or PDB files
    has_skempi = any("SKEMPI" in k for k in resolved.keys())
    assert has_skempi, f"Expected SKEMPI in resolved keys, got {list(resolved.keys())}"
    
    preamble = resolver.build_data_preamble(resolved)
    assert "DATA_PRIMARY" in preamble
    assert "load_verified_data" in preamble


def test_world_model_foreign_key_safety():
    """Verify relationships do not fail SQLite foreign key checks if endpoints are auto-registered."""
    wm = WorldModel(session_id="test_wm_fk_audit")
    
    # Create relationship with unseen endpoint IDs
    rel = Relationship(
        source_id="extracted_entity_01",
        target_id="parent_fact_doc_01",
        type="MENTIONS",
        confidence=0.8,
        created_by="unit_test"
    )
    # This should succeed and auto-create endpoint stubs without throwing SQLite foreign key error
    wm.add_relationship(rel)
    
    stored = wm.get_relationships("extracted_entity_01")
    assert len(stored) == 1
    assert stored[0].target_id == "parent_fact_doc_01"


def test_experiment_agent_id_fallback():
    """Verify run_experiment executes without NameError even when experiment_id is not provided."""
    from backend.agents.experiment_agent import ExperimentAgent
    agent = ExperimentAgent()
    
    # Simple Python code that prints valid metrics
    code = "import json\nprint('GROUNDING_DATA:{}')\nprint('[RIGOR-BYPASS] test')\n"
    
    async def _run():
        return await agent.run_experiment(code, experiment_id=None)
        
    result = asyncio.run(_run())
    assert result is not None
