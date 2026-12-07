"""Membangun transaksi per responden dan memuat transaksi siap mining."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .config import load_settings
from .loader import load_year

def split_items(value) -> list[str]:
    """Pecah sel multi-pilihan ``a;b;c`` menjadi list item bersih."""
    if not isinstance(value, str) or not value.strip():
        return []
    return [x.strip() for x in value.split(";") if x.strip()]


def canonical_names(so_cfg: dict) -> dict[str, str]:
    """Peta ejaan item per tahun ke ejaan baku (lihat ``canonical_names`` di config)."""
    return {k: v for k, v in so_cfg.get("canonical_names", {}).items() if not k.startswith("_")}


def build_transactions(
    df: pd.DataFrame, columns: list[str], canonical: dict[str, str] | None = None
) -> list[frozenset[str]]:
    """Satu responden menjadi satu transaksi: gabungan item unik dari ``columns``.

    ``canonical`` menyamakan ejaan item yang berbeda antartahun (misalnya
    ``ASP.NET Core`` di 2025 menjadi ``ASP.NET CORE`` seperti 2023 dan 2024).

    Panjang hasil sama dengan jumlah baris ``df`` (transaksi kosong tetap ada);
    buang yang kosong di tahap mining dengan ``nonempty``.
    """
    cols = [c for c in columns if c is not None]
    canonical = canonical or {}
    out: list[frozenset[str]] = []
    for row in df[cols].itertuples(index=False):
        items: set[str] = set()
        for value in row:
            items.update(canonical.get(i, i) for i in split_items(value))
        out.append(frozenset(items))
    return out


def nonempty(transactions: list[frozenset[str]]) -> list[frozenset[str]]:
    return [t for t in transactions if t]


def excluded_items(so_cfg: dict) -> set[str]:
    """Item toolchain yang dibuang dari mining (lihat ``excluded_items`` di config)."""
    return {
        item
        for key, items in so_cfg["excluded_items"].items()
        if not key.startswith("_")
        for item in items
    }


def transactions_path(root: Path, so_cfg: dict, year: int) -> Path:
    return root / so_cfg["processed_dir"] / f"so_transaksi_{year}.parquet"


def load_mining_transactions(root: Path, year: int, jenis: str) -> list[frozenset[str]]:
    """Transaksi siap mining untuk satu tahun dan jenis (``dipakai`` atau ``ingin``).

    Titik masuk tunggal untuk FP-Growth (Orang 2) dan verifikasi Apriori (Orang 3):
    membaca cache dari notebook 01, membuang item toolchain, lalu membuang transaksi
    kosong. Jika cache belum ada, transaksi dibangun langsung dari file mentah.
    """
    if jenis not in ("dipakai", "ingin"):
        raise ValueError("jenis harus 'dipakai' atau 'ingin'")
    so_cfg, _ = load_settings(root)
    path = transactions_path(root, so_cfg, year)
    if path.exists():
        raw = [frozenset(x) for x in pd.read_parquet(path, columns=[jenis])[jenis]]
    else:
        df, plan = load_year(root, so_cfg, year)
        key = "mining_used" if jenis == "dipakai" else "mining_wanted"
        raw = build_transactions(df, list(plan[key].values()), canonical_names(so_cfg))
    ex = excluded_items(so_cfg)
    return nonempty([t - ex for t in raw])


def to_bool_matrix(transactions: list[frozenset[str]]) -> pd.DataFrame:
    """One-hot encoding transaksi (kolom = item, diurutkan alfabetis)."""
    items = sorted({i for t in transactions for i in t})
    index = {item: j for j, item in enumerate(items)}
    matrix = np.zeros((len(transactions), len(items)), dtype=bool)
    for r, t in enumerate(transactions):
        for item in t:
            matrix[r, index[item]] = True
    return pd.DataFrame(matrix, columns=items)
