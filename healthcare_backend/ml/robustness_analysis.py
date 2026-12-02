
from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    precision_score,
    recall_score,
    f1_score
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "appointments_delayed.csv"
CLEANED_PATH = BASE_DIR / "data" / "appointments_cleaned.csv"

MODEL_DIR = BASE_DIR / "ml" / "models"

ORIGINAL_MODEL = joblib.load(
    MODEL_DIR / "careline_booking_model.joblib"
)

NO_AGE_MODEL = joblib.load(
    MODEL_DIR / "careline_no_age_model.joblib"
)

with open(MODEL_DIR / "careline_booking_threshold.json") as f:
    ORIGINAL_THRESHOLD = json.load(f)["threshold"]

with open(MODEL_DIR / "careline_no_age_threshold.json") as f:
    NO_AGE_THRESHOLD = json.load(f)["threshold"]

ORIGINAL_FEATURES = [
    "Age",
    "Gender",
    "waiting_days",
    "appointment_weekday",
    "appointment_month"
]

NO_AGE_FEATURES = [
    "Gender",
    "waiting_days",
    "appointment_weekday",
    "appointment_month"
]

N_BOOTSTRAPS = 1000
RANDOM_STATE = 42


# ==========================================
# 2. LOAD AND ALIGN DATA
# ==========================================

print("Loading datasets...")

original = pd.read_csv(DATA_PATH)
df = pd.read_csv(CLEANED_PATH)

original["AppointmentDay"] = pd.to_datetime(
    original["AppointmentDay"],
    utc=True,
    errors="coerce"
)

original["ScheduledDay"] = pd.to_datetime(
    original["ScheduledDay"],
    utc=True,
    errors="coerce"
)

original["waiting_days"] = (
    original["AppointmentDay"].dt.normalize()
    - original["ScheduledDay"].dt.normalize()
).dt.days

valid = (
    original["AppointmentDay"].notna()
    & original["ScheduledDay"].notna()
    & (original["waiting_days"] >= 0)
    & (original["Age"] >= 0)
)

original = (
    original.loc[valid]
    .copy()
    .reset_index(drop=True)
)

if len(original) != len(df):
    raise ValueError("Dataset alignment error.")

order = (
    original["AppointmentDay"]
    .sort_values(kind="stable")
    .index.to_numpy()
)

original = original.iloc[order].reset_index(drop=True)
df = df.iloc[order].reset_index(drop=True)


# ==========================================
# 3. RECREATE TEST SET
# ==========================================

unique_dates = (
    original["AppointmentDay"]
    .drop_duplicates()
    .sort_values()
    .reset_index(drop=True)
)

validation_end = int(len(unique_dates) * 0.85)

validation_cutoff = unique_dates.iloc[
    validation_end - 1
]

test_mask = (
    original["AppointmentDay"] > validation_cutoff
)

test_df = df.loc[test_mask].reset_index(drop=True)

y = test_df["No-show"].map({
    "No": 0,
    "Yes": 1
}).to_numpy()

X_original = test_df[ORIGINAL_FEATURES]
X_no_age = test_df[NO_AGE_FEATURES]


# ==========================================
# 4. PREDICTIONS
# ==========================================

print("Generating predictions...")

original_prob = ORIGINAL_MODEL.predict_proba(
    X_original
)[:, 1]

no_age_prob = NO_AGE_MODEL.predict_proba(
    X_no_age
)[:, 1]

original_pred = (
    original_prob >= ORIGINAL_THRESHOLD
).astype(int)

no_age_pred = (
    no_age_prob >= NO_AGE_THRESHOLD
).astype(int)


# ==========================================
# 5. METRIC FUNCTION
# ==========================================

def calculate_metrics(actual, probabilities, predictions):

    return {
        "ROC-AUC": roc_auc_score(actual, probabilities),
        "PR-AUC": average_precision_score(actual, probabilities),
        "Precision": precision_score(
            actual, predictions, zero_division=0
        ),
        "Recall": recall_score(
            actual, predictions, zero_division=0
        ),
        "F1": f1_score(
            actual, predictions, zero_division=0
        )
    }


# ==========================================
# 6. BOOTSTRAP CONFIDENCE INTERVALS
# ==========================================

def bootstrap_metrics(
    actual,
    probabilities,
    predictions,
    n_bootstraps=1000,
    seed=42
):

    rng = np.random.default_rng(seed)

    results = {
        metric: []
        for metric in [
            "ROC-AUC",
            "PR-AUC",
            "Precision",
            "Recall",
            "F1"
        ]
    }

    actual = np.asarray(actual)
    probabilities = np.asarray(probabilities)
    predictions = np.asarray(predictions)

    n = len(actual)

    for _ in range(n_bootstraps):

        indices = rng.integers(0, n, size=n)

        sample_y = actual[indices]

        if len(np.unique(sample_y)) < 2:
            continue

        metrics = calculate_metrics(
            sample_y,
            probabilities[indices],
            predictions[indices]
        )

        for metric, value in metrics.items():
            results[metric].append(value)

    summary = {}

    for metric, values in results.items():

        summary[metric] = {
            "lower_95": np.percentile(values, 2.5),
            "upper_95": np.percentile(values, 97.5),
            "mean": np.mean(values)
        }

    return summary


# ==========================================
# 7. RUN BOTH MODELS
# ==========================================

print("\n===== BOOTSTRAP ROBUSTNESS ANALYSIS =====")

all_results = []

for name, probabilities, predictions in [
    ("Original", original_prob, original_pred),
    ("No-age", no_age_prob, no_age_pred)
]:

    print(f"\nEvaluating {name} model...")

    results = bootstrap_metrics(
        y,
        probabilities,
        predictions,
        N_BOOTSTRAPS,
        RANDOM_STATE
    )

    for metric, values in results.items():

        all_results.append({
            "Model": name,
            "Metric": metric,
            "Mean": values["mean"],
            "Lower 95% CI": values["lower_95"],
            "Upper 95% CI": values["upper_95"]
        })

        print(
            f"{metric}: "
            f"{values['mean']:.4f} "
            f"({values['lower_95']:.4f}, "
            f"{values['upper_95']:.4f})"
        )


# ==========================================
# 8. SAVE RESULTS
# ==========================================

results_df = pd.DataFrame(all_results)

output_path = BASE_DIR / "ml" / "robustness_results.csv"

results_df.to_csv(output_path, index=False)

print("\n===================================")
print("ROBUSTNESS ANALYSIS COMPLETED")
print("===================================")
print("Results saved:", output_path)
