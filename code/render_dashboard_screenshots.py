"""
Renders publication-grade 1920x1080 PNG screenshots (2x supersampled -> LANCZOS) of BOTH
redesigned DAC_PriaSolo dashboard pages (Option A — Rich Warm Corporate Sunset-Apricot Edition)
directly from `data/processed/*.csv` and `models/model_metadata.json`, matching the exact
1920x1080 Power BI CanvasWallpaper + PBIR layout (ZERO pink, ZERO subtitles, ZERO upper-right
page indicators, 5 enlarged full-height What-If sliders on Page 2).
"""
import io
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from PIL import Image, ImageDraw, ImageFont

from build_canvas_wallpapers import WallpaperCanvas, C as WP_C, hex_rgba

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
SHOT_DIR = PROJECT_ROOT / "docs" / "screenshots"
SHOT_DIR.mkdir(parents=True, exist_ok=True)
FONT_DIR = Path(r"C:\Windows\Fonts")

for fname in ["segoeui.ttf", "seguisb.ttf", "segoeuib.ttf", "bahnschrift.ttf"]:
    fp = FONT_DIR / fname
    if fp.exists():
        fm.fontManager.addfont(str(fp))

C = {
    **WP_C,
    "ink": "#242424",
    "ink2": "#4A392E",
    "muted": "#5C5549",
    "orange_bg": "#FFEDD5",
    "red_tint": "#FEECE8",
    "gold_tint": "#FEF8DC",
    "taupe_lt": "#B0A297",
    "espresso": "#2E150B",
}

plt.rcParams.update({
    "font.family": "Segoe UI",
    "axes.edgecolor": C["border"],
    "text.color": C["ink"],
})

INDO_ISLANDS = [
    [(95.3, 5.5), (97.5, 4.0), (99.8, 2.5), (102.0, 1.3), (104.5, -1.5), (105.9, -5.8),
     (104.6, -5.9), (102.2, -3.7), (100.3, -1.0), (98.5, 1.5), (96.2, 3.8), (95.3, 5.5)],
    [(105.3, -6.1), (107.2, -6.0), (109.5, -6.8), (111.8, -6.7), (114.4, -7.8),
     (114.4, -8.7), (111.5, -8.3), (108.5, -7.7), (106.2, -7.0), (105.3, -6.1)],
    [(114.5, -8.2), (115.7, -8.4), (115.6, -8.8), (114.5, -8.5), (114.5, -8.2)],
    [(116.0, -8.3), (119.1, -8.5), (119.0, -8.9), (116.0, -8.8), (116.0, -8.3)],
    [(119.9, -8.5), (123.0, -8.2), (122.9, -8.8), (119.9, -8.9), (119.9, -8.5)],
    [(123.5, -10.2), (125.0, -9.0), (125.2, -9.4), (123.6, -10.4), (123.5, -10.2)],
    [(108.9, 1.4), (111.5, 1.1), (114.5, 2.2), (117.7, 4.2), (118.9, 1.0),
     (117.5, -1.3), (116.2, -3.9), (114.5, -3.5), (111.7, -3.4), (109.9, -2.5), (108.9, 0.2), (108.9, 1.4)],
    [(119.3, -5.5), (120.2, -3.5), (119.0, -2.5), (119.9, 0.8), (122.5, 0.9), (125.1, 1.6),
     (124.7, 0.5), (121.6, 0.3), (122.9, -1.0), (121.3, -1.6), (122.7, -4.4),
     (121.8, -4.9), (120.7, -2.8), (120.4, -4.8), (119.3, -5.5)],
    [(127.4, 1.8), (128.6, 1.3), (128.1, -0.5), (127.4, 0.5), (127.4, 1.8)],
    [(128.0, -3.0), (130.7, -3.5), (130.5, -3.9), (127.9, -3.4), (128.0, -3.0)],
    [(130.8, -1.0), (133.5, -0.8), (134.2, -2.4), (136.5, -2.1), (141.0, -2.6),
     (141.0, -9.0), (139.0, -8.3), (137.0, -5.0), (134.5, -4.1), (132.4, -2.8), (130.8, -1.0)],
]


class ShotCanvas(WallpaperCanvas):
    def ui_font(self, weight="regular", size=13):
        key = ("ui", weight, size)
        if key not in self._fonts:
            fname = {"regular": "segoeui.ttf", "semibold": "seguisb.ttf", "bold": "segoeuib.ttf"}.get(weight, "segoeui.ttf")
            self._fonts[key] = ImageFont.truetype(str(FONT_DIR / fname), int(round(size * self.s)))
        return self._fonts[key]

    def text(self, x, y, txt, size=13, color="#242424", weight="regular", anchor="la"):
        self.draw.text((x * self.s, y * self.s), txt, font=self.ui_font(weight, size), fill=hex_rgba(color, 255), anchor=anchor)

    def text_size(self, txt, size=13, weight="regular"):
        bb = self.draw.textbbox((0, 0), txt, font=self.ui_font(weight, size))
        return (bb[2] - bb[0]) / self.s, (bb[3] - bb[1]) / self.s

    def pill(self, x, y, txt, bg=C["amber_bg"], fg=C["amber_dk"], size=8.4, weight="bold", pad_x=7, pad_y=2.5, outline=None):
        tw, th = self.text_size(txt, size=size, weight=weight)
        pw, ph = tw + pad_x * 2, th + pad_y * 2 + 2
        self.rect(x, y, pw, ph, fill=bg, outline=outline, outline_w=1, radius=ph / 2)
        self.text(x + pw / 2, y + ph / 2, txt, size=size, color=fg, weight=weight, anchor="mm")
        return pw, ph

    def wrapped_text(self, x, y, txt, max_w, size=8.6, color=C["ink2"], line_h=1.36):
        words, lines, cur = txt.split(), [], ""
        for w in words:
            test = f"{cur} {w}".strip()
            if self.text_size(test, size=size)[0] <= max_w or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        step = size * line_h
        for i, ln in enumerate(lines):
            self.text(x, y + i * step, ln, size=size, color=color, anchor="la")

    def circle(self, cx, cy, r, fill=C["orange"], outline=None, outline_w=1):
        s = self.s
        self.draw.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s],
                          fill=hex_rgba(fill), outline=hex_rgba(outline) if outline else None, width=int(round(outline_w * s)) if outline else 0)

    def draw_slicer_text(self, x, y, w, h, label, value, lbl_size=8.8, val_size=11.0):
        self.text(x + 14, y + 10, label, size=lbl_size, color="#FFFFFF", weight="bold", anchor="la")
        self.text(x + 14, y + h - 12, value, size=val_size, color="#FFFFFF", weight="semibold", anchor="ld")
        cx, cy, s = x + w - 18, y + h - 20, self.s
        self.draw.line([((cx - 4.8) * s, (cy - 2.2) * s), (cx * s, (cy + 3.2) * s), ((cx + 4.8) * s, (cy - 2.2) * s)],
                       fill=hex_rgba(C["yellow"]), width=max(2, int(1.8 * s)), joint="curve")

    def paste_mpl(self, fig, x, y, w, h):
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=self.s * 100, transparent=True)
        plt.close(fig)
        buf.seek(0)
        pimg = Image.open(buf).convert("RGBA")
        tsz = (int(round(w * self.s)), int(round(h * self.s)))
        if pimg.size != tsz:
            pimg = pimg.resize(tsz, Image.Resampling.LANCZOS)
        self.img.alpha_composite(pimg, (int(round(x * self.s)), int(round(y * self.s))))
        self.draw = ImageDraw.Draw(self.img, "RGBA")

    def panel_title(self, x, y, w, title, tag=None):
        self.text(x + 26, y + 22, title, size=12.6, color=C["ink"], weight="bold", anchor="lm")
        if tag:
            tw, _ = self.text_size(tag, size=8.2, weight="bold")
            self.pill(x + w - tw - 30, y + 11, tag, bg=C["amber_bg"], fg=C["amber_dk"], size=8.2, pad_x=8, pad_y=2.5, outline="#FCD34D")


df = pd.read_csv(DATA_DIR / "education_2023_clean.csv")
corr_df = pd.read_csv(DATA_DIR / "analytics_correlations.csv")
kbi_df = pd.read_csv(DATA_DIR / "analytics_kbi_vs_kti.csv")
fi_df = pd.read_csv(DATA_DIR / "analytics_feature_importance.csv")
scen_df = pd.read_csv(DATA_DIR / "analytics_whatif_scenarios.csv")
meta = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))
reg_df = df.groupby("wilayah")[
    ["persentase_ketersediaan_air_bersih", "persentase_ketersediaan_toilet",
     "persentase_peserta_didik_5_24_mengakses_internet", "persentase_ruang_kelas_sma_baik"]
].mean().loc[["Jawa", "Sumatera", "Kalimantan", "Sulawesi", "Bali & Nusa Tenggara", "Maluku & Papua"]]


def render_page1():
    cv = ShotCanvas()
    cv.fill_sunset_bg()
    cv.draw_header_chrome(slicer_boxes=[(1432, 11, 224, 58), (1672, 11, 224, 58)], header_h=78)
    cv.text(24, 39, "ANALISA KESENJANGAN INDEKS PENDIDIKAN BERDASARKAN SARANA PRASARANA SEKOLAH INDONESIA", size=18.2, color="#FFFFFF", weight="bold", anchor="lm")
    cv.draw_slicer_text(1432, 11, 224, 58, "WILAYAH KEPULAUAN", "Semua (6 Wilayah)")
    cv.draw_slicer_text(1672, 11, 224, 58, "KAWASAN (KBI / KTI)", "Semua (32 Provinsi)")

    avg_edu = df["indeks_pendidikan"].mean()
    gap_edu = df["indeks_pendidikan"].max() - df["indeks_pendidikan"].min()
    std_edu = df["indeks_pendidikan"].std(ddof=0)
    below_n = int((df["indeks_pendidikan"] < avg_edu).sum())
    avg_sma = df["tingkat_penyelesaian_sma"].mean()
    avg_rls = df["rls_metode_baru"].mean()
    avg_kls = df["persentase_ruang_kelas_sma_baik"].mean()
    avg_air = df["persentase_ketersediaan_air_bersih"].mean()
    avg_net = df["persentase_peserta_didik_5_24_mengakses_internet"].mean()

    kpi_w = (1872 - 5 * 16) / 6.0
    kpis = [
        ("INDEKS PENDIDIKAN (POIN)", f"{avg_edu:.2f}", "Resmi BPS: 65.76", f"Gap: {gap_edu:.2f} pt", C["amber_bg"], C["amber_dk"], C["orange_dk"], "edu", C["yellow"], C["orange"]),
        ("TERTINGGI VS TERENDAH", "76.27 vs 54.81", "Gap 21.46 pt", "DIY (#1) vs Papua (#32)", C["amber_bg"], C["amber_dk"], C["ink"], "gap", C["amber"], C["orange"]),
        ("PROVINSI DI BAWAH RERATA", f"{below_n} / 32", "7 Q4 Kritis", f"Std Dev: {std_edu:.2f}", C["red_bg"], C["red"], C["red"], "alert", C["vermilion"], C["red"]),
        ("PENYELESAIAN SMA (%)", f"{avg_sma:.2f}%", f"RLS: {avg_rls:.2f} thn", "Gap: 50.2 pp", C["orange_bg"], C["orange_dk"], C["ink"], "sma", C["orange"], C["amber"]),
        ("RUANG KELAS SMA BAIK", f"{avg_kls:.2f}%", f"Air: {avg_air:.1f}%", "Toilet: 77.2%", C["orange_bg"], C["orange_dk"], C["ink"], "room", C["amber"], C["orange"]),
        ("AKSES INTERNET SISWA", f"{avg_net:.2f}%", "KBI +10.3 pp*", "Papua: 32.9%", C["amber_bg"], C["amber_dk"], C["ink"], "net", C["orange"], C["vermilion"]),
    ]
    for i, (lbl, val, pt, rt, pbg, pfg, vc, ik, g0, g1) in enumerate(kpis):
        kx = 24 + i * (kpi_w + 16)
        cv.shadow_card(kx, 94, kpi_w, 114, radius=11, shadow_blur=10, shadow_dy=3)
        cv.gradient_rect(kx + 10, 95, kpi_w - 20, 4, g0, g1, radius=2, angle="h")
        cv.rect(kx + 1, 170, kpi_w - 2, 37, fill="#FFF8EE", radius=10)
        cv.line(kx + 1, 170, kx + kpi_w - 1, 170)
        cv.draw_kpi_icon(kx + kpi_w - 27, 127, ik, bg_hex=C["red_bg"] if ik == "alert" else C["amber_bg"],
                         fg_hex=C["red"] if ik == "alert" else C["orange_dk"], box_r=15, outline_hex="#FECACA" if ik == "alert" else "#F5D0A9")
        cv.text(kx + 15, 110, lbl, size=9.2, color=C["muted"], weight="bold")
        cv.text(kx + 15, 144, val, size=25 if len(val) < 10 else 20.0, color=vc, weight="bold", anchor="lm")
        pw, _ = cv.pill(kx + 14, 178, pt, bg=pbg, fg=pfg, size=8.4)
        cv.text(kx + 14 + pw + 7, 189, rt, size=8.5, color=C["ink2"], anchor="lm")

    col_w = 2 * kpi_w + 16
    c1, c2, c3 = 24, 24 + col_w + 16, 24 + 2 * (col_w + 16)
    r2_y, r2_h, r3_y, r3_h = 222, 412, 650, 406
    for cx in (c1, c2, c3):
        cv.draw_panel_shell(cx, r2_y, col_w, r2_h)
        cv.draw_panel_shell(cx, r3_y, col_w, r3_h)

    # 2A: Map
    cv.panel_title(c1, r2_y, col_w, "Peta Sebaran Indeks Pendidikan Provinsi (2023)", "32 Prov")
    fig, ax = plt.subplots(figsize=(5.85, 3.42), dpi=200)
    fig.patch.set_alpha(0); ax.set_facecolor("#FFF9EE")
    for poly in INDO_ISLANDS:
        xs, ys = zip(*poly)
        ax.fill(xs, ys, facecolor="#F5E4C8", edgecolor="#DCBE93", linewidth=0.9, zorder=1)
    q_cols = {
        "Q1: Maju (Infra Tinggi, Edu Tinggi)": (C["yellow"], "Q1: Maju (10)"),
        "Q2: Resilien (Infra Rendah, Edu Tinggi)": (C["orange"], "Q2: Resilien (7)"),
        "Q3: Paradoks (Infra Tinggi, Edu Rendah)": (C["taupe_lt"], "Q3: Paradoks (8)"),
        "Q4: Prioritas Kritis (Infra Rendah, Edu Rendah)": (C["red"], "Q4: Kritis (7)"),
    }
    for qk, (qc, ql) in q_cols.items():
        sub = df[df["kuadran_pendidikan"] == qk]
        ax.scatter(sub["longitude"], sub["latitude"], s=sub["tingkat_penyelesaian_sma"] * 4.2, color=qc, alpha=0.18, edgecolors="none", zorder=2)
        ax.scatter(sub["longitude"], sub["latitude"], s=sub["tingkat_penyelesaian_sma"] * 2.75, color=qc,
                   edgecolors="#78350F" if qk.startswith("Q1") else "#FFFFFF", linewidths=0.95, alpha=0.96, label=ql, zorder=3)
    for pname, (tx, ty) in {
        "Aceh": (97.2, 5.4), "DKI Jakarta": (102.5, -8.8), "DI Yogyakarta": (111.5, -10.2),
        "Kalimantan Timur": (118.2, 3.8), "Kalimantan Barat": (107.8, 3.1),
        "Maluku": (128.8, -6.5), "Nusa Tenggara Timur": (123.8, -10.7), "Papua": (136.0, 1.5),
    }.items():
        r = df[df["provinsi"] == pname].iloc[0]
        short = pname.replace("Kalimantan ", "Kal").replace("Nusa Tenggara Timur", "NTT").replace("DI Yogyakarta", "DIY")
        is_q4 = "Q4" in r["kuadran_pendidikan"]
        ax.annotate(f"{short} ({r['indeks_pendidikan']:.1f})", (r["longitude"], r["latitude"]), xytext=(tx, ty),
                    fontsize=6.9, fontweight="bold", color=C["red"] if is_q4 else C["ink"], ha="center",
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor=C["red"] if is_q4 else "#E5C69A", lw=0.7),
                    arrowprops=dict(arrowstyle="-", color="#A89078", lw=0.75), zorder=5)
    ax.set_xlim(93.8, 142.2); ax.set_ylim(-11.8, 6.9); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor(C["border"]); sp.set_linewidth(0.8)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.14), ncol=4, frameon=False, fontsize=7.1, handletextpad=0.3, columnspacing=0.9, markerscale=0.72)
    plt.subplots_adjust(left=0.015, right=0.985, top=0.98, bottom=0.13)
    cv.paste_mpl(fig, c1 + 14, r2_y + 52, col_w - 28, r2_h - 62)

    # 2B: Quadrant
    cv.panel_title(c2, r2_y, col_w, "Analisis Kuadran: Infrastruktur vs Indeks Pendidikan", "4 Kuadran")
    fig, ax = plt.subplots(figsize=(5.85, 3.42), dpi=200)
    fig.patch.set_alpha(0); ax.set_facecolor("#FFFDF9")
    mx_i, my_e = df["indeks_infrastruktur_komposit"].mean(), df["indeks_pendidikan"].mean()
    ax.axvspan(48, mx_i, ymin=0, ymax=(my_e - 52.5) / (79.5 - 52.5), color=C["red_tint"], alpha=0.9, zorder=0)
    ax.axvspan(mx_i, 95, ymin=(my_e - 52.5) / (79.5 - 52.5), ymax=1, color=C["gold_tint"], alpha=0.85, zorder=0)
    ax.axvline(mx_i, color="#B45309", linestyle="--", lw=1.0, alpha=0.65, zorder=1)
    ax.axhline(my_e, color="#B45309", linestyle="--", lw=1.0, alpha=0.65, zorder=1)
    for qk, (qc, ql) in q_cols.items():
        sub = df[df["kuadran_pendidikan"] == qk]
        ax.scatter(sub["indeks_infrastruktur_komposit"], sub["indeks_pendidikan"], s=sub["tingkat_penyelesaian_sma"] * 1.5,
                   color=qc, edgecolors="#78350F" if qk.startswith("Q1") else "#FFFFFF", linewidths=0.85, alpha=0.94, label=ql, zorder=3)
    for pname, (ox, oy) in {
        "DI Yogyakarta": (-26, 7), "DKI Jakarta": (-38, -14), "Maluku": (7, 3), "Aceh": (7, -2),
        "Kalimantan Timur": (6, 4), "Jawa Tengah": (-36, -13), "Gorontalo": (10, -12),
        "Nusa Tenggara Timur": (7, -4), "Kalimantan Barat": (-34, -12), "Papua": (8, 5),
        "Papua Barat": (-42, -13), "Bali": (6, 3),
    }.items():
        r = df[df["provinsi"] == pname].iloc[0]
        short = pname.replace("Nusa Tenggara Timur", "NTT").replace("Kalimantan ", "Kal").replace("DI Yogyakarta", "DIY")
        ax.annotate(short, (r["indeks_infrastruktur_komposit"], r["indeks_pendidikan"]), xytext=(ox, oy),
                    textcoords="offset points", fontsize=6.8, fontweight="semibold", color=C["red"] if "Q4" in r["kuadran_pendidikan"] else C["ink2"], zorder=5)
    ax.text(50.2, 53.3, "Q4: PRIORITAS KRITIS (7)", fontsize=6.9, fontweight="bold", color=C["red"])
    ax.text(93.8, 78.0, "Q1: MAJU (10)", fontsize=6.9, fontweight="bold", color=C["amber_dk"], ha="right")
    ax.text(50.2, 78.0, "Q2: RESILIEN (7)", fontsize=6.9, fontweight="bold", color=C["orange_dk"])
    ax.text(93.8, 53.3, "Q3: PARADOKS (8)", fontsize=6.9, fontweight="bold", color=C["muted"], ha="right")
    ax.set_xlim(48.5, 95); ax.set_ylim(52.5, 79.5)
    ax.set_xlabel("Indeks Infrastruktur Komposit (%)", fontsize=7.8, color=C["ink2"], fontweight="semibold", labelpad=3)
    ax.set_ylabel("Indeks Pendidikan (Poin)", fontsize=7.8, color=C["ink2"], fontweight="semibold")
    ax.tick_params(labelsize=7.4, colors=C["muted"]); ax.grid(True, linestyle="--", color=C["grid"], zorder=0)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.48, -0.24), ncol=4, frameon=False, fontsize=6.9, handletextpad=0.25, columnspacing=0.8)
    plt.subplots_adjust(left=0.10, right=0.97, top=0.96, bottom=0.20)
    cv.paste_mpl(fig, c2 + 12, r2_y + 50, col_w - 24, r2_h - 60)

    # 2C: Ranking Top 8 / Bottom 8
    cv.panel_title(c3, r2_y, col_w, "Peringkat Provinsi: 8 Tertinggi vs 8 Terendah (2023)", "Gap 21.46")
    fig, ax = plt.subplots(figsize=(5.85, 3.45), dpi=200)
    fig.patch.set_alpha(0); ax.set_facecolor("#FFFDF9")
    s_df = df.sort_values("indeks_pendidikan", ascending=False)
    rk = pd.concat([s_df.head(8), s_df.tail(8)]).reset_index(drop=True)
    y_pos = np.arange(len(rk))
    bcols = [C["yellow"] if i < 2 else (C["orange"] if i < 8 else (C["red"] if "Q4" in r["kuadran_pendidikan"] else C["taupe_lt"])) for i, r in rk.iterrows()]
    ax.barh(y_pos, rk["indeks_pendidikan"], height=0.68, color=bcols, zorder=3)
    ax.axvline(avg_edu, color=C["espresso"], linestyle="--", lw=1.1, zorder=4)
    ax.axhline(7.5, color=C["border"], linestyle=":", lw=1.1, zorder=2)
    ax.text(avg_edu + 0.5, 14.3, f"Rerata {avg_edu:.2f}", fontsize=7.1, fontweight="bold", color=C["espresso"],
            bbox=dict(boxstyle="round,pad=0.2", facecolor="#FEF3C7", edgecolor="#F59E0B", lw=0.8), zorder=5)
    for i, r in rk.iterrows():
        ax.text(r["indeks_pendidikan"] + 0.45, i, f"{r['indeks_pendidikan']:.2f}", va="center",
                fontsize=7.1, fontweight="bold", color=C["red"] if "Q4" in r["kuadran_pendidikan"] else C["ink"])
    ax.set_yticks(y_pos); ax.set_yticklabels([f"#{int(r.peringkat_indeks)} {r.provinsi}" for r in rk.itertuples()], fontsize=7.3, color=C["ink2"])
    ax.set_xlim(45, 81.5); ax.invert_yaxis()
    ax.set_xlabel("Indeks Pendidikan (Poin)", fontsize=7.6, color=C["ink2"], fontweight="semibold")
    ax.tick_params(axis="x", labelsize=7.3, colors=C["muted"]); ax.grid(axis="x", linestyle="--", color=C["grid"], zorder=0)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    plt.subplots_adjust(left=0.29, right=0.96, top=0.97, bottom=0.13)
    cv.paste_mpl(fig, c3 + 12, r2_y + 50, col_w - 24, r2_h - 60)

    # 3A: Warm Data-Bar Facility Matrix
    cv.panel_title(c1, r3_y, col_w, "Kesenjangan Sarana & Prasarana per Wilayah", "6 Wilayah")
    tx, ty, tw = c1 + 18, r3_y + 56, col_w - 36
    cols = [("Wilayah Kepulauan", 158), ("Air Bersih", 104), ("Toilet Layak", 104), ("Internet Siswa", 105), ("Ruang Baik", 106)]
    cv.gradient_rect(tx, ty, tw, 32, C["hdr_l"], C["hdr_m"], radius=7, angle="h")
    cx = tx
    for idx_c, (chdr, cw) in enumerate(cols):
        cv.text(cx + (10 if idx_c == 0 else cw / 2), ty + 16, chdr, size=9.2, color="#FDE68A", weight="bold", anchor="lm" if idx_c == 0 else "mm")
        cx += cw
    reg_cols = ["persentase_ketersediaan_air_bersih", "persentase_ketersediaan_toilet", "persentase_peserta_didik_5_24_mengakses_internet", "persentase_ruang_kelas_sma_baik"]
    for ri, (wname, row) in enumerate(reg_df.iterrows()):
        ry = ty + 38 + ri * 45
        if ri % 2 == 1:
            cv.rect(tx, ry, tw, 41, fill="#FFF8EE", radius=5)
        cv.line(tx, ry + 43, tx + tw, ry + 43)
        cv.text(tx + 10, ry + 20, wname.replace("Bali & Nusa Tenggara", "Bali & Nusra"), size=10,
                color=C["red"] if wname == "Maluku & Papua" else C["ink"], weight="bold" if wname in ("Jawa", "Maluku & Papua") else "semibold", anchor="lm")
        cx = tx + cols[0][1]
        for ci, col_k in enumerate(reg_cols):
            val, cw = float(row[col_k]), cols[ci + 1][1]
            bx, bw = cx + 10, cw - 20
            bcol = C["yellow"] if val >= 85 else (C["amber"] if val >= 72 else (C["orange"] if val >= 60 else C["red"]))
            cv.text(bx, ry + 11, f"{val:.1f}%", size=9.5, color=C["red"] if val < 60 else C["ink"], weight="bold", anchor="lm")
            cv.rect(bx, ry + 24, bw, 7.5, fill="#F1E4D1", radius=3.5)
            cv.rect(bx, ry + 24, bw * (val / 100.0), 7.5, fill=bcol, radius=3.5)
            cx += cw
    cv.rect(tx, r3_y + r3_h - 46, tw, 32, fill="#FEF3C7", outline="#F59E0B", outline_w=1, radius=7)
    cv.text(tx + 12, r3_y + r3_h - 30, "KBI vs KTI (p < 0.02): Toilet +11.0 pp • Internet +10.3 pp • Ruang Baik +9.8 pp • Air +7.2 pp", size=8.6, color=C["espresso"], weight="bold", anchor="lm")

    # 3B: Connected Dumbbell Correlation Audit
    cv.panel_title(c2, r3_y, col_w, "Audit Hubungan Infrastruktur (Korelasi ≠ Kausalitas)", "Uji Papua")
    fig, ax = plt.subplots(figsize=(5.85, 3.32), dpi=200)
    fig.patch.set_alpha(0); ax.set_facecolor("#FFFDF9")
    c_sub = corr_df[corr_df["kategori"].isin(["Infrastruktur Fisik", "Infrastruktur Digital", "Kapasitas Kelas", "Rasio Guru", "Partisipasi (Dekat Target HLS)"])].copy()
    c_sub = c_sub[c_sub["kolom"] != "apm_sma"].sort_values("pearson_r_edu", ascending=False).reset_index(drop=True)
    y_c = np.arange(len(c_sub))
    ax.axvline(0, color="#78716C", lw=0.9, zorder=1)
    for j, r in c_sub.iterrows():
        is_net = "Internet" in r["indikator"]
        ax.plot([r["pearson_r_tanpa_papua"], r["pearson_r_edu"]], [j, j], color=C["red"] if is_net else "#DEC8AC", lw=2.9 if is_net else 2.0, zorder=2)
        if is_net:
            ax.annotate("Anjlok tanpa Papua!\n(0.37 -> 0.10)", xy=(0.24, j), xytext=(0.55, j + 2.3), fontsize=6.4, fontweight="bold", color=C["red"], ha="left",
                        bbox=dict(boxstyle="round,pad=0.22", facecolor="#FEF2F2", edgecolor="#F87171", lw=0.8),
                        arrowprops=dict(arrowstyle="->", color=C["red"], lw=0.95, connectionstyle="arc3,rad=-0.18"), zorder=6)
    ax.scatter(c_sub["pearson_r_sma_completion"], y_c, s=50, marker="D", color=C["yellow"], edgecolors="#78350F", linewidths=0.75, label="r Penyelesaian SMA", zorder=3)
    ax.scatter(c_sub["pearson_r_tanpa_papua"], y_c, s=54, color="#FFFFFF", edgecolors=C["red"], linewidths=1.8, label="r Tanpa Papua (n=31)", zorder=4)
    ax.scatter(c_sub["pearson_r_edu"], y_c, s=64, color=C["orange"], edgecolors="#FFFFFF", linewidths=0.85, label="r Indeks Edu (n=32)", zorder=5)
    for j, r in c_sub.iterrows():
        v = r["pearson_r_edu"]
        px = max(v, r["pearson_r_sma_completion"]) + 0.045 if v >= 0 else min(v, r["pearson_r_tanpa_papua"]) - 0.045
        ax.text(px, j, f"r={v:+.2f}", va="center", ha="left" if v >= 0 else "right", fontsize=6.9, fontweight="bold", color=C["ink"])
    short_n = {
        "APS Usia 16-18 Tahun (%)": "APS 16-18* (Dekat HLS)", "Akses Air Bersih Sekolah (%)": "Air Bersih Sekolah",
        "Akses Internet Peserta Didik (%)": "Akses Internet Siswa", "Ruang Kelas Kondisi Baik (%)": "Ruang Kelas Baik",
        "Ketersediaan Toilet Layak (%)": "Toilet Layak", "Guru per 100 Siswa SMA": "Guru / 100 Siswa",
        "Ruang Kelas Rusak Berat (%)": "Ruang Rusak Berat", "Rasio Siswa per Ruang Kelas": "Siswa / Ruang Kelas",
    }
    ax.set_yticks(y_c); ax.set_yticklabels([short_n.get(x, x) for x in c_sub["indikator"]], fontsize=7.5, fontweight="semibold", color=C["ink2"])
    ax.set_xlim(-0.42, 0.92); ax.invert_yaxis()
    ax.set_xlabel("Koefisien Korelasi Pearson (r)", fontsize=7.6, color=C["ink2"], fontweight="semibold")
    ax.tick_params(axis="x", labelsize=7.3, colors=C["muted"]); ax.grid(axis="x", linestyle="--", color=C["grid"], zorder=0)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.12), ncol=3, frameon=False, fontsize=7.0, handletextpad=0.3, columnspacing=0.9)
    plt.subplots_adjust(left=0.31, right=0.96, top=0.88, bottom=0.13)
    cv.paste_mpl(fig, c2 + 12, r3_y + 50, col_w - 24, r3_h - 60)

    # 3C: Perbandingan KBI (Barat) vs KTI (Timur) — 2023 (matches live p1_kbi_kti_comp!)
    cv.panel_title(c3, r3_y, col_w, "Perbandingan KBI (Barat) vs KTI (Timur) — 2023", "p < 0.02")
    fig, ax = plt.subplots(figsize=(5.85, 3.32), dpi=200)
    fig.patch.set_alpha(0); ax.set_facecolor("#FFFDF9")
    k_sub = kbi_df[~kbi_df["kolom"].isin(["guru_per_100_siswa_sma", "rasio_siswa_per_ruang_kelas_sma"])].sort_values("selisih_kbi_kti", ascending=False).reset_index(drop=True)
    y_k, kh = np.arange(len(k_sub)), 0.36
    ax.barh(y_k - kh / 2, k_sub["rata_rata_kbi"], height=kh * 0.88, color=C["orange"], label="KBI (Barat, n=15)", zorder=3)
    ax.barh(y_k + kh / 2, k_sub["rata_rata_kti"], height=kh * 0.88, color=C["vermilion"], label="KTI (Timur, n=17)", zorder=3)
    for j, r in k_sub.iterrows():
        sig = "*" if r["signifikan_5pct"] == "Signifikan" else ""
        ax.text(r["rata_rata_kbi"] + 1.0, j - kh / 2, f"{r['rata_rata_kbi']:.1f}", va="center", fontsize=6.9, fontweight="bold", color=C["ink"])
        ax.text(r["rata_rata_kti"] + 1.0, j + kh / 2, f"{r['rata_rata_kti']:.1f}  (Δ+{r['selisih_kbi_kti']:.1f}{sig})", va="center", fontsize=6.7, color=C["muted"])
    k_lbls = [x.replace(" (%)", "").replace("Peserta Didik", "Siswa").replace("Ketersediaan ", "").replace("Tingkat ", "").replace("Kondisi ", "") for x in k_sub["indikator"]]
    ax.set_yticks(y_k); ax.set_yticklabels(k_lbls, fontsize=7.4, fontweight="semibold", color=C["ink2"])
    ax.set_xlim(0, 114); ax.invert_yaxis()
    ax.set_xlabel("Rata-Rata Skor / Persentase (2023)  •  *Signifikan (Welch t, α=5%)", fontsize=7.2, color=C["ink2"], fontweight="semibold")
    ax.tick_params(axis="x", labelsize=7.3, colors=C["muted"]); ax.grid(axis="x", linestyle="--", color=C["grid"], zorder=0)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.12), ncol=2, frameon=False, fontsize=7.3)
    plt.subplots_adjust(left=0.30, right=0.97, top=0.88, bottom=0.14)
    cv.paste_mpl(fig, c3 + 12, r3_y + 50, col_w - 24, r3_h - 60)

    out1 = cv.save(SHOT_DIR / "Page1_Kesenjangan_Infrastruktur.png")
    print(f"Saved Page 1 screenshot: {out1}")


def render_page2():
    cv = ShotCanvas()
    cv.fill_sunset_bg()
    cv.draw_header_chrome(slicer_boxes=[(1446, 4, 450, 74)], header_h=82)
    cv.text(24, 41, "SIMULASI PERUBAHAN INDEKS PENDIDIKAN TERHADAP PERUBAHAN ASPEK TERTENTU", size=22.0, color="#FFFFFF", weight="bold", anchor="lm")
    cv.draw_slicer_text(1446, 4, 450, 74, "PROVINSI", "Semua (Nasional — 32 Provinsi)", lbl_size=11.5, val_size=13.5)

    eq, base, rng = meta["formula_linear_exact"], meta["baseline_profile_2023"], meta["ranges_2023"]
    sim = {
        "persentase_ketersediaan_air_bersih": rng["persentase_ketersediaan_air_bersih"]["p75"],
        "rasio_siswa_per_ruang_kelas_sma": float(df["rasio_siswa_per_ruang_kelas_sma"].quantile(0.25)),
        "persentase_ruang_kelas_sma_baik": rng["persentase_ruang_kelas_sma_baik"]["p75"],
        "persentase_peserta_didik_5_24_mengakses_internet": rng["persentase_peserta_didik_5_24_mengakses_internet"]["p75"],
        "aps_usia_16_18_persen": rng["aps_usia_16_18_persen"]["p75"],
    }
    b_pred = eq["intercept"] + sum(eq["coefficients_raw_unit"][k] * base[k] for k in base)
    s_pred = eq["intercept"] + sum(eq["coefficients_raw_unit"][k] * sim[k] for k in sim)
    delta = s_pred - b_pred
    pct = delta / b_pred * 100.0
    d_inf = sum(eq["coefficients_raw_unit"][k] * (sim[k] - base[k]) for k in sim if k != "aps_usia_16_18_persen")
    d_aps = eq["coefficients_raw_unit"]["aps_usia_16_18_persen"] * (sim["aps_usia_16_18_persen"] - base["aps_usia_16_18_persen"])

    # Left Control Panel (x=24, w=474, y=94..1056) — light warm-gold 48px header + enlarged fonts!
    sx, sw = 24, 474
    cv.shadow_card(sx, 94, sw, 962, radius=11)
    cv.gradient_rect(sx + 1, 95, sw - 2, 48, "#FEF3C7", "#FCD34D", c1="#FDE68A", radius=10, angle="h")
    cv.line(sx + 1, 143, sx + sw - 1, 143, color="#E6BE73", width=1)
    cv.text(sx + 18, 119, "ASPEK PERUBAHAN SIMULASI", size=16.5, color="#000000", weight="bold", anchor="lm")

    for i, (lbl, key, mn, mx, unit, col, dlt) in enumerate([
        ("1. Akses Air Bersih Sekolah (%)", "persentase_ketersediaan_air_bersih", 65.5, 98.0, "%", C["orange"], "+5.2 pp"),
        ("2. Rasio Siswa per Ruang Kelas", "rasio_siswa_per_ruang_kelas_sma", 20.6, 32.2, "", C["orange"], "-1.2 sw"),
        ("3. Ruang Kelas Kondisi Baik (%)", "persentase_ruang_kelas_sma_baik", 43.0, 92.0, "%", C["amber"], "+7.0 pp"),
        ("4. Akses Internet Siswa (%)", "persentase_peserta_didik_5_24_mengakses_internet", 33.0, 92.5, "%", C["yellow"], "+7.7 pp"),
        ("5. Partisipasi APS Usia 16–18 (%)", "aps_usia_16_18_persen", 64.0, 91.5, "%", C["vermilion"], "+3.9 pp"),
    ]):
        sy = 152 + i * 179
        cv.shadow_card(36, sy, 450, 165, fill="#FFFBF4", outline="#EED3AF", radius=10, shadow_alpha=12, shadow_blur=6, shadow_dy=2)
        cv.rect(36, sy + 8, 5, 149, fill=col, radius=2.5)
        b_v, s_v, p10, p90 = base[key], sim[key], rng[key]["p10"], rng[key]["p90"]
        cv.text(50, sy + 16, lbl, size=14.0, color="#000000", weight="bold")
        cv.rect(50, sy + 48, 134, 40, fill="#FFF5E2", outline="#E8C696", outline_w=1, radius=6)
        cv.text(117, sy + 68, f"{s_v:.1f}{unit}", size=17.0, color="#000000", weight="bold", anchor="mm")
        cv.pill(194, sy + 57, dlt, bg=C["amber_bg"], fg=C["amber_dk"], size=9.2, pad_x=8, pad_y=3)
        tx0, tx1, ty = 52, 366, sy + 118
        span = tx1 - tx0
        cv.rect(tx0, ty - 4.5, span, 9, fill="#EFE0C9", radius=4.5)
        px10, px90 = tx0 + ((p10 - mn) / (mx - mn)) * span, tx0 + ((p90 - mn) / (mx - mn)) * span
        cv.rect(px10, ty - 4.5, max(2, px90 - px10), 9, fill=col, fill_alpha=55, radius=3)
        bx, sxp = tx0 + ((b_v - mn) / (mx - mn)) * span, tx0 + ((s_v - mn) / (mx - mn)) * span
        cv.rect(min(bx, sxp), ty - 4.5, max(3, abs(sxp - bx)), 9, fill=col, radius=4.5)
        cv.line(bx, ty - 10, bx, ty + 10, color=C["espresso"], width=2.0)
        cv.circle(sxp, ty, 9.5, fill="#FFFFFF", outline=C["orange_dk"] if col in (C["yellow"], C["amber"]) else col, outline_w=3.0)
        cv.text(tx0, ty + 18, f"Min {mn:.1f}", size=8.6, color=C["muted"])
        cv.text((tx0 + tx1) / 2, ty + 18, f"P10–P90: {p10:.0f}–{p90:.0f}", size=8.2, color="#9C8470", anchor="ma")
        cv.text(tx1, ty + 18, f"Max {mx:.1f}", size=8.6, color=C["muted"], anchor="ra")
        # Non-overlapping Nilai Aktif badge (x=380, w=102)
        vx, vw = 380, 102
        cv.gradient_rect(vx, sy + 14, vw, 137, "#FFF8E7", "#FDE8C4", radius=9, angle="v", outline="#EBC790", outline_w=1)
        cv.text(vx + vw / 2, sy + 36, "Nilai Aktif", size=10.6, color="#000000", weight="bold", anchor="mm")
        cv.text(vx + vw / 2, sy + 80, f"{s_v:.1f}{unit}", size=20.5, color="#000000", weight="bold", anchor="mm")
        cv.line(vx + 12, sy + 108, vx + vw - 12, sy + 108, color="#E8CFA5")
        cv.text(vx + vw / 2, sy + 126, f"Base {b_v:.1f}{unit}", size=8.5, color=C["amber_dk"], weight="semibold", anchor="mm")

    # Right Top 4 KPI Outcome Cards (matching warm golden-amber hero card + black text!)
    rx, kw = 514, (1382 - 3 * 16) / 4.0
    for i, (lbl, val, pt, ref, pbg, pfg, vc, ik, is_hero) in enumerate([
        ("INDEKS BASELINE (MODEL 2023)", f"{b_pred:.2f}", "Aktual 66.71", "Profil: Nasional (32 Prov)", "#F5E9D6", C["ink2"], "#000000", "base", False),
        ("PREDIKSI INDEKS SIMULASI", f"{s_pred:.2f}", "Target P75", "Ridge α=8.0 • MAE ±2.12", "#FFFBEB", "#B45309", "#000000", "target", True),
        ("PERUBAHAN PREDIKSI (Δ POIN)", f"+{delta:.2f} poin", f"Infra +{d_inf:.2f}", f"APS 16–18: +{d_aps:.2f}", C["orange_bg"], C["orange_dk"], "#000000", "up", False),
        ("PERUBAHAN PERSENTASE (%)", f"+{pct:.2f}%", "LOOCV R² 0.601", "Estimasi Non-Kausal", C["amber_bg"], C["amber_dk"], "#000000", "pct", False),
    ]):
        kx = rx + i * (kw + 16)
        if is_hero:
            cv.shadow_card(kx, 94, kw, 124, fill="#FEF08A", outline="#D97706", radius=11, shadow_alpha=28, shadow_blur=14, shadow_dy=4)
            cv.gradient_rect(kx, 94, kw, 124, "#FFF5C0", "#FBC846", c1="#FDE07A", radius=11, angle="diag",
                             outline="#D97706", outline_w=1.5,
                             inner_arcs=[(kw - 16, 22, 56, "#FFFFFF", 95, 1.2), (kw - 16, 22, 92, "#B45309", 30, 1.0)])
            cv.draw_kpi_icon(kx + kw - 28, 126, ik, bg_hex="#FFFBEB", fg_hex="#B45309", box_r=15, outline_hex="#D97706")
            cv.text(kx + 16, 108, lbl, size=9.2, color="#000000", weight="bold")
            cv.text(kx + 16, 148, val, size=30, color="#000000", weight="bold", anchor="lm")
            pw, _ = cv.pill(kx + 16, 184, pt, bg=pbg, fg=pfg, size=8.4, pad_x=8, outline="#D97706")
            cv.text(kx + 16 + pw + 7, 195, ref, size=8.4, color="#000000", anchor="lm")
        else:
            cv.shadow_card(kx, 94, kw, 124, radius=11, shadow_blur=10, shadow_dy=3)
            cv.gradient_rect(kx + 10, 95, kw - 20, 4, C["yellow"], C["orange"], radius=2, angle="h")
            cv.rect(kx + 1, 178, kw - 2, 39, fill="#FFF8EE", radius=10)
            cv.line(kx + 1, 178, kx + kw - 1, 178)
            cv.draw_kpi_icon(kx + kw - 28, 126, ik, bg_hex=C["amber_bg"], fg_hex=C["orange_dk"], box_r=15)
            cv.text(kx + 16, 108, lbl, size=9.2, color="#000000", weight="bold")
            cv.text(kx + 16, 148, val, size=27, color=vc, weight="bold", anchor="lm")
            pw, _ = cv.pill(kx + 14, 185, pt, bg=pbg, fg=pfg, size=8.4)
            cv.text(kx + 14 + pw + 7, 196, ref, size=8.4, color="#000000", anchor="lm")

    # Aligned 2x2 Right Panels
    cL, cR, cw2, m_y, m_h, b_y, b_h = 514, 1213, 683, 234, 404, 654, 402
    for cx in (cL, cR):
        cv.draw_panel_shell(cx, m_y, cw2, m_h)
        cv.draw_panel_shell(cx, b_y, cw2, b_h)

    # Middle-Left: Scenarios
    cv.panel_title(cL, m_y, cw2, "Perbandingan Dampak Skenario Peningkatan (+Δ Poin)", "Aktif: P75")
    fig, ax = plt.subplots(figsize=(6.55, 3.32), dpi=200)
    fig.patch.set_alpha(0); ax.set_facecolor("#FFFDF9")
    sc_plot = scen_df.sort_values("perubahan_poin", ascending=False).reset_index(drop=True)
    y_s = np.arange(len(sc_plot))
    for j, r in sc_plot.iterrows():
        if "Terpadu Infra + APS" in r["skenario"]:
            ax.axhspan(j - 0.44, j + 0.44, color="#FEF3C7", alpha=0.92, zorder=0)
    ax.barh(y_s, sc_plot["kontribusi_infrastruktur"], height=0.62, color=C["orange"], label="Infrastruktur Murni (+Poin)", zorder=3)
    ax.barh(y_s, sc_plot["kontribusi_partisipasi_aps"], left=sc_plot["kontribusi_infrastruktur"], height=0.62, color=C["vermilion"], label="Partisipasi APS 16–18 (+Poin)", zorder=3)
    for j, r in sc_plot.iterrows():
        is_act = "Terpadu Infra + APS" in r["skenario"]
        ax.text(r["perubahan_poin"] + 0.18, j, f"+{r['perubahan_poin']:.2f}" + ("  [Aktif]" if is_act else ""), va="center", fontsize=7.5, fontweight="bold", color=C["amber_dk"] if is_act else C["ink"])
    short_sc = [s.split(". ", 1)[1].replace("Akselerasi Papua -> Rata-Rata Nasional", "Papua -> Rerata Nasional").replace("Paket Terpadu Infra + APS Kuartil Atas (P75)", "Paket Terpadu P75 (Infra + APS)").replace("Paket Infrastruktur Kuartil Atas (P75)", "Paket Infrastruktur P75").replace("Rehabilitasi Ruang Kelas Baik", "Ruang Kelas Baik").replace("Perluasan Akses Internet", "Akses Internet").replace("Kurangi Kepadatan Kelas", "Kepadatan Kelas") for s in sc_plot["skenario"]]
    ax.set_yticks(y_s); ax.set_yticklabels(short_sc, fontsize=7.6, fontweight="semibold", color=C["ink2"])
    ax.set_xlim(0, 12.2); ax.invert_yaxis(); ax.set_xlabel("Prediksi Peningkatan Indeks (+Δ Poin)", fontsize=7.7, color=C["ink2"], fontweight="semibold")
    ax.tick_params(axis="x", labelsize=7.4, colors=C["muted"]); ax.grid(axis="x", linestyle="--", color=C["grid"], zorder=0)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.12), ncol=2, frameon=False, fontsize=7.5)
    plt.subplots_adjust(left=0.35, right=0.96, top=0.89, bottom=0.13)
    cv.paste_mpl(fig, cL + 12, m_y + 50, cw2 - 24, m_h - 60)

    # Middle-Right: Feature Sensitivity
    cv.panel_title(cR, m_y, cw2, "Sensitivitas Fitur Model Ridge & Efek Langkah Realistis", "VIF < 3.6")
    fig, ax = plt.subplots(figsize=(6.55, 3.32), dpi=200)
    fig.patch.set_alpha(0); ax.set_facecolor("#FFFDF9")
    fi_plot = fi_df.sort_values("efek_1sd_positif", ascending=False).reset_index(drop=True)
    y_f, fh = np.arange(len(fi_plot)), 0.34
    ax.barh(y_f - fh / 2, fi_plot["efek_1sd_positif"], height=fh * 0.88, color=[C["vermilion"] if "Partisipasi" in c else C["orange"] for c in fi_plot["kategori"]], label="Efek +1 SD Favorable (+Poin)", zorder=3)
    ax.barh(y_f + fh / 2, fi_plot["efek_langkah_realistis"], height=fh * 0.88, color=C["yellow"], label="Langkah Realistis (+5/+10 pp, -2 sw)", zorder=3)
    for j, r in fi_plot.iterrows():
        ax.text(r["efek_1sd_positif"] + 0.05, j - fh / 2, f"+{r['efek_1sd_positif']:.2f}  (Perm R² {r['perm_importance_r2']:.2f})", va="center", fontsize=7.4, fontweight="bold", color=C["ink"])
        ax.text(r["efek_langkah_realistis"] + 0.05, j + fh / 2, f"+{r['efek_langkah_realistis']:.2f}  ({r['skenario_langkah']})", va="center", fontsize=7.2, color=C["muted"])
    fi_lbls = [x.replace("Akses Air Bersih Sekolah (%)", "Air Bersih Sekolah").replace("Rasio Siswa per Ruang Kelas", "Kepadatan Kelas (-)").replace("Ruang Kelas Kondisi Baik (%)", "Ruang Kelas Baik").replace("Akses Internet Peserta Didik (%)", "Akses Internet Siswa").replace("APS Usia 16-18 Tahun (%)", "APS 16–18 (Non-Fisik)") for x in fi_plot["indikator"]]
    ax.set_yticks(y_f); ax.set_yticklabels(fi_lbls, fontsize=8.0, fontweight="semibold", color=C["ink2"])
    ax.set_xlim(0, 3.35); ax.invert_yaxis(); ax.set_xlabel("Sensitivitas Prediksi Indeks (+Poin)", fontsize=7.7, color=C["ink2"], fontweight="semibold")
    ax.tick_params(axis="x", labelsize=7.4, colors=C["muted"]); ax.grid(axis="x", linestyle="--", color=C["grid"], zorder=0)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.12), ncol=2, frameon=False, fontsize=7.5)
    plt.subplots_adjust(left=0.27, right=0.96, top=0.89, bottom=0.13)
    cv.paste_mpl(fig, cR + 12, m_y + 50, cw2 - 24, m_h - 60)

    # Bottom-Left: Full-Height Matriks Prioritas Evaluasi ONLY (audit table removed!)
    cv.panel_title(cL, b_y, cw2, "Matriks Prioritas Evaluasi", "Ridge α=8")
    tx, ty, tw = cL + 18, b_y + 58, cw2 - 36
    cols = [("#", 28), ("Indikator Evaluasi", 172), ("Kategori", 108), ("Target Uji", 96), ("Δ Poin", 102), ("Perm R²", 74), ("VIF", 67)]
    cv.rect(tx, ty, tw, 36, fill="#FDE68A", radius=6)
    cx = tx
    for ic, (chdr, cw) in enumerate(cols):
        cv.text(cx + (8 if ic in (0, 1, 2) else cw / 2), ty + 18, chdr, size=9.8, color="#000000", weight="bold", anchor="lm" if ic in (0, 1, 2) else "mm")
        cx += cw
    for idx, r in fi_plot.iterrows():
        ry = ty + 40 + idx * 56
        if idx % 2 == 1:
            cv.rect(tx, ry, tw, 52, fill="#FFF8EE", radius=4)
        cv.line(tx, ry + 54, tx + tw, ry + 54)
        vals = [f"{idx+1}", fi_lbls[idx], r["kategori"].replace("Infrastruktur ", "Infra ").replace(" (Non-Fisik)", "*"),
                r["skenario_langkah"], f"+{r['efek_langkah_realistis']:.2f}", f"{r['perm_importance_r2']:.3f}", f"{r['vif']:.2f}"]
        cx = tx
        for ic, (vt, (_, cw)) in enumerate(zip(vals, cols)):
            if ic == 4:
                bx, bw = cx + 10, cw - 20
                cv.rect(bx, ry + 32, bw, 6.5, fill="#F1E4D1", radius=3)
                cv.rect(bx, ry + 32, bw * (r["efek_langkah_realistis"] / 2.0), 6.5, fill=C["orange"], radius=3)
                cv.text(bx, ry + 18, vt, size=10.2, color=C["orange_dk"], weight="bold", anchor="lm")
            elif ic == 6:
                cv.pill(cx + 10, ry + 15, vt, bg=C["amber_bg"] if r["vif"] < 2.5 else C["orange_bg"], fg=C["amber_dk"] if r["vif"] < 2.5 else C["orange_dk"], size=9.2, pad_x=9, pad_y=3)
            else:
                cv.text(cx + (8 if ic in (0, 1, 2) else cw / 2), ry + 26, vt, size=10.0, color="#000000",
                        weight="bold" if ic == 0 else ("semibold" if ic == 1 else "regular"), anchor="lm" if ic in (0, 1, 2) else "mm")
            cx += cw

    # Bottom-Right: Live Baseline vs Simulasi Aktif per Indikator (matches live p2_sim_vs_base!)
    cv.panel_title(cR, b_y, cw2, "Perbandingan Live: Baseline vs Simulasi Aktif per Indikator", "DAX Live")
    fig, ax = plt.subplots(figsize=(6.55, 3.30), dpi=200)
    fig.patch.set_alpha(0); ax.set_facecolor("#FFFDF9")
    sim_rows = [
        ("Akses Air Bersih (%)", base["persentase_ketersediaan_air_bersih"], sim["persentase_ketersediaan_air_bersih"]),
        ("APS Usia 16-18 (%)", base["aps_usia_16_18_persen"], sim["aps_usia_16_18_persen"]),
        ("Akses Internet Siswa (%)", base["persentase_peserta_didik_5_24_mengakses_internet"], sim["persentase_peserta_didik_5_24_mengakses_internet"]),
        ("Ruang Kelas Baik (%)", base["persentase_ruang_kelas_sma_baik"], sim["persentase_ruang_kelas_sma_baik"]),
        ("Siswa per Ruang Kelas", base["rasio_siswa_per_ruang_kelas_sma"], sim["rasio_siswa_per_ruang_kelas_sma"]),
    ]
    y_b, bh = np.arange(len(sim_rows)), 0.34
    ax.barh(y_b - bh / 2, [r[1] for r in sim_rows], height=bh * 0.88, color=C["orange"], label="Baseline 2023", zorder=3)
    ax.barh(y_b + bh / 2, [r[2] for r in sim_rows], height=bh * 0.88, color=C["vermilion"], label="Simulasi Aktif (P75)", zorder=3)
    for j, (_, bv, sv) in enumerate(sim_rows):
        ax.text(bv + 1.0, j - bh / 2, f"{bv:.1f}", va="center", fontsize=7.5, color=C["ink"])
        ax.text(sv + 1.0, j + bh / 2, f"{sv:.1f}  ({sv - bv:+.1f})", va="center", fontsize=7.5, fontweight="bold", color=C["ink"])
    ax.set_yticks(y_b); ax.set_yticklabels([r[0] for r in sim_rows], fontsize=8.0, fontweight="semibold", color=C["ink2"])
    ax.set_xlim(0, 112); ax.invert_yaxis()
    ax.set_xlabel("Nilai Indikator (% atau Rasio Siswa/Kelas)", fontsize=7.7, color=C["ink2"], fontweight="semibold")
    ax.tick_params(axis="x", labelsize=7.4, colors=C["muted"]); ax.grid(axis="x", linestyle="--", color=C["grid"], zorder=0)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.12), ncol=2, frameon=False, fontsize=7.6)
    plt.subplots_adjust(left=0.28, right=0.96, top=0.89, bottom=0.13)
    cv.paste_mpl(fig, cR + 12, b_y + 50, cw2 - 24, b_h - 60)

    out2 = cv.save(SHOT_DIR / "Page2_Simulasi_WhatIf_ML.png")
    print(f"Saved Page 2 screenshot: {out2}")


if __name__ == "__main__":
    render_page1()
    render_page2()
