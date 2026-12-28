"""The cleaning steps of contract 1: raw WFP tables in, clean markets and prices out."""

from dataclasses import dataclass

import pandas as pd

from stream_1.common.months import parse_month
from stream_1.ingest.errors import IngestError

PRICE_COLUMNS = (
    "date",
    "admin1",
    "admin2",
    "market",
    "market_id",
    "latitude",
    "longitude",
    "category",
    "commodity",
    "commodity_id",
    "unit",
    "priceflag",
    "pricetype",
    "currency",
    "price",
    "usdprice",
)
MARKET_COLUMNS = ("market_id", "market", "latitude", "longitude")

# (commodity, unit) of each series that is kept, and what its price is divided by
SERIES_DIVISORS = {("Maize", "KG"): 1, ("Maize (white, dry)", "90 KG"): 90}

LINKED_MARKETS = {
    "Kisumu": "Kibuye (Kisumu)",
    "Mombasa": "Kongowea (Mombasa)",
    "Nairobi": "Wakulima (Nairobi)",
    "Nakuru": "Wakulima (Nakuru)",
}

DROPPED_TAG = "HDX tag row"
DROPPED_PRICETYPE = "not wholesale"
DROPPED_SERIES = "other commodity or unit"
DROPPED_PRICE = "missing, zero or negative price"


@dataclass(frozen=True)
class CleanData:
    """Clean tables, and what happened to the raw rows."""

    markets: pd.DataFrame  # market_id, name, latitude, longitude
    prices: pd.DataFrame  # market_id, month, price_kes_per_kg
    rows_kept: int
    rows_dropped: dict[str, int]


def clean(raw_prices: pd.DataFrame, raw_markets: pd.DataFrame) -> CleanData:
    """Apply the 8 steps of contract 1, in order. Both raw tables hold only text."""
    _require_columns(raw_prices, PRICE_COLUMNS, "price table")
    _require_columns(raw_markets, MARKET_COLUMNS, "markets table")
    dropped: dict[str, int] = {}

    def keep(rows: pd.DataFrame, mask: pd.Series, reason: str) -> pd.DataFrame:
        dropped[reason] = int((~mask).sum())
        return rows[mask]

    # Step 1
    rows = keep(raw_prices, ~raw_prices["date"].str.startswith("#"), DROPPED_TAG)
    rows = _trim(rows)
    # Step 2
    rows = keep(rows, rows["pricetype"] == "Wholesale", DROPPED_PRICETYPE)
    # Step 3
    series = pd.Series(
        list(zip(rows["commodity"], rows["unit"], strict=True)), index=rows.index, dtype=object
    )
    rows = keep(rows, series.isin(list(SERIES_DIVISORS)), DROPPED_SERIES)
    # Step 4. Text that is not a number is an error, not a missing price
    rows = rows.assign(price=pd.to_numeric(rows["price"]))
    rows = keep(rows, rows["price"] > 0, DROPPED_PRICE)
    if rows.empty:
        raise IngestError("no rows left after cleaning")
    # Step 5
    divisors = series[rows.index].map(SERIES_DIVISORS)
    rows = rows.assign(price_kes_per_kg=rows["price"] / divisors)
    # Step 6
    rows = rows.assign(month=rows["date"].str[:7].map(parse_month))
    # Step 7
    markets, rows = _link_markets(rows, _trim(raw_markets))
    # Step 8
    prices = rows.groupby(["market_id", "month"], as_index=False)["price_kes_per_kg"].mean()
    return CleanData(markets, prices, len(rows), dropped)


def _require_columns(table: pd.DataFrame, columns: tuple[str, ...], name: str) -> None:
    missing = [column for column in columns if column not in table.columns]
    if missing:
        raise IngestError(f"{name}: missing columns: {', '.join(missing)}")


def _trim(table: pd.DataFrame) -> pd.DataFrame:
    return table.apply(lambda column: column.str.strip())


def _link_markets(
    rows: pd.DataFrame, raw_markets: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Give renamed markets their new market_id, and describe each market once."""
    targets = {old.casefold(): new.casefold() for old, new in LINKED_MARKETS.items()}
    names = rows["market"].str.casefold()
    target_ids = {
        target: _target_id(target, rows, names, raw_markets)
        for target in targets.values()
        if names.map(targets).eq(target).any()
    }
    old_rows = names.isin(list(targets))
    linked_ids = names.map(targets).map(target_ids)
    rows = rows.assign(market_id=rows["market_id"].where(~old_rows, linked_ids).astype(int))

    # The new market keeps its own name and coordinates, so its old rows do not describe it
    newest = (
        rows[~old_rows].sort_values("date", kind="stable").drop_duplicates("market_id", keep="last")
    )
    described = {
        row.market_id: (row.market, row.latitude, row.longitude) for row in newest.itertuples()
    }
    listed = {
        int(row.market_id): (row.market, row.latitude, row.longitude)
        for row in raw_markets.itertuples()
        if not row.market_id.startswith("#")
    }
    records = []
    for market_id in sorted(set(rows["market_id"])):
        name, latitude, longitude = described.get(market_id) or listed[market_id]
        _, listed_latitude, listed_longitude = listed.get(market_id, ("", "", ""))
        latitude, longitude = latitude or listed_latitude, longitude or listed_longitude
        if not latitude or not longitude:
            raise IngestError(f"market {market_id} ({name}) has no coordinates in either table")
        records.append((market_id, name, float(latitude), float(longitude)))
    columns = ["market_id", "name", "latitude", "longitude"]
    return pd.DataFrame(records, columns=columns), rows


def _target_id(target: str, rows: pd.DataFrame, names: pd.Series, raw_markets: pd.DataFrame) -> str:
    """Find the market_id of a linked market: newest price row first, then the markets table."""
    own_rows = rows[names == target].sort_values("date", kind="stable")
    if not own_rows.empty:
        return own_rows["market_id"].iloc[-1]
    listed = raw_markets[raw_markets["market"].str.casefold() == target]
    if listed.empty:
        raise IngestError(f"linked market {target!r} is in neither table")
    return listed["market_id"].iloc[0]
