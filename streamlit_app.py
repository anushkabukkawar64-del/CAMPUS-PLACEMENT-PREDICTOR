"""Streamlit deployment entrypoint for Campus Placement Predictor."""

from __future__ import annotations

import html
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import EDA_PLOT_CATALOG, EDA_PLOTS_DIR, FEATURE_CONSTRAINTS, SELECTED_FEATURES  # noqa: E402
from backend.model_service import PlacementModelService, ValidationError  # noqa: E402

st.set_page_config(
    page_title="Campus Placement Predictor — Predict Potential. Empower Careers.",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

PROFILE_PRESETS = {
    "Strong Candidate": {
        "cgpa": 8.8,
        "internships_count": 3,
        "projects_count": 5,
        "coding_skill_score": 88.0,
        "communication_skill_score": 84.0,
    },
    "Balanced Profile": {
        "cgpa": 7.5,
        "internships_count": 1,
        "projects_count": 3,
        "coding_skill_score": 70.0,
        "communication_skill_score": 68.0,
    },
    "Needs Training": {
        "cgpa": 6.2,
        "internships_count": 0,
        "projects_count": 1,
        "coding_skill_score": 48.0,
        "communication_skill_score": 52.0,
    },
}

ABOUT_QA_SECTIONS = [
    (
        "What is the Campus Placement Predictor?",
        "Campus Placement Predictor is a supervised Machine Learning web application that predicts whether a final-year student is likely to be Placed or Not Placed based on key academic and skill readiness indicators.",
    ),
    (
        "Why is it needed & what problem does it solve?",
        "University placement cells handle large student cohorts and need an objective way to spot students who may struggle during campus drives early—so extra coding, project, internship, or communication mentoring can be arranged in time.",
    ),
    (
        "What dataset is used?",
        "The project uses student_placement_prediction_dataset_2026.csv containing 100,000 student records and 26 columns. Only the 5 selected student attributes (cgpa, internships_count, projects_count, coding_skill_score, communication_skill_score) and target (placement_status) are used for modeling; student_id and salary_package_lpa are excluded.",
    ),
    (
        "What preprocessing is performed?",
        "The dataset is audited for missing values and duplicates, target labels are standardized, an 80/20 stratified train-test split (80,000 train / 20,000 test) preserves class balance, and StandardScaler inside a Scikit-learn Pipeline standardizes numeric features without data leakage.",
    ),
    (
        "Which four algorithms are implemented?",
        "Exactly four classic classification models are trained and compared on the same split: Logistic Regression, Decision Tree, K-Nearest Neighbors (KNN), and Random Forest.",
    ),
    (
        "How are the models evaluated?",
        "Every model is measured on the 20,000-student test split using Accuracy, Precision, Recall, F1-score, ROC-AUC, Confusion Matrix, Classification Report, ROC Curve, Training Time, Prediction Time, and 5-fold × 2-repeat Stratified Cross-Validation (mean ± std).",
    ),
    (
        "How is the final model selected?",
        "No model is chosen by guesswork. A quantitative Decision Matrix scores all four algorithms across predictive performance, stability (CV standard deviation), training/prediction speed, interpretability, and computational efficiency—and automatically selects the highest-scoring pipeline.",
    ),
    (
        "How does student prediction work?",
        "When you enter a student’s CGPA, internships, projects, coding score, and communication score, the Python backend validates inputs, runs the saved .joblib pipeline, and returns the predicted status, probability, explanation, and recommendations.",
    ),
    (
        "What are the limitations of the project?",
        "Using only 5 numeric features yields modest separability (~55–56% accuracy) because real placement outcomes also depend on factors like interview performance, company hiring demand, backlogs, and domain fit. Predictions should guide early mentoring rather than act as final verdicts.",
    ),
]


def render_html(raw_html: str) -> None:
    """Render HTML cleanly without CommonMark 4-space code block indentation bugs."""
    cleaned = "\n".join(line.lstrip() for line in raw_html.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading ML pipeline and evaluation metrics...")
def get_service_and_results() -> tuple[PlacementModelService, dict[str, Any]]:
    service = PlacementModelService()
    if service.model is None or service.evaluation_results is None:
        from backend.train_model import train_and_evaluate

        train_and_evaluate()
        service.reload()
    return service, service.evaluation_results or {}


def init_session_state() -> None:
    if "theme" not in st.session_state:
        st.session_state.theme = "light"
    if "page" not in st.session_state:
        st.session_state.page = "Overview"
    for key, spec in FEATURE_CONSTRAINTS.items():
        s_key = f"input_{key}"
        if s_key not in st.session_state:
            st.session_state[s_key] = int(spec["defaultValue"]) if spec.get("integer") else float(spec["defaultValue"])
    if "last_prediction" not in st.session_state:
        st.session_state.last_prediction = None


def inject_theme_css(theme: str) -> None:
    is_dark = theme == "dark"
    vars_css = (
        """
        --bg-canvas: #0D1105;
        --bg-gradient: radial-gradient(900px 520px at 10% -5%, rgba(51, 67, 43, 0.34), transparent 65%),
                       radial-gradient(760px 520px at 94% 10%, rgba(196, 134, 109, 0.10), transparent 62%),
                       linear-gradient(180deg, #0D1105 0%, #121706 100%);
        --sidebar-bg: #131907;
        --card-bg: #1D2509;
        --elevated-bg: #28341E;
        --tint-bg: #33432B;
        --text-primary: #FAF5EA;
        --text-secondary: #DEC59E;
        --text-muted: #A9B592;
        --accent-primary: #DEC59E;
        --accent-secondary: #8FA668;
        --accent-copper: #C4866D;
        --accent-copper-text: #E2A288;
        --border-subtle: rgba(222, 197, 158, 0.16);
        --border-accent: rgba(143, 166, 104, 0.36);
        --hero-bg: linear-gradient(135deg, #2B3A23 0%, #3C4F32 54%, #6A784D 100%);
        --grad-primary: linear-gradient(135deg, #C4866D 0%, #D49C81 52%, #DEC59E 100%);
        --btn-text: #1B2207;
        --chart-track: #141A07;
        --chart-placed-start: #8FA668;
        --chart-placed-end: #DEC59E;
        --chart-notplaced-start: #C4866D;
        --chart-notplaced-end: #E6B9A3;
        --success-bg: rgba(106, 120, 77, 0.28);
        --success-border: rgba(143, 166, 104, 0.55);
        --success-text: #D7E6BE;
        --support-bg: rgba(196, 134, 109, 0.22);
        --support-border: rgba(217, 153, 127, 0.50);
        --support-text: #F2C4B0;
        """
        if is_dark
        else """
        --bg-canvas: #F8F4EC;
        --bg-gradient: radial-gradient(960px 560px at 8% -6%, rgba(222, 197, 158, 0.38), transparent 65%),
                       radial-gradient(780px 520px at 94% 10%, rgba(106, 120, 77, 0.11), transparent 62%),
                       linear-gradient(180deg, #FAF6EE 0%, #F3ECE0 100%);
        --sidebar-bg: #FCF9F3;
        --card-bg: #FFFFFF;
        --elevated-bg: #FAF6EE;
        --tint-bg: #F4ECDD;
        --text-primary: #202808;
        --text-secondary: #33432B;
        --text-muted: #5A6641;
        --accent-primary: #33432B;
        --accent-secondary: #6A784D;
        --accent-copper: #C4866D;
        --accent-copper-text: #9E5E44;
        --border-subtle: rgba(32, 40, 8, 0.10);
        --border-accent: rgba(106, 120, 77, 0.28);
        --hero-bg: linear-gradient(135deg, #202808 0%, #33432B 56%, #53623B 100%);
        --grad-primary: linear-gradient(135deg, #33432B 0%, #4E603B 55%, #6A784D 100%);
        --btn-text: #FAF6EE;
        --chart-track: #EDE5D5;
        --chart-placed-start: #33432B;
        --chart-placed-end: #6A784D;
        --chart-notplaced-start: #C4866D;
        --chart-notplaced-end: #DEC59E;
        --success-bg: #EDF4E7;
        --success-border: #9CB283;
        --success-text: #263B1A;
        --support-bg: #FBF0EC;
        --support-border: #DFB2A0;
        --support-text: #944E34;
        """
    )

    render_html(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

        :root {{
          {vars_css}
          --font-display: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
          --font-body: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }}

        html, body, [data-testid="stAppViewContainer"], .stApp {{
          background-color: var(--bg-canvas) !important;
          background-image: var(--bg-gradient) !important;
          color: var(--text-primary) !important;
          font-family: var(--font-body) !important;
        }}

        [data-testid="stHeader"] {{
          background: transparent !important;
        }}

        [data-testid="stSidebar"] {{
          background-color: var(--sidebar-bg) !important;
          border-right: 1px solid var(--border-subtle) !important;
        }}

        [data-testid="stSidebar"] * {{
          color: var(--text-primary) !important;
        }}

        [data-testid="stWidgetLabel"] *,
        [data-testid="stSlider"] label,
        [data-testid="stSelectbox"] label,
        [data-testid="stCaptionContainer"] *,
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] li {{
          color: var(--text-primary) !important;
        }}

        [data-testid="stForm"] {{
          background: var(--card-bg) !important;
          border: 1px solid var(--border-subtle) !important;
          border-radius: 18px !important;
          padding: 20px !important;
        }}

        [data-baseweb="select"] > div {{
          background-color: var(--elevated-bg) !important;
          color: var(--text-primary) !important;
          border-color: var(--border-accent) !important;
        }}

        h1, h2, h3, h4 {{
          font-family: var(--font-display) !important;
          color: var(--text-primary) !important;
          letter-spacing: -0.02em;
        }}

        p, li, span, label {{
          font-family: var(--font-body);
        }}

        .block-container {{
          padding-top: 2rem !important;
          padding-bottom: 3rem !important;
          max-width: 1180px !important;
        }}

        .cpp-eyebrow {{
          display: inline-block;
          font-size: 0.76rem;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.08em;
          color: var(--accent-copper-text);
          margin-bottom: 6px;
        }}

        .cpp-hero {{
          border-radius: 18px;
          background: var(--hero-bg);
          border: 1px solid rgba(222, 197, 158, 0.24);
          padding: 34px 36px;
          color: #FAF6EE;
          margin-bottom: 22px;
          box-shadow: 0 20px 44px rgba(18, 24, 4, 0.22);
        }}

        .cpp-hero h1 {{
          color: #FAF6EE !important;
          font-size: 2.15rem !important;
          font-weight: 800 !important;
          line-height: 1.15;
          margin: 8px 0 12px !important;
        }}

        .cpp-hero p {{
          color: rgba(250, 246, 238, 0.90) !important;
          font-size: 1rem;
          line-height: 1.6;
          max-width: 64ch;
          margin: 0;
        }}

        .cpp-hero-pill {{
          display: inline-block;
          padding: 5px 12px;
          border-radius: 999px;
          background: rgba(222, 197, 158, 0.16);
          border: 1px solid rgba(222, 197, 158, 0.30);
          color: #DEC59E;
          font-size: 0.76rem;
          font-weight: 600;
        }}

        .cpp-card {{
          background: var(--card-bg);
          border: 1px solid var(--border-subtle);
          border-radius: 18px;
          padding: 22px;
          margin-bottom: 16px;
          transition: transform 220ms ease, border-color 220ms ease;
        }}

        .cpp-card:hover {{
          border-color: var(--border-accent);
        }}

        .cpp-card-tint {{
          background: var(--tint-bg);
          border: 1px solid var(--border-accent);
        }}

        .cpp-kpi-val {{
          font-family: var(--font-display);
          font-size: 1.95rem;
          font-weight: 800;
          color: var(--text-primary);
          line-height: 1.15;
        }}

        .cpp-kpi-label {{
          font-size: 0.9rem;
          font-weight: 600;
          color: var(--text-secondary);
          margin-top: 6px;
        }}

        .cpp-kpi-meta {{
          font-size: 0.78rem;
          color: var(--text-muted);
          margin-top: 4px;
        }}

        .cpp-pill {{
          display: inline-block;
          padding: 4px 11px;
          border-radius: 999px;
          font-size: 0.75rem;
          font-weight: 600;
          background: var(--tint-bg);
          color: var(--text-primary);
          border: 1px solid var(--border-accent);
        }}

        .cpp-result-placed {{
          background: var(--success-bg);
          border: 1px solid var(--success-border);
          color: var(--success-text);
          border-radius: 18px;
          padding: 22px;
        }}

        .cpp-result-support {{
          background: var(--support-bg);
          border: 1px solid var(--support-border);
          color: var(--support-text);
          border-radius: 18px;
          padding: 22px;
        }}

        .cpp-bar-track {{
          height: 10px;
          border-radius: 999px;
          background: var(--chart-track);
          overflow: hidden;
          margin-top: 6px;
        }}

        .cpp-bar-fill {{
          height: 100%;
          border-radius: 999px;
          background: var(--grad-primary);
        }}

        .stButton > button {{
          border-radius: 12px !important;
          font-family: var(--font-display) !important;
          font-weight: 700 !important;
          border: 1px solid var(--border-accent) !important;
          background: var(--elevated-bg) !important;
          color: var(--text-primary) !important;
        }}

        .stButton > button[kind="primary"] {{
          background: var(--grad-primary) !important;
          color: var(--btn-text) !important;
          border: none !important;
        }}

        .stButton > button[kind="primary"] * {{
          color: var(--btn-text) !important;
        }}
        </style>
        """
    )


def render_donut_html(placed: int, not_placed: int) -> str:
    total = max(placed + not_placed, 1)
    placed_pct = (placed / total) * 100
    not_placed_pct = (not_placed / total) * 100
    radius = 70
    circ = 2 * math.pi * radius
    placed_arc = (placed / total) * circ
    not_placed_arc = circ - placed_arc

    return (
        f'<div style="display:flex;align-items:center;justify-content:center;gap:24px;flex-wrap:wrap;padding:8px 0;">'
        f'<svg width="180" height="180" viewBox="0 0 180 180" role="img" aria-label="Placement distribution">'
        f'<defs>'
        f'<linearGradient id="stPlacedGrad" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" style="stop-color:var(--chart-placed-start)" />'
        f'<stop offset="100%" style="stop-color:var(--chart-placed-end)" />'
        f'</linearGradient>'
        f'<linearGradient id="stNotPlacedGrad" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" style="stop-color:var(--chart-notplaced-start)" />'
        f'<stop offset="100%" style="stop-color:var(--chart-notplaced-end)" />'
        f'</linearGradient>'
        f'</defs>'
        f'<circle cx="90" cy="90" r="{radius}" fill="none" stroke="var(--chart-track)" stroke-width="20" />'
        f'<circle cx="90" cy="90" r="{radius}" fill="none" stroke="url(#stNotPlacedGrad)" stroke-width="20" stroke-dasharray="{not_placed_arc} {circ}" stroke-dashoffset="{-placed_arc}" transform="rotate(-90 90 90)" />'
        f'<circle cx="90" cy="90" r="{radius}" fill="none" stroke="url(#stPlacedGrad)" stroke-width="20" stroke-dasharray="{placed_arc} {circ}" stroke-dashoffset="0" stroke-linecap="round" transform="rotate(-90 90 90)" />'
        f'<text x="90" y="85" text-anchor="middle" font-family="Plus Jakarta Sans, sans-serif" font-size="20" font-weight="800" fill="var(--text-primary)">{total:,}</text>'
        f'<text x="90" y="105" text-anchor="middle" font-family="Inter, sans-serif" font-size="11.5" font-weight="600" fill="var(--text-muted)">Students</text>'
        f'</svg>'
        f'<div style="display:flex;flex-direction:column;gap:12px;min-width:190px;">'
        f'<div style="padding:10px 14px;border-radius:12px;background:var(--elevated-bg);border:1px solid var(--border-subtle);display:flex;justify-content:space-between;align-items:center;gap:14px;">'
        f'<div><div style="font-weight:600;font-size:0.9rem;color:var(--text-primary);">Placed</div>'
        f'<div style="font-size:0.76rem;color:var(--text-muted);">{placed_pct:.2f}% of records</div></div>'
        f'<strong style="font-family:var(--font-display);color:var(--accent-primary);">{placed:,}</strong>'
        f'</div>'
        f'<div style="padding:10px 14px;border-radius:12px;background:var(--elevated-bg);border:1px solid var(--border-subtle);display:flex;justify-content:space-between;align-items:center;gap:14px;">'
        f'<div><div style="font-weight:600;font-size:0.9rem;color:var(--text-primary);">Not Placed</div>'
        f'<div style="font-size:0.76rem;color:var(--text-muted);">{not_placed_pct:.2f}% of records</div></div>'
        f'<strong style="font-family:var(--font-display);color:var(--accent-copper-text);">{not_placed:,}</strong>'
        f'</div>'
        f'</div>'
        f'</div>'
    )


def render_overview(results: dict[str, Any]) -> None:
    dataset = results["dataset"]
    models = results["models"]
    selected = next((m for m in models if m["selected"]), models[0])

    render_html(
        """
        <div class="cpp-hero">
          <span class="cpp-hero-pill">University Placement Decision Support</span>
          <h1>Turning Student Readiness Into Placement Insights.</h1>
          <p>
            Predict final-year student placement outcomes from CGPA, internships, projects, coding skills,
            and communication skills so the placement cell can support students who need extra training.
          </p>
        </div>
        """
    )

    c1, c2, c3, c4 = st.columns(4)
    kpis = [
        (c1, "Dataset", f"{dataset['cleaned_records']:,}", "Student Records", f"{dataset['total_columns']} columns · {len(dataset['selected_features'])} inputs"),
        (c2, f"{dataset['placed_pct']:.1f}%", f"{dataset['placed_count']:,}", "Placed Students", "Historical positive outcomes"),
        (c3, f"{dataset['not_placed_pct']:.1f}%", f"{dataset['not_placed_count']:,}", "Not Placed Students", "Target group for mentoring"),
        (c4, "Decision Matrix", str(len(models)), "ML Algorithms Evaluated", f"Selected: {selected['short_name']} ({selected['accuracy']}%)"),
    ]
    for col, badge, val, label, meta in kpis:
        with col:
            render_html(
                f"""
                <div class="cpp-card">
                  <span class="cpp-pill">{html.escape(badge)}</span>
                  <div class="cpp-kpi-val" style="margin-top:14px;">{html.escape(val)}</div>
                  <div class="cpp-kpi-label">{html.escape(label)}</div>
                  <div class="cpp-kpi-meta">{html.escape(meta)}</div>
                </div>
                """
            )

    left, right = st.columns(2)
    with left:
        render_html(
            f"""
            <div class="cpp-card">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px;">
                <div>
                  <h3 style="margin:0;font-size:1.1rem;">Placement Distribution</h3>
                  <p style="margin:4px 0 0;font-size:0.86rem;color:var(--text-secondary);">Outcome breakdown across all {dataset['cleaned_records']:,} records in {html.escape(dataset['source_name'])}.</p>
                </div>
                <span class="cpp-pill">Actual Dataset</span>
              </div>
              {render_donut_html(dataset['placed_count'], dataset['not_placed_count'])}
            </div>
            """
        )

    with right:
        render_html(
            f"""
            <div class="cpp-card cpp-card-tint">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:12px;">
                <div>
                  <h3 style="margin:0;font-size:1.1rem;">Selected Model: {html.escape(selected['name'])}</h3>
                  <p style="margin:4px 0 0;font-size:0.86rem;color:var(--text-secondary);">Chosen dynamically by the Decision Matrix ({selected['decision_matrix']['overall_score']}/10).</p>
                </div>
                <span class="cpp-pill">{html.escape(selected['short_name'])}</span>
              </div>
              <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;">
                <div style="background:var(--card-bg);padding:12px;border-radius:12px;border:1px solid var(--border-subtle);">
                  <div style="font-size:0.74rem;color:var(--text-muted);font-weight:600;">Accuracy</div>
                  <div style="font-family:var(--font-display);font-size:1.3rem;font-weight:800;color:var(--accent-primary);">{selected['accuracy']}%</div>
                </div>
                <div style="background:var(--card-bg);padding:12px;border-radius:12px;border:1px solid var(--border-subtle);">
                  <div style="font-size:0.74rem;color:var(--text-muted);font-weight:600;">F1 Score</div>
                  <div style="font-family:var(--font-display);font-size:1.3rem;font-weight:800;">{selected['f1_score']}%</div>
                </div>
                <div style="background:var(--card-bg);padding:12px;border-radius:12px;border:1px solid var(--border-subtle);">
                  <div style="font-size:0.74rem;color:var(--text-muted);font-weight:600;">ROC-AUC</div>
                  <div style="font-family:var(--font-display);font-size:1.3rem;font-weight:800;color:var(--accent-copper-text);">{selected['roc_auc']}%</div>
                </div>
              </div>
            </div>
            """
        )
        if st.button("Open Student Predictor →", type="primary", use_container_width=True):
            st.session_state.page = "Predict Placement"
            st.rerun()

    render_html(
        """
        <div class="cpp-card">
          <h3 style="margin:0 0 6px;font-size:1.1rem;">How It Works</h3>
          <p style="margin:0 0 14px;font-size:0.86rem;color:var(--text-secondary);">A transparent three-step workflow from student attributes to placement prediction and coaching guidance.</p>
          <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;">
            <div style="background:var(--elevated-bg);padding:16px;border-radius:14px;border:1px solid var(--border-subtle);">
              <span class="cpp-pill">01</span>
              <h4 style="margin:10px 0 6px;font-size:0.98rem;">Enter Student Profile</h4>
              <p style="margin:0;font-size:0.84rem;color:var(--text-secondary);">Provide CGPA, internship count, project count, coding skill score, and communication skill score.</p>
            </div>
            <div style="background:var(--elevated-bg);padding:16px;border-radius:14px;border:1px solid var(--border-subtle);">
              <span class="cpp-pill">02</span>
              <h4 style="margin:10px 0 6px;font-size:0.98rem;">ML Pipeline Evaluation</h4>
              <p style="margin:0;font-size:0.84rem;color:var(--text-secondary);">Inputs are validated, standardized with StandardScaler, and scored by the selected classification pipeline.</p>
            </div>
            <div style="background:var(--elevated-bg);padding:16px;border-radius:14px;border:1px solid var(--border-subtle);">
              <span class="cpp-pill">03</span>
              <h4 style="margin:10px 0 6px;font-size:0.98rem;">Outcome &amp; Guidance</h4>
              <p style="margin:0;font-size:0.84rem;color:var(--text-secondary);">Receive placement status, probability score, clear feature explanation, and preparation tips.</p>
            </div>
          </div>
        </div>
        """
    )


def render_predict(service: PlacementModelService, results: dict[str, Any]) -> None:
    render_html(
        """
        <span class="cpp-eyebrow">Interactive Predictor</span>
        <h1 style="margin:0 0 8px;">Predict Campus Placement</h1>
        <p style="color:var(--text-secondary);margin-bottom:22px;">
          Enter a student's CGPA, internships, projects, coding skill score, and communication skill score to run genuine inference on the saved ML pipeline.
        </p>
        """
    )

    p1, p2, p3, p4 = st.columns([1, 1, 1, 1])
    for col, (preset_name, preset_vals) in zip((p1, p2, p3), PROFILE_PRESETS.items()):
        with col:
            if st.button(preset_name, use_container_width=True):
                for k, v in preset_vals.items():
                    spec = FEATURE_CONSTRAINTS[k]
                    st.session_state[f"input_{k}"] = int(v) if spec.get("integer") else float(v)
                st.session_state.last_prediction = None
                st.rerun()
    with p4:
        if st.button("Reset Defaults", use_container_width=True):
            for k, spec in FEATURE_CONSTRAINTS.items():
                st.session_state[f"input_{k}"] = int(spec["defaultValue"]) if spec.get("integer") else float(spec["defaultValue"])
            st.session_state.last_prediction = None
            st.rerun()

    left, right = st.columns([1.35, 1.0], gap="large")
    with left:
        with st.form("predict_form"):
            st.subheader("Student Attributes (5 Model Inputs)")
            payload: dict[str, Any] = {}
            for key in SELECTED_FEATURES:
                spec = FEATURE_CONSTRAINTS[key]
                if spec.get("integer"):
                    payload[key] = st.slider(
                        spec["label"],
                        min_value=int(spec["min"]),
                        max_value=int(spec["max"]),
                        step=int(spec["step"]),
                        help=spec["hint"],
                        key=f"input_{key}",
                    )
                else:
                    payload[key] = st.slider(
                        spec["label"],
                        min_value=float(spec["min"]),
                        max_value=float(spec["max"]),
                        step=float(spec["step"]),
                        help=spec["hint"],
                        key=f"input_{key}",
                    )

            submitted = st.form_submit_button("Predict Placement →", type="primary", use_container_width=True)
            if submitted:
                try:
                    st.session_state.last_prediction = service.predict(payload)
                except ValidationError as exc:
                    st.error(str(exc))

    with right:
        res = st.session_state.last_prediction
        if res:
            is_placed = bool(res["placed"])
            box_cls = "cpp-result-placed" if is_placed else "cpp-result-support"
            title = "Likely Placed" if is_placed else "Additional Training Recommended"
            prob_txt = f"{res['placed_probability']:.1f}%" if res.get("probability_supported") else res["outcome"]
            render_html(
                f"""
                <div class="{box_cls}">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                    <span class="cpp-pill">{html.escape(res['outcome'])}</span>
                    <span style="font-size:0.8rem;font-weight:600;">{html.escape(res['model_used'])}</span>
                  </div>
                  <h3 style="margin:4px 0 8px;">{html.escape(title)}</h3>
                  <p style="font-size:0.9rem;margin:0 0 14px;">{html.escape(res['explanation']['summary'])}</p>
                  <div style="background:var(--card-bg);padding:14px;border-radius:12px;border:1px solid var(--border-subtle);">
                    <div style="display:flex;justify-content:space-between;align-items:baseline;">
                      <span style="font-size:0.84rem;font-weight:600;color:var(--text-secondary);">Placement Probability</span>
                      <strong style="font-family:var(--font-display);font-size:1.45rem;">{prob_txt}</strong>
                    </div>
                    <div class="cpp-bar-track">
                      <div class="cpp-bar-fill" style="width:{res['confidence_score']}%;"></div>
                    </div>
                    <div style="font-size:0.78rem;color:var(--text-muted);margin-top:8px;">
                      Outcome confidence: <strong>{res['confidence_score']:.1f}%</strong>
                    </div>
                  </div>
                </div>
                """
            )

            strengths = res["explanation"].get("strengths", [])
            gaps = res["explanation"].get("areas_to_improve", [])
            recs = res.get("recommendations", [])

            if strengths:
                render_html(
                    "<div class='cpp-card' style='margin-top:14px;'><strong>Positive Profile Drivers</strong><ul>"
                    + "".join(f"<li>{html.escape(s)}</li>" for s in strengths)
                    + "</ul></div>"
                )
            if gaps:
                render_html(
                    "<div class='cpp-card' style='margin-top:14px;'><strong>Areas Below Placed Cohort Mean</strong><ul>"
                    + "".join(f"<li>{html.escape(g)}</li>" for g in gaps)
                    + "</ul></div>"
                )
            if recs:
                render_html(
                    "<div class='cpp-card cpp-card-tint' style='margin-top:14px;'><strong>Recommended Next Steps</strong><ul>"
                    + "".join(f"<li>{html.escape(r)}</li>" for r in recs)
                    + "</ul></div>"
                )
        else:
            norm_vals = []
            bars_html = ""
            for key in SELECTED_FEATURES:
                spec = FEATURE_CONSTRAINTS[key]
                val = float(st.session_state[f"input_{key}"])
                pct = max(0.0, min(100.0, ((val - spec["min"]) / (spec["max"] - spec["min"])) * 100))
                norm_vals.append(pct)
                val_str = f"{int(round(val))}" if spec.get("integer") else f"{val:.1f}{spec['unit']}"
                bars_html += (
                    f'<div style="margin-bottom:10px;">'
                    f'<div style="display:flex;justify-content:space-between;font-size:0.82rem;">'
                    f'<span>{html.escape(spec["label"])}</span><strong>{html.escape(val_str)}</strong>'
                    f'</div>'
                    f'<div class="cpp-bar-track"><div class="cpp-bar-fill" style="width:{pct:.1f}%;"></div></div>'
                    f'</div>'
                )
            readiness = sum(norm_vals) / len(norm_vals)
            render_html(
                f"""
                <div class="cpp-card">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
                    <div>
                      <span class="cpp-eyebrow">Live Summary</span>
                      <h3 style="margin:0;font-size:1.08rem;">Student Profile Snapshot</h3>
                    </div>
                    <span class="cpp-pill">Readiness {readiness:.1f}%</span>
                  </div>
                  {bars_html}
                  <p style="font-size:0.8rem;color:var(--text-muted);margin:12px 0 0;">
                    Selected pipeline: <strong>{html.escape(results.get('selected_model_name', 'Logistic Regression'))}</strong>. Click <strong>Predict Placement →</strong> to evaluate.
                  </p>
                </div>
                """
            )


def render_insights(results: dict[str, Any]) -> None:
    models = results["models"]
    best = next((m for m in models if m["selected"]), models[0])
    split_info = results["split_info"]

    render_html(
        f"""
        <span class="cpp-eyebrow">Evaluation Benchmark</span>
        <h1 style="margin:0 0 8px;">Model Insights &amp; Decision Matrix</h1>
        <p style="color:var(--text-secondary);margin-bottom:20px;">
          Real evaluation results for all four classification models trained on {split_info['train_size']:,} records and tested on {split_info['test_size']:,} held-out records.
        </p>
        <div class="cpp-card cpp-card-tint">
          <span class="cpp-pill">Decision Matrix Winner</span>
          <h3 style="margin:10px 0 6px;">Why {html.escape(best['name'])} Was Selected ({best['decision_matrix']['overall_score']}/10)</h3>
          <p style="margin:0;font-size:0.9rem;color:var(--text-secondary);">{html.escape(results['selection_rationale'])}</p>
        </div>
        """
    )

    st.subheader("Complete Model Comparison")
    comp_df = pd.DataFrame(
        [
            {
                "Algorithm": f"{m['name']} ★" if m["selected"] else m["name"],
                "Accuracy (%)": m["accuracy"],
                "Precision (%)": m["precision"],
                "Recall (%)": m["recall"],
                "F1 Score (%)": m["f1_score"],
                "ROC-AUC (%)": m["roc_auc"],
                "Repeated CV": f"{m['cv_mean']:.2f}% ± {m['cv_std']:.2f}%",
                "Train Time (s)": m["train_time_sec"],
                "Predict Time (s)": m["predict_time_sec"],
            }
            for m in models
        ]
    )
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

    c_left, c_right = st.columns(2)
    with c_left:
        metric_choice = st.selectbox(
            "Compare Metric Visually",
            options=["accuracy", "precision", "recall", "f1_score", "roc_auc", "cv_mean"],
            format_func=lambda k: {
                "accuracy": "Accuracy (%)",
                "precision": "Precision (%)",
                "recall": "Recall (%)",
                "f1_score": "F1 Score (%)",
                "roc_auc": "ROC-AUC (%)",
                "cv_mean": "Repeated CV Mean (%)",
            }[k],
        )
        sorted_m = sorted(models, key=lambda x: x[metric_choice], reverse=True)
        bars = "".join(
            f'<div style="margin-bottom:12px;">'
            f'<div style="display:flex;justify-content:space-between;font-size:0.86rem;">'
            f'<strong>{html.escape(m["name"])}{" (Selected)" if m["selected"] else ""}</strong>'
            f'<strong>{m[metric_choice]:.2f}%</strong>'
            f'</div>'
            f'<div class="cpp-bar-track"><div class="cpp-bar-fill" style="width:{m[metric_choice]}%;"></div></div>'
            f'</div>'
            for m in sorted_m
        )
        render_html(f'<div class="cpp-card">{bars}</div>')

    with c_right:
        render_html(
            f"""
            <div class="cpp-card">
              <h3 style="margin:0 0 8px;font-size:1.05rem;">Validation &amp; Why 1–2% Difference Isn't Decisive</h3>
              <p style="font-size:0.86rem;color:var(--text-secondary);margin-bottom:10px;">
                <strong>Split &amp; CV:</strong> Stratified 80/20 split ({split_info['train_size']:,} train / {split_info['test_size']:,} test) + {html.escape(split_info['cv_strategy'])}.
              </p>
              <p style="font-size:0.86rem;color:var(--text-secondary);margin:0;">
                {html.escape(split_info['accuracy_difference_note'])}
              </p>
            </div>
            """
        )

    st.subheader("Advantages & Limitations of Each Algorithm")
    adv_cols = st.columns(2)
    for idx, m in enumerate(models):
        with adv_cols[idx % 2]:
            render_html(
                f"""
                <div class="cpp-card {'cpp-card-tint' if m['selected'] else ''}">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <strong>{html.escape(m['name'])}</strong>
                    <span class="cpp-pill">{'Selected' if m['selected'] else f"{m['decision_matrix']['overall_score']}/10"}</span>
                  </div>
                  <p style="font-size:0.83rem;margin:0 0 4px;"><strong>Pros:</strong> {html.escape(m['advantages'])}</p>
                  <p style="font-size:0.83rem;color:var(--text-muted);margin:0;"><strong>Limits:</strong> {html.escape(m['limitations'])}</p>
                </div>
                """
            )

    st.subheader("Confusion Matrix & Classification Report")
    diag_name = st.selectbox("Select Model to Inspect", [m["name"] for m in models])
    diag_m = next(m for m in models if m["name"] == diag_name)
    cm = diag_m["confusion_matrix"]
    rep = diag_m["classification_report"]

    dc1, dc2 = st.columns(2)
    with dc1:
        cm_df = pd.DataFrame(
            [[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]],
            index=["Actual: Not Placed", "Actual: Placed"],
            columns=["Predicted: Not Placed", "Predicted: Placed"],
        )
        st.dataframe(cm_df, use_container_width=True)
    with dc2:
        rep_df = pd.DataFrame(
            [
                {
                    "Class / Avg": label,
                    "Precision (%)": vals["precision"],
                    "Recall (%)": vals["recall"],
                    "F1 Score (%)": vals["f1_score"],
                    "Support": vals["support"],
                }
                for label, vals in rep.items()
                if isinstance(vals, dict)
            ]
        )
        st.dataframe(rep_df, use_container_width=True, hide_index=True)

    roc_path = EDA_PLOTS_DIR / "roc_curves.png"
    if roc_path.is_file():
        st.subheader("ROC Curves Comparison")
        st.image(str(roc_path), caption="ROC Curves across all 4 models on the 20,000-student test split.", use_container_width=True)

    st.subheader("Final Model Selection Decision Matrix")
    dm_df = pd.DataFrame(
        [
            {
                "Algorithm": f"{m['name']} ★" if m["selected"] else m["name"],
                "Performance (35%)": m["decision_matrix"]["predictive_performance"],
                "Stability (20%)": m["decision_matrix"]["stability"],
                "Speed (20%)": m["decision_matrix"]["speed"],
                "Interpretability (15%)": m["decision_matrix"]["interpretability"],
                "Compute Efficiency (10%)": m["decision_matrix"]["computational_efficiency"],
                "Total Score (/10)": m["decision_matrix"]["overall_score"],
            }
            for m in sorted(models, key=lambda x: x["decision_matrix"]["overall_score"], reverse=True)
        ]
    )
    st.dataframe(dm_df, use_container_width=True, hide_index=True)


def render_analytics(results: dict[str, Any]) -> None:
    dataset = results["dataset"]

    render_html(
        f"""
        <span class="cpp-eyebrow">Dataset Audit &amp; EDA</span>
        <h1 style="margin:0 0 8px;">Dataset &amp; Analytics</h1>
        <p style="color:var(--text-secondary);margin-bottom:20px;">
          Verified profile, data cleaning audit, preprocessing pipeline, and exploratory plots from {html.escape(dataset['source_name'])}.
        </p>
        """
    )

    k1, k2, k3, k4 = st.columns(4)
    cards = [
        (k1, f"{dataset['cleaned_records']:,}", "Total Records", f"Missing: {dataset['missing_values_total']} · Dupes: {dataset['duplicate_rows']}"),
        (k2, str(dataset["total_columns"]), "Total Columns", f"{len(dataset['selected_features'])} selected features + target"),
        (k3, f"{dataset['placed_count']:,}", f"Placed ({dataset['placed_pct']:.2f}%)", f"Target: {dataset['target_variable']}"),
        (k4, f"{dataset['not_placed_count']:,}", f"Not Placed ({dataset['not_placed_pct']:.2f}%)", f"Target: {dataset['target_variable']}"),
    ]
    for col, val, label, meta in cards:
        with col:
            render_html(
                f"""
                <div class="cpp-card">
                  <div class="cpp-kpi-val">{html.escape(val)}</div>
                  <div class="cpp-kpi-label">{html.escape(label)}</div>
                  <div class="cpp-kpi-meta">{html.escape(meta)}</div>
                </div>
                """
            )

    c1, c2 = st.columns(2)
    with c1:
        render_html(
            f"""
            <div class="cpp-card">
              <h3 style="margin:0 0 10px;font-size:1.08rem;">Placement Distribution</h3>
              {render_donut_html(dataset['placed_count'], dataset['not_placed_count'])}
            </div>
            """
        )
    with c2:
        cohort_df = pd.DataFrame(
            [
                {
                    "Feature": item["label"],
                    "Placed Mean": item["placed_mean"],
                    "Not Placed Mean": item["not_placed_mean"],
                    "Overall Mean": item["overall_mean"],
                    "Observed Range": f"{item['min']} – {item['max']}",
                }
                for item in dataset.get("cohort_averages", [])
            ]
        )
        render_html("<div class='cpp-card'><h3 style='margin:0 0 8px;font-size:1.08rem;'>Cohort Score Comparison</h3></div>")
        st.dataframe(cohort_df, use_container_width=True, hide_index=True)

    a1, a2 = st.columns(2)
    with a1:
        excluded_html = "".join(
            f"<li><code>{html.escape(col['name'])}</code> — {html.escape(col['reason'])}</li>"
            for col in dataset["excluded_columns"]
        )
        selected_html = " ".join(f"<span class='cpp-pill'>{html.escape(f)}</span>" for f in dataset["selected_features"])
        render_html(
            f"""
            <div class="cpp-card">
              <h3 style="margin:0 0 8px;font-size:1.08rem;">Schema, Cleaning &amp; Audit</h3>
              <p style="font-size:0.86rem;color:var(--text-secondary);">{html.escape(dataset['cleaning_summary'])}</p>
              <div style="margin:10px 0;">{selected_html}</div>
              <strong style="font-size:0.84rem;">Excluded Columns:</strong>
              <ul style="font-size:0.84rem;color:var(--text-secondary);margin-top:6px;">{excluded_html}</ul>
            </div>
            """
        )
    with a2:
        prep_html = "".join(f"<li>{html.escape(s)}</li>" for s in dataset["preprocessing_steps"])
        render_html(
            f"""
            <div class="cpp-card">
              <h3 style="margin:0 0 8px;font-size:1.08rem;">Data Preprocessing Pipeline</h3>
              <ul style="font-size:0.86rem;color:var(--text-secondary);margin:0;">{prep_html}</ul>
            </div>
            """
        )

    st.subheader("Exploratory & Evaluation Plots")
    plot_cols = st.columns(2)
    for idx, item in enumerate(EDA_PLOT_CATALOG):
        img_path = EDA_PLOTS_DIR / item["candidates"][0]
        with plot_cols[idx % 2]:
            st.markdown(f"**{item['title']}**")
            st.caption(item["description"])
            if img_path.is_file():
                st.image(str(img_path), use_container_width=True)
            else:
                st.info(f"Run python3 backend/train_model.py to generate {item['candidates'][0]}.")


def render_about(results: dict[str, Any]) -> None:
    selected_name = results.get("selected_model_name", "Logistic Regression")
    render_html(
        f"""
        <span class="cpp-eyebrow">Project Documentation &amp; Viva Guide</span>
        <h1 style="margin:0 0 8px;">Campus Placement Predictor</h1>
        <p style="color:var(--text-secondary);margin-bottom:20px;">
          To help the university placement cell predict which final-year students are likely to get placed using CGPA, internships, projects, coding skills, and communication skills. Active model: <strong>{html.escape(selected_name)}</strong>.
        </p>
        """
    )

    cols = st.columns(2)
    for idx, (title, body) in enumerate(ABOUT_QA_SECTIONS):
        with cols[idx % 2]:
            render_html(
                f"""
                <div class="cpp-card">
                  <span class="cpp-pill">0{idx + 1}</span>
                  <h3 style="margin:10px 0 8px;font-size:1.02rem;">{html.escape(title)}</h3>
                  <p style="margin:0;font-size:0.88rem;color:var(--text-secondary);line-height:1.6;">{html.escape(body)}</p>
                </div>
                """
            )


def main() -> None:
    init_session_state()
    service, results = get_service_and_results()

    with st.sidebar:
        render_html(
            """
            <div style="padding:4px 0 12px;">
              <div style="font-family:var(--font-display);font-size:1.12rem;font-weight:800;">Campus Placement Predictor</div>
              <div style="font-size:0.78rem;color:var(--text-muted);margin-top:2px;">Predict Potential. Empower Careers.</div>
            </div>
            """
        )

        pages = ["Overview", "Predict Placement", "Model Insights", "Dataset & Analytics", "About Project"]
        chosen_page = st.radio("Workspace", pages, index=pages.index(st.session_state.page))
        if chosen_page != st.session_state.page:
            st.session_state.page = chosen_page
            st.rerun()

        st.divider()
        theme_choice = st.radio(
            "Color Theme",
            options=["light", "dark"],
            index=0 if st.session_state.theme == "light" else 1,
            format_func=lambda t: "Light Mode" if t == "light" else "Dark Mode",
            horizontal=True,
        )
        if theme_choice != st.session_state.theme:
            st.session_state.theme = theme_choice
            st.rerun()

        st.caption("Machine Learning Project | 2026")

    inject_theme_css(st.session_state.theme)

    page = st.session_state.page
    with st.container(key=f"page_root_{page.lower().replace(' ', '_')}"):
        if page == "Overview":
            render_overview(results)
        elif page == "Predict Placement":
            render_predict(service, results)
        elif page == "Model Insights":
            render_insights(results)
        elif page == "Dataset & Analytics":
            render_analytics(results)
        else:
            render_about(results)


if __name__ == "__main__":
    main()
