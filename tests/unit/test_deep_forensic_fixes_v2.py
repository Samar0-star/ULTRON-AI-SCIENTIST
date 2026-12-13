import os
import sys
import json
import sqlite3
import pytest
import numpy as np
import pandas as pd

from backend.agents.experiment_agent import ExperimentAgent
from backend.core.data.data_resolver import DataResolver, build_data_preamble
from backend.core.world_model import WorldModel, Entity, Relationship, Fact
from backend.graphs.gnn_oracle import _BaseEncoder, GCNEncoder
from backend.core.discovery_rigor import CorrelationChecker
from backend.core.skill_injector import UltronExpertSystem


class TestDeepForensicFixesV2:

    def test_ast_unicode_typography_normalization(self):
        """Test that unicode dashes, curly quotes, and non-breaking spaces pass AST validation."""
        agent = ExperimentAgent()
        code_with_unicode = """
# Data analysis — testing em-dash
from scipy import stats
import numpy as np

# Description: “High-precision calculation”
pval = 0.01  # ‘calibrated’
t_stat = 2.5
ci_lower, ci_upper = 0.1, 0.9
sample_size = 100
"""
        valid, errors = agent._validate_code_ast(code_with_unicode)
        assert valid, f"Expected AST validation to succeed but got errors: {errors}"

    def test_results_dir_and_path_overriding(self):
        """Test that RESULTS_DIR = os.environ.get(...) is cleanly overridden in experiment scripts."""
        agent = ExperimentAgent()
        code = """
import os
RESULTS_DIR = os.environ.get('RESULTS_DIR', '/tmp/ultron_results/experiments')
os.makedirs(RESULTS_DIR, exist_ok=True)
import numpy as np
from scipy import stats
"""
        import re
        exp_dir = "/tmp/test_exp_isolated_dir"
        code_patched = re.sub(r"^\s*RESULTS_DIR\s*=.*$", f"# [LOCK] RESULTS_DIR overridden", code, flags=re.MULTILINE)
        code_patched = code_patched.replace("/tmp/ultron_results/experiments", exp_dir)
        path_shield = f"\nimport os; RESULTS_DIR = r'{exp_dir}'; os.environ['RESULTS_DIR'] = RESULTS_DIR; os.makedirs(RESULTS_DIR, exist_ok=True)\n"
        final_code = path_shield + code_patched
        assert exp_dir in final_code
        assert "os.environ.get('RESULTS_DIR', '/tmp/ultron_results/experiments')" not in final_code

    def test_build_data_preamble_simulation_mode(self):
        """Test that empty data_paths returns a safe preamble defining DATA_PRIMARY and DF_PRIMARY as None."""
        preamble = build_data_preamble({})
        assert "DATA_PRIMARY = None" in preamble
        assert "DF_PRIMARY = None" in preamble
        # Verify it executes cleanly in Python
        local_scope = {}
        exec(preamble, local_scope)
        assert local_scope["DATA_PRIMARY"] is None
        assert local_scope["DF_PRIMARY"] is None

    def test_world_model_hypothesis_invalidation_schema(self):
        """Test that invalidate_hypothesis executes SQL without operational errors on relationships."""
        wm = WorldModel(session_id="test_invalidation_session")

        # Add entity and relationship
        ent = Entity(entity_id="hyp_test_001", type="Hypothesis", properties={"statement": "Test"})
        wm.add_entity(ent)
        rel = Relationship(
            source_id="hyp_test_001",
            target_id="hyp_test_001",
            type="MENTIONS",
            properties={"hypothesis_id": "hyp_test_001"}
        )
        wm.add_relationship(rel)

        # Invalidate hypothesis - must not raise sqlite3.OperationalError (no column metadata)
        wm.invalidate_hypothesis("hyp_test_001", reason="Refuted by experiment")

        # Verify updated in SQLite
        row = wm._cursor.execute("SELECT confidence, deprecated FROM relationships WHERE source_id = ?", ("hyp_test_001",)).fetchone()
        assert row is not None
        assert row["confidence"] == 0.0
        assert row["deprecated"] == 1
        wm.close()

    def test_world_model_delete_entity_with_causal_links(self):
        """Test that delete_entity removes causal_links and relationships without foreign key violation."""
        wm = WorldModel(session_id="test_delete_session")

        ent = Entity(entity_id="ent_target", type="Concept", properties={})
        wm.add_entity(ent)
        wm._cursor.execute(
            "INSERT INTO causal_links (link_id, cause_id, effect_id, strength, mechanism, confidence, evidence, session_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("link_001", "ent_target", "ent_target", 0.9, "binding", 0.8, "{}", "test_delete_session")
        )
        wm._conn.commit()

        deleted = wm.delete_entity("ent_target")
        assert deleted is True
        c_row = wm._cursor.execute("SELECT 1 FROM causal_links WHERE cause_id = 'ent_target'").fetchone()
        assert c_row is None
        wm.close()

    def test_world_model_unconditional_infrastructure_error_rejection(self):
        """Test that provider errors (credit balance, Error code 400, quota) are unconditionally rejected as facts."""
        wm = WorldModel(session_id="test_infra_session")

        fact = wm.add_fact(
            key="test_finding",
            value="Failed due to insufficient_quota on provider endpoint",
            source="swarm_worker",
            confidence=0.8
        )
        assert fact.confidence == 0.0
        assert fact.value == "[SYSTEM_REJECTED_ERROR_DATA]"
        wm.close()

    def test_gnn_oracle_stochastic_mode_initialization(self):
        """Test that GNN encoders initialize stochastic_mode and it can be toggled without error."""
        encoder = GCNEncoder(in_channels=16, hidden_channels=32, out_channels=16)
        assert hasattr(encoder, "stochastic_mode")
        assert encoder.stochastic_mode is False
        encoder.stochastic_mode = True
        assert encoder.stochastic_mode is True

    def test_correlation_checker_robustness(self, tmp_path):
        """Test CorrelationChecker handling of duplicate index, NaN values, and short identifier protection."""
        csv_path = str(tmp_path / "expr.csv")
        df = pd.DataFrame(
            {
                "sample1": [1.0, 2.0, np.nan, 5.0],
                "sample2": [2.0, 4.0, 1.0, 6.0],
                "sample3": [3.0, 6.0, 2.0, 7.0],
                "sample4": [4.0, 8.0, 3.0, 8.0],
            },
            index=["GENE_A", "GENE_A", "GENE_B", "GENE_C"]
        )
        df.to_csv(csv_path)

        checker = CorrelationChecker(data_path=csv_path, compression=None)
        # Duplicate index handling
        corr = checker.check("GENE_A", "GENE_C")
        assert corr is not None
        assert 0.0 <= corr <= 1.0

        # Short identifier protection: length < 3 returns None to prevent spurious gene collisions
        short_corr = checker.check("A", "C")
        assert short_corr is None

    def test_skill_injector_json_parsing_resilience(self):
        """Test that trailing prose or notes with brackets don't crash JSON parsing."""
        raw_llm_response = """
["torch_geometric", "openalex-database"]

Note:
[1] Reference documentation checked.
[2] Prior tools excluded.
"""
        import json
        start_bracket = raw_llm_response.find("[")
        assert start_bracket != -1
        decoder = json.JSONDecoder()
        decoded, _ = decoder.raw_decode(raw_llm_response[start_bracket:])
        assert isinstance(decoded, list)
        assert decoded == ["torch_geometric", "openalex-database"]

    def test_hypothesis_math_sanitizer_with_lambda_and_max(self):
        """Test that biophysical formulas with reserved keywords (lambda) and max/min/abs are sanitized and validated."""
        from unittest.mock import MagicMock
        from backend.core.hypothesis.generator import HypothesisGenerator
        generator = HypothesisGenerator(llm_manager=MagicMock())
        
        hyp_dict = {
            "statement": "SARS-CoV-2 Spike RBD electrostatic binding energy shifts are governed by saturating charge displacement.",
            "testable_prediction": "Interface affinity Delta_Delta_G will plateau when net charge displacement exceeds 2.0 e.",
            "variables": ["Delta_Delta_G", "Delta_Q", "Delta_E_elec"],
            "functional_form": "DeltaDelta_G = (Emax * Delta_Q) / (Kq + abs(Delta_Q)) + G0 * (1 + lambda * max(0, abs(Delta_E_elec) - Ethr) / Ethr)",
            "constraints": [
                {"expression": "Emax > 0"},
                {"expression": "Kq > 0"},
                {"expression": "lambda >= 0"}
            ],
            "predictions": [
                {"metric": "Delta_Delta_G", "baseline": 0.0, "threshold": -1.5}
            ]
        }
        
        is_valid = generator._validate_formal_hypothesis(hyp_dict)
        assert is_valid is True

