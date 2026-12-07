"""FP-Growth/Apriori (mlxtend), pembentukan rules, dan format CSV rules."""

from __future__ import annotations

import math
import time
from itertools import combinations

import numpy as np
import pandas as pd

def mine_itemsets(
    df_bool: pd.DataFrame,
    min_support: float,
    algorithm: str = "fpgrowth",
    max_len: int | None = None,
) -> tuple[dict[frozenset[str], int], float]:
    """Frequent itemset dengan count absolut, memakai mlxtend (sama seperti modul DBLP).

    Ambang count = ceil(min_support * n). mlxtend dipanggil dengan support sedikit di
    bawah ambang lalu disaring ulang dengan count bulat, supaya hasil tidak bergeser
    karena pembulatan floating point.
    """
    from mlxtend.frequent_patterns import apriori, fpgrowth

    n = len(df_bool)
    min_count = math.ceil(min_support * n - 1e-9)
    adjusted = np.nextafter(min_count / n, 0.0)
    start = time.perf_counter()
    if algorithm == "fpgrowth":
        res = fpgrowth(df_bool, min_support=adjusted, use_colnames=True, max_len=max_len)
    elif algorithm == "apriori":
        res = apriori(
            df_bool, min_support=adjusted, use_colnames=True, low_memory=True, max_len=max_len
        )
    else:
        raise ValueError(f"Algoritma tidak dikenal: {algorithm}")
    elapsed = time.perf_counter() - start
    counts: dict[frozenset[str], int] = {}
    for row in res.itertuples(index=False):
        c = int(round(row.support * n))
        if c >= min_count:
            counts[frozenset(row.itemsets)] = c
    return counts, elapsed


def generate_rules(
    itemset_counts: dict[frozenset[str], int],
    n_transactions: int,
    min_confidence: float,
    min_lift: float = 1.0,
) -> pd.DataFrame:
    """Bentuk rules dari frequent itemset (sama dengan fungsi di notebook DBLP).

    support = count(XY)/n, confidence = count(XY)/count(X),
    lift = confidence / (count(Y)/n). Hanya rules dengan lift > ``min_lift``.
    Support dan confidence dikembalikan sebagai pecahan 0 sampai 1.
    """
    records = []
    for itemset, union_count in itemset_counts.items():
        if len(itemset) < 2:
            continue
        items = sorted(itemset)
        for size in range(1, len(items)):
            for subset in combinations(items, size):
                ante = frozenset(subset)
                cons = itemset - ante
                a_count = itemset_counts[ante]
                c_count = itemset_counts[cons]
                confidence = union_count / a_count
                if confidence < min_confidence:
                    continue
                # lift > min_lift ditulis tanpa pembagian untuk min_lift = 1
                if min_lift == 1.0:
                    if union_count * n_transactions <= a_count * c_count:
                        continue
                lift = confidence / (c_count / n_transactions)
                if min_lift != 1.0 and lift <= min_lift:
                    continue
                records.append(
                    {
                        "antecedent": ";".join(sorted(ante)),
                        "consequent": ";".join(sorted(cons)),
                        "support": union_count / n_transactions,
                        "confidence": confidence,
                        "lift": lift,
                        "jumlah_responden": union_count,
                    }
                )
    cols = ["antecedent", "consequent", "support", "confidence", "lift", "jumlah_responden"]
    if not records:
        return pd.DataFrame(columns=cols)
    return (
        pd.DataFrame(records, columns=cols)
        .sort_values(
            ["lift", "support", "confidence", "antecedent", "consequent"],
            ascending=[False, False, False, True, True],
        )
        .reset_index(drop=True)
    )


def rule_metrics(df_bool: pd.DataFrame, antecedent: str, consequent: str) -> dict | None:
    """Hitung support, confidence, dan lift satu rule langsung dari matriks transaksi.

    Dipakai untuk melihat nilai rule di tahun lain walaupun rule itu tidak lolos
    threshold di tahun tersebut. Mengembalikan ``None`` jika ada item yang tidak
    tersedia di tahun itu (pertanyaannya tidak ada di survei).
    """
    a_items = antecedent.split(";")
    c_items = consequent.split(";")
    if any(i not in df_bool.columns for i in a_items + c_items):
        return None
    n = len(df_bool)
    a_mask = df_bool[a_items].all(axis=1).to_numpy()
    c_mask = df_bool[c_items].all(axis=1).to_numpy()
    a_count = int(a_mask.sum())
    c_count = int(c_mask.sum())
    ac_count = int((a_mask & c_mask).sum())
    if a_count == 0 or c_count == 0:
        return {"support": 0.0, "confidence": np.nan, "lift": np.nan}
    conf = ac_count / a_count
    return {"support": ac_count / n, "confidence": conf, "lift": conf / (c_count / n)}


def to_rules_csv(df_rules: pd.DataFrame, tahun: int, sumber: str) -> pd.DataFrame:
    """Format rules ke skema bersama: support dan confidence 0-100, sama seperti ``dblp_rules.csv``."""
    out = df_rules[["antecedent", "consequent", "support", "confidence", "lift"]].copy()
    out["support"] = out["support"] * 100
    out["confidence"] = out["confidence"] * 100
    out["tahun"] = tahun
    out["sumber"] = sumber
    return out
