"""Train, evaluate, compare, and select the best Campus Placement Predictor model."""

from __future__ import annotations

import json
import os
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Ensure matplotlib uses a writable cache directory in sandboxed environments
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import joblib
import matplotlib
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import (  # noqa: E402
    DATASET_PATH,
    DEFAULT_MODEL_PATH,
    EDA_PLOTS_DIR,
    EVALUATION_RESULTS_PATH,
    EXCLUDED_COLUMNS,
    FEATURE_CONSTRAINTS,
    MODELS_DIR,
    SELECTED_FEATURES,
    TARGET_COLUMN,
)

# Palette aligned with the website's botanical editorial palette
PALETTE_PLACED = "#33432B"
PALETTE_NOT_PLACED = "#C4866D"
PALETTE_ACCENT = "#6A784D"
PALETTE_BRANDY = "#DEC59E"
PALETTE_TEXT = "#202808"
PALETTE_BG = "#FAF6EE"

MODEL_PROFILES = {
    "logistic_regression": {
        "name": "Logistic Regression",
        "short_name": "Logistic Regression",
        "advantages": "Fast to train and predict, low memory usage, outputs calibrated probabilities, and provides clear feature weights.",
        "limitations": "Assumes a linear relationship between standardized student scores and log-odds of placement.",
        "interpretability_score": 9.5,
        "computational_score": 9.6,
        "interpretability_note": "High — directly inspectable coefficient per feature",
        "computational_note": "Very Low — stores only 5 feature weights + bias",
    },
    "decision_tree": {
        "name": "Decision Tree",
        "short_name": "Decision Tree",
        "advantages": "Easy-to-follow if-else decision rules, captures non-linear thresholds, and requires minimal tuning to explain.",
        "limitations": "Single trees can overfit noisy patterns or become sensitive to small data variations if depth is unconstrained.",
        "interpretability_score": 9.0,
        "computational_score": 8.6,
        "interpretability_note": "High — explicit depth-6 if-else threshold rules",
        "computational_note": "Low — compact tree structure",
    },
    "knn": {
        "name": "K-Nearest Neighbors (KNN)",
        "short_name": "KNN",
        "advantages": "Simple distance-based intuition with zero parametric assumptions; adapts naturally to local neighborhoods.",
        "limitations": "Prediction is slow on large datasets because every query compares against 80,000 training records in memory.",
        "interpretability_score": 5.0,
        "computational_score": 3.2,
        "interpretability_note": "Moderate-Low — relies on nearest-neighbor lookups",
        "computational_note": "High — retains full training set for distance checks",
    },
    "random_forest": {
        "name": "Random Forest",
        "short_name": "Random Forest",
        "advantages": "Combines 80 decision trees to reduce variance, handles non-linear interactions, and offers feature importances.",
        "limitations": "Slower to train and predict than a single model, uses more memory, and is less transparent than linear weights.",
        "interpretability_score": 5.8,
        "computational_score": 4.8,
        "interpretability_note": "Moderate — feature importances only, not single rules",
        "computational_note": "Moderate-High — evaluates 80 trees per prediction",
    },
}


def build_candidate_pipelines() -> dict[str, Pipeline]:
    """Construct exact scikit-learn pipelines for the 4 required classification models."""
    def make_preprocessor() -> ColumnTransformer:
        return ColumnTransformer(
            transformers=[("num", StandardScaler(), SELECTED_FEATURES)],
            remainder="drop",
        )

    return {
        "logistic_regression": Pipeline(
            [
                ("preprocessor", make_preprocessor()),
                ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
            ]
        ),
        "decision_tree": Pipeline(
            [
                ("preprocessor", make_preprocessor()),
                ("classifier", DecisionTreeClassifier(max_depth=6, random_state=42)),
            ]
        ),
        "knn": Pipeline(
            [
                ("preprocessor", make_preprocessor()),
                ("classifier", KNeighborsClassifier(n_neighbors=25)),
            ]
        ),
        "random_forest": Pipeline(
            [
                ("preprocessor", make_preprocessor()),
                ("classifier", RandomForestClassifier(n_estimators=80, max_depth=8, random_state=42, n_jobs=-1)),
            ]
        ),
    }


def inspect_and_clean_dataset(csv_path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load the dataset, audit data quality, clean safely, and return summary stats."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Dataset not found at {csv_path}")

    raw_df = pd.read_csv(csv_path)
    required = set(SELECTED_FEATURES + [TARGET_COLUMN])
    missing_cols = required - set(raw_df.columns)
    if missing_cols:
        raise ValueError(f"Dataset missing required columns: {sorted(missing_cols)}")

    raw_rows, raw_cols = int(raw_df.shape[0]), int(raw_df.shape[1])
    null_counts = {col: int(cnt) for col, cnt in raw_df.isnull().sum().items()}
    total_missing = int(sum(null_counts.values()))
    duplicate_rows = int(raw_df.duplicated().sum())
    duplicate_ids = int(raw_df["student_id"].duplicated().sum()) if "student_id" in raw_df.columns else 0

    # Clean dataframe safely without fabricating rows
    df = raw_df.copy()
    if duplicate_rows > 0:
        df = df.drop_duplicates().reset_index(drop=True)

    df[TARGET_COLUMN] = df[TARGET_COLUMN].astype(str).str.strip()
    df = df[df[TARGET_COLUMN].isin(["Placed", "Not Placed"])].copy()

    # Fill any missing values in selected numeric features with training-safe median if present
    selected_missing_filled = 0
    for col in SELECTED_FEATURES:
        miss = int(df[col].isnull().sum())
        if miss > 0:
            selected_missing_filled += miss
            df[col] = df[col].fillna(df[col].median())

    cleaned_rows = int(df.shape[0])
    placed_count = int((df[TARGET_COLUMN] == "Placed").sum())
    not_placed_count = int((df[TARGET_COLUMN] == "Not Placed").sum())

    # Cohort averages for Placed vs Not Placed across the 5 selected features
    cohort_averages = []
    for col in SELECTED_FEATURES:
        placed_mean = float(df.loc[df[TARGET_COLUMN] == "Placed", col].mean())
        not_placed_mean = float(df.loc[df[TARGET_COLUMN] == "Not Placed", col].mean())
        overall_mean = float(df[col].mean())
        cohort_averages.append(
            {
                "key": col,
                "label": FEATURE_CONSTRAINTS[col]["label"],
                "unit": FEATURE_CONSTRAINTS[col]["unit"],
                "placed_mean": round(placed_mean, 2),
                "not_placed_mean": round(not_placed_mean, 2),
                "overall_mean": round(overall_mean, 2),
                "min": round(float(df[col].min()), 2),
                "max": round(float(df[col].max()), 2),
            }
        )

    # Observed placement rates across internship and project buckets
    internships_rate = (
        df.assign(placed_flag=(df[TARGET_COLUMN] == "Placed").astype(int))
        .groupby(df["internships_count"].clip(upper=4))["placed_flag"]
        .mean()
        .mul(100)
        .round(2)
        .to_dict()
    )
    projects_rate = (
        df.assign(placed_flag=(df[TARGET_COLUMN] == "Placed").astype(int))
        .groupby(df["projects_count"].clip(upper=5))["placed_flag"]
        .mean()
        .mul(100)
        .round(2)
        .to_dict()
    )

    audit = {
        "source_name": csv_path.name,
        "raw_records": raw_rows,
        "cleaned_records": cleaned_rows,
        "total_columns": raw_cols,
        "all_columns": list(raw_df.columns),
        "selected_features": SELECTED_FEATURES,
        "excluded_columns": [
            {"name": "student_id", "reason": "Unique student identifier with no predictive generalization value."},
            {"name": "salary_package_lpa", "reason": "Post-placement target leakage (0.0 for Not Placed students)."},
        ],
        "target_variable": TARGET_COLUMN,
        "placed_count": placed_count,
        "not_placed_count": not_placed_count,
        "placed_pct": round((placed_count / cleaned_rows) * 100, 2),
        "not_placed_pct": round((not_placed_count / cleaned_rows) * 100, 2),
        "missing_values_total": total_missing,
        "missing_values_selected_filled": selected_missing_filled,
        "duplicate_rows": duplicate_rows,
        "duplicate_student_ids": duplicate_ids,
        "cleaning_summary": (
            f"Checked {raw_rows:,} records across {raw_cols} columns: found {total_missing} missing values, "
            f"{duplicate_rows} exact duplicate rows, and {duplicate_ids} duplicate student IDs. "
            f"Excluded student_id (identifier) and salary_package_lpa (target leakage), keeping the 5 core student readiness features."
        ),
        "preprocessing_steps": [
            "Excluded student_id and salary_package_lpa to prevent identifier memorization and post-outcome target leakage.",
            "Selected the 5 core student readiness attributes: cgpa, internships_count, projects_count, coding_skill_score, communication_skill_score.",
            "Performed a stratified 80/20 train-test split (80,000 train / 20,000 test) so class balance (~54.46% Placed) is preserved.",
            "Applied StandardScaler inside each Scikit-learn Pipeline so scaling parameters are learned strictly from training folds without data leakage.",
        ],
        "cohort_averages": cohort_averages,
        "internship_placement_rates": {str(int(k)): float(v) for k, v in internships_rate.items()},
        "project_placement_rates": {str(int(k)): float(v) for k, v in projects_rate.items()},
    }
    return df, audit


def downsample_roc_points(fpr: np.ndarray, tpr: np.ndarray, max_points: int = 36) -> list[dict[str, float]]:
    """Sample ROC curve points evenly so the frontend SVG curve renders smoothly."""
    if len(fpr) <= max_points:
        indices = np.arange(len(fpr))
    else:
        indices = np.linspace(0, len(fpr) - 1, max_points, dtype=int)
    return [{"fpr": round(float(fpr[i]), 4), "tpr": round(float(tpr[i]), 4)} for i in indices]


def score_decision_matrix(results: list[dict[str, Any]]) -> None:
    """Compute a transparent, data-driven decision matrix from actual model metrics."""
    # Gather actual observed ranges for relative normalization
    perf_raws = [0.4 * m["accuracy"] + 0.3 * m["f1_score"] + 0.3 * m["roc_auc"] for m in results]
    min_perf, max_perf = min(perf_raws), max(perf_raws)
    perf_span = max(max_perf - min_perf, 1e-6)

    cv_stds = [m["cv_std"] for m in results]
    min_std, max_std = min(cv_stds), max(cv_stds)
    std_span = max(max_std - min_std, 1e-6)

    total_times = [m["train_time_sec"] + m["predict_time_sec"] for m in results]
    log_times = [float(np.log10(max(t, 1e-4))) for t in total_times]
    min_lt, max_lt = min(log_times), max(log_times)
    lt_span = max(max_lt - min_lt, 1e-6)

    for idx, m in enumerate(results):
        perf_norm = 6.5 + 3.0 * ((perf_raws[idx] - min_perf) / perf_span)
        stability_norm = 6.5 + 3.0 * (1.0 - (cv_stds[idx] - min_std) / std_span)
        speed_norm = 4.0 + 5.8 * (1.0 - (log_times[idx] - min_lt) / lt_span)

        profile = MODEL_PROFILES[m["id"]]
        interp_score = profile["interpretability_score"]
        comp_score = profile["computational_score"]

        # Weighted score: Performance 35%, Stability 20%, Speed 20%, Interpretability 15%, Compute 10%
        overall = (
            0.35 * perf_norm
            + 0.20 * stability_norm
            + 0.20 * speed_norm
            + 0.15 * interp_score
            + 0.10 * comp_score
        )

        m["decision_matrix"] = {
            "predictive_performance": round(perf_norm, 2),
            "stability": round(stability_norm, 2),
            "speed": round(speed_norm, 2),
            "interpretability": round(interp_score, 2),
            "computational_efficiency": round(comp_score, 2),
            "overall_score": round(overall, 2),
        }


def extract_model_drivers(pipeline: Pipeline) -> list[dict[str, Any]]:
    """Extract feature weights or importances from the selected pipeline."""
    clf = pipeline.named_steps["classifier"]
    if hasattr(clf, "coef_"):
        coefs = clf.coef_[0]
        max_abs = max(float(np.max(np.abs(coefs))), 1e-6)
        drivers = []
        for col, coef in zip(SELECTED_FEATURES, coefs):
            drivers.append(
                {
                    "key": col,
                    "label": FEATURE_CONSTRAINTS[col]["label"],
                    "weight": round(float(coef), 4),
                    "strength_pct": round((abs(float(coef)) / max_abs) * 100, 1),
                    "direction": "Positive" if coef >= 0 else "Negative",
                }
            )
        drivers.sort(key=lambda d: abs(d["weight"]), reverse=True)
        return drivers

    if hasattr(clf, "feature_importances_"):
        imps = clf.feature_importances_
        max_imp = max(float(np.max(imps)), 1e-6)
        drivers = []
        for col, imp in zip(SELECTED_FEATURES, imps):
            drivers.append(
                {
                    "key": col,
                    "label": FEATURE_CONSTRAINTS[col]["label"],
                    "weight": round(float(imp), 4),
                    "strength_pct": round((float(imp) / max_imp) * 100, 1),
                    "direction": "Importance",
                }
            )
        drivers.sort(key=lambda d: d["weight"], reverse=True)
        return drivers

    return [
        {
            "key": col,
            "label": FEATURE_CONSTRAINTS[col]["label"],
            "weight": 0.0,
            "strength_pct": 50.0,
            "direction": "Distance",
        }
        for col in SELECTED_FEATURES
    ]


def train_and_evaluate(
    csv_path: Path = DATASET_PATH,
    model_path: Path = DEFAULT_MODEL_PATH,
    results_path: Path = EVALUATION_RESULTS_PATH,
) -> dict[str, Any]:
    """Train all 4 models, run evaluation & repeated CV, select winner via decision matrix, and save."""
    warnings.filterwarnings("ignore", category=RuntimeWarning)

    df, audit = inspect_and_clean_dataset(csv_path)
    X = df[SELECTED_FEATURES].copy()
    y = (df[TARGET_COLUMN] == "Placed").astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=2, random_state=42)
    pipelines = build_candidate_pipelines()
    evaluated_models: list[dict[str, Any]] = []
    fitted_pipelines: dict[str, Pipeline] = {}
    roc_plot_data: dict[str, tuple[np.ndarray, np.ndarray, float]] = {}
    cm_plot_data: dict[str, np.ndarray] = {}

    for model_id, pipe in pipelines.items():
        profile = MODEL_PROFILES[model_id]

        # 1. Fit & measure training time
        t_start = time.perf_counter()
        pipe.fit(X_train, y_train)
        train_time = time.perf_counter() - t_start

        # 2. Predict on held-out test set & measure prediction time
        t_pred_start = time.perf_counter()
        y_pred = pipe.predict(X_test)
        y_prob = pipe.predict_proba(X_test)[:, 1]
        predict_time = time.perf_counter() - t_pred_start

        # 3. Repeated Stratified K-Fold Cross-Validation on training split
        cv_scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="accuracy", n_jobs=-1)

        # 4. Held-out test metrics
        acc = accuracy_score(y_test, y_pred) * 100
        prec = precision_score(y_test, y_pred, zero_division=0) * 100
        rec = recall_score(y_test, y_pred, zero_division=0) * 100
        f1 = f1_score(y_test, y_pred, zero_division=0) * 100
        auc = roc_auc_score(y_test, y_prob) * 100
        cm = confusion_matrix(y_test, y_pred)
        report = classification_report(
            y_test, y_pred, target_names=["Not Placed", "Placed"], output_dict=True, zero_division=0
        )
        fpr, tpr, _ = roc_curve(y_test, y_prob)

        roc_plot_data[profile["short_name"]] = (fpr, tpr, auc)
        cm_plot_data[profile["short_name"]] = cm
        fitted_pipelines[model_id] = pipe

        evaluated_models.append(
            {
                "id": model_id,
                "name": profile["name"],
                "short_name": profile["short_name"],
                "accuracy": round(float(acc), 2),
                "precision": round(float(prec), 2),
                "recall": round(float(rec), 2),
                "f1_score": round(float(f1), 2),
                "roc_auc": round(float(auc), 2),
                "cv_mean": round(float(cv_scores.mean() * 100), 2),
                "cv_std": round(float(cv_scores.std() * 100), 2),
                "cv_folds": [round(float(s * 100), 2) for s in cv_scores],
                "train_time_sec": round(float(train_time), 4),
                "predict_time_sec": round(float(predict_time), 4),
                "confusion_matrix": {
                    "matrix": [[int(cm[0, 0]), int(cm[0, 1])], [int(cm[1, 0]), int(cm[1, 1])]],
                    "tn": int(cm[0, 0]),
                    "fp": int(cm[0, 1]),
                    "fn": int(cm[1, 0]),
                    "tp": int(cm[1, 1]),
                },
                "classification_report": {
                    label: {
                        "precision": round(float(vals["precision"] * 100), 2),
                        "recall": round(float(vals["recall"] * 100), 2),
                        "f1_score": round(float(vals["f1-score"] * 100), 2),
                        "support": int(vals["support"]),
                    }
                    for label, vals in report.items()
                    if isinstance(vals, dict)
                },
                "roc_curve": downsample_roc_points(fpr, tpr),
                "advantages": profile["advantages"],
                "limitations": profile["limitations"],
                "interpretability_note": profile["interpretability_note"],
                "computational_note": profile["computational_note"],
                "selected": False,
                "selection_summary": "",
            }
        )

    # Compute Decision Matrix & dynamically select the highest-scoring model
    score_decision_matrix(evaluated_models)
    winner = max(evaluated_models, key=lambda m: m["decision_matrix"]["overall_score"])
    winner["selected"] = True

    for m in evaluated_models:
        if m["id"] == winner["id"]:
            m["selection_summary"] = (
                f"Selected with an overall Decision Matrix score of {m['decision_matrix']['overall_score']}/10: "
                f"it achieved {m['accuracy']}% test accuracy, {m['f1_score']}% F1-score, {m['roc_auc']}% ROC-AUC, "
                f"and {m['cv_mean']}% ± {m['cv_std']}% repeated CV stability while training in {m['train_time_sec']}s "
                f"and predicting 20,000 students in {m['predict_time_sec']}s."
            )
        else:
            m["selection_summary"] = (
                f"Scored {m['decision_matrix']['overall_score']}/10 in the Decision Matrix "
                f"({m['accuracy']}% accuracy, {m['roc_auc']}% ROC-AUC, {m['cv_mean']}% ± {m['cv_std']}% CV, "
                f"{m['train_time_sec']}s fit / {m['predict_time_sec']}s predict) — outperformed on combined "
                f"performance, stability, speed, and interpretability criteria."
            )

    winning_pipeline = fitted_pipelines[winner["id"]]
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(winning_pipeline, model_path)

    best_acc = max(m["accuracy"] for m in evaluated_models)
    second_acc = sorted((m["accuracy"] for m in evaluated_models), reverse=True)[1]
    acc_gap = round(best_acc - second_acc, 2)

    results_payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": audit,
        "split_info": {
            "train_size": int(len(X_train)),
            "test_size": int(len(X_test)),
            "test_ratio": 0.2,
            "stratified": True,
            "cv_strategy": "RepeatedStratifiedKFold (5 splits × 2 repeats = 10 folds)",
            "top_accuracy_gap_pct": acc_gap,
            "accuracy_difference_note": (
                f"On 20,000 test records, the top models differ by only {acc_gap} percentage points "
                f"(and CV folds overlap within ±{winner['cv_std']}%). A 1–2% accuracy gap can arise from "
                "sampling variance or threshold calibration rather than true superiority, which is why ROC-AUC, "
                "F1-score, repeated CV stability, speed, and interpretability are evaluated together."
            ),
        },
        "selected_model_id": winner["id"],
        "selected_model_name": winner["name"],
        "selection_rationale": winner["selection_summary"],
        "feature_drivers": extract_model_drivers(winning_pipeline),
        "models": evaluated_models,
    }

    results_path.write_text(json.dumps(results_payload, indent=2), encoding="utf-8")
    generate_eda_plots(df, roc_plot_data, cm_plot_data, EDA_PLOTS_DIR)
    print(f"Selected model: {winner['name']} (score {winner['decision_matrix']['overall_score']}/10)")
    print(f"Saved model to {model_path} and evaluation metrics to {results_path}")
    return results_payload


def generate_eda_plots(
    df: pd.DataFrame,
    roc_plot_data: dict[str, tuple[np.ndarray, np.ndarray, float]],
    cm_plot_data: dict[str, np.ndarray],
    output_dir: Path = EDA_PLOTS_DIR,
) -> None:
    """Generate genuine Matplotlib/Seaborn evaluation and EDA charts from the 100k dataset."""
    output_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    plt.rcParams.update(
        {
            "figure.facecolor": PALETTE_BG,
            "axes.facecolor": PALETTE_BG,
            "text.color": PALETTE_TEXT,
            "axes.labelcolor": PALETTE_TEXT,
            "xtick.color": PALETTE_TEXT,
            "ytick.color": PALETTE_TEXT,
            "axes.edgecolor": "#D6CEBD",
            "grid.color": "#E8E0CF",
        }
    )

    # 1. ROC Curves Comparison (all 4 models)
    fig, ax = plt.subplots(figsize=(7, 4.8), dpi=160)
    colors = [PALETTE_PLACED, PALETTE_ACCENT, PALETTE_NOT_PLACED, "#8D6A54"]
    for (name, (fpr, tpr, auc)), col in zip(roc_plot_data.items(), colors):
        ax.plot(fpr, tpr, lw=2.2, color=col, label=f"{name} (AUC = {auc:.2f}%)")
    ax.plot([0, 1], [0, 1], linestyle="--", lw=1.2, color="#8D9676", label="Random Baseline (50.0%)")
    ax.set_title("ROC Curves — Held-Out Test Set (20,000 Students)", fontweight="bold", pad=12)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#DFD7C5", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(output_dir / "roc_curves.png")
    plt.close(fig)

    # 2. Confusion Matrices (2x2 grid for all 4 models)
    fig, axes = plt.subplots(2, 2, figsize=(8.2, 6.6), dpi=160)
    cmap_cm = sns.color_palette(["#FAF6EE", "#DEC59E", "#6A784D", "#33432B"], as_cmap=True)
    for ax, (name, cm) in zip(axes.flat, cm_plot_data.items()):
        sns.heatmap(
            cm,
            annot=True,
            fmt=",d",
            cmap=cmap_cm,
            cbar=False,
            xticklabels=["Not Placed", "Placed"],
            yticklabels=["Not Placed", "Placed"],
            linewidths=0.8,
            linecolor=PALETTE_BG,
            ax=ax,
        )
        ax.set_title(name, fontweight="bold", fontsize=10.5)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
    fig.suptitle("Confusion Matrices on Test Split (20,000 Students)", fontweight="bold", y=0.99)
    fig.tight_layout()
    fig.savefig(output_dir / "confusion_matrices.png")
    plt.close(fig)

    # 3. Placement Rate by Internships & Projects
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 4.3), dpi=160)
    placed_flag = (df[TARGET_COLUMN] == "Placed").astype(int)
    intern_rates = df.assign(p=placed_flag).groupby(df["internships_count"].clip(upper=4))["p"].mean().mul(100)
    proj_rates = df.assign(p=placed_flag).groupby(df["projects_count"].clip(upper=5))["p"].mean().mul(100)

    axes[0].bar([str(i) if i < 4 else "4+" for i in intern_rates.index], intern_rates.values, color=PALETTE_PLACED)
    axes[0].set_title("Placement Rate vs Internships", fontweight="bold", fontsize=10)
    axes[0].set_xlabel("Internships Count")
    axes[0].set_ylabel("Placed (%)")
    axes[0].set_ylim(0, 80)

    axes[1].bar([str(i) if i < 5 else "5+" for i in proj_rates.index], proj_rates.values, color=PALETTE_ACCENT)
    axes[1].set_title("Placement Rate vs Projects", fontweight="bold", fontsize=10)
    axes[1].set_xlabel("Projects Count")
    axes[1].set_ylabel("Placed (%)")
    axes[1].set_ylim(0, 80)

    fig.tight_layout()
    fig.savefig(output_dir / "cgpa_internships.png")
    plt.close(fig)

    # 4. Coding & Communication Score Distributions
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 4.3), dpi=160)
    status_palette = {"Placed": PALETTE_PLACED, "Not Placed": PALETTE_NOT_PLACED}
    sns.kdeplot(data=df, x="coding_skill_score", hue=TARGET_COLUMN, fill=True, palette=status_palette, alpha=0.4, ax=axes[0])
    axes[0].set_title("Coding Skill Score Distribution", fontweight="bold", fontsize=10)
    axes[0].set_xlabel("Coding Skill Score")

    sns.kdeplot(data=df, x="communication_skill_score", hue=TARGET_COLUMN, fill=True, palette=status_palette, alpha=0.4, ax=axes[1])
    axes[1].set_title("Communication Score Distribution", fontweight="bold", fontsize=10)
    axes[1].set_xlabel("Communication Skill Score")

    fig.tight_layout()
    fig.savefig(output_dir / "skills_distribution.png")
    plt.close(fig)

    # 5. Selected Features Correlation Matrix
    corr_df = df[SELECTED_FEATURES].copy()
    corr_df["placed_binary"] = placed_flag
    corr = corr_df.corr()
    labels = ["CGPA", "Internships", "Projects", "Coding", "Comm.", "Placed"]
    fig, ax = plt.subplots(figsize=(7, 5), dpi=160)
    cmap = sns.color_palette(["#C4866D", "#DEC59E", "#FAF6EE", "#6A784D", "#33432B"], as_cmap=True)
    sns.heatmap(
        corr,
        annot=True,
        fmt=".3f",
        cmap=cmap,
        center=0.0,
        xticklabels=labels,
        yticklabels=labels,
        linewidths=0.8,
        linecolor=PALETTE_BG,
        ax=ax,
    )
    ax.set_title("Correlation Matrix — Selected Input Features & Target", fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(output_dir / "correlation_heatmap.png")
    plt.close(fig)

    # Remove stale plots from previous project version if present
    for legacy_name in ["work_experience.png", "hsc_stream.png", "degree_percentage.png", "employability_test.png"]:
        legacy_file = output_dir / legacy_name
        if legacy_file.exists():
            legacy_file.unlink()


if __name__ == "__main__":
    train_and_evaluate()
