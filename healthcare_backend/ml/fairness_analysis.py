
from pathlib import Path
import json

import joblib
import pandas as pd

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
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

THRESHOLD_PATH = (
    BASE_DIR / "ml" / "models" / "careline_booking_threshold.json"
)

OUTPUT_PATH = BASE_DIR / "ml" / "fairness_results.csv"

FEATURES = [
    "Age",
    "Gender",
    "waiting_days",
    "appointment_weekday",
    "appointment_month"
]


# ==========================================
# 2. LOAD MODEL AND DATA
# ==========================================

print("Loading model and dataset...")

original = pd.read_csv(DATA_PATH)
df = pd.read_csv(CLEANED_PATH)

model = joblib.load(MODEL_PATH)

with open(THRESHOLD_PATH, "r") as file:
    threshold = json.load(file)["threshold"]


# ==========================================
# 3. RECREATE CHRONOLOGICAL TEST SPLIT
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
    raise ValueError("Dataset alignment error.")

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

validation_date_end = int(date_count * 0.85)

validation_cutoff = unique_dates.iloc[
    validation_date_end - 1
]

test_mask = (
    original["AppointmentDay"] > validation_cutoff
)

test = original.loc[test_mask].copy().reset_index(drop=True)
test_df = df.loc[test_mask].copy().reset_index(drop=True)

X_test = test_df[FEATURES].copy()

y_test = test_df["No-show"].map({
    "No": 0,
    "Yes": 1
})


# ==========================================
# 4. GENERATE PREDICTIONS
# ==========================================

probabilities = model.predict_proba(X_test)[:, 1]

predictions = (
    probabilities >= threshold
).astype(int)

print("\nTest records:", len(test))
print("Threshold:", threshold)


# ==========================================
# 5. BUILD EVALUATION DATAFRAME
# ==========================================

evaluation = pd.DataFrame({
    "Gender": test["Gender"].values,
    "Age": test["Age"].values,
    "Actual": y_test.values,
    "Predicted": predictions,
    "Probability": probabilities
})

evaluation["Age_Group"] = pd.cut(
    evaluation["Age"],
    bins=[-1, 17, 30, 45, 60, float("inf")],
    labels=[
        "Under 18",
        "18-30",
        "31-45",
        "46-60",
        "Over 60"
    ]
)


# ==========================================
# 6. FAIRNESS METRIC FUNCTION
# ==========================================

def evaluate_group(data, group_name, group_value):

    actual = data["Actual"]
    predicted = data["Predicted"]

    tn, fp, fn, tp = confusion_matrix(
        actual,
        predicted,
        labels=[0, 1]
    ).ravel()

    precision = precision_score(
        actual,
        predicted,
        zero_division=0
    )

    recall = recall_score(
        actual,
        predicted,
        zero_division=0
    )

    f1 = f1_score(
        actual,
        predicted,
        zero_division=0
    )

    fpr = fp / (fp + tn) if (fp + tn) else 0

    fnr = fn / (fn + tp) if (fn + tp) else 0

    return {
        "Group Type": group_name,
        "Group": str(group_value),
        "Records": len(data),
        "No-show Rate": actual.mean(),
        "Precision": precision,
        "Recall": recall,
        "F1-score": f1,
        "False Positive Rate": fpr,
        "False Negative Rate": fnr
    }


# ==========================================
# 7. GENDER EVALUATION
# ==========================================

print("\n===== GENDER FAIRNESS ANALYSIS =====")

results = []

for gender in sorted(evaluation["Gender"].dropna().unique()):

    group = evaluation[
        evaluation["Gender"] == gender
    ]

    result = evaluate_group(
        group,
        "Gender",
        gender
    )

    results.append(result)

    print(f"\nGender: {gender}")
    print(pd.Series(result).to_string())


# ==========================================
# 8. AGE GROUP EVALUATION
# ==========================================

print("\n===== AGE GROUP FAIRNESS ANALYSIS =====")

for age_group in evaluation["Age_Group"].dropna().unique():

    group = evaluation[
        evaluation["Age_Group"] == age_group
    ]

    result = evaluate_group(
        group,
        "Age",
        age_group
    )

    results.append(result)

    print(f"\nAge group: {age_group}")
    print(pd.Series(result).to_string())


# ==========================================
# 9. SAVE RESULTS
# ==========================================

results_df = pd.DataFrame(results)

results_df.to_csv(
    OUTPUT_PATH,
    index=False
)

print("\n===== FAIRNESS SUMMARY =====")

print(results_df.to_string(index=False))

print("\nResults saved to:")
print(OUTPUT_PATH)

print("\nFairness analysis completed.")
