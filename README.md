# IF4041 — Data Mining Project 2

Analisis tren riset, adopsi teknologi, dan asosiasi antarteknologi untuk mendukung pengambilan keputusan pengembangan bisnis. Dataset utama yang digunakan adalah DBLP, dengan Stack Overflow Developer Survey dan OECD sebagai sumber data pendukung.

## Getting Started

### 1. Setup environment

Jalankan perintah berikut dari root repository. Gunakan Python 3.10 atau lebih baru.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m ipykernel install --user --name if4041-project2 --display-name "Python (IF4041 Project 2)"
```

Buka notebook menggunakan VS Code atau Jupyter, kemudian pilih kernel `Python (IF4041 Project 2)`.

Untuk Linux/macOS, gunakan `source .venv/bin/activate` sebagai pengganti perintah aktivasi PowerShell.

### 2. Initialize DBLP dataset

Dataset mentah dan hasil preprocessing disimpan secara lokal dan tidak di-track oleh Git karena ukurannya besar.

Gunakan dataset DBLP dari Project 1 atau unduh dari https://dblp.org/xml/. Letakkan file dengan nama dan struktur berikut:

```text
data/
└── raw/
    └── dblp/
        ├── dblp.xml.gz
        ├── dblp.dtd
        └── download_metadata.txt  # Opsional, metadata pengunduhan
```

Jika folder belum tersedia, buat terlebih dahulu:

```powershell
New-Item -ItemType Directory -Force -Path data/raw/dblp
```

`dblp.xml.gz` tidak perlu diekstrak secara manual. Notebook membaca file terkompresi secara streaming dan menggunakan `dblp.dtd` untuk XML parsing. Pastikan kedua file berasal dari snapshot yang sesuai dan berada pada folder yang sama.

Snapshot baseline diunduh pada **18 November 2026**, dengan ukuran `dblp.xml.gz` sekitar 1.069 MB. Gunakan snapshot yang sama untuk mereproduksi angka baseline; snapshot terbaru dapat menghasilkan angka berbeda.

### 3. Run DBLP pipeline

Jalankan notebook berikut secara berurutan menggunakan **Restart Kernel & Run All**. Pastikan setiap notebook selesai tanpa error sebelum melanjutkan.

| Notebook (`notebooks/01_dblp/`) | Proses | Output utama |
| --- | --- | --- |
| `01_preprocessing.ipynb` | Ekstraksi publikasi 2021–2025, cleaning, technology mapping | `dblp_categorized.parquet` |
| `02_trend_analysis.ipynb` | Publication count, YoY, CAGR, publication share | `dblp_tren.csv` |
| `03_pattern_mining.ipynb` | Author transactions, Apriori, FP-Growth, association rules | `author_transactions.parquet`, `dblp_rules.csv`, `dblp_technology_bundles.csv` |
| `04_expert_analysis.ipynb` | Profiling dan ranking kandidat pakar per kategori dan bundle | `author_profiles.npz`, `pakar.csv` |

File antara (`.parquet` dan `.npz`) akan dihasilkan di `data/processed/dblp/`. CSV final berada di `outputs/csv/`, sedangkan grafik berada di `outputs/figures/dblp/`.

Jika file antara sudah tersedia dan dataset serta konfigurasi tidak berubah, notebook sebelumnya tidak perlu dijalankan ulang. Jika hanya membutuhkan hasil DBLP untuk integrasi, gunakan CSV final yang tersedia di repository; tidak perlu mengunduh atau memproses XML kembali.

### 4. Run Stack Overflow pipeline

Unduh survei 2023, 2024, dan 2025 dari repositori resmi `StackExchange/Survey` (file disimpan dengan Git LFS):

```bash
for y in 2023 2024 2025; do
  mkdir -p data/raw/stackoverflow/$y
  curl -L -o data/raw/stackoverflow/$y/survey_results_public.csv \
    "https://media.githubusercontent.com/media/StackExchange/Survey/main/packages/archive/$y/results.csv"
done
```

Jalankan notebook di `notebooks/02_stackoverflow/` berurutan dengan **Restart Kernel & Run All**:

| Notebook (`notebooks/02_stackoverflow/`) | Proses | Output utama |
| --- | --- | --- |
| `01_preprocessing.ipynb` | Laporan struktur kolom, filter developer profesional, transaksi, cek pemetaan | `so_transaksi_<tahun>.parquet`, `so_ringkasan_transaksi.csv` |
| `02_adoption_gap.ipynb` | Persen dipakai, ingin, dan celah per kategori dan item | `so_adopsi.csv`, `so_adopsi_cakupan.csv` |
| `03_pattern_mining.ipynb` | Penyetelan threshold, FP-Growth, rules baseline, ekosistem | `so_rules_<tahun>.csv`, `so_ekosistem.csv` |
| `04_rules_comparison.ipynb` | Perubahan rules 2023 ke 2025 | `so_rules_perubahan.csv` |

Fungsi bersama ada di `src/stackoverflow/` (`config.py`, `loader.py`, `transactions.py`, `mapping.py`, `mining.py`; `load_mining_transactions` di `transactions.py` untuk verifikasi Apriori), konfigurasi di `config/stackoverflow_config.json`. Penjelasan lengkap, keputusan desain, dan interpretasi hasil ada di [`docs/stackoverflow_dokumentasi.md`](docs/stackoverflow_dokumentasi.md).

Threshold final (dikunci untuk ketiga tahun): dipakai support 25%, confidence 70%; ingin support 12%, confidence 70%; lift > 1. Hal yang perlu diketahui saat integrasi:

- `so_rules_<tahun>.csv` memakai skala support dan confidence 0 sampai 100, sama dengan `dblp_rules.csv`; `tahun` berupa bilangan bulat.
- Survei 2025 menghapus kolom library (`MiscTech`). Untuk `ai_ml`, `big_data`, `mobile`, `blockchain`, dan `genai_llm`, pakai tahun di kolom `tahun_rekomendasi_matriks` pada `so_adopsi_cakupan.csv`.
- Penyebut persen adopsi adalah developer profesional yang mengisi minimal satu kolom teknologi.

## Repository Structure

```text
.
├── README.md
├── requirements.txt
├── config/
│   ├── mapping_teknologi.csv
│   ├── mining_config.json
│   └── stackoverflow_config.json
├── data/
│   ├── raw/                     # Dataset lokal (tidak di-track Git)
│   │   ├── dblp/
│   │   ├── stackoverflow/
│   │   └── oecd/
│   └── processed/               # Hasil preprocessing lokal
├── notebooks/
│   ├── 01_dblp/
│   ├── 02_stackoverflow/
│   └── 03_decision_analysis/
└── outputs/
    ├── csv/                     # Hasil analisis untuk integrasi
    └── figures/                 # Visualisasi
```

## Shared Configuration

- `config/mapping_teknologi.csv`: pemetaan 18 kategori teknologi antara DBLP, Stack Overflow, dan OECD. Gunakan nilai kolom `kategori` (misalnya `ai_ml` dan `genai_llm`) sebagai identifier untuk integrasi, bukan `nama_tampil`.
- `config/mining_config.json`: konfigurasi pattern mining. Baseline DBLP menggunakan periode 2021–2025, minimal 2 publikasi per author, minimum support 1%, minimum confidence 30%, dan lift > 1.

Pertahankan nama, isi, dan urutan kategori saat menggunakan file antara karena urutan kategori menentukan encoding bitmask. Jika mapping berubah, jalankan ulang seluruh pipeline DBLP. Jika hanya threshold mining berubah, jalankan ulang notebook 03 dan 04.

## Using the Analysis Outputs

Seluruh file berikut tersedia di `outputs/csv/` setelah pipeline dijalankan.

| File | Kegunaan |
| --- | --- |
| `dblp_tren.csv` | Data tren riset per teknologi dan tahun untuk matriks integrasi |
| `dblp_rules.csv` | Association rules antarteknologi berbasis author |
| `pakar.csv` | Shortlist kandidat pakar per teknologi dan kombinasi teknologi |
| `dblp_trend_summary.csv` | Ringkasan volume, CAGR, publication share, dan momentum |
| `dblp_trend_detail.csv` | Detail tren per kategori dan tahun |
| `dblp_rules_detail.csv` | Rules beserta jumlah author pendukung |
| `dblp_author_support.csv` | Jumlah author dan individual support per kategori |
| `dblp_technology_bundles.csv` | Kombinasi teknologi unik hasil association rules |
| `dblp_single_expert_pool.csv` | Jumlah kandidat yang lolos screening per kategori |
| `dblp_cross_expert_pool.csv` | Jumlah kandidat yang lolos screening per bundle |
| `dblp_mining_comparison.csv` | Perbandingan Apriori dan FP-Growth |
| `dblp_mining_metadata.json`, `dblp_expert_metadata.json` | Parameter dan metadata analisis |
| `so_adopsi.csv` | Persen developer yang memakai, ingin, dan ingin tetapi belum memakai, per kategori dan tahun |
| `so_rules_<tahun>.csv` | Association rules Stack Overflow (dipakai dan ingin) per tahun |
| `so_rules_perubahan.csv` | Status rules 2023 ke 2025 beserta metrik di ketiga tahun |
| `so_ekosistem.csv` | Ekosistem teknologi (komunitas pasangan dengan lift ≥ 2) per tahun |
| `so_*` lainnya | File pendukung; daftar lengkap di `docs/stackoverflow_dokumentasi.md` |

### Integration format

**`dblp_tren.csv`**

```text
teknologi,tahun,metrik,nilai,sumber
```

Metrik yang tersedia adalah `dblp_jumlah_paper` dan `dblp_pertumbuhan` (YoY dalam persen). Nilai pertumbuhan tahun 2021 kosong karena tidak ada data tahun pembanding. Jangan menggantinya dengan nol. Gunakan `teknologi` dan `tahun` untuk menghubungkan data tren dengan hasil analisis dataset lain.

**`dblp_rules.csv`**

```text
antecedent,consequent,support,confidence,lift,tahun,sumber
```

Antecedent dan consequent menggunakan ID kategori, dipisahkan dengan `;` jika terdiri dari beberapa kategori. Support dan confidence berskala 0–100, lift berupa rasio, dan `tahun` berisi string `2021-2025`. Pada `dblp_rules_detail.csv` dan `dblp_technology_bundles.csv`, support disimpan sebagai rasio 0–1; confidence pada file detail juga berskala 0–1.

**`pakar.csv`**

Gunakan `teknologi`, `tipe_pakar`, dan `rank` untuk memilih kandidat sesuai kebutuhan. Kolom `jumlah_paper` adalah jumlah publikasi unik yang relevan, sedangkan `paper_per_kategori` memuat jumlah publikasi per kategori target dalam format JSON. Satu author dapat muncul pada beberapa kategori atau bundle. Kandidat memiliki minimal dua publikasi relevan dan aktivitas penelitian pada 2024–2025 di setiap kategori target; status kompetensi konsultasi dan kesediaan bergabung belum diverifikasi.

## Reproduction Checkpoints

Hasil baseline dengan snapshot dan konfigurasi yang sama:

| Tahap | Hasil |
| --- | ---: |
| Publikasi 2021–2025 | 2.619.604 |
| Publikasi terpetakan | 677.580 |
| Eligible authors | 1.136.691 |
| Frequent itemsets (masing-masing algoritma) | 65 |
| Association rules | 69 |
| Technology bundles | 40 |
| Shortlist entries | 580 |
| Unique author labels pada shortlist | 251 |

Jangan commit dataset mentah, file antara, atau `.venv/`. Commit notebook, konfigurasi, CSV final, metadata, dan visualisasi yang diperlukan untuk integrasi. Versi dependensi dan checksum snapshot belum dikunci; hasil dengan environment atau snapshot berbeda dapat bervariasi.
