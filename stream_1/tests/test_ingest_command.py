"""The ingest command on the test database. HDX is a fake HTTP response, never the internet."""

import hashlib

import httpx
import pytest

from stream_1.common.db import connect
from stream_1.common.settings import get_settings
from stream_1.ingest import sources
from stream_1.ingest.clean import PRICE_COLUMNS
from stream_1.ingest.errors import IngestError
from stream_1.pipeline.__main__ import main
from stream_1.pipeline.ingest import ingest

FILE_URL = "https://example.org/download/wfp_food_prices_ken.csv"


def _csv(prices: dict[str, float], columns: tuple[str, ...] = PRICE_COLUMNS) -> bytes:
    """Build a price file for one market, from month to price."""
    lines = [",".join(columns)]
    for month, price in prices.items():
        row = {
            "date": f"{month}-15",
            "market": "Kitui",
            "market_id": "187",
            "latitude": "-1.37",
            "longitude": "38.02",
            "commodity": "Maize",
            "unit": "KG",
            "pricetype": "Wholesale",
            "price": str(price),
        }
        lines.append(",".join(row.get(column, "") for column in columns))
    return "\n".join(lines).encode()


def _hdx(content: bytes) -> httpx.MockTransport:
    """Answer the catalogue request, then the download."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/3/action/package_show":
            assert request.url.params["id"] == "wfp-food-prices-for-kenya"
            urls = ["https://example.org/wfp_markets_ken.csv", FILE_URL]
            resources = [{"url": url} for url in urls]
            return httpx.Response(200, json={"success": True, "result": {"resources": resources}})
        assert str(request.url) == FILE_URL
        return httpx.Response(200, content=content)

    return httpx.MockTransport(handler)


def _stored(url: str) -> dict[str, float]:
    with connect(url) as conn:
        return dict(
            conn.execute("SELECT month, price_kes_per_kg FROM prices_monthly ORDER BY month")
        )


def _last_run(url: str) -> tuple:
    with connect(url) as conn:
        row = conn.execute(
            "SELECT month, step, trigger, status, error, data_checksum, finished_at IS NOT NULL"
            " FROM pipeline_runs ORDER BY pipeline_run_id DESC LIMIT 1"
        ).fetchone()
    assert row is not None
    return row


def _tables(url: str) -> list[list[tuple]]:
    with connect(url) as conn:
        return [
            conn.execute("SELECT * FROM markets ORDER BY market_id").fetchall(),
            conn.execute("SELECT * FROM prices_monthly ORDER BY market_id, month").fetchall(),
        ]


def test_pinned_ingest_twice(
    fresh_database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DATABASE_URL", fresh_database_url)
    get_settings.cache_clear()
    try:
        main(["ingest", "--month", "2026-09", "--source", "pinned"])
        first = _tables(fresh_database_url)
        checksum = hashlib.sha256((sources.RAW_DIR / sources.PRICES_FILE).read_bytes()).hexdigest()
        assert _last_run(fresh_database_url) == (
            "2026-09", "ingest", "manual", "success", None, checksum, True,
        )  # fmt: skip
        main(["ingest", "--month", "2026-09", "--source", "pinned"])
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
    assert [len(rows) for rows in first] == [20, 1257]
    assert _tables(fresh_database_url) == first
    assert _last_run(fresh_database_url)[3] == "skipped"
    printed = capsys.readouterr().out
    assert "months added: 248 (1257 market-months)" in printed
    assert "months added: 0 (0 market-months)" in printed
    assert "revisions ignored: 0" in printed


def test_month_is_an_upper_limit(fresh_database_url: str) -> None:
    result = ingest("2006-03", "pinned", url=fresh_database_url)
    assert (result.status, result.months_added) == ("success", 3)
    result = ingest("2006-04", "pinned", url=fresh_database_url)
    assert (result.status, result.months_added) == ("success", 1)


def test_pinned_month_after_the_cutoff_waits_but_keeps_the_rows(fresh_database_url: str) -> None:
    result = ingest("2026-10", "pinned", url=fresh_database_url)
    assert (result.status, result.market_months_added) == ("waiting", 1257)
    assert _last_run(fresh_database_url)[3] == "waiting"


def test_hdx_success_then_new_month_then_waiting(fresh_database_url: str) -> None:
    url = fresh_database_url
    first = _csv({"2026-08": 40, "2026-09": 41})
    result = ingest("2026-09", "hdx", url=url, transport=_hdx(first))
    assert (result.status, result.months_added) == ("success", 2)
    assert _last_run(url)[5] == hashlib.sha256(first).hexdigest()

    second = _csv({"2026-08": 40, "2026-09": 41, "2026-10": 42})
    result = ingest("2026-10", "hdx", url=url, transport=_hdx(second))
    assert (result.status, result.months_added) == ("success", 1)

    result = ingest("2026-11", "hdx", url=url, transport=_hdx(second))
    assert (result.status, result.months_added) == ("waiting", 0)
    assert _last_run(url)[3:5] == ("waiting", None)
    assert _stored(url) == {"2026-08": 40, "2026-09": 41, "2026-10": 42}


def test_hdx_keeps_stored_prices_and_counts_revisions(fresh_database_url: str) -> None:
    url = fresh_database_url
    ingest("2026-09", "hdx", url=url, transport=_hdx(_csv({"2026-08": 40, "2026-09": 41})))
    revised = _hdx(_csv({"2026-08": 44, "2026-09": 41}))
    result = ingest("2026-09", "hdx", url=url, transport=revised)
    assert (result.status, result.revisions_ignored) == ("skipped", 1)
    assert _stored(url) == {"2026-08": 40, "2026-09": 41}


def test_hdx_accepts_late_months_only_inside_the_window(fresh_database_url: str) -> None:
    url = fresh_database_url
    ingest("2026-09", "hdx", url=url, transport=_hdx(_csv({"2026-09": 41})))
    late = _hdx(_csv({"2026-05": 37, "2026-06": 38, "2026-09": 41}))
    assert ingest("2026-05", "hdx", url=url, transport=late).status == "skipped"
    assert _stored(url) == {"2026-09": 41}
    assert ingest("2026-09", "hdx", url=url, transport=late).status == "success"
    assert _stored(url) == {"2026-06": 38, "2026-09": 41}


def test_hdx_missing_column_fails(fresh_database_url: str) -> None:
    columns = tuple(column for column in PRICE_COLUMNS if column != "unit")
    content = _csv({"2026-09": 41}, columns)
    with pytest.raises(IngestError, match="missing columns: unit"):
        ingest("2026-09", "hdx", url=fresh_database_url, transport=_hdx(content))
    status, error, checksum, finished = _last_run(fresh_database_url)[3:]
    assert (status, finished) == ("failed", True)
    assert "missing columns: unit" in error
    assert checksum == hashlib.sha256(content).hexdigest()
    assert _stored(fresh_database_url) == {}


def _count_waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    waits: list[float] = []
    monkeypatch.setattr(sources.time, "sleep", waits.append)
    return waits


def test_hdx_three_network_failures_fail(
    fresh_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    waits = _count_waits(monkeypatch)
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        raise httpx.ConnectError("no network", request=request)

    with pytest.raises(IngestError, match="after 3 attempts"):
        ingest("2026-09", "hdx", url=fresh_database_url, transport=httpx.MockTransport(handler))
    assert len(requests) == 3
    assert waits == [10, 10]
    assert _last_run(fresh_database_url)[3] == "failed"


def test_hdx_recovers_on_the_third_attempt(
    fresh_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    waits = _count_waits(monkeypatch)
    good = _hdx(_csv({"2026-09": 41}))
    failures = [503, 503]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(failures.pop()) if failures else good.handler(request)

    transport = httpx.MockTransport(handler)
    assert ingest("2026-09", "hdx", url=fresh_database_url, transport=transport).status == "success"
    assert waits == [10, 10]


@pytest.mark.parametrize("arguments", [[], ["--month", "2026-13"]])
def test_command_needs_a_valid_month(arguments: list[str]) -> None:
    with pytest.raises(SystemExit) as stopped:
        main(["ingest", *arguments])
    assert stopped.value.code == 2
