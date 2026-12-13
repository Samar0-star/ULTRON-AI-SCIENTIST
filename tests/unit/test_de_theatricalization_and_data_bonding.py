"""
Unit Tests for Scientific De-Theatricalization and Empirical Data Bonding
========================================================================
Validates:
1. DataResolver correctly prioritizes tabular datasets (.csv) over structural files (.pdb) as DATA_PRIMARY / DF_PRIMARY.
2. DataResolver sniffs semicolon-delimited datasets (like skempi_v2.csv) and loads full DataFrame columns.
3. JupyterNotebookExporter binds to real experimental arrays (treatment_values, control_values) without synthetic np.random.normal.
4. JupyterNotebookExporter accurately reflects active sovereign model instead of hardcoded 'GPT-6 Astra'.
5. Zero emojis in generated notebooks.
"""

import os
import json
import re
import pandas as pd
import numpy as np
import pytest

from backend.core.data.data_resolver import DataResolver, load_verified_data
from backend.tools.jupyter_exporter import JupyterNotebookExporter


EMOJI_REGEX = re.compile(r"[\U00010000-\U0010ffff]", flags=re.UNICODE)


def test_data_resolver_skempi_delimiter_and_tabular_priority():
    resolver = DataResolver()
    stmt = (
        "Investigate thermodynamic and electrostatic determinants of coronavirus Spike RBD interface "
        "mutations complexed with human ACE2 using SKEMPI-v2 empirical mutation dataset and 6LZG crystallographic interface contacts"
    )
    resolved = resolver.resolve_data_for_hypothesis(stmt)
    assert len(resolved) > 0

    # Ensure SKEMPI CSV is resolved
    skempi_key = [k for k in resolved.keys() if "SKEMPI" in k][0]
    assert resolved[skempi_key].endswith(".csv")

    # Generate preamble
    preamble = resolver.build_data_preamble(resolved)

    # DATA_PRIMARY must be the tabular dataset, not the PDB
    assert "DATA_PRIMARY = DATA_SKEMPI_V2_CSV" in preamble
    assert "DF_PRIMARY = DF_SKEMPI_V2_CSV" in preamble
    assert "DATA_PDB = DATA_6LZG_PDB" in preamble

    # Verify that load_verified_data correctly loads skempi_v2.csv with all 29 columns
    skempi_path = resolved[skempi_key]
    if os.path.exists(skempi_path):
        df = load_verified_data(skempi_path)
        assert isinstance(df, pd.DataFrame)
        assert df.shape[1] >= 28, f"Expected >= 28 columns for SKEMPI, got {df.shape[1]}"
        assert "#Pdb" in df.columns or any("Pdb" in c for c in df.columns)


def test_jupyter_exporter_real_data_binding(tmp_path):
    exporter = JupyterNotebookExporter()
    out_file = str(tmp_path / "real_discovery_test.ipynb")

    # Real experimental results with empirical treatment/control arrays
    exp = {
        "id": "EXP-BIOPHYS-01",
        "hypothesis_id": "H-SARS-01",
        "dataset": "skempi_v2.csv",
        "initial_hash": "76f8e60d09eaa4f05fb265063886859a86895c0b2fb225e31fe82928a883972d",
        "final_hash": "28832457ed6a12395d6c625455417460a0c20e0711717568311378868fa98adf",
        "p_val": 0.0012,
        "cohens_d": 1.45,
        "ci": "[-1.25, -0.45]",
        "evidence_type": "FALSIFICATION_SURVIVED",
        "code": (
            "import numpy as np\n"
            "control_values = np.array([-0.05, 0.08, 0.10, -0.08, 0.05])\n"
            "treatment_values = np.array([-1.30, -0.90, -0.60, -0.75, -0.85, -0.95, -0.70])\n"
            "print('Real biophysical experiment executed.')"
        )
    }

    claim = {
        "id": "H-SARS-01",
        "statement": "Electrostatic gain at ACE2 interface residues enhances binding free energy",
        "equation": "ddG_bind = ddG_ref + alpha * dG_elec + beta * dG_vdw",
        "confidence": 0.95,
        "status": "FALSIFICATION_SURVIVED",
        "welch_z": 3.12
    }

    nb_path = exporter.export_claim_mapped_notebook(
        title="Biophysical Examination of SARS-CoV RBD Mutations",
        claims=[claim],
        experiments=[exp],
        output_path=out_file,
        metadata={
            "session_id": "MISSION-REAL-01",
            "domain": "Biophysics",
            "baseline_llm": "z-ai/glm-5.3-flash (NVIDIA NIM)"
        }
    )

    assert os.path.exists(out_file)

    with open(out_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    cell_sources = ["".join(c["source"]) for c in data["cells"]]
    combined = "\n".join(cell_sources)

    # 1. Verify accurate model is reported
    assert "z-ai/glm-5.3-flash (NVIDIA NIM)" in combined

    # 2. Verify NO fake np.random.normal is injected into the statistics cell
    assert "grp_ctrl = np.random.normal" not in combined
    assert "grp_test = np.random.normal" not in combined

    # 3. Verify that the statistics cell dynamically binds to real treatment_values and control_values
    assert "if 'treatment_values' in globals() and 'control_values' in globals():" in combined

    # 4. Verify that the Plotly cell plots empirical box points rather than a synthetic sigmoid curve
    assert "y_mean = 1.0 / (1.0 + np.exp" not in combined
    assert "fig.add_trace(go.Box(y=control_values" in combined

    # 5. Zero emojis rule
    emojis = EMOJI_REGEX.findall(combined)
    assert len(emojis) == 0, f"Found emojis in notebook: {emojis}"
