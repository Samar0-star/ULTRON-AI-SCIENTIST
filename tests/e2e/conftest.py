"""
Pytest configuration and common fixtures for ULTRON Modernization E2E Test Suite.
"""
import os
import sys
import shutil
import tempfile
from pathlib import Path
from typing import Generator
import pytest
import pandas as pd
import numpy as np

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(scope="session")
def project_root() -> Path:
    """Return the canonical project root path."""
    return PROJECT_ROOT


@pytest.fixture(autouse=True)
def clean_repo_root_guard():
    """
    Guard against polluting the repository root with temporary mock files
    or godzilla_* legacy dumps during testing.
    """
    # Snapshot existing files in root
    initial_root_files = set(os.listdir(PROJECT_ROOT))
    yield
    # Check if any new godzilla_* or unwanted temp files were created
    current_root_files = set(os.listdir(PROJECT_ROOT))
    new_files = current_root_files - initial_root_files
    polluting_files = [f for f in new_files if "godzilla" in f.lower() or f.endswith(".tmp")]
    if polluting_files:
        # Clean them up to keep workspace clean, but fail the test
        for f in polluting_files:
            try:
                p = PROJECT_ROOT / f
                if p.is_file():
                    p.unlink()
                elif p.is_dir():
                    shutil.rmtree(p)
            except Exception:
                pass
        pytest.fail(f"Test polluted repo root with files: {polluting_files}")


@pytest.fixture
def clean_env() -> Generator[None, None, None]:
    """Preserve and restore os.environ across test execution."""
    old_env = os.environ.copy()
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(old_env)


@pytest.fixture
def sample_experiment_df() -> pd.DataFrame:
    """Generate a clean synthetic scientific dataset for ML, stats, and viz testing."""
    np.random.seed(42)
    n_samples = 120
    group = np.random.choice(["control", "treatment"], size=n_samples)
    feature_a = np.random.normal(loc=10.0, scale=2.0, size=n_samples)
    feature_b = np.random.exponential(scale=1.5, size=n_samples)
    # Treatment has higher target response
    target = np.where(group == "treatment", feature_a * 1.8 + feature_b + np.random.normal(0, 0.5, n_samples),
                                            feature_a * 1.0 + feature_b + np.random.normal(0, 0.5, n_samples))
    return pd.DataFrame({
        "sample_id": [f"SMP_{i:04d}" for i in range(n_samples)],
        "group": group,
        "feature_a": feature_a,
        "feature_b": feature_b,
        "target": target
    })


@pytest.fixture
def high_dimensional_df() -> pd.DataFrame:
    """Generate a wide DataFrame with >1,000 columns for testing boundary un-choking."""
    np.random.seed(42)
    n_samples = 15
    n_cols = 1050
    data = {f"gene_marker_{i:04d}": np.random.randn(n_samples) for i in range(n_cols)}
    data["target"] = np.random.choice([0, 1], size=n_samples)
    return pd.DataFrame(data)
