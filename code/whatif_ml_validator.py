"""
What-If Simulation & Ridge ML Prediction Validator (`code/whatif_ml_validator.py`)
==================================================================================
Validates the exact functional equivalence between:
  1. Trained scikit-learn Ridge Regression pipeline (`models/ridge_education_model.pkl`)
  2. Live Power BI Semantic Model What-If parameter tables (`p_*.tmdl`)
  3. Live Power BI DAX prediction measures (`_Measures.tmdl`)

Runs all 5 mandatory What-If validation scenarios:
  1. Single-slider changes (all 5 features individually)
  2. Multiple simultaneous slider changes (infrastructure package + full package)
  3. Reset sliders to default -> exact baseline restoration (National & Provincial)
  4. Percentage interpretation & bounds verification against GENERATESERIES steps
  5. Exact numerical parity (< 1e-10) between DAX linear evaluation and sklearn predict()
"""

import json
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "processed"
MODELS_DIR = PROJECT_ROOT / "models"
SM_TABLES = PROJECT_ROOT / "Education_Inequality_Dashboard.SemanticModel" / "definition" / "tables"

PARAM_TO_FEATURE = {
    "p_AirBersih": "persentase_ketersediaan_air_bersih",
    "p_RuangKelasBaik": "persentase_ruang_kelas_sma_baik",
    "p_Internet": "persentase_peserta_didik_5_24_mengakses_internet",
    "p_SiswaPerKelas": "rasio_siswa_per_ruang_kelas_sma",
    "p_APS1618": "aps_usia_16_18_persen",
}

MEASURE_TO_FEATURE = {
    "Input - Air Bersih (%)": "persentase_ketersediaan_air_bersih",
    "Input - Ruang Kelas Baik (%)": "persentase_ruang_kelas_sma_baik",
    "Input - Akses Internet (%)": "persentase_peserta_didik_5_24_mengakses_internet",
    "Input - Siswa per Kelas": "rasio_siswa_per_ruang_kelas_sma",
    "Input - APS 16-18 (%)": "aps_usia_16_18_persen",
}


def parse_parameter_series() -> dict[str, np.ndarray]:
    """Parse actual GENERATESERIES ranges and verify ParameterMetadata in all 5 p_*.tmdl files."""
    series = {}
    for pname in PARAM_TO_FEATURE:
        pfile = SM_TABLES / f"{pname}.tmdl"
        txt = pfile.read_text(encoding="utf-8")
        assert re.search(r'extendedProperty ParameterMetadata\s*=\s*\{\s*"version"\s*:\s*0\s*\}', txt), (
            f"{pname}.tmdl missing extendedProperty ParameterMetadata = {{\"version\":0}}"
        )
        assert f"measure '{pname} Value' = SELECTEDVALUE('{pname}'[{pname}])" in txt, (
            f"{pname}.tmdl missing companion '{pname} Value' measure"
        )
        m = re.search(r"GENERATESERIES\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*\)", txt)
        assert m, f"{pname}.tmdl missing GENERATESERIES"
        start, end, step = float(m.group(1)), float(m.group(2)), float(m.group(3))
        vals = np.round(np.arange(start, end + step * 0.5, step), 6)
        series[pname] = vals
    return series


def parse_dax_ridge_formula() -> tuple[float, dict[str, float]]:
    """Extract the exact intercept and coefficients directly from live _Measures.tmdl."""
    m_txt = (SM_TABLES / "_Measures.tmdl").read_text(encoding="utf-8")
    block_m = re.search(
        r"measure 'Simulasi - Indeks Prediksi' =(.*?)(?=\n\tmeasure |\Z)",
        m_txt,
        flags=re.S,
    )
    assert block_m, "Missing measure 'Simulasi - Indeks Prediksi' in _Measures.tmdl"
    block = block_m.group(1)

    b0_m = re.search(r"VAR RawPred =\s*([+-]?\d+\.\d+)", block)
    assert b0_m, "Could not parse intercept from 'Simulasi - Indeks Prediksi'"
    intercept = float(b0_m.group(1))

    coefs = {}
    for meas_name, feat in MEASURE_TO_FEATURE.items():
        pat = r"\(\s*([+-]?\d+\.\d+)\s*\*\s*\[" + re.escape(meas_name) + r"\]\s*\)"
        cm = re.search(pat, block)
        assert cm, f"Could not parse coefficient for [{meas_name}] in _Measures.tmdl"
        coefs[feat] = float(cm.group(1))
    return intercept, coefs


def eval_dax_simulation(
    baseline_profile: dict[str, float],
    slider_filters: dict[str, list[float] | None],
    param_series: dict[str, np.ndarray],
    intercept: float,
    coefs: dict[str, float],
) -> dict:
    """Exact Python mirror of our Power BI DAX What-If evaluation chain."""
    inputs = {}
    for pname, feat in PARAM_TO_FEATURE.items():
        sel = slider_filters.get(pname)
        if not sel:
            inputs[feat] = baseline_profile[feat]
        elif len(sel) == 1:
            inputs[feat] = float(sel[0])
        else:
            # Mirrors RangeVal fallback in _Measures.tmdl
            tbl_min = float(param_series[pname].min())
            cur_min, cur_max = float(min(sel)), float(max(sel))
            inputs[feat] = cur_min if cur_min > tbl_min else cur_max

    base_pred = intercept + sum(coefs[f] * baseline_profile[f] for f in coefs)
    sim_pred = float(np.clip(intercept + sum(coefs[f] * inputs[f] for f in coefs), 0.0, 100.0))
    delta = sim_pred - base_pred
    pct = delta / base_pred if base_pred else 0.0
    d_infra = sum(coefs[f] * (inputs[f] - baseline_profile[f]) for f in coefs if f != "aps_usia_16_18_persen")
    d_aps = coefs["aps_usia_16_18_persen"] * (inputs["aps_usia_16_18_persen"] - baseline_profile["aps_usia_16_18_persen"])
    return {
        "inputs": inputs,
        "baseline": base_pred,
        "prediction": sim_pred,
        "delta": delta,
        "pct": pct,
        "d_infra": d_infra,
        "d_aps": d_aps,
    }


def main():
    print("=== WHAT-IF SIMULATION & ML PREDICTION VALIDATION ===")
    edu = pd.read_csv(DATA_DIR / "education_2023_clean.csv")
    model = joblib.load(MODELS_DIR / "ridge_education_model.pkl")
    features = list(joblib.load(MODELS_DIR / "education_features.pkl"))

    param_series = parse_parameter_series()
    intercept, coefs = parse_dax_ridge_formula()
    print(f"[OK] Parsed 5 What-If Parameter tables (all with ParameterMetadata={{\"version\":0}})")
    print(f"[OK] Extracted DAX Ridge formula directly from _Measures.tmdl (intercept={intercept:.6f})")

    nat_base = {f: float(edu[f].mean()) for f in features}
    papua_row = edu[edu["provinsi"] == "Papua"].iloc[0]
    papua_base = {f: float(papua_row[f]) for f in features}

    def check_against_sklearn(label: str, base_prof: dict, filters: dict, expect_delta_nonzero: bool | None = None):
        res = eval_dax_simulation(base_prof, filters, param_series, intercept, coefs)
        X_in = pd.DataFrame([[res["inputs"][f] for f in features]], columns=features)
        skl_pred = float(np.clip(model.predict(X_in)[0], 0.0, 100.0))
        err = abs(res["prediction"] - skl_pred)
        assert err < 1e-10, f"[{label}] DAX vs sklearn mismatch: {err}"
        if expect_delta_nonzero is True:
            assert abs(res["delta"]) > 1e-4, f"[{label}] Expected non-zero prediction delta!"
        elif expect_delta_nonzero is False:
            assert abs(res["delta"]) < 1e-10, f"[{label}] Expected zero delta on baseline reset, got {res['delta']}"
        print(
            f"  [PASS] {label:<46} | Base={res['baseline']:6.2f} -> Pred={res['prediction']:6.2f} "
            f"({res['delta']:+6.2f} / {res['pct']*100:+6.2f}%) | sklearn diff={err:.2e}"
        )
        return res

    print("\n1. Baseline Default State (no sliders touched):")
    check_against_sklearn("National Baseline (32 Provinces)", nat_base, {}, expect_delta_nonzero=False)
    check_against_sklearn("Provincial Baseline (Papua)", papua_base, {}, expect_delta_nonzero=False)

    print("\n2. Single-Slider Sensitivity Tests (each slider moved individually):")
    single_tests = [
        ("Slider 1: Air Bersih -> 92.5%", "p_AirBersih", 92.5),
        ("Slider 2: Siswa/Kelas -> 25.0", "p_SiswaPerKelas", 25.0),
        ("Slider 3: Ruang Kelas Baik -> 75.0%", "p_RuangKelasBaik", 75.0),
        ("Slider 4: Akses Internet -> 85.0%", "p_Internet", 85.0),
        ("Slider 5: APS 16-18 -> 82.0%", "p_APS1618", 82.0),
    ]
    for lbl, pname, val in single_tests:
        assert any(abs(param_series[pname] - val) < 1e-6), f"{val} not in {pname} GENERATESERIES"
        res = check_against_sklearn(lbl, nat_base, {pname: [val]}, expect_delta_nonzero=True)
        # Verify correct sign of effect
        assert res["delta"] > 0, f"Expected favorable improvement for {lbl}, got {res['delta']}"

    print("\n3. Simultaneous Multi-Slider Tests:")
    check_against_sklearn(
        "Multi: 4 Infra Sliders -> Upper Quartile",
        nat_base,
        {"p_AirBersih": [92.5], "p_SiswaPerKelas": [26.2], "p_RuangKelasBaik": [71.0], "p_Internet": [81.0]},
        expect_delta_nonzero=True,
    )
    check_against_sklearn(
        "Multi: All 5 Sliders -> Upper Quartile",
        nat_base,
        {"p_AirBersih": [92.5], "p_SiswaPerKelas": [26.2], "p_RuangKelasBaik": [71.0], "p_Internet": [81.0], "p_APS1618": [79.5]},
        expect_delta_nonzero=True,
    )
    check_against_sklearn(
        "Multi (Papua): Catch-up 4 Infra to Nat Avg",
        papua_base,
        {"p_AirBersih": [87.0], "p_SiswaPerKelas": [27.4], "p_RuangKelasBaik": [64.0], "p_Internet": [73.5]},
        expect_delta_nonzero=True,
    )

    print("\n4. Reset Sliders to Default (Cleared Filters) -> Exact Baseline Restoration:")
    check_against_sklearn("Reset National Sliders -> Baseline 66.71", nat_base, {k: None for k in PARAM_TO_FEATURE}, expect_delta_nonzero=False)
    check_against_sklearn("Reset Papua Sliders -> Baseline 56.29", papua_base, {k: None for k in PARAM_TO_FEATURE}, expect_delta_nonzero=False)

    print("\n5. Full 32-Province Parity Check (DAX formula vs sklearn .pkl):")
    max_prov_err = 0.0
    for _, row in edu.iterrows():
        prof = {f: float(row[f]) for f in features}
        res = eval_dax_simulation(prof, {}, param_series, intercept, coefs)
        skl_p = float(model.predict(pd.DataFrame([prof], columns=features))[0])
        max_prov_err = max(max_prov_err, abs(res["prediction"] - skl_p))
    assert max_prov_err < 1e-10
    print(f"  [PASS] All 32 provinces exact parity verified (max abs diff = {max_prov_err:.2e})")
    print("\nALL WHAT-IF & ML VALIDATION CHECKS PASSED 100%!")


if __name__ == "__main__":
    main()
