# risk_engine.py
from __future__ import annotations

from typing import Any, Dict, List, Tuple


def compute_derived_metrics(rec: Dict[str, Any]) -> Dict[str, Any]:
    demo = rec["patient_demographics"]
    clin = rec["clinical_data"]
    bio  = rec["biomarkers"]

    height_m = float(demo["height_cm"]) / 100.0
    weight_kg = float(demo["weight_kg"])
    sys_bp = float(clin["systolic_bp"])
    dia_bp = float(clin["diastolic_bp"])
    tc = float(bio["total_cholesterol_mg_dl"])
    hdl = float(bio["hdl_mg_dl"])

    bmi = round(weight_kg / max(height_m * height_m, 1e-6), 1)
    pulse_pressure = int(round(sys_bp - dia_bp))
    chol_hdl_ratio = round(tc / max(hdl, 1.0), 2)

    rec["derived_metrics"] = {
        "bmi": bmi,
        "pulse_pressure": pulse_pressure,
        "chol_hdl_ratio": chol_hdl_ratio,
    }
    return rec


def score_and_explain(rec: Dict[str, Any]) -> Dict[str, Any]:
    """
    Transparent scoring approach for a simple demo.
    Produces:
      - risk_bucket: No risk / Early / Medium / High
      - risk_score: integer points
      - confidence: 0..1 scaled score
      - explanation: list of triggered rules (why score increased)

    Note: This is not medical advice; it is a demo classifier.
    """
    demo = rec["patient_demographics"]
    clin = rec["clinical_data"]
    bio  = rec["biomarkers"]
    dm   = rec.get("derived_metrics", {})

    score = 0
    why: List[str] = []

    # patient demographics
    age = float(demo["age"])
    if age >= 55:
        score += 2
        why.append("Age ≥ 55 (+2)")

    if bool(demo.get("smoker", False)):
        score += 2
        why.append("Smoker (+2)")

    if bool(demo.get("family_history_cvd", False)):
        score += 2
        why.append("Family history of CVD (+2)")

    # clinical data
    sys_bp = float(clin["systolic_bp"])
    dia_bp = float(clin["diastolic_bp"])
    if sys_bp >= 140 or dia_bp >= 90:
        score += 2
        why.append("Blood pressure ≥ 140/90 (+2)")

    # biomarkers
    ldl = float(bio["ldl_mg_dl"])
    if ldl >= 160:
        score += 2
        why.append("LDL ≥ 160 mg/dL (+2)")

    hdl = float(bio["hdl_mg_dl"])
    sex = str(demo.get("sex", "M")).upper()
    if (sex == "M" and hdl < 40) or (sex == "F" and hdl < 50):
        score += 1
        why.append("Low HDL for sex (+1)")

    crp = float(bio.get("crp_mg_l", 0))
    if crp >= 3:
        score += 1
        why.append("CRP ≥ 3 mg/L (+1)")

    hba1c = float(bio.get("hba1c_percent", 0))
    if hba1c >= 6.5:
        score += 2
        why.append("HbA1c ≥ 6.5% (+2)")
    elif 5.7 <= hba1c < 6.5:
        score += 1
        why.append("HbA1c 5.7–6.4% (+1)")

    bmi = dm.get("bmi", None)
    if bmi is not None and float(bmi) >= 30:
        score += 1
        why.append("BMI ≥ 30 (+1)")

    # bucket thresholds
    if score <= 2:
        bucket = "No risk"
    elif score <= 5:
        bucket = "Early"
    elif score <= 8:
        bucket = "Medium"
    else:
        bucket = "High"

    # confidence-like score (simple scaling)
    confidence = min(1.0, score / 10.0)

    return {
        "risk_bucket": bucket,
        "risk_score": int(score),
        "confidence": round(confidence, 2),
        "explanation": why,
    }


def predict_record(rec: Dict[str, Any]) -> Dict[str, Any]:
    rec = compute_derived_metrics(rec)
    pred = score_and_explain(rec)
    return {
        "patient_id": rec.get("patient_id"),
        "risk_bucket": pred["risk_bucket"],
        "risk_score": pred["risk_score"],
        "confidence": pred["confidence"],
        "derived_metrics": rec.get("derived_metrics", {}),
        "explanation": pred["explanation"],
    }
