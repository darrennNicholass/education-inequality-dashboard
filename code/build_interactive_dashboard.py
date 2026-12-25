"""
Builds a 100% self-contained, zero-external-dependency Interactive HTML5 Dashboard
(`dashboard_interactive/index.html`) that mirrors BOTH redesigned Power BI pages
with live cross-filtering, interactive Indonesia map, quadrant scatter plot,
and real-time What-If Ridge Regression Simulator (matching sklearn & Power BI DAX
to 12 decimal places).
"""

import json
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
OUT_DIR = PROJECT_ROOT / "docs" / "dashboard_interactive"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    edu = pd.read_csv(DATA_DIR / "education_2023_clean.csv")
    corr = pd.read_csv(DATA_DIR / "analytics_correlations.csv")
    fi = pd.read_csv(DATA_DIR / "analytics_feature_importance.csv")
    scen = pd.read_csv(DATA_DIR / "analytics_whatif_scenarios.csv")
    meta = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))

    # Compact data payload embedded cleanly into HTML (zero network/CORS dependency!)
    keep_cols = [
        "provinsi", "wilayah", "kawasan", "latitude", "longitude",
        "indeks_pendidikan", "hls_metode_baru", "rls_metode_baru", "tingkat_penyelesaian_sma",
        "persentase_ruang_kelas_sma_baik", "persentase_ketersediaan_air_bersih",
        "persentase_ketersediaan_toilet", "persentase_peserta_didik_5_24_mengakses_internet",
        "guru_per_100_siswa_sma", "rasio_siswa_per_ruang_kelas_sma", "aps_usia_16_18_persen",
        "indeks_infrastruktur_komposit", "kuadran_pendidikan", "peringkat_indeks",
        "gap_intraprovinsi_kk", "prediksi_indeks_ml"
    ]
    payload = {
        "edu": edu[keep_cols].to_dict(orient="records"),
        "corr": corr.to_dict(orient="records"),
        "fi": fi.to_dict(orient="records"),
        "scen": scen.to_dict(orient="records"),
        "meta": meta,
    }
    payload_json = json.dumps(payload, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>DAC PriaSolo — Dashboard Kesenjangan Pendidikan & Simulasi What-If ML</title>
<style>
  :root {{
    --yellow: #F7BF0C; --amber: #F39E12; --orange: #ED7B16;
    --deep-orange: #D96614; --vermilion: #C0321B; --deep-red: #94140C;
    --hdr-l: #3A130A; --hdr-m: #8C240E; --hdr-r: #D96614;
    --bg: #FDE3BE; --soft: #FFF8EE; --text: #242424; --muted: #5C5549;
    --white: #FFFEFC; --border: #ECCFA8; --grid: #F3E6D3;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Lato', system-ui, -apple-system, sans-serif; }}
  body {{
    background:
      radial-gradient(circle at 90% 12%, rgba(247,191,12,0.28) 0%, transparent 38%),
      radial-gradient(circle at 12% 88%, rgba(237,123,22,0.22) 0%, transparent 40%),
      radial-gradient(#B45309 0.9px, transparent 0.9px),
      linear-gradient(135deg, #FFF1D6 0%, #FDE3BE 50%, #F7CCA0 100%);
    background-size: auto, auto, 28px 28px, auto;
    color: var(--text); min-height: 100vh;
  }}
  .header {{
    background: linear-gradient(90deg, var(--hdr-l) 0%, var(--hdr-m) 52%, var(--hdr-r) 100%);
    border-bottom: 4px solid var(--yellow);
    padding: 13px 24px; display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
    box-shadow: 0 4px 14px rgba(58,19,10,0.22);
  }}
  .hdr-left {{ display: flex; align-items: center; gap: 13px; }}
  .brand-crest {{
    width: 42px; height: 42px; border-radius: 10px; flex-shrink: 0;
    background: linear-gradient(135deg, var(--yellow), var(--orange));
    color: var(--hdr-l); font-weight: 900; font-size: 16px;
    display: flex; align-items: center; justify-content: center; letter-spacing: 0.5px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.22);
  }}
  .hdr-title h1 {{ color: #fff; font-size: 19.5px; letter-spacing: 0.3px; }}
  .hdr-title p {{ color: #FFE8A3; font-size: 11.5px; margin-top: 2px; }}
  .hdr-controls {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
  .filter-box {{
    background: rgba(42,14,7,0.62); border: 1px solid var(--yellow); border-radius: 8px; padding: 5px 11px;
    display: flex; flex-direction: column; min-width: 175px; backdrop-filter: blur(6px);
  }}
  .filter-box label {{ font-size: 9.5px; font-weight: 700; color: #FDE68A; text-transform: uppercase; letter-spacing: 0.4px; }}
  .filter-box select {{ border: none; outline: none; font-size: 12.5px; font-weight: 600; color: #fff; background: transparent; cursor: pointer; }}
  .filter-box select option {{ color: #242424; background: #FFFEFC; }}
  .nav-tabs {{ display: flex; gap: 6px; background: rgba(42,14,7,0.58); padding: 4px; border-radius: 9px; border: 1px solid rgba(253,186,116,0.4); }}
  .nav-btn {{
    padding: 8px 15px; border-radius: 7px; font-size: 12px; font-weight: 700; cursor: pointer;
    border: none; background: transparent; color: #FFE8A3; transition: all 0.15s;
  }}
  .nav-btn.active {{ background: linear-gradient(90deg, var(--yellow), var(--amber)); color: var(--hdr-l); }}
  .nav-btn:hover:not(.active) {{ background: rgba(255,255,255,0.12); color: #fff; }}
  .page {{ display: none; padding: 16px 24px 24px; max-width: 1920px; margin: 0 auto; }}
  .page.active {{ display: block; }}
  .kpi-grid-6 {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 16px; margin-bottom: 16px; }}
  .kpi-grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 16px; }}
  .kpi-card {{
    background: var(--white); border: 1px solid var(--border); border-radius: 11px; padding: 0; overflow: hidden;
    box-shadow: 0 4px 14px rgba(124,45,18,0.09); position: relative;
  }}
  .kpi-card::before {{
    content: ""; display: block; height: 4px; width: calc(100% - 20px); margin: 0 auto; border-radius: 0 0 3px 3px;
    background: linear-gradient(90deg, var(--yellow), var(--orange));
  }}
  .kpi-card.alert::before {{ background: linear-gradient(90deg, var(--vermilion), var(--deep-red)); }}
  .kpi-card.hero {{
    background: linear-gradient(135deg, var(--hdr-l) 0%, var(--hdr-m) 55%, var(--hdr-r) 100%);
    border-color: var(--orange); box-shadow: 0 6px 18px rgba(124,45,18,0.22);
  }}
  .kpi-card.hero::before {{ display: none; }}
  .kpi-top {{ padding: 11px 15px 9px; }}
  .kpi-label {{ font-size: 10px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.35px; }}
  .kpi-card.hero .kpi-label {{ color: #FDE68A; }}
  .kpi-val {{ font-size: 27px; font-weight: 800; color: var(--text); margin: 5px 0 2px; line-height: 1.1; }}
  .kpi-card.hero .kpi-val {{ color: #fff; font-size: 30px; }}
  .kpi-sub {{
    font-size: 10.5px; color: #4A392E; background: #FFF8EE; border-top: 1px solid var(--grid);
    padding: 7px 15px; font-weight: 500;
  }}
  .kpi-card.hero .kpi-sub {{ background: rgba(0,0,0,0.16); border-top-color: rgba(253,230,138,0.2); color: #FEF3C7; }}
  .row-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 16px; }}
  .row-2 {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-bottom: 16px; }}
  .panel {{
    background: var(--white); border: 1px solid var(--border); border-radius: 11px; overflow: hidden;
    box-shadow: 0 4px 14px rgba(124,45,18,0.09); display: flex; flex-direction: column;
  }}
  .panel-hdr {{
    background: linear-gradient(180deg, #FFF7EA 0%, #FFFDF9 100%);
    border-bottom: 1px solid var(--grid); padding: 11px 16px; display: flex; align-items: center; gap: 9px;
  }}
  .panel-hdr::before {{
    content: ""; width: 4px; height: 19px; border-radius: 2px; flex-shrink: 0;
    background: linear-gradient(180deg, var(--yellow), var(--orange));
  }}
  .panel-hdr h2 {{ font-size: 13.5px; font-weight: 800; color: var(--text); }}
  .panel-body {{ padding: 12px 14px; flex: 1; display: flex; flex-direction: column; }}
  .insight-body {{ padding: 11px 14px; display: flex; flex-direction: column; gap: 10px; flex: 1; }}
  .ins-card {{ border: 1px solid var(--border); border-radius: 9px; padding: 10px 12px; border-left: 5px solid var(--orange); }}
  .ins-card.yellow {{ background: #FFFBEB; border-color: #FCD34D; border-left-color: var(--yellow); }}
  .ins-card.orange {{ background: #FFF7ED; border-color: #FDBA74; border-left-color: var(--orange); }}
  .ins-card.red {{ background: #FEF2F2; border-color: #FCA5A5; border-left-color: var(--deep-red); }}
  .ins-card h3 {{ font-size: 11px; font-weight: 800; margin-bottom: 4px; color: var(--hdr-l); }}
  .ins-card p {{ font-size: 11.2px; line-height: 1.44; color: #4A392E; }}
  .p2-layout {{ display: grid; grid-template-columns: 474px 1fr; gap: 16px; align-items: start; }}
  .ctrl-panel {{ background: var(--white); }}
  .ctrl-hdr {{
    background: linear-gradient(90deg, var(--hdr-l) 0%, var(--hdr-m) 55%, var(--hdr-r) 100%);
    color: #fff; padding: 12px 16px; font-size: 12.5px; font-weight: 800; letter-spacing: 0.3px;
  }}
  .ctrl-body {{ padding: 14px; display: flex; flex-direction: column; gap: 12px; }}
  .preset-row {{ display: flex; gap: 6px; flex-wrap: wrap; }}
  .preset-btn {{
    flex: 1; min-width: 96px; padding: 7px 8px; font-size: 11px; font-weight: 700; border-radius: 7px;
    border: 1px solid var(--border); background: #FFF7EB; color: var(--hdr-l); cursor: pointer; transition: all 0.15s;
  }}
  .preset-btn:hover {{ background: linear-gradient(90deg, var(--orange), var(--vermilion)); color: #fff; border-color: var(--orange); }}
  .sl-card {{
    background: #FFFBF4; border: 1px solid #EED3AF; border-radius: 10px; padding: 14px;
    border-left: 5px solid var(--orange); box-shadow: 0 2px 6px rgba(124,45,18,0.06);
  }}
  .sl-top {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 10px; }}
  .sl-title {{ font-size: 13px; font-weight: 700; color: var(--text); }}
  .sl-val {{
    font-size: 22px; font-weight: 800; color: var(--hdr-l);
    background: linear-gradient(180deg, #FFF8E7, #FDE8C4); border: 1px solid #EBC790;
    border-radius: 8px; padding: 5px 12px; min-width: 96px; text-align: center;
  }}
  input[type=range] {{ width: 100%; height: 10px; accent-color: var(--orange); cursor: pointer; margin: 6px 0; }}
  .sl-bounds {{ display: flex; justify-content: space-between; font-size: 11px; color: var(--muted); font-weight: 600; margin-top: 4px; }}
  table.prio {{ width: 100%; border-collapse: collapse; font-size: 11.5px; }}
  table.prio th {{ background: linear-gradient(90deg, var(--hdr-l), var(--hdr-m)); color: #FDE68A; text-align: left; padding: 8px 9px; font-size: 11px; }}
  table.prio td {{ padding: 8px 9px; border-bottom: 1px solid var(--grid); }}
  table.prio tr:nth-child(even) {{ background: #FFF8EE; }}
  .dbar-track {{ height: 6px; background: #F1E4D1; border-radius: 3px; overflow: hidden; margin-top: 3px; }}
  .dbar-fill {{ height: 100%; border-radius: 3px; }}
  .bar-row {{ display: flex; align-items: center; gap: 8px; margin-bottom: 5px; font-size: 11px; }}
  .bar-lbl {{ width: 150px; text-align: right; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: pointer; }}
  .bar-track {{ flex: 1; background: #F5EFE0; height: 15px; border-radius: 4px; position: relative; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 4px; transition: width 0.25s; }}
  .bar-num {{ width: 46px; font-weight: 700; font-size: 11px; }}
  .svg-wrap {{ width: 100%; height: 295px; position: relative; }}
  .tooltip {{
    position: fixed; pointer-events: none; background: rgba(36,36,36,0.95); color: #fff;
    padding: 8px 11px; border-radius: 7px; font-size: 11.5px; line-height: 1.45;
    border-left: 4px solid var(--yellow); z-index: 9999; display: none; max-width: 280px;
  }}
  @media (max-width: 1250px) {{
    .kpi-grid-6 {{ grid-template-columns: repeat(3, 1fr); }}
    .row-3, .row-2, .p2-layout {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
<div class="header">
  <div class="hdr-left">
    <div class="brand-crest">PS</div>
    <div class="hdr-title">
      <h1 id="hdrTitle">KESENJANGAN PENDIDIKAN &amp; INFRASTRUKTUR INDONESIA</h1>
      <p id="hdrSub">Potret Nasional &amp; 32 Provinsi • Audit BPS Statistik Pendidikan 2023 • Analisis Deskriptif &amp; Korelasional (Non-Kausal)</p>
    </div>
  </div>
  <div class="hdr-controls">
    <div id="p1Filters" style="display:flex; gap:8px; flex-wrap:wrap;">
      <div class="filter-box">
        <label>Wilayah Kepulauan</label>
        <select id="selWilayah"><option value="ALL">Semua (6 Wilayah)</option></select>
      </div>
      <div class="filter-box">
        <label>Kawasan (KBI / KTI)</label>
        <select id="selKawasan">
          <option value="ALL">Semua (32 Provinsi)</option>
          <option value="KBI (Barat)">KBI — Kawasan Barat (15)</option>
          <option value="KTI (Timur)">KTI — Kawasan Timur (17)</option>
        </select>
      </div>
      <div class="filter-box">
        <label>Kuadran Analisis</label>
        <select id="selKuadran"><option value="ALL">Semua Kuadran</option></select>
      </div>
    </div>
    <div id="p2Filters" style="display:none;">
      <div class="filter-box" style="min-width:250px;">
        <label>Profil Baseline Simulasi</label>
        <select id="selBaseProv"><option value="NATIONAL">Nasional — Rerata 32 Provinsi (2023)</option></select>
      </div>
    </div>
    <div class="nav-tabs">
      <button class="nav-btn active" id="btnP1" onclick="switchPage(1)">Kesenjangan &amp; Infrastruktur</button>
      <button class="nav-btn" id="btnP2" onclick="switchPage(2)">Simulasi What-If ML</button>
    </div>
  </div>
</div>

<!-- PAGE 1 -->
<div id="page1" class="page active">
  <div class="kpi-grid-6" id="p1Kpis"></div>
  <div class="row-3">
    <div class="panel">
      <div class="panel-hdr">
        <h2>Peta Sebaran Indeks Pendidikan Provinsi (2023)</h2>
      </div>
      <div class="panel-body"><div class="svg-wrap" id="mapWrap"></div></div>
    </div>
    <div class="panel">
      <div class="panel-hdr">
        <h2>Analisis Kuadran: Infrastruktur vs Indeks Pendidikan</h2>
      </div>
      <div class="panel-body"><div class="svg-wrap" id="quadWrap"></div></div>
    </div>
    <div class="panel">
      <div class="panel-hdr">
        <h2>Peringkat Indeks Pendidikan Provinsi (2023)</h2>
      </div>
      <div class="panel-body"><div id="rankWrap" style="overflow-y:auto; max-height:295px; padding-right:4px;"></div></div>
    </div>
  </div>
  <div class="row-3">
    <div class="panel">
      <div class="panel-hdr">
        <h2>Kesenjangan Sarana &amp; Prasarana per Wilayah</h2>
      </div>
      <div class="panel-body"><div id="regWrap"></div></div>
    </div>
    <div class="panel">
      <div class="panel-hdr">
        <h2>Audit Hubungan Infrastruktur (Korelasi ≠ Kausalitas)</h2>
      </div>
      <div class="panel-body"><div class="svg-wrap" id="corrWrap"></div></div>
    </div>
    <div class="panel">
      <div class="panel-hdr"><h2>Ringkasan Insight Utama (Dinamis Mengikuti Filter)</h2></div>
      <div class="insight-body" id="p1Insights"></div>
    </div>
  </div>
</div>

<!-- PAGE 2 -->
<div id="page2" class="page">
  <div class="p2-layout">
    <div class="panel ctrl-panel">
      <div class="ctrl-hdr">KONTROL PARAMETER SIMULASI WHAT-IF</div>
      <div class="ctrl-body">
        <div class="preset-row">
          <button class="preset-btn" onclick="applyPreset('base')">Reset Baseline</button>
          <button class="preset-btn" onclick="applyPreset('infra_p75')">Paket Infra P75</button>
          <button class="preset-btn" onclick="applyPreset('full_p75')">Paket Terpadu P75</button>
          <button class="preset-btn" onclick="applyPreset('papua_catchup')">Studi Kasus Papua</button>
        </div>
        <div id="slidersWrap"></div>
      </div>
    </div>
    <div>
      <div class="kpi-grid-4" id="p2Kpis"></div>
      <div class="row-2">
        <div class="panel">
          <div class="panel-hdr">
            <h2>Perbandingan Dampak Skenario Peningkatan (+Δ Poin)</h2>
          </div>
          <div class="panel-body"><div class="svg-wrap" id="scenWrap" style="height:285px;"></div></div>
        </div>
        <div class="panel">
          <div class="panel-hdr">
            <h2>Sensitivitas Fitur Model Ridge &amp; Efek Langkah Realistis</h2>
          </div>
          <div class="panel-body"><div class="svg-wrap" id="fiWrap" style="height:285px;"></div></div>
        </div>
      </div>
      <div class="row-2">
        <div class="panel">
          <div class="panel-hdr">
            <h2>Matriks Prioritas Evaluasi &amp; Audit Validasi Model ML</h2>
          </div>
          <div class="panel-body"><table class="prio" id="prioTable"></table></div>
        </div>
        <div class="panel">
          <div class="panel-hdr"><h2>Insight Simulasi Dinamis, Prioritas &amp; Batasan Metodologis</h2></div>
          <div class="insight-body" id="p2Insights"></div>
        </div>
      </div>
    </div>
  </div>
</div>

<div class="tooltip" id="tip"></div>

<script>
const DATA = {payload_json};
const EDU = DATA.edu;
const CORR = DATA.corr;
const FI = DATA.fi;
const SCEN = DATA.scen;
const META = DATA.meta;
const EQ = META.formula_linear_exact;
const NAT_AVG_EDU = EDU.reduce((a,r)=>a+r.indeks_pendidikan,0)/EDU.length;
const NAT_AVG_INF = EDU.reduce((a,r)=>a+r.indeks_infrastruktur_komposit,0)/EDU.length;

const COLORS = {{
  yellow:'#F7BF0C', amber:'#F39E12', orange:'#ED7B16', deepOrange:'#EB6B1B', vermilion:'#C0321B', deepRed:'#94140C'
}};

const SLIDER_DEF = [
  {{ key:'persentase_ketersediaan_air_bersih', label:'1. Akses Air Bersih Sekolah (%)', sub:'Prioritas Infra #1 (β=+1.46 | VIF=3.00)', min:65.5, max:98.0, step:0.5, unit:'%', p10:78.9, p90:93.8, color:'#ED7B16' }},
  {{ key:'rasio_siswa_per_ruang_kelas_sma', label:'2. Rasio Siswa per Ruang Kelas', sub:'Prioritas Infra #2 (β=-1.00 | Lebih rendah lebih baik)', min:20.6, max:32.2, step:0.2, unit:' siswa', p10:24.2, p90:29.7, color:'#EB6B1B' }},
  {{ key:'persentase_ruang_kelas_sma_baik', label:'3. Ruang Kelas Kondisi Baik (%)', sub:'Prioritas Infra #3 (β=+0.36 | VIF=1.94)', min:43.0, max:92.0, step:0.5, unit:'%', p10:52.2, p90:78.6, color:'#F39E12' }},
  {{ key:'persentase_peserta_didik_5_24_mengakses_internet', label:'4. Akses Internet Siswa (%)', sub:'Prioritas Infra #4 (β=+0.18 | VIF=3.59)', min:33.0, max:92.5, step:0.5, unit:'%', p10:55.5, p90:83.7, color:'#F7BF0C' }},
  {{ key:'aps_usia_16_18_persen', label:'5. Partisipasi APS Usia 16-18 (%)', sub:'Non-Fisik / Dekat HLS (β=+2.19 | VIF=1.14)', min:64.0, max:91.5, step:0.5, unit:'%', p10:69.3, p90:83.2, color:'#94140C' }},
];

let simBase = {{ ...META.baseline_profile_2023 }};
let simCur = {{ ...META.baseline_profile_2023 }};
let simBaseName = 'Nasional — Rerata 32 Provinsi (2023)';

const tip = document.getElementById('tip');
function showTip(e, html) {{
  tip.innerHTML = html; tip.style.display = 'block';
  tip.style.left = Math.min(window.innerWidth - 295, e.clientX + 14) + 'px';
  tip.style.top = Math.min(window.innerHeight - 140, e.clientY + 14) + 'px';
}}
function hideTip() {{ tip.style.display = 'none'; }}

function switchPage(n) {{
  document.getElementById('page1').classList.toggle('active', n===1);
  document.getElementById('page2').classList.toggle('active', n===2);
  document.getElementById('btnP1').classList.toggle('active', n===1);
  document.getElementById('btnP2').classList.toggle('active', n===2);
  document.getElementById('p1Filters').style.display = n===1 ? 'flex' : 'none';
  document.getElementById('p2Filters').style.display = n===2 ? 'flex' : 'none';
  document.getElementById('hdrTitle').textContent = n===1
    ? 'KESENJANGAN PENDIDIKAN & INFRASTRUKTUR INDONESIA'
    : 'SIMULASI WHAT-IF & PRIORITAS PENINGKATAN INFRASTRUKTUR';
  document.getElementById('hdrSub').textContent = n===1
    ? 'Potret Nasional & 32 Provinsi • Audit BPS Statistik Pendidikan 2023 • Analisis Deskriptif & Korelasional (Non-Kausal)'
    : 'Model Ridge Regression (α=8.0 | LOOCV R²=0.601 | Spatial CV R²=0.620 | MAE=2.12) • Simulasi Prediktif Non-Kausal';
}}

function eduColor(val) {{
  const t = Math.max(0, Math.min(1, (val - 54.8) / (76.3 - 54.8)));
  const stops = [[148,20,12],[192,50,27],[237,123,22],[243,158,18],[247,191,12]];
  const idx = t * (stops.length - 1);
  const i0 = Math.floor(idx), i1 = Math.min(stops.length - 1, i0 + 1), f = idx - i0;
  const rgb = stops[i0].map((c,k)=>Math.round(c + f*(stops[i1][k]-c)));
  return `rgb(${{rgb[0]}},${{rgb[1]}},${{rgb[2]}})`;
}}

function quadColor(q) {{
  if (q.startsWith('Q1')) return '#F39E12';
  if (q.startsWith('Q2')) return '#ED7B16';
  if (q.startsWith('Q3')) return '#8C8275';
  return '#94140C';
}}

function initFilters() {{
  const wSel = document.getElementById('selWilayah');
  [...new Set(EDU.map(d=>d.wilayah))].sort().forEach(w => wSel.innerHTML += `<option value="${{w}}">${{w}}</option>`);
  const qSel = document.getElementById('selKuadran');
  [...new Set(EDU.map(d=>d.kuadran_pendidikan))].sort().forEach(q => qSel.innerHTML += `<option value="${{q}}">${{q}}</option>`);
  const bSel = document.getElementById('selBaseProv');
  [...EDU].sort((a,b)=>a.provinsi.localeCompare(b.provinsi)).forEach(d => bSel.innerHTML += `<option value="${{d.provinsi}}">${{d.provinsi}} (Indeks ${{d.indeks_pendidikan.toFixed(2)}})</option>`);

  ['selWilayah','selKawasan','selKuadran'].forEach(id => document.getElementById(id).addEventListener('change', renderPage1));
  bSel.addEventListener('change', () => {{
    const v = bSel.value;
    if (v === 'NATIONAL') {{
      simBase = {{ ...META.baseline_profile_2023 }};
      simBaseName = 'Nasional — Rerata 32 Provinsi (2023)';
    }} else {{
      const row = EDU.find(d=>d.provinsi===v);
      simBase = {{}};
      SLIDER_DEF.forEach(s => simBase[s.key] = row[s.key]);
      simBaseName = `${{row.provinsi}} (Aktual: ${{row.indeks_pendidikan.toFixed(2)}})`;
    }}
    simCur = {{ ...simBase }};
    buildSliders();
    updateSimulation();
  }});
}}

function renderPage1() {{
  const fw = document.getElementById('selWilayah').value;
  const fk = document.getElementById('selKawasan').value;
  const fq = document.getElementById('selKuadran').value;
  const rows = EDU.filter(d => (fw==='ALL'||d.wilayah===fw) && (fk==='ALL'||d.kawasan===fk) && (fq==='ALL'||d.kuadran_pendidikan===fq));
  const n = rows.length || 1;
  const avg = fn => rows.reduce((a,r)=>a+fn(r),0)/n;
  const avgEdu = avg(r=>r.indeks_pendidikan);
  const sorted = [...rows].sort((a,b)=>b.indeks_pendidikan - a.indeks_pendidikan);
  const top = sorted[0], bot = sorted[sorted.length-1];
  const gap = top && bot ? (top.indeks_pendidikan - bot.indeks_pendidikan) : 0;
  const std = Math.sqrt(rows.reduce((a,r)=>a+Math.pow(r.indeks_pendidikan-avgEdu,2),0)/n);
  const below = rows.filter(r=>r.indeks_pendidikan < NAT_AVG_EDU).length;
  const q4n = rows.filter(r=>r.kuadran_pendidikan.startsWith('Q4')).length;

  document.getElementById('p1Kpis').innerHTML = [
    ['Indeks Pendidikan (Poin)', avgEdu.toFixed(2), `Resmi BPS: 65.76 | Gap: ${{gap.toFixed(2)}} poin`, '#C2510A', ''],
    ['Tertinggi vs Terendah', top ? `${{top.indeks_pendidikan.toFixed(2)}} vs ${{bot.indeks_pendidikan.toFixed(2)}}` : '-', top ? `${{top.provinsi}} vs ${{bot.provinsi}}` : '', '#242424', ''],
    ['Provinsi Di Bawah Rerata', `${{below}} / ${{rows.length}}`, `Std Dev: ${{std.toFixed(2)}} | ${{q4n}} Provinsi Kritis Q4`, '#94140C', 'alert'],
    ['Penyelesaian SMA (%)', `${{avg(r=>r.tingkat_penyelesaian_sma).toFixed(2)}}%`, `RLS 25+: ${{avg(r=>r.rls_metode_baru).toFixed(2)}} thn | HLS: ${{avg(r=>r.hls_metode_baru).toFixed(2)}} thn`, '#242424', ''],
    ['Ruang Kelas SMA Baik', `${{avg(r=>r.persentase_ruang_kelas_sma_baik).toFixed(2)}}%`, `Air Bersih: ${{avg(r=>r.persentase_ketersediaan_air_bersih).toFixed(1)}}% | Toilet: ${{avg(r=>r.persentase_ketersediaan_toilet).toFixed(1)}}%`, '#242424', ''],
    ['Akses Internet Siswa', `${{avg(r=>r.persentase_peserta_didik_5_24_mengakses_internet).toFixed(2)}}%`, `KBI-KTI: +10.3 pp* | Infra Komposit: ${{avg(r=>r.indeks_infrastruktur_komposit).toFixed(1)}}%`, '#242424', ''],
  ].map(([l,v,s,vc,cls])=>`<div class="kpi-card ${{cls}}"><div class="kpi-top"><div class="kpi-label">${{l}}</div><div class="kpi-val" style="color:${{vc}}">${{v}}</div></div><div class="kpi-sub">${{s}}</div></div>`).join('');

  // Map SVG
  const mapW = 580, mapH = 290;
  const projX = lon => ((lon - 94) / (142 - 94)) * (mapW - 30) + 15;
  const projY = lat => ((6.8 - lat) / (6.8 - (-11.5))) * (mapH - 42) + 12;
  const bubbles = rows.map(r => {{
    const cx = projX(r.longitude), cy = projY(r.latitude), rad = 4.5 + r.tingkat_penyelesaian_sma * 0.11;
    const tipHtml = `<b>${{r.provinsi}}</b> (${{r.wilayah}})<br>Indeks Pendidikan: <b>${{r.indeks_pendidikan.toFixed(2)}}</b> (#${{r.peringkat_indeks}})<br>Penyelesaian SMA: ${{r.tingkat_penyelesaian_sma.toFixed(1)}}%<br>Infra Komposit: ${{r.indeks_infrastruktur_komposit.toFixed(1)}}%<br>Air Bersih: ${{r.persentase_ketersediaan_air_bersih.toFixed(1)}}% | Internet: ${{r.persentase_peserta_didik_5_24_mengakses_internet.toFixed(1)}}%<br><i>${{r.kuadran_pendidikan}}</i>`;
    return `<circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="${{rad.toFixed(1)}}" fill="${{eduColor(r.indeks_pendidikan)}}" stroke="#242424" stroke-width="1" opacity="0.92" style="cursor:pointer" onmousemove='showTip(event, ${{JSON.stringify(tipHtml)}})' onmouseout="hideTip()"/>`;
  }}).join('');
  document.getElementById('mapWrap').innerHTML = `<svg viewBox="0 0 ${{mapW}} ${{mapH}}" style="width:100%;height:100%;background:#FCF7E8;border-radius:7px;border:1px solid #EFE8D5">
    <defs><linearGradient id="gWarm"><stop offset="0%" stop-color="#94140C"/><stop offset="35%" stop-color="#C0321B"/><stop offset="65%" stop-color="#ED7B16"/><stop offset="100%" stop-color="#F7BF0C"/></linearGradient></defs>
    ${{bubbles}}
    <rect x="70" y="${{mapH-22}}" width="${{mapW-140}}" height="8" rx="4" fill="url(#gWarm)"/>
    <text x="64" y="${{mapH-15}}" font-size="9" text-anchor="end" fill="#5C5549">54.8</text>
    <text x="${{mapW-64}}" y="${{mapH-15}}" font-size="9" fill="#5C5549">76.3</text>
    <text x="${{mapW/2}}" y="${{mapH-5}}" font-size="9" text-anchor="middle" fill="#5C5549">Skala Indeks Pendidikan (Poin) — Arahkan kursor ke provinsi</text>
  </svg>`;

  // Quadrant SVG
  const qW = 540, qH = 290, pxL = 44, pxR = 16, pyT = 16, pyB = 34;
  const qx = v => pxL + ((v - 49) / (95 - 49)) * (qW - pxL - pxR);
  const qy = v => pyT + ((79 - v) / (79 - 53)) * (qH - pyT - pyB);
  const mx = qx(NAT_AVG_INF), my = qy(NAT_AVG_EDU);
  const qDots = rows.map(r => {{
    const cx = qx(r.indeks_infrastruktur_komposit), cy = qy(r.indeks_pendidikan);
    const tipHtml = `<b>${{r.provinsi}}</b><br>${{r.kuadran_pendidikan}}<br>Infra Komposit: <b>${{r.indeks_infrastruktur_komposit.toFixed(1)}}%</b><br>Indeks Pendidikan: <b>${{r.indeks_pendidikan.toFixed(2)}}</b><br>Air Bersih: ${{r.persentase_ketersediaan_air_bersih.toFixed(1)}}% | Ruang Baik: ${{r.persentase_ruang_kelas_sma_baik.toFixed(1)}}%`;
    return `<circle cx="${{cx.toFixed(1)}}" cy="${{cy.toFixed(1)}}" r="6.2" fill="${{quadColor(r.kuadran_pendidikan)}}" stroke="#242424" stroke-width="0.9" opacity="0.92" style="cursor:pointer" onmousemove='showTip(event, ${{JSON.stringify(tipHtml)}})' onmouseout="hideTip()"/>`;
  }}).join('');
  document.getElementById('quadWrap').innerHTML = `<svg viewBox="0 0 ${{qW}} ${{qH}}" style="width:100%;height:100%">
    <rect x="${{pxL}}" y="${{my}}" width="${{mx-pxL}}" height="${{qH-pyB-my}}" fill="#FFF2EE"/>
    <line x1="${{pxL}}" y1="${{qH-pyB}}" x2="${{qW-pxR}}" y2="${{qH-pyB}}" stroke="#D8CCB0"/>
    <line x1="${{pxL}}" y1="${{pyT}}" x2="${{pxL}}" y2="${{qH-pyB}}" stroke="#D8CCB0"/>
    <line x1="${{mx}}" y1="${{pyT}}" x2="${{mx}}" y2="${{qH-pyB}}" stroke="#C0321B" stroke-dasharray="4 3"/>
    <line x1="${{pxL}}" y1="${{my}}" x2="${{qW-pxR}}" y2="${{my}}" stroke="#C0321B" stroke-dasharray="4 3"/>
    <text x="${{pxL+6}}" y="${{qH-pyB-6}}" font-size="9" font-weight="700" fill="#94140C">Q4: PRIORITAS KRITIS</text>
    <text x="${{mx+6}}" y="${{pyT+11}}" font-size="9" font-weight="700" fill="#B87600">Q1: MAJU</text>
    <text x="${{pxL+6}}" y="${{pyT+11}}" font-size="9" font-weight="700" fill="#ED7B16">Q2: RESILIEN</text>
    <text x="${{mx+6}}" y="${{qH-pyB-6}}" font-size="9" font-weight="700" fill="#6B6257">Q3: PARADOKS</text>
    ${{qDots}}
    <text x="${{(pxL+qW-pxR)/2}}" y="${{qH-8}}" font-size="10" text-anchor="middle" font-weight="600" fill="#5C5549">Indeks Infrastruktur Komposit (%)</text>
    <text x="13" y="${{(pyT+qH-pyB)/2}}" font-size="10" text-anchor="middle" font-weight="600" fill="#5C5549" transform="rotate(-90 13 ${{(pyT+qH-pyB)/2}})">Indeks Pendidikan</text>
  </svg>`;

  // Ranking list
  document.getElementById('rankWrap').innerHTML = sorted.map(r => {{
    const pctW = Math.max(5, ((r.indeks_pendidikan - 48) / (78 - 48)) * 100);
    return `<div class="bar-row"><div class="bar-lbl" title="${{r.provinsi}}">#${{r.peringkat_indeks}} ${{r.provinsi}}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${{pctW.toFixed(1)}}%;background:${{eduColor(r.indeks_pendidikan)}}"></div></div>
      <div class="bar-num">${{r.indeks_pendidikan.toFixed(2)}}</div></div>`;
  }}).join('');

  // Regional Infra Warm Data-Bar Matrix Table (Option A upgrade!)
  const regions = ['Jawa','Sumatera','Kalimantan','Sulawesi','Bali & Nusa Tenggara','Maluku & Papua'];
  const rCols = ['persentase_ketersediaan_air_bersih','persentase_ketersediaan_toilet','persentase_peserta_didik_5_24_mengakses_internet','persentase_ruang_kelas_sma_baik'];
  let regHtml = `<table class="prio"><thead><tr><th>Wilayah</th><th>Air Bersih</th><th>Toilet</th><th>Internet</th><th>Ruang Baik</th></tr></thead><tbody>`;
  regions.forEach(reg => {{
    const sub = rows.filter(d=>d.wilayah===reg);
    const shortR = reg.replace('Bali & Nusa Tenggara','Bali & Nusra');
    if (!sub.length) {{ regHtml += `<tr><td><b>${{shortR}}</b></td><td colspan="4" style="color:#A69E92">(terfilter)</td></tr>`; return; }}
    regHtml += `<tr><td style="font-weight:700;color:${{reg==='Maluku & Papua'?'#94140C':'#242424'}}">${{shortR}}</td>`;
    rCols.forEach(col => {{
      const v = sub.reduce((a,r)=>a+r[col],0)/sub.length;
      const bcol = v>=85?'#F7BF0C':(v>=72?'#F39E12':(v>=60?'#ED7B16':'#94140C'));
      regHtml += `<td><b style="color:${{v<60?'#94140C':'#242424'}}">${{v.toFixed(1)}}%</b><div class="dbar-track"><div class="dbar-fill" style="width:${{v.toFixed(1)}}%;background:${{bcol}}"></div></div></td>`;
    }});
    regHtml += `</tr>`;
  }});
  regHtml += `</tbody></table>`;
  document.getElementById('regWrap').innerHTML = regHtml;

  // Connected Dumbbell Correlation Audit SVG (Option A Papua Outlier Spotlight!)
  const cRows = CORR.filter(c => c.kolom !== 'apm_sma' && c.kategori !== 'Capaian Pendidikan' && c.kolom !== 'indeks_infrastruktur_komposit')
                    .sort((a,b)=>b.pearson_r_edu - a.pearson_r_edu);
  let cSvg = `<svg viewBox="0 0 550 295" style="width:100%;height:100%">`;
  [['#ED7B16','● r Edu (n=32)'],['#94140C','○ Tanpa Papua (n=31)'],['#B45309','◆ r Penyelesaian SMA']].forEach(([clr,lbl],i)=>{{
    cSvg += `<text x="${{155+i*128}}" y="13" font-size="9.5" font-weight="700" fill="${{clr}}">${{lbl}}</text>`;
  }});
  const cx0 = 265, cScale = 250;
  cSvg += `<line x1="${{cx0}}" y1="22" x2="${{cx0}}" y2="282" stroke="#78716C" stroke-dasharray="3 2" stroke-width="0.9"/>`;
  cRows.forEach((c, idx) => {{
    const y0 = 36 + idx * 32;
    const nm = c.indikator.replace(' (%)','').replace('Peserta Didik','Siswa').replace('Kondisi ','').replace('Sekolah','');
    const x32 = cx0 + c.pearson_r_edu * cScale, x31 = cx0 + c.pearson_r_tanpa_papua * cScale, xSma = cx0 + c.pearson_r_sma_completion * cScale;
    const isNet = c.indikator.includes('Internet');
    cSvg += `<text x="150" y="${{y0+3}}" font-size="9.5" font-weight="600" text-anchor="end" fill="#242424">${{nm}}</text>`;
    cSvg += `<line x1="${{x31.toFixed(1)}}" y1="${{y0}}" x2="${{x32.toFixed(1)}}" y2="${{y0}}" stroke="${{isNet?'#94140C':'#DEC8AC'}}" stroke-width="${{isNet?3.2:2.2}}"/>`;
    cSvg += `<polygon points="${{xSma.toFixed(1)}},${{y0-5}} ${{(xSma+5).toFixed(1)}},${{y0}} ${{xSma.toFixed(1)}},${{y0+5}} ${{(xSma-5).toFixed(1)}},${{y0}}" fill="#F7BF0C" stroke="#78350F" stroke-width="0.9"/>`;
    cSvg += `<circle cx="${{x31.toFixed(1)}}" cy="${{y0}}" r="4.8" fill="#FFFFFF" stroke="#94140C" stroke-width="1.8"/>`;
    cSvg += `<circle cx="${{x32.toFixed(1)}}" cy="${{y0}}" r="5.4" fill="#ED7B16" stroke="#FFFFFF" stroke-width="0.9"/>`;
    const tx = c.pearson_r_edu >= 0 ? Math.max(x32, xSma) + 9 : Math.min(x32, x31) - 9;
    cSvg += `<text x="${{tx.toFixed(1)}}" y="${{y0+3.5}}" font-size="8.6" font-weight="700" text-anchor="${{c.pearson_r_edu>=0?'start':'end'}}" fill="#242424">${{c.pearson_r_edu>=0?'+':''}}${{c.pearson_r_edu.toFixed(2)}}</text>`;
  }});
  cSvg += `</svg>`;
  document.getElementById('corrWrap').innerHTML = cSvg;

  // Dynamic Page 1 Insights
  const scope = (fw!=='ALL'?fw:'') + (fk!=='ALL'?(fw!=='ALL'?' • ':'')+fk:'') + (fq!=='ALL'?' • '+fq.split(':')[0]:'') || 'Nasional (32 Provinsi)';
  document.getElementById('p1Insights').innerHTML = `
    <div class="ins-card yellow"><h3>TEMUAN — ${{scope}}</h3>
      <p>Rerata Indeks Pendidikan tercatat <b>${{avgEdu.toFixed(2)}} poin</b> dengan gap <b>${{gap.toFixed(2)}} poin</b> (${{top?top.provinsi:'-'}} vs ${{bot?bot.provinsi:'-'}}). Sebanyak <b>${{below}} dari ${{rows.length}} provinsi</b> masih di bawah rerata nasional (66.71). Cakupan air bersih rata-rata ${{avg(r=>r.persentase_ketersediaan_air_bersih).toFixed(1)}}%, ruang kelas baik ${{avg(r=>r.persentase_ruang_kelas_sma_baik).toFixed(1)}}%, dan internet siswa ${{avg(r=>r.persentase_peserta_didik_5_24_mengakses_internet).toFixed(1)}}%.</p></div>
    <div class="ins-card orange"><h3>INTERPRETASI — OUTLIER PAPUA &amp; KESENJANGAN KBI–KTI</h3>
      <p>KBI unggul signifikan atas KTI pada seluruh fasilitas fisik &amp; digital (toilet +11.0 pp, internet +10.3 pp, ruang baik +9.8 pp, air bersih +7.2 pp; p &lt; 0.02). Akses air bersih memiliki korelasi infrastruktur terkuat (r=0.491 vs Indeks; r=0.683 vs Penyelesaian SMA), sedangkan korelasi internet (r=0.372) turun drastis menjadi r=0.103 bila Papua dikeluarkan.</p></div>
    <div class="ins-card red"><h3>REKOMENDASI — PRIORITAS BERBASIS KUADRAN</h3>
      <p>Fokuskan evaluasi terpadu pada <b>${{q4n}} provinsi Q4 Prioritas Kritis</b> dalam cakupan aktif (nasional: Papua, Kalbar, NTT, Sulbar, Papua Barat, Kalteng, NTB). Untuk Q2 Resilien (Maluku, Aceh, Sultra), percepat rehabilitasi sanitasi &amp; ruang kelas; untuk Q3 Paradoks (Jateng, Gorontalo, Jatim), tangani hambatan non-fisik transisi SMP–SMA.</p></div>`;
}}

function predictRidge(vals) {{
  let y = EQ.intercept;
  for (const [k, c] of Object.entries(EQ.coefficients_raw_unit)) y += c * vals[k];
  return Math.max(0, Math.min(100, y));
}}

function buildSliders() {{
  document.getElementById('slidersWrap').innerHTML = SLIDER_DEF.map(s => `
    <div class="sl-card" style="border-left-color:${{s.color}};margin-bottom:14px;">
      <div class="sl-top"><span class="sl-title">${{s.label}}</span><span class="sl-val" id="val_${{s.key}}">${{simCur[s.key].toFixed(1)}}${{s.unit}}</span></div>
      <input type="range" id="sl_${{s.key}}" min="${{s.min}}" max="${{s.max}}" step="${{s.step}}" value="${{simCur[s.key].toFixed(1)}}" oninput="onSlide('${{s.key}}', this.value)" />
      <div class="sl-bounds"><span>Min ${{s.min}}</span><span id="diff_${{s.key}}">Base ${{simBase[s.key].toFixed(1)}} (0.0)</span><span>Max ${{s.max}}</span></div>
    </div>`).join('');
}}

function onSlide(key, val) {{
  simCur[key] = parseFloat(val);
  updateSimulation();
}}

function applyPreset(kind) {{
  const rng = META.ranges_2023;
  if (kind === 'base') {{
    simCur = {{ ...simBase }};
  }} else if (kind === 'infra_p75') {{
    simCur = {{ ...simBase,
      persentase_ketersediaan_air_bersih: rng.persentase_ketersediaan_air_bersih.p75,
      rasio_siswa_per_ruang_kelas_sma: 26.14,
      persentase_ruang_kelas_sma_baik: rng.persentase_ruang_kelas_sma_baik.p75,
      persentase_peserta_didik_5_24_mengakses_internet: rng.persentase_peserta_didik_5_24_mengakses_internet.p75,
    }};
  }} else if (kind === 'full_p75') {{
    simCur = {{
      persentase_ketersediaan_air_bersih: rng.persentase_ketersediaan_air_bersih.p75,
      rasio_siswa_per_ruang_kelas_sma: 26.14,
      persentase_ruang_kelas_sma_baik: rng.persentase_ruang_kelas_sma_baik.p75,
      persentase_peserta_didik_5_24_mengakses_internet: rng.persentase_peserta_didik_5_24_mengakses_internet.p75,
      aps_usia_16_18_persen: rng.aps_usia_16_18_persen.p75,
    }};
  }} else if (kind === 'papua_catchup') {{
    document.getElementById('selBaseProv').value = 'Papua';
    const pap = EDU.find(d=>d.provinsi==='Papua');
    SLIDER_DEF.forEach(s => simBase[s.key] = pap[s.key]);
    simBaseName = `Papua (Aktual: ${{pap.indeks_pendidikan.toFixed(2)}})`;
    simCur = {{ ...META.baseline_profile_2023, aps_usia_16_18_persen: pap.aps_usia_16_18_persen }};
  }}
  buildSliders();
  updateSimulation();
}}

function updateSimulation() {{
  SLIDER_DEF.forEach(s => {{
    const dv = simCur[s.key] - simBase[s.key];
    document.getElementById('val_' + s.key).textContent = `${{simCur[s.key].toFixed(1)}}${{s.unit}}`;
    document.getElementById('diff_' + s.key).textContent = `Base ${{simBase[s.key].toFixed(1)}} (${{dv>=0?'+':''}}${{dv.toFixed(1)}})`;
  }});
  const bPred = predictRidge(simBase);
  const sPred = predictRidge(simCur);
  const delta = sPred - bPred;
  const pct = (delta / bPred) * 100;
  let dInf = 0;
  SLIDER_DEF.filter(s=>s.key!=='aps_usia_16_18_persen').forEach(s => dInf += EQ.coefficients_raw_unit[s.key] * (simCur[s.key] - simBase[s.key]));
  const dAps = EQ.coefficients_raw_unit.aps_usia_16_18_persen * (simCur.aps_usia_16_18_persen - simBase.aps_usia_16_18_persen);

  const sgn = v => (v>=0?'+':'') + v.toFixed(2);
  document.getElementById('p2Kpis').innerHTML = [
    ['Indeks Baseline (Model 2023)', bPred.toFixed(2), `Profil: ${{simBaseName}}`, '#242424', ''],
    ['Prediksi Indeks Simulasi', sPred.toFixed(2), 'Ridge α=8.0 | LOOCV R²=0.601 | MAE ±2.12', '#FFFFFF', 'hero'],
    ['Perubahan Prediksi (Δ Poin)', `${{sgn(delta)}} poin`, `Infra Murni: ${{sgn(dInf)}} | Partisipasi APS: ${{sgn(dAps)}}`, delta>=0?'#C2510A':'#94140C', ''],
    ['Perubahan Persentase (%)', `${{delta>=0?'+':''}}${{pct.toFixed(2)}}%`, 'LOOCV R²=0.601 | Estimasi Korelasional (Non-Kausal)', '#2E150B', ''],
  ].map(([l,v,s,vc,cls])=>`<div class="kpi-card ${{cls}}"><div class="kpi-top"><div class="kpi-label">${{l}}</div><div class="kpi-val" style="color:${{vc}}">${{v}}</div></div><div class="kpi-sub">${{s}}</div></div>`).join('');

  document.getElementById('p2Insights').innerHTML = `
    <div class="ins-card yellow"><h3>SKENARIO AKTIF &amp; PREDIKSI (${{simBaseName}})</h3>
      <p>Model memprediksi Indeks Pendidikan berubah dari <b>${{bPred.toFixed(2)}}</b> menjadi <b>${{sPred.toFixed(2)}}</b> (<b>${{sgn(delta)}} poin / ${{delta>=0?'+':''}}${{pct.toFixed(2)}}%</b>). Kontribusi murni 4 indikator infrastruktur adalah <b>${{sgn(dInf)}} poin</b>, sedangkan faktor partisipasi APS 16–18 menyumbang <b>${{sgn(dAps)}} poin</b>.</p></div>
    <div class="ins-card orange"><h3>PRIORITAS EVALUASI SEKTOR INFRASTRUKTUR</h3>
      <p>Pada kelompok infrastruktur murni, <b>Akses Air Bersih (+1.46 poin per +1 SD)</b> dan pengurangan <b>Kepadatan Kelas (+1.00 poin per -1 SD)</b> memiliki sensitivitas prediksi tertinggi, melampaui Ruang Kelas Baik (+0.36) dan Internet (+0.18). Skenario akselerasi infrastruktur Papua menuju rerata nasional memproyeksikan +6.20 poin.</p></div>
    <div class="ins-card red"><h3>BATASAN METODOLOGIS (WAJIB DIPERHATIKAN)</h3>
      <p>1) Hasil adalah simulasi prediktif korelasional (n=32 provinsi, LOOCV MAE ±2.12), BUKAN bukti efek kausal. 2) APS 16–18 dekat secara definisi dengan HLS sehingga dipisahkan dari infrastruktur murni. 3) 50% Indeks Pendidikan adalah RLS penduduk 25+ yang bersifat historis.</p></div>`;
}}

function renderPage2StaticCharts() {{
  // Impact Comparison Stacked Horizontal Bar
  const sortedSc = [...SCEN].sort((a,b)=>b.perubahan_poin - a.perubahan_poin);
  let sSvg = `<svg viewBox="0 0 640 285" style="width:100%;height:100%">`;
  sSvg += `<rect x="220" y="4" width="11" height="10" rx="2" fill="#ED7B16"/><text x="235" y="13" font-size="10" fill="#242424">Infrastruktur Murni (+Poin)</text>`;
  sSvg += `<rect x="390" y="4" width="11" height="10" rx="2" fill="#94140C"/><text x="405" y="13" font-size="10" fill="#242424">Partisipasi APS 16-18 (+Poin)</text>`;
  sortedSc.forEach((r, i) => {{
    const y = 26 + i * 28;
    const lbl = r.skenario.replace(/^\\d+\\.\\s*/, '').replace('Rata-Rata Nasional', 'Rerata Nas.');
    const wInf = (r.kontribusi_infrastruktur / 12.2) * 365;
    const wAps = (r.kontribusi_partisipasi_aps / 12.2) * 365;
    sSvg += `<text x="222" y="${{y+13}}" font-size="9.8" font-weight="600" text-anchor="end" fill="#242424">${{lbl}}</text>`;
    sSvg += `<rect x="230" y="${{y+2}}" width="${{wInf.toFixed(1)}}" height="16" rx="2" fill="#ED7B16"/>`;
    sSvg += `<rect x="${{(230+wInf).toFixed(1)}}" y="${{y+2}}" width="${{wAps.toFixed(1)}}" height="16" rx="2" fill="#94140C"/>`;
    sSvg += `<text x="${{(235+wInf+wAps).toFixed(1)}}" y="${{y+14}}" font-size="10" font-weight="700" fill="#242424">+${{r.perubahan_poin.toFixed(2)}}</text>`;
  }});
  sSvg += `</svg>`;
  document.getElementById('scenWrap').innerHTML = sSvg;

  // Feature Sensitivity Bar
  const sortedFi = [...FI].sort((a,b)=>b.efek_1sd_positif - a.efek_1sd_positif);
  let fSvg = `<svg viewBox="0 0 600 285" style="width:100%;height:100%">`;
  fSvg += `<rect x="165" y="4" width="11" height="10" rx="2" fill="#ED7B16"/><text x="180" y="13" font-size="10" fill="#242424">Efek +1 SD Favorable</text>`;
  fSvg += `<rect x="330" y="4" width="11" height="10" rx="2" fill="#F7BF0C"/><text x="345" y="13" font-size="10" fill="#242424">Efek Langkah Kebijakan</text>`;
  sortedFi.forEach((r, i) => {{
    const y = 30 + i * 48;
    const lbl = r.indikator.replace('Akses Air Bersih Sekolah (%)','Air Bersih Sekolah').replace('Rasio Siswa per Ruang Kelas','Kepadatan Kelas (-)').replace('Ruang Kelas Kondisi Baik (%)','Ruang Kelas Baik').replace('Akses Internet Peserta Didik (%)','Akses Internet Siswa').replace('APS Usia 16-18 Tahun (%)','APS 16-18* (Non-Fisik)');
    const clr = r.kategori.includes('Partisipasi') ? '#94140C' : '#ED7B16';
    const w1 = (r.efek_1sd_positif / 3.1) * 370;
    const w2 = (r.efek_langkah_realistis / 3.1) * 370;
    fSvg += `<text x="155" y="${{y+20}}" font-size="10.5" font-weight="600" text-anchor="end" fill="#242424">${{lbl}}</text>`;
    fSvg += `<rect x="165" y="${{y+2}}" width="${{w1.toFixed(1)}}" height="15" rx="2" fill="${{clr}}"/><text x="${{(170+w1).toFixed(1)}}" y="${{y+13}}" font-size="9.5" font-weight="700" fill="#242424">+${{r.efek_1sd_positif.toFixed(2)}} (Perm ${{r.perm_importance_r2.toFixed(2)}})</text>`;
    fSvg += `<rect x="165" y="${{y+20}}" width="${{w2.toFixed(1)}}" height="14" rx="2" fill="#F7BF0C"/><text x="${{(170+w2).toFixed(1)}}" y="${{y+31}}" font-size="9.2" fill="#5C5549">+${{r.efek_langkah_realistis.toFixed(2)}} (${{r.skenario_langkah}})</text>`;
  }});
  fSvg += `</svg>`;
  document.getElementById('fiWrap').innerHTML = fSvg;

  // Priority Matrix Table
  document.getElementById('prioTable').innerHTML = `<thead><tr><th>#</th><th>Indikator Evaluasi</th><th>Kategori</th><th>Target Uji</th><th>Δ Poin</th><th>Perm R²</th><th>VIF</th></tr></thead><tbody>` +
    sortedFi.map((r,i)=>`<tr><td><b>${{i+1}}</b></td><td>${{r.indikator}}</td><td>${{r.kategori}}</td><td>${{r.skenario_langkah}}</td><td style="color:#94140C;font-weight:800;">+${{r.efek_langkah_realistis.toFixed(2)}}</td><td>${{r.perm_importance_r2.toFixed(3)}}</td><td>${{r.vif.toFixed(2)}}</td></tr>`).join('') + `</tbody>`;
}}

initFilters();
renderPage1();
buildSliders();
renderPage2StaticCharts();
updateSimulation();
</script>
</body>
</html>"""

    out_path = OUT_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Generated self-contained interactive dashboard: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
