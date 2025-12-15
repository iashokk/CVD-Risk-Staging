# app.py
from __future__ import annotations

import io
import json
import pandas as pd
import streamlit as st

from schemas import normalize_input, validate_patient_record
from risk_engine import predict_record
from sample_data import generate_dataset

# ----------------------------
# Page setup
# ----------------------------
st.set_page_config(page_title="CVD Risk Staging", page_icon="🫀", layout="wide")

st.markdown(
    """
    <style>
      .card {
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 16px;
        padding: 16px 18px;
        background: rgba(255,255,255,0.03);
        margin-bottom: 12px;
      }

      /* Separate style for explanation boxes (so it doesn't look like a nested duplicate card) */
      .explain-card {
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 12px;
        padding: 12px 14px;
        background: rgba(255,255,255,0.02);
        margin-top: 8px;
      }

      .stage-badge {
        display: inline-block;
        padding: 6px 12px;
        border-radius: 999px;
        font-weight: 700;
        font-size: 14px;
        border: 1px solid rgba(255,255,255,0.14);
        background: rgba(255,255,255,0.05);
      }

      .hint {
        color: var(--text-color, #444);
        font-size: 13px;
      }

      .tiny {
        color: rgba(255,255,255,0.65);
        font-size: 12px;
      }
    </style>
    """,
    unsafe_allow_html=True
)

st.title("🫀 Cardiovascular Risk Staging")
st.caption(
    "**Early-stage prediction** using **Clinical data**, **Patient demographics**, and **Biomarkers**. "
    
)


# ----------------------------
# Helpers for UI
# ----------------------------

def explain_factor_ui(factor: str, pred: dict):
    """
    Converts technical rule triggers into simple UI explanations.
    Also adds context from derived metrics (BMI / pulse pressure / chol ratio) if available.
    Returns (title, explanation).
    """

    dm = pred.get("derived_metrics", {})
    bmi = dm.get("bmi")
    pulse_pressure = dm.get("pulse_pressure")
    chol_ratio = dm.get("chol_hdl_ratio")

    mapping = {
        "Blood pressure ≥ 140/90 (+2)": (
            "High Blood Pressure",
            "Your blood pressure is above the normal safe range (≥ 140/90). "
            "This increases strain on the heart and blood vessels over time."
        ),

        "LDL ≥ 160 mg/dL (+2)": (
            "High Bad Cholesterol (LDL)",
            "LDL is commonly called bad cholesterol. High LDL (≥ 160) can slowly narrow arteries "
            "and reduce blood flow to the heart."
        ),

        "Low HDL for sex (+1)": (
            "Low Good Cholesterol (HDL)",
            "HDL is the good cholesterol that helps remove bad cholesterol. "
            "Low HDL means the body is less effective at clearing cholesterol from blood vessels."
        ),

        "HbA1c 5.7–6.4% (+1)": (
            "Early Blood Sugar Warning (Pre-Diabetes)",
            "HbA1c reflects average sugar levels over the last 2–3 months. "
            "This range (5.7–6.4) indicates early warning, which can increase heart risk over time."
        ),

        "HbA1c ≥ 6.5% (+2)": (
            "High Blood Sugar (Diabetes Range)",
            "Sustained high sugar levels (HbA1c ≥ 6.5) can damage blood vessels and significantly increase heart risk."
        ),

        "Age ≥ 55 (+2)": (
            "Age-Related Risk",
            "Cardiovascular risk naturally increases with age due to changes in blood vessels and heart function."
        ),

        "Smoker (+2)": (
            "Smoking",
            "Smoking damages blood vessels and reduces oxygen delivery, increasing cardiovascular risk."
        ),

        "Family history of CVD (+2)": (
            "Family History of Heart Disease",
            "A family history increases inherited cardiovascular risk."
        ),

        "CRP ≥ 3 mg/L (+1)": (
            "High Inflammation Marker (CRP)",
            "CRP is a marker of inflammation. Higher inflammation is linked with increased heart disease risk."
        ),

        "BMI ≥ 30 (+1)": (
            "High Body Weight (BMI)",
            f"Your BMI is {bmi}. Higher body weight can increase strain on the heart and worsen other risk factors."
            if bmi is not None else
            "High BMI can increase strain on the heart and worsen other risk factors."
        ),
    }

    title, desc = mapping.get(
        factor,
        ("Health Indicator", "This factor contributed to the overall risk score.")
    )

    # Add small clarity lines (optional) using derived metrics
    if factor == "Blood pressure ≥ 140/90 (+2)" and pulse_pressure is not None:
        desc += f" (Pulse pressure: {pulse_pressure})"

    if factor == "LDL ≥ 160 mg/dL (+2)" and chol_ratio is not None:
        desc += f" (Chol/HDL ratio: {chol_ratio})"

    return title, desc


def stage_ui(stage: str):
    mapping = {
        "No risk": ("✅", "No risk", "Values look generally safe in this demo rule-set.", 15),
        "Early":   ("🟡", "Early", "Early warning signals. Good time for lifestyle & monitoring.", 40),
        "Medium":  ("🟠", "Medium", "Moderate risk. Consider clinician review & improvements.", 70),
        "High":    ("🔴", "High", "High risk signals. Seek clinical guidance soon.", 90),
    }
    return mapping.get(stage, ("ℹ️", stage, "Risk stage computed.", 50))


def stage_color_hint(stage: str) -> str:
    if stage == "No risk": return "Good"
    if stage == "Early": return "Watch"
    if stage == "Medium": return "Concern"
    if stage == "High": return "Critical"
    return "Info"


def display_patient_result(pred: dict):
    emoji, label, desc, prog = stage_ui(pred["risk_bucket"])

    # Main patient summary card
    st.markdown('<div class="card">', unsafe_allow_html=True)

    left, mid, right = st.columns([1.5, 1, 1])

    with left:
        st.markdown(
            f"""
            <div class="stage-badge">{emoji} Stage: {label} • {stage_color_hint(label)}</div>
            <div style="height:8px"></div>
            <div class="hint">{desc}</div>
            """,
            unsafe_allow_html=True
        )
        st.progress(prog)

    dm = pred.get("derived_metrics", {})
    with mid:
        st.metric("Risk Score", pred["risk_score"])
        st.metric("Confidence (demo)", pred["confidence"])
    with right:
        st.metric("BMI", dm.get("bmi", "-"))
        st.metric("Pulse Pressure", dm.get("pulse_pressure", "-"))
        st.metric("Chol/HDL Ratio", dm.get("chol_hdl_ratio", "-"))

    st.markdown('</div>', unsafe_allow_html=True)

    # Explanations shown OUTSIDE main card (clean UI)
    st.markdown("### Why this stage was assigned")

    expl = pred.get("explanation", [])

    if expl:
        for factor in expl:
            title, description = explain_factor_ui(factor, pred)

            st.markdown(
                f"""
                <div class="explain-card">
                <b>{title}</b>
                <div style="height:6px"></div>
                <span class="hint">{description}</span>
                </div>
                """,
                unsafe_allow_html=True
            )
    else:
        st.markdown(
            """
            <div class="explain-card">
              <b>No major risk factors detected</b><br/>
              <span class="hint">
                All key health indicators are within safe ranges in this demo.
              </span>
            </div>
            """,
            unsafe_allow_html=True
        )


# ----------------------------
# Sidebar: Navigation & tools
# ----------------------------
st.sidebar.header("Controls")
mode = st.sidebar.radio("Choose input mode", ["Manual Form","Upload JSON" ], index=0)

st.sidebar.markdown("---")
st.sidebar.markdown("**Output stages:** No risk / Early / Medium / High")

# ----------------------------
# Mode 1: Upload JSON
# ----------------------------
if mode == "Upload JSON":
    st.subheader("📤 Upload Patient JSON")
    st.caption("Upload a **single patient object** or a **list of patient objects** (array).")

    uploaded = st.file_uploader("Upload .json", type=["json"])

    if uploaded:
        try:
            raw = json.load(uploaded)
            records = normalize_input(raw)
            preds = [predict_record(r) for r in records]

            st.markdown("### Results")
            if len(preds) == 1:
                st.write(f"Patient: **{preds[0]['patient_id']}**")
                display_patient_result(preds[0])
            else:
                rows = []
                for p in preds:
                    dm = p.get("derived_metrics", {})
                    rows.append({
                        "patient_id": p["patient_id"],
                        "stage": p["risk_bucket"],
                        "score": p["risk_score"],
                        "confidence": p["confidence"],
                        "bmi": dm.get("bmi"),
                        "pulse_pressure": dm.get("pulse_pressure"),
                        "chol_hdl_ratio": dm.get("chol_hdl_ratio"),
                    })
                df = pd.DataFrame(rows)
                st.dataframe(df, use_container_width=True)

                st.markdown("### Patient details")
                for p in preds:
                    with st.expander(f"{p['patient_id']} → {p['risk_bucket']} (score {p['risk_score']})"):
                        display_patient_result(p)

            st.markdown("### Download")
            json_out = json.dumps(preds, indent=2)
            st.download_button("⬇️ Download results JSON", data=json_out, file_name="cvd_predictions.json", mime="application/json")

            df_out = pd.DataFrame([{
                "patient_id": p["patient_id"],
                "stage": p["risk_bucket"],
                "score": p["risk_score"],
                "confidence": p["confidence"],
                **p.get("derived_metrics", {})
            } for p in preds])

            csv_buf = io.StringIO()
            df_out.to_csv(csv_buf, index=False)
            st.download_button("⬇️ Download summary CSV", data=csv_buf.getvalue(), file_name="cvd_predictions.csv", mime="text/csv")

        except Exception as e:
            st.error(f"Could not process JSON: {e}")

    else:
        st.markdown(
            """
            <div class="card">
              <b>What to upload?</b><br/>
              <span class="tiny">A single patient JSON object or an array of objects.</span><br/><br/>
              <span class="tiny"><b>Keywords for report:</b> multimodal fusion, transformer attention, early-stage prediction,
              clinical data, patient demographics, biomarkers.</span>
            </div>
            """,
            unsafe_allow_html=True
        )

# ----------------------------
# Mode 2: Manual Form
# ----------------------------
elif mode == "Manual Form":
    st.subheader("🧾 Enter Patient Details (Manual Form)")
    

    with st.form("patient_form"):
        c1, c2, c3 = st.columns(3)

        with c1:
            patient_id = st.text_input("Patient ID", value="P-MANUAL-0001")
            age = st.number_input("Age", min_value=0, max_value=120, value=45)
            sex = st.selectbox("Sex", ["M", "F"], index=0)
            height_cm = st.number_input("Height (cm)", min_value=100, max_value=220, value=170)
            weight_kg = st.number_input("Weight (kg)", min_value=20, max_value=250, value=75)
            smoker = st.checkbox("Smoker", value=False)
            family = st.checkbox("Family history of CVD", value=False)

        with c2:
            systolic = st.number_input("Systolic BP", min_value=50, max_value=260, value=125)
            diastolic = st.number_input("Diastolic BP", min_value=30, max_value=180, value=80)
            hr = st.number_input("Resting Heart Rate", min_value=30, max_value=220, value=75)
            activity = st.number_input("Physical activity (mins/week)", min_value=0, max_value=1000, value=120)

        with c3:
            tc = st.number_input("Total Cholesterol (mg/dL)", min_value=50, max_value=600, value=180)
            ldl = st.number_input("LDL (mg/dL)", min_value=10, max_value=400, value=110)
            hdl = st.number_input("HDL (mg/dL)", min_value=5, max_value=200, value=50)
            tg = st.number_input("Triglycerides (mg/dL)", min_value=20, max_value=1000, value=140)
            hba1c = st.number_input("HbA1c (%)", min_value=3.0, max_value=15.0, value=5.4, step=0.1)
            crp = st.number_input("CRP (mg/L)", min_value=0.0, max_value=50.0, value=1.0, step=0.1)

        submitted = st.form_submit_button("Predict Stage ✅")

    if submitted:
        rec = {
            "patient_id": patient_id,
            "patient_demographics": {
                "age": age, "sex": sex, "height_cm": height_cm, "weight_kg": weight_kg,
                "smoker": smoker, "family_history_cvd": family
            },
            "clinical_data": {
                "systolic_bp": systolic, "diastolic_bp": diastolic,
                "resting_heart_rate": hr,
                "physical_activity_mins_per_week": activity,
                "diabetes": False,
                "hypertension_medication": False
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

        try:
            rec = validate_patient_record(rec)
            pred = predict_record(rec)

            st.markdown("### Result")
            display_patient_result(pred)

            st.markdown("### Download this patient result")
            st.download_button(
                "⬇️ Download patient result JSON",
                data=json.dumps(pred, indent=2),
                file_name=f"{patient_id}_prediction.json",
                mime="application/json"
            )

        except Exception as e:
            st.error(f"Validation failed: {e}")

# ----------------------------
# Mode 3: Generate Sample JSON
# ----------------------------
else:
    st.subheader("🧪 Generate Sample JSON (for demo)")
    st.caption("Creates realistic-looking patient JSON records with mixed stages.")

    col1, col2 = st.columns([1, 1])
    with col1:
        n = st.slider("Number of patients", 5, 200, 30, 5)
    with col2:
        seed = st.number_input("Seed", 1, 999999, 42)

    if st.button("Generate Sample Dataset"):
        dataset = generate_dataset(int(n), seed=int(seed))
        st.success(f"Generated {len(dataset)} sample patients.")
        st.markdown("### Preview (first 2)")
        st.json(dataset[:2])

        st.download_button(
            "⬇️ Download sample_patients.json",
            data=json.dumps(dataset, indent=2),
            file_name="sample_patients.json",
            mime="application/json"
        )

    st.markdown(
        """
        <div class="card">
          <b>Demo tip:</b><br/>
          <span class="tiny">Generate → download → Upload JSON → show batch staging.</span>
        </div>
        """,
        unsafe_allow_html=True
    )
