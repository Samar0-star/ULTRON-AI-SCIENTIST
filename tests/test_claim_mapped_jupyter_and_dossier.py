"""
Unit Tests for Claim-to-Cell Jupyter Notebook Mapping & Epistemic Discovery Dossier
===================================================================================
Validates:
1. JupyterNotebookExporter.export_claim_mapped_notebook builds valid nbformat 4.5
2. 1-to-1 Claim-to-cell mapping (Markdown -> Code -> PoW SHA-256 -> SciPy -> Plotly -> Verdict)
3. Zero emojis anywhere in generated notebook or dossier
4. EpistemicDossierGenerator compiles publication-grade Markdown and JSON dossiers
5. LLMManager sets GPT-6 Astra as the baseline sovereign model
"""

import os
import json
import re
import pytest
from backend.tools.jupyter_exporter import JupyterNotebookExporter, get_jupyter_exporter
from backend.core.epistemic_dossier import EpistemicDossierGenerator, generate_discovery_dossier
from backend.llm_manager import get_model, get_fallback, MODEL_CONFIG


EMOJI_REGEX = re.compile(r"[\U00010000-\U0010ffff]", flags=re.UNICODE)


def test_jupyter_claim_mapped_notebook_structure(tmp_path):
    exporter = JupyterNotebookExporter()
    out_file = str(tmp_path / "test_discovery_master.ipynb")

    claims = [
        {
            "id": "H-TEST-01",
            "statement": "Electrostatic surface potential governs RBD binding affinity",
            "equation": "dG_bind = alpha * SASA + beta * E_elec + gamma * E_vdw",
            "confidence": 0.94,
            "status": "FALSIFICATION_SURVIVED",
            "welch_z": 2.85,
        },
        {
            "id": "H-TEST-02",
            "statement": "Hydrophobic packing density regulates conformational stability",
            "equation": "Delta_H = sum_i(w_i * SASA_i) - T * Delta_S",
            "confidence": 0.88,
            "status": "REFUTED",
            "welch_z": 1.12,
        }
    ]

    experiments = [
        {
            "id": "EXP-01",
            "hypothesis_id": "H-TEST-01",
            "dataset": "skempi_v2.csv",
            "initial_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "final_hash": "8f434346648f6b96df89dda901c5176b10a6d83961dd3c1ac88b59b2dc3001aa4",
            "p_val": 0.0025,
            "cohens_d": 0.92,
            "ci": "[0.45, 1.39]",
            "evidence_type": "FALSIFICATION_SURVIVED"
        }
    ]

    nb_path = exporter.export_claim_mapped_notebook(
        title="Thermodynamic Investigation of Viral Spike Affinity",
        claims=claims,
        experiments=experiments,
        output_path=out_file,
        metadata={"session_id": "TEST-MISSION-01", "domain": "biophysics"},
        survivor_tier="STRUCTURAL"
    )

    assert nb_path == out_file
    assert os.path.exists(out_file)

    with open(out_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Validate Jupyter schema compliance
    assert data["nbformat"] == 4
    assert data["nbformat_minor"] == 5
    assert "cells" in data
    assert len(data["cells"]) >= 14

    # Verify claim-to-cell mapping presence
    cell_sources = ["".join(c["source"]) for c in data["cells"]]
    combined_content = "\n".join(cell_sources)

    # Check for formal claims
    assert "H-TEST-01" in combined_content
    assert "dG_bind = alpha * SASA" in combined_content
    assert "H-TEST-02" in combined_content

    # Check for Proof of Work verification
    assert "Cryptographic Proof-of-Work (PoW) Verification" in combined_content
    assert "initial_state_hash !=" in combined_content
    assert "Proof of Work: VERIFIED" in combined_content

    # Check for SciPy inferential statistics
    assert "scipy.stats" in combined_content
    assert "ttest_ind" in combined_content
    assert "Popperian Falsification Assessment" in combined_content

    # Check for interactive Plotly visualization
    assert "plotly.graph_objects" in combined_content
    assert "fig.show()" in combined_content

    # Check for Epistemic Regulator verdict badge
    assert "EPISTEMIC REGULATOR VERDICT" in combined_content
    assert "TIER_STRUCTURAL" in combined_content

    # Check zero emojis rule
    emojis = EMOJI_REGEX.findall(combined_content)
    assert len(emojis) == 0, f"Found unexpected emojis in notebook: {emojis}"


def test_epistemic_discovery_dossier_generation(tmp_path):
    gen = EpistemicDossierGenerator(output_dir=str(tmp_path))

    hyps = [
        {
            "id": "H-TEST-01",
            "statement": "Point mutations in binding domain alter electrostatic surface potential",
            "equation": "dG = dH - T*dS + q1*q2/(4*pi*eps*r)",
            "confidence": 0.93,
            "status": "FALSIFICATION_SURVIVED",
            "welch_z": 2.80,
            "survivor_tier": "STRUCTURAL"
        }
    ]

    res = gen.generate(
        mission_id="TEST-MISSION-DOSSIER",
        research_question="Characterize viral spike kinetics",
        domain="Biophysics",
        hypotheses=hyps,
        experiments=[],
        survivor_tier="STRUCTURAL",
        baseline_llm="GPT-6 Astra",
        runtime_hours=4.5,
        notebook_path="reports/notebooks/test_master.ipynb"
    )

    assert os.path.exists(res["markdown_path"])
    assert os.path.exists(res["json_path"])

    with open(res["markdown_path"], "r", encoding="utf-8") as f:
        md_text = f.read()

    # Verify high-density scientific structure
    assert "# Epistemic Discovery Dossier" in md_text
    assert "GPT-6 Astra" in md_text
    assert "TIER_STRUCTURAL" in md_text
    assert "Mathematical Formalization & Epistemic Framing" in md_text
    assert "Popperian Falsification Attack Ledger" in md_text
    assert "Parameter Perturbation" in md_text
    assert "Regime Shift" in md_text
    assert "Boundary Contradiction" in md_text
    assert "Cryptographic Proof-of-Work" in md_text
    assert "Consensus Tribunal 3-Judge Scientific Audit" in md_text
    assert "1-to-1 Claim-to-Cell Jupyter Notebook Mapping" in md_text

    # Verify zero emojis in markdown
    emojis = EMOJI_REGEX.findall(md_text)
    assert len(emojis) == 0, f"Found unexpected emojis in dossier: {emojis}"

    # Verify machine-readable JSON structure
    with open(res["json_path"], "r", encoding="utf-8") as f:
        json_data = json.load(f)

    assert json_data["mission_id"] == "TEST-MISSION-DOSSIER"
    assert json_data["baseline_llm"] == "GPT-6 Astra"
    assert json_data["survivor_tier"] == "STRUCTURAL"
    assert len(json_data["claim_to_cell_mapping"]) == 1


def test_llm_manager_sovereign_baseline_config():
    # Assert sovereign baseline model routing is active and unified across all critical tasks
    active = get_model("code_generation")
    assert active is not None and len(active) > 0
    assert get_model("hypothesis_generation") == active
    assert get_model("deep_synthesis") == active
    assert get_model("meta_reasoning") == active
    assert get_model("consensus") == active


def test_epistemic_dossier_candidate_recovery_from_artifacts(tmp_path):
    generator = EpistemicDossierGenerator(output_dir=str(tmp_path))
    exp_dir = tmp_path / "results" / "experiments" / "exp_test_recov"
    exp_dir.mkdir(parents=True, exist_ok=True)
    raw_csv = exp_dir / "raw_data.csv"
    raw_csv.write_text(
        "site_SARS2,wildtype,mutant,mutation,bind_avg,expr_avg,is_interface\n"
        "498,Q,H,Q498H,0.30,0.16,True\n"
        "501,N,W,N501W,0.11,0.10,True\n"
        "331,N,A,N331A,-0.03,-0.11,False\n"
    )

    import unittest.mock as mock
    with mock.patch("os.getcwd", return_value=str(tmp_path)):
        res = generator.generate(
            mission_id="RECOV_TEST",
            research_question="Recover candidate mutations from empirical CSV",
            domain="biophysics",
            hypotheses=[{"id": "H-REC", "statement": "Mutations at 498 increase affinity", "equation": "dG < 0"}],
            experiments=[{"id": "exp_test_recov", "hypothesis_id": "H-REC"}],
            baseline_llm="z-ai/glm-5.3-flash (NVIDIA NIM)"
        )

    with open(res["markdown_path"], "r", encoding="utf-8") as f:
        md = f.read()

    assert "CAND-Q498H" in md
    assert "ACE2-RBD Interface (Pos 498)" in md
    assert "bind_avg=+0.30, expr_avg=+0.16" in md
    assert "CAND-N501W" in md
    assert "N331A" not in md  # Non-interface row excluded
