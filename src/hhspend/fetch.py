"""Download OpenDOSM datasets (parquet) with a local cache.

Each dataset is a file on storage.dosm.gov.my, listed in the data.gov.my catalogue.
Downloads are cached in data/raw/ and logged to data/raw/_retrieved.json so
data/SOURCES.md can record the retrieval date.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
CATALOGUE = "https://data.gov.my/data-catalogue/{id}"

# catalogue id -> parquet URL (from datagovmy-meta, checked 2026-11-12)
DATASETS: dict[str, str] = {
    "hies_state": "https://storage.dosm.gov.my/hies/hies_state.parquet",
    "hies_district": "https://storage.dosm.gov.my/hies/hies_district.parquet",
    "hies_state_percentile": "https://storage.dosm.gov.my/hies/hies_state_percentile.parquet",
    "hh_income_state": "https://storage.dosm.gov.my/hies/hh_income_state.parquet",
    "hh_income": "https://storage.dosm.gov.my/hies/hh_income.parquet",
    "cpi_state": "https://storage.dosm.gov.my/cpi/cpi_2d_state.parquet",
    "cpi_headline": "https://storage.dosm.gov.my/cpi/cpi_2d.parquet",
    "cpi_lowincome": "https://storage.dosm.gov.my/cpi/cpi_2d_lowincome.parquet",
    "population_state": "https://storage.dosm.gov.my/population/population_state.parquet",
    "hh_profile_state": "https://storage.dosm.gov.my/demography/hh_lq_state.parquet",
    "hh_access_internet": "https://storage.dosm.gov.my/icths/hh_access_internet.parquet",
}


def _log_path() -> Path:
    return RAW_DIR / "_retrieved.json"


def retrieval_log() -> dict[str, str]:
    p = _log_path()
    return json.loads(p.read_text()) if p.exists() else {}


def fetch(dataset_id: str, refresh: bool = False) -> pd.DataFrame:
    """Return a dataset as a DataFrame, downloading it if not cached."""
    url = DATASETS[dataset_id]
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"{dataset_id}.parquet"
    if refresh or not path.exists():
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        path.write_bytes(resp.content)
        log = retrieval_log()
        log[dataset_id] = date.today().isoformat()
        _log_path().write_text(json.dumps(log, indent=2))
    return pd.read_parquet(path)


def fetch_all(refresh: bool = False) -> dict[str, pd.DataFrame]:
    return {k: fetch(k, refresh=refresh) for k in DATASETS}
