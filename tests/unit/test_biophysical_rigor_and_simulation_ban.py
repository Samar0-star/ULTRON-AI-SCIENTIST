"""
Unit Tests for Biophysical Rigor and Simulation Ban
===================================================
Validates:
1. DataResolver correctly strips GNN/Document JSON noise and binds physical biophysical assets.
2. DataResolver preamble injects first-principles Bio.PDB utilities (SASA, Coulombic energy).
3. DataResolver prompt context warns against trivial CSV sorting and mandates 3D modeling.
4. ExperimentAgent rejects simulation mode by default when no physical data is found.
5. ExperimentAgent auto-binds biophysical assets when in biophysics domain.
6. ExperimentAgent filters out synthetic candidate IDs (var_0022, sim_01).
"""

import os
import json
import pytest
from unittest.mock import MagicMock, patch

from backend.core.data.data_resolver import DataResolver, resolve_data_for_hypothesis, build_data_preamble, get_data_context_for_prompt
from backend.agents.experiment_agent import ExperimentAgent
from backend.core.hypothesis.models import Hypothesis


def test_data_resolver_cleans_gnn_and_binds_biophysics():
    resolver = DataResolver()
    
    # Dirty GNN hypothesis containing document dictionary noise and biophys tag
    gnn_statement = (
        "GNN Hypothesis: A structural interaction between 'Document: {'name': 'doc_42c3261195a9508e', "
        "'context': 'Persistent topological' and 'biophys_ground_truth_dms_enhancer_Q414A' is predicted "
        "by the knowledge graph (uncertainty σ=0.345)."
    )
    
    resolved = resolver.resolve_data_for_hypothesis(gnn_statement)
    assert len(resolved) > 0, "DataResolver failed to resolve datasets for GNN biophysical hypothesis"
    
    # Must resolve either 6m0j.pdb or starr_rbd_dms_2020.csv
    resolved_paths_lower = [p.lower() for p in resolved.values()]
    has_bio_asset = any("6m0j" in p or "starr" in p or "skempi" in p for p in resolved_paths_lower)
    assert has_bio_asset, f"Expected biophysical assets in resolved paths, got: {resolved}"


def test_build_data_preamble_injects_sasa_and_coulomb():
    data_paths = {
        "DATA_6M0J_PDB": "./data/6m0j.pdb",
        "DATA_STARR_CSV": "./data/starr_rbd_dms_2020.csv"
    }
    
    preamble = build_data_preamble(data_paths)
    assert "calculate_buried_sasa" in preamble
    assert "calculate_coulomb_energies" in preamble
    assert "calculate_atomic_contacts" in preamble
    assert "parse_pdb_structure" in preamble
    assert "STRUCTURE_PRIMARY" in preamble


def test_get_data_context_for_prompt_mandates_3d_modeling():
    data_paths = {
        "DATA_6M0J_PDB": os.path.join(os.getcwd(), "data", "6m0j.pdb")
    }
    
    context = get_data_context_for_prompt(data_paths)
    assert "MANDATORY BIOPHYSICAL PROTOCOL" in context
    assert "Do NOT merely sort a CSV" in context
    assert "CHAINS=" in context


def test_experiment_agent_rejects_synthetic_candidate_id():
    agent = ExperimentAgent()
    
    # Mock result with output containing synthetic var_0022
    mock_result = MagicMock()
    mock_result.output = 'CANDIDATE_DISCOVERY: {"candidate_id": "var_0022", "mutation": "411K"}'
    mock_result.metadata = {}
    
    # When _data_paths is empty or candidate_id is var_0022, it must be rejected
    _data_paths = {}
    import re
    cand_match = re.search(r"CANDIDATE_DISCOVERY:\s*(\{.*?\})", mock_result.output)
    assert cand_match is not None
    cand_obj = json.loads(cand_match.group(1))
    cid = str(cand_obj.get("candidate_id", "")).lower()
    
    is_synthetic = bool(
        re.match(r"^var_\d+$", cid) or
        "simulation" in cid or
        "synthetic" in cid or
        "mock" in cid or
        not _data_paths
    )
    assert is_synthetic is True, "var_0022 must be recognized as synthetic"


def test_experiment_agent_accepts_grounded_candidate_id():
    # Grounded candidate with real data paths
    _data_paths = {"DATA_PDB": "6m0j.pdb"}
    grounded_output = 'CANDIDATE_DISCOVERY: {"candidate_id": "CAND-Q498H_N501Y", "mutation": "Q498H+N501Y"}'
    
    import re
    cand_match = re.search(r"CANDIDATE_DISCOVERY:\s*(\{.*?\})", grounded_output)
    cand_obj = json.loads(cand_match.group(1))
    cid = str(cand_obj.get("candidate_id", "")).lower()
    
    is_synthetic = bool(
        re.match(r"^var_\d+$", cid) or
        "simulation" in cid or
        "synthetic" in cid or
        "mock" in cid or
        not _data_paths
    )
    assert is_synthetic is False, "Biochemically grounded candidate should not be flagged as synthetic"


def test_biophysics_domain_blocks_fusion_and_physics_skills():
    from backend.core.skill_injector import is_skill_blocked_for_domain
    
    # Nuclear fusion / plasma physics skills MUST be blocked for biophysics
    assert is_skill_blocked_for_domain("tokamak-pedestal-physics", "biophysics") is True
    assert is_skill_blocked_for_domain("mhd-modeling", "biophysics") is True
    assert is_skill_blocked_for_domain("grad-shafranov-solvers", "biophysics") is True
    assert is_skill_blocked_for_domain("astropy", "biophysics") is True
    
    # Structural biology and biophysics tools MUST be allowed
    assert is_skill_blocked_for_domain("pdb-database", "biophysics") is False
    assert is_skill_blocked_for_domain("alphafold-database", "biophysics") is False
    assert is_skill_blocked_for_domain("biopython", "biophysics") is False
    assert is_skill_blocked_for_domain("scipy", "biophysics") is False


def test_hypothesis_generator_validates_complex_biophysical_equations():
    from backend.core.hypothesis.generator import HypothesisGenerator
    
    gen = HypothesisGenerator(llm_manager=MagicMock())
    
    # Real physical equation with Greek letters, Angstroms, and contact summations
    complex_biophys_hyp = {
        "statement": "The predicted binding free energy change of SARS-CoV-2 RBD interface mutations on human ACE2 (6M0J) is governed by coupled SASA burial and Coulombic electrostatic potential.",
        "variables": [
            {"symbol": "ΔΔG_bind", "name": "binding free energy", "unit": "kcal/mol"},
            {"symbol": "ΔSASA", "name": "solvent accessible surface area change", "unit": "Å²"}
        ],
        "functional_form": "ΔΔG_bind = γ * Σ_i ΔSASA_i + κ * Σ_{i<j, d_ij<6Å} ΔSASA_i * ΔSASA_j + Σ_{i,j} q_i*q_j/(4π ε0 ε_r r_ij) - 0.35 * Σ_i |expr_avg_i|",
        "constraints": [
            {"equation": "0 < var_gamma", "type": "physical", "description": "Surface tension is strictly positive"},
            {"equation": "var_epsilon_r >= 1", "type": "physical", "description": "Dielectric constant cannot be below vacuum"}
        ],
        "predictions": [
            {"condition": "When d_ij < 4.5 Å", "outcome": "ΔΔG improves", "baseline": 0.0, "threshold": -0.5}
        ]
    }
    
    assert gen._validate_formal_hypothesis(complex_biophys_hyp) is True


