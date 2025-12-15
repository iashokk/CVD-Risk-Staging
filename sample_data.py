# sample_data.py
from __future__ import annotations

import random
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List


def _ist_now_iso() -> str:
    # IST = UTC+5:30
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(tz=ist).isoformat(timespec="seconds")


def generate_patient(i: int, risk_hint: str | None = None, seed: int | None = None) -> Dict[str, Any]:
    """
    Generates a sample patient record.
    risk_hint: "no", "early", "medium", "high" (optional) to bias values.
    """
    if seed is not None:
        random.seed(seed + i)

    sex = random.choice(["M", "F"])

    # Baseline ranges
    age = random.randint(22, 80)
    height = random.randint(150, 185)
    weight = random.randint(48, 105)

    smoker = random.random() < 0.25
    family = random.random() < 0.30

    sys_bp = random.randint(105, 160)
    dia_bp = random.randint(65, 100)
    hr = random.randint(55, 105)
    activity = random.choice([0, 30, 60, 90, 120, 180, 240])

    tc = random.randint(150, 260)
    ldl = random.randint(80, 190)
    hdl = random.randint(30, 70)
    tg = random.randint(80, 320)
    hba1c = round(random.uniform(4.8, 7.2), 1)
    crp = round(random.uniform(0.2, 6.0), 1)

    # Bias values by risk
    hint = (risk_hint or "").lower().strip()
    if hint == "no":
        age = random.randint(22, 50)
        smoker = False
        family = random.random() < 0.15
        sys_bp = random.randint(105, 130)
        dia_bp = random.randint(65, 85)
        ldl = random.randint(70, 140)
        hdl = random.randint(45, 70)
        hba1c = round(random.uniform(4.8, 5.6), 1)
        crp = round(random.uniform(0.2, 2.0), 1)
        activity = random.choice([120, 180, 240])
    elif hint == "early":
        age = random.randint(35, 60)
        smoker = random.random() < 0.25
        family = random.random() < 0.35
        sys_bp = random.randint(125, 145)
        dia_bp = random.randint(80, 92)
        ldl = random.randint(120, 165)
        hdl = random.randint(38, 55)
        hba1c = round(random.uniform(5.6, 6.2), 1)
        crp = round(random.uniform(1.0, 3.5), 1)
        activity = random.choice([60, 90, 120])
    elif hint == "medium":
        age = random.randint(45, 72)
        smoker = random.random() < 0.40
        family = random.random() < 0.45
        sys_bp = random.randint(140, 165)
        dia_bp = random.randint(88, 102)
        ldl = random.randint(150, 190)
        hdl = random.randint(30, 48)
        hba1c = round(random.uniform(5.8, 6.8), 1)
        crp = round(random.uniform(2.5, 5.5), 1)
        activity = random.choice([0, 30, 60])
        weight = min(115, weight + random.randint(5, 15))
    elif hint == "high":
        age = random.randint(55, 85)
        smoker = random.random() < 0.60
        family = random.random() < 0.60
        sys_bp = random.randint(155, 195)
        dia_bp = random.randint(95, 115)
        ldl = random.randint(165, 220)
        hdl = random.randint(28, 42)
        hba1c = round(random.uniform(6.4, 8.2), 1)
        crp = round(random.uniform(3.5, 8.0), 1)
        activity = random.choice([0, 30])
        weight = min(130, weight + random.randint(10, 25))

    return {
        "patient_id": f"P-{i:05d}",
        "timestamp": _ist_now_iso(),
        "patient_demographics": {
            "age": age,
            "sex": sex,
            "height_cm": height,
            "weight_kg": weight,
            "smoker": smoker,
            "family_history_cvd": family
        },
        "clinical_data": {
            "systolic_bp": sys_bp,
            "diastolic_bp": dia_bp,
            "resting_heart_rate": hr,
            "diabetes": False,
            "hypertension_medication": False,
            "physical_activity_mins_per_week": activity
        },
        "biomarkers": {
            "total_cholesterol_mg_dl": tc,
            "ldl_mg_dl": ldl,
            "hdl_mg_dl": hdl,
            "triglycerides_mg_dl": tg,
            "hba1c_percent": hba1c,
            "crp_mg_l": crp
        }
    }


def generate_dataset(n: int, seed: int = 42) -> List[Dict[str, Any]]:
    random.seed(seed)
    hints = ["no", "early", "medium", "high"]
    dataset = []
    for i in range(1, n + 1):
        hint = random.choice(hints)
        dataset.append(generate_patient(i, risk_hint=hint, seed=seed))
    return dataset
