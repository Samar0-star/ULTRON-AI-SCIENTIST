import pytest
import sympy
from backend.core.hypothesis.generator import HypothesisGenerator
from unittest.mock import MagicMock

def test_math_sanitizer_latex_equations():
    llm_mock = MagicMock()
    gen = HypothesisGenerator(llm_manager=llm_mock)

    # Test cases that previously choked sympy
    test_cases = [
        r"\Delta\Delta G = \alpha R T \ln(KD_{WT}/C^{\circ}) + \beta",
        r"dY/dt = k * X**2 / (K + X)",
        r"\Delta G_{bind} = \Delta H - T \Delta S",
        r"K_D = \exp(-\Delta G / (R T))",
        r"y = a x + b",
        r"0 < alpha",
        r"beta > 0",
        r"\Delta\Delta G = -k * (\Delta G_{WT} - \Delta G_{ceil})"
    ]

    hyp_sample = {
        "statement": "Valid statement",
        "variables": [{"symbol": "X"}],
        "parameters": [{"symbol": "k"}],
        "predictions": [{"condition": "c", "outcome": "o", "baseline": 0.0, "threshold": 0.5}],
        "constraints": [{"equation": "0 < alpha"}, {"equation": "alpha < 1"}]
    }

    # Verify check_math_string behavior
    for tc in test_cases:
        hyp_sample["functional_form"] = tc
        is_valid = gen._validate_formal_hypothesis(hyp_sample)
        assert is_valid is True, f"Failed validation on equation: {tc}"
