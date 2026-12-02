"""Read-only API for the ML research results stored in healthcare_backend/ml/.

This module only reads the CSV/JSON files produced by the ML scripts.
It never retrains, edits or deletes anything.
"""
import csv
import json
from pathlib import Path

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

ML_DIR = Path(__file__).resolve().parent.parent / "ml"

RESULT_FILES = {
    "overall": "model_comparison_overall.csv",
    "bootstrap": "paired_bootstrap_results.csv",
    "gender": "model_comparison_gender.csv",
    "age": "model_comparison_age.csv",
    "feature_importance": "feature_importance.csv",
    "calibration": "model_comparison_calibration.csv",
}

MODEL_CARDS = {
    "with_age": "models/careline_v2_threshold.json",
    "no_age": "models/careline_no_age_v2_threshold.json",
}


def _to_number(value):
    """Turn "0.70" into 0.70; leave text such as "ROC-AUC" unchanged."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return value


def _read_csv(file_name):
    path = ML_DIR / file_name
    if not path.exists():
        return None
    with path.open(newline="", encoding="utf-8") as results_file:
        # Some result files have a blank first header; call that column "Metric".
        return [
            {(key or "Metric"): _to_number(value) for key, value in row.items()}
            for row in csv.DictReader(results_file)
        ]


def _read_json(file_name):
    path = ML_DIR / file_name
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as model_file:
        return json.load(model_file)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def ml_results(request: Request):
    if request.user.role != "doctor":
        return Response({"error": "Only doctors can access the model research results"}, status=403)

    results = {key: _read_csv(file_name) for key, file_name in RESULT_FILES.items()}
    results["models"] = {key: _read_json(file_name) for key, file_name in MODEL_CARDS.items()}
    return Response(results)
