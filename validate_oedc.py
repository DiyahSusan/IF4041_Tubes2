import glob
import os
import zipfile
import pandas as pd

# Konfigurasi path
RAW_DIR = "data/raw/oecd"
MAPPING_PATH = "mapping_teknologi.csv"


def extract_nested_zips(folder: str):
    """Mengekstrak otomatis jika masih ada file .zip di dalam folder."""
    zip_files = glob.glob(os.path.join(folder, "**", "*.zip"), recursive=True)
    for zpath in zip_files:
        extract_to = os.path.join(
            folder, os.path.splitext(os.path.basename(zpath))[0]
        )
        if not os.path.exists(extract_to):
            with zipfile.ZipFile(zpath, "r") as zf:
                zf.extractall(extract_to)
    if zip_files:
        print(f"[INFO] {len(zip_files)} arsip ZIP ditemukan & diekstrak.\n")


def load_target_indicators(mapping_path: str) -> set:
    """Membaca daftar indikator unik dari kolom indikator_oecd di mapping_teknologi.csv."""
    if not os.path.exists(mapping_path):
        print(
            f"[PERINGATAN] {mapping_path} tidak ditemukan, memakai daftar indikator default."
        )
        return {
            "Artificial intelligence",
            "Cloud computing",
            "Big data analysis",
            "ICT security measures",
            "Internet of Things",
            "having a website",
            "robots",
            "ERP",
            "CRM",
            "E-commerce sales",
            "Social media",
        }

    df_map = pd.read_csv(mapping_path)
    indicators = set()
    for val in df_map["indikator_oecd"].dropna():
        for item in str(val).split(";"):
            clean_item = item.strip()
            if clean_item:
                indicators.add(clean_item)
    return indicators


def detect_column(columns: list, candidates: list):
    """Mencari nama kolom yang sesuai (case-insensitive) dari format OECD SDMX/Data Explorer."""
    col_map = {c.lower(): c for c in columns}
    for cand in candidates:
        if cand.lower() in col_map:
            return col_map[cand.lower()]
    return None


def main():
    if not os.path.exists(RAW_DIR):
        print(f"[ERROR] Folder '{RAW_DIR}' tidak ditemukan!")
        return

    extract_nested_zips(RAW_DIR)

    csv_files = glob.glob(os.path.join(RAW_DIR, "**", "*.csv"), recursive=True)
    if not csv_files:
        print(f"[ERROR] Tidak ada file .csv ditemukan di '{RAW_DIR}'.")
        return

    print(f"=== MEMERIKSA {len(csv_files)} FILE CSV DI '{RAW_DIR}' ===\n")

    target_indicators = load_target_indicators(MAPPING_PATH)
    found_measures = set()
    all_years = set()
    all_sizes = set()
    value_stats = {"min": float("inf"), "max": float("-inf"), "null_count": 0}
    file_summaries = []

    for fpath in sorted(csv_files):
        fname = os.path.relpath(fpath, RAW_DIR)
        try:
            df = pd.read_csv(fpath, low_memory=False)
        except Exception as e:
            print(f"[ERROR] Gagal membaca {fname}: {e}")
            continue

        # Deteksi kolom standar OECD Data Explorer / SDMX
        col_measure = detect_column(
            df.columns, ["Measure", "MEASURE", "Indicator", "INDICATOR"]
        )
        col_size = detect_column(
            df.columns,
            ["Size class", "SIZE_CLASS", "Breakdown", "BREAKDOWN", "Unit"],
        )
        col_year = detect_column(
            df.columns, ["TIME_PERIOD", "Time", "Year", "YEAR"]
        )
        col_val = detect_column(
            df.columns, ["OBS_VALUE", "Value", "VALUE", "ObsValue"]
        )
        col_area = detect_column(
            df.columns, ["REF_AREA", "Reference area", "Country", "LOCATION"]
        )

        measures = (
            sorted(df[col_measure].dropna().unique().tolist())
            if col_measure
            else []
        )
        sizes = (
            sorted(df[col_size].dropna().unique().tolist()) if col_size else []
        )
        years = (
            sorted(df[col_year].dropna().unique().tolist()) if col_year else []
        )

        found_measures.update(measures)
        all_sizes.update(sizes)
        all_years.update(years)

        # Cek rentang nilai numerik (harus 0 - 100)
        if col_val:
            vals = pd.to_numeric(df[col_val], errors="coerce")
            value_stats["null_count"] += int(vals.isna().sum())
            if not vals.dropna().empty:
                value_stats["min"] = min(value_stats["min"], float(vals.min()))
                value_stats["max"] = max(value_stats["max"], float(vals.max()))

        file_summaries.append({
            "file": fname,
            "rows": len(df),
            "measure_sample": measures[:2],
            "years": (
                f"{min(years)}-{max(years)}" if years else "Tidak terdeteksi"
            ),
            "has_size": bool(col_size),
            "has_area": bool(col_area),
        })

    # 1. Ringkasan per file
    print("1. RINGKASAN PER FILE:")
    df_sum = pd.DataFrame(file_summaries)
    print(df_sum.to_string(index=False))
    print("-" * 70)

    # 2. Validasi Kecocokan 10 Indikator Wajib dari mapping_teknologi.csv
    print("\n2. VALIDASI INDIKATOR WAJIB (mapping_teknologi.csv):")
    found_lower = {m.lower(): m for m in found_measures}
    for target in sorted(target_indicators):
        t_low = target.lower()
        # Cek exact match atau substring match
        exact = found_lower.get(t_low)
        partial = [m for m in found_measures if t_low in m.lower()]
        if exact:
            print(f"  [OK]      '{target}' -> Ditemukan persis: '{exact}'")
        elif partial:
            print(f"  [MIRIP]   '{target}' -> Ditemukan mirip: {partial}")
        else:
            print(f"  [HILANG]  '{target}' -> TIDAK DITEMUKAN di CSV mana pun!")

    print("\n   Semua nilai unik pada kolom Measure/Indicator yang ditemukan:")
    for m in sorted(found_measures):
        print(f"   - {m}")
    print("-" * 70)

    # 3. Validasi Dimensi Ukuran Perusahaan (Breakdown)
    print("\n3. DIMENSI UKURAN PERUSAHAAN (SIZE_CLASS / BREAKDOWN):")
    if all_sizes:
        for s in sorted(all_sizes):
            print(f"  - {s}")
    else:
        print(
            "  [PERINGATAN] Kolom ukuran perusahaan tidak terdeteksi! Periksa nama kolom CSV."
        )
    print("-" * 70)

    # 4. Validasi Tahun & Skala Nilai
    print("\n4. RENTANG TAHUN & SKALA NILAI:")
    print(f"  - Tahun tersedia : {sorted(all_years)}")
    print(
        f"  - Rentang nilai  : min = {value_stats['min']}, max = {value_stats['max']} (NaN = {value_stats['null_count']})"
    )
    if 0 <= value_stats["min"] and value_stats["max"] <= 100:
        print(
            "  [OK] Skala nilai valid dalam rentang 0 - 100 (sesuai skema Fase 0)."
        )
    else:
        print(
            "  [PERINGATAN] Ada nilai di luar rentang 0 - 100! Perlu normalisasi/filter unit."
        )


if __name__ == "__main__":
    main()