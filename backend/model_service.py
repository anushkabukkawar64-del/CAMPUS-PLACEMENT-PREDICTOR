"""Model loading, input validation, genuine prediction, and explanation service."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from backend.config import (
    DEFAULT_MODEL_PATH,
    EVALUATION_RESULTS_PATH,
    FEATURE_CONSTRAINTS,
    MODELS_DIR,
    SELECTED_FEATURES,
)


class ValidationError(ValueError):
    """Raised when prediction payload fails validation."""

    def __init__(self, message: str, field_errors: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.field_errors = field_errors or {}


class ModelNotLoadedError(RuntimeError):
    """Raised when no trained model artifact is available on disk."""


def find_model_artifact() -> Path | None:
    """Locate the trained .joblib or .pkl model artifact in models/."""
    if DEFAULT_MODEL_PATH.exists():
        return DEFAULT_MODEL_PATH
    if not MODELS_DIR.exists():
        return None
    for ext in ("*.joblib", "*.pkl"):
        matches = sorted(MODELS_DIR.glob(ext))
        if matches:
            return matches[0]
    return None


def load_evaluation_results() -> dict[str, Any] | None:
    """Load the generated evaluation_results.json artifact when present."""
    if not EVALUATION_RESULTS_PATH.is_file():
        return None
    try:
        return json.loads(EVALUATION_RESULTS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def validate_prediction_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize the 5 student attributes from the prediction form."""
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")

    cleaned: dict[str, Any] = {}
    errors: dict[str, str] = {}

    for field in SELECTED_FEATURES:
        spec = FEATURE_CONSTRAINTS[field]
        raw_val = payload.get(field)
        if raw_val is None or raw_val == "":
            errors[field] = f"{spec['label']} is required."
            continue
        if isinstance(raw_val, bool):
            errors[field] = f"{spec['label']} must be a valid number."
            continue
        try:
            num = float(raw_val)
        except (TypeError, ValueError):
            errors[field] = f"{spec['label']} must be a valid number."
            continue

        if not math.isfinite(num):
            errors[field] = f"{spec['label']} must be a finite number."
            continue

        if num < spec["min"] or num > spec["max"]:
            errors[field] = f"{spec['label']} must be between {spec['min']} and {spec['max']}."
            continue

        if spec.get("integer"):
            if abs(num - round(num)) > 1e-6:
                errors[field] = f"{spec['label']} must be a whole number."
                continue
            cleaned[field] = int(round(num))
        else:
            cleaned[field] = round(num, 2)

    if errors:
        raise ValidationError("Please correct the highlighted input fields.", field_errors=errors)

    return cleaned


class PlacementModelService:
    """Manages loading and running the selected Scikit-learn placement pipeline."""

    def __init__(self) -> None:
        self.model: Any = None
        self.model_path: Path | None = None
        self.evaluation_results: dict[str, Any] | None = None
        self.load_error: str | None = None
        self.reload()

    def reload(self) -> bool:
        """Reload the trained model artifact and evaluation summary from disk."""
        self.model = None
        self.load_error = None
        self.model_path = find_model_artifact()
        self.evaluation_results = load_evaluation_results()

        if self.model_path is None:
            return False

        try:
            self.model = joblib.load(self.model_path)
            return True
        except Exception as exc:  # pragma: no cover - defensive error capture
            self.load_error = f"Failed to load model artifact {self.model_path.name}: {exc}"
            self.model = None
            return False

    def _selected_model_name(self) -> str:
        if self.evaluation_results and self.evaluation_results.get("selected_model_name"):
            return str(self.evaluation_results["selected_model_name"])
        if self.model is not None and hasattr(self.model, "named_steps"):
            clf = self.model.named_steps.get("classifier")
            if clf is not None:
                return type(clf).__name__
        return "Selected Placement Model"

    def status(self) -> dict[str, Any]:
        """Return current model readiness metadata."""
        if self.model is None:
            self.reload()
        model_name = self._selected_model_name()
        if self.model is not None and self.model_path is not None:
            return {
                "model_loaded": True,
                "model_name": model_name,
                "artifact_file": self.model_path.name,
                "estimator_type": type(self.model).__name__,
                "results_loaded": self.evaluation_results is not None,
                "error": None,
            }
        return {
            "model_loaded": False,
            "model_name": model_name,
            "artifact_file": None,
            "estimator_type": None,
            "results_loaded": self.evaluation_results is not None,
            "error": self.load_error,
        }

    def predict(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate inputs and execute genuine inference using the saved pipeline."""
        cleaned = validate_prediction_payload(payload)

        if self.model is None:
            self.reload()

        if self.model is None:
            raise ModelNotLoadedError(
                "No trained model artifact found in models/. Run python3 backend/train_model.py first."
            )

        frame = pd.DataFrame([cleaned], columns=SELECTED_FEATURES)
        raw_pred = self.model.predict(frame)[0]
        placed = _interpret_placed_label(raw_pred)

        supports_proba = hasattr(self.model, "predict_proba")
        placed_probability = _extract_placed_probability(self.model, frame, placed)
        confidence_score = placed_probability if placed else (1.0 - placed_probability)

        explanation, recommendations = self._build_explanation_and_recommendations(cleaned, frame, placed)

        return {
            "prediction_available": True,
            "outcome": "Placed" if placed else "Not Placed",
            "placed": placed,
            "probability_supported": supports_proba,
            "placed_probability": round(placed_probability * 100, 2) if supports_proba else None,
            "confidence_score": round(confidence_score * 100, 2),
            "model_used": self._selected_model_name(),
            "artifact_file": self.model_path.name if self.model_path else None,
            "validated_input": cleaned,
            "explanation": explanation,
            "recommendations": recommendations,
        }

    def _build_explanation_and_recommendations(
        self,
        cleaned: dict[str, Any],
        frame: pd.DataFrame,
        placed: bool,
    ) -> tuple[dict[str, Any], list[str]]:
        """Derive a transparent explanation and actionable tips from real pipeline weights and cohort means."""
        cohort_map: dict[str, dict[str, Any]] = {}
        if self.evaluation_results and "dataset" in self.evaluation_results:
            for item in self.evaluation_results["dataset"].get("cohort_averages", []):
                cohort_map[item["key"]] = item

        # Compute exact per-feature contributions when linear coefficients exist
        contributions: dict[str, float] = {}
        if hasattr(self.model, "named_steps"):
            pre = self.model.named_steps.get("preprocessor")
            clf = self.model.named_steps.get("classifier")
            if pre is not None and clf is not None and hasattr(clf, "coef_"):
                transformed = pre.transform(frame)[0]
                coefs = clf.coef_[0]
                for col, z_val, w in zip(SELECTED_FEATURES, transformed, coefs):
                    contributions[col] = float(z_val * w)

        strengths: list[str] = []
        gaps: list[str] = []
        recommendations: list[str] = []

        for col in SELECTED_FEATURES:
            val = float(cleaned[col])
            spec = FEATURE_CONSTRAINTS[col]
            unit_suffix = f" {spec['unit']}" if spec["unit"].startswith("/") else spec["unit"]
            cohort = cohort_map.get(col, {})
            placed_mean = cohort.get("placed_mean")
            contrib = contributions.get(col)

            is_positive = contrib >= 0 if contrib is not None else (placed_mean is None or val >= placed_mean)
            if is_positive:
                if placed_mean is not None:
                    strengths.append(
                        f"{spec['label']} ({val}{unit_suffix}) meets or exceeds the placed-cohort mean ({placed_mean}{unit_suffix})."
                    )
                else:
                    strengths.append(f"{spec['label']} ({val}{unit_suffix}) contributes positively.")
            else:
                if placed_mean is not None:
                    gaps.append(
                        f"{spec['label']} ({val}{unit_suffix}) is below the placed-cohort average ({placed_mean}{unit_suffix})."
                    )
                else:
                    gaps.append(f"{spec['label']} ({val}{unit_suffix}) pulls the placement score downward.")

        # Specific, actionable recommendations tied to each input attribute
        if cleaned["internships_count"] < 2:
            recommendations.append(
                "Complete at least 1–2 practical internships or industry training stints (students with 2+ internships show higher placement rates in the dataset)."
            )
        if cleaned["projects_count"] < 3:
            recommendations.append(
                "Build and document 3+ end-to-end technical projects with live demos or GitHub repositories to demonstrate applied problem-solving."
            )
        if cleaned["coding_skill_score"] < 72:
            recommendations.append(
                "Practice data structures, problem-solving, and core technical assessments regularly to raise your coding skill score above 75%."
            )
        if cleaned["communication_skill_score"] < 70:
            recommendations.append(
                "Join mock interviews, group discussions, and technical presentation sessions to strengthen communication readiness above 70%."
            )
        if cleaned["cgpa"] < 7.5:
            recommendations.append(
                "Focus on upcoming semester coursework and backlog-free academic consistency to strengthen your CGPA profile."
            )

        if not recommendations:
            if placed:
                recommendations.append(
                    "Maintain your strong profile across internships, projects, and technical/communication readiness while targeting mock interview drills."
                )
            else:
                recommendations.append(
                    "Continue sharpening mock interview performance and technical portfolio depth to boost placement competitiveness."
                )

        if placed:
            summary = (
                f"The {self._selected_model_name()} model predicts Placed because the combined profile "
                "shows stronger readiness indicators than the borderline cohort."
            )
        else:
            summary = (
                f"The {self._selected_model_name()} model predicts Not Placed because key placement drivers "
                "currently fall below the typical placed-student benchmark."
            )

        explanation = {
            "summary": summary,
            "strengths": strengths[:3],
            "areas_to_improve": gaps[:3],
            "feature_contributions": [
                {
                    "key": col,
                    "label": FEATURE_CONSTRAINTS[col]["label"],
                    "contribution": round(contributions[col], 4),
                }
                for col in sorted(contributions, key=lambda k: abs(contributions[k]), reverse=True)
            ]
            if contributions
            else [],
        }

        return explanation, recommendations


def _interpret_placed_label(raw_pred: Any) -> bool:
    """Normalize string or binary class prediction into a boolean placed flag."""
    if isinstance(raw_pred, str):
        return raw_pred.strip().lower() == "placed"
    return bool(int(raw_pred) == 1)


def _extract_placed_probability(model: Any, frame: pd.DataFrame, placed: bool) -> float:
    """Read the class probability for Placed from predict_proba when supported."""
    if not hasattr(model, "predict_proba"):
        return 1.0 if placed else 0.0

    probs = model.predict_proba(frame)[0]
    classes = list(getattr(model, "classes_", [0, 1]))

    for idx, cls in enumerate(classes):
        if isinstance(cls, str) and cls.strip().lower() == "placed":
            return float(probs[idx])
        if isinstance(cls, (int, float)) and int(cls) == 1:
            return float(probs[idx])

    return float(probs[-1])
