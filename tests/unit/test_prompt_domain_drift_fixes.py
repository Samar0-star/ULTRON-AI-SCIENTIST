import pytest
import re
import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.core.data.data_resolver import DataResolver
from backend.experiments.implementer import ExperimentImplementer
from backend.agents.experiment_agent import ExperimentAgent

def test_data_resolver_no_cifar_leak_in_preamble():
    resolver = DataResolver()
    data_paths = {
        "DATA_PRIMARY": "./data/skempi_v2.csv",
        "DATA_PDB": "./data/6lzg.pdb"
    }
    preamble = resolver.build_data_preamble(data_paths)
    assert "cifar" not in preamble.lower()
    assert "cifar100" not in preamble.lower()
    assert "torchvision" not in preamble.lower()
    assert "DATA_PRIMARY = DATA_PRIMARY" in preamble
    assert "DF_PRIMARY = DF_PRIMARY" in preamble

def test_data_resolver_no_cifar_leak_in_prompt_context():
    resolver = DataResolver()
    data_paths = {
        "DATA_SKEMPI": "data/skempi_v2.csv",
        "DATA_6LZG": "data/6lzg.pdb"
    }
    context = resolver.get_data_context_for_prompt(data_paths)
    assert "cifar" not in context.lower()
    assert "cifar-100" not in context.lower()
    assert "pickle batches" not in context.lower()
    assert "PDB_STRUCTURE" in context

def test_implementer_template_purged_of_cifar():
    assert "cifar" not in ExperimentImplementer.IMPLEMENTATION_TEMPLATE.lower()
    assert "cifar-100" not in ExperimentImplementer.IMPLEMENTATION_TEMPLATE.lower()
    assert "nas data" not in ExperimentImplementer.IMPLEMENTATION_TEMPLATE.lower()
    assert ".pkl files" not in ExperimentImplementer.IMPLEMENTATION_TEMPLATE.lower()

def test_ast_validator_accepts_json_literals():
    agent = ExperimentAgent(llm_manager=None)
    code = """
import numpy as np
import pandas as pd

params = {
    "active": true,
    "mutated": false,
    "delta": null
}
print(params)
"""
    # Should not raise or fail validation on undefined true/false/null
    is_valid, errors = agent._validate_code_ast(code)
    assert is_valid is True
    assert len(errors) == 0, f"Expected 0 errors, got: {errors}"

def test_natural_science_queries_do_not_trigger_ml_branch():
    query = "Investigate thermodynamic and electrostatic determinants of SARS-CoV-2 Spike RBD interface mutations (N501Y, K417N, E484K) complexed with human ACE2"
    domain = "biology"
    
    is_natural_science = any(d in domain or d in query.lower() for d in [
        "biology", "biomedical", "biophysics", "chemistry", "physics", "medicine", "protein", "sars", "spike", "rbd", "ace2"
    ])
    assert is_natural_science is True
    
    ml_pattern = r'\b(neural network|deep learning|transformer architecture|vision transformer|cifar|imagenet|pruning|flops|backprop|autoencoder)\b'
    is_ml = not is_natural_science and (
        domain in ["cs", "ml", "machine_learning", "deep_learning"] or
        bool(re.search(ml_pattern, query.lower()))
    )
    assert is_ml is False
