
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
    f1_score,
    confusion_matrix
)
from sklearn.calibration import calibration_curve


# ==========================================
# 1. PATH CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "appointments_delayed.csv"
CLEANED_PATH = BASE_DIR / "data" / "appointments_cleaned.csv"

MODEL_DIR = BASE_DIR / "ml" / "models"

ORIGINAL_MODEL_PATH = MODEL_DIR / "careline_booking_model.joblib"
NO_AGE_MODEL_PATH = MODEL_DIR / "careline_no_age_model.joblib"

ORIGINAL_THRESHOLD_PATH = MODEL_DIR / "careline_booking_threshold.json"
NO_AGE_THRESHOLD_PATH = MODEL_DIR / "careline_no_age_threshold.json"

OUTPUT_DIR = BASE_DIR / "ml"
OUTPUT_DIR.mkdir(exist_ok=True)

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


# ==========================================
# 2. LOAD MODELS
# ==========================================

print("Loading both models...")

original_model = joblib.load(ORIGINAL_MODEL_PATH)
no_age_model = joblib.load(NO_AGE_MODEL_PATH)

with open(ORIGINAL_THRESHOLD_PATH) as file:
    original_threshold = json.load(file)["threshold"]

with open(NO_AGE_THRESHOLD_PATH) as file:
    no_age_threshold = json.load(file)["threshold"]

print("Both models loaded successfully.")


# ==========================================
# 3. LOAD AND ALIGN DATA
# ==========================================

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
    raise ValueError("Original and cleaned datasets do not align.")

order = (
    original["AppointmentDay"]
    .sort_values(kind="stable")
    .index.to_numpy()
)

original = original.iloc[order].reset_index(drop=True)
df = df.iloc[order].reset_index(drop=True)


# ==========================================
# 4. RECREATE TEST SPLIT
# ==========================================

unique_dates = (
    original["AppointmentDay"]
    .drop_duplicates()
    .sort_values()
    .reset_index(drop=True)
)

date_count = len(unique_dates)

validation_end = int(date_count * 0.85)

validation_cutoff = unique_dates.iloc[validation_end - 1]

test_mask = original["AppointmentDay"] > validation_cutoff

test_original = original.loc[test_mask].reset_index(drop=True)
test_df = df.loc[test_mask].reset_index(drop=True)

y_test = test_df["No-show"].map({
    "No": 0,
    "Yes": 1
})

X_original = test_df[ORIGINAL_FEATURES].copy()
X_no_age = test_df[NO_AGE_FEATURES].copy()

print("\nTest records:", len(test_df))


# ==========================================
# 5. GENERATE PREDICTIONS
# ==========================================

original_prob = original_model.predict_proba(X_original)[:, 1]
no_age_prob = no_age_model.predict_proba(X_no_age)[:, 1]

original_pred = (
    original_prob >= original_threshold
).astype(int)

no_age_pred = (
    no_age_prob >= no_age_threshold
).astype(int)


# ==========================================
# 6. OVERALL METRICS
# ==========================================

def calculate_metrics(y_true, probabilities, predictions):

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1]
    ).ravel()

    return {
        "ROC-AUC": roc_auc_score(y_true, probabilities),
        "PR-AUC": average_precision_score(y_true, probabilities),
        "Precision": precision_score(y_true, predictions, zero_division=0),
        "Recall": recall_score(y_true, predictions, zero_division=0),
        "F1-score": f1_score(y_true, predictions, zero_division=0),
        "Accuracy": (tp + tn) / (tp + tn + fp + fn),
        "False Positive Rate": fp / (fp + tn) if fp + tn else 0,
        "False Negative Rate": fn / (fn + tp) if fn + tp else 0
    }


original_metrics = calculate_metrics(
    y_test, original_prob, original_pred
)

no_age_metrics = calculate_metrics(
    y_test, no_age_prob, no_age_pred
)

overall = pd.DataFrame({
    "Original model (with age)": original_metrics,
    "No-age model": no_age_metrics
})

print("\n===== OVERALL MODEL COMPARISON =====")
print(overall.round(4).to_string())

overall.to_csv(OUTPUT_DIR / "model_comparison_overall.csv")


# ==========================================
# 7. AGE-GROUP COMPARISON
# ==========================================

test_original["Age_Group"] = pd.cut(
    test_original["Age"],
    bins=[-1, 17, 30, 45, 60, float("inf")],
    labels=[
        "Under 18",
        "18-30",
        "31-45",
        "46-60",
        "Over 60"
    ]
)

age_results = []

for group in test_original["Age_Group"].dropna().unique():

    mask = (
        test_original["Age_Group"] == group
    ).to_numpy()

    group_y = y_test.to_numpy()[mask]

    for model_name, probabilities, predictions in [
        ("Original", original_prob, original_pred),
        ("No-age", no_age_prob, no_age_pred)
    ]:

        metrics = calculate_metrics(
            group_y,
            probabilities[mask],
            predictions[mask]
        )

        age_results.append({
            "Age group": str(group),
            "Model": model_name,
            "Records": len(group_y),
            "No-show rate": group_y.mean(),
            **metrics
        })


age_results_df = pd.DataFrame(age_results)

print("\n===== AGE-GROUP COMPARISON =====")
print(age_results_df.round(4).to_string(index=False))

age_results_df.to_csv(
    OUTPUT_DIR / "model_comparison_age.csv",
    index=False
)


# ==========================================
# 8. GENDER COMPARISON
# ==========================================

gender_results = []

for gender in sorted(test_original["Gender"].dropna().unique()):

    mask = (
        test_original["Gender"] == gender
    ).to_numpy()

    group_y = y_test.to_numpy()[mask]

    for model_name, probabilities, predictions in [
        ("Original", original_prob, original_pred),
        ("No-age", no_age_prob, no_age_pred)
    ]:

        metrics = calculate_metrics(
            group_y,
            probabilities[mask],
            predictions[mask]
        )

        gender_results.append({
            "Gender": gender,
            "Model": model_name,
            "Records": len(group_y),
            "No-show rate": group_y.mean(),
            **metrics
        })


gender_results_df = pd.DataFrame(gender_results)

print("\n===== GENDER COMPARISON =====")
print(gender_results_df.round(4).to_string(index=False))

gender_results_df.to_csv(
    OUTPUT_DIR / "model_comparison_gender.csv",
    index=False
)


# ==========================================
# 9. CALIBRATION COMPARISON
# ==========================================

calibration_results = []

for model_name, probabilities in [
    ("Original", original_prob),
    ("No-age", no_age_prob)
]:

    fraction_positive, mean_predicted = calibration_curve(
        y_test,
        probabilities,
        n_bins=10,
        strategy="quantile"
    )

    for predicted, observed in zip(
        mean_predicted,
        fraction_positive
    ):

        calibration_results.append({
            "Model": model_name,
            "Mean predicted probability": predicted,
            "Observed no-show rate": observed
        })


calibration_df = pd.DataFrame(calibration_results)

print("\n===== CALIBRATION COMPARISON =====")
print(calibration_df.round(4).to_string(index=False))

calibration_df.to_csv(
    OUTPUT_DIR / "model_comparison_calibration.csv",
    index=False
)


# ==========================================
# 10. SAVE SUMMARY
# ==========================================

print("\n===================================")
print("MODEL COMPARISON COMPLETED")
print("===================================")

print("Overall:", OUTPUT_DIR / "model_comparison_overall.csv")
print("Age:", OUTPUT_DIR / "model_comparison_age.csv")
print("Gender:", OUTPUT_DIR / "model_comparison_gender.csv")
print("Calibration:", OUTPUT_DIR / "model_comparison_calibration.csv")
