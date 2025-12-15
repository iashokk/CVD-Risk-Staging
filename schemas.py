# schemas.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple


REQUIRED_TOP_KEYS = ["patient_id", "patient_demographics", "clinical_data", "biomarkers"]


def _require_keys(obj: Dict[str, Any], keys: List[str], where: str) -> None:
    missing = [k for k in keys if k not in obj]
    if missing:
        raise ValueError(f"Missing keys at {where}: {missing}")


def validate_patient_record(rec: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validates that the JSON has the required structure and basic numeric sanity.
    Adds optional fields if missing.
    """
    if not isinstance(rec, dict):
        raise ValueError("Patient record must be an object/dict.")

    _require_keys(rec, REQUIRED_TOP_KEYS, "root")

    demo = rec["patient_demographics"]
    clin = rec["clinical_data"]
    bio  = rec["biomarkers"]

    if not isinstance(demo, dict) or not isinstance(clin, dict) or not isinstance(bio, dict):
        raise ValueError("patient_demographics, clinical_data, biomarkers must be objects.")

    # Demographics required fields (minimal)
    _require_keys(demo, ["age", "sex", "height_cm", "weight_kg"], "patient_demographics")
    _require_keys(clin, ["systolic_bp", "diastolic_bp", "resting_heart_rate", "physical_activity_mins_per_week"], "clinical_data")
    _require_keys(bio, ["total_cholesterol_mg_dl", "ldl_mg_dl", "hdl_mg_dl", "triglycerides_mg_dl", "hba1c_percent", "crp_mg_l"], "biomarkers")

    # Optional booleans with defaults
    demo.setdefault("smoker", False)
    demo.setdefault("family_history_cvd", False)

    clin.setdefault("diabetes", False)
    clin.setdefault("hypertension_medication", False)

    # Basic ranges (not medical-grade validation, just sanity checks)
    age = float(demo["age"])
    if age < 0 or age > 120:
        raise ValueError("age out of range (0..120).")

    sex = str(demo["sex"]).upper()
    if sex not in ("M", "F"):
        raise ValueError("sex must be 'M' or 'F'.")

    # Ensure numbers are numeric
    numeric_fields = [
        ("height_cm", demo["height_cm"]),
        ("weight_kg", demo["weight_kg"]),
        ("systolic_bp", clin["systolic_bp"]),
        ("diastolic_bp", clin["diastolic_bp"]),
        ("resting_heart_rate", clin["resting_heart_rate"]),
        ("physical_activity_mins_per_week", clin["physical_activity_mins_per_week"]),
        ("total_cholesterol_mg_dl", bio["total_cholesterol_mg_dl"]),
        ("ldl_mg_dl", bio["ldl_mg_dl"]),
        ("hdl_mg_dl", bio["hdl_mg_dl"]),
        ("triglycerides_mg_dl", bio["triglycerides_mg_dl"]),
        ("hba1c_percent", bio["hba1c_percent"]),
        ("crp_mg_l", bio["crp_mg_l"]),
    ]
    for name, val in numeric_fields:
        try:
            float(val)
        except Exception:
            raise ValueError(f"{name} must be numeric. Got: {val!r}")

    demo["sex"] = sex
    return rec


def normalize_input(data: Any) -> List[Dict[str, Any]]:
    """
    Accepts either a single patient record dict or a list of dicts.
    Returns a list of validated patient records.
    """
    if isinstance(data, dict):
        return [validate_patient_record(data)]
    if isinstance(data, list):
        return [validate_patient_record(x) for x in data]
    raise ValueError("Uploaded JSON must be either an object or an array of objects.")
