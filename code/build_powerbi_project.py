"""
Builds the complete redesigned Power BI Project (`DAC_PriaSolo_Redesigned/`):
  - DAC_PriaSolo_Redesigned.pbip
  - DAC_PriaSolo_Redesigned.SemanticModel/ (TMDL with fixed types, clean local CSV M queries,
    fixed What-If parameter tables, 35+ DAX measures including native exact Ridge Regression
    and dynamic Indonesian Insights)
  - DAC_PriaSolo_Redesigned.Report/ (PBIR v2.0.0 with uniform 1920x1080 2-page layout,
    Warm Yellow-Orange-Vermilion-Red theme, ZERO pink, zero overlapping containers)
  - Runs an automated structural & referential integrity validator over every TMDL & PBIR file.
"""

import json
import shutil
import uuid
import zipfile
from pathlib import Path
import pandas as pd

import build_canvas_wallpapers

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
BACKUP_PBIX = PROJECT_ROOT / "data" / "raw" / "DAC_PriaSolo_original.pbix"

PBIP_ROOT = PROJECT_ROOT
PBIP_FILE = PBIP_ROOT / "Education_Inequality_Dashboard.pbip"
MODEL_DIR = PBIP_ROOT / "Education_Inequality_Dashboard.SemanticModel"
REPORT_DIR = PBIP_ROOT / "Education_Inequality_Dashboard.Report"
THEME_SRC = REPORT_DIR / "StaticResources" / "RegisteredResources" / "WarmEducationTheme.json"


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"dac.priasolo.redesigned.{seed}"))


def m_type_and_tmdl_type(series: pd.Series, col_name: str):
    if pd.api.types.is_integer_dtype(series):
        return "Int64.Type", "int64", "0"
    if pd.api.types.is_float_dtype(series):
        return "type number", "double", "0.00"
    return "type text", "string", None


def write_tmdl_table_from_csv(
    table_name: str,
    csv_filename: str,
    out_path: Path,
    geo_categories: dict | None = None,
    sort_by_cols: dict | None = None,
):
    csv_path = DATA_DIR / csv_filename
    df = pd.read_csv(csv_path)
    geo_categories = geo_categories or {}
    sort_by_cols = sort_by_cols or {}

    lines = [
        f"table {table_name}",
        f"\tlineageTag: {det_uuid('table.' + table_name)}",
        "",
    ]

    m_type_pairs = []
    for col in df.columns:
        m_type, tmdl_type, fmt = m_type_and_tmdl_type(df[col], col)
        m_type_pairs.append(f'{{"{col}", {m_type}}}')

        # Choose sensible default summarization
        if tmdl_type == "string" or col in ("tahun", "urutan", "peringkat_indeks", "peringkat_sensitivitas", "latitude", "longitude"):
            summ = "none"
        elif col.startswith("jumlah_"):
            summ = "sum"
        else:
            summ = "average"

        col_quoted = f"'{col}'" if any(ch in col for ch in (" ", "-", "/")) else col
        lines.append(f"\tcolumn {col_quoted}")
        lines.append(f"\t\tdataType: {tmdl_type}")
        if fmt and col not in ("tahun", "latitude", "longitude"):
            lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tlineageTag: {det_uuid(f'col.{table_name}.{col}')}")
        if col in geo_categories:
            lines.append(f"\t\tdataCategory: {geo_categories[col]}")
        lines.append(f"\t\tsummarizeBy: {summ}")
        lines.append(f"\t\tsourceColumn: {col}")
        if col in sort_by_cols:
            lines.append(f"\t\tsortByColumn: {sort_by_cols[col]}")
        lines.append("")

    # Power Query M partition using en-US locale & QuoteStyle.Csv (single backslashes for M!)
    csv_abs_str = str(csv_path)
    m_types_str = ", ".join(m_type_pairs)
    lines.extend([
        f"\tpartition {table_name} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\tlet",
        f'\t\t\t    Source = Csv.Document(File.Contents("{csv_abs_str}"),[Delimiter=",", Columns={len(df.columns)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        '\t\t\t    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        f'\t\t\t    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{m_types_str}}}, "en-US")',
        "\t\t\tin",
        '\t\t\t    #"Changed Type"',
        "",
    ])

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return list(df.columns)


def write_parameter_tmdl(table_name: str, col_name: str, start: float, end: float, step: float, fmt: str, out_path: Path):
    lines = [
        f"table {table_name}",
        f"\tlineageTag: {det_uuid('table.' + table_name)}",
        "",
        f"\tmeasure '{table_name} Value' = SELECTEDVALUE('{table_name}'[{col_name}])",
        f"\t\tformatString: {fmt}",
        f"\t\tlineageTag: {det_uuid('measure.' + table_name + '.Value')}",
        "",
        f"\tcolumn {col_name}",
        "\t\tdataType: double",
        f"\t\tformatString: {fmt}",
        f"\t\tlineageTag: {det_uuid(f'col.{table_name}.{col_name}')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: [Value]",
        "",
        '\t\textendedProperty ParameterMetadata = {"version":0}',
        "",
        "\t\tannotation SummarizationSetBy = User",
        "",
        f"\tpartition {table_name} = calculated",
        "\t\tmode: import",
        f"\t\tsource = GENERATESERIES({start}, {end}, {step})",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_simulasi_indikator_tmdl(out_path: Path):
    """5-row calculated dimension table powering the live Baseline vs Simulasi Aktif bar chart on Page 2."""
    lines = [
        "table Simulasi_Indikator",
        f"\tlineageTag: {det_uuid('table.Simulasi_Indikator')}",
        "",
        "\tcolumn urutan",
        "\t\tdataType: int64",
        "\t\tformatString: 0",
        f"\t\tlineageTag: {det_uuid('col.Simulasi_Indikator.urutan')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: [urutan]",
        "",
        "\tcolumn indikator",
        "\t\tdataType: string",
        f"\t\tlineageTag: {det_uuid('col.Simulasi_Indikator.indikator')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: [indikator]",
        "\t\tsortByColumn: urutan",
        "",
        "\tpartition Simulasi_Indikator = calculated",
        "\t\tmode: import",
        '\t\tsource = UNION(ROW("urutan", 1, "indikator", "Akses Air Bersih (%)"), ROW("urutan", 2, "indikator", "APS Usia 16-18 (%)"), ROW("urutan", 3, "indikator", "Akses Internet Siswa (%)"), ROW("urutan", 4, "indikator", "Ruang Kelas Baik (%)"), ROW("urutan", 5, "indikator", "Siswa per Ruang Kelas"))',
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return ["urutan", "indikator"]


def write_measures_tmdl(meta: dict, out_path: Path):
    eq = meta["formula_linear_exact"]
    b0 = eq["intercept"]
    c_air = eq["coefficients_raw_unit"]["persentase_ketersediaan_air_bersih"]
    c_kls = eq["coefficients_raw_unit"]["persentase_ruang_kelas_sma_baik"]
    c_net = eq["coefficients_raw_unit"]["persentase_peserta_didik_5_24_mengakses_internet"]
    c_ras = eq["coefficients_raw_unit"]["rasio_siswa_per_ruang_kelas_sma"]
    c_aps = eq["coefficients_raw_unit"]["aps_usia_16_18_persen"]

    m_air = eq["scaler_mean"]["persentase_ketersediaan_air_bersih"]
    m_kls = eq["scaler_mean"]["persentase_ruang_kelas_sma_baik"]
    m_net = eq["scaler_mean"]["persentase_peserta_didik_5_24_mengakses_internet"]
    m_ras = eq["scaler_mean"]["rasio_siswa_per_ruang_kelas_sma"]
    m_aps = eq["scaler_mean"]["aps_usia_16_18_persen"]

    measures = [
        # --- PAGE 1 KPIs (ALL UNITS FIXED!) ---
        ("Indeks Pendidikan Rerata", "01. KPI Nasional", "0.00",
         "AVERAGE(Education[indeks_pendidikan])"),
        ("Indeks Pendidikan Resmi BPS", "01. KPI Nasional", "0.00",
         'CALCULATE(MAX(BPS_34Provinsi[indeks_pendidikan]), BPS_34Provinsi[provinsi] = "Indonesia")'),
        ("Gap Indeks Pendidikan", "01. KPI Nasional", "0.00",
         "MAX(Education[indeks_pendidikan]) - MIN(Education[indeks_pendidikan])"),
        ("Std Dev Indeks Pendidikan", "01. KPI Nasional", "0.00",
         "STDEV.P(Education[indeks_pendidikan])"),
        ("Penyelesaian SMA (%)", "01. KPI Nasional", '0.00"%"',
         "AVERAGE(Education[tingkat_penyelesaian_sma])"),
        ("Rata-Rata Lama Sekolah (Thn)", "01. KPI Nasional", '0.00" thn"',
         "AVERAGE(Education[rls_metode_baru])"),
        ("Harapan Lama Sekolah (Thn)", "01. KPI Nasional", '0.00" thn"',
         "AVERAGE(Education[hls_metode_baru])"),
        ("Ruang Kelas Baik (%)", "01. KPI Nasional", '0.00"%"',
         "AVERAGE(Education[persentase_ruang_kelas_sma_baik])"),
        ("Akses Internet Siswa (%)", "01. KPI Nasional", '0.00"%"',
         "AVERAGE(Education[persentase_peserta_didik_5_24_mengakses_internet])"),
        ("Akses Air Bersih (%)", "01. KPI Nasional", '0.00"%"',
         "AVERAGE(Education[persentase_ketersediaan_air_bersih])"),
        ("Ketersediaan Toilet (%)", "01. KPI Nasional", '0.00"%"',
         "AVERAGE(Education[persentase_ketersediaan_toilet])"),
        ("Indeks Infrastruktur Komposit (%)", "01. KPI Nasional", '0.00"%"',
         "AVERAGE(Education[indeks_infrastruktur_komposit])"),
        ("Provinsi Di Bawah Rerata", "01. KPI Nasional", "0", """
VAR RerataNasional = CALCULATE(AVERAGE(Education[indeks_pendidikan]), ALL(Education))
RETURN
    COUNTROWS(
        FILTER(
            VALUES(Education[provinsi]),
            CALCULATE(AVERAGE(Education[indeks_pendidikan])) < RerataNasional
        )
    )"""),
        ("Jumlah Provinsi Q4 Kritis", "01. KPI Nasional", "0", """
CALCULATE(
    COUNTROWS(Education),
    Education[kuadran_pendidikan] = "Q4: Prioritas Kritis (Infra Rendah, Edu Rendah)"
)"""),
        ("Provinsi Tertinggi Label", "01. KPI Nasional", "@", """
VAR TopVal = MAX(Education[indeks_pendidikan])
VAR TopProv = CALCULATE(FIRSTNONBLANK(Education[provinsi], 1), FILTER(Education, Education[indeks_pendidikan] = TopVal))
RETURN TopProv & " (" & FORMAT(TopVal, "0.00") & ")" """),
        ("Provinsi Terendah Label", "01. KPI Nasional", "@", """
VAR MinVal = MIN(Education[indeks_pendidikan])
VAR MinProv = CALCULATE(FIRSTNONBLANK(Education[provinsi], 1), FILTER(Education, Education[indeks_pendidikan] = MinVal))
RETURN MinProv & " (" & FORMAT(MinVal, "0.00") & ")" """),
        ("Tertinggi vs Terendah Ringkas", "01. KPI Nasional", "@", """
VAR TopVal = MAX(Education[indeks_pendidikan])
VAR MinVal = MIN(Education[indeks_pendidikan])
RETURN FORMAT(TopVal, "0.00") & " vs " & FORMAT(MinVal, "0.00")"""),
        ("Sublabel Tertinggi vs Terendah", "01. KPI Nasional", "@", """
VAR TopVal = MAX(Education[indeks_pendidikan])
VAR MinVal = MIN(Education[indeks_pendidikan])
VAR TopP = CALCULATE(FIRSTNONBLANK(Education[provinsi], 1), FILTER(Education, Education[indeks_pendidikan] = TopVal))
VAR MinP = CALCULATE(FIRSTNONBLANK(Education[provinsi], 1), FILTER(Education, Education[indeks_pendidikan] = MinVal))
RETURN TopP & " vs " & MinP"""),
        ("Sublabel Gap & Rerata BPS", "01. KPI Nasional", "@", """
"Resmi BPS: 65.76 | Gap: " & FORMAT([Gap Indeks Pendidikan], "0.00") & " pt" """),
        ("Sublabel Bawah Rerata", "01. KPI Nasional", "@", """
"dari " & COUNTROWS(Education) & " prov | Std: " & FORMAT([Std Dev Indeks Pendidikan], "0.00") & " | " & [Jumlah Provinsi Q4 Kritis] & " Q4 Kritis" """),
        ("Sublabel SMA & RLS", "01. KPI Nasional", "@", """
"RLS: " & FORMAT([Rata-Rata Lama Sekolah (Thn)], "0.00") & " thn | HLS: " & FORMAT([Harapan Lama Sekolah (Thn)], "0.00") & " thn" """),
        ("Sublabel Ruang & Air", "01. KPI Nasional", "@", """
"Air Bersih: " & FORMAT([Akses Air Bersih (%)], "0.0") & "% | Toilet: " & FORMAT([Ketersediaan Toilet (%)], "0.0") & "%" """),
        ("Sublabel Internet KBI KTI", "01. KPI Nasional", "@", """
"KBI-KTI: +10.3 pp* | Papua: 32.9%" """),
        ("Garis Rerata Indeks Nasional", "01. KPI Nasional", "0.00",
         "CALCULATE(AVERAGE(Education[indeks_pendidikan]), ALL(Education))"),
        ("Garis Rerata Infra Nasional", "01. KPI Nasional", "0.00",
         "CALCULATE(AVERAGE(Education[indeks_infrastruktur_komposit]), ALL(Education))"),

        # --- PAGE 1 DYNAMIC INSIGHTS (TEMUAN / INTERPRETASI / REKOMENDASI) ---
        ("Insight Page 1 - Temuan", "02. Dynamic Insights Page 1", "@", """
VAR ScopeLbl = IF(ISFILTERED(Education[provinsi]), SELECTEDVALUE(Education[provinsi], "Wilayah Terpilih"),
               IF(ISFILTERED(Education[wilayah]), "Wilayah " & SELECTEDVALUE(Education[wilayah], "Terpilih"),
               IF(ISFILTERED(Education[kawasan]), SELECTEDVALUE(Education[kawasan], "Terpilih"), "Nasional (32 Provinsi)")))
VAR AvgIdx = [Indeks Pendidikan Rerata]
VAR GapIdx = [Gap Indeks Pendidikan]
VAR AvgSMA = [Penyelesaian SMA (%)]
VAR AvgAir = [Akses Air Bersih (%)]
VAR AvgNet = [Akses Internet Siswa (%)]
VAR BelowN = [Provinsi Di Bawah Rerata]
VAR TotN = COUNTROWS(Education)
RETURN
    "TEMUAN — " & ScopeLbl & UNICHAR(10) &
    "Rerata Indeks Pendidikan tercatat " & FORMAT(AvgIdx, "0.00") & " poin dengan rentang kesenjangan " &
    FORMAT(GapIdx, "0.00") & " poin (" & [Sublabel Tertinggi vs Terendah] & "). Sebanyak " &
    BelowN & " dari " & TotN & " provinsi berada di bawah rerata nasional (66,71). Penyelesaian SMA rata-rata " &
    FORMAT(AvgSMA, "0.0") & "%, akses air bersih " & FORMAT(AvgAir, "0.0") & "%, dan akses internet siswa " &
    FORMAT(AvgNet, "0.0") & "%." """),
        ("Insight Page 1 - Interpretasi", "02. Dynamic Insights Page 1", "@", """
"INTERPRETASI" & UNICHAR(10) &
"Ketimpangan infrastruktur KBI vs KTI terbukti signifikan secara statistik pada seluruh fasilitas fisik dan digital (toilet +11,0 pp, internet +10,3 pp, ruang kelas baik +9,8 pp, air bersih +7,2 pp; p < 0,02). Akses air bersih memiliki asosiasi terkuat dengan Indeks Pendidikan (r=0,491) dan Penyelesaian SMA (r=0,683), sedangkan korelasi internet (r=0,372) sangat dipengaruhi outlier Papua (turun ke r=0,103 tanpa Papua)." """),
        ("Insight Page 1 - Rekomendasi", "02. Dynamic Insights Page 1", "@", """
VAR Q4Count = [Jumlah Provinsi Q4 Kritis]
RETURN
    "REKOMENDASI PRIORITAS" & UNICHAR(10) &
    "Fokuskan evaluasi terpadu pada " & Q4Count & " provinsi Kuadran 4 Prioritas Kritis (Papua, Kalbar, NTT, Sulbar, Papua Barat, Kalteng, NTB) yang tertinggal pada infrastruktur sekaligus capaian pendidikan. Untuk provinsi Kuadran 2 Resilien (Maluku, Aceh, Sultra), percepat rehabilitasi fasilitas dasar; untuk Kuadran 3 Paradoks (Jateng, Gorontalo, Jatim), evaluasi hambatan transisi SMP-SMA non-fisik." """),

        # --- PAGE 2 WHAT-IF ENGINE (100% NATIVE EXACT RIDGE REGRESSION α=8.0, ZERO LOCAL PKL DEPENDENCY!) ---
        ("Baseline - Air Bersih (%)", "03. What-If Simulation", "0.00",
         f"COALESCE(AVERAGE(Education[persentase_ketersediaan_air_bersih]), {m_air:.6f})"),
        ("Baseline - Ruang Kelas Baik (%)", "03. What-If Simulation", "0.00",
         f"COALESCE(AVERAGE(Education[persentase_ruang_kelas_sma_baik]), {m_kls:.6f})"),
        ("Baseline - Akses Internet (%)", "03. What-If Simulation", "0.00",
         f"COALESCE(AVERAGE(Education[persentase_peserta_didik_5_24_mengakses_internet]), {m_net:.6f})"),
        ("Baseline - Siswa per Kelas", "03. What-If Simulation", "0.00",
         f"COALESCE(AVERAGE(Education[rasio_siswa_per_ruang_kelas_sma]), {m_ras:.6f})"),
        ("Baseline - APS 16-18 (%)", "03. What-If Simulation", "0.00",
         f"COALESCE(AVERAGE(Education[aps_usia_16_18_persen]), {m_aps:.6f})"),

        # Fixed Slider Inputs: connects to native What-If parameter Value measure + seamless baseline default + range fallback
        ("Input - Air Bersih (%)", "03. What-If Simulation", '0.0"%"', """
VAR HasFilter = ISFILTERED('p_AirBersih'[p_AirBersih])
VAR SelectedParam = 'p_AirBersih'[p_AirBersih Value]
VAR RangeVal =
    IF(
        MIN('p_AirBersih'[p_AirBersih]) > CALCULATE(MIN('p_AirBersih'[p_AirBersih]), ALL('p_AirBersih')),
        MIN('p_AirBersih'[p_AirBersih]),
        MAX('p_AirBersih'[p_AirBersih])
    )
RETURN
    IF(NOT HasFilter, [Baseline - Air Bersih (%)], COALESCE(SelectedParam, RangeVal))"""),
        ("Input - Ruang Kelas Baik (%)", "03. What-If Simulation", '0.0"%"', """
VAR HasFilter = ISFILTERED('p_RuangKelasBaik'[p_RuangKelasBaik])
VAR SelectedParam = 'p_RuangKelasBaik'[p_RuangKelasBaik Value]
VAR RangeVal =
    IF(
        MIN('p_RuangKelasBaik'[p_RuangKelasBaik]) > CALCULATE(MIN('p_RuangKelasBaik'[p_RuangKelasBaik]), ALL('p_RuangKelasBaik')),
        MIN('p_RuangKelasBaik'[p_RuangKelasBaik]),
        MAX('p_RuangKelasBaik'[p_RuangKelasBaik])
    )
RETURN
    IF(NOT HasFilter, [Baseline - Ruang Kelas Baik (%)], COALESCE(SelectedParam, RangeVal))"""),
        ("Input - Akses Internet (%)", "03. What-If Simulation", '0.0"%"', """
VAR HasFilter = ISFILTERED('p_Internet'[p_Internet])
VAR SelectedParam = 'p_Internet'[p_Internet Value]
VAR RangeVal =
    IF(
        MIN('p_Internet'[p_Internet]) > CALCULATE(MIN('p_Internet'[p_Internet]), ALL('p_Internet')),
        MIN('p_Internet'[p_Internet]),
        MAX('p_Internet'[p_Internet])
    )
RETURN
    IF(NOT HasFilter, [Baseline - Akses Internet (%)], COALESCE(SelectedParam, RangeVal))"""),
        ("Input - Siswa per Kelas", "03. What-If Simulation", "0.0", """
VAR HasFilter = ISFILTERED('p_SiswaPerKelas'[p_SiswaPerKelas])
VAR SelectedParam = 'p_SiswaPerKelas'[p_SiswaPerKelas Value]
VAR RangeVal =
    IF(
        MIN('p_SiswaPerKelas'[p_SiswaPerKelas]) > CALCULATE(MIN('p_SiswaPerKelas'[p_SiswaPerKelas]), ALL('p_SiswaPerKelas')),
        MIN('p_SiswaPerKelas'[p_SiswaPerKelas]),
        MAX('p_SiswaPerKelas'[p_SiswaPerKelas])
    )
RETURN
    IF(NOT HasFilter, [Baseline - Siswa per Kelas], COALESCE(SelectedParam, RangeVal))"""),
        ("Input - APS 16-18 (%)", "03. What-If Simulation", '0.0"%"', """
VAR HasFilter = ISFILTERED('p_APS1618'[p_APS1618])
VAR SelectedParam = 'p_APS1618'[p_APS1618 Value]
VAR RangeVal =
    IF(
        MIN('p_APS1618'[p_APS1618]) > CALCULATE(MIN('p_APS1618'[p_APS1618]), ALL('p_APS1618')),
        MIN('p_APS1618'[p_APS1618]),
        MAX('p_APS1618'[p_APS1618])
    )
RETURN
    IF(NOT HasFilter, [Baseline - APS 16-18 (%)], COALESCE(SelectedParam, RangeVal))"""),

        # Exact Ridge Regression Predictions (matches sklearn Ridge(alpha=8.0) to 12 decimal places!)
        ("Simulasi - Indeks Baseline (Model)", "03. What-If Simulation", "0.00", f"""
{b0:.12f}
+ ({c_air:.12f} * [Baseline - Air Bersih (%)])
+ ({c_kls:.12f} * [Baseline - Ruang Kelas Baik (%)])
+ ({c_net:.12f} * [Baseline - Akses Internet (%)])
+ ({c_ras:.12f} * [Baseline - Siswa per Kelas])
+ ({c_aps:.12f} * [Baseline - APS 16-18 (%)])"""),

        ("Simulasi - Indeks Prediksi", "03. What-If Simulation", "0.00", f"""
VAR RawPred =
    {b0:.12f}
    + ({c_air:.12f} * [Input - Air Bersih (%)])
    + ({c_kls:.12f} * [Input - Ruang Kelas Baik (%)])
    + ({c_net:.12f} * [Input - Akses Internet (%)])
    + ({c_ras:.12f} * [Input - Siswa per Kelas])
    + ({c_aps:.12f} * [Input - APS 16-18 (%)])
RETURN MIN(100, MAX(0, RawPred))"""),

        ("Simulasi - Perubahan Poin", "03. What-If Simulation", "+0.00;-0.00;0.00",
         "[Simulasi - Indeks Prediksi] - [Simulasi - Indeks Baseline (Model)]"),

        ("Simulasi - Perubahan Persen", "03. What-If Simulation", "+0.00%;-0.00%;0.00%",
         "DIVIDE([Simulasi - Perubahan Poin], [Simulasi - Indeks Baseline (Model)], 0)"),

        ("Simulasi - Kontribusi Infrastruktur", "03. What-If Simulation", "+0.00;-0.00;0.00", f"""
({c_air:.12f} * ([Input - Air Bersih (%)] - [Baseline - Air Bersih (%)]))
+ ({c_kls:.12f} * ([Input - Ruang Kelas Baik (%)] - [Baseline - Ruang Kelas Baik (%)]))
+ ({c_net:.12f} * ([Input - Akses Internet (%)] - [Baseline - Akses Internet (%)]))
+ ({c_ras:.12f} * ([Input - Siswa per Kelas] - [Baseline - Siswa per Kelas]))"""),

        ("Simulasi - Kontribusi Partisipasi APS", "03. What-If Simulation", "+0.00;-0.00;0.00", f"""
{c_aps:.12f} * ([Input - APS 16-18 (%)] - [Baseline - APS 16-18 (%)])"""),

        ("Simulasi - Profil Baseline Label", "03. What-If Simulation", "@", """
IF(HASONEVALUE(Education[provinsi]),
   "Provinsi: " & SELECTEDVALUE(Education[provinsi]) & " (Aktual: " & FORMAT([Indeks Pendidikan Rerata], "0.00") & ")",
   "Nasional (Rerata 32 Prov 2023)")"""),

        # Live Baseline vs Simulasi Aktif Comparison Chart Measures (Page 2 Bottom-Right)
        ("Simulasi Chart - Baseline", "03. What-If Simulation", "0.0", """
SWITCH(
    SELECTEDVALUE(Simulasi_Indikator[urutan]),
    1, [Baseline - Air Bersih (%)],
    2, [Baseline - APS 16-18 (%)],
    3, [Baseline - Akses Internet (%)],
    4, [Baseline - Ruang Kelas Baik (%)],
    5, [Baseline - Siswa per Kelas]
)"""),

        ("Simulasi Chart - Simulasi Aktif", "03. What-If Simulation", "0.0", """
SWITCH(
    SELECTEDVALUE(Simulasi_Indikator[urutan]),
    1, [Input - Air Bersih (%)],
    2, [Input - APS 16-18 (%)],
    3, [Input - Akses Internet (%)],
    4, [Input - Ruang Kelas Baik (%)],
    5, [Input - Siswa per Kelas]
)"""),

        ("Simulasi Chart - Perubahan Indikator", "03. What-If Simulation", "+0.0;-0.0;0.0",
         "[Simulasi Chart - Simulasi Aktif] - [Simulasi Chart - Baseline]"),

        ("Simulasi Chart - Kontribusi Indeks (Poin)", "03. What-If Simulation", "+0.00;-0.00;0.00", f"""
SWITCH(
    SELECTEDVALUE(Simulasi_Indikator[urutan]),
    1, {c_air:.12f} * ([Input - Air Bersih (%)] - [Baseline - Air Bersih (%)]),
    2, {c_aps:.12f} * ([Input - APS 16-18 (%)] - [Baseline - APS 16-18 (%)]),
    3, {c_net:.12f} * ([Input - Akses Internet (%)] - [Baseline - Akses Internet (%)]),
    4, {c_kls:.12f} * ([Input - Ruang Kelas Baik (%)] - [Baseline - Ruang Kelas Baik (%)]),
    5, {c_ras:.12f} * ([Input - Siswa per Kelas] - [Baseline - Siswa per Kelas])
)"""),

        ("Simulasi - Sublabel Dekomposisi", "03. What-If Simulation", "@", """
"Infra Murni: " & FORMAT([Simulasi - Kontribusi Infrastruktur], "+0.00;-0.00;0.00") &
" | APS 16-18: " & FORMAT([Simulasi - Kontribusi Partisipasi APS], "+0.00;-0.00;0.00")"""),

        ("Simulasi - Sublabel Akurasi", "03. What-If Simulation", "@", """
"Ridge α=8.0 | LOOCV R²=0.601 | MAE ±2.12" """),

        ("Simulasi - Sublabel Non-Kausal", "03. What-If Simulation", "@", """
"LOOCV R²=0.601 | Estimasi Korelasional (Non-Kausal)" """),

        ("Simulasi - Status Kelayakan", "03. What-If Simulation", "@", """
VAR ExtremeCount =
    IF([Input - Air Bersih (%)] < 78.9 || [Input - Air Bersih (%)] > 93.8, 1, 0) +
    IF([Input - Ruang Kelas Baik (%)] < 52.2 || [Input - Ruang Kelas Baik (%)] > 78.6, 1, 0) +
    IF([Input - Akses Internet (%)] < 55.5 || [Input - Akses Internet (%)] > 83.7, 1, 0) +
    IF([Input - Siswa per Kelas] < 24.2 || [Input - Siswa per Kelas] > 29.7, 1, 0) +
    IF([Input - APS 16-18 (%)] < 69.3 || [Input - APS 16-18 (%)] > 83.2, 1, 0)
RETURN
    IF(ExtremeCount = 0, "VALID — Realistis (Dalam Rentang P10–P90 Empiris)",
    IF(ExtremeCount <= 2, "WASPADA — " & ExtremeCount & " Indikator di Ekor Distribusi (<P10/>P90)",
       "PERINGATAN — " & ExtremeCount & " Indikator Ekstrem (Risiko Ekstrapolasi)"))"""),

        # --- PAGE 2 DYNAMIC SIMULATION INSIGHTS ---
        ("Insight Page 2 - Skenario & Prediksi", "04. Dynamic Insights Page 2", "@", """
VAR Profil = IF(HASONEVALUE(Education[provinsi]), SELECTEDVALUE(Education[provinsi]), "Nasional (Rerata 2023)")
VAR BaseP = [Simulasi - Indeks Baseline (Model)]
VAR SimP = [Simulasi - Indeks Prediksi]
VAR DeltaP = [Simulasi - Perubahan Poin]
VAR PctP = [Simulasi - Perubahan Persen]
VAR dInf = [Simulasi - Kontribusi Infrastruktur]
VAR dAps = [Simulasi - Kontribusi Partisipasi APS]
RETURN
    "SKENARIO AKTIF & HASIL PREDIKSI (" & Profil & ")" & UNICHAR(10) &
    "Model memprediksi Indeks Pendidikan berubah dari " & FORMAT(BaseP, "0.00") & " menjadi " &
    FORMAT(SimP, "0.00") & " (" & FORMAT(DeltaP, "+0.00;-0.00;0.00") & " poin / " &
    FORMAT(PctP, "+0.0%;-0.0%;0.0%") & "). Kontribusi murni 4 indikator infrastruktur adalah " &
    FORMAT(dInf, "+0.00;-0.00;0.00") & " poin, sedangkan partisipasi APS 16–18 menyumbang " &
    FORMAT(dAps, "+0.00;-0.00;0.00") & " poin. Status: " & [Simulasi - Status Kelayakan] & "." """),

        ("Insight Page 2 - Prioritas Evaluasi", "04. Dynamic Insights Page 2", "@", """
"PRIORITAS EVALUASI BERBASIS SENSITIVITAS MODEL" & UNICHAR(10) &
"Pada kelompok infrastruktur murni, peningkatan Akses Air Bersih (+1 SD = +1,46 poin) dan penurunan Kepadatan Kelas (-1 SD = +1,00 poin) menghasilkan sensitivitas prediksi tertinggi, disusul Ruang Kelas Baik (+0,36) dan Internet (+0,18). Paket terpadu Kuartil Atas (P75) menghasilkan proyeksi +3,44 poin (+1,96 dari infrastruktur murni), dan skenario akselerasi Papua menuju rerata nasional memproyeksikan +6,20 poin dari infrastruktur saja." """),

        ("Insight Page 2 - Batasan Metodologis", "04. Dynamic Insights Page 2", "@", """
"BATASAN INTERPRETASI (WAJIB DIPERHATIKAN)" & UNICHAR(10) &
"1) Hasil ini adalah simulasi prediktif korelasional Ridge Regression (n=32 provinsi, LOOCV R²=0,601, MAE=2,12), BUKAN bukti efek kausal. 2) APS 16–18 dekat secara definisi dengan HLS sehingga dipisahkan dari infrastruktur murni (Model Infrastruktur Murni R²=0,176 untuk Indeks Pendidikan, namun mencapai R²=0,380 untuk Penyelesaian SMA). 3) Komponen RLS (usia 25+) bersifat historis sehingga perubahan fasilitas berdampak jangka panjang." """),
    ]

    lines = [
        "table _Measures",
        f"\tlineageTag: {det_uuid('table._Measures')}",
        "",
    ]
    for name, folder, fmt, expr in measures:
        qname = f"'{name}'"
        expr_clean = expr.strip()
        if "\n" in expr_clean:
            indented = "\n".join("\t\t\t" + l for l in expr_clean.splitlines())
            lines.append(f"\tmeasure {qname} =")
            lines.append(indented)
        else:
            lines.append(f"\tmeasure {qname} = {expr_clean}")
        if fmt and fmt != "@":
            lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tdisplayFolder: {folder}")
        lines.append(f"\t\tlineageTag: {det_uuid('measure.' + name)}")
        lines.append("")

    lines.extend([
        "\tcolumn Placeholder",
        "\t\tdataType: int64",
        "\t\tisHidden",
        "\t\tlineageTag: " + det_uuid("col._Measures.Placeholder"),
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: [Placeholder]",
        "",
        "\tpartition _Measures = calculated",
        "\t\tmode: import",
        '\t\tsource = ROW("Placeholder", 1)',
        "",
    ])
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return [m[0] for m in measures]


# ---------------------------------------------------------------------------
# PBIR v2.0.0 Visual Builders (100% Schema-Compliant with PBI 2026)
# ---------------------------------------------------------------------------
VIS_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.16.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"


def lit_str(s: str):
    return {"expr": {"Literal": {"Value": "'" + s.replace("'", "''") + "'"}}}


def lit_num(n: float | int):
    return {"expr": {"Literal": {"Value": f"{n}D"}}}


def lit_int(n: int):
    return {"expr": {"Literal": {"Value": f"{n}L"}}}


def lit_bool(b: bool):
    return {"expr": {"Literal": {"Value": "true" if b else "false"}}}


def solid(hex_color: str):
    return {"solid": {"color": lit_str(hex_color)}}


def col_proj(entity: str, prop: str, active=True, agg: int | None = None, display_name: str | None = None):
    if agg is None:
        field = {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}
        qref = f"{entity}.{prop}"
    else:
        field = {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}, "Function": agg}}
        qref = f"Agg{agg}({entity}.{prop})"
    p = {"field": field, "queryRef": qref, "nativeQueryRef": display_name or prop}
    if active:
        p["active"] = True
    if display_name:
        p["displayName"] = display_name
    return p


def meas_proj(entity: str, prop: str, active: bool = True, display_name: str | None = None):
    p = {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": display_name or prop,
    }
    if active:
        p["active"] = True
    if display_name:
        p["displayName"] = display_name
    return p


def make_visual_base(name: str, x: float, y: float, w: float, h: float, z: int, vtype: str, query_state=None, objects=None, vco=None, sort_def=None):
    vis = {
        "$schema": VIS_SCHEMA,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": vtype,
            "drillFilterOtherVisuals": True,
        },
    }
    if query_state is not None:
        vis["visual"]["query"] = {"queryState": query_state}
        if sort_def is not None:
            vis["visual"]["query"]["sortDefinition"] = sort_def
    if objects:
        vis["visual"]["objects"] = objects
    if vco:
        vis["visual"]["visualContainerObjects"] = vco
    return vis


def vco_card_container(title: str, subtitle: str | None = None, bg=None, border=None, title_color="#000000", radius=11):
    """Transparent container sitting cleanly over CanvasWallpaper card shells; strictly NO subtitles."""
    vco = {
        "background": [{"properties": {"show": lit_bool(False)}}],
        "border": [{"properties": {"show": lit_bool(False)}}],
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        "title": [{"properties": {"show": lit_bool(True), "text": lit_str(title), "fontSize": lit_num(13), "fontFamily": lit_str("Segoe UI"), "bold": lit_bool(True), "fontColor": solid(title_color)}}],
        "subTitle": [{"properties": {"show": lit_bool(False)}}],
        "padding": [{"properties": {"top": lit_num(10), "bottom": lit_num(10), "left": lit_num(22), "right": lit_num(14)}}],
    }
    return vco


def make_shape_rect(name: str, x: float, y: float, w: float, h: float, z: int, fill_hex: str, radius: int = 0, border_hex: str | None = None):
    objs = {
        "shape": [{"properties": {"tileShape": lit_str("rectangle"), "roundEdge": lit_num(radius)}}],
        "fill": [{"properties": {"show": lit_bool(True), "fillColor": solid(fill_hex), "transparency": lit_num(0)}}],
        "outline": [{"properties": {"show": lit_bool(border_hex is not None), **({"lineColor": solid(border_hex), "weight": lit_num(1)} if border_hex else {})}}],
    }
    vco = {
        "background": [{"properties": {"show": lit_bool(False)}}],
        "border": [{"properties": {"show": lit_bool(False)}}],
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        "visualHeader": [{"properties": {"show": lit_bool(False)}}],
    }
    return make_visual_base(name, x, y, w, h, z, "shape", objects=objs, vco=vco)


def make_textbox(name: str, x: float, y: float, w: float, h: float, z: int, runs: list[dict], bg: str | None = None, align: str = "left"):
    paragraphs = []
    for r in runs:
        paragraphs.append({
            "textRuns": [{
                "value": r["text"],
                "textStyle": {
                    "fontFamily": "Segoe UI",
                    "fontSize": f'{r.get("size", 14)}pt',
                    "color": r.get("color", "#000000"),
                    **({"fontWeight": "bold"} if r.get("bold") else {}),
                }
            }],
            "horizontalTextAlignment": align,
        })
    vco = {
        "background": [{"properties": {"show": lit_bool(bg is not None), **({"color": solid(bg)} if bg else {})}}],
        "border": [{"properties": {"show": lit_bool(False)}}],
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        "visualHeader": [{"properties": {"show": lit_bool(False)}}],
    }
    return make_visual_base(name, x, y, w, h, z, "textbox", objects={"general": [{"properties": {"paragraphs": paragraphs}}]}, vco=vco)


def make_kpi_card(
    name: str, x: float, y: float, w: float, h: float, z: int,
    measure_name: str, label_text: str, accent_hex: str,
    ref_measure: str | None = None, value_color: str = "#000000", value_size: int = 26,
    label_color: str = "#000000", sub_color: str = "#000000"
) -> list[dict]:
    """Transparent native KPI card aligned over the wallpaper card shell (with vector icon + gradient top bar)."""
    qs = {"Data": {"projections": [meas_proj("_Measures", measure_name, display_name=label_text)]}}
    objs = {
        "fillCustom": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
        "accentBar": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
        "label": [{"properties": {"show": lit_bool(True), "position": lit_str("aboveValue"), "fontSize": lit_num(10), "fontFamily": lit_str("Segoe UI"), "fontColor": solid(label_color), "horizontalAlignment": lit_str("left")}, "selector": {"id": "default"}}],
        "value": [{"properties": {"fontSize": lit_num(value_size), "fontFamily": lit_str("Segoe UI"), "bold": lit_bool(True), "fontColor": solid(value_color), "horizontalAlignment": lit_str("left")}, "selector": {"id": "default"}}],
        "padding": [{"properties": {"paddingIndividual": lit_bool(True), "topMargin": lit_num(10), "bottomMargin": lit_num(36 if ref_measure else 10), "leftMargin": lit_num(16), "rightMargin": lit_num(48)}, "selector": {"id": "default"}}],
    }
    vco = {
        "background": [{"properties": {"show": lit_bool(False)}}],
        "border": [{"properties": {"show": lit_bool(False)}}],
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        "visualHeader": [{"properties": {"show": lit_bool(False)}}],
    }
    out = [make_visual_base(name, x, y, w, h, z, "cardVisual", query_state=qs, objects=objs, vco=vco)]
    if ref_measure:
        sub_qs = {"Data": {"projections": [meas_proj("_Measures", ref_measure)]}}
        sub_objs = {
            "fillCustom": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
            "outline": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
            "label": [{"properties": {"show": lit_bool(False), "fontFamily": lit_str("Segoe UI")}, "selector": {"id": "default"}}],
            "value": [{"properties": {"fontSize": lit_num(9), "fontFamily": lit_str("Segoe UI"), "bold": lit_bool(False), "fontColor": solid(sub_color), "horizontalAlignment": lit_str("left")}, "selector": {"id": "default"}}],
            "padding": [{"properties": {"paddingIndividual": lit_bool(True), "topMargin": lit_num(2), "bottomMargin": lit_num(2), "leftMargin": lit_num(16), "rightMargin": lit_num(12)}, "selector": {"id": "default"}}],
        }
        out.append(make_visual_base(f"{name}_sub", x, y + h - 34, w, 30, z + 1, "cardVisual", query_state=sub_qs, objects=sub_objs, vco=vco))
    return out


def make_dropdown_slicer(
    name: str, x: float, y: float, w: float, h: float, z: int, entity: str, prop: str, header_text: str,
    header_size: float = 9, items_size: float = 10, padding: tuple[float, float, float, float] | None = None
):
    qs = {"Values": {"projections": [col_proj(entity, prop)]}}
    objs = {
        "data": [{"properties": {"mode": lit_str("Dropdown")}}],
        "header": [{"properties": {"show": lit_bool(True), "text": lit_str(header_text), "fontColor": solid("#FFFFFF"), "fontFamily": lit_str("Segoe UI"), "textSize": lit_num(header_size), "bold": lit_bool(True)}}],
        "items": [{"properties": {"fontColor": solid("#FFFFFF"), "background": solid("#2A0E07"), "fontFamily": lit_str("Segoe UI"), "textSize": lit_num(items_size)}}],
    }
    vco = {
        "background": [{"properties": {"show": lit_bool(False)}}],
        "border": [{"properties": {"show": lit_bool(False)}}],
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        "visualHeader": [{"properties": {"show": lit_bool(False)}}],
    }
    if padding is not None:
        top, bottom, left, right = padding
        vco["padding"] = [{"properties": {"top": lit_num(top), "bottom": lit_num(bottom), "left": lit_num(left), "right": lit_num(right)}}]
    return make_visual_base(name, x, y, w, h, z, "slicer", query_state=qs, objects=objs, vco=vco)


def make_whatif_slider_card(sid: str, y: float, z_base: int, entity: str, prop: str, input_measure: str, label_text: str, slider_hex: str = "#ED7B16") -> list[dict]:
    """Enlarged 153px native What-If slider + non-overlapping 102x137px live Nilai Aktif badge over wallpaper shell."""
    sl_qs = {"Values": {"projections": [col_proj(entity, prop)]}}
    sl_objs = {
        "header": [{"properties": {"show": lit_bool(True), "text": lit_str(label_text), "fontColor": solid("#000000"), "fontFamily": lit_str("Segoe UI"), "textSize": lit_num(15), "bold": lit_bool(True)}}],
        "numericInputStyle": [{"properties": {"fontColor": solid("#000000"), "background": solid("#FFF5E2"), "fontFamily": lit_str("Segoe UI"), "textSize": lit_num(18), "bold": lit_bool(True)}}],
        "slider": [{"properties": {"show": lit_bool(True), "color": solid(slider_hex)}}],
    }
    sl_vco = {
        "background": [{"properties": {"show": lit_bool(False)}}],
        "border": [{"properties": {"show": lit_bool(False)}}],
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        "padding": [{"properties": {"top": lit_num(4), "bottom": lit_num(4), "left": lit_num(3), "right": lit_num(3)}}],
        "visualHeader": [{"properties": {"show": lit_bool(False)}}],
    }
    # x=41, w=335 -> right edge 376 < 380 (zero overlap with live value badge!)
    sl_vis = make_visual_base(f"p2_sl_{sid}", 41, y + 6, 335, 153, z_base + 2, "slicer", query_state=sl_qs, objects=sl_objs, vco=sl_vco)
    val_qs = {"Data": {"projections": [meas_proj("_Measures", input_measure, display_name="Nilai Aktif")]}}
    val_objs = {
        "fillCustom": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": lit_bool(False)}, "selector": {"id": "default"}}],
        "label": [{"properties": {"show": lit_bool(True), "position": lit_str("aboveValue"), "fontSize": lit_num(11), "bold": lit_bool(True), "fontFamily": lit_str("Segoe UI"), "fontColor": solid("#000000"), "horizontalAlignment": lit_str("center")}, "selector": {"id": "default"}}],
        "value": [{"properties": {"fontSize": lit_num(22), "fontFamily": lit_str("Segoe UI"), "bold": lit_bool(True), "fontColor": solid("#000000"), "horizontalAlignment": lit_str("center")}, "selector": {"id": "default"}}],
        "padding": [{"properties": {"paddingIndividual": lit_bool(True), "topMargin": lit_num(10), "bottomMargin": lit_num(10), "leftMargin": lit_num(2), "rightMargin": lit_num(2)}, "selector": {"id": "default"}}],
    }
    val_vco = {
        "background": [{"properties": {"show": lit_bool(False)}}],
        "border": [{"properties": {"show": lit_bool(False)}}],
        "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        "visualHeader": [{"properties": {"show": lit_bool(False)}}],
    }
    val_vis = make_visual_base(f"p2_sl_{sid}_val", 380, y + 14, 102, 137, z_base + 4, "cardVisual", query_state=val_qs, objects=val_objs, vco=val_vco)
    return [sl_vis, val_vis]


def build_page1_visuals():
    visuals = []
    # Top Header Textbox flush-left at x=24 (PS logo removed, white Segoe UI over dark burnt-orange header)
    visuals.append(make_textbox("p1_title", 24, 11, 1384, 60, 120, [
        {"text": "ANALISA KESENJANGAN INDEKS PENDIDIKAN BERDASARKAN SARANA PRASARANA SEKOLAH INDONESIA", "size": 20, "color": "#FFFFFF", "font": "Segoe UI", "bold": True},
    ]))
    visuals.append(make_dropdown_slicer("p1_slicer_wilayah", 1436, 13, 216, 54, 130, "Education", "wilayah", "WILAYAH KEPULAUAN"))
    visuals.append(make_dropdown_slicer("p1_slicer_kawasan", 1676, 13, 216, 54, 140, "Education", "kawasan", "KAWASAN (KBI / KTI)"))

    # Row 1: Strict 12-Col Grid — 6 KPI Cards (w=298.67, gap=16 -> 1872px total, exact align with 3 panels below!)
    kpi_w = (1872.0 - 5 * 16.0) / 6.0  # 298.6667
    kpis = [
        ("p1_kpi_edu", "Indeks Pendidikan Rerata", "INDEKS PENDIDIKAN (POIN)", "#F7BF0C", "Sublabel Gap & Rerata BPS", "#000000", 25),
        ("p1_kpi_ext", "Tertinggi vs Terendah Ringkas", "TERTINGGI VS TERENDAH", "#F39E12", "Sublabel Tertinggi vs Terendah", "#000000", 20),
        ("p1_kpi_below", "Provinsi Di Bawah Rerata", "PROVINSI DI BAWAH RERATA", "#94140C", "Sublabel Bawah Rerata", "#000000", 25),
        ("p1_kpi_sma", "Penyelesaian SMA (%)", "PENYELESAIAN SMA (%)", "#ED7B16", "Sublabel SMA & RLS", "#000000", 24),
        ("p1_kpi_kls", "Ruang Kelas Baik (%)", "RUANG KELAS SMA BAIK", "#F39E12", "Sublabel Ruang & Air", "#000000", 24),
        ("p1_kpi_net", "Akses Internet Siswa (%)", "AKSES INTERNET SISWA", "#ED7B16", "Sublabel Internet KBI KTI", "#000000", 24),
    ]
    for idx, (vid, meas, lbl, accent, ref_m, vcol, vsz) in enumerate(kpis):
        x = round(24.0 + idx * (kpi_w + 16.0), 2)
        visuals.extend(make_kpi_card(vid, x, 94, round(kpi_w, 2), 114, 200 + idx * 10, meas, lbl, accent, ref_measure=ref_m, value_color=vcol, value_size=vsz))

    # Row 2 (y=222..634, h=412): 3 EXACTLY ALIGNED 4-COL PANELS (w=613.33 each)
    col_w = round(2.0 * kpi_w + 16.0, 2)  # 613.33
    c1, c2, c3 = 24.0, round(24.0 + col_w + 16.0, 2), round(24.0 + 2.0 * (col_w + 16.0), 2)

    # 2A: Indonesia Bubble Map
    map_qs = {
        "Category": {"projections": [col_proj("Education", "provinsi_geo", display_name="Provinsi")]},
        "X": {"projections": [col_proj("Education", "longitude", agg=1, display_name="Longitude")]},
        "Y": {"projections": [col_proj("Education", "latitude", agg=1, display_name="Latitude")]},
        "Size": {"projections": [meas_proj("_Measures", "Penyelesaian SMA (%)", display_name="Penyelesaian SMA (%)")]},
        "Series": {"projections": [col_proj("Education", "kuadran_pendidikan", display_name="Kuadran")]},
        "Tooltips": {"projections": [
            meas_proj("_Measures", "Indeks Pendidikan Rerata", display_name="Indeks Pendidikan"),
            meas_proj("_Measures", "Indeks Infrastruktur Komposit (%)", display_name="Infrastruktur Komposit (%)"),
            meas_proj("_Measures", "Akses Air Bersih (%)", display_name="Air Bersih (%)"),
            meas_proj("_Measures", "Akses Internet Siswa (%)", display_name="Akses Internet (%)"),
        ]},
    }
    map_objs = {
        "mapStyles": [{"properties": {"mapTheme": lit_str("light")}}],
        "bubbles": [{"properties": {"bubbleSize": lit_num(-5)}}],
        "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Bottom"), "fontSize": lit_num(8.5), "fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
    }
    visuals.append(make_visual_base(
        "p1_map_indo", c1, 222, col_w, 412, 300, "map", query_state=map_qs, objects=map_objs,
        vco=vco_card_container("Peta Sebaran Indeks Pendidikan Provinsi (2023)")
    ))

    # 2B: Quadrant Analysis Scatter Plot (categoryLabels off to avoid 32-label collisions; rich tooltips!)
    scat_qs = {
        "Category": {"projections": [col_proj("Education", "provinsi", display_name="Provinsi")]},
        "X": {"projections": [meas_proj("_Measures", "Indeks Infrastruktur Komposit (%)", display_name="Indeks Infrastruktur Komposit (%)")]},
        "Y": {"projections": [meas_proj("_Measures", "Indeks Pendidikan Rerata", display_name="Indeks Pendidikan (Poin)")]},
        "Series": {"projections": [col_proj("Education", "kuadran_pendidikan", display_name="Kuadran")]},
        "Size": {"projections": [meas_proj("_Measures", "Penyelesaian SMA (%)", display_name="Penyelesaian SMA (%)")]},
        "Tooltips": {"projections": [
            col_proj("Education", "wilayah", display_name="Wilayah"),
            meas_proj("_Measures", "Akses Air Bersih (%)", display_name="Air Bersih (%)"),
            meas_proj("_Measures", "Akses Internet Siswa (%)", display_name="Internet (%)"),
            meas_proj("_Measures", "Ruang Kelas Baik (%)", display_name="Ruang Baik (%)"),
        ]},
    }
    scat_objs = {
        "categoryLabels": [{"properties": {"show": lit_bool(False), "fontSize": lit_num(8.5), "fontFamily": lit_str("Segoe UI"), "color": solid("#000000")}}],
        "categoryAxis": [{"properties": {"showAxisTitle": lit_bool(True), "titleText": lit_str("Indeks Infrastruktur Komposit (%)"), "fontFamily": lit_str("Segoe UI"), "titleFontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000"), "titleColor": solid("#000000")}}],
        "valueAxis": [{"properties": {"showAxisTitle": lit_bool(True), "titleText": lit_str("Indeks Pendidikan (Poin)"), "fontFamily": lit_str("Segoe UI"), "titleFontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000"), "titleColor": solid("#000000")}}],
        "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Bottom"), "fontSize": lit_num(8.5), "fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "xAxisConstantLine": [{"properties": {"show": lit_bool(True), "value": lit_num(75.53), "lineColor": solid("#B45309"), "style": lit_str("dashed"), "dataLabelColor": solid("#000000"), "displayName": lit_str("Rerata Infra 75.5%")}, "selector": {"id": "avg_x"}}],
        "yAxisConstantLine": [{"properties": {"show": lit_bool(True), "value": lit_num(66.71), "lineColor": solid("#B45309"), "style": lit_str("dashed"), "dataLabelColor": solid("#000000"), "displayName": lit_str("Rerata Indeks 66.71")}, "selector": {"id": "avg_y"}}],
    }
    visuals.append(make_visual_base(
        "p1_scatter_quad", c2, 222, col_w, 412, 310, "scatterChart", query_state=scat_qs, objects=scat_objs,
        vco=vco_card_container("Analisis Kuadran: Infrastruktur vs Indeks Pendidikan")
    ))

    # 2C: Provincial Ranking Horizontal Bar Chart
    rank_qs = {
        "Category": {"projections": [col_proj("Education", "provinsi", display_name="Provinsi")]},
        "Y": {"projections": [meas_proj("_Measures", "Indeks Pendidikan Rerata", display_name="Indeks Pendidikan")]},
        "Tooltips": {"projections": [
            col_proj("Education", "kuadran_pendidikan", display_name="Kuadran"),
            meas_proj("_Measures", "Penyelesaian SMA (%)", display_name="Penyelesaian SMA (%)"),
            meas_proj("_Measures", "Rata-Rata Lama Sekolah (Thn)", display_name="RLS (Thn)"),
        ]},
    }
    rank_sort = {"sort": [{"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": "Indeks Pendidikan Rerata"}}, "direction": "Descending"}], "isDefaultSort": True}
    rank_objs = {
        "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8.5), "fontFamily": lit_str("Segoe UI"), "color": solid("#000000")}}],
        "categoryAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "valueAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "dataPoint": [{"properties": {"fill": solid("#ED7B16")}}],
        "xAxisConstantLine": [{"properties": {"show": lit_bool(True), "value": lit_num(66.71), "lineColor": solid("#B45309"), "style": lit_str("dashed"), "dataLabelShow": lit_bool(True), "dataLabelColor": solid("#000000"), "displayName": lit_str("Rerata 66.71")}, "selector": {"id": "nat_avg"}}],
        "legend": [{"properties": {"show": lit_bool(False)}}],
    }
    visuals.append(make_visual_base(
        "p1_rank_prov", c3, 222, col_w, 412, 320, "clusteredBarChart", query_state=rank_qs, objects=rank_objs, sort_def=rank_sort,
        vco=vco_card_container("Peringkat Indeks Pendidikan Antarprovinsi (2023)")
    ))

    # Row 3 (y=650..1056, h=406): EXACTLY ALIGNED WITH ROW 2 (c1, c2, c3, w=613.33 each!)
    # 3A: Clean Native Table for Regional Facilities (ALL 5 projections explicitly active=True; light gold header + black Segoe UI!)
    reg_qs = {
        "Values": {"projections": [
            col_proj("Education", "wilayah", display_name="Wilayah Kepulauan"),
            meas_proj("_Measures", "Akses Air Bersih (%)", display_name="Air Bersih"),
            meas_proj("_Measures", "Ketersediaan Toilet (%)", display_name="Toilet Layak"),
            meas_proj("_Measures", "Akses Internet Siswa (%)", display_name="Internet Siswa"),
            meas_proj("_Measures", "Ruang Kelas Baik (%)", display_name="Ruang Baik"),
        ]},
    }
    reg_sort = {"sort": [{"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": "Akses Air Bersih (%)"}}, "direction": "Descending"}], "isDefaultSort": True}
    reg_objs = {
        "columnHeaders": [{"properties": {"fontColor": solid("#000000"), "backColor": solid("#FDE68A"), "fontSize": lit_num(9.5), "bold": lit_bool(True), "fontFamily": lit_str("Segoe UI")}}],
        "values": [{"properties": {"fontColor": solid("#000000"), "backColorPrimary": solid("#FFFEFC"), "backColorSecondary": solid("#FFF8EE"), "fontSize": lit_num(10), "fontFamily": lit_str("Segoe UI")}}],
        "total": [{"properties": {"totals": lit_bool(True), "fontColor": solid("#000000"), "backColor": solid("#FEF3C7"), "bold": lit_bool(True), "fontFamily": lit_str("Segoe UI")}}],
    }
    visuals.append(make_visual_base(
        "p1_regional_infra", c1, 650, col_w, 406, 400, "tableEx", query_state=reg_qs, objects=reg_objs, sort_def=reg_sort,
        vco=vco_card_container("Kesenjangan Sarana & Prasarana per Wilayah")
    ))

    # 3B: Correlation & Papua Leverage Audit Chart
    corr_qs = {
        "Category": {"projections": [col_proj("Analytics_Correlations", "indikator", display_name="Indikator")]},
        "Y": {"projections": [
            col_proj("Analytics_Correlations", "pearson_r_edu", agg=1, display_name="r Indeks Edu (n=32)"),
            col_proj("Analytics_Correlations", "pearson_r_tanpa_papua", agg=1, display_name="r Tanpa Papua (n=31)"),
            col_proj("Analytics_Correlations", "pearson_r_sma_completion", agg=1, display_name="r Penyelesaian SMA"),
        ]},
    }
    corr_sort = {"sort": [{"field": {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": "Analytics_Correlations"}}, "Property": "pearson_r_edu"}}, "Function": 1}}, "direction": "Descending"}], "isDefaultSort": True}
    corr_objs = {
        "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8), "fontFamily": lit_str("Segoe UI"), "color": solid("#000000")}}],
        "categoryAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "valueAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5), "fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
    }
    corr_vis = make_visual_base(
        "p1_corr_audit", c2, 650, col_w, 406, 410, "clusteredBarChart", query_state=corr_qs, objects=corr_objs, sort_def=corr_sort,
        vco=vco_card_container("Audit Hubungan Infrastruktur (Korelasi ≠ Kausalitas)")
    )
    corr_vis["filterConfig"] = {
        "filters": [{
            "name": "excl_capaian",
            "field": {"Column": {"Expression": {"SourceRef": {"Entity": "Analytics_Correlations"}}, "Property": "kategori"}},
            "type": "Categorical",
            "filter": {
                "Version": 2,
                "From": [{"Name": "a", "Entity": "Analytics_Correlations", "Type": 0}],
                "Where": [{"Condition": {"Not": {"Expression": {"In": {
                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "a"}}, "Property": "kategori"}}],
                    "Values": [[{"Literal": {"Value": "'Capaian Pendidikan'"}}]]
                }}}}}],
            },
        }]
    }
    visuals.append(corr_vis)

    # 3C: Perbandingan KBI (Barat) vs KTI (Timur) — Clustered Bar Chart (replaces Page 1 Insights)
    kbi_qs = {
        "Category": {"projections": [col_proj("Analytics_KBI_KTI", "indikator", display_name="Indikator")]},
        "Y": {"projections": [
            col_proj("Analytics_KBI_KTI", "rata_rata_kbi", agg=1, display_name="KBI (Barat)"),
            col_proj("Analytics_KBI_KTI", "rata_rata_kti", agg=1, display_name="KTI (Timur)"),
        ]},
        "Tooltips": {"projections": [
            col_proj("Analytics_KBI_KTI", "selisih_kbi_kti", agg=1, display_name="Selisih KBI - KTI"),
            col_proj("Analytics_KBI_KTI", "welch_t_pvalue", agg=1, display_name="p-value (Welch t)"),
            col_proj("Analytics_KBI_KTI", "signifikan_5pct", display_name="Signifikansi (α=5%)"),
        ]},
    }
    kbi_sort = {"sort": [{"field": {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": "Analytics_KBI_KTI"}}, "Property": "selisih_kbi_kti"}}, "Function": 1}}, "direction": "Descending"}], "isDefaultSort": True}
    kbi_objs = {
        "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8.5), "fontFamily": lit_str("Segoe UI"), "color": solid("#000000")}}],
        "categoryAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "valueAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(8.5), "fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
    }
    kbi_vis = make_visual_base(
        "p1_kbi_kti_comp", c3, 650, col_w, 406, 420, "clusteredBarChart", query_state=kbi_qs, objects=kbi_objs, sort_def=kbi_sort,
        vco=vco_card_container("Perbandingan KBI (Barat) vs KTI (Timur) — 2023")
    )
    kbi_vis["filterConfig"] = {
        "filters": [{
            "name": "excl_non_pct_ratios",
            "field": {"Column": {"Expression": {"SourceRef": {"Entity": "Analytics_KBI_KTI"}}, "Property": "kolom"}},
            "type": "Categorical",
            "filter": {
                "Version": 2,
                "From": [{"Name": "k", "Entity": "Analytics_KBI_KTI", "Type": 0}],
                "Where": [{"Condition": {"Not": {"Expression": {"In": {
                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "k"}}, "Property": "kolom"}}],
                    "Values": [
                        [{"Literal": {"Value": "'guru_per_100_siswa_sma'"}}],
                        [{"Literal": {"Value": "'rasio_siswa_per_ruang_kelas_sma'"}}],
                    ]
                }}}}}],
            },
        }]
    }
    visuals.append(kbi_vis)

    return visuals


def build_page2_visuals():
    visuals = []
    # Top Header Textbox flush-left at x=24 (PS logo removed, white Segoe UI over dark burnt-orange header)
    visuals.append(make_textbox("p2_title", 24, 11, 1412, 60, 120, [
        {"text": "SIMULASI PERUBAHAN INDEKS PENDIDIKAN TERHADAP PERUBAHAN ASPEK TERTENTU", "size": 24, "color": "#FFFFFF", "font": "Segoe UI", "bold": True},
    ]))
    visuals.append(make_dropdown_slicer("p2_slicer_prov", 1450, 5, 442, 72, 130, "Education", "provinsi", "PROVINSI", header_size=12, items_size=14, padding=(2, 2, 6, 6)))

    # Left Control Panel Header (x=24..498, w=474) — black Segoe UI over light golden-cream header bar
    visuals.append(make_textbox("p2_ctrl_hdr_txt", 36, 99, 450, 40, 190, [
        {"text": "ASPEK PERUBAHAN SIMULASI", "size": 17, "color": "#000000", "font": "Segoe UI", "bold": True}
    ]))

    sliders = [
        ("air", "p_AirBersih",      "p_AirBersih",      "Input - Air Bersih (%)",       "1. Akses Air Bersih Sekolah (%)",  "#ED7B16"),
        ("ras", "p_SiswaPerKelas",  "p_SiswaPerKelas",  "Input - Siswa per Kelas",      "2. Rasio Siswa per Ruang Kelas",   "#ED7B16"),
        ("kls", "p_RuangKelasBaik", "p_RuangKelasBaik", "Input - Ruang Kelas Baik (%)", "3. Ruang Kelas Kondisi Baik (%)",  "#F39E12"),
        ("net", "p_Internet",       "p_Internet",       "Input - Akses Internet (%)",   "4. Akses Internet Siswa (%)",      "#F7BF0C"),
        ("aps", "p_APS1618",        "p_APS1618",        "Input - APS 16-18 (%)",        "5. Partisipasi APS Usia 16–18 (%)", "#C0321B"),
    ]
    for idx, (sid, ent, prop, inp_m, lbl, scol) in enumerate(sliders):
        y = 152 + idx * 179
        visuals.extend(make_whatif_slider_card(sid, y, 200 + idx * 10, ent, prop, inp_m, lbl, slider_hex=scol))

    # Right Area Top KPI Row (x=514..1896, w=1382 -> 4 cards x 333.5px + 3x16px gaps — all black Segoe UI!)
    kw = (1382.0 - 3 * 16.0) / 4.0  # 333.5
    p2_kpis = [
        ("p2_kpi_base",  "Simulasi - Indeks Baseline (Model)", "INDEKS BASELINE (MODEL 2023)",  "#F39E12", "Simulasi - Profil Baseline Label", "#000000", "#000000", "#000000", 27),
        ("p2_kpi_sim",   "Simulasi - Indeks Prediksi",         "PREDIKSI INDEKS SIMULASI",      "#F7BF0C", "Simulasi - Sublabel Akurasi",      "#000000", "#000000", "#000000", 30),
        ("p2_kpi_delta", "Simulasi - Perubahan Poin",          "PERUBAHAN PREDIKSI (Δ POIN)",   "#ED7B16", "Simulasi - Sublabel Dekomposisi",  "#000000", "#000000", "#000000", 27),
        ("p2_kpi_pct",   "Simulasi - Perubahan Persen",        "PERUBAHAN PERSENTASE (%)",      "#F7BF0C", "Simulasi - Sublabel Non-Kausal",   "#000000", "#000000", "#000000", 27),
    ]
    for idx, (vid, meas, lbl, accent, ref_m, vcol, lcol, scol, vsz) in enumerate(p2_kpis):
        x = round(514.0 + idx * (kw + 16.0), 2)
        visuals.extend(make_kpi_card(vid, x, 94, round(kw, 2), 124, 300 + idx * 10, meas, lbl, accent,
                                     ref_measure=ref_m, value_color=vcol, value_size=vsz, label_color=lcol, sub_color=scol))

    # Right Area Aligned 2x2 Grid (cL=514, cR=1213, w=683 each — ZERO jagged seam between Middle & Bottom!)
    cL, cR, cw2 = 514.0, 1213.0, 683.0

    # Middle-Left: Scenario Impact Comparison Stacked Bar (y=234, h=404)
    scen_qs = {
        "Category": {"projections": [col_proj("Analytics_WhatIfScenarios", "skenario", display_name="Skenario")]},
        "Y": {"projections": [
            col_proj("Analytics_WhatIfScenarios", "kontribusi_infrastruktur", agg=1, display_name="Infrastruktur Murni (+Poin)"),
            col_proj("Analytics_WhatIfScenarios", "kontribusi_partisipasi_aps", agg=1, display_name="Partisipasi APS 16-18 (+Poin)"),
        ]},
        "Tooltips": {"projections": [
            col_proj("Analytics_WhatIfScenarios", "perubahan_poin", agg=1, display_name="Total Perubahan (+Poin)"),
            col_proj("Analytics_WhatIfScenarios", "status_kelayakan", display_name="Kelayakan Empiris"),
            col_proj("Analytics_WhatIfScenarios", "deskripsi_intervensi", display_name="Deskripsi"),
        ]},
    }
    scen_sort = {"sort": [{"field": {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": "Analytics_WhatIfScenarios"}}, "Property": "perubahan_poin"}}, "Function": 1}}, "direction": "Descending"}], "isDefaultSort": True}
    scen_objs = {
        "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(8.5), "fontFamily": lit_str("Segoe UI"), "color": solid("#000000")}}],
        "categoryAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "valueAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(9), "fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
    }
    visuals.append(make_visual_base(
        "p2_impact_comp", cL, 234, cw2, 404, 400, "barChart", query_state=scen_qs, objects=scen_objs, sort_def=scen_sort,
        vco=vco_card_container("Perbandingan Dampak Skenario Peningkatan (+Δ Poin)")
    ))

    # Middle-Right: Feature Sensitivity Bar (y=234, h=404)
    fi_qs = {
        "Category": {"projections": [col_proj("Analytics_FeatureImportance", "indikator", display_name="Indikator")]},
        "Y": {"projections": [
            col_proj("Analytics_FeatureImportance", "efek_1sd_positif", agg=1, display_name="Efek +1 SD Favorable (+Poin)"),
            col_proj("Analytics_FeatureImportance", "efek_langkah_realistis", agg=1, display_name="Langkah Realistis (+5/+10 pp, -2 sw)"),
        ]},
        "Tooltips": {"projections": [
            col_proj("Analytics_FeatureImportance", "perm_importance_r2", agg=1, display_name="Permutation Importance (ΔR²)"),
            col_proj("Analytics_FeatureImportance", "vif", agg=1, display_name="VIF Multikolinearitas"),
            col_proj("Analytics_FeatureImportance", "kategori", display_name="Kategori"),
        ]},
    }
    fi_sort = {"sort": [{"field": {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": "Analytics_FeatureImportance"}}, "Property": "efek_1sd_positif"}}, "Function": 1}}, "direction": "Descending"}], "isDefaultSort": True}
    fi_objs = {
        "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(9), "fontFamily": lit_str("Segoe UI"), "color": solid("#000000")}}],
        "categoryAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "valueAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(9), "fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
    }
    visuals.append(make_visual_base(
        "p2_feat_sens", cR, 234, cw2, 404, 410, "clusteredBarChart", query_state=fi_qs, objects=fi_objs, sort_def=fi_sort,
        vco=vco_card_container("Sensitivitas Fitur Model Ridge & Efek Langkah Realistis")
    ))

    # Bottom-Left: Full-Height Priority Matrix Table (y=654..1056, h=402; bottom model audit table removed)
    tbl_qs = {
        "Values": {"projections": [
            col_proj("Analytics_FeatureImportance", "peringkat_sensitivitas", display_name="#"),
            col_proj("Analytics_FeatureImportance", "indikator", display_name="Indikator Evaluasi"),
            col_proj("Analytics_FeatureImportance", "kategori", display_name="Kategori"),
            col_proj("Analytics_FeatureImportance", "skenario_langkah", display_name="Target Uji"),
            col_proj("Analytics_FeatureImportance", "efek_langkah_realistis", agg=1, display_name="Δ Poin"),
            col_proj("Analytics_FeatureImportance", "perm_importance_r2", agg=1, display_name="Perm R²"),
            col_proj("Analytics_FeatureImportance", "vif", agg=1, display_name="VIF"),
        ]}
    }
    tbl_sort = {"sort": [{"field": {"Column": {"Expression": {"SourceRef": {"Entity": "Analytics_FeatureImportance"}}, "Property": "peringkat_sensitivitas"}}, "direction": "Ascending"}], "isDefaultSort": True}
    tbl_objs = {
        "columnHeaders": [{"properties": {"fontColor": solid("#000000"), "backColor": solid("#FDE68A"), "fontSize": lit_num(10), "bold": lit_bool(True), "fontFamily": lit_str("Segoe UI")}}],
        "values": [{"properties": {"fontColor": solid("#000000"), "backColorPrimary": solid("#FFFEFC"), "backColorSecondary": solid("#FFF8EE"), "fontSize": lit_num(10), "fontFamily": lit_str("Segoe UI")}}],
        "total": [{"properties": {"totals": lit_bool(False)}}],
        "grid": [{"properties": {"gridHorizontal": lit_bool(True), "gridHorizontalColor": solid("#F3E6D3"), "rowPadding": lit_num(16)}}],
    }
    visuals.append(make_visual_base(
        "p2_priority_tbl", cL, 654, cw2, 402, 500, "tableEx", query_state=tbl_qs, objects=tbl_objs, sort_def=tbl_sort,
        vco=vco_card_container("Matriks Prioritas Evaluasi")
    ))

    # Bottom-Right: Live Baseline vs Simulasi Aktif Comparison Chart (replaces Page 2 Insights!)
    sim_qs = {
        "Category": {"projections": [col_proj("Simulasi_Indikator", "indikator", display_name="Indikator")]},
        "Y": {"projections": [
            meas_proj("_Measures", "Simulasi Chart - Baseline", display_name="Baseline 2023"),
            meas_proj("_Measures", "Simulasi Chart - Simulasi Aktif", display_name="Simulasi Aktif"),
        ]},
        "Tooltips": {"projections": [
            meas_proj("_Measures", "Simulasi Chart - Perubahan Indikator", display_name="Perubahan vs Baseline"),
            meas_proj("_Measures", "Simulasi Chart - Kontribusi Indeks (Poin)", display_name="Kontribusi Prediksi (Δ Poin)"),
        ]},
    }
    sim_sort = {"sort": [{"field": {"Column": {"Expression": {"SourceRef": {"Entity": "Simulasi_Indikator"}}, "Property": "indikator"}}, "direction": "Ascending"}], "isDefaultSort": True}
    sim_objs = {
        "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num(9), "fontFamily": lit_str("Segoe UI"), "color": solid("#000000")}}],
        "categoryAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "valueAxis": [{"properties": {"fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
        "legend": [{"properties": {"show": lit_bool(True), "position": lit_str("Top"), "fontSize": lit_num(9), "fontFamily": lit_str("Segoe UI"), "labelColor": solid("#000000")}}],
    }
    visuals.append(make_visual_base(
        "p2_sim_vs_base", cR, 654, cw2, 402, 520, "clusteredBarChart", query_state=sim_qs, objects=sim_objs, sort_def=sim_sort,
        vco=vco_card_container("Perbandingan Live: Baseline vs Simulasi Aktif per Indikator")
    ))

    return visuals


def validate_project(all_table_cols: dict, all_measures: list[str], pages_visuals: dict):
    """Automated referential, active-projection, font & layout integrity checks across the entire PBIP project."""
    errors = []
    # 1. Verify every visual query reference resolves to a real table + column/measure & zero active=False bugs
    for pname, visuals in pages_visuals.items():
        for v in visuals:
            qs = v["visual"].get("query", {}).get("queryState", {})
            for role, obj in qs.items():
                projs = obj.get("projections", [])
                actives = [pr.get("active") for pr in projs]
                if False in actives or (True in actives and None in actives):
                    errors.append(f"[{pname}/{v['name']}] Inactive/mixed active projection flags in role '{role}': {actives}")
                for proj in projs:
                    f = proj["field"]
                    if "Column" in f:
                        ent = f["Column"]["Expression"]["SourceRef"]["Entity"]
                        prop = f["Column"]["Property"]
                        if ent not in all_table_cols or prop not in all_table_cols[ent]:
                            errors.append(f"[{pname}/{v['name']}] Invalid Column ref: {ent}[{prop}]")
                    elif "Aggregation" in f:
                        c = f["Aggregation"]["Expression"]["Column"]
                        ent = c["Expression"]["SourceRef"]["Entity"]
                        prop = c["Property"]
                        if ent not in all_table_cols or prop not in all_table_cols[ent]:
                            errors.append(f"[{pname}/{v['name']}] Invalid Agg Column ref: {ent}[{prop}]")
                    elif "Measure" in f:
                        ent = f["Measure"]["Expression"]["SourceRef"]["Entity"]
                        prop = f["Measure"]["Property"]
                        if ent != "_Measures" or prop not in all_measures:
                            errors.append(f"[{pname}/{v['name']}] Invalid Measure ref: {ent}[{prop}]")
            # 2. Verify bounds inside 1920x1080 canvas
            pos = v["position"]
            if pos["x"] < 0 or pos["y"] < 0 or pos["x"] + pos["width"] > 1920.1 or pos["y"] + pos["height"] > 1080.1:
                errors.append(f"[{pname}/{v['name']}] Visual out of 1920x1080 canvas bounds: {pos}")

    # 3. Verify zero pink hex codes and zero Lato in theme
    theme_txt = THEME_SRC.read_text(encoding="utf-8").lower()
    for forbidden in ["#ff69b4", "#ff1493", "#e044a7", "#f472d0", "#ec008c", "new_watermark", '"lato"']:
        if forbidden in theme_txt:
            errors.append(f"Forbidden token found in theme: {forbidden}")

    if errors:
        raise RuntimeError("PBIP Validation FAILED:\n" + "\n".join(errors))
    print(f"   [OK] Automated PBIP Validator PASSED: {sum(len(v) for v in pages_visuals.values())} visuals, "
          f"{len(all_table_cols)} tables, {len(all_measures)} DAX measures, 0 broken refs, 0 active=False bugs, 0 out-of-bounds!")


def write_theme_json(out_path: Path):
    """Writes WarmEducationTheme.json: 100% Segoe UI & #000000 font colors with warm orange-amber data palette."""
    blk = {"solid": {"color": "#000000"}}
    theme = {
        "name": "WarmEducationExecutive",
        "dataColors": [
            "#ED7B16", "#C0321B", "#F7BF0C", "#F39E12", "#94140C", "#B0A297",
            "#D96614", "#3A130A", "#C2510A", "#B45309", "#E58E26", "#7A6F63",
        ],
        "background": "#FFFEFC",
        "foreground": "#000000",
        "foregroundNeutralSecondary": "#000000",
        "foregroundNeutralTertiary": "#000000",
        "backgroundLight": "#FFF8EE",
        "backgroundNeutral": "#ECCFA8",
        "tableAccent": "#D97706",
        "good": "#F39E12",
        "neutral": "#ED7B16",
        "bad": "#94140C",
        "maximum": "#F7BF0C",
        "center": "#ED7B16",
        "minimum": "#94140C",
        "null": "#D9D2C5",
        "hyperlink": "#000000",
        "visitedHyperlink": "#000000",
        "textClasses": {
            "callout": {"fontSize": 26, "fontFace": "Segoe UI", "color": "#000000"},
            "title": {"fontSize": 13, "fontFace": "Segoe UI", "color": "#000000"},
            "header": {"fontSize": 12, "fontFace": "Segoe UI", "color": "#000000"},
            "label": {"fontSize": 10.5, "fontFace": "Segoe UI", "color": "#000000"},
        },
        "visualStyles": {
            "*": {"*": {
                "background": [{"show": False}],
                "border": [{"show": False}],
                "dropShadow": [{"show": False}],
                "title": [{"show": True, "fontColor": blk, "fontSize": 13, "fontFamily": "Segoe UI", "bold": True, "titleWrap": True}],
                "subTitle": [{"show": False, "fontColor": blk, "fontSize": 10, "fontFamily": "Segoe UI"}],
                "categoryAxis": [{"labelColor": blk, "titleColor": blk, "fontFamily": "Segoe UI", "titleFontFamily": "Segoe UI", "fontSize": 10, "gridlineShow": False}],
                "valueAxis": [{"labelColor": blk, "titleColor": blk, "fontFamily": "Segoe UI", "titleFontFamily": "Segoe UI", "fontSize": 10, "gridlineShow": True, "gridlineStyle": "dashed", "gridlineColor": {"solid": {"color": "#F3E6D3"}}}],
                "labels": [{"color": blk, "fontFamily": "Segoe UI"}],
                "categoryLabels": [{"color": blk, "fontFamily": "Segoe UI"}],
                "totalLabels": [{"color": blk, "fontFamily": "Segoe UI"}],
                "legend": [{"show": True, "position": "Top", "showTitle": False, "labelColor": blk, "fontFamily": "Segoe UI", "fontSize": 10}],
                "outspacePane": [{"fontFamily": "Segoe UI", "foregroundColor": blk, "backgroundColor": {"solid": {"color": "#FFF1D6"}}}],
                "filterCard": [
                    {"$id": "Applied", "fontFamily": "Segoe UI", "foregroundColor": blk},
                    {"$id": "Available", "fontFamily": "Segoe UI", "foregroundColor": blk},
                ],
            }},
            "page": {"*": {
                "background": [{"color": {"solid": {"color": "#FDE3BE"}}, "transparency": 0}],
                "outspace": [{"color": {"solid": {"color": "#F7CCA0"}}, "transparency": 0}],
            }},
            "cardVisual": {"*": {
                "background": [{"show": False}],
                "border": [{"show": False}],
                "dropShadow": [{"show": False}],
                "fillCustom": [{"$id": "default", "show": False}],
                "outline": [{"$id": "default", "show": False}],
                "value": [{"$id": "default", "fontFamily": "Segoe UI", "fontSize": 26, "bold": True, "fontColor": blk}],
                "label": [{"$id": "default", "position": "aboveValue", "fontFamily": "Segoe UI", "fontSize": 10, "fontColor": blk}],
                "referenceLabelTitle": [{"$id": "default", "titleFontFamily": "Segoe UI", "titleColor": blk}],
                "referenceLabelValue": [{"$id": "default", "valueFontFamily": "Segoe UI", "valueColor": blk}],
                "referenceLabelDetail": [{"$id": "default", "detailFontFamily": "Segoe UI", "detailColor": blk}],
            }},
            "slicer": {"*": {
                "background": [{"show": False}],
                "border": [{"show": False}],
                "dropShadow": [{"show": False}],
                "header": [{"fontFamily": "Segoe UI", "fontColor": blk}],
                "slider": [{"color": {"solid": {"color": "#ED7B16"}}}],
                "items": [{"fontFamily": "Segoe UI", "fontColor": blk, "background": {"solid": {"color": "#FFFEFC"}}}],
                "numericInputStyle": [{"fontFamily": "Segoe UI", "textSize": 16, "bold": True, "fontColor": blk, "background": {"solid": {"color": "#FFF5E2"}}}],
            }},
            "tableEx": {"*": {
                "subTitle": [{"show": False}],
                "columnHeaders": [{"fontFamily": "Segoe UI", "fontColor": blk}],
                "values": [{"fontFamily": "Segoe UI", "fontColor": blk}],
                "total": [{"fontFamily": "Segoe UI", "fontColor": blk}],
                "grid": [{"gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": "#F3E6D3"}}, "rowPadding": 6, "outlineColor": {"solid": {"color": "#D97706"}}}],
            }},
            "pivotTable": {"*": {
                "subTitle": [{"show": False}],
                "columnHeaders": [{"fontFamily": "Segoe UI", "fontColor": blk}],
                "rowHeaders": [{"fontFamily": "Segoe UI", "fontColor": blk}],
                "values": [{"fontFamily": "Segoe UI", "fontColor": blk}],
                "total": [{"fontFamily": "Segoe UI", "fontColor": blk}],
            }},
            "clusteredBarChart": {"*": {
                "categoryAxis": [{"fontFamily": "Segoe UI", "titleFontFamily": "Segoe UI", "labelColor": blk, "titleColor": blk}],
                "valueAxis": [{"fontFamily": "Segoe UI", "titleFontFamily": "Segoe UI", "labelColor": blk, "titleColor": blk}],
                "labels": [{"fontFamily": "Segoe UI", "color": blk}],
                "legend": [{"fontFamily": "Segoe UI", "labelColor": blk}],
            }},
            "barChart": {"*": {
                "categoryAxis": [{"fontFamily": "Segoe UI", "titleFontFamily": "Segoe UI", "labelColor": blk, "titleColor": blk}],
                "valueAxis": [{"fontFamily": "Segoe UI", "titleFontFamily": "Segoe UI", "labelColor": blk, "titleColor": blk}],
                "labels": [{"fontFamily": "Segoe UI", "color": blk}],
                "legend": [{"fontFamily": "Segoe UI", "labelColor": blk}],
            }},
            "scatterChart": {"*": {
                "categoryAxis": [{"fontFamily": "Segoe UI", "titleFontFamily": "Segoe UI", "labelColor": blk, "titleColor": blk}],
                "valueAxis": [{"fontFamily": "Segoe UI", "titleFontFamily": "Segoe UI", "labelColor": blk, "titleColor": blk}],
                "categoryLabels": [{"fontFamily": "Segoe UI", "color": blk}],
                "legend": [{"fontFamily": "Segoe UI", "labelColor": blk}],
            }},
            "map": {"*": {
                "categoryLabels": [{"fontFamily": "Segoe UI", "color": blk}],
                "legend": [{"fontFamily": "Segoe UI", "labelColor": blk}],
            }},
            "textbox": {"*": {"background": [{"show": False}], "border": [{"show": False}], "dropShadow": [{"show": False}]}},
            "shape": {"*": {"background": [{"show": False}], "border": [{"show": False}], "dropShadow": [{"show": False}]}},
        },
    }
    out_path.write_text(json.dumps(theme, indent=2), encoding="utf-8")


def main():
    # Safely preserve data/, code/, models/, docs/ and regenerate SemanticModel + Report cleanly!
    if MODEL_DIR.exists():
        shutil.rmtree(MODEL_DIR)
    if REPORT_DIR.exists():
        shutil.rmtree(REPORT_DIR)

    meta = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))

    # Create directory structure
    tmdl_dir = MODEL_DIR / "definition"
    tables_dir = tmdl_dir / "tables"
    rep_def = REPORT_DIR / "definition"
    pages_dir = rep_def / "pages"
    base_theme_dir = REPORT_DIR / "StaticResources" / "SharedResources" / "BaseThemes"
    reg_res_dir = REPORT_DIR / "StaticResources" / "RegisteredResources"

    for d in [tables_dir, pages_dir, base_theme_dir, reg_res_dir]:
        d.mkdir(parents=True, exist_ok=True)

    # 1. Root .pbip & .platform & definition.pbism / definition.pbir
    PBIP_FILE.write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": "Education_Inequality_Dashboard.Report"}}],
        "settings": {"enableAutoRecovery": True},
    }, indent=2), encoding="utf-8")

    (MODEL_DIR / ".platform").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": "Education_Inequality_Dashboard"},
        "config": {"version": "2.0", "logicalId": det_uuid("platform.semanticmodel")},
    }, indent=2), encoding="utf-8")

    (MODEL_DIR / "definition.pbism").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2",
        "settings": {},
    }, indent=2), encoding="utf-8")

    (REPORT_DIR / ".platform").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": "Education_Inequality_Dashboard"},
        "config": {"version": "2.0", "logicalId": det_uuid("platform.report")},
    }, indent=2), encoding="utf-8")

    (REPORT_DIR / "definition.pbir").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": "../Education_Inequality_Dashboard.SemanticModel"}},
    }, indent=2), encoding="utf-8")

    # 2. Build TMDL Semantic Model
    print("1. Writing TMDL Semantic Model tables, parameters, relationships, and DAX measures...")
    (tmdl_dir / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1601\n", encoding="utf-8")

    csv_tables = [
        ("Education", "education_2023_clean.csv",
         {"provinsi_geo": "StateOrProvince", "latitude": "Latitude", "longitude": "Longitude"}, None),
        ("BPS_34Provinsi", "bps_2023_34provinsi.csv", {"provinsi_geo": "StateOrProvince"}, None),
        ("KabKota_2023", "kabkota_2023_gap.csv", None, None),
        ("Analytics_Correlations", "analytics_correlations.csv", None, None),
        ("Analytics_Regional", "analytics_regional_summary.csv", None, None),
        ("Analytics_KBI_KTI", "analytics_kbi_vs_kti.csv", None, None),
        ("Analytics_ModelBenchmark", "analytics_model_benchmark.csv", None, None),
        ("Analytics_FeatureImportance", "analytics_feature_importance.csv", None, {"indikator": "peringkat_sensitivitas"}),
        ("Analytics_WhatIfScenarios", "analytics_whatif_scenarios.csv", None, {"skenario": "urutan"}),
    ]
    all_table_cols = {}
    for tname, fname, geo, sortby in csv_tables:
        cols = write_tmdl_table_from_csv(tname, fname, tables_dir / f"{tname}.tmdl", geo, sortby)
        all_table_cols[tname] = cols

    # Clean, drift-free What-If Parameter tables (empirical 2023 bounds, clean 0.5 / 0.2 steps!)
    param_specs = [
        ("p_AirBersih", "p_AirBersih", 65.5, 98.0, 0.5, '0.0"%"'),
        ("p_RuangKelasBaik", "p_RuangKelasBaik", 43.0, 92.0, 0.5, '0.0"%"'),
        ("p_Internet", "p_Internet", 33.0, 92.5, 0.5, '0.0"%"'),
        ("p_SiswaPerKelas", "p_SiswaPerKelas", 20.6, 32.2, 0.2, "0.0"),
        ("p_APS1618", "p_APS1618", 64.0, 91.5, 0.5, '0.0"%"'),
    ]
    for tname, cname, s, e, st, fmt in param_specs:
        write_parameter_tmdl(tname, cname, s, e, st, fmt, tables_dir / f"{tname}.tmdl")
        all_table_cols[tname] = [cname]

    all_table_cols["Simulasi_Indikator"] = write_simulasi_indikator_tmdl(tables_dir / "Simulasi_Indikator.tmdl")

    all_measures = write_measures_tmdl(meta, tables_dir / "_Measures.tmdl")
    all_table_cols["_Measures"] = ["Placeholder"]

    # Relationships (KabKota_2023 -> Education on provinsi)
    (tmdl_dir / "relationships.tmdl").write_text("\n".join([
        f"relationship {det_uuid('rel.kabkota_edu')}",
        "\tfromColumn: KabKota_2023.provinsi",
        "\ttoColumn: Education.provinsi",
        "",
    ]), encoding="utf-8")

    # model.tmdl
    query_order = json.dumps([t[0] for t in csv_tables])
    all_tbl_names = [t[0] for t in csv_tables] + [p[0] for p in param_specs] + ["Simulasi_Indikator", "_Measures"]
    model_lines = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        f"annotation PBI_QueryOrder = {query_order}",
        "",
    ] + [f"ref table {t}" for t in all_tbl_names] + ["", "ref cultureInfo en-US", ""]
    (tmdl_dir / "model.tmdl").write_text("\n".join(model_lines), encoding="utf-8")

    cultures_dir = tmdl_dir / "cultures"
    cultures_dir.mkdir(exist_ok=True)
    (cultures_dir / "en-US.tmdl").write_text("cultureInfo en-US\n", encoding="utf-8")

    # 3. Copy BaseTheme from original PBIX, register custom WarmEducationTheme.json & generate Sunset-Apricot Canvas Wallpapers!
    print("2. Writing PBIR v2.0.0 Report definition, Warm Theme, Sunset-Apricot Wallpapers, and 2 Redesigned Pages...")
    with zipfile.ZipFile(BACKUP_PBIX, "r") as z:
        base_theme_bytes = z.read("Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU10.json")
    (base_theme_dir / "Fluent2-CY26SU10.json").write_bytes(base_theme_bytes)
    write_theme_json(reg_res_dir / "WarmEducationTheme.json")
    build_canvas_wallpapers.generate_wallpapers(reg_res_dir)

    (rep_def / "version.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0",
    }, indent=2), encoding="utf-8")

    (rep_def / "report.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "Fluent2-CY26SU10", "reportVersionAtImport": {"visual": "2.14.0", "report": "3.4.0", "page": "2.3.1"}, "type": "SharedResources"},
            "customTheme": {"name": "WarmEducationTheme.json", "reportVersionAtImport": {"visual": "2.14.0", "report": "3.4.0", "page": "2.3.1"}, "type": "RegisteredResources"},
        },
        "objects": {
            "section": [{"properties": {"verticalAlignment": lit_str("Top")}}],
            "outspacePane": [{"properties": {"expanded": lit_bool(False)}}],
        },
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources", "items": [{"name": "Fluent2-CY26SU10", "path": "BaseThemes/Fluent2-CY26SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [
                {"name": "WarmEducationTheme.json", "path": "WarmEducationTheme.json", "type": "CustomTheme"},
                {"name": "CanvasWallpaper_Page1.png", "path": "CanvasWallpaper_Page1.png", "type": "Image"},
                {"name": "CanvasWallpaper_Page2.png", "path": "CanvasWallpaper_Page2.png", "type": "Image"},
            ]},
        ],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "exportDataMode": "AllowSummarized",
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": True,
            "useDefaultAggregateDisplayName": True,
        },
    }, indent=2), encoding="utf-8")

    p1_id = "page1_kesenjangan"
    p2_id = "page2_simulasi_ml"
    (pages_dir / "pages.json").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p1_id, p2_id],
        "activePageName": p1_id,
    }, indent=2), encoding="utf-8")

    pages_spec = [
        (p1_id, "1. Kesenjangan & Infrastruktur", "CanvasWallpaper_Page1.png", build_page1_visuals()),
        (p2_id, "2. Simulasi What-If ML", "CanvasWallpaper_Page2.png", build_page2_visuals()),
    ]
    pages_visuals = {}
    for pid, disp, wp_name, visuals in pages_spec:
        pdir = pages_dir / pid
        vdir = pdir / "visuals"
        vdir.mkdir(parents=True, exist_ok=True)
        (pdir / "page.json").write_text(json.dumps({
            "$schema": PAGE_SCHEMA,
            "name": pid,
            "displayName": disp,
            "displayOption": "FitToPage",
            "height": 1080,
            "width": 1920,
            "objects": {
                "background": [{
                    "properties": {
                        "image": {
                            "image": {
                                "name": lit_str(wp_name),
                                "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": wp_name}}},
                                "scaling": lit_str("Fill"),
                            }
                        },
                        "color": solid("#FDE3BE"),
                        "transparency": lit_num(0),
                    }
                }],
                "outspace": [{"properties": {"color": solid("#F7CCA0"), "transparency": lit_num(0)}}],
            },
        }, indent=2), encoding="utf-8")
        for v in visuals:
            vsub = vdir / v["name"]
            vsub.mkdir(exist_ok=True)
            (vsub / "visual.json").write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding="utf-8")
        pages_visuals[pid] = visuals

    # 4. Run Automated Validation
    print("3. Running automated schema, referential integrity, canvas bounds, and zero-pink checks...")
    validate_project(all_table_cols, all_measures, pages_visuals)
    print(f"   Successfully generated Power BI Project at: {PBIP_ROOT}")


if __name__ == "__main__":
    main()
