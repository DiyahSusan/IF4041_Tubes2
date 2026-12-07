"""Path repository dan pemuatan konfigurasi bersama."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

def find_root(start: Path | None = None) -> Path:
    """Cari root repository (folder yang berisi ``config/``)."""
    root = (start or Path.cwd()).resolve()
    while not (root / "config").is_dir():
        if root == root.parent:
            raise FileNotFoundError("Project root tidak ditemukan")
        root = root.parent
    return root


def load_settings(root: Path) -> tuple[dict, dict]:
    """Muat ``stackoverflow_config.json`` dan ``mining_config.json``."""
    with open(root / "config/stackoverflow_config.json", encoding="utf-8") as f:
        so_cfg = json.load(f)
    with open(root / "config/mining_config.json", encoding="utf-8") as f:
        mining_cfg = json.load(f)
    return so_cfg, mining_cfg


def load_mapping(root: Path) -> pd.DataFrame:
    """Muat ``mapping_teknologi.csv`` tanpa mengubah string kosong menjadi NaN."""
    return pd.read_csv(
        root / "config/mapping_teknologi.csv", dtype=str, keep_default_na=False
    )
