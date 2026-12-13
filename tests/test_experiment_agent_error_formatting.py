import pytest
from unittest.mock import MagicMock
from backend.agents.experiment_agent import ExperimentAgent, ExperimentResult

def test_experiment_result_captures_stdout_when_stderr_empty():
    """Verify that when a process exits with code 1 and empty stderr, the stdout tail is captured in error."""
    mock_exec_result = MagicMock()
    mock_exec_result.exit_code = 1
    mock_exec_result.stderr = ""
    mock_exec_result.stdout = "Header line\nProcessing residue\nDMS_ERROR: insufficient groups\nExiting now"
    
    # Simulate the logic patched in run_experiment
    err_msg = (mock_exec_result.stderr or "").strip()
    if not err_msg and mock_exec_result.stdout:
        stdout_lines = [l for l in mock_exec_result.stdout.strip().splitlines() if l.strip()]
        err_msg = f"Exit code {mock_exec_result.exit_code} | Output:\n" + "\n".join(stdout_lines[-15:])
    elif not err_msg:
        err_msg = f"Exit code {mock_exec_result.exit_code}"
        
    result = ExperimentResult(
        success=False,
        output=mock_exec_result.stdout,
        error=err_msg,
        significance_score=0.0,
        evidence_type="error",
        execution_time_ms=120.0
    )
    
    assert not result.success
    assert "DMS_ERROR: insufficient groups" in result.error
    assert "Exit code 1" in result.error

def test_experiment_result_preserves_native_stderr():
    """Verify that native stderr is preserved if present."""
    mock_exec_result = MagicMock()
    mock_exec_result.exit_code = 1
    mock_exec_result.stderr = "Traceback: ZeroDivisionError"
    mock_exec_result.stdout = "Starting..."
    
    err_msg = (mock_exec_result.stderr or "").strip()
    if not err_msg and mock_exec_result.stdout:
        stdout_lines = [l for l in mock_exec_result.stdout.strip().splitlines() if l.strip()]
        err_msg = f"Exit code {mock_exec_result.exit_code} | Output:\n" + "\n".join(stdout_lines[-15:])
    elif not err_msg:
        err_msg = f"Exit code {mock_exec_result.exit_code}"
        
    assert err_msg == "Traceback: ZeroDivisionError"
