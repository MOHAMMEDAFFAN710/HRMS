
from pathlib import Path
import json

import joblib
import pandas as pd

from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "ml" / "models"

# ==========================================
# 1. LOAD V2 MODELS
# ==========================================

age_model = joblib.load(
    MODEL_DIR / "careline_v2_model.joblib"
)

no_age_model = joblib.load(
    MODEL_DIR / "careline_no_age_v2_model.joblib"
)

with open(
    MODEL_DIR / "careline_v2_threshold.json",
    encoding="utf-8",
) as f:
    age_threshold = json.load(f)["threshold"]

with open(
    MODEL_DIR / "careline_no_age_v2_threshold.json",
    encoding="utf-8",
) as f:
    no_age_threshold = json.load(f)["threshold"]


# ==========================================
# 2. LOAD AND ALIGN DATASETS
# ==========================================

df = pd.read_csv(DATA_DIR / "appointments_cleaned.csv")
original = pd.read_csv(DATA_DIR / "appointments_delayed.csv")

original["AppointmentDay"] = pd.to_datetime(
    original["AppointmentDay"],
    utc=True,
    errors="coerce",
)

original["ScheduledDay"] = pd.to_datetime(
    original["ScheduledDay"],
    utc=True,
    errors="coerce",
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
    raise ValueError("Dataset alignment failed.")

order = (
    original["AppointmentDay"]
    .sort_values(kind="stable")
    .index.to_numpy()
)

df = df.iloc[order].reset_index(drop=True)
original = original.iloc[order].reset_index(drop=True)


# ==========================================
# 3. RECREATE EXACT V2 CHRONOLOGICAL SPLIT
# ==========================================

TRAIN_END = 0.60
CALIBRATION_END = 0.75
THRESHOLD_END = 0.85

unique_dates = (
    original["AppointmentDay"]
    .drop_duplicates()
    .sort_values()
    .reset_index(drop=True)
)

date_count = len(unique_dates)

train_date_end = int(date_count * TRAIN_END)
calibration_date_end = int(date_count * CALIBRATION_END)
threshold_date_end = int(date_count * THRESHOLD_END)

if min(
    train_date_end,
    calibration_date_end,
    threshold_date_end,
) <= 0:
    raise ValueError("Invalid chronological split boundaries.")

test_cutoff = unique_dates.iloc[threshold_date_end - 1]

dates = original["AppointmentDay"]
test_mask = dates > test_cutoff

test_df = df.loc[test_mask].reset_index(drop=True)

if len(test_df) == 0:
    raise ValueError("No test records found.")

y_test = test_df["No-show"].map({
    "No": 0,
    "Yes": 1,
})

if y_test.isna().any():
    raise ValueError("Invalid target labels in test data.")


# ==========================================
# 4. PREPARE MODEL INPUTS
# ==========================================

# Age-based model
X_age = test_df[
    [
        "Age",
        "waiting_days",
        "appointment_weekday",
        "appointment_month",
    ]
].copy()

# No-age model
# Age is deliberately excluded.
X_no_age = test_df[
    [
        "waiting_days",
        "appointment_weekday",
        "appointment_month",
    ]
].copy()


# ==========================================
# 5. GENERATE PREDICTIONS
# ==========================================

age_probabilities = age_model.predict_proba(X_age)[:, 1]

no_age_probabilities = no_age_model.predict_proba(
    X_no_age
)[:, 1]

age_predictions = (
    age_probabilities >= age_threshold
).astype(int)

no_age_predictions = (
    no_age_probabilities >= no_age_threshold
).astype(int)


# ==========================================
# 6. CREATE AGE GROUPS FOR EVALUATION
# ==========================================

test_ages = test_df["Age"]

age_groups = pd.cut(
    test_ages,
    bins=[
        -float("inf"),
        17,
        30,
        45,
        60,
        float("inf"),
    ],
    labels=[
        "Under 18",
        "18-30",
        "31-45",
        "46-60",
        "Over 60",
    ],
    include_lowest=True,
)


# ==========================================
# 7. METRIC CALCULATION
# ==========================================

def calculate_metrics(y_true, predictions):

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        predictions,
        labels=[0, 1],
    ).ravel()

    return {
        "Records": len(y_true),
        "No-show Rate": y_true.mean(),

        "Precision": precision_score(
            y_true,
            predictions,
            zero_division=0,
        ),

        "Recall": recall_score(
            y_true,
            predictions,
            zero_division=0,
        ),

        "F1-score": f1_score(
            y_true,
            predictions,
            zero_division=0,
        ),

        "False Positive Rate": (
            fp / (fp + tn) if (fp + tn) else 0
        ),

        "False Negative Rate": (
            fn / (fn + tp) if (fn + tp) else 0
        ),
    }


# ==========================================
# 8. COMPARE BOTH MODELS BY AGE GROUP
# ==========================================

results = []

group_order = [
    "Under 18",
    "18-30",
    "31-45",
    "46-60",
    "Over 60",
]

for group in group_order:

    mask = (
        age_groups == group
    ).fillna(False).to_numpy()

    if not mask.any():
        continue

    group_y = y_test.to_numpy()[mask]

    for model_name, predictions in [
        ("With Age", age_predictions),
        ("Without Age", no_age_predictions),
    ]:

        metrics = calculate_metrics(
            group_y,
            predictions[mask],
        )

        results.append({
            "Age Group": group,
            "Model": model_name,
            **metrics,
        })


# ==========================================
# 9. DISPLAY AND SAVE RESULTS
# ==========================================

results_df = pd.DataFrame(results)

print("\n==========================================")
print("CARELINE V2 AGE-GROUP FAIRNESS COMPARISON")
print("==========================================")

print("\nTest records:", len(test_df))
print("Test dates:", test_df.shape[0])
print("Age-based threshold:", age_threshold)
print("No-age threshold:", no_age_threshold)

print("\n===== AGE GROUP MODEL COMPARISON =====")

print(
    results_df.to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}",
    )
)

output_path = (
    BASE_DIR
    / "ml"
    / "age_fairness_comparison_v2.csv"
)

results_df.to_csv(output_path, index=False)

print("\nResults saved to:", output_path)
print("\nV2 comparison completed.")
