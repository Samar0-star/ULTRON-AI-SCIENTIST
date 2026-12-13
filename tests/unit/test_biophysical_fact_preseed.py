# tests/unit/test_biophysical_fact_preseed.py
import pytest
from pathlib import Path
from run_live_biophysical_discovery import extract_empirical_biophysical_facts

def test_extract_empirical_biophysical_facts():
    """Verify that empirical pre-seeding generates >= 25 verified facts, bypassing external arXiv scraping."""
    pdb_path = Path("data/6m0j.pdb")
    dms_csv = Path("data/starr_rbd_dms_2020.csv")
    
    assert pdb_path.exists(), "6m0j.pdb must exist"
    assert dms_csv.exists(), "starr_rbd_dms_2020.csv must exist"
    
    facts = extract_empirical_biophysical_facts(pdb_path, dms_csv, max_facts=35)
    
    # Must have >= 25 facts to exceed the orchestrator's knowledge harvest threshold (>= 20)
    assert len(facts) >= 25, f"Expected >= 25 facts, got {len(facts)}"
    
    # Verify presence of structural facts
    keys = [f["key"] for f in facts]
    assert "biophys_ground_truth_pdb_6m0j_structure" in keys
    assert "biophys_ground_truth_interface_contacts" in keys
    assert "biophys_ground_truth_ace2_lys353_asp38_pocket" in keys
    
    # Verify presence of positive enhancers and negative disruptors
    enhancers = [k for k in keys if "dms_enhancer" in k]
    disruptors = [k for k in keys if "dms_disruptor" in k]
    
    assert len(enhancers) >= 15, "Expected >= 15 empirical affinity enhancers"
    assert len(disruptors) >= 3, "Expected >= 3 empirical negative control disruptors"
    
    # Verify all facts have empirical confidence 1.0
    for f in facts:
        assert f["confidence"] == 1.0
        assert len(f["value"]) > 20
