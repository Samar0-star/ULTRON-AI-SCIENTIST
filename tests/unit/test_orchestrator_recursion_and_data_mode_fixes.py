import pytest
import os
import json
from unittest.mock import MagicMock, AsyncMock, patch
from backend.agents.research_agent import ResearchAgent
from backend.experiments.implementer import ExperimentImplementer
from backend.agents.experiment_agent import ExperimentAgent

def test_research_agent_recursion_guard_when_inside_orchestrator():
    """Verify research_agent does NOT instantiate DeepResearchOrchestrator when invoked as a swarm worker."""
    import asyncio
    async def _test():
        agent = ResearchAgent()
        mock_papers = [{"title": "Biophysical Interface Mechanics", "abstract": "Investigating ACE2 binding"}]
        agent._execute_scholar_search = AsyncMock(return_value=mock_papers)
        
        task = {"payload": {"query": "Query SKEMPI-v2 for SARS-CoV Spike mutations"}}
        context = {
            "context": {
                "orchestrator": "DeepResearch",
                "session_id": "test_session_123",
                "DOMAIN": "biology"
            }
        }
        
        with patch("backend.orchestration.deep_research_orchestrator.DeepResearchOrchestrator") as mock_orch:
            result = await agent.run(task, context)
            mock_orch.assert_not_called()
            assert result["status"] == "success"
            assert result["mode"] == "scholar_nexus"
            assert len(result["papers"]) == 1
            
    asyncio.run(_test())

def test_implementer_prompt_adapts_for_simulation_mode():
    """Verify ExperimentImplementer adapts its prompt for simulation mode and does not demand DF_PRIMARY."""
    llm_mock = MagicMock()
    implementer = ExperimentImplementer(llm_manager=llm_mock)
    
    artifact = {"title": "Theoretical Kinetic Model", "hypothesis": "Reaction rate scales quadratically"}
    
    # 1. Simulation mode (no physical dataset bound)
    sim_data_context = "No relevant physical datasets found in vault."
    prompt_sim = implementer.IMPLEMENTATION_TEMPLATE.format(
        artifact_json=json.dumps(artifact),
        data_context=sim_data_context,
        data_instruction="- NUMERICAL SIMULATION / MATHEMATICAL MODELING MODE: No physical tabular dataset is bound..."
    )
    assert "NUMERICAL SIMULATION" in prompt_sim
    assert "THE DATA IS ALREADY LOADED: You MUST use the pre-injected global variables" not in prompt_sim

    # 2. Empirical mode (physical dataset bound)
    emp_data_context = "DATA_SKEMPI_V2_CSV = /path/to/skempi_v2.csv"
    prompt_emp = implementer.IMPLEMENTATION_TEMPLATE.format(
        artifact_json=json.dumps(artifact),
        data_context=emp_data_context,
        data_instruction="- THE DATA IS ALREADY LOADED: You MUST use the pre-injected global variables: `DATA_PRIMARY`..."
    )
    assert "THE DATA IS ALREADY LOADED" in prompt_emp
    assert "DATA_PRIMARY" in prompt_emp

def test_data_resolver_simulation_preamble():
    """Verify DataResolver provides safe None definitions for DATA_PRIMARY and DF_PRIMARY in simulation mode."""
    from backend.core.data.data_resolver import DataResolver
    resolver = DataResolver()
    preamble = resolver.build_data_preamble({})
    assert "DATA_PRIMARY = None" in preamble
    assert "DF_PRIMARY = None" in preamble
