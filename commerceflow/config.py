"""
Store configuration.

A store config (configs/<store>.yml) says whose data this is and how to read it:
display name and currency, which adapter maps its exports onto the data contract,
where the exports live, and where the warehouse and model artifacts go.

The active config comes from the COMMERCEFLOW_CONFIG environment variable, falling
back to configs/olist.yml. DUCKDB_PATH, if set, still overrides the warehouse path
(dbt and older scripts read it).
"""

import os
from dataclasses import dataclass, field
from functools import lru_cache

import yaml

DEFAULT_CONFIG = "configs/olist.yml"


@dataclass(frozen=True)
class StoreConfig:
    path: str
    name: str
    slug: str
    currency_code: str
    currency_symbol: str
    adapter: str
    source_dir: str
    duckdb_path: str
    artifacts_dir: str
    ml: dict = field(default_factory=dict)

    @property
    def late_model_dir(self) -> str:
        return os.path.join(self.artifacts_dir, "late_delivery")

    @property
    def customer_value_dir(self) -> str:
        return os.path.join(self.artifacts_dir, "customer_value")

    @property
    def quality_report_path(self) -> str:
        return os.path.join(self.artifacts_dir, "data_quality_report.json")


@lru_cache(maxsize=8)
def _load(path: str) -> StoreConfig:
    with open(path) as f:
        raw = yaml.safe_load(f)
    slug = raw["slug"]
    cur = raw.get("currency", {})
    wh = raw.get("warehouse", {})
    return StoreConfig(
        path=path,
        name=raw["name"],
        slug=slug,
        currency_code=cur.get("code", "USD"),
        currency_symbol=cur.get("symbol", "$"),
        adapter=raw["source"]["adapter"],
        source_dir=raw["source"]["path"],
        duckdb_path=wh.get("duckdb_path", f"./data/{slug}.duckdb"),
        artifacts_dir=raw.get("artifacts_dir", f"./artifacts/{slug}"),
        ml=raw.get("ml", {}) or {},
    )


def load_config(path: str | None = None) -> StoreConfig:
    return _load(path or os.getenv("COMMERCEFLOW_CONFIG", DEFAULT_CONFIG))


def warehouse_path() -> str:
    return os.getenv("DUCKDB_PATH") or load_config().duckdb_path


def activate(path: str) -> StoreConfig:
    """Make `path` the active store for this process and its subprocesses (dbt)."""
    cfg = load_config(path)
    os.environ["COMMERCEFLOW_CONFIG"] = path
    os.environ["DUCKDB_PATH"] = cfg.duckdb_path
    return cfg
