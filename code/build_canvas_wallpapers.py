"""
Generates publication-grade 1920x1080 Power BI Canvas Wallpapers (2x supersampled -> LANCZOS)
for BOTH pages of DAC_PriaSolo_Redesigned (Option A — Rich Warm Corporate Sunset-Apricot Edition):
  - CanvasWallpaper_Page1.png
  - CanvasWallpaper_Page2.png

All visual containers in PBIR sit transparently on top of these wallpapers at exact 12-column
grid coordinates, keeping Power BI rendering ultra-fast while achieving studio-level visual depth.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT_DIR = Path(r"C:\Windows\Fonts")

C = {
    "bg_tl": "#FFF1D6",
    "bg_mid": "#FDE3BE",
    "bg_br": "#F7CCA0",
    "hdr_l": "#3A130A",
    "hdr_m": "#8C240E",
    "hdr_r": "#D96614",
    "card": "#FFFEFC",
    "border": "#ECCFA8",
    "grid": "#F3E6D3",
    "yellow": "#F7BF0C",
    "amber": "#F39E12",
    "amber_dk": "#B45309",
    "amber_bg": "#FEF3C7",
    "orange": "#ED7B16",
    "orange_dk": "#C2510A",
    "vermilion": "#C0321B",
    "red": "#94140C",
    "red_bg": "#FEE2E2",
}


def hex_rgb(h: str):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hex_rgba(h: str, alpha: int = 255):
    r, g, b = hex_rgb(h)
    return (r, g, b, alpha)


class WallpaperCanvas:
    def __init__(self, w=1920, h=1080, scale=2):
        self.w = w
        self.h = h
        self.s = scale
        self.img = Image.new("RGBA", (w * scale, h * scale), hex_rgba(C["bg_mid"], 255))
        self.draw = ImageDraw.Draw(self.img, "RGBA")
        self._fonts = {}

    def font(self, size=14, bold=True):
        key = (size, bold)
        if key not in self._fonts:
            for candidate in ["segoeuib.ttf" if bold else "segoeui.ttf", "bahnschrift.ttf", "arialbd.ttf" if bold else "arial.ttf"]:
                p = FONT_DIR / candidate
                if p.exists():
                    self._fonts[key] = ImageFont.truetype(str(p), int(round(size * self.s)))
                    break
        return self._fonts[key]

    def fill_sunset_bg(self):
        W, H = self.w * self.s, self.h * self.s
        gw, gh = 480, 270
        yy, xx = np.mgrid[0:gh, 0:gw]
        t = 0.58 * (xx / (gw - 1)) + 0.42 * (yy / (gh - 1))
        rgb0 = np.array(hex_rgb(C["bg_tl"]), dtype=np.float32)
        rgb1 = np.array(hex_rgb(C["bg_mid"]), dtype=np.float32)
        rgb2 = np.array(hex_rgb(C["bg_br"]), dtype=np.float32)
        t1 = np.clip(t * 2.0, 0, 1)[..., None]
        t2 = np.clip((t - 0.5) * 2.0, 0, 1)[..., None]
        arr = np.where((t < 0.5)[..., None], rgb0 * (1 - t1) + rgb1 * t1, rgb1 * (1 - t2) + rgb2 * t2)
        self.img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").resize((W, H), Image.Resampling.BICUBIC).convert("RGBA")

        # Ambient radial sunburst glow orbs
        orb = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
        od = ImageDraw.Draw(orb, "RGBA")
        for cx, cy, rad, col, alpha in [
            (1720, 140, 420, "#F7BF0C", 74),
            (220, 940, 460, "#ED7B16", 56),
            (960, 540, 520, "#FFF7E6", 86),
        ]:
            sx, sy, sr = cx * gw / self.w, cy * gh / self.h, rad * gw / self.w
            od.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=hex_rgba(col, alpha))
        orb = orb.filter(ImageFilter.GaussianBlur(radius=42)).resize((W, H), Image.Resampling.BICUBIC)
        self.img.alpha_composite(orb)
        self.draw = ImageDraw.Draw(self.img, "RGBA")

        # Subtle warm amber dot-matrix texture
        s = self.s
        fc = hex_rgba("#B45309", 18)
        for gx in range(14, self.w, 28):
            for gy in range(14, self.h, 28):
                self.draw.ellipse([(gx - 1.1) * s, (gy - 1.1) * s, (gx + 1.1) * s, (gy + 1.1) * s], fill=fc)

        # Delicate concentric topographic contour rings in margins
        for cx, cy, r0, cnt, step, col, alpha, lw in [
            (1880, 1020, 140, 5, 68, "#C2510A", 22, 1.1),
            (60, 160, 120, 4, 62, "#D97706", 20, 1.0),
        ]:
            oc = hex_rgba(col, alpha)
            for k in range(cnt):
                r = r0 + k * step
                self.draw.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], outline=oc, width=max(1, int(lw * s)))

    def rect(self, x, y, w, h, fill=None, outline=None, outline_w=1, radius=0, fill_alpha=255, outline_alpha=255):
        s = self.s
        box = [int(round(x * s)), int(round(y * s)), int(round((x + w) * s)), int(round((y + h) * s))]
        fc = hex_rgba(fill, fill_alpha) if isinstance(fill, str) else fill
        oc = hex_rgba(outline, outline_alpha) if isinstance(outline, str) else outline
        if radius > 0:
            self.draw.rounded_rectangle(box, radius=int(round(radius * s)), fill=fc, outline=oc, width=int(round(outline_w * s)) if oc else 0)
        else:
            self.draw.rectangle(box, fill=fc, outline=oc, width=int(round(outline_w * s)) if oc else 0)

    def gradient_rect(self, x, y, w, h, c0, c2, c1=None, radius=0, angle="h", outline=None, outline_w=1, inner_arcs=None):
        s = self.s
        pw, ph = max(2, int(round(w * s))), max(2, int(round(h * s)))
        gw, gh = min(pw, 320), min(ph, 180)
        yy, xx = np.mgrid[0:gh, 0:gw]
        if angle == "v":
            t = yy / max(1, gh - 1)
        elif angle == "diag":
            t = 0.65 * (xx / max(1, gw - 1)) + 0.35 * (yy / max(1, gh - 1))
        else:
            t = xx / max(1, gw - 1)
        rgb0 = np.array(hex_rgb(c0), dtype=np.float32)
        rgb2 = np.array(hex_rgb(c2), dtype=np.float32)
        if c1:
            rgb1 = np.array(hex_rgb(c1), dtype=np.float32)
            t1 = np.clip(t * 2.0, 0, 1)[..., None]
            t2 = np.clip((t - 0.5) * 2.0, 0, 1)[..., None]
            arr = np.where((t < 0.5)[..., None], rgb0 * (1 - t1) + rgb1 * t1, rgb1 * (1 - t2) + rgb2 * t2)
        else:
            arr = rgb0 * (1 - t[..., None]) + rgb2 * t[..., None]
        gimg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").resize((pw, ph), Image.Resampling.BICUBIC).convert("RGBA")
        if inner_arcs:
            al = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
            ad = ImageDraw.Draw(al, "RGBA")
            for acx, acy, ar, acol, aalpha, alw in inner_arcs:
                ad.ellipse([(acx - ar) * s, (acy - ar) * s, (acx + ar) * s, (acy + ar) * s],
                           outline=hex_rgba(acol, aalpha), width=max(1, int(alw * s)))
            gimg.alpha_composite(al)
        mask = Image.new("L", (pw, ph), 0)
        md = ImageDraw.Draw(mask)
        if radius > 0:
            md.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=int(round(radius * s)), fill=255)
        else:
            md.rectangle([0, 0, pw - 1, ph - 1], fill=255)
        gimg.putalpha(mask)
        self.img.alpha_composite(gimg, (int(round(x * s)), int(round(y * s))))
        self.draw = ImageDraw.Draw(self.img, "RGBA")
        if outline:
            self.rect(x, y, w, h, fill=None, outline=outline, outline_w=outline_w, radius=radius)

    def shadow_card(self, x, y, w, h, fill=C["card"], outline=C["border"], radius=11, shadow_alpha=24, shadow_blur=12, shadow_dy=4, shadow_color="#7C2D12"):
        s = self.s
        pad = int((shadow_blur + abs(shadow_dy) + 6) * s)
        sw = int(round(w * s)) + 2 * pad
        sh = int(round(h * s)) + 2 * pad
        sh_img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh_img, "RGBA")
        sd.rounded_rectangle(
            [pad, pad + int(shadow_dy * s), pad + int(round(w * s)), pad + int(round((h + shadow_dy) * s))],
            radius=int(round(radius * s)), fill=hex_rgba(shadow_color, shadow_alpha),
        )
        sh_img = sh_img.filter(ImageFilter.GaussianBlur(radius=shadow_blur * s))
        self.img.alpha_composite(sh_img, (int(round(x * s)) - pad, int(round(y * s)) - pad))
        self.draw = ImageDraw.Draw(self.img, "RGBA")
        self.rect(x, y, w, h, fill=fill, outline=outline, outline_w=1, radius=radius)

    def line(self, x0, y0, x1, y1, color=C["grid"], width=1):
        s = self.s
        self.draw.line([(x0 * s, y0 * s), (x1 * s, y1 * s)], fill=hex_rgba(color, 255), width=max(1, int(round(width * s))))

    def draw_kpi_icon(self, cx, cy, kind: str, bg_hex=C["amber_bg"], fg_hex=C["orange_dk"], box_r=15, outline_hex="#F5D0A9"):
        s = self.s
        self.rect(cx - box_r, cy - box_r, box_r * 2, box_r * 2, fill=bg_hex, outline=outline_hex, outline_w=1, radius=8)
        fc = hex_rgba(fg_hex, 255)
        lw = max(2, int(round(1.8 * s)))
        if kind == "edu":
            pts = [(cx * s, (cy - 7) * s), ((cx + 9) * s, (cy - 2.5) * s), (cx * s, (cy + 2) * s), ((cx - 9) * s, (cy - 2.5) * s)]
            self.draw.polygon(pts, fill=fc)
            self.draw.arc([(cx - 5.5) * s, (cy - 1) * s, (cx + 5.5) * s, (cy + 7.5) * s], 0, 180, fill=fc, width=lw)
            self.draw.line([((cx + 7.5) * s, (cy - 1.5) * s), ((cx + 7.5) * s, (cy + 5.5) * s)], fill=fc, width=lw)
        elif kind == "gap":
            self.draw.line([((cx - 7) * s, cy * s), ((cx + 7) * s, cy * s)], fill=fc, width=lw)
            self.draw.line([((cx - 3.5) * s, (cy - 4) * s), ((cx - 7.5) * s, cy * s), ((cx - 3.5) * s, (cy + 4) * s)], fill=fc, width=lw)
            self.draw.line([((cx + 3.5) * s, (cy - 4) * s), ((cx + 7.5) * s, cy * s), ((cx + 3.5) * s, (cy + 4) * s)], fill=fc, width=lw)
        elif kind == "alert":
            pts = [(cx * s, (cy - 7.5) * s), ((cx + 8) * s, (cy + 6.5) * s), ((cx - 8) * s, (cy + 6.5) * s)]
            self.draw.polygon(pts, outline=fc, width=lw)
            self.draw.line([(cx * s, (cy - 2.5) * s), (cx * s, (cy + 2.2) * s)], fill=fc, width=lw)
            self.draw.ellipse([(cx - 1.2) * s, (cy + 3.5) * s, (cx + 1.2) * s, (cy + 5.9) * s], fill=fc)
        elif kind == "sma":
            self.draw.ellipse([(cx - 6.5) * s, (cy - 6.5) * s, (cx + 6.5) * s, (cy + 6.5) * s], outline=fc, width=lw)
            self.draw.line([((cx - 3.2) * s, (cy + 0.2) * s), ((cx - 0.6) * s, (cy + 3.0) * s), ((cx + 3.8) * s, (cy - 2.6) * s)], fill=fc, width=lw)
        elif kind == "room":
            self.draw.rectangle([(cx - 7) * s, (cy - 3) * s, (cx + 7) * s, (cy + 6.5) * s], outline=fc, width=lw)
            self.draw.line([((cx - 8.5) * s, (cy - 3) * s), (cx * s, (cy - 8) * s), ((cx + 8.5) * s, (cy - 3) * s)], fill=fc, width=lw)
            self.draw.rectangle([(cx - 2) * s, (cy + 1) * s, (cx + 2) * s, (cy + 6.5) * s], fill=fc)
        elif kind == "net":
            self.draw.arc([(cx - 8.5) * s, (cy - 6) * s, (cx + 8.5) * s, (cy + 10) * s], 215, 325, fill=fc, width=lw)
            self.draw.arc([(cx - 5.2) * s, (cy - 2.2) * s, (cx + 5.2) * s, (cy + 7.5) * s], 215, 325, fill=fc, width=lw)
            self.draw.ellipse([(cx - 1.8) * s, (cy + 3.2) * s, (cx + 1.8) * s, (cy + 6.8) * s], fill=fc)
        elif kind == "base":
            for dy in (-4.5, 0, 4.5):
                self.draw.line([((cx - 6.5) * s, (cy + dy) * s), ((cx + 6.5) * s, (cy + dy) * s)], fill=fc, width=lw)
        elif kind == "target":
            self.draw.ellipse([(cx - 7) * s, (cy - 7) * s, (cx + 7) * s, (cy + 7) * s], outline=fc, width=lw)
            self.draw.ellipse([(cx - 3.5) * s, (cy - 3.5) * s, (cx + 3.5) * s, (cy + 3.5) * s], outline=fc, width=lw)
            self.draw.ellipse([(cx - 1.4) * s, (cy - 1.4) * s, (cx + 1.4) * s, (cy + 1.4) * s], fill=fc)
        elif kind == "up":
            self.draw.line([((cx - 7) * s, (cy + 4.5) * s), ((cx - 1.5) * s, (cy - 0.5) * s), ((cx + 1.5) * s, (cy + 2) * s), ((cx + 7) * s, (cy - 5) * s)], fill=fc, width=lw)
            self.draw.line([((cx + 2.5) * s, (cy - 5) * s), ((cx + 7) * s, (cy - 5) * s), ((cx + 7) * s, (cy - 0.5) * s)], fill=fc, width=lw)
        elif kind == "pct":
            for bx, bh in [(-5.5, 5), (-0.5, 9), (4.5, 13)]:
                self.draw.rectangle([(cx + bx - 1.5) * s, (cy + 6.5 - bh) * s, (cx + bx + 1.5) * s, (cy + 6.5) * s], fill=fc)

    def draw_header_chrome(self, slicer_boxes: list[tuple], header_h: int = 78):
        # Deep Burnt-Orange Executive Header + 3.5px Gold->Orange hairline + dark slicer backing (NO PS logo!)
        self.gradient_rect(0, 0, 1920, header_h, C["hdr_l"], C["hdr_r"], c1=C["hdr_m"], angle="h",
                           inner_arcs=[(1850, -10, 120, "#FDE68A", 38, 1.2), (1850, -10, 180, "#FDE68A", 22, 1.0), (150, 90, 125, "#FDE68A", 22, 1.0)])
        self.gradient_rect(0, header_h, 1920, 3.5, C["yellow"], C["orange"], angle="h")
        for sx, sy, sw, sh in slicer_boxes:
            self.rect(sx, sy, sw, sh, fill="#2A0E07", fill_alpha=215, outline=C["yellow"], outline_alpha=220, outline_w=1.2, radius=8)

    def draw_panel_shell(self, x, y, w, h):
        self.shadow_card(x, y, w, h, fill=C["card"], outline=C["border"], radius=11, shadow_alpha=24, shadow_blur=12, shadow_dy=4)
        self.gradient_rect(x + 1, y + 1, w - 2, 42, "#FFF7EA", "#FFFDF9", radius=10, angle="v")
        self.gradient_rect(x + 12, y + 11, 4, 22, C["yellow"], C["orange"], radius=2, angle="v")
        self.line(x + 12, y + 43, x + w - 12, y + 43, color=C["grid"], width=1)

    def save(self, out_path: Path):
        out_path.parent.mkdir(parents=True, exist_ok=True)
        final = self.img.convert("RGB").resize((self.w, self.h), Image.Resampling.LANCZOS)
        final.save(out_path, "PNG", optimize=True)
        return out_path


def generate_wallpapers(out_dir: Path):
    """Generates CanvasWallpaper_Page1.png and CanvasWallpaper_Page2.png into out_dir."""
    # --- PAGE 1 WALLPAPER ---
    p1 = WallpaperCanvas()
    p1.fill_sunset_bg()
    p1.draw_header_chrome(slicer_boxes=[(1432, 11, 224, 58), (1672, 11, 224, 58)])

    kpi_w = (1872 - 5 * 16) / 6.0  # 298.67
    p1_kpi_styles = [
        ("edu", C["yellow"], C["orange"], False),
        ("gap", C["amber"], C["orange"], False),
        ("alert", C["vermilion"], C["red"], True),
        ("sma", C["orange"], C["amber"], False),
        ("room", C["amber"], C["orange"], False),
        ("net", C["orange"], C["vermilion"], False),
    ]
    for i, (ik, g0, g1, is_alert) in enumerate(p1_kpi_styles):
        kx = 24 + i * (kpi_w + 16)
        p1.shadow_card(kx, 94, kpi_w, 114, fill=C["card"], outline=C["border"], radius=11, shadow_alpha=24, shadow_blur=10, shadow_dy=3)
        p1.gradient_rect(kx + 10, 95, kpi_w - 20, 4, g0, g1, radius=2, angle="h")
        p1.rect(kx + 1, 170, kpi_w - 2, 37, fill="#FFF8EE", radius=10)
        p1.line(kx + 1, 170, kx + kpi_w - 1, 170, color=C["grid"], width=1)
        p1.draw_kpi_icon(kx + kpi_w - 27, 127, ik, bg_hex=C["red_bg"] if is_alert else C["amber_bg"],
                         fg_hex=C["red"] if is_alert else C["orange_dk"], box_r=15,
                         outline_hex="#FECACA" if is_alert else "#F5D0A9")

    col_w = 2 * kpi_w + 16  # 613.33
    for cx in (24, 24 + col_w + 16, 24 + 2 * (col_w + 16)):
        p1.draw_panel_shell(cx, 222, col_w, 412)
        p1.draw_panel_shell(cx, 650, col_w, 406)

    p1_path = p1.save(out_dir / "CanvasWallpaper_Page1.png")

    # --- PAGE 2 WALLPAPER ---
    p2 = WallpaperCanvas()
    p2.fill_sunset_bg()
    p2.draw_header_chrome(slicer_boxes=[(1446, 4, 450, 74)], header_h=82)

    # Left Control Panel Frame (x=24, w=474, y=94..1056) — light warm-gold header for crisp black Segoe UI text!
    p2.shadow_card(24, 94, 474, 962, fill=C["card"], outline=C["border"], radius=11, shadow_alpha=24, shadow_blur=12, shadow_dy=4)
    p2.gradient_rect(25, 95, 472, 48, "#FEF3C7", "#FCD34D", c1="#FDE68A", radius=10, angle="h")
    p2.line(25, 143, 497, 143, color="#E6BE73", width=1)
    slider_cols = [C["orange"], C["orange"], C["amber"], C["yellow"], C["vermilion"]]
    for i, scol in enumerate(slider_cols):
        sy = 152 + i * 179
        p2.shadow_card(36, sy, 450, 165, fill="#FFFBF4", outline="#EED3AF", radius=10, shadow_alpha=12, shadow_blur=6, shadow_dy=2)
        p2.rect(36, sy + 8, 5, 149, fill=scol, radius=2.5)
        # Warm golden-apricot live Nilai Aktif badge shell (x=380, w=102, h=137)
        p2.gradient_rect(380, sy + 14, 102, 137, "#FFF8E7", "#FDE8C4", radius=9, angle="v", outline="#EBC790", outline_w=1)

    # Right 4 KPI Outcome Shells (x=514 + i*349.5, w=333.5, h=124)
    kw = (1382 - 3 * 16) / 4.0  # 333.5
    p2_kpi_styles = [
        ("base", False),
        ("target", True),   # Sunset-Gradient Hero 70.15 Spotlight Card!
        ("up", False),
        ("pct", False),
    ]
    for i, (ik, is_hero) in enumerate(p2_kpi_styles):
        kx = 514 + i * (kw + 16)
        if is_hero:
            p2.shadow_card(kx, 94, kw, 124, fill="#FEF08A", outline="#D97706", radius=11, shadow_alpha=28, shadow_blur=14, shadow_dy=4)
            p2.gradient_rect(kx, 94, kw, 124, "#FFF5C0", "#FBC846", c1="#FDE07A", radius=11, angle="diag",
                             outline="#D97706", outline_w=1.5,
                             inner_arcs=[(kw - 16, 22, 56, "#FFFFFF", 95, 1.2), (kw - 16, 22, 92, "#B45309", 30, 1.0)])
            p2.draw_kpi_icon(kx + kw - 28, 126, ik, bg_hex="#FFFBEB", fg_hex="#B45309", box_r=15, outline_hex="#D97706")
        else:
            p2.shadow_card(kx, 94, kw, 124, fill=C["card"], outline=C["border"], radius=11, shadow_alpha=24, shadow_blur=10, shadow_dy=3)
            p2.gradient_rect(kx + 10, 95, kw - 20, 4, C["yellow"], C["orange"], radius=2, angle="h")
            p2.rect(kx + 1, 178, kw - 2, 39, fill="#FFF8EE", radius=10)
            p2.line(kx + 1, 178, kx + kw - 1, 178, color=C["grid"], width=1)
            p2.draw_kpi_icon(kx + kw - 28, 126, ik, bg_hex=C["amber_bg"], fg_hex=C["orange_dk"], box_r=15, outline_hex="#F5D0A9")

    # Right 2x2 Aligned Panel Shells (w=683 each: x=514 & x=1213)
    for cx in (514, 1213):
        p2.draw_panel_shell(cx, 234, 683, 404)
        p2.draw_panel_shell(cx, 654, 683, 402)

    p2_path = p2.save(out_dir / "CanvasWallpaper_Page2.png")
    return p1_path, p2_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    reg_dir = root / "Education_Inequality_Dashboard.Report" / "StaticResources" / "RegisteredResources"
    p1p, p2p = generate_wallpapers(reg_dir)
    print(f"Generated Power BI Canvas Wallpapers:\n  - {p1p}\n  - {p2p}")
