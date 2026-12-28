"""The export-samples command: write contracts/samples/ from the pinned CSV."""

from pathlib import Path

import pandas as pd

from stream_1.adapters import stream2
from stream_1.common.handoff import COLUMNS, validate_handoff
from stream_1.ingest.clean import clean
from stream_1.ingest.sources import load_markets, load_pinned

SAMPLES_DIR = Path(__file__).parents[2] / "contracts" / "samples"


def export_samples(directory: Path = SAMPLES_DIR) -> None:
    """Write prices, markets and features (with label), and check each file."""
    data = clean(load_pinned().table(), load_markets())
    functions = stream2()
    features = functions.build_features(data.prices, data.markets).merge(
        functions.label_market_months(data.prices),
        on=["market_id", "month"],
        how="left",
        validate="one_to_one",
    )
    tables: dict[str, pd.DataFrame] = {
        "prices": data.prices,
        "markets": data.markets,
        "features": features,
    }
    directory.mkdir(parents=True, exist_ok=True)
    for kind, table in tables.items():
        path = directory / f"{kind}.parquet"
        table[list(COLUMNS[kind])].to_parquet(path, index=False)
        problems = validate_handoff(kind, path)
        if problems:
            raise ValueError(f"{path} breaks contract 4: {'; '.join(problems)}")
        print(f"{path}: {len(table)} rows")
