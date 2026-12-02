
from pathlib import Path

import joblib
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    classification_report,
    confusion_matrix
)


# ==========================================
# 1. PATH CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "appointments_delayed.csv"
CLEANED_PATH = BASE_DIR / "data" / "appointments_cleaned.csv"

MODEL_PATH = (
    BASE_DIR / "ml" / "models" / "careline_booking_model.joblib"
)

ML_DIR = BASE_DIR / "ml"
ML_DIR.mkdir(parents=True, exist_ok=True)

FEATURES = [
    "Age",
    "Gender",
    "waiting_days",
    "appointment_weekday",
    "appointment_month"
]


# ==========================================
# 2. LOAD DATA AND MODEL
# ==========================================

print("Loading dataset and calibrated model...")

original = pd.read_csv(DATA_PATH)
df = pd.read_csv(CLEANED_PATH)

model = joblib.load(MODEL_PATH)

print("Dataset loaded:", df.shape)
print("Calibrated model loaded.")


# ==========================================
# 3. RECREATE DATA CLEANING
# ==========================================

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
    raise ValueError(
        "Original and cleaned datasets do not align."
    )

original["appointment_weekday"] = (
    original["AppointmentDay"].dt.day_of_week
)

original["appointment_month"] = (
    original["AppointmentDay"].dt.month
)


# ==========================================
# 4. RECREATE CHRONOLOGICAL SPLIT
# ==========================================

order = (
    original["AppointmentDay"]
    .sort_values(kind="stable")
    .index.to_numpy()
)

original = original.iloc[order].reset_index(drop=True)
df = df.iloc[order].reset_index(drop=True)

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

sorted_dates = original["AppointmentDay"]

train_mask = sorted_dates <= train_cutoff

validation_mask = (
    (sorted_dates > train_cutoff)
    & (sorted_dates <= validation_cutoff)
)

test_mask = sorted_dates > validation_cutoff

X_train = df.loc[train_mask, FEATURES].copy()

X_test = df.loc[test_mask, FEATURES].copy()

y_train = df.loc[train_mask, "No-show"].map({
    "No": 0,
    "Yes": 1
})

y_test = df.loc[test_mask, "No-show"].map({
    "No": 0,
    "Yes": 1
})

print("\n===== DATA SPLIT =====")

print("Training records:", len(X_train))
print("Testing records:", len(X_test))


# ==========================================
# 5. PATIENT OVERLAP ANALYSIS
# ==========================================

print("\n===== PATIENT OVERLAP =====")

train_patient_ids = set(
    original.loc[train_mask, "PatientId"].dropna()
)

validation_patient_ids = set(
    original.loc[validation_mask, "PatientId"].dropna()
)

test_patient_ids = set(
    original.loc[test_mask, "PatientId"].dropna()
)

print("Training unique patients:", len(train_patient_ids))
print("Validation unique patients:", len(validation_patient_ids))
print("Testing unique patients:", len(test_patient_ids))

print(
    "Train-validation overlapping patients:",
    len(train_patient_ids & validation_patient_ids)
)

print(
    "Train-test overlapping patients:",
    len(train_patient_ids & test_patient_ids)
)

print(
    "Validation-test overlapping patients:",
    len(validation_patient_ids & test_patient_ids)
)


# ==========================================
# 6. CALCULATE TEST PREDICTIONS
# ==========================================

test_probabilities = model.predict_proba(X_test)[:, 1]

threshold_path = (
    BASE_DIR / "ml" / "models" / "careline_booking_threshold.json"
)

import json

with open(threshold_path, "r") as file:
    threshold_data = json.load(file)

threshold = threshold_data["threshold"]

test_predictions = (
    test_probabilities >= threshold
).astype(int)

print("\n===== OVERALL TEST RESULTS =====")

print("Threshold:", threshold)

print("ROC-AUC:", roc_auc_score(y_test, test_probabilities))

print(
    "PR-AUC:",
    average_precision_score(y_test, test_probabilities)
)

print("\nClassification report:")

print(
    classification_report(
        y_test,
        test_predictions,
        zero_division=0
    )
)

print("Confusion matrix:")
print(confusion_matrix(y_test, test_predictions))


# ==========================================
# 7. RETURNING VS UNSEEN PATIENTS
# ==========================================

test_patient_ids = original.loc[
    test_mask, "PatientId"
].reset_index(drop=True)

returning_mask = test_patient_ids.isin(train_patient_ids)

unseen_mask = ~returning_mask

groups = {
    "Returning patients": returning_mask,
    "Unseen patients": unseen_mask
}

print("\n===== RETURNING VS UNSEEN PATIENTS =====")

group_results = []

for group_name, group_mask in groups.items():

    group_y = y_test.reset_index(drop=True).loc[group_mask]
    group_probabilities = test_probabilities[group_mask.to_numpy()]
    group_predictions = test_predictions[group_mask.to_numpy()]

    print(f"\n--- {group_name} ---")

    print("Records:", len(group_y))
    print("No-show cases:", int(group_y.sum()))

    if len(group_y) == 0:
        print("No records available for this group.")
        continue

    print(
        "No-show rate:",
        round(group_y.mean(), 4)
    )

    print(
        "Precision / Recall / F1:"
    )

    print(
        classification_report(
            group_y,
            group_predictions,
            zero_division=0
        )
    )

    print("Confusion matrix:")
    print(
        confusion_matrix(
            group_y,
            group_predictions,
            labels=[0, 1]
        )
    )

    if group_y.nunique() == 2:
        group_roc = roc_auc_score(
            group_y,
            group_probabilities
        )

        group_pr = average_precision_score(
            group_y,
            group_probabilities
        )

        print("ROC-AUC:", round(group_roc, 4))
        print("PR-AUC:", round(group_pr, 4))

    else:
        group_roc = None
        group_pr = None

        print("ROC-AUC / PR-AUC unavailable: only one class present.")

    report = classification_report(
        group_y,
        group_predictions,
        output_dict=True,
        zero_division=0
    )

    group_results.append({
        "Group": group_name,
        "Records": len(group_y),
        "No-show cases": int(group_y.sum()),
        "No-show rate": group_y.mean(),
        "Precision": report["1"]["precision"],
        "Recall": report["1"]["recall"],
        "F1-score": report["1"]["f1-score"],
        "ROC-AUC": group_roc,
        "PR-AUC": group_pr
    })


# ==========================================
# 8. SAVE PATIENT GROUP RESULTS
# ==========================================

group_results_df = pd.DataFrame(group_results)

print("\n===== PATIENT GROUP COMPARISON =====")
print(group_results_df.to_string(index=False))

group_results_df.to_csv(
    ML_DIR / "patient_group_results.csv",
    index=False
)

print("\nPatient group results saved.")


# ==========================================
# 9. CALIBRATION ANALYSIS
# ==========================================

fraction_positive, mean_predicted = calibration_curve(
    y_test,
    test_probabilities,
    n_bins=10,
    strategy="quantile"
)

calibration_results = pd.DataFrame({
    "Mean predicted probability": mean_predicted,
    "Observed no-show rate": fraction_positive
})

print("\n===== CALIBRATION RESULTS =====")
print(calibration_results.to_string(index=False))

calibration_results.to_csv(
    ML_DIR / "calibration_results.csv",
    index=False
)


# ==========================================
# 10. CALIBRATION PLOT
# ==========================================

plt.figure(figsize=(8, 6))

plt.plot(
    mean_predicted,
    fraction_positive,
    marker="o",
    label="Calibrated Random Forest"
)

plt.plot(
    [0, 1],
    [0, 1],
    linestyle="--",
    label="Perfect calibration"
)

plt.xlabel("Mean predicted probability")
plt.ylabel("Observed no-show rate")

plt.title("Careline Model Calibration")

plt.legend()
plt.grid(True)
plt.tight_layout()

plt.savefig(
    ML_DIR / "calibration_plot.png",
    dpi=300
)

plt.close()


# ==========================================
# 11. COMPLETION
# ==========================================

print("\n===================================")
print("CARELINE DIAGNOSTICS COMPLETED")
print("===================================")

print("Calibration plot:", ML_DIR / "calibration_plot.png")
print("Calibration results:", ML_DIR / "calibration_results.csv")
print("Patient group results:", ML_DIR / "patient_group_results.csv")
