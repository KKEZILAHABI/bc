from pathlib import Path

import pandas as pd
import pytest

SAMPLE = Path(__file__).resolve().parents[2] / "contracts" / "samples" / "features.parquet"


@pytest.fixture(scope="session")
def sample_features() -> pd.DataFrame:
    """The committed sample (contract 4): 1,257 market-months with their labels."""
    return pd.read_parquet(SAMPLE)
