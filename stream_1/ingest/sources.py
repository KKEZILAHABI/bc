"""Where the raw tables come from: the pinned files or HDX."""

import hashlib
import io
import logging
import time
from dataclasses import dataclass
from pathlib import Path

import httpx
import pandas as pd

from stream_1.ingest.errors import IngestError

logger = logging.getLogger(__name__)

RAW_DIR = Path(__file__).parents[1] / "data" / "raw"
PRICES_FILE = "wfp_food_prices_ken.csv"
MARKETS_FILE = "wfp_markets_ken.csv"
CHECKSUMS_FILE = "CHECKSUMS.sha256"
PINNED_LAST_MONTH = "2026-09"

CATALOGUE_URL = "https://data.humdata.org/api/3/action/package_show"
DATASET = "wfp-food-prices-for-kenya"
TIMEOUT_SECONDS = 60
ATTEMPTS = 3
WAIT_SECONDS = 10


@dataclass(frozen=True)
class RawPrices:
    """A price CSV and the SHA-256 of its bytes."""

    content: bytes
    checksum: str
    last_month: str | None = None  # rows after this month are ignored

    def table(self) -> pd.DataFrame:
        """Parse the CSV, all columns as text."""
        table = read_table(self.content)
        if self.last_month is None or "date" not in table.columns:
            return table
        ignored = table["date"].str.strip().str[:7] > self.last_month
        logger.info("ingest: %d rows after %s ignored", int(ignored.sum()), self.last_month)
        return table[~ignored]


def read_table(content: bytes) -> pd.DataFrame:
    """Parse a CSV with every value as text; an empty cell is an empty string."""
    return pd.read_csv(io.BytesIO(content), dtype=str, keep_default_na=False)


def load_pinned(directory: Path = RAW_DIR) -> RawPrices:
    """Read the pinned price file, after checking its SHA-256."""
    content, checksum = _read_checked(directory, PRICES_FILE)
    return RawPrices(content, checksum, PINNED_LAST_MONTH)


def load_markets(directory: Path = RAW_DIR) -> pd.DataFrame:
    """Read the pinned markets table, after checking its SHA-256."""
    return read_table(_read_checked(directory, MARKETS_FILE)[0])


def _read_checked(directory: Path, name: str) -> tuple[bytes, str]:
    lines = (directory / CHECKSUMS_FILE).read_text().splitlines()
    expected = {file: checksum for checksum, file in (line.split() for line in lines if line)}
    if name not in expected:
        raise IngestError(f"{name} is not listed in {CHECKSUMS_FILE}")
    content = (directory / name).read_bytes()
    checksum = hashlib.sha256(content).hexdigest()
    if checksum != expected[name]:
        raise IngestError(f"checksum mismatch for {name}: expected {expected[name]}, is {checksum}")
    return content, checksum


def load_hdx(transport: httpx.BaseTransport | None = None) -> RawPrices:
    """Download the newest price file from HDX. The transport is replaced in tests."""
    with httpx.Client(
        timeout=TIMEOUT_SECONDS, follow_redirects=True, transport=transport
    ) as client:
        for attempt in range(1, ATTEMPTS + 1):
            try:
                content = _download(client)
                return RawPrices(content, hashlib.sha256(content).hexdigest())
            except httpx.HTTPError as error:
                logger.warning("ingest: HDX attempt %d of %d: %r", attempt, ATTEMPTS, error)
                if attempt == ATTEMPTS:
                    raise IngestError(f"HDX failed after {ATTEMPTS} attempts: {error!r}") from error
                time.sleep(WAIT_SECONDS)
    raise AssertionError("unreachable")


def _download(client: httpx.Client) -> bytes:
    """Find the price file in the catalogue and fetch it."""
    catalogue = client.get(CATALOGUE_URL, params={"id": DATASET}).raise_for_status().json()
    urls = [str(resource.get("url", "")) for resource in catalogue["result"]["resources"]]
    matches = [url for url in urls if url.endswith(PRICES_FILE)]
    if not matches:
        raise IngestError(f"HDX dataset {DATASET} has no resource ending in {PRICES_FILE}")
    return client.get(matches[0]).raise_for_status().content
