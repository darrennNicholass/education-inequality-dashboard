"""
DAC PriaSolo — Comprehensive Data Cleaning, Statistical Analysis & ML Pipeline
==============================================================================
100% reproducible pipeline using ONLY authentic data inside the DAC_PriaSolo project:
  1. Official BPS 2023 raw CSVs in `dataset/` (34 valid provinces + Indonesia + 514 Kab/Kota)
  2. Embedded 2023 provincial SMA infrastructure & education table recovered verbatim from
     `backup_original/DAC_PriaSolo.pbix` (32 provinces; Kep. Bangka Belitung & Kep. Riau were
     dropped by the original unnormalized inner join prior to PBIX import).

NO synthetic or fabricated data is generated anywhere in this pipeline.
"""

import os
import sys
import json
import types
import sqlite3
import warnings
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
warnings.filterwarnings("ignore")

import joblib
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import ElasticNet, HuberRegressor, LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GroupKFold, LeaveOneOut, RepeatedKFold, cross_val_predict, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# ---------------------------------------------------------------------------
# Paths (relative to DAC_PriaSolo_Redesigned/ root)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
BACKUP_PBIX = RAW_DIR / "DAC_PriaSolo_original.pbix"
DATA_DIR = PROJECT_ROOT / "data" / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
DATA_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Province Standardization & Geographic Groupings
# ---------------------------------------------------------------------------
PROV_MAP = {
    "ACEH": "Aceh",
    "SUMATERA UTARA": "Sumatera Utara",
    "SUMATERA BARAT": "Sumatera Barat",
    "RIAU": "Riau",
    "JAMBI": "Jambi",
    "SUMATERA SELATAN": "Sumatera Selatan",
    "BENGKULU": "Bengkulu",
    "LAMPUNG": "Lampung",
    "KEP. BANGKA BELITUNG": "Kepulauan Bangka Belitung",
    "KEPULAUAN BANGKA BELITUNG": "Kepulauan Bangka Belitung",
    "KEP. RIAU": "Kepulauan Riau",
    "KEPULAUAN RIAU": "Kepulauan Riau",
    "DKI JAKARTA": "DKI Jakarta",
    "JAWA BARAT": "Jawa Barat",
    "JAWA TENGAH": "Jawa Tengah",
    "DI YOGYAKARTA": "DI Yogyakarta",
    "D I YOGYAKARTA": "DI Yogyakarta",
    "JAWA TIMUR": "Jawa Timur",
    "BANTEN": "Banten",
    "BALI": "Bali",
    "NUSA TENGGARA BARAT": "Nusa Tenggara Barat",
    "NUSA TENGGARA TIMUR": "Nusa Tenggara Timur",
    "KALIMANTAN BARAT": "Kalimantan Barat",
    "KALIMANTAN TENGAH": "Kalimantan Tengah",
    "KALIMANTAN SELATAN": "Kalimantan Selatan",
    "KALIMANTAN TIMUR": "Kalimantan Timur",
    "KALIMANTAN UTARA": "Kalimantan Utara",
    "SULAWESI UTARA": "Sulawesi Utara",
    "SULAWESI TENGAH": "Sulawesi Tengah",
    "SULAWESI SELATAN": "Sulawesi Selatan",
    "SULAWESI TENGGARA": "Sulawesi Tenggara",
    "GORONTALO": "Gorontalo",
    "SULAWESI BARAT": "Sulawesi Barat",
    "MALUKU": "Maluku",
    "MALUKU UTARA": "Maluku Utara",
    "PAPUA BARAT": "Papua Barat",
    "PAPUA BARAT DAYA": "Papua Barat Daya",
    "PAPUA": "Papua",
    "PAPUA SELATAN": "Papua Selatan",
    "PAPUA TENGAH": "Papua Tengah",
    "PAPUA PEGUNUNGAN": "Papua Pegunungan",
    "INDONESIA": "Indonesia",
}

REGION_MAP = {
    "Aceh": "Sumatera", "Sumatera Utara": "Sumatera", "Sumatera Barat": "Sumatera",
    "Riau": "Sumatera", "Jambi": "Sumatera", "Sumatera Selatan": "Sumatera",
    "Bengkulu": "Sumatera", "Lampung": "Sumatera",
    "Kepulauan Bangka Belitung": "Sumatera", "Kepulauan Riau": "Sumatera",
    "DKI Jakarta": "Jawa", "Jawa Barat": "Jawa", "Jawa Tengah": "Jawa",
    "DI Yogyakarta": "Jawa", "Jawa Timur": "Jawa", "Banten": "Jawa",
    "Bali": "Bali & Nusa Tenggara", "Nusa Tenggara Barat": "Bali & Nusa Tenggara",
    "Nusa Tenggara Timur": "Bali & Nusa Tenggara",
    "Kalimantan Barat": "Kalimantan", "Kalimantan Tengah": "Kalimantan",
    "Kalimantan Selatan": "Kalimantan", "Kalimantan Timur": "Kalimantan",
    "Kalimantan Utara": "Kalimantan",
    "Sulawesi Utara": "Sulawesi", "Sulawesi Tengah": "Sulawesi",
    "Sulawesi Selatan": "Sulawesi", "Sulawesi Tenggara": "Sulawesi",
    "Gorontalo": "Sulawesi", "Sulawesi Barat": "Sulawesi",
    "Maluku": "Maluku & Papua", "Maluku Utara": "Maluku & Papua",
    "Papua Barat": "Maluku & Papua", "Papua": "Maluku & Papua",
}

# English/International Geo names for reliable Power BI Azure/Bing Map geocoding
GEO_MAP_NAMES = {
    "Aceh": "Aceh, Indonesia",
    "Sumatera Utara": "North Sumatra, Indonesia",
    "Sumatera Barat": "West Sumatra, Indonesia",
    "Riau": "Riau, Indonesia",
    "Jambi": "Jambi, Indonesia",
    "Sumatera Selatan": "South Sumatra, Indonesia",
    "Bengkulu": "Bengkulu, Indonesia",
    "Lampung": "Lampung, Indonesia",
    "Kepulauan Bangka Belitung": "Bangka Belitung Islands, Indonesia",
    "Kepulauan Riau": "Riau Islands, Indonesia",
    "DKI Jakarta": "Jakarta, Indonesia",
    "Jawa Barat": "West Java, Indonesia",
    "Jawa Tengah": "Central Java, Indonesia",
    "DI Yogyakarta": "Special Region of Yogyakarta, Indonesia",
    "Jawa Timur": "East Java, Indonesia",
    "Banten": "Banten, Indonesia",
    "Bali": "Bali, Indonesia",
    "Nusa Tenggara Barat": "West Nusa Tenggara, Indonesia",
    "Nusa Tenggara Timur": "East Nusa Tenggara, Indonesia",
    "Kalimantan Barat": "West Kalimantan, Indonesia",
    "Kalimantan Tengah": "Central Kalimantan, Indonesia",
    "Kalimantan Selatan": "South Kalimantan, Indonesia",
    "Kalimantan Timur": "East Kalimantan, Indonesia",
    "Kalimantan Utara": "North Kalimantan, Indonesia",
    "Sulawesi Utara": "North Sulawesi, Indonesia",
    "Sulawesi Tengah": "Central Sulawesi, Indonesia",
    "Sulawesi Selatan": "South Sulawesi, Indonesia",
    "Sulawesi Tenggara": "Southeast Sulawesi, Indonesia",
    "Gorontalo": "Gorontalo, Indonesia",
    "Sulawesi Barat": "West Sulawesi, Indonesia",
    "Maluku": "Maluku, Indonesia",
    "Maluku Utara": "North Maluku, Indonesia",
    "Papua Barat": "West Papua, Indonesia",
    "Papua": "Papua, Indonesia",
}

# Approximate provincial centroid coordinates (lat, lon) for Bubble/Choropleth fallback & Python maps
PROV_COORDS = {
    "Aceh": (4.6951, 96.7494), "Sumatera Utara": (2.1154, 99.5451),
    "Sumatera Barat": (-0.7399, 100.8000), "Riau": (0.2933, 101.7068),
    "Jambi": (-1.6101, 103.6131), "Sumatera Selatan": (-3.3194, 103.9144),
    "Bengkulu": (-3.5778, 102.3464), "Lampung": (-4.5586, 105.4068),
    "Kepulauan Bangka Belitung": (-2.7411, 106.4406), "Kepulauan Riau": (3.9457, 108.1429),
    "DKI Jakarta": (-6.2088, 106.8456), "Jawa Barat": (-6.9175, 107.6191),
    "Jawa Tengah": (-7.1510, 110.1403), "DI Yogyakarta": (-7.7956, 110.3695),
    "Jawa Timur": (-7.5361, 112.2384), "Banten": (-6.4058, 106.0640),
    "Bali": (-8.4095, 115.1889), "Nusa Tenggara Barat": (-8.6529, 117.3616),
    "Nusa Tenggara Timur": (-8.6574, 121.0794), "Kalimantan Barat": (-0.2788, 111.4753),
    "Kalimantan Tengah": (-1.6815, 113.3824), "Kalimantan Selatan": (-3.0926, 115.2838),
    "Kalimantan Timur": (0.5387, 116.4194), "Kalimantan Utara": (3.0731, 116.0414),
    "Sulawesi Utara": (0.6247, 123.9750), "Sulawesi Tengah": (-1.4300, 121.4456),
    "Sulawesi Selatan": (-3.6688, 119.9741), "Sulawesi Tenggara": (-4.1449, 122.1746),
    "Gorontalo": (0.6999, 122.4467), "Sulawesi Barat": (-2.8441, 119.2321),
    "Maluku": (-3.2385, 130.1453), "Maluku Utara": (1.5709, 127.8088),
    "Papua Barat": (-1.3361, 133.1747), "Papua": (-4.2699, 138.0804),
}


def extract_embedded_pbix_table(pbix_path: Path) -> pd.DataFrame:
    """Extract the verbatim `Education` table embedded in the original PBIX DataModel."""
    if "apsw" not in sys.modules:
        apsw_shim = types.ModuleType("apsw")

        class _Error(Exception):
            pass

        class _SQLError(_Error):
            pass

        class _ExecutionCompleteError(_Error):
            pass

        class _ConnWrapper:
            def __init__(self, path):
                self._conn = sqlite3.connect(path)

            def deserialize(self, db_name, buf):
                self._conn.deserialize(buf, name=db_name)

            def cursor(self):
                return self._conn.cursor()

            def execute(self, *args, **kwargs):
                return self._conn.execute(*args, **kwargs)

            def close(self):
                self._conn.close()

        apsw_shim.Connection = _ConnWrapper
        apsw_shim.Error = _Error
        apsw_shim.SQLError = _SQLError
        apsw_shim.ExecutionCompleteError = _ExecutionCompleteError
        sys.modules["apsw"] = apsw_shim

    from pbixray import PBIXRay

    model = PBIXRay(str(pbix_path))
    return model.get_table("Education")


def load_bps_raw_datasets() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reconstruct complete 34-province + Indonesia BPS 2023 dataset and 514 Kab/Kota dataset."""
    def _load(filename, skiprows, cols, upper_only=False):
        df = pd.read_csv(RAW_DIR / filename, skiprows=skiprows, header=None, names=cols, encoding="utf-8-sig")
        df["prov_raw"] = df["prov_raw"].astype(str).str.strip()
        if upper_only:
            df = df[df["prov_raw"].str.isupper()].copy()
        df["provinsi"] = df["prov_raw"].map(PROV_MAP)
        for c in cols[1:]:
            df[c] = pd.to_numeric(df[c].replace("-", np.nan), errors="coerce")
        return df.drop(columns=["prov_raw"])

    apm = _load("Angka Partisipasi Murni (APM) Menurut Provinsi dan Jenjang Pendidikan, 2023.csv", 4, ["prov_raw", "apm_sd", "apm_smp", "apm_sma"])
    aps = _load("Angka Partisipasi Sekolah (APS) Menurut Provinsi dan Kelompok Umur, 2023.csv", 4, ["prov_raw", "aps_7_12", "aps_13_15", "aps_16_18", "aps_19_23"])
    rls15 = _load("Rata-Rata Lama Sekolah Penduduk Umur 15 Tahun ke Atas Menurut Provinsi, 2023.csv", 3, ["prov_raw", "rls_15plus"])
    tpp = _load("Tingkat Penyelesaian Pendidikan Menurut Jenjang Pendidikan dan Provinsi, 2023.csv", 4, ["prov_raw", "tingkat_penyelesaian_sd", "tingkat_penyelesaian_smp", "tingkat_penyelesaian_sma"])
    hls_jk = _load("Angka Harapan Lama Sekolah (HLS) menurut Jenis Kelamin, 2023.csv", 4, ["prov_raw", "hls_laki_laki", "hls_perempuan"], upper_only=True)
    hls_mb = _load("[Metode Baru] Harapan Lama Sekolah, 2023.csv", 3, ["prov_raw", "hls_metode_baru"], upper_only=True)
    rls_mb = _load("[Metode Baru] Rata-rata Lama Sekolah, 2023.csv", 3, ["prov_raw", "rls_metode_baru"], upper_only=True)

    m = hls_mb
    for d in [rls_mb, hls_jk, apm, aps, rls15, tpp]:
        m = m.merge(d, on="provinsi", how="outer")

    m["tahun"] = 2023
    m["indeks_hls"] = m["hls_metode_baru"] / 18.0 * 100.0
    m["indeks_rls"] = m["rls_metode_baru"] / 15.0 * 100.0
    m["indeks_pendidikan"] = (m["indeks_hls"] + m["indeks_rls"]) / 2.0
    m["gap_gender_hls"] = m["hls_perempuan"] - m["hls_laki_laki"]
    m["wilayah"] = m["provinsi"].map(REGION_MAP).fillna("Nasional")
    m["kawasan"] = m["provinsi"].apply(
        lambda p: "Nasional" if p == "Indonesia"
        else ("KBI (Barat)" if REGION_MAP.get(p) in ("Sumatera", "Jawa") or p == "Bali" else "KTI (Timur)")
    )
    m["provinsi_geo"] = m["provinsi"].map(GEO_MAP_NAMES).fillna("Indonesia")

    # Keep valid 34 provinces + Indonesia (drop 4 DOB Papua rows that have '-' in BPS 2023)
    bps_34_plus_id = m[m["hls_metode_baru"].notna()].copy().reset_index(drop=True)

    # Parse 514 Kab/Kota
    def _parse_kk(filename, skiprows, colname):
        raw = pd.read_csv(RAW_DIR / filename, skiprows=skiprows, header=None, names=["region", colname], encoding="utf-8-sig")
        raw["region"] = raw["region"].astype(str).str.strip()
        raw[colname] = pd.to_numeric(raw[colname].replace("-", np.nan), errors="coerce")
        cur_prov = None
        rows = []
        for _, r in raw.iterrows():
            reg = r["region"]
            if reg == "INDONESIA":
                continue
            if reg.isupper():
                cur_prov = PROV_MAP.get(reg, reg)
            else:
                rows.append({"provinsi": cur_prov, "kabupaten_kota": reg, colname: r[colname]})
        return pd.DataFrame(rows)

    kk = _parse_kk("[Metode Baru] Harapan Lama Sekolah, 2023.csv", 3, "hls_2023").merge(
        _parse_kk("[Metode Baru] Rata-rata Lama Sekolah, 2023.csv", 3, "rls_2023"),
        on=["provinsi", "kabupaten_kota"], how="inner"
    )
    kk = kk.dropna(subset=["hls_2023", "rls_2023"]).copy()
    kk["indeks_pendidikan_kk"] = ((kk["hls_2023"] / 18.0) + (kk["rls_2023"] / 15.0)) / 2.0 * 100.0
    kk["wilayah"] = kk["provinsi"].map(REGION_MAP)
    return bps_34_plus_id, kk.reset_index(drop=True)


def main():
    print("1. Extracting embedded PBIX table and reconstructing raw BPS 2023 datasets...")
    raw_edu = extract_embedded_pbix_table(BACKUP_PBIX)
    bps_34_plus_id, kk_514 = load_bps_raw_datasets()

    # Clean Education table (32 provinces with full infrastructure + education indicators)
    meta_cols = [
        "provinsi", "sumber_publikasi_pendidikan_sma", "tabel_sumber_pendidikan_sma",
        "halaman_sumber_pendidikan_sma", "periode_referensi_pendidikan_sma", "status_pencocokan_data_sma"
    ]
    df = raw_edu.copy()
    for c in df.columns:
        if c not in meta_cols:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("float64")

    # Drop duplicate/redundant columns & fix erroneous indeks_rls (which used rls_15plus!)
    drop_dup = [
        "persentase_ruang_kelas_baik",         # identical to persentase_ruang_kelas_sma_baik
        "aps_16_18",                            # identical to aps_usia_16_18_persen
        "tingkat_penyelesaian_sma_sederajat",   # identical to tingkat_penyelesaian_sma
        "Urutan",                               # arbitrary Power Query index
    ]
    df = df.drop(columns=[c for c in drop_dup if c in df.columns])

    # Cross-verify BPS columns against raw CSVs!
    bps_only = bps_34_plus_id[bps_34_plus_id["provinsi"] != "Indonesia"].set_index("provinsi")
    for check_col in ["hls_metode_baru", "rls_metode_baru", "tingkat_penyelesaian_sma", "aps_7_12", "apm_sma"]:
        max_diff = (df.set_index("provinsi")[check_col] - bps_only.loc[df["provinsi"], check_col]).abs().max()
        assert max_diff < 1e-6, f"Mismatch in {check_col}: {max_diff}"
    print("   [OK] All BPS columns in PBIX Education table match raw BPS CSVs to 1e-6!")

    # Fix indeks_rls to official BPS formula (RLS 25+ / 15 * 100) and recompute exact indeks_pendidikan
    df["indeks_hls"] = df["hls_metode_baru"] / 18.0 * 100.0
    df["indeks_rls"] = df["rls_metode_baru"] / 15.0 * 100.0
    df["indeks_pendidikan"] = (df["indeks_hls"] + df["indeks_rls"]) / 2.0
    df["tahun"] = df["tahun"].astype(int)

    # Enrich with geographic, regional, composite infrastructure, and quadrant columns
    df["wilayah"] = df["provinsi"].map(REGION_MAP)
    df["kawasan"] = df["provinsi"].apply(
        lambda p: "KBI (Barat)" if REGION_MAP[p] in ("Sumatera", "Jawa") or p == "Bali" else "KTI (Timur)"
    )
    df["provinsi_geo"] = df["provinsi"].map(GEO_MAP_NAMES)
    df["latitude"] = df["provinsi"].map(lambda p: PROV_COORDS[p][0])
    df["longitude"] = df["provinsi"].map(lambda p: PROV_COORDS[p][1])

    # Composite Core Infrastructure Index (equal-weight mean of 4 core physical+digital % indicators)
    core_infra_pct = [
        "persentase_ruang_kelas_sma_baik",
        "persentase_peserta_didik_5_24_mengakses_internet",
        "persentase_ketersediaan_air_bersih",
        "persentase_ketersediaan_toilet",
    ]
    df["indeks_infrastruktur_komposit"] = df[core_infra_pct].mean(axis=1)
    df["persentase_ruang_kelas_rusak_total"] = (
        df["persentase_ruang_kelas_rusak_ringan_sedang"] + df["persentase_ruang_kelas_rusak_berat"]
    )
    df["gap_gender_hls"] = df["hls_perempuan"] - df["hls_laki_laki"]
    df["rasio_sekolah_negeri_persen"] = df["jumlah_sekolah_negeri_sma"] / df["jumlah_sekolah_sma"] * 100.0

    # Add intra-provincial Kab/Kota inequality stats per province
    kk_agg = kk_514.groupby("provinsi")["indeks_pendidikan_kk"].agg(
        jumlah_kabkota="count",
        kk_min_indeks="min",
        kk_max_indeks="max",
        kk_std_indeks="std"
    ).reset_index()
    kk_agg["gap_intraprovinsi_kk"] = kk_agg["kk_max_indeks"] - kk_agg["kk_min_indeks"]
    df = df.merge(kk_agg, on="provinsi", how="left")

    # Quadrant classification (Infra Composite vs Education Index)
    mean_edu = df["indeks_pendidikan"].mean()
    mean_inf = df["indeks_infrastruktur_komposit"].mean()

    def _classify_quadrant(row):
        if row["indeks_infrastruktur_komposit"] >= mean_inf and row["indeks_pendidikan"] >= mean_edu:
            return "Q1: Maju (Infra Tinggi, Edu Tinggi)"
        elif row["indeks_infrastruktur_komposit"] < mean_inf and row["indeks_pendidikan"] >= mean_edu:
            return "Q2: Resilien (Infra Rendah, Edu Tinggi)"
        elif row["indeks_infrastruktur_komposit"] >= mean_inf and row["indeks_pendidikan"] < mean_edu:
            return "Q3: Paradoks (Infra Tinggi, Edu Rendah)"
        else:
            return "Q4: Prioritas Kritis (Infra Rendah, Edu Rendah)"

    df["kuadran_pendidikan"] = df.apply(_classify_quadrant, axis=1)
    df["status_vs_rata_rata"] = np.where(df["indeks_pendidikan"] >= mean_edu, "Di Atas Rata-Rata", "Di Bawah Rata-Rata")
    df["peringkat_indeks"] = df["indeks_pendidikan"].rank(ascending=False, method="min").astype(int)

    # -----------------------------------------------------------------------
    # 2. Statistical Audit Tables (Correlations + Regional Comparison)
    # -----------------------------------------------------------------------
    print("2. Computing statistical audit tables (Pearson/Spearman/No-Papua & KBI vs KTI)...")
    df_np = df[df["provinsi"] != "Papua"]
    ind_meta = [
        ("persentase_ketersediaan_air_bersih", "Akses Air Bersih Sekolah (%)", "Infrastruktur Fisik"),
        ("persentase_peserta_didik_5_24_mengakses_internet", "Akses Internet Peserta Didik (%)", "Infrastruktur Digital"),
        ("rasio_siswa_per_ruang_kelas_sma", "Rasio Siswa per Ruang Kelas", "Kapasitas Kelas"),
        ("persentase_ruang_kelas_sma_baik", "Ruang Kelas Kondisi Baik (%)", "Infrastruktur Fisik"),
        ("persentase_ketersediaan_toilet", "Ketersediaan Toilet Layak (%)", "Infrastruktur Fisik"),
        ("guru_per_100_siswa_sma", "Guru per 100 Siswa SMA", "Rasio Guru"),
        ("persentase_ruang_kelas_rusak_berat", "Ruang Kelas Rusak Berat (%)", "Infrastruktur Fisik"),
        ("indeks_infrastruktur_komposit", "Indeks Infrastruktur Komposit (%)", "Komposit Infrastruktur"),
        ("aps_usia_16_18_persen", "APS Usia 16-18 Tahun (%)", "Partisipasi (Dekat Target HLS)"),
        ("apm_sma", "APM SMA/Sederajat (%)", "Partisipasi (Dekat Target HLS)"),
        ("tingkat_penyelesaian_sma", "Tingkat Penyelesaian SMA (%)", "Capaian Pendidikan"),
    ]
    corr_rows = []
    for col, label, cat in ind_meta:
        rp, pp = stats.pearsonr(df[col], df["indeks_pendidikan"])
        rs, ps = stats.spearmanr(df[col], df["indeks_pendidikan"])
        rp_np, pp_np = stats.pearsonr(df_np[col], df_np["indeks_pendidikan"])
        rs_np, ps_np = stats.spearmanr(df_np[col], df_np["indeks_pendidikan"])
        r_sma, p_sma = stats.pearsonr(df[col], df["tingkat_penyelesaian_sma"])
        r_hls, p_hls = stats.pearsonr(df[col], df["hls_metode_baru"])
        r_rls, p_rls = stats.pearsonr(df[col], df["rls_metode_baru"])
        corr_rows.append({
            "kolom": col,
            "indikator": label,
            "kategori": cat,
            "pearson_r_edu": round(rp, 4),
            "pearson_p_edu": round(pp, 4),
            "spearman_rho_edu": round(rs, 4),
            "spearman_p_edu": round(ps, 4),
            "pearson_r_tanpa_papua": round(rp_np, 4),
            "pearson_p_tanpa_papua": round(pp_np, 4),
            "spearman_rho_tanpa_papua": round(rs_np, 4),
            "pearson_r_sma_completion": round(r_sma, 4),
            "pearson_p_sma_completion": round(p_sma, 4),
            "pearson_r_hls": round(r_hls, 4),
            "pearson_r_rls": round(r_rls, 4),
            "signifikan_pearson_5pct": "Ya" if pp < 0.05 else "Tidak",
            "signifikan_tanpa_papua_5pct": "Ya" if pp_np < 0.05 else "Tidak",
        })
    corr_df = pd.DataFrame(corr_rows)
    corr_df.to_csv(DATA_DIR / "analytics_correlations.csv", index=False)

    # Regional summary (Island groups + KBI vs KTI)
    reg_metrics = [
        "indeks_pendidikan", "hls_metode_baru", "rls_metode_baru", "tingkat_penyelesaian_sma",
        "indeks_infrastruktur_komposit", "persentase_ruang_kelas_sma_baik",
        "persentase_peserta_didik_5_24_mengakses_internet", "persentase_ketersediaan_air_bersih",
        "persentase_ketersediaan_toilet", "guru_per_100_siswa_sma",
        "rasio_siswa_per_ruang_kelas_sma", "aps_usia_16_18_persen"
    ]
    reg_summary = df.groupby("wilayah")[reg_metrics].mean().reset_index()
    reg_counts = df.groupby("wilayah").size().reset_index(name="jumlah_provinsi")
    reg_summary = reg_counts.merge(reg_summary, on="wilayah").sort_values("indeks_pendidikan", ascending=False)
    reg_summary.to_csv(DATA_DIR / "analytics_regional_summary.csv", index=False)

    # KBI vs KTI comparison table
    kbi = df[df["kawasan"] == "KBI (Barat)"]
    kti = df[df["kawasan"] == "KTI (Timur)"]
    kbi_kti_rows = []
    for col, label in [
        ("indeks_pendidikan", "Indeks Pendidikan"),
        ("tingkat_penyelesaian_sma", "Tingkat Penyelesaian SMA (%)"),
        ("indeks_infrastruktur_komposit", "Indeks Infrastruktur Komposit (%)"),
        ("persentase_ketersediaan_toilet", "Ketersediaan Toilet Layak (%)"),
        ("persentase_peserta_didik_5_24_mengakses_internet", "Akses Internet Peserta Didik (%)"),
        ("persentase_ruang_kelas_sma_baik", "Ruang Kelas Kondisi Baik (%)"),
        ("persentase_ketersediaan_air_bersih", "Ketersediaan Air Bersih (%)"),
        ("guru_per_100_siswa_sma", "Guru per 100 Siswa SMA"),
        ("rasio_siswa_per_ruang_kelas_sma", "Siswa per Ruang Kelas"),
        ("aps_usia_16_18_persen", "APS Usia 16-18 (%)"),
    ]:
        t_stat, t_p = stats.ttest_ind(kbi[col], kti[col], equal_var=False)
        u_stat, u_p = stats.mannwhitneyu(kbi[col], kti[col])
        kbi_kti_rows.append({
            "indikator": label,
            "kolom": col,
            "rata_rata_kbi": round(kbi[col].mean(), 2),
            "rata_rata_kti": round(kti[col].mean(), 2),
            "selisih_kbi_kti": round(kbi[col].mean() - kti[col].mean(), 2),
            "welch_t_pvalue": round(t_p, 4),
            "mann_whitney_pvalue": round(u_p, 4),
            "signifikan_5pct": "Signifikan" if u_p < 0.05 else "Tidak Signifikan",
        })
    pd.DataFrame(kbi_kti_rows).to_csv(DATA_DIR / "analytics_kbi_vs_kti.csv", index=False)

    # -----------------------------------------------------------------------
    # 3. Machine Learning Benchmarking, Feature Importance & Model Saving
    # -----------------------------------------------------------------------
    print("3. Training & benchmarking ML models (LOOCV + Spatial GroupKFold + Repeated 5-Fold)...")
    f_orig_infra = [
        "persentase_ruang_kelas_sma_baik",
        "guru_per_100_siswa_sma",
        "persentase_peserta_didik_5_24_mengakses_internet",
        "rasio_siswa_per_ruang_kelas_sma",
    ]
    f_ext_infra = f_orig_infra + [
        "persentase_ketersediaan_air_bersih",
        "persentase_ketersediaan_toilet",
    ]
    f_orig_all = f_orig_infra + ["aps_usia_16_18_persen"]
    # Primary Selected Model (Model D-Clean): removes collinear guru_per_100 (r=-0.85 w/ siswa/ruang, VIF>5)
    # and adds persentase_ketersediaan_air_bersih (#1 infrastructure correlate) with Ridge(alpha=8.0)
    # -> Highest LOOCV R2 (0.601), Highest Spatial CV R2 (0.620), ALL signs domain-consistent, VIF < 3.5!
    f_primary = [
        "persentase_ketersediaan_air_bersih",
        "persentase_ruang_kelas_sma_baik",
        "persentase_peserta_didik_5_24_mengakses_internet",
        "rasio_siswa_per_ruang_kelas_sma",
        "aps_usia_16_18_persen",
    ]

    feature_sets = {
        "S1: Infra Asli (4 Fitur)": f_orig_infra,
        "S2: Infra Diperluas (6 Fitur, Tanpa APS)": f_ext_infra,
        "S3: Model Asli (4 Infra + APS 16-18)": f_orig_all,
        "S4: Model Terpilih D-Clean (4 Infra Inti + APS 16-18)": f_primary,
    }
    models = {
        "Dummy Baseline (Mean)": DummyRegressor(strategy="mean"),
        "OLS Linear Regression": make_pipeline(StandardScaler(), LinearRegression()),
        "Ridge (alpha=5.0)": make_pipeline(StandardScaler(), Ridge(alpha=5.0)),
        "Ridge (alpha=8.0)": make_pipeline(StandardScaler(), Ridge(alpha=8.0)),
        "Ridge (alpha=10.0)": make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
        "ElasticNet": make_pipeline(StandardScaler(), ElasticNet(alpha=0.5, l1_ratio=0.3, random_state=42)),
        "Huber Regressor": make_pipeline(StandardScaler(), HuberRegressor(alpha=5.0, max_iter=300)),
        "Random Forest": RandomForestRegressor(n_estimators=50, max_depth=3, min_samples_leaf=3, random_state=42),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=40, max_depth=2, learning_rate=0.05, random_state=42),
    }

    y = df["indeks_pendidikan"].astype("float64").values
    groups_reg = df["wilayah"].values
    loo = LeaveOneOut()
    rkf = RepeatedKFold(n_splits=5, n_repeats=3, random_state=42)
    gkf = GroupKFold(n_splits=6)

    bench_rows = []
    for fs_name, feats in feature_sets.items():
        X = df[feats]
        for m_name, model in models.items():
            yp_loo = cross_val_predict(model, X, y, cv=loo)
            yp_reg = cross_val_predict(model, X, y, cv=gkf, groups=groups_reg)
            sc_rkf = cross_validate(model, X, y, cv=rkf, scoring={"r2": "r2", "mae": "neg_mean_absolute_error"})
            model.fit(X, y)
            r2_tr = r2_score(y, model.predict(X))
            bench_rows.append({
                "eksperimen": fs_name,
                "model": m_name,
                "jumlah_fitur": len(feats),
                "train_r2": round(r2_tr, 4),
                "loocv_r2": round(r2_score(y, yp_loo), 4),
                "loocv_mae": round(mean_absolute_error(y, yp_loo), 4),
                "loocv_rmse": round(root_mean_squared_error(y, yp_loo), 4),
                "spatial_cv_r2": round(r2_score(y, yp_reg), 4),
                "spatial_cv_rmse": round(root_mean_squared_error(y, yp_reg), 4),
                "rkf_r2_mean": round(sc_rkf["test_r2"].mean(), 4),
                "rkf_r2_std": round(sc_rkf["test_r2"].std(), 4),
            })
    bench_df = pd.DataFrame(bench_rows).sort_values("loocv_r2", ascending=False).reset_index(drop=True)
    bench_df.to_csv(DATA_DIR / "analytics_model_benchmark.csv", index=False)

    # Fit Primary Model (D-Clean, Ridge alpha=8.0)
    X_prim = df[f_primary]
    primary_pipe = make_pipeline(StandardScaler(), Ridge(alpha=8.0))
    primary_pipe.fit(X_prim, y)
    yp_loo_prim = cross_val_predict(primary_pipe, X_prim, y, cv=loo)
    yp_reg_prim = cross_val_predict(primary_pipe, X_prim, y, cv=gkf, groups=groups_reg)

    # No-Papua robustness check for Primary Model
    mask_np = df["provinsi"] != "Papua"
    yp_loo_prim_np = cross_val_predict(make_pipeline(StandardScaler(), Ridge(alpha=8.0)), X_prim[mask_np], y[mask_np], cv=loo)

    # Fit Pure Infrastructure Model (Model B+: 6 pure infra features, Ridge alpha=10.0)
    X_infra = df[f_ext_infra]
    infra_pipe = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    infra_pipe.fit(X_infra, y)
    yp_loo_infra = cross_val_predict(infra_pipe, X_infra, y, cv=loo)

    # Fit Pure Infrastructure Model for SMA Completion (Ridge alpha=5.0)
    y_sma = df["tingkat_penyelesaian_sma"].values
    sma_pipe = make_pipeline(StandardScaler(), Ridge(alpha=5.0))
    sma_pipe.fit(X_infra, y_sma)
    yp_loo_sma = cross_val_predict(sma_pipe, X_infra, y_sma, cv=loo)

    # Extract exact analytical linear formula for Primary Model (for 100% identical native DAX evaluation!)
    scaler_p = primary_pipe.named_steps["standardscaler"]
    ridge_p = primary_pipe.named_steps["ridge"]
    raw_coefs_p = ridge_p.coef_ / scaler_p.scale_
    raw_intercept_p = float(ridge_p.intercept_ - np.sum(ridge_p.coef_ * scaler_p.mean_ / scaler_p.scale_))

    # Verify linear equation matches sklearn predict to 1e-12
    pred_check = raw_intercept_p + np.dot(X_prim.values, raw_coefs_p)
    assert np.max(np.abs(pred_check - primary_pipe.predict(X_prim))) < 1e-10

    # Add predictions & residuals to main clean dataset
    df["prediksi_indeks_ml"] = primary_pipe.predict(X_prim)
    df["prediksi_indeks_loocv"] = yp_loo_prim
    df["residual_ml"] = df["indeks_pendidikan"] - df["prediksi_indeks_ml"]
    df["residual_loocv"] = df["indeks_pendidikan"] - df["prediksi_indeks_loocv"]

    # Feature Importance, VIF & Standardized Effects table
    X_vif = sm.add_constant(X_prim.astype("float64"))
    vifs_p = [variance_inflation_factor(X_vif.to_numpy(dtype=float), i + 1) for i in range(len(f_primary))]
    perm_p = permutation_importance(primary_pipe, X_prim, y, n_repeats=200, random_state=42, scoring="r2")

    # Also compute Pure Infra permutation importance for comparison
    perm_inf = permutation_importance(infra_pipe, X_infra, y, n_repeats=200, random_state=42, scoring="r2")
    scaler_i = infra_pipe.named_steps["standardscaler"]
    ridge_i = infra_pipe.named_steps["ridge"]

    FEAT_LABELS = {
        "persentase_ketersediaan_air_bersih": ("Akses Air Bersih Sekolah (%)", "Infrastruktur Fisik", "+5 pp", 5.0),
        "persentase_ruang_kelas_sma_baik": ("Ruang Kelas Kondisi Baik (%)", "Infrastruktur Fisik", "+10 pp", 10.0),
        "persentase_peserta_didik_5_24_mengakses_internet": ("Akses Internet Peserta Didik (%)", "Infrastruktur Digital", "+10 pp", 10.0),
        "rasio_siswa_per_ruang_kelas_sma": ("Rasio Siswa per Ruang Kelas", "Kapasitas Kelas", "-2 siswa/kelas", -2.0),
        "aps_usia_16_18_persen": ("APS Usia 16-18 Tahun (%)", "Partisipasi (Non-Fisik)", "+5 pp", 5.0),
    }

    fi_rows = []
    for idx, feat in enumerate(f_primary):
        label, cat, step_lbl, step_val = FEAT_LABELS[feat]
        # Effect of +1 favorable SD (for siswa/ruang, favorable is -1 SD)
        fav_sign = -1.0 if feat == "rasio_siswa_per_ruang_kelas_sma" else 1.0
        eff_1sd = float(ridge_p.coef_[idx] * fav_sign)
        eff_step = float(raw_coefs_p[idx] * step_val)
        # Effect of moving from national mean to P75 (or P25 for siswa/ruang)
        target_p75 = float(df[feat].quantile(0.25)) if feat == "rasio_siswa_per_ruang_kelas_sma" else float(df[feat].quantile(0.75))
        eff_p75 = float(raw_coefs_p[idx] * (target_p75 - float(scaler_p.mean_[idx])))
        fi_rows.append({
            "kolom": feat,
            "indikator": label,
            "kategori": cat,
            "std_coef_ridge": round(float(ridge_p.coef_[idx]), 4),
            "abs_std_coef": round(abs(float(ridge_p.coef_[idx])), 4),
            "raw_coef_per_unit": round(float(raw_coefs_p[idx]), 6),
            "perm_importance_r2": round(float(perm_p.importances_mean[idx]), 4),
            "perm_importance_std": round(float(perm_p.importances_std[idx]), 4),
            "vif": round(float(vifs_p[idx]), 2),
            "mean_2023": round(float(scaler_p.mean_[idx]), 4),
            "std_2023": round(float(scaler_p.scale_[idx]), 4),
            "min_2023": round(float(df[feat].min()), 4),
            "p10_2023": round(float(df[feat].quantile(0.10)), 4),
            "p25_2023": round(float(df[feat].quantile(0.25)), 4),
            "median_2023": round(float(df[feat].median()), 4),
            "p75_2023": round(float(df[feat].quantile(0.75)), 4),
            "p90_2023": round(float(df[feat].quantile(0.90)), 4),
            "max_2023": round(float(df[feat].max()), 4),
            "efek_1sd_positif": round(eff_1sd, 3),
            "skenario_langkah": step_lbl,
            "efek_langkah_realistis": round(eff_step, 3),
            "efek_menuju_kuartil_atas": round(eff_p75, 3),
        })
    fi_df = pd.DataFrame(fi_rows).sort_values("abs_std_coef", ascending=False).reset_index(drop=True)
    fi_df["peringkat_sensitivitas"] = np.arange(1, len(fi_df) + 1)
    fi_df.to_csv(DATA_DIR / "analytics_feature_importance.csv", index=False)

    # Pure Infra feature importance table too
    fi_infra_rows = []
    for idx, feat in enumerate(f_ext_infra):
        fi_infra_rows.append({
            "kolom": feat,
            "std_coef_ridge": round(float(ridge_i.coef_[idx]), 4),
            "raw_coef_per_unit": round(float(ridge_i.coef_[idx] / scaler_i.scale_[idx]), 6),
            "perm_importance_r2": round(float(perm_inf.importances_mean[idx]), 4),
        })
    pd.DataFrame(fi_infra_rows).sort_values("std_coef_ridge", key=abs, ascending=False).to_csv(
        DATA_DIR / "analytics_pure_infra_importance.csv", index=False
    )

    # -----------------------------------------------------------------------
    # 4. What-If Scenario Comparison Table (for Page 2 Impact & Priority Visuals)
    # -----------------------------------------------------------------------
    print("4. Building realistic What-If simulation benchmark scenarios...")
    base_vec = {f: float(df[f].mean()) for f in f_primary}
    base_pred = float(primary_pipe.predict(pd.DataFrame([base_vec]))[0])

    # Compute empirical covariance inverse in standardized space for Mahalanobis plausibility distance
    Z_train = scaler_p.transform(X_prim)
    cov_inv = np.linalg.pinv(np.cov(Z_train, rowvar=False))
    train_mahal = [float(np.sqrt(z @ cov_inv @ z)) for z in Z_train]
    max_train_mahal = float(np.max(train_mahal))
    p95_train_mahal = float(np.percentile(train_mahal, 95))

    def _eval_scenario(name, category, desc, overrides, base_profile=None, base_label="Nasional (Rata-Rata 2023)"):
        prof = dict(base_vec if base_profile is None else base_profile)
        b_pred = float(primary_pipe.predict(pd.DataFrame([prof]))[0])
        sim = dict(prof)
        for k, v in overrides.items():
            # Clamp strictly within observed 2023 min-max to avoid blind extrapolation
            sim[k] = float(np.clip(v, df[k].min(), df[k].max()))
        s_pred = float(primary_pipe.predict(pd.DataFrame([sim]))[0])
        delta = s_pred - b_pred
        pct = (delta / b_pred) * 100.0
        # Decompose delta into Pure Infrastructure vs Participation (APS)
        d_infra = sum(
            raw_coefs_p[i] * (sim[f] - prof[f])
            for i, f in enumerate(f_primary) if f != "aps_usia_16_18_persen"
        )
        d_aps = raw_coefs_p[f_primary.index("aps_usia_16_18_persen")] * (
            sim["aps_usia_16_18_persen"] - prof["aps_usia_16_18_persen"]
        )
        z_sim = scaler_p.transform(pd.DataFrame([sim]))[0]
        mahal = float(np.sqrt(z_sim @ cov_inv @ z_sim))
        plaus = "Realistis" if mahal <= p95_train_mahal else ("Batas Ekstrem" if mahal <= max_train_mahal else "Ekstrapolasi")
        return {
            "urutan": 0,
            "skenario": name,
            "kategori_skenario": category,
            "basis_profil": base_label,
            "deskripsi_intervensi": desc,
            "baseline_prediksi": round(b_pred, 2),
            "simulasi_prediksi": round(s_pred, 2),
            "perubahan_poin": round(delta, 2),
            "perubahan_persen": round(pct, 2),
            "kontribusi_infrastruktur": round(float(d_infra), 2),
            "kontribusi_partisipasi_aps": round(float(d_aps), 2),
            "jarak_mahalanobis": round(mahal, 2),
            "status_kelayakan": plaus,
        }

    p75_air = float(df["persentase_ketersediaan_air_bersih"].quantile(0.75))
    p75_kls = float(df["persentase_ruang_kelas_sma_baik"].quantile(0.75))
    p75_net = float(df["persentase_peserta_didik_5_24_mengakses_internet"].quantile(0.75))
    p25_ras = float(df["rasio_siswa_per_ruang_kelas_sma"].quantile(0.25))
    p75_aps = float(df["aps_usia_16_18_persen"].quantile(0.75))

    scenarios = [
        _eval_scenario("1. Akses Air Bersih (+1 SD / +6,8 pp)", "Tunggal - Infrastruktur",
                       "Meningkatkan ketersediaan air bersih sekolah dari 87,2% ke 94,0%",
                       {"persentase_ketersediaan_air_bersih": base_vec["persentase_ketersediaan_air_bersih"] + float(scaler_p.scale_[0])}),
        _eval_scenario("2. Kurangi Kepadatan Kelas (-1 SD / -2,4 siswa)", "Tunggal - Infrastruktur",
                       "Menurunkan rasio siswa/ruang kelas dari 27,3 ke 24,9 siswa",
                       {"rasio_siswa_per_ruang_kelas_sma": base_vec["rasio_siswa_per_ruang_kelas_sma"] - float(scaler_p.scale_[3])}),
        _eval_scenario("3. Rehabilitasi Ruang Kelas Baik (+1 SD / +10,5 pp)", "Tunggal - Infrastruktur",
                       "Meningkatkan ruang kelas SMA baik dari 64,1% ke 74,7%",
                       {"persentase_ruang_kelas_sma_baik": base_vec["persentase_ruang_kelas_sma_baik"] + float(scaler_p.scale_[1])}),
        _eval_scenario("4. Perluasan Akses Internet (+1 SD / +11,9 pp)", "Tunggal - Infrastruktur",
                       "Meningkatkan akses internet peserta didik dari 73,5% ke 85,4%",
                       {"persentase_peserta_didik_5_24_mengakses_internet": base_vec["persentase_peserta_didik_5_24_mengakses_internet"] + float(scaler_p.scale_[2])}),
        _eval_scenario("5. Partisipasi APS 16-18 (+1 SD / +5,8 pp)", "Tunggal - Partisipasi",
                       "Meningkatkan APS 16-18 dari 75,4% ke 81,2% (catatan: dekat definisi HLS)",
                       {"aps_usia_16_18_persen": base_vec["aps_usia_16_18_persen"] + float(scaler_p.scale_[4])}),
        _eval_scenario("6. Paket Infrastruktur Kuartil Atas (P75)", "Kombinasi - Infrastruktur",
                       f"Air bersih {p75_air:.1f}%, Ruang baik {p75_kls:.1f}%, Internet {p75_net:.1f}%, Siswa/kelas {p25_ras:.1f}",
                       {"persentase_ketersediaan_air_bersih": p75_air,
                        "persentase_ruang_kelas_sma_baik": p75_kls,
                        "persentase_peserta_didik_5_24_mengakses_internet": p75_net,
                        "rasio_siswa_per_ruang_kelas_sma": p25_ras}),
        _eval_scenario("7. Paket Terpadu Infra + APS Kuartil Atas (P75)", "Kombinasi - Terpadu",
                       f"Seluruh 4 infrastruktur P75 + APS 16-18 ke {p75_aps:.1f}%",
                       {"persentase_ketersediaan_air_bersih": p75_air,
                        "persentase_ruang_kelas_sma_baik": p75_kls,
                        "persentase_peserta_didik_5_24_mengakses_internet": p75_net,
                        "rasio_siswa_per_ruang_kelas_sma": p25_ras,
                        "aps_usia_16_18_persen": p75_aps}),
    ]
    # Add Papua Catch-Up to National Average Scenario
    papua_row = df[df["provinsi"] == "Papua"].iloc[0]
    papua_base = {f: float(papua_row[f]) for f in f_primary}
    scenarios.append(
        _eval_scenario("8. Akselerasi Papua -> Rata-Rata Nasional (Infra)", "Studi Kasus - Papua",
                       "Mengejar ketertinggalan 4 indikator infrastruktur Papua menuju rata-rata nasional",
                       {f: base_vec[f] for f in f_primary if f != "aps_usia_16_18_persen"},
                       base_profile=papua_base, base_label="Papua (Baseline 2023)")
    )
    scenarios.append(
        _eval_scenario("9. Akselerasi Papua -> Rata-Rata Nasional (Terpadu)", "Studi Kasus - Papua",
                       "Mengejar 4 indikator infrastruktur + APS 16-18 Papua menuju rata-rata nasional",
                       dict(base_vec),
                       base_profile=papua_base, base_label="Papua (Baseline 2023)")
    )

    for i, s in enumerate(scenarios, 1):
        s["urutan"] = i
    scen_df = pd.DataFrame(scenarios)
    scen_df.to_csv(DATA_DIR / "analytics_whatif_scenarios.csv", index=False)

    # -----------------------------------------------------------------------
    # 5. Save Clean Datasets & ML Artifacts
    # -----------------------------------------------------------------------
    print("5. Saving clean CSV datasets and serialized ML models...")
    df.to_csv(DATA_DIR / "education_2023_clean.csv", index=False)
    bps_34_plus_id.to_csv(DATA_DIR / "bps_2023_34provinsi.csv", index=False)
    kk_514.to_csv(DATA_DIR / "kabkota_2023_gap.csv", index=False)

    joblib.dump(primary_pipe, MODELS_DIR / "ridge_education_model.pkl")
    joblib.dump(infra_pipe, MODELS_DIR / "ridge_infra_only_model.pkl")
    joblib.dump(sma_pipe, MODELS_DIR / "ridge_sma_completion_model.pkl")
    joblib.dump(f_primary, MODELS_DIR / "education_features.pkl")

    metadata = {
        "model_name": "Ridge Regression (alpha=8.0) — Model D-Clean (4 Core Infrastructure + APS 16-18)",
        "pure_infra_model_name": "Ridge Regression (alpha=10.0) — Model B+ (6 Pure Infrastructure Features)",
        "target": "indeks_pendidikan",
        "year": 2023,
        "n_provinces": int(len(df)),
        "dropped_provinces_note": "Kepulauan Bangka Belitung dan Kepulauan Riau tidak tersedia dalam tabel infrastruktur PBIX asli karena kesalahan inner join nama provinsi sebelum ekspor; keduanya dipulihkan pada bps_2023_34provinsi.csv dari CSV BPS mentah.",
        "features": f_primary,
        "formula_linear_exact": {
            "intercept": raw_intercept_p,
            "coefficients_raw_unit": {f: float(c) for f, c in zip(f_primary, raw_coefs_p)},
            "coefficients_standardized": {f: float(c) for f, c in zip(f_primary, ridge_p.coef_)},
            "scaler_mean": {f: float(m) for f, m in zip(f_primary, scaler_p.mean_)},
            "scaler_std": {f: float(s) for f, s in zip(f_primary, scaler_p.scale_)},
        },
        "validation_metrics": {
            "primary_model_D_clean": {
                "train_r2": round(float(r2_score(y, primary_pipe.predict(X_prim))), 4),
                "loocv_r2": round(float(r2_score(y, yp_loo_prim)), 4),
                "loocv_r2_no_papua": round(float(r2_score(y[mask_np], yp_loo_prim_np)), 4),
                "loocv_mae": round(float(mean_absolute_error(y, yp_loo_prim)), 4),
                "loocv_rmse": round(float(root_mean_squared_error(y, yp_loo_prim)), 4),
                "spatial_cv_r2": round(float(r2_score(y, yp_reg_prim)), 4),
                "spatial_cv_rmse": round(float(root_mean_squared_error(y, yp_reg_prim)), 4),
            },
            "pure_infra_model_B_plus": {
                "loocv_r2": round(float(r2_score(y, yp_loo_infra)), 4),
                "loocv_mae": round(float(mean_absolute_error(y, yp_loo_infra)), 4),
                "loocv_rmse": round(float(root_mean_squared_error(y, yp_loo_infra)), 4),
            },
            "pure_infra_sma_completion": {
                "loocv_r2": round(float(r2_score(y_sma, yp_loo_sma)), 4),
                "loocv_mae": round(float(mean_absolute_error(y_sma, yp_loo_sma)), 4),
                "loocv_rmse": round(float(root_mean_squared_error(y_sma, yp_loo_sma)), 4),
            },
        },
        "baseline_profile_2023": base_vec,
        "baseline_prediction_2023": round(base_pred, 4),
        "ranges_2023": {
            f: {
                "min": round(float(df[f].min()), 4),
                "p10": round(float(df[f].quantile(0.10)), 4),
                "mean": round(float(df[f].mean()), 4),
                "median": round(float(df[f].median()), 4),
                "p75": round(float(df[f].quantile(0.75)), 4),
                "p90": round(float(df[f].quantile(0.90)), 4),
                "max": round(float(df[f].max()), 4),
            }
            for f in f_primary
        },
        "plausibility_thresholds": {
            "mahalanobis_p95": round(p95_train_mahal, 4),
            "mahalanobis_max": round(max_train_mahal, 4),
        },
        "methodological_caveats": [
            "Hasil What-If Simulation adalah estimasi prediktif korelasional berbasis Ridge Regression (n=32 provinsi, 2023), BUKAN bukti dampak kausal intervensi.",
            "APS Usia 16-18 memiliki kedekatan definisional dengan komponen HLS dalam Indeks Pendidikan sehingga kontribusinya dipisahkan secara eksplisit dari 4 indikator infrastruktur murni.",
            "Indeks Pendidikan terdiri dari 50% RLS (penduduk 25+ yang bersifat historis) dan 50% HLS, sehingga perubahan infrastruktur SMA tidak secara instan mengubah RLS.",
            "Korelasi infrastruktur terhadap Indeks Pendidikan sangat dipengaruhi outlier ekstrem Papua; sensitivitas tanpa Papua dilaporkan secara transparan.",
        ],
    }
    (MODELS_DIR / "model_metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== PIPELINE SUMMARY ===")
    print(f"  Clean 32-prov dataset: {DATA_DIR / 'education_2023_clean.csv'} (shape={df.shape})")
    print(f"  BPS 34-prov + ID:      {DATA_DIR / 'bps_2023_34provinsi.csv'} (shape={bps_34_plus_id.shape})")
    print(f"  Kab/Kota 514 dataset:  {DATA_DIR / 'kabkota_2023_gap.csv'} (shape={kk_514.shape})")
    print(f"  Primary Model D-Clean: LOO R2={metadata['validation_metrics']['primary_model_D_clean']['loocv_r2']}, "
          f"Spatial CV R2={metadata['validation_metrics']['primary_model_D_clean']['spatial_cv_r2']}, "
          f"MAE={metadata['validation_metrics']['primary_model_D_clean']['loocv_mae']}, "
          f"RMSE={metadata['validation_metrics']['primary_model_D_clean']['loocv_rmse']}")
    print(f"  Exact Linear Equation: y = {raw_intercept_p:.6f} + " + " + ".join(
        f"({c:+.6f} * {f})" for f, c in zip(f_primary, raw_coefs_p)
    ))
    print("\n  What-If Scenarios:")
    print(scen_df[["urutan", "skenario", "baseline_prediksi", "simulasi_prediksi", "perubahan_poin", "kontribusi_infrastruktur", "kontribusi_partisipasi_aps", "status_kelayakan"]].to_string(index=False))


if __name__ == "__main__":
    main()
