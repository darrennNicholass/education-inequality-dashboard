# Analisis Kesenjangan Pendidikan & Infrastruktur Sekolah Indonesia (2023)

Dashboard analitik **Power BI (PBIP — TMDL + PBIR)** dan **Simulasi What-If Machine Learning** untuk memetakan kesenjangan capaian pendidikan antarprovinsi di Indonesia, mengevaluasi hubungan sarana & prasarana sekolah (BPS 2023), serta mensimulasikan proyeksi perubahan **Indeks Pendidikan** secara interaktif menggunakan **Native DAX Ridge Regression**.

---

## Tampilan Dashboard

### Halaman 1 — Analisis Kesenjangan Pendidikan & Infrastruktur (2023)

Menampilkan 6 KPI utama, peta sebaran 32 provinsi Indonesia, analisis kuadran Infrastruktur Komposit vs Indeks Pendidikan (`Q1–Q4`), peringkat provinsi tertinggi vs terendah, tabel sarana-prasarana per wilayah kepulauan, audit korelasi (*termasuk uji sensitivitas outlier Papua*), serta perbandingan statistik **KBI (Barat) vs KTI (Timur)**.

![Halaman 1 — Analisis Kesenjangan Pendidikan & Infrastruktur](docs/screenshots/Page1_Kesenjangan_Infrastruktur.png)

### Halaman 2 — Simulasi What-If & Matriks Prioritas Evaluasi

Menampilkan panel kontrol interaktif **5 parameter What-If** (*Akses Air Bersih, Rasio Siswa/Kelas, Ruang Kelas Baik, Akses Internet Siswa, APS Usia 16–18*), filter **Provinsi** sebagai profil baseline, 4 kartu outcome prediksi real-time, perbandingan dampak 9 skenario, sensitivitas fitur model Ridge, **Matriks Prioritas Evaluasi**, dan perbandingan live **Baseline vs Simulasi Aktif**.

![Halaman 2 — Simulasi What-If & Matriks Prioritas Evaluasi](docs/screenshots/Page2_Simulasi_WhatIf_ML.png)

---

## Temuan Utama (BPS 2023)

- **Kesenjangan Struktural Provinsi & Kabupaten/Kota**: Rerata Indeks Pendidikan 32 provinsi adalah **66,71 poin** (resmi BPS nasional 65,76 poin) dengan selisih **21,46 poin** antara **DI Yogyakarta (76,27)** dan **Papua (54,81)**, serta **15 dari 32 provinsi** masih berada di bawah rerata. Pada level **514 kabupaten/kota**, kesenjangan melebar hingga **75,54 poin** (*Kota Banda Aceh 93,27 vs Kab. Nduga 17,73*).
- **Ketimpangan Fasilitas KBI vs KTI Signifikan ($p < 0{,}02$)**: Kawasan Barat Indonesia (KBI, $n=15$) unggul signifikan secara statistik atas Kawasan Timur Indonesia (KTI, $n=17$) pada seluruh fasilitas inti: toilet layak (**+11,0 pp**), internet siswa (**+10,3 pp**), ruang kelas SMA baik (**+9,8 pp**), air bersih (**+7,2 pp**), serta tingkat penyelesaian SMA (**+10,4 pp**).
- **Audit Korelasi & Outlier Papua**: **Akses Air Bersih** memiliki asosiasi infrastruktur paling konsisten terhadap Indeks Pendidikan ($r = 0{,}491$) dan Penyelesaian SMA ($r = 0{,}683$). Sebaliknya, korelasi **Akses Internet Siswa** ($r = 0{,}372$) sangat dipengaruhi outlier Papua dan turun menjadi $r = 0{,}103$ ($p = 0{,}581$) ketika Papua dikeluarkan.
- **7 Provinsi Prioritas Kritis (Kuadran 4 — Defisit Ganda)**: Papua, Kalimantan Barat, Nusa Tenggara Timur, Sulawesi Barat, Papua Barat, Kalimantan Tengah, dan Nusa Tenggara Barat.

---

## Model Machine Learning & Simulasi What-If

Simulasi What-If dijalankan **100% secara native di DAX Power BI** tanpa dependensi Python visual lokal (sehingga kompatibel dengan Power BI Desktop maupun Power BI Service) dan terverifikasi memiliki kesetaraan numerik eksak ($< 10^{-10}$) terhadap model `scikit-learn` (`models/ridge_education_model.pkl`).

| Spesifikasi                                   | Nilai                                                                                                                 |
| --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| **Algoritma Terpilih**                  | Ridge Regression ($\alpha = 8{,}0$) — Model D-Clean (4 Infrastruktur Inti + APS 16–18)                            |
| **Validasi Silang (LOOCV)**             | $R^2 = 0{,}601$ • $\text{MAE} = 2{,}12\text{ poin}$ • $\text{RMSE} = 2{,}75\text{ poin}$                      |
| **Spatial / Island CV (6 Gugus Pulau)** | $R^2 = 0{,}620$ • $\text{RMSE} = 2{,}68\text{ poin}$                                                             |
| **Multikolinearitas (Max VIF)**         | $3{,}59$ (seluruh fitur $< 4$)                                                                                    |
| **Baseline Nasional 2023**              | **66,71 poin** (sinkron 100% dengan rerata aktual 32 provinsi)                                                  |
| **Proyeksi Paket Terpadu P75**          | **70,15 poin** (**+3,44 poin** / **+5,15%**: +1,96 dari infrastruktur murni + 1,48 dari APS 16–18) |

> **Catatan Metodologis**: Hasil simulasi merupakan estimasi **prediktif-korelasional** pada data cross-sectional 32 provinsi tahun 2023, **bukan bukti efek kausal intervensi**. Kontribusi APS 16–18 (dekat secara definisi dengan HLS) dipisahkan secara eksplisit dari 4 indikator infrastruktur murni.

---

## Struktur Folder Proyek

```text
education-inequality-dashboard/
├── Education_Inequality_Dashboard.pbip             # Entry point Power BI Project (PBIP)
├── Education_Inequality_Dashboard.Report/          # Definisi report Power BI (PBIR v2.0.0)
│   ├── definition.pbir                             # Referensi relatif ke SemanticModel
│   ├── definition/pages/                           # Konfigurasi visual Page 1 & Page 2
│   └── StaticResources/                            # Custom theme WarmEducationTheme.json & wallpaper
├── Education_Inequality_Dashboard.SemanticModel/   # Semantic Model Power BI (TMDL)
│   ├── definition.pbism
│   └── definition/tables/                          # 9 tabel CSV, 5 parameter What-If, & _Measures.tmdl
├── README.md                                       # Dokumentasi utama proyek
├── .gitignore                                      # Pengecualian cache .pbi, __pycache__, dll.
├── data/
│   ├── raw/                                        # 7 CSV resmi BPS 2023 + arsip sumber awal
│   └── processed/                                  # 10 CSV bersih & hasil analisis statistik/ML
├── models/                                         # Model Ridge (.pkl) & model_metadata.json
├── code/
│   ├── build_clean_pipeline.py                     # Pipeline cleaning, uji statistik, & training ML
│   ├── build_canvas_wallpapers.py                  # Generator wallpaper 1920x1080 Page 1 & Page 2
│   ├── build_powerbi_project.py                    # Generator otomatis proyek PBIP (TMDL + PBIR)
│   ├── build_interactive_dashboard.py              # Generator dashboard interaktif HTML5 offline
│   ├── render_dashboard_screenshots.py             # Generator screenshot 1920x1080 untuk dokumentasi
│   ├── whatif_ml_validator.py                      # Uji paritas eksak DAX Power BI vs scikit-learn
│   ├── validate_all_deliverables.py                # Suite validasi end-to-end PBIR, TMDL, & data
│   └── notebooks/                                  # merge.ipynb, explore.ipynb, ml.ipynb
└── docs/
    ├── AUDIT_AND_REDESIGN_REPORT.md                # Laporan audit lengkap data, statistik, ML, & UI/UX
    ├── screenshots/                                # Screenshot 1920x1080 terbaru kedua halaman
    └── dashboard_interactive/index.html            # Preview dashboard interaktif HTML5 (100% offline)
```

---

## Cara Menggunakan

### 1. Membuka di Power BI Desktop

1. Pastikan menggunakan **Power BI Desktop** versi terbaru dengan dukungan format **PBIP / TMDL / PBIR**.
2. Buka file `Education_Inequality_Dashboard.pbip`.
3. Jika repo ini di-clone ke lokasi folder yang berbeda, perbarui lokasi sumber CSV lokal ke `<path-repo>/data/processed/` melalui **Transform Data → Data source settings** (atau ubah path di `Education_Inequality_Dashboard.SemanticModel/definition/tables/*.tmdl`), lalu klik **Refresh**.
4. *(Opsional)* Simpan sebagai `.pbix` melalui **File → Save As → Power BI Desktop file (`.pbix`)**.

### 2. Preview Cepat di Browser (Tanpa Power BI)

Buka langsung [docs/dashboard_interactive/index.html](docs/dashboard_interactive/index.html) di browser untuk mencoba filter wilayah/kawasan dan simulasi What-If secara offline.

### 3. Reproduksi Pipeline & Validasi (Python)

```bash
# 1. Jalankan pipeline pembersihan data & training model ML
python code/build_clean_pipeline.py

# 2. Validasi kesetaraan numerik What-If DAX vs scikit-learn
python code/whatif_ml_validator.py

# 3. Validasi end-to-end seluruh artefak proyek
python code/validate_all_deliverables.py
```
