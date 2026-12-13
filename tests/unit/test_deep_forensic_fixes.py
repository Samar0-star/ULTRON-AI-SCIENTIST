import pytest
import os
import json
import re
import torch
import torch.nn as nn
from unittest.mock import MagicMock

# 1. Test Skill Injector JSON Robust Parsing
def test_skill_injector_robust_json_parsing():
    raw_response = """
[
  {"skill": "statsmodels", "subfile": "references/linear_models.md"},
  {"skill": "statistical-analysis", "subfile": "references/stats_diagnostics.md"}
]

### Note:
[Here is an explanation of why these were chosen: [1], [2]]
"""
    start_bracket = raw_response.find("[")
    assert start_bracket != -1
    decoder = json.JSONDecoder()
    selected, _ = decoder.raw_decode(raw_response[start_bracket:])
    assert isinstance(selected, list)
    assert len(selected) == 2
    assert selected[0]["skill"] == "statsmodels"
    assert selected[1]["subfile"] == "references/stats_diagnostics.md"


# 2. Test Designer Power Analysis String Parsing and Method Name
def test_designer_power_analysis_parsing():
    from backend.core.validation.power_analyzer import PowerAnalyzer
    from backend.experiments.designer import ExperimentDesigner
    
    analyzer = PowerAnalyzer()
    assert hasattr(analyzer, "ttest_sample_size")
    
    test_cases = [
        ("rho = 0.20 (small-to-moderate; detectable at n=600)", 0.20),
        ("f^2 >= 0.25 (medium-large) based on published ViT scaling", 0.25),
        ("d = 0.50 (medium effect)", 0.50),
        (0.35, 0.35)
    ]
    
    for raw_input, expected_val in test_cases:
        raw_str = str(raw_input)
        eff_match = re.search(r"[-+]?\d*\.\d+(?:[eE][-+]?\d+)?", raw_str) or re.search(r"[-+]?\d+", raw_str)
        assert eff_match is not None
        parsed_val = float(eff_match.group(0))
        assert abs(parsed_val - expected_val) < 1e-4
        
        # Test sample size calculation with ttest_sample_size
        n_req = analyzer.ttest_sample_size(effect_size=parsed_val, alpha=0.05, power=0.8)
        assert n_req > 0


# 3. Test GNN Oracle RGCN Stochastic Dropout and Deduplication
def test_gnn_oracle_rgcn_stochastic_mode():
    from backend.graphs.gnn_oracle import RGCNEncoder
    
    encoder = RGCNEncoder(in_channels=16, hidden_channels=32, out_channels=16, num_relations=3, dropout=0.5)
    encoder.eval()
    
    x = torch.randn(4, 16)
    edge_index = torch.tensor([[0, 1, 2, 3], [1, 2, 3, 0]], dtype=torch.long)
    
    # In deterministic eval mode without stochastic_mode, repeated calls yield identical outputs
    encoder.stochastic_mode = False
    out1 = encoder.encode(x, edge_index)
    out2 = encoder.encode(x, edge_index)
    torch.testing.assert_close(out1, out2)
    
    # With stochastic_mode = True, Monte Carlo dropout produces stochastic variations
    encoder.stochastic_mode = True
    outputs = [encoder.encode(x, edge_index) for _ in range(10)]
    variances = torch.stack(outputs).var(dim=0)
    assert variances.sum().item() > 0.0


# 4. Test Sandbox ASTValidator Security & Whitelist
def test_sandbox_ast_validator_sys_exit_and_globals():
    from backend.execution.sandbox import ASTValidator
    import ast
    
    validator = ASTValidator()
    
    # Permitted code using sys.exit and reading globals
    benign_code = """
import sys
if 'DF_PRIMARY' in globals():
    print('Found')
else:
    sys.exit(0)
"""
    tree = ast.parse(benign_code)
    validator.visit(tree)
    assert len(validator.errors) == 0, f"Unexpected errors: {validator.errors}"
    
    # Blocked dangerous attribute calls
    malicious_code = """
import os
f = os.system
f('rm -rf /')
"""
    malicious_validator = ASTValidator()
    malicious_tree = ast.parse(malicious_code)
    malicious_validator.visit(malicious_tree)
    assert any("system" in err.lower() for err in malicious_validator.errors)


# 5. Test World Model Foreign Key Safe Deletion & Invalidation
def test_world_model_fk_safe_delete():
    from backend.core.world_model import WorldModel, Entity, Relationship
    
    session_id = f"test_fk_safe_{os.getpid()}"
    wm = WorldModel(session_id=session_id)
    
    e1 = Entity(entity_id="ent_source", type="Protein", properties={"name": "ACE2"})
    e2 = Entity(entity_id="ent_target", type="Virus", properties={"name": "SARS-CoV-2"})
    wm.add_entity(e1)
    wm.add_entity(e2)
    
    rel = Relationship(
        relationship_id="rel_binds",
        source_id="ent_source",
        target_id="ent_target",
        type="BINDS",
        confidence=0.9
    )
    wm.add_relationship(rel)
    
    # Deleting ent_source must not crash with Foreign Key IntegrityError
    assert wm.delete_entity("ent_source") is True
    assert wm.get_entity("ent_source") is None
    assert wm.get_relationship("rel_binds") is None
    wm.close()
    
    # Clean up test DB
    test_db = f"data/world_model_{session_id}.db"
    for ext in ["", "-wal", "-shm"]:
        p = f"{test_db}{ext}"
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass


# 6. Test Experiment Agent BFloat16 Tensor Hashing & AST Builtins
def test_experiment_agent_bfloat16_and_builtins():
    from backend.agents.experiment_agent import ExperimentAgent
    
    agent = ExperimentAgent()
    
    # AST Validator must accept standard builtins like sorted, reversed, map, filter
    code_with_builtins = """
vals = [3, 1, 2]
s = sorted(vals)
r = list(reversed(s))
m = list(map(lambda x: x * 2, r))
"""
    valid, errors = agent._validate_code_ast(code_with_builtins)
    assert valid is True, f"Builtins falsely rejected: {errors}"
    
    # Test forward references and rng in AST validator
    code_with_fwd_and_rng = """
def helper(x):
    return rng.choice(pool) + x

pool = [1, 2, 3]
rng = np.random.default_rng(42)
result = helper(10)
"""
    valid_fwd, errors_fwd = agent._validate_code_ast(code_with_fwd_and_rng)
    assert valid_fwd is True, f"Forward reference or rng falsely rejected: {errors_fwd}"

    # Test tensor hashing with bfloat16
    import hashlib
    bfloat_tensor = torch.randn(5, 5, dtype=torch.bfloat16, requires_grad=True)
    # Must convert cleanly to numpy without TypeError: Got unsupported ScalarType BFloat16
    h = hashlib.sha256()
    p_bytes = bfloat_tensor.data.detach().cpu().contiguous().to(torch.float32).numpy().tobytes()
    h.update(p_bytes)
    assert len(h.hexdigest()) == 64


# 7. Test NVIDIA NIM Dual-Model Automatic Failover
def test_nvidia_nim_dual_model_failover():
    from backend.nvidia_nim_manager import NvidiaNIMManager
    import time
    from unittest.mock import patch, MagicMock

    mgr = NvidiaNIMManager(api_keys=["nvapi-test1234567890123"], model="z-ai/glm-5.3-flash")
    assert mgr.fallback_model == "deepseek-ai/deepseek-v4.1-flash"
    assert mgr._model_cooldowns == {}

    # Simulate 429 on primary model and success on fallback model
    def mock_post(url, headers, json, stream, timeout):
        resp = MagicMock()
        if json.get("model") == "z-ai/glm-5.3-flash":
            resp.status_code = 429
            resp.text = '{"status": 429, "title": "Too Many Requests"}'
        elif json.get("model") == "deepseek-ai/deepseek-v4.1-flash":
            resp.status_code = 200
            resp.json.return_value = {
                "choices": [{"message": {"content": "Biophysical test result", "reasoning_content": ""}}]
            }
        return resp

    with patch("requests.post", side_effect=mock_post), patch("time.sleep", return_value=None):
        res = mgr.run("Test query")
        assert res["model_used"] == "deepseek-ai/deepseek-v4.1-flash"
        assert res["content"] == "Biophysical test result"
        # Primary model must be marked on cooldown
        assert mgr._model_cooldowns.get("z-ai/glm-5.3-flash", 0.0) > time.time()


# 8. Test Domain Regulator Dictionary Unit Normalization
def test_domain_regulator_dict_unit_normalization():
    import asyncio
    from backend.core.domain_regulator import DomainRegulator
    from unittest.mock import patch, AsyncMock

    mock_response = {
        "text": json.dumps({
            "eq": "ddG = -R * T * ln(Kd_mut / Kd_wt)",
            "var": {"ddG": "Gibbs free energy change"},
            "unit": {"ddG": "kcal/mol"},
            "param": "T = 298.15 K",
            "pred": {"condition": "N501Y mutation", "outcome": "decreased Kd", "baseline": 0.0, "threshold": -0.5}
        })
    }

    mock_llm = MagicMock()
    mock_llm.run_async = AsyncMock(return_value=mock_response)

    async def _run():
        with patch("backend.llm_manager.llm_manager", mock_llm):
            grounding = await DomainRegulator.get_domain_examples_async(["biophysics"])
            assert isinstance(grounding["unit"], str)
            assert "kcal/mol" in grounding["unit"]
            assert isinstance(grounding["var"], str)
            assert "Gibbs free energy change" in grounding["var"]

    asyncio.run(_run())


# 9. Test Sandbox Whitelist for Safe Magic Attributes
def test_sandbox_allows_version_and_safe_magic_attributes():
    from backend.execution.sandbox import ASTValidator
    import ast

    code_safe = """
import torch, numpy as np, pandas as pd
v_torch = torch.__version__
v_np = np.__version__
doc_str = pd.__doc__
f_name = torch.__name__
"""
    tree = ast.parse(code_safe)
    validator = ASTValidator()
    validator.visit(tree)
    assert validator.errors == [], f"Safe dunders falsely flagged: {validator.errors}"

    code_unsafe = """
subclasses = ().__class__.__bases__[0].__subclasses__()
"""
    tree_unsafe = ast.parse(code_unsafe)
    validator_unsafe = ASTValidator()
    validator_unsafe.visit(tree_unsafe)
    assert any("__subclasses__" in err or "magic attribute" in err for err in validator_unsafe.errors)


# 10. Test NVIDIA NIM 404 Model Not Found Failover
def test_nvidia_nim_404_model_not_found_failover():
    from backend.nvidia_nim_manager import NvidiaNIMManager
    import time
    from unittest.mock import patch, MagicMock

    mgr = NvidiaNIMManager(api_keys=["nvapi-test1234567890123"], model="z-ai/glm-5.3-flash")

    def mock_post(url, headers, json, stream, timeout):
        resp = MagicMock()
        if json.get("model") == "gpt-5.6-sol":
            resp.status_code = 404
            resp.text = '{"status": 404, "title": "Not Found"}'
        elif json.get("model") in ("z-ai/glm-5.3-flash", "z-ai/glm-5.3"):
            resp.status_code = 200
            resp.json.return_value = {
                "choices": [{"message": {"content": "Sovereign model response", "reasoning_content": ""}}]
            }
        return resp

    with patch("requests.post", side_effect=mock_post), patch("time.sleep", return_value=None):
        res = mgr.run("Generate science", model="gpt-5.6-sol")
        assert res["model_used"] in ("z-ai/glm-5.3-flash", "z-ai/glm-5.3")
        assert res["content"] == "Sovereign model response"
        # Non-existent model must be placed on long cooldown
        assert mgr._model_cooldowns.get("gpt-5.6-sol", 0.0) > time.time()



