"""Membaca file survei mentah per tahun dan mendeteksi kolom teknologi."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

def raw_path(root: Path, so_cfg: dict, year: int) -> Path:
    return root / so_cfg["raw_dir"] / str(year) / so_cfg["raw_filename"]


def detect_columns(columns: list[str], prefixes: list[str], suffix: str) -> dict[str, str | None]:
    """Pasangkan tiap prefix dengan nama kolom ``<prefix><suffix>`` jika ada.

    Kolom yang tidak ada bernilai ``None`` sehingga notebook bisa melaporkannya,
    tidak gagal diam-diam.
    """
    available = set(columns)
    return {p: (f"{p}{suffix}" if f"{p}{suffix}" in available else None) for p in prefixes}


def column_plan(root: Path, so_cfg: dict, year: int) -> dict:
    """Kolom yang dipakai untuk satu tahun: kolom mining dan kolom tambahan adopsi."""
    header = pd.read_csv(raw_path(root, so_cfg, year), nrows=0).columns.tolist()
    prefixes = so_cfg["mining_column_prefixes"]
    used = detect_columns(header, prefixes, so_cfg["suffix_used"])
    wanted = detect_columns(header, prefixes, so_cfg["suffix_wanted"])
    extra_prefixes = so_cfg["adoption_extra_columns"].get(str(year), [])
    extra_used = detect_columns(header, extra_prefixes, so_cfg["suffix_used"])
    extra_wanted = detect_columns(header, extra_prefixes, so_cfg["suffix_wanted"])
    return {
        "n_columns_raw": len(header),
        "mining_used": used,
        "mining_wanted": wanted,
        "extra_used": extra_used,
        "extra_wanted": extra_wanted,
    }


def load_year(root: Path, so_cfg: dict, year: int) -> tuple[pd.DataFrame, dict]:
    """Baca satu tahun survei, saring developer profesional, kembalikan kolom teknologi saja.

    Berhenti dengan pesan jelas jika nilai ``MainBranch`` dari config tidak ada di tahun itu.
    """
    plan = column_plan(root, so_cfg, year)
    tech_cols = [
        c
        for group in ("mining_used", "mining_wanted", "extra_used", "extra_wanted")
        for c in plan[group].values()
        if c is not None
    ]
    df = pd.read_csv(
        raw_path(root, so_cfg, year),
        usecols=["ResponseId", "MainBranch", *tech_cols],
        dtype=str,
    )
    n_raw = len(df)
    main_branch = so_cfg["main_branch"]
    if main_branch not in set(df["MainBranch"].dropna()):
        raise ValueError(
            f"MainBranch '{main_branch}' tidak ditemukan di {year}. "
            f"Nilai yang ada: {sorted(df['MainBranch'].dropna().unique())}"
        )
    df = df[df["MainBranch"] == main_branch].reset_index(drop=True)
    plan["n_raw"] = n_raw
    plan["n_professional"] = len(df)
    return df, plan


def load_ai_select(root: Path, so_cfg: dict, year: int) -> pd.Series:
    """Jawaban ``AISelect`` developer profesional untuk satu tahun (NaN = tidak menjawab).

    2023 dan 2024 memakai pilihan "Yes"; 2025 memecah "Yes" menurut frekuensi
    ("Yes, I use AI tools daily/weekly/monthly or infrequently").
    """
    col = so_cfg["ai_select"]["kolom"]
    df = pd.read_csv(raw_path(root, so_cfg, year), usecols=["MainBranch", col], dtype=str)
    return df.loc[df["MainBranch"] == so_cfg["main_branch"], col].reset_index(drop=True)
