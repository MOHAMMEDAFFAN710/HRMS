from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "ml" / "models"

RANDOM_STATE = 42
N_BOOTSTRAPS = 1000

# ------------------------------------------
# 1. LOAD MODELS AND THRESHOLDS
# ------------------------------------------

print("Loading models...")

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


# ------------------------------------------
# 2. LOAD AND ALIGN DATA
# ------------------------------------------

print("Loading datasets...")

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


# ------------------------------------------
# 3. RECREATE TEST SPLIT
# ------------------------------------------

unique_dates = (
    original["AppointmentDay"]
    .drop_duplicates()
    .sort_values()
    .reset_index(drop=True)
)

train_end = int(len(unique_dates) * 0.70)
validation_end = int(len(unique_dates) * 0.85)

validation_cutoff = unique_dates.iloc[validation_end - 1]

test_mask = (
    original["AppointmentDay"] > validation_cutoff
)

test_df = df.loc[test_mask].reset_index(drop=True)
test_original = original.loc[test_mask].reset_index(drop=True)

y = (
    test_df["No-show"]
    .map({"No": 0, "Yes": 1})
    .to_numpy()
)

patient_ids = test_original["PatientId"].to_numpy()
ages = test_df["Age"].to_numpy()


# ------------------------------------------
# 4. GENERATE PREDICTIONS
# ------------------------------------------

print("Generating predictions...")

X_age = test_df[
    [
        "Age",
        "waiting_days",
        "appointment_weekday",
        "appointment_month",
    ]
]

X_no_age = test_df[
    [
        "waiting_days",
        "appointment_weekday",
        "appointment_month",
    ]
]

age_prob = age_model.predict_proba(X_age)[:, 1]
no_age_prob = no_age_model.predict_proba(X_no_age)[:, 1]

age_pred = (age_prob >= age_threshold).astype(int)
no_age_pred = (no_age_prob >= no_age_threshold).astype(int)


# ------------------------------------------
# 5. DEFINE AGE GROUPS
# ------------------------------------------

age_groups = {
    "Under 18": ages < 18,
    "18-30": (ages >= 18) & (ages <= 30),
    "31-45": (ages >= 31) & (ages <= 45),
    "46-60": (ages >= 46) & (ages <= 60),
    "Over 60": ages > 60,
}


# ------------------------------------------
# 6. METRIC FUNCTION
# ------------------------------------------

def calculate_metrics(indices):
    results = {}

    for group_name, group_mask in age_groups.items():
        selected = indices[group_mask[indices]]

        if len(selected) == 0:
            continue

        actual = y[selected]

        for model_name, predictions in [
            ("With Age", age_pred),
            ("Without Age", no_age_pred),
        ]:
            predicted = predictions[selected]

            results[(group_name, model_name)] = {
                "precision": precision_score(
                    actual, predicted, zero_division=0
                ),
                "recall": recall_score(
                    actual, predicted, zero_division=0
                ),
                "f1": f1_score(
                    actual, predicted, zero_division=0
                ),
            }

    return results


# ------------------------------------------
# 7. POINT ESTIMATES
# ------------------------------------------

print("\nCalculating point estimates...")

all_indices = np.arange(len(y))
point_estimates = calculate_metrics(all_indices)


# ------------------------------------------
# 8. PATIENT-LEVEL BOOTSTRAP
# ------------------------------------------

print("\nRunning patient-level bootstrap...")

rng = np.random.default_rng(RANDOM_STATE)

unique_patients = np.unique(patient_ids)

patient_rows = {
    patient: np.flatnonzero(patient_ids == patient)
    for patient in unique_patients
}

bootstrap_values = {}

for group_name in age_groups:
    for metric in ["precision", "recall", "f1"]:
        bootstrap_values[(group_name, metric)] = []

for iteration in range(N_BOOTSTRAPS):

    sampled_patients = rng.choice(
        unique_patients,
        size=len(unique_patients),
        replace=True,
    )

    sampled_indices = np.concatenate([
        patient_rows[patient]
        for patient in sampled_patients
    ])

    metrics = calculate_metrics(sampled_indices)

    for group_name in age_groups:
        for metric in ["precision", "recall", "f1"]:

            with_age = metrics.get(
                (group_name, "With Age")
            )

            without_age = metrics.get(
                (group_name, "Without Age")
            )

            if with_age is None or without_age is None:
                continue

            difference = (
                without_age[metric] - with_age[metric]
            )

            bootstrap_values[
                (group_name, metric)
            ].append(difference)

    if (iteration + 1) % 100 == 0:
        print(f"Completed {iteration + 1}/{N_BOOTSTRAPS}")


# ------------------------------------------
# 9. RESULTS AND CONFIDENCE INTERVALS
# ------------------------------------------

print("\n===== PAIRED AGE-GROUP BOOTSTRAP =====")

results = []

for group_name in age_groups:

    for metric in ["precision", "recall", "f1"]:

        values = np.asarray(
            bootstrap_values[(group_name, metric)]
        )

        if len(values) == 0:
            continue

        lower, upper = np.percentile(
            values,
            [2.5, 97.5],
        )

        point_difference = (
            point_estimates[(group_name, "Without Age")][metric]
            - point_estimates[(group_name, "With Age")][metric]
        )

        results.append({
            "Age Group": group_name,
            "Metric": metric,
            "Difference": point_difference,
            "CI Lower": lower,
            "CI Upper": upper,
            "Bootstrap Samples": len(values),
        })

        print(
            f"{group_name:10s} | "
            f"{metric:10s} | "
            f"Difference: {point_difference:+.4f} | "
            f"95% CI: [{lower:.4f}, {upper:.4f}]"
        )


# ------------------------------------------
# 10. SAVE RESULTS
# ------------------------------------------

output_path = BASE_DIR / "ml" / "patient_age_bootstrap_results.csv"

pd.DataFrame(results).to_csv(
    output_path,
    index=False,
)

print("\nResults saved to:", output_path)
print("\nPatient-level bootstrap completed.")
