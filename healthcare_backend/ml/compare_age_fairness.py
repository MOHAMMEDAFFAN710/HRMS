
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

# Model files
age_model = joblib.load(
    MODEL_DIR / "careline_schema_model.joblib"
)

no_age_model = joblib.load(
    MODEL_DIR / "careline_no_age_schema_model.joblib"
)

with open(
    MODEL_DIR / "careline_schema_threshold.json",
    encoding="utf-8",
) as f:
    age_threshold = json.load(f)["threshold"]

with open(
    MODEL_DIR / "careline_no_age_schema_threshold.json",
    encoding="utf-8",
) as f:
    no_age_threshold = json.load(f)["threshold"]


# Load datasets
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

# Recreate the exact chronological split
unique_dates = (
    original["AppointmentDay"]
    .drop_duplicates()
    .sort_values()
    .reset_index(drop=True)
)

date_count = len(unique_dates)

train_date_end = int(date_count * 0.70)
validation_date_end = int(date_count * 0.85)

train_cutoff = unique_dates.iloc[train_date_end - 1]
validation_cutoff = unique_dates.iloc[validation_date_end - 1]

dates = original["AppointmentDay"]

test_mask = dates > validation_cutoff

test_df = df.loc[test_mask].reset_index(drop=True)

y_test = (
    test_df["No-show"]
    .map({"No": 0, "Yes": 1})
)

if y_test.isna().any():
    raise ValueError("Invalid target labels in test data.")

# Model A: age included
X_age = test_df[
    [
        "Age",
        "waiting_days",
        "appointment_weekday",
        "appointment_month",
    ]
].copy()

# Model B: age excluded
X_no_age = test_df[
    [
        "waiting_days",
        "appointment_weekday",
        "appointment_month",
    ]
].copy()

# Predictions using each model's own threshold
age_probabilities = age_model.predict_proba(X_age)[:, 1]
no_age_probabilities = no_age_model.predict_proba(X_no_age)[:, 1]

age_predictions = (
    age_probabilities >= age_threshold
).astype(int)

no_age_predictions = (
    no_age_probabilities >= no_age_threshold
).astype(int)


# Create age groups for evaluation only.
# Age is not supplied to the no-age model.
test_ages = test_df["Age"]

age_groups = pd.cut(
    test_ages,
    bins=[-float("inf"), 17, 30, 45, 60, float("inf")],
    labels=[
        "Under 18",
        "18-30",
        "31-45",
        "46-60",
        "Over 60",
    ],
)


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
            y_true, predictions, zero_division=0
        ),
        "Recall": recall_score(
            y_true, predictions, zero_division=0
        ),
        "F1-score": f1_score(
            y_true, predictions, zero_division=0
        ),
        "False Positive Rate": (
            fp / (fp + tn) if (fp + tn) else 0
        ),
        "False Negative Rate": (
            fn / (fn + tp) if (fn + tp) else 0
        ),
    }


results = []

for group in age_groups.dropna().unique():
    mask = age_groups == group

    group_y = y_test.loc[mask].to_numpy()

    for model_name, predictions in [
        ("With Age", age_predictions),
        ("Without Age", no_age_predictions),
    ]:
        metrics = calculate_metrics(
            group_y,
            predictions[mask.to_numpy()],
        )

        results.append({
            "Age Group": str(group),
            "Model": model_name,
            **metrics,
        })

results_df = pd.DataFrame(results)

print("\n===== AGE GROUP MODEL COMPARISON =====")
print(
    results_df.to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}",
    )
)

output_path = BASE_DIR / "ml" / "age_fairness_comparison.csv"

results_df.to_csv(output_path, index=False)

print("\nResults saved to:", output_path)
print("\nComparison completed.")
