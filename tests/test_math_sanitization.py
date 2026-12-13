import pytest

def test_sanitize_biophysical_math():
    from backend.core.hypothesis.generator import HypothesisGenerator
    
    eq1 = "N_chains = sum_{i in {A,B,C}} 1 = 3, with L_i = L0 - d_i, 0 <= d_i <= 50"
    eq2 = "DeltaDelta_G = -R * T * log(KD_mut / KD_WT), where R = 8.314"
    eq3 = "k_obs = k_cat * E / (K_m + S) for S > 0"
    
    gen = HypothesisGenerator(llm_manager=None)
    
    dummy_hyp1 = {
        "statement": "Valid statement",
        "variables": [{"symbol": "N_chains"}],
        "functional_form": eq1,
        "constraints": [{"equation": "N_chains > 0"}],
        "predictions": [{"condition": "When X = 1.0", "outcome": "Y increases by 2.5", "baseline": 1.0, "threshold": 2.5}]
    }
    dummy_hyp2 = {
        "statement": "Valid statement",
        "variables": [{"symbol": "DeltaDelta_G"}],
        "functional_form": eq2,
        "constraints": [{"equation": "T > 0"}],
        "predictions": [{"condition": "When T = 300.0", "outcome": "DeltaDelta_G > 1.2", "baseline": 0.0, "threshold": 1.2}]
    }
    dummy_hyp3 = {
        "statement": "Valid statement",
        "variables": [{"symbol": "k_obs"}],
        "functional_form": eq3,
        "constraints": [{"equation": "K_m > 0"}],
        "predictions": [{"condition": "When S = 5.0", "outcome": "k_obs exceeds 10.0", "baseline": 5.0, "threshold": 10.0}]
    }
    
    assert gen._validate_formal_hypothesis(dummy_hyp1) is True
    assert gen._validate_formal_hypothesis(dummy_hyp2) is True
    assert gen._validate_formal_hypothesis(dummy_hyp3) is True
