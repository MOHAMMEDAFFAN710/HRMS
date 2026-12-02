
from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import confusion_matrix


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "ml" / "models"

RANDOM_STATE = 42
N_BOOTSTRAPS = 1000

AGE_MODEL_NAME = "With Age"
NO_AGE_MODEL_NAME = "Without Age"

METRICS = [
    "precision",
    "recall",
    "f1",
    "fpr",
    "fnr",
]


# ==========================================
# 2. LOAD V2 MODELS AND THRESHOLDS
# ==========================================

print("Loading V2 models...")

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
# 3. LOAD AND ALIGN DATASETS
# ==========================================

print("Loading datasets...")

df = pd.read_csv(
    DATA_DIR / "appointments_cleaned.csv"
)

original = pd.read_csv(
    DATA_DIR / "appointments_delayed.csv"
)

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
    raise ValueError(
        "Dataset alignment failed: row counts differ."
    )

order = (
    original["AppointmentDay"]
    .sort_values(kind="stable")
    .index.to_numpy()
)

df = df.iloc[order].reset_index(drop=True)
original = original.iloc[order].reset_index(drop=True)


# ==========================================
# 4. RECREATE EXACT V2 TEST PARTITION
# ==========================================

print("Recreating V2 chronological split...")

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

threshold_date_end = int(
    date_count * THRESHOLD_END
)

if threshold_date_end <= 0:
    raise ValueError("Invalid V2 split boundary.")

test_cutoff = unique_dates.iloc[
    threshold_date_end - 1
]

test_mask = (
    original["AppointmentDay"] > test_cutoff
)

test_df = df.loc[test_mask].reset_index(drop=True)

test_original = (
    original.loc[test_mask].reset_index(drop=True)
)

if len(test_df) == 0:
    raise ValueError("No test records found.")

y = (
    test_df["No-show"]
    .map({"No": 0, "Yes": 1})
    .to_numpy()
)

if pd.isna(y).any():
    raise ValueError("Invalid target labels.")

patient_ids = test_original["PatientId"].to_numpy()
ages = test_df["Age"].to_numpy()

if pd.isna(patient_ids).any():
    raise ValueError("Missing patient IDs in test data.")

print("Test records:", len(test_df))
print(
    "Test date range:",
    test_original["AppointmentDay"].min(),
    "to",
    test_original["AppointmentDay"].max(),
)
print("Unique patients:", pd.Series(patient_ids).nunique())


# ==========================================
# 5. GENERATE PREDICTIONS
# ==========================================

print("Generating model predictions...")

X_age = test_df[
    [
        "Age",
        "waiting_days",
        "appointment_weekday",
        "appointment_month",
    ]
].copy()

X_no_age = test_df[
    [
        "waiting_days",
        "appointment_weekday",
        "appointment_month",
    ]
].copy()

age_prob = age_model.predict_proba(X_age)[:, 1]

no_age_prob = no_age_model.predict_proba(
    X_no_age
)[:, 1]

age_pred = (
    age_prob >= age_threshold
).astype(int)

no_age_pred = (
    no_age_prob >= no_age_threshold
).astype(int)


# ==========================================
# 6. DEFINE AGE GROUPS FOR EVALUATION
# ==========================================

age_groups = {
    "Under 18": ages < 18,

    "18-30": (
        (ages >= 18) & (ages <= 30)
    ),

    "31-45": (
        (ages >= 31) & (ages <= 45)
    ),

    "46-60": (
        (ages >= 46) & (ages <= 60)
    ),

    "Over 60": ages > 60,
}


# ==========================================
# 7. METRIC CALCULATION
# ==========================================

def calculate_metrics(actual, predicted):

    tn, fp, fn, tp = confusion_matrix(
        actual,
        predicted,
        labels=[0, 1],
    ).ravel()

    precision = (
        tp / (tp + fp)
        if (tp + fp) > 0
        else 0.0
    )

    recall = (
        tp / (tp + fn)
        if (tp + fn) > 0
        else 0.0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )

    fpr = (
        fp / (fp + tn)
        if (fp + tn) > 0
        else 0.0
    )

    fnr = (
        fn / (fn + tp)
        if (fn + tp) > 0
        else 0.0
    )

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "fpr": fpr,
        "fnr": fnr,
    }


# ==========================================
# 8. PATIENT-LEVEL METRICS
# ==========================================

def calculate_group_metrics(indices):

    results = {}

    for group_name, group_mask in age_groups.items():

        selected = indices[
            group_mask[indices]
        ]

        if len(selected) == 0:
            continue

        actual = y[selected]

        for model_name, predictions in [
            (AGE_MODEL_NAME, age_pred),
            (NO_AGE_MODEL_NAME, no_age_pred),
        ]:

            predicted = predictions[selected]

            results[(group_name, model_name)] = (
                calculate_metrics(actual, predicted)
            )

    return results


# ==========================================
# 9. POINT ESTIMATES
# ==========================================

print("\nCalculating point estimates...")

all_indices = np.arange(len(y))

point_estimates = calculate_group_metrics(
    all_indices
)


# ==========================================
# 10. PREPARE PATIENT CLUSTERS
# ==========================================

print("\nPreparing patient clusters...")

unique_patients = np.unique(patient_ids)

patient_rows = {
    patient: np.flatnonzero(patient_ids == patient)
    for patient in unique_patients
}

print("Patients available for bootstrap:", len(unique_patients))


# ==========================================
# 11. PAIRED PATIENT-LEVEL BOOTSTRAP
# ==========================================

print("\nRunning paired patient-level bootstrap...")

rng = np.random.default_rng(RANDOM_STATE)

bootstrap_values = {
    (group_name, metric): []
    for group_name in age_groups
    for metric in METRICS
}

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

    bootstrap_metrics = calculate_group_metrics(
        sampled_indices
    )

    for group_name in age_groups:

        with_age = bootstrap_metrics.get(
            (group_name, AGE_MODEL_NAME)
        )

        without_age = bootstrap_metrics.get(
            (group_name, NO_AGE_MODEL_NAME)
        )

        if with_age is None or without_age is None:
            continue

        for metric in METRICS:

            difference = (
                without_age[metric]
                - with_age[metric]
            )

            bootstrap_values[
                (group_name, metric)
            ].append(difference)

    if (iteration + 1) % 100 == 0:
        print(
            f"Completed {iteration + 1}/{N_BOOTSTRAPS}"
        )


# ==========================================
# 12. CALCULATE CONFIDENCE INTERVALS
# ==========================================

print("\nCalculating confidence intervals...")

results = []

for group_name in age_groups:

    for metric in METRICS:

        with_age = point_estimates.get(
            (group_name, AGE_MODEL_NAME)
        )

        without_age = point_estimates.get(
            (group_name, NO_AGE_MODEL_NAME)
        )

        if with_age is None or without_age is None:
            continue

        differences = np.asarray(
            bootstrap_values[(group_name, metric)]
        )

        if len(differences) == 0:
            continue

        ci_lower, ci_upper = np.percentile(
            differences,
            [2.5, 97.5],
        )

        results.append({
            "Age Group": group_name,
            "Metric": metric,
            "With Age": with_age[metric],
            "Without Age": without_age[metric],
            "Difference (No Age - With Age)": (
                without_age[metric] - with_age[metric]
            ),
            "95% CI Lower": ci_lower,
            "95% CI Upper": ci_upper,
            "Bootstrap Samples": len(differences),
        })


# ==========================================
# 13. DISPLAY RESULTS
# ==========================================

results_df = pd.DataFrame(results)

print("\n==========================================")
print("CARELINE V2 PATIENT-LEVEL BOOTSTRAP")
print("==========================================")

print("\nDifference = No-Age Model minus Age Model")

print(
    results_df.to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}",
    )
)


# ==========================================
# 14. SAVE RESULTS
# ==========================================

output_path = (
    BASE_DIR
    / "ml"
    / "patient_age_bootstrap_results_v2.csv"
)

results_df.to_csv(
    output_path,
    index=False,
)

print("\nResults saved to:", output_path)
print("\nV2 patient-level bootstrap completed.")
