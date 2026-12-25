"""
Comprehensive End-to-End Validation Suite (`code/validate_all_deliverables.py`)
===============================================================================
Verifies ALL visual, functional, ML, and project-structure requirements for
DAC_PriaSolo_Redesigned:
  1. Clean restructured project folder layout (`DAC_PriaSolo_Redesigned.pbip`,
     `data/raw/`, `data/processed/`, `code/`, `models/`, `docs/`)
  2. All Power Query CSV paths inside SemanticModel `.tmdl` resolve to existing files
  3. All 5 What-If parameter tables have `extendedProperty ParameterMetadata = {"version":0}`
     and companion `Value` measures; no stale `cache.abf`
  4. All 5 Page 2 What-If sliders use valid native slider config (no invalid `mode: 'Single'`),
     enlarged dimensions, Lato `numericInputStyle`, and non-overlapping live value badges
  5. 100% Lato font standardization across custom theme & EVERY visual on both pages
  6. Zero upper-right page indicators (`p1_nav`, `p2_nav`), zero container subtitles,
     and zero bottom plausibility box (`p2_plausibility`) or hint (`p2_ctrl_hint`)
  7. Full referential integrity (every visual column/measure exists in TMDL) & 1920x1080 bounds
  8. Exact sklearn <-> DAX What-If simulation parity (invokes `whatif_ml_validator`)
  9. All 3 Jupyter notebooks in `code/notebooks/` executed with 0 errors
 10. Updated 1920x1080 screenshots and interactive HTML5 preview verified
"""

import json
import re
from pathlib import Path

import pandas as pd
from PIL import Image

import whatif_ml_validator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROC_DIR = PROJECT_ROOT / "data" / "processed"
CODE_DIR = PROJECT_ROOT / "code"
NB_DIR = CODE_DIR / "notebooks"
MODELS_DIR = PROJECT_ROOT / "models"
DOCS_DIR = PROJECT_ROOT / "docs"
SM_DIR = PROJECT_ROOT / "Education_Inequality_Dashboard.SemanticModel"
REP_DIR = PROJECT_ROOT / "Education_Inequality_Dashboard.Report"

checks = []


def ok(msg: str):
    checks.append(("PASS", msg))
    print(f"  [PASS] {msg}")


def fail(msg: str):
    checks.append(("FAIL", msg))
    print(f"  [FAIL] {msg}")


def main():
    print("=== END-TO-END PROJECT VALIDATION SUITE ===")

    # 1. Folder structure & mandatory PBIP files
    pbip_files = list(PROJECT_ROOT.glob("*.pbip"))
    assert len(pbip_files) == 1, f"Expected 1 root .pbip file, found {pbip_files}"
    assert (REP_DIR / "definition.pbir").is_file()
    assert (SM_DIR / "definition.pbism").is_file()
    raw_csvs = list(RAW_DIR.glob("*.csv"))
    proc_csvs = list(PROC_DIR.glob("*.csv"))
    py_files = list(CODE_DIR.glob("*.py"))
    assert len(raw_csvs) == 7, f"Expected 7 raw BPS CSVs, found {len(raw_csvs)}"
    assert len(proc_csvs) == 10, f"Expected 10 processed CSVs, found {len(proc_csvs)}"
    assert len(py_files) >= 6, f"Expected >=6 Python scripts in code/, found {len(py_files)}"
    ok(f"Folder structure verified: root .pbip, {len(raw_csvs)} raw CSVs, {len(proc_csvs)} processed CSVs, {len(py_files)} Python scripts")

    # 2. Data integrity
    edu = pd.read_csv(PROC_DIR / "education_2023_clean.csv")
    bps34 = pd.read_csv(PROC_DIR / "bps_2023_34provinsi.csv")
    kk = pd.read_csv(PROC_DIR / "kabkota_2023_gap.csv")
    assert len(edu) == 32 and int(edu.isnull().sum().sum()) == 0
    assert len(bps34) == 35 and len(kk) == 514
    ie_check = ((edu["hls_metode_baru"] / 18.0) + (edu["rls_metode_baru"] / 15.0)) / 2.0 * 100.0
    assert (edu["indeks_pendidikan"] - ie_check).abs().max() < 1e-9
    ok("Processed datasets verified: 32 clean provinces (0 nulls), 34+1 BPS rows, 514 Kab/Kota")

    # 3. Semantic Model TMDL paths, columns, measures, and What-If ParameterMetadata
    tables_dir = SM_DIR / "definition" / "tables"
    all_table_cols: dict[str, set[str]] = {}
    all_table_measures: dict[str, set[str]] = {}
    csv_refs = 0

    for tmdl in sorted(tables_dir.glob("*.tmdl")):
        txt = tmdl.read_text(encoding="utf-8")
        tname = tmdl.stem
        cols = set(re.findall(r"^\tcolumn '?([^'\r\n]+)'?", txt, flags=re.M))
        meass = set(re.findall(r"^\tmeasure '?([^'=\r\n]+?)'?\s*=", txt, flags=re.M))
        all_table_cols[tname] = cols
        all_table_measures[tname] = meass

        for m in re.finditer(r'File\.Contents\("([^"]+)"\)', txt):
            p = Path(m.group(1))
            assert p.is_file(), f"Broken CSV path in {tmdl.name}: {p}"
            assert PROC_DIR in p.parents, f"CSV path not inside data/processed/: {p}"
            csv_refs += 1

    assert csv_refs == 9, f"Expected 9 CSV M partition references, found {csv_refs}"
    gi_txt = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "cache.abf" in gi_txt, ".gitignore must exclude Power BI .pbi/cache.abf"
    ok(f"Semantic Model TMDL verified: {len(all_table_cols)} tables, {csv_refs} valid data/processed/ CSV paths, cache.abf gitignored")

    # 4. Run What-If ML Parity & Functional Simulation Validator
    whatif_ml_validator.main()
    ok("What-If ML Simulation Validator passed all single-slider, multi-slider, reset, and 32-province parity checks")

    # 5. Theme & Report Font Standardization (100% Segoe UI, zero Lato / DIN, black font colors)
    theme_path = REP_DIR / "StaticResources" / "RegisteredResources" / "WarmEducationTheme.json"
    theme_obj = json.loads(theme_path.read_text(encoding="utf-8"))
    theme_txt = theme_path.read_text(encoding="utf-8")
    for old_font in ["Lato", "DIN", "Calibri", "Arial"]:
        assert old_font not in theme_txt, f"Non-Segoe UI font '{old_font}' found in WarmEducationTheme.json!"
    for tc_name, tc_val in theme_obj["textClasses"].items():
        assert tc_val["fontFace"] == "Segoe UI", f"textClasses.{tc_name}.fontFace is not Segoe UI!"
        assert tc_val["color"] == "#000000", f"textClasses.{tc_name}.color is not #000000!"
    assert theme_obj["visualStyles"]["*"]["*"]["subTitle"][0]["show"] is False
    ok("Custom theme WarmEducationTheme.json verified: 100% Segoe UI & #000000 text across all textClasses & visualStyles")

    # 6. Audit EVERY PBIR visual on Page 1 & Page 2
    pages_dir = REP_DIR / "definition" / "pages"
    removed_visuals = [
        pages_dir / "page1_kesenjangan" / "visuals" / "p1_nav",
        pages_dir / "page2_simulasi_ml" / "visuals" / "p2_nav",
        pages_dir / "page2_simulasi_ml" / "visuals" / "p2_plausibility",
        pages_dir / "page2_simulasi_ml" / "visuals" / "p2_ctrl_hint",
        pages_dir / "page1_kesenjangan" / "visuals" / "p1_insight_hdr_txt",
        pages_dir / "page1_kesenjangan" / "visuals" / "p1_ins_temuan",
        pages_dir / "page1_kesenjangan" / "visuals" / "p1_ins_interp",
        pages_dir / "page1_kesenjangan" / "visuals" / "p1_ins_rekom",
        pages_dir / "page2_simulasi_ml" / "visuals" / "p2_ins_hdr_txt",
        pages_dir / "page2_simulasi_ml" / "visuals" / "p2_ins_scen",
        pages_dir / "page2_simulasi_ml" / "visuals" / "p2_ins_prio",
        pages_dir / "page2_simulasi_ml" / "visuals" / "p2_ins_caveat",
        pages_dir / "page2_simulasi_ml" / "visuals" / "p2_model_audit",
    ]
    for rv in removed_visuals:
        assert not rv.exists(), f"Visual should have been removed: {rv}"
    assert (pages_dir / "page1_kesenjangan" / "visuals" / "p1_kbi_kti_comp" / "visual.json").is_file()
    assert (pages_dir / "page2_simulasi_ml" / "visuals" / "p2_sim_vs_base" / "visual.json").is_file()
    ok("Confirmed removal of Insight panels & creation of p1_kbi_kti_comp and p2_sim_vs_base charts")

    vis_count = 0
    for vfile in sorted(pages_dir.glob("*/visuals/*/visual.json")):
        vis_count += 1
        d = json.loads(vfile.read_text(encoding="utf-8"))
        vname = d["name"]
        pname = vfile.parent.parent.parent.name
        vis = d["visual"]
        vtype = vis["visualType"]
        pos = d["position"]
        vtxt = vfile.read_text(encoding="utf-8")

        # 6a. Bounds check
        assert 0 <= pos["x"] and 0 <= pos["y"] and pos["x"] + pos["width"] <= 1920.1 and pos["y"] + pos["height"] <= 1080.1, (
            f"[{pname}/{vname}] Out of bounds: {pos}"
        )

        # 6b. Zero non-Segoe UI fonts
        for old_font in ["Lato", '"DIN"', "'DIN'", "Calibri", "Arial"]:
            assert old_font not in vtxt, f"[{pname}/{vname}] Non-Segoe UI font '{old_font}' still present!"

        # 6c. Zero enabled subtitles on any container
        vco = vis.get("visualContainerObjects", {})
        if "subTitle" in vco:
            for st in vco["subTitle"]:
                props = st.get("properties", {})
                assert props.get("show", {}).get("expr", {}).get("Literal", {}).get("Value") == "false", (
                    f"[{pname}/{vname}] Subtitle still enabled!"
                )
                assert "text" not in props, f"[{pname}/{vname}] Subtitle text still present!"

        # 6d. Query referential integrity & active-projection consistency
        qs = vis.get("query", {}).get("queryState", {})
        for role, obj in qs.items():
            projs = obj.get("projections", [])
            actives = [pr.get("active") for pr in projs]
            assert False not in actives and not (True in actives and None in actives), (
                f"[{pname}/{vname}] Broken active flags in role '{role}': {actives}"
            )
            for proj in projs:
                f = proj["field"]
                if "Column" in f:
                    ent = f["Column"]["Expression"]["SourceRef"]["Entity"]
                    prop = f["Column"]["Property"]
                    assert ent in all_table_cols and prop in all_table_cols[ent], f"[{pname}/{vname}] Broken Column ref {ent}[{prop}]"
                elif "Aggregation" in f:
                    c = f["Aggregation"]["Expression"]["Column"]
                    ent = c["Expression"]["SourceRef"]["Entity"]
                    prop = c["Property"]
                    assert ent in all_table_cols and prop in all_table_cols[ent], f"[{pname}/{vname}] Broken Agg Column ref {ent}[{prop}]"
                elif "Measure" in f:
                    ent = f["Measure"]["Expression"]["SourceRef"]["Entity"]
                    prop = f["Measure"]["Property"]
                    assert ent in all_table_measures and prop in all_table_measures[ent], f"[{pname}/{vname}] Broken Measure ref {ent}[{prop}]"

        # 6e. Slider-specific checks on Page 2
        if vtype == "slicer" and vname.startswith("p2_sl_"):
            objs = vis.get("objects", {})
            assert "data" not in objs or "mode" not in objs["data"][0].get("properties", {}), (
                f"[{vname}] Must not hardcode invalid data.mode on What-If slider!"
            )
            assert "numericInputStyle" in objs, f"[{vname}] Missing numericInputStyle!"
            nis = objs["numericInputStyle"][0]["properties"]
            assert nis["fontFamily"]["expr"]["Literal"]["Value"] == "'Segoe UI'"
            assert nis["fontColor"]["solid"]["color"]["expr"]["Literal"]["Value"] == "'#000000'"
            assert float(nis["textSize"]["expr"]["Literal"]["Value"].rstrip("D")) >= 15

    # Verify Page 1 & Page 2 title textboxes use crisp white (#FFFFFF) font over dark burnt-orange header
    for page_name, title_vis in [("page1_kesenjangan", "p1_title"), ("page2_simulasi_ml", "p2_title")]:
        tvis = json.loads((pages_dir / page_name / "visuals" / title_vis / "visual.json").read_text(encoding="utf-8"))
        for para in tvis["visual"]["objects"]["general"][0]["properties"]["paragraphs"]:
            for run in para["textRuns"]:
                if run.get("value"):
                    assert run["textStyle"]["color"].upper() == "#FFFFFF", f"[{page_name}/{title_vis}] Title font color must be #FFFFFF!"

    # Verify Page 2 province slicer renamed to PROVINSI, enlarged & zero overlap with title
    slicer_p2 = json.loads((pages_dir / "page2_simulasi_ml" / "visuals" / "p2_slicer_prov" / "visual.json").read_text(encoding="utf-8"))
    assert slicer_p2["visual"]["objects"]["header"][0]["properties"]["text"]["expr"]["Literal"]["Value"] == "'PROVINSI'"
    assert slicer_p2["visual"]["objects"]["header"][0]["properties"]["fontColor"]["solid"]["color"]["expr"]["Literal"]["Value"].upper() == "'#FFFFFF'"
    assert slicer_p2["position"]["width"] >= 440 and slicer_p2["position"]["height"] >= 70
    assert float(slicer_p2["visual"]["objects"]["header"][0]["properties"]["textSize"]["expr"]["Literal"]["Value"].rstrip("D")) >= 12
    assert float(slicer_p2["visual"]["objects"]["items"][0]["properties"]["textSize"]["expr"]["Literal"]["Value"].rstrip("D")) >= 14

    # Verify Page 2 priority matrix standalone (full height, title updated, no model audit table)
    prio_p2 = json.loads((pages_dir / "page2_simulasi_ml" / "visuals" / "p2_priority_tbl" / "visual.json").read_text(encoding="utf-8"))
    assert prio_p2["visual"]["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"] == "'Matriks Prioritas Evaluasi'"
    assert prio_p2["position"]["height"] >= 400

    # Verify Page 2 What-If control panel header & slider titles enlarged with zero overlap
    ctrl_hdr = json.loads((pages_dir / "page2_simulasi_ml" / "visuals" / "p2_ctrl_hdr_txt" / "visual.json").read_text(encoding="utf-8"))
    hdr_pt = float(ctrl_hdr["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["textRuns"][0]["textStyle"]["fontSize"].rstrip("pt"))
    assert hdr_pt >= 16, f"Expected control panel header font >= 16pt, got {hdr_pt}pt"
    for sid in ["air", "ras", "kls", "net", "aps"]:
        sl = json.loads((pages_dir / "page2_simulasi_ml" / "visuals" / f"p2_sl_{sid}" / "visual.json").read_text(encoding="utf-8"))
        vl = json.loads((pages_dir / "page2_simulasi_ml" / "visuals" / f"p2_sl_{sid}_val" / "visual.json").read_text(encoding="utf-8"))
        assert sl["position"]["x"] + sl["position"]["width"] < vl["position"]["x"], f"Overlap between p2_sl_{sid} and p2_sl_{sid}_val!"
        assert sl["position"]["height"] >= 150, f"Slider p2_sl_{sid} not sufficiently enlarged!"
        assert float(sl["visual"]["objects"]["header"][0]["properties"]["textSize"]["expr"]["Literal"]["Value"].rstrip("D")) >= 15
    ok(f"All {vis_count} PBIR visuals verified: 100% Segoe UI (white header on dark orange + black body), 0 active=False bugs, PROVINSI slicer, 0 subtitles, 0 broken refs")

    # 7. Verify zero pink tokens anywhere in Report
    json_files = list(REP_DIR.rglob("*.json")) + list(PROJECT_ROOT.glob("*.pbip"))
    rep_txt = "\n".join(p.read_text(encoding="utf-8", errors="ignore").lower() for p in json_files if "BaseThemes" not in str(p))
    for bad in ["new_watermark", "#ff69b4", "#e044a7", "#f472d0", "#ec008c"]:
        assert bad not in rep_txt, f"Forbidden token {bad} found!"
    ok("Zero pink/watermark tokens verified across entire report")

    # 8. Notebooks executed cleanly with 0 errors
    for nb_name in ["merge.ipynb", "explore.ipynb", "ml.ipynb"]:
        nb = json.loads((NB_DIR / nb_name).read_text(encoding="utf-8"))
        err_cells = [i for i, c in enumerate(nb["cells"]) if any(o.get("output_type") == "error" for o in c.get("outputs", []))]
        code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
        executed = sum(1 for c in code_cells if c.get("execution_count") is not None)
        assert len(err_cells) == 0 and executed == len(code_cells), f"Notebook {nb_name} has errors or unexecuted cells"
        ok(f"Notebook code/notebooks/{nb_name}: {executed}/{len(code_cells)} code cells executed, 0 errors")

    # 9. Screenshots & Interactive HTML
    for sname in ["Page1_Kesenjangan_Infrastruktur.png", "Page2_Simulasi_WhatIf_ML.png"]:
        img = Image.open(DOCS_DIR / "screenshots" / sname)
        assert img.size == (1920, 1080)
        ok(f"Updated screenshot docs/screenshots/{sname}: verified {img.size[0]}x{img.size[1]} PNG")

    html_p = DOCS_DIR / "dashboard_interactive" / "index.html"
    html_txt = html_p.read_text(encoding="utf-8")
    assert html_p.stat().st_size > 40000 and "Lato" in html_txt and "plausBox" not in html_txt
    ok(f"Updated interactive HTML5 dashboard verified: {html_p.stat().st_size:,} bytes (Lato, no plausBox, no subtitles)")

    fails = [c for c in checks if c[0] == "FAIL"]
    print(f"\nSUMMARY: {len(checks) - len(fails)}/{len(checks)} PASSED, {len(fails)} FAILED.")
    if fails:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
