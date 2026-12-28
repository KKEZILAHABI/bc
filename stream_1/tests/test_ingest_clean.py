"""Cleaning on small made-up rows, the pinned files, and the golden numbers without a label."""

import shutil
from pathlib import Path

import pandas as pd
import pytest

from stream_1.common.months import parse_month, shift_month
from stream_1.ingest.clean import (
    DROPPED_PRICE,
    DROPPED_PRICETYPE,
    DROPPED_SERIES,
    DROPPED_TAG,
    PRICE_COLUMNS,
    CleanData,
    clean,
)
from stream_1.ingest.errors import IngestError
from stream_1.ingest.sources import (
    MARKETS_FILE,
    PRICES_FILE,
    RAW_DIR,
    load_markets,
    load_pinned,
)

BASE = {
    "date": "2024-01-15",
    "admin1": "A",
    "admin2": "B",
    "market": "Kitui",
    "market_id": "187",
    "latitude": "-1.37",
    "longitude": "38.02",
    "category": "cereals and tubers",
    "commodity": "Maize",
    "commodity_id": "51",
    "unit": "KG",
    "priceflag": "actual",
    "pricetype": "Wholesale",
    "currency": "KES",
    "price": "40",
    "usdprice": "0.3",
}
BAG = {"commodity": "Maize (white, dry)", "unit": "90 KG"}
KIBUYE = {
    "market": "Kibuye (Kisumu)",
    "market_id": "5671",
    "latitude": "-0.09",
    "longitude": "34.77",
}
KISUMU = {"market": "Kisumu", "market_id": "186", "latitude": "-0.1", "longitude": "34.75"}
MARKETS = pd.DataFrame(
    [
        {"market_id": "#loc+market+code", "market": "#loc+market+name"},
        {"market_id": "187", "market": "Kitui", "latitude": "-1.5", "longitude": "38.5"},
        {k: KIBUYE[k] for k in ("market_id", "market", "latitude", "longitude")},
    ]
).fillna("")


def _clean(*changes: dict[str, str]) -> CleanData:
    rows = pd.DataFrame([BASE | change for change in changes], columns=list(PRICE_COLUMNS))
    return clean(rows, MARKETS)


def _prices(data: CleanData) -> list[tuple]:
    return list(data.prices.itertuples(index=False, name=None))


def test_drops_each_unwanted_row_for_its_own_reason() -> None:
    data = _clean(
        {},
        {"date": "#date", "price": "#value"},
        {"pricetype": "Retail"},
        {"unit": "90 KG"},
        {"commodity": "Maize (white, dry)"},
        {"commodity": "Maize (white)"},
        {"commodity": "Maize flour"},
        {"price": "0"},
        {"price": "-3"},
        {"price": ""},
    )
    assert _prices(data) == [(187, "2024-01", 40.0)]
    assert data.rows_kept == 1
    assert data.rows_dropped == {
        DROPPED_TAG: 1,
        DROPPED_PRICETYPE: 1,
        DROPPED_SERIES: 4,
        DROPPED_PRICE: 3,
    }


def test_trims_text_and_keeps_low_prices_and_any_priceflag() -> None:
    data = _clean({"pricetype": " Wholesale ", "unit": "KG ", "price": "8", "priceflag": "x"})
    assert _prices(data) == [(187, "2024-01", 8.0)]


def test_converts_a_90_kg_bag_from_price_not_usdprice() -> None:
    assert _prices(_clean(BAG | {"price": "4500"})) == [(187, "2024-01", 50.0)]


def test_overlapping_rows_become_their_mean() -> None:
    data = _clean({"price": "40"}, BAG | {"price": "4500"}, {"price": "60", "date": "2024-01-20"})
    assert _prices(data) == [(187, "2024-01", 50.0)]
    assert data.rows_kept == 3


def test_linked_market_keeps_the_new_identity_even_when_the_old_row_is_newer() -> None:
    data = _clean(
        KIBUYE | {"date": "2024-01-15", "price": "40"},
        KISUMU | {"market": " KISUMU ", "date": "2024-01-20", "price": "50"},
        KISUMU | {"date": "2024-02-15", "price": "60"},
    )
    assert _prices(data) == [(5671, "2024-01", 45.0), (5671, "2024-02", 60.0)]
    assert data.markets.values.tolist() == [[5671, "Kibuye (Kisumu)", -0.09, 34.77]]


def test_linked_market_without_own_price_rows_uses_the_markets_table() -> None:
    data = _clean(KISUMU)
    assert data.markets.values.tolist() == [[5671, "Kibuye (Kisumu)", -0.09, 34.77]]


def test_name_and_coordinates_come_from_the_newest_row() -> None:
    data = _clean(
        {"date": "2024-03-15", "market": "Kitui new", "latitude": "-1.4"},
        {"date": "2024-02-15"},
    )
    assert data.markets.values.tolist() == [[187, "Kitui new", -1.4, 38.02]]


def test_empty_coordinate_comes_from_the_markets_table() -> None:
    data = _clean({"latitude": ""})
    assert data.markets.values.tolist() == [[187, "Kitui", -1.5, 38.02]]


def test_refuses_data_it_cannot_use() -> None:
    with pytest.raises(IngestError, match="no rows left"):
        _clean({"pricetype": "Retail"})
    with pytest.raises(IngestError, match="missing columns: price"):
        clean(pd.DataFrame([BASE]).drop(columns="price"), MARKETS)
    with pytest.raises(IngestError, match="no coordinates"):
        _clean({"market": "New", "market_id": "9", "latitude": ""})
    with pytest.raises(ValueError):
        _clean({"price": "abc"})


def test_month_arithmetic_crosses_years() -> None:
    assert shift_month("2026-01", -3) == "2025-10"
    assert shift_month("2025-12", 1) == "2026-01"
    assert shift_month("2025-12", 0) == "2025-12"
    with pytest.raises(ValueError):
        parse_month("2026-13")


@pytest.fixture(scope="module")
def pinned() -> CleanData:
    return clean(load_pinned().table(), load_markets())


@pytest.mark.parametrize("name", [PRICES_FILE, MARKETS_FILE])
def test_changed_pinned_file_is_refused(tmp_path: Path, name: str) -> None:
    directory = tmp_path / "raw"
    shutil.copytree(RAW_DIR, directory)
    with (directory / name).open("ab") as file:
        file.write(b"\n")
    load = load_pinned if name == PRICES_FILE else load_markets
    with pytest.raises(IngestError, match="checksum mismatch"):
        load(directory)


def test_golden_counts(pinned: CleanData) -> None:
    assert len(pinned.markets) == 20
    assert len(pinned.prices) == 1257
    assert pinned.prices["month"].nunique() == 248
    assert pinned.prices["month"].min() == "2006-01"
    assert pinned.prices["month"].max() == "2026-09"
    assert set(pinned.prices["market_id"]) == set(pinned.markets["market_id"])


def test_golden_markets_per_month(pinned: CleanData) -> None:
    per_month = pinned.prices.groupby("month").size()
    assert per_month.median() == 5
    assert round(per_month.mean(), 2) == 5.07
    assert (per_month.min(), per_month.max()) == (1, 16)
    assert (per_month > 5).sum() == 32


def test_golden_months_per_market(pinned: CleanData) -> None:
    per_market = pinned.prices.groupby("market_id").size()
    assert (per_market >= 36).sum() == 7
    assert (per_market >= 63).sum() == 5
