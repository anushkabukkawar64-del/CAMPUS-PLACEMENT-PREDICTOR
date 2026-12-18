"""Configuration and dataset feature specifications for Campus Placement Predictor."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
MODELS_DIR = BASE_DIR / "models"
EDA_PLOTS_DIR = BASE_DIR / "eda_plots"
FRONTEND_DIR = BASE_DIR / "frontend"

DATASET_PATH = DATASET_DIR / "student_placement_prediction_dataset_2026.csv"
DEFAULT_MODEL_PATH = MODELS_DIR / "placement_model.joblib"
EVALUATION_RESULTS_PATH = MODELS_DIR / "evaluation_results.json"

TARGET_COLUMN = "placement_status"
EXCLUDED_COLUMNS = ["student_id", "salary_package_lpa"]

SELECTED_FEATURES = [
    "cgpa",
    "internships_count",
    "projects_count",
    "coding_skill_score",
    "communication_skill_score",
]

FEATURE_CONSTRAINTS = {
    "cgpa": {
        "key": "cgpa",
        "label": "CGPA",
        "hint": "Cumulative Grade Point Average (0.0 – 10.0)",
        "min": 0.0,
        "max": 10.0,
        "step": 0.05,
        "unit": "/ 10",
        "integer": False,
        "defaultValue": 7.5,
    },
    "internships_count": {
        "key": "internships_count",
        "label": "Internship Count",
        "hint": "Completed industry or research internships",
        "min": 0,
        "max": 10,
        "step": 1,
        "unit": "",
        "integer": True,
        "defaultValue": 1,
    },
    "projects_count": {
        "key": "projects_count",
        "label": "Project Count",
        "hint": "Academic, capstone, or technical projects built",
        "min": 0,
        "max": 15,
        "step": 1,
        "unit": "",
        "integer": True,
        "defaultValue": 3,
    },
    "coding_skill_score": {
        "key": "coding_skill_score",
        "label": "Coding Skill Score",
        "hint": "Technical & programming skill assessment (0 – 100)",
        "min": 0.0,
        "max": 100.0,
        "step": 0.5,
        "unit": "%",
        "integer": False,
        "defaultValue": 70.0,
    },
    "communication_skill_score": {
        "key": "communication_skill_score",
        "label": "Communication Skill Score",
        "hint": "Verbal, presentation & interview communication (0 – 100)",
        "min": 0.0,
        "max": 100.0,
        "step": 0.5,
        "unit": "%",
        "integer": False,
        "defaultValue": 68.0,
    },
}

EDA_PLOT_CATALOG = [
    {
        "key": "roc_curves",
        "title": "ROC Curves Comparison (All 4 Models)",
        "description": "Receiver Operating Characteristic curves and AUC scores on the 20,000-student test split.",
        "candidates": ["roc_curves.png"],
    },
    {
        "key": "confusion_matrices",
        "title": "Confusion Matrices (All 4 Models)",
        "description": "True positives, true negatives, false positives, and false negatives on the held-out test set.",
        "candidates": ["confusion_matrices.png"],
    },
    {
        "key": "cgpa_internships",
        "title": "Placement Rate by Internships & Projects",
        "description": "Observed placement percentages across internship and project counts in the 100,000-row dataset.",
        "candidates": ["cgpa_internships.png"],
    },
    {
        "key": "skills_distribution",
        "title": "Coding & Communication Score Distributions",
        "description": "Score distributions for Placed vs Not Placed students across technical and communication skills.",
        "candidates": ["skills_distribution.png"],
    },
    {
        "key": "correlation_heatmap",
        "title": "Selected Features Correlation Matrix",
        "description": "Pairwise correlations among the five selected student attributes and placement outcome.",
        "candidates": ["correlation_heatmap.png"],
    },
]
