"""Mencocokkan item di mapping_teknologi.csv dengan item asli Stack Overflow."""

from __future__ import annotations

import pandas as pd

def resolve_category_items(
    mapping: pd.DataFrame,
    available_items: set[str],
    year: int,
    alias: dict[str, str] | None = None,
) -> tuple[dict[str, set[str]], list[dict]]:
    """Cocokkan ``item_stackoverflow`` di pemetaan dengan item yang benar-benar ada.

    Urutan pencocokan: (1) alias eksplisit dari config untuk tahun itu,
    (2) nama persis, (3) nama tanpa beda huruf besar-kecil dan spasi di ujung.
    Mengembalikan item asli per kategori dan daftar item yang tidak ditemukan.
    """
    alias = alias or {}
    lower = {i.lower().strip(): i for i in available_items}
    resolved: dict[str, set[str]] = {}
    report: list[dict] = []
    for row in mapping.itertuples(index=False):
        names = [x.strip() for x in row.item_stackoverflow.split(";") if x.strip()]
        found: set[str] = set()
        for name in names:
            target = alias.get(name, name)
            if target in available_items:
                actual, how = target, ("alias" if name in alias else "persis")
            elif target.lower().strip() in lower:
                actual, how = lower[target.lower().strip()], "beda_huruf"
            else:
                actual, how = None, "tidak_ditemukan"
            report.append(
                {
                    "kategori": row.kategori,
                    "item": name,
                    "tahun": year,
                    "item_di_data": actual if actual is not None else "",
                    "status": how,
                }
            )
            if actual is not None:
                found.add(actual)
        if names:
            resolved[row.kategori] = found
    return resolved, report


def item_to_categories(category_items: dict[str, set[str]]) -> dict[str, list[str]]:
    """Kebalikan dari ``resolve_category_items``: item asli -> list kategori."""
    out: dict[str, list[str]] = {}
    for cat, items in category_items.items():
        for item in items:
            out.setdefault(item, []).append(cat)
    return out


def add_extra_items(
    category_items: dict[str, set[str]],
    so_cfg: dict,
    year: int,
    available_items: set[str],
) -> dict[str, set[str]]:
    """Tambahkan item khusus tahun tertentu ke kategori (``kategori_item_tambahan`` di config).

    Dipakai untuk 2025, ketika daftar produk AI diganti daftar model LLM: semua model
    dihitung sebagai ``genai_llm``. Hanya item yang benar-benar ada di data yang ditambahkan.
    Mengembalikan salinan baru; ``category_items`` asli tidak diubah.
    """
    extra = so_cfg.get("kategori_item_tambahan", {}).get(str(year), {})
    out = {cat: set(items) for cat, items in category_items.items()}
    for cat, items in extra.items():
        out.setdefault(cat, set()).update(set(items) & available_items)
    return out
