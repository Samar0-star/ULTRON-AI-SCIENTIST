# tests/unit/test_dynamic_token_budget.py
import pytest
from backend.llm_manager import (
    get_model_max_output_tokens,
    resolve_dynamic_token_budget,
    MODEL_MAX_OUTPUT_TOKENS,
)

def test_model_max_output_tokens_frontier_capacities():
    """Verify architectural capacities for frontier models are dynamically respected."""
    # Anthropic Claude frontier
    assert get_model_max_output_tokens("opus-5.5") == 128000
    assert get_model_max_output_tokens("claude-opus-5") == 128000
    assert get_model_max_output_tokens("claude-3-7-sonnet") == 64000
    assert get_model_max_output_tokens("claude-fable-5.1") == 64000
    
    # OpenAI frontier
    assert get_model_max_output_tokens("gpt-6") == 65536
    assert get_model_max_output_tokens("gpt-5.5") == 65536
    assert get_model_max_output_tokens("o1") == 100000
    assert get_model_max_output_tokens("o3") == 100000
    
    # Google Gemini frontier
    assert get_model_max_output_tokens("gemini-2.0-flash") == 65536
    assert get_model_max_output_tokens("gemini-2.0-pro") == 65536
    
    # NVIDIA NIM & Open-Weights
    assert get_model_max_output_tokens("z-ai/glm-5.3") == 32768
    assert get_model_max_output_tokens("deepseek-ai/deepseek-v4.1-flash") == 16384
    assert get_model_max_output_tokens("deepseek-ai/deepseek-r1") == 16384

def test_dynamic_token_budget_expansion_on_deep_tasks():
    """Verify that deep scientific tasks automatically unlock full model capacity without clamps."""
    deep_prompts = [
        "Generate executable python code for calculating buried SASA and Coulombic energy.",
        "Synthesize a full discovery paper manuscript on SARS-CoV-2 RBD mutations.",
        "Formulate biophysical hypotheses with dimensional SymPy formalizations.",
        "Design an experiment protocol for testing ACE2 interface contacts."
    ]
    
    # On Opus 5.5, deep tasks must receive 128k tokens, even if caller passed a legacy 4096 clamp
    for p in deep_prompts:
        budget = resolve_dynamic_token_budget(prompt=p, model="opus-5.5", requested_tokens=4096)
        assert budget == 128000, f"Failed on prompt: {p[:30]}"
        
    # On Claude 3.7 / GPT-6, deep tasks must receive 64k tokens
    for p in deep_prompts:
        budget = resolve_dynamic_token_budget(prompt=p, model="claude-3-7-sonnet", requested_tokens=4096)
        assert budget == 64000
        budget_gpt = resolve_dynamic_token_budget(prompt=p, model="gpt-6", requested_tokens=4096)
        assert budget_gpt == 65536

    # On GLM-5.3, deep tasks must receive 32,768 tokens
    for p in deep_prompts:
        budget = resolve_dynamic_token_budget(prompt=p, model="z-ai/glm-5.3", requested_tokens=4096)
        assert budget == 32768

def test_task_hint_triggers_deep_budget():
    """Verify that task_hint expands budget dynamically even for short prompts."""
    budget = resolve_dynamic_token_budget(
        prompt="Synthesize candidate.",
        model="opus-5.5",
        task_hint="code_generation",
        requested_tokens=2048
    )
    assert budget == 128000

    budget = resolve_dynamic_token_budget(
        prompt="Analyze results.",
        model="claude-3-7-sonnet",
        task_hint="deep_synthesis",
        override_tokens=1000
    )
    assert budget == 64000

def test_non_deep_tasks_respect_small_explicit_limits():
    """Verify that non-deep tasks (e.g. single number extraction or quick summary) honor explicit constraints."""
    simple_prompt = "Return a float score between 0.0 and 1.0 representing relevance."
    budget = resolve_dynamic_token_budget(
        prompt=simple_prompt,
        model="opus-5.5",
        requested_tokens=50
    )
    assert budget == 50

    summary_prompt = "Give a 2-sentence summary of this observation."
    budget = resolve_dynamic_token_budget(
        prompt=summary_prompt,
        model="gpt-6",
        override_tokens=250
    )
    assert budget == 250
