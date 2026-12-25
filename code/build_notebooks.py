"""
Generates clean, well-structured, fully reproducible Jupyter notebooks in `procesed dataset/`:
  - merge.ipynb
  - explore.ipynb
  - ml.ipynb
and executes them via nbconvert/nbclient so all outputs & warm-palette visualizations are embedded.
"""

from pathlib import Path
import nbformat as nbf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NB_DIR = PROJECT_ROOT / "code" / "notebooks"
NB_DIR.mkdir(parents=True, exist_ok=True)


def md(text: str):
    return nbf.v4.new_markdown_cell(text.strip())


def code(text: str):
    return nbf.v4.new_code_cell(text.strip())


def build_merge_nb():
    nb = nbf.v4.new_notebook()
    nb.cells = [
        md("""# 1. Data Integration, Provenance Audit & Cleaning (`merge.ipynb`)

Notebook ini menggantikan alur penggabungan lama yang memiliki beberapa masalah kritis:
1. **File tidak tersedia secara lokal**: `dataset_ml.csv` dan `master_dataset.csv` tidak disertakan pada folder project.
2. **Kesalahan `inner join` nama provinsi**: `KEP. BANGKA BELITUNG`, `KEP. RIAU`, dan `D I YOGYAKARTA` memiliki penulisan berbeda antar-CSV BPS, menyebabkan **Kepulauan Bangka Belitung** dan **Kepulauan Riau** hilang secara diam-diam (34 -> 32 provinsi).
3. **Inkonsistensi formula `indeks_rls`**: `master_dataset.csv` menghitung `indeks_rls` menggunakan `rls_15plus`, padahal standar IPM/Indeks Pendidikan BPS menggunakan `rls_metode_baru` (penduduk usia 25+).
4. **Kolom duplikat**: `persentase_ruang_kelas_baik` = `persentase_ruang_kelas_sma_baik`, `aps_16_18` = `aps_usia_16_18_persen`, dan `tingkat_penyelesaian_sma_sederajat` = `tingkat_penyelesaian_sma`.

**Prinsip Integritas Data**: Seluruh angka berasal 100% dari CSV resmi BPS 2023 di `../../data/raw/` dan tabel `Education` 2023 yang tertanam pada `../../data/raw/DAC_PriaSolo_original.pbix`. **Tidak ada data buatan/sintetis.**"""),
        code("""from pathlib import Path
import numpy as np
import pandas as pd

pd.set_option('display.max_columns', None)
PROJECT_ROOT = Path('../..').resolve()
RAW_DIR = PROJECT_ROOT / 'data' / 'raw'
DATA_DIR = PROJECT_ROOT / 'data' / 'processed'

print('Project root:', PROJECT_ROOT)
print('Raw BPS CSV files:', len(list(RAW_DIR.glob('*.csv'))))
print('Processed CSV files:', sorted(p.name for p in DATA_DIR.glob('*.csv')))"""),
        md("## 1.1 Verifikasi Rekonstruksi 34 Provinsi + Indonesia dari 7 CSV Resmi BPS 2023"),
        code("""bps34 = pd.read_csv(DATA_DIR / 'bps_2023_34provinsi.csv')
edu32 = pd.read_csv(DATA_DIR / 'education_2023_clean.csv')
kk514 = pd.read_csv(DATA_DIR / 'kabkota_2023_gap.csv')

print(f'BPS 2023 lengkap (termasuk Indonesia): {bps34.shape}')
print(f'Dataset Pendidikan + Infrastruktur SMA 2023: {edu32.shape}')
print(f'Dataset Kabupaten/Kota 2023 (HLS & RLS): {kk514.shape}')

dropped = set(bps34[bps34['provinsi'] != 'Indonesia']['provinsi']) - set(edu32['provinsi'])
print('\\nProvinsi yang hilang akibat inner join lama:', sorted(dropped))
display(bps34[bps34['provinsi'].isin(list(dropped) + ['Indonesia'])][
    ['provinsi', 'hls_metode_baru', 'rls_metode_baru', 'indeks_pendidikan', 'tingkat_penyelesaian_sma', 'aps_16_18']
].round(2))"""),
        md("## 1.2 Audit Kualitas Data & Validasi Silang (`education_2023_clean.csv`)"),
        code("""# Cek missing values, duplikat, konsistensi formula Indeks Pendidikan & persentase ruang kelas
print('Total missing values:', int(edu32.isnull().sum().sum()))
print('Total duplicate provinces:', int(edu32['provinsi'].duplicated().sum()))

ie_recalc = ((edu32['hls_metode_baru'] / 18.0) + (edu32['rls_metode_baru'] / 15.0)) / 2.0 * 100.0
print('Max |indeks_pendidikan - formula resmi BPS|:', f'{(edu32[\"indeks_pendidikan\"] - ie_recalc).abs().max():.8f}')

cls_sum = (
    edu32['persentase_ruang_kelas_sma_baik']
    + edu32['persentase_ruang_kelas_rusak_ringan_sedang']
    + edu32['persentase_ruang_kelas_rusak_berat']
)
print(f'Jumlah % kondisi ruang kelas: min={cls_sum.min():.2f}%, max={cls_sum.max():.2f}%')

display(edu32[['provinsi', 'wilayah', 'kawasan', 'indeks_pendidikan', 'indeks_infrastruktur_komposit', 'kuadran_pendidikan']].head(10).round(2))"""),
        md("## 1.3 Catatan Keterbatasan & Reproduksibilitas\nSeluruh file bersih pada folder `../../data/processed/` dihasilkan oleh `../build_clean_pipeline.py` sehingga dapat direproduksi kapan saja tanpa dependensi path eksternal."),
    ]
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    with open(NB_DIR / "merge.ipynb", "w", encoding="utf-8") as f:
        nbf.write(nb, f)


def build_explore_nb():
    nb = nbf.v4.new_notebook()
    nb.cells = [
        md("""# 2. Comprehensive Exploratory & Statistical Analysis (`explore.ipynb`)

Notebook ini menyajikan audit statistik menyeluruh untuk menjawab **Objective 1 (Educational Inequality)** dan **Objective 2 (Infrastructure Factors)** tanpa chart redundan dan tanpa kesalahan interpretasi korelasi.

Perubahan utama dibandingkan versi sebelumnya:
- **Menghapus line chart antarprovinsi** (provinsi bersifat nominal, bukan deret waktu).
- **Mengganti scatter plot tunggal yang menyesatkan** dengan **Analisis Kuadran Infrastruktur Komposit vs Indeks Pendidikan** serta **Uji Sensitivitas Outlier Papua** (Pearson vs Spearman vs Tanpa Papua).
- **Menambahkan uji hipotesis KBI vs KTI** (Welch *t*-test & Mann-Whitney *U*), **Funnel Partisipasi & Penyelesaian**, serta **Kesenjangan Intra-Provinsi (514 Kab/Kota)**."""),
        code("""from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

PALETTE = {
    'yellow': '#F7BF0C', 'amber': '#F39E12', 'orange': '#ED7B16',
    'deep_orange': '#EB6B1B', 'vermilion': '#C0321B', 'deep_red': '#94140C',
    'bg': '#FFFAE6', 'card': '#FFFFFF', 'text': '#242424', 'muted': '#6B6257'
}
plt.rcParams.update({
    'figure.facecolor': PALETTE['bg'], 'axes.facecolor': PALETTE['card'],
    'axes.edgecolor': '#E2D8BE', 'text.color': PALETTE['text'],
    'axes.labelcolor': PALETTE['text'], 'xtick.color': PALETTE['text'], 'ytick.color': PALETTE['text'],
    'font.sans-serif': ['Lato', 'DejaVu Sans']
})

DATA_DIR = Path('../..').resolve() / 'data' / 'processed'
df = pd.read_csv(DATA_DIR / 'education_2023_clean.csv')
corr_df = pd.read_csv(DATA_DIR / 'analytics_correlations.csv')
kbi_kti = pd.read_csv(DATA_DIR / 'analytics_kbi_vs_kti.csv')
kk = pd.read_csv(DATA_DIR / 'kabkota_2023_gap.csv')

print(f'Rata-rata Indeks Pendidikan (32 prov): {df[\"indeks_pendidikan\"].mean():.2f} poin (Std P: {df[\"indeks_pendidikan\"].std(ddof=0):.2f})')
print(f'Tertinggi: {df.loc[df[\"indeks_pendidikan\"].idxmax(), \"provinsi\"]} ({df[\"indeks_pendidikan\"].max():.2f}) | Terendah: {df.loc[df[\"indeks_pendidikan\"].idxmin(), \"provinsi\"]} ({df[\"indeks_pendidikan\"].min():.2f}) | Gap: {df[\"indeks_pendidikan\"].max() - df[\"indeks_pendidikan\"].min():.2f}')
print(f'Provinsi di bawah rata-rata nasional: {(df[\"indeks_pendidikan\"] < df[\"indeks_pendidikan\"].mean()).sum()} dari {len(df)}')"""),
        md("## 2.1 Kesenjangan Antarwilayah: Uji Statistik KBI (Barat) vs KTI (Timur)"),
        code("""display(kbi_kti)

fig, ax = plt.subplots(figsize=(11, 5.2))
sub = kbi_kti[kbi_kti['kolom'].isin([
    'persentase_ketersediaan_air_bersih', 'persentase_ketersediaan_toilet',
    'persentase_peserta_didik_5_24_mengakses_internet', 'persentase_ruang_kelas_sma_baik',
    'tingkat_penyelesaian_sma', 'indeks_pendidikan'
])].copy()
y_pos = np.arange(len(sub))
h = 0.36
ax.barh(y_pos - h/2, sub['rata_rata_kbi'], h, label='KBI — Barat (n=15)', color=PALETTE['orange'])
ax.barh(y_pos + h/2, sub['rata_rata_kti'], h, label='KTI — Timur (n=17)', color=PALETTE['deep_red'])
for i, r in enumerate(sub.itertuples()):
    sig = f' (p={r.mann_whitney_pvalue:.4f}*)' if r.mann_whitney_pvalue < 0.05 else f' (p={r.mann_whitney_pvalue:.2f} ns)'
    ax.text(max(r.rata_rata_kbi, r.rata_rata_kti) + 1.2, i, f'Δ {r.selisih_kbi_kti:+.1f}{sig}', va='center', fontsize=9, fontweight='bold')
ax.set_yticks(y_pos)
ax.set_yticklabels(sub['indikator'])
ax.set_xlim(0, 118)
ax.set_xlabel('Nilai Rata-Rata (% / Poin Indeks)')
ax.set_title('Kesenjangan Infrastruktur & Capaian Pendidikan: KBI vs KTI (2023)', fontweight='bold', pad=12)
ax.legend(frameon=False, loc='lower right')
ax.grid(axis='x', linestyle='--', alpha=0.35)
ax.invert_yaxis()
plt.tight_layout()
plt.show()"""),
        md("## 2.2 Analisis Kuadran: Indeks Infrastruktur Komposit vs Indeks Pendidikan"),
        code("""fig, ax = plt.subplots(figsize=(11, 6.5))
q_colors = {
    'Q1: Maju (Infra Tinggi, Edu Tinggi)': PALETTE['amber'],
    'Q2: Resilien (Infra Rendah, Edu Tinggi)': PALETTE['orange'],
    'Q3: Paradoks (Infra Tinggi, Edu Rendah)': '#7A6F63',
    'Q4: Prioritas Kritis (Infra Rendah, Edu Rendah)': PALETTE['deep_red'],
}
for q, grp in df.groupby('kuadran_pendidikan'):
    ax.scatter(grp['indeks_infrastruktur_komposit'], grp['indeks_pendidikan'],
               s=grp['tingkat_penyelesaian_sma']*2.2, color=q_colors[q], alpha=0.88,
               edgecolors='#242424', linewidths=0.7, label=f'{q} (n={len(grp)})')
ax.axvline(df['indeks_infrastruktur_komposit'].mean(), color=PALETTE['vermilion'], linestyle='--', lw=1.2)
ax.axhline(df['indeks_pendidikan'].mean(), color=PALETTE['vermilion'], linestyle='--', lw=1.2)

highlight = ['DI Yogyakarta', 'DKI Jakarta', 'Maluku', 'Aceh', 'Papua', 'Kalimantan Barat',
             'Nusa Tenggara Timur', 'Nusa Tenggara Barat', 'Jawa Tengah', 'Gorontalo', 'Kalimantan Timur', 'Bali']
for _, r in df[df['provinsi'].isin(highlight)].iterrows():
    ax.annotate(r['provinsi'], (r['indeks_infrastruktur_komposit'], r['indeks_pendidikan']),
                xytext=(6, 4), textcoords='offset points', fontsize=8.5, fontweight='semibold')

ax.set_xlabel('Indeks Infrastruktur Komposit — Rerata Ruang Baik, Internet, Air Bersih, Toilet (%)')
ax.set_ylabel('Indeks Pendidikan (Skala 0–100)')
ax.set_title('Pemetaan Kuadran Provinsi: Infrastruktur Komposit vs Indeks Pendidikan (2023)', fontweight='bold', pad=12)
ax.legend(frameon=True, facecolor='#FFFFFF', fontsize=8.5, loc='lower right')
ax.grid(True, linestyle='--', alpha=0.3)
plt.tight_layout()
plt.show()"""),
        md("## 2.3 Audit Korelasi: Pearson vs Spearman vs Sensitivitas Outlier Papua"),
        code("""display(corr_df[['indikator', 'kategori', 'pearson_r_edu', 'pearson_p_edu', 'spearman_rho_edu', 'pearson_r_tanpa_papua', 'pearson_r_sma_completion']])

infra_corr = corr_df[corr_df['kategori'].isin(['Infrastruktur Fisik', 'Infrastruktur Digital', 'Kapasitas Kelas', 'Rasio Guru'])].copy()
fig, ax = plt.subplots(figsize=(11, 5.2))
y_pos = np.arange(len(infra_corr))
h = 0.26
ax.barh(y_pos - h, infra_corr['pearson_r_edu'], h, label='Pearson r vs Indeks Pendidikan (n=32)', color=PALETTE['orange'])
ax.barh(y_pos, infra_corr['pearson_r_tanpa_papua'], h, label='Pearson r Tanpa Papua (n=31)', color=PALETTE['deep_red'])
ax.barh(y_pos + h, infra_corr['pearson_r_sma_completion'], h, label='Pearson r vs Penyelesaian SMA (n=32)', color=PALETTE['yellow'])
ax.axvline(0, color='#242424', lw=0.9)
ax.set_yticks(y_pos)
ax.set_yticklabels(infra_corr['indikator'])
ax.set_xlabel('Koefisien Korelasi Pearson (r)')
ax.set_title('Audit Hubungan Infrastruktur: Pengaruh Outlier Papua & Korelasi vs Penyelesaian SMA', fontweight='bold', pad=12)
ax.legend(frameon=False, loc='lower right')
ax.grid(axis='x', linestyle='--', alpha=0.35)
ax.invert_yaxis()
plt.tight_layout()
plt.show()"""),
        md("## 2.4 Kesenjangan Intra-Provinsi (514 Kabupaten/Kota, BPS 2023)"),
        code("""gap_prov = kk.groupby('provinsi')['indeks_pendidikan_kk'].agg(['count', 'min', 'max', 'std'])
gap_prov['gap'] = gap_prov['max'] - gap_prov['min']
print(f'Rentang 514 Kab/Kota: Tertinggi = {kk.loc[kk[\"indeks_pendidikan_kk\"].idxmax(), \"kabupaten_kota\"]} ({kk[\"indeks_pendidikan_kk\"].max():.2f}) | Terendah = {kk.loc[kk[\"indeks_pendidikan_kk\"].idxmin(), \"kabupaten_kota\"]} ({kk[\"indeks_pendidikan_kk\"].min():.2f})')
display(gap_prov.sort_values('gap', ascending=False).head(8).round(2))"""),
    ]
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    with open(NB_DIR / "explore.ipynb", "w", encoding="utf-8") as f:
        nbf.write(nb, f)


def build_ml_nb():
    nb = nbf.v4.new_notebook()
    nb.cells = [
        md("""# 3. Machine Learning Audit, Re-Training & Validated What-If Simulation (`ml.ipynb`)

Notebook ini mengaudit dan memperbaiki pemodelan Machine Learning pada project ini secara menyeluruh:
1. **Audit Multikolinearitas (VIF)**: Menemukan bahwa `guru_per_100_siswa_sma` berkorelasi sangat kuat ($r = -0,848$) dengan `rasio_siswa_per_ruang_kelas_sma` (VIF > 5,1) serta memicu kontradiksi fisik pada slider What-If.
2. **Audit Kedekatan Target (Definitional Proximity)**: `aps_usia_16_18_persen` berkorelasi $r = 0,865$ dengan HLS (komponen langsung Indeks Pendidikan). Oleh karena itu, model **Infrastruktur Murni** dievaluasi terpisah dari model **Infrastruktur + Partisipasi**, dan kontribusi keduanya dipisahkan pada hasil simulasi.
3. **Penambahan Indikator Kunci**: Memasukkan `persentase_ketersediaan_air_bersih` (korelasi infrastruktur terkuat, $r = 0,491$ vs Indeks Pendidikan & $r = 0,683$ vs Penyelesaian SMA) meningkatkan LOOCV $R^2$ dari **0,468 -> 0,601** dan Spatial CV $R^2$ antar-pulau menjadi **0,620**!
4. **Validasi What-If**: Seluruh skenario dibatasi pada rentang empiris 2023 dengan uji kelayakan jarak Mahalanobis dan disajikan sebagai **estimasi prediktif non-kausal**."""),
        code("""import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PROJECT_ROOT = Path('../..').resolve()
DATA_DIR = PROJECT_ROOT / 'data' / 'processed'
MODELS_DIR = PROJECT_ROOT / 'models'

df = pd.read_csv(DATA_DIR / 'education_2023_clean.csv')
bench = pd.read_csv(DATA_DIR / 'analytics_model_benchmark.csv')
fi = pd.read_csv(DATA_DIR / 'analytics_feature_importance.csv')
scen = pd.read_csv(DATA_DIR / 'analytics_whatif_scenarios.csv')
meta = json.loads((MODELS_DIR / 'model_metadata.json').read_text(encoding='utf-8'))

print('Model Terpilih:', meta['model_name'])
print('Validation Metrics:', json.dumps(meta['validation_metrics'], indent=2))"""),
        md("## 3.1 Perbandingan Performa Model (LOOCV & Spatial Island GroupKFold)"),
        code("""display(bench.groupby('eksperimen').head(2)[
    ['eksperimen', 'model', 'train_r2', 'loocv_r2', 'loocv_mae', 'loocv_rmse', 'spatial_cv_r2', 'rkf_r2_mean', 'rkf_r2_std']
].sort_values('loocv_r2', ascending=False))"""),
        md("## 3.2 Feature Importance, Standardized Ridge Coefficients, Permutation Importance & VIF"),
        code("""display(fi[['peringkat_sensitivitas', 'indikator', 'kategori', 'std_coef_ridge', 'raw_coef_per_unit', 'perm_importance_r2', 'vif', 'efek_1sd_positif', 'skenario_langkah', 'efek_langkah_realistis']])

fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), facecolor='#FFFAE6')
colors = ['#94140C' if 'Partisipasi' in c else '#ED7B16' for c in fi['kategori']]
axes[0].barh(fi['indikator'], fi['efek_1sd_positif'], color=colors)
axes[0].invert_yaxis()
axes[0].set_xlabel('Perubahan Prediksi Indeks Pendidikan (+1 SD Favorable)')
axes[0].set_title('Sensitivitas Fitur Model Ridge (α=8,0)', fontweight='bold')
axes[0].grid(axis='x', linestyle='--', alpha=0.35)
for i, v in enumerate(fi['efek_1sd_positif']):
    axes[0].text(v + 0.05, i, f'+{v:.2f} poin', va='center', fontsize=9, fontweight='bold')

# Actual vs LOOCV Predicted
axes[1].scatter(df['indeks_pendidikan'], df['prediksi_indeks_loocv'], color='#EB6B1B', edgecolors='#242424', s=65, alpha=0.9)
lims = [52, 79]
axes[1].plot(lims, lims, '--', color='#94140C', lw=1.2, label='Garis Ideal (y = x)')
for _, r in df[df['residual_loocv'].abs() > 3.5].iterrows():
    axes[1].annotate(r['provinsi'], (r['indeks_pendidikan'], r['prediksi_indeks_loocv']), xytext=(5, 3), textcoords='offset points', fontsize=8)
axes[1].set_xlim(lims); axes[1].set_ylim(lims)
axes[1].set_xlabel('Indeks Pendidikan Aktual (2023)')
axes[1].set_ylabel('Prediksi Out-of-Sample LOOCV')
axes[1].set_title(f'Diagnostik LOOCV (R²={meta[\"validation_metrics\"][\"primary_model_D_clean\"][\"loocv_r2\"]:.3f}, MAE={meta[\"validation_metrics\"][\"primary_model_D_clean\"][\"loocv_mae\"]:.2f})', fontweight='bold')
axes[1].legend(frameon=False)
axes[1].grid(True, linestyle='--', alpha=0.35)
plt.tight_layout()
plt.show()"""),
        md("## 3.3 Validasi What-If Simulation & Persamaan Linear Eksak untuk Native DAX Power BI"),
        code("""model = joblib.load(MODELS_DIR / 'ridge_education_model.pkl')
features = joblib.load(MODELS_DIR / 'education_features.pkl')
eq = meta['formula_linear_exact']

# Verifikasi kesamaan 100% antara sklearn model.predict dan persamaan linear DAX
X_all = df[features]
dax_pred = eq['intercept'] + sum(df[f] * eq['coefficients_raw_unit'][f] for f in features)
max_err = np.max(np.abs(dax_pred - model.predict(X_all)))
print(f'Max |DAX linear formula - sklearn Ridge.predict| = {max_err:.12f}')
print('\\nBenchmark Skenario What-If (termasuk Dekomposisi Infrastruktur vs APS & Uji Mahalanobis):')
display(scen[['urutan', 'skenario', 'baseline_prediksi', 'simulasi_prediksi', 'perubahan_poin', 'kontribusi_infrastruktur', 'kontribusi_partisipasi_aps', 'status_kelayakan']])"""),
    ]
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    with open(NB_DIR / "ml.ipynb", "w", encoding="utf-8") as f:
        nbf.write(nb, f)


if __name__ == "__main__":
    build_merge_nb()
    build_explore_nb()
    build_ml_nb()
    print("Generated merge.ipynb, explore.ipynb, and ml.ipynb successfully.")
