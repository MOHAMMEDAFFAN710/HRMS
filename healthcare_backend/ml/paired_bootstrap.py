
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
)

# ==========================================
# 1. PATHS AND CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "appointments_cleaned.csv"
ORIGINAL_DATA_PATH = BASE_DIR / "data" / "appointments_delayed.csv"

MODEL_DIR = BASE_DIR / "ml" / "models"

ORIGINAL_MODEL_PATH = MODEL_DIR / "careline_booking_model.joblib"
NO_AGE_MODEL_PATH = MODEL_DIR / "careline_no_age_model.joblib"

OUTPUT_PATH = BASE_DIR / "ml" / "paired_bootstrap_results.csv"

N_BOOTSTRAPS = 1000
RANDOM_STATE = 42

# Thresholds selected using validation data
ORIGINAL_THRESHOLD = 0.20424040838656968
NO_AGE_THRESHOLD = 0.2124944095172183

# ==========================================
# 2. LOAD DATA AND MODELS
# ==========================================

print("Loading datasets...")

df = pd.read_csv(DATA_PATH)
original = pd.read_csv(ORIGINAL_DATA_PATH)

print("Loading trained models...")

original_model = joblib.load(ORIGINAL_MODEL_PATH)
no_age_model = joblib.load(NO_AGE_MODEL_PATH)

# ==========================================
# 3. RECREATE EXACT CHRONOLOGICAL SPLIT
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

order = (
    original["AppointmentDay"]
    .sort_values(kind="stable")
    .index.to_numpy()
)

df = df.iloc[order].reset_index(drop=True)

sorted_dates = (
    original.loc[order, "AppointmentDay"]
    .reset_index(drop=True)
)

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

test_mask = sorted_dates > validation_cutoff

test_df = df.loc[test_mask].reset_index(drop=True)

y_test = test_df["No-show"].map({
    "No": 0,
    "Yes": 1
}).to_numpy()

if pd.isna(y_test).any():
    raise ValueError("Unexpected target labels.")

# ==========================================
# 4. PREPARE TEST FEATURES
# ==========================================

original_features = [
    "Age",
    "Gender",
    "waiting_days",
    "appointment_weekday",
    "appointment_month"
]

no_age_features = [
    "Gender",
    "waiting_days",
    "appointment_weekday",
    "appointment_month"
]

X_original = test_df[original_features].copy()
X_no_age = test_df[no_age_features].copy()

print("\nTest records:", len(y_test))
print("Test no-show prevalence:", round(y_test.mean(), 4))

# ==========================================
# 5. GENERATE PREDICTIONS
# ==========================================

print("\nGenerating predictions...")

original_probabilities = original_model.predict_proba(
    X_original
)[:, 1]

no_age_probabilities = no_age_model.predict_proba(
    X_no_age
)[:, 1]

original_predictions = (
    original_probabilities >= ORIGINAL_THRESHOLD
).astype(int)

no_age_predictions = (
    no_age_probabilities >= NO_AGE_THRESHOLD
).astype(int)

# ==========================================
# 6. METRIC CALCULATION
# ==========================================

def calculate_metrics(y, probabilities, predictions):

    return {
        "ROC-AUC": roc_auc_score(y, probabilities),
        "PR-AUC": average_precision_score(y, probabilities),
        "Precision": precision_score(
            y, predictions, zero_division=0
        ),
        "Recall": recall_score(
            y, predictions, zero_division=0
        ),
        "F1": f1_score(
            y, predictions, zero_division=0
        )
    }


original_point = calculate_metrics(
    y_test,
    original_probabilities,
    original_predictions
)

no_age_point = calculate_metrics(
    y_test,
    no_age_probabilities,
    no_age_predictions
)

# ==========================================
# 7. PAIRED BOOTSTRAP
# ==========================================

print("\nRunning paired bootstrap...")

rng = np.random.default_rng(RANDOM_STATE)

metric_names = [
    "ROC-AUC",
    "PR-AUC",
    "Precision",
    "Recall",
    "F1"
]

differences = {
    metric: [] for metric in metric_names
}

n = len(y_test)
valid_iterations = 0
attempts = 0

while valid_iterations < N_BOOTSTRAPS:

    attempts += 1

    if attempts > N_BOOTSTRAPS * 2:
        raise RuntimeError(
            "Unable to generate enough valid bootstrap samples."
        )

    # SAME sampled indices for both models
    indices = rng.integers(0, n, size=n)

    y_sample = y_test[indices]

    # ROC-AUC requires both classes
    if len(np.unique(y_sample)) < 2:
        continue

    original_sample = calculate_metrics(
        y_sample,
        original_probabilities[indices],
        original_predictions[indices]
    )

    no_age_sample = calculate_metrics(
        y_sample,
        no_age_probabilities[indices],
        no_age_predictions[indices]
    )

    for metric in metric_names:
        differences[metric].append(
            original_sample[metric] - no_age_sample[metric]
        )

    valid_iterations += 1

    if valid_iterations % 200 == 0:
        print(
            f"Completed {valid_iterations}/{N_BOOTSTRAPS}"
        )

# ==========================================
# 8. REPORT RESULTS
# ==========================================

print("\n==========================================")
print("PAIRED BOOTSTRAP RESULTS")
print("Difference = Original model - No-age model")
print("==========================================")

results = []

for metric in metric_names:

    values = np.array(differences[metric])

    point_difference = (
        original_point[metric] - no_age_point[metric]
    )

    lower = np.percentile(values, 2.5)
    upper = np.percentile(values, 97.5)

    results.append({
        "Metric": metric,
        "Original": original_point[metric],
        "No_Age": no_age_point[metric],
        "Difference": point_difference,
        "CI_Lower": lower,
        "CI_Upper": upper
    })

    print(f"\n{metric}")
    print(f"Original: {original_point[metric]:.4f}")
    print(f"No-age:   {no_age_point[metric]:.4f}")
    print(f"Difference: {point_difference:+.4f}")
    print(f"95% CI: ({lower:.4f}, {upper:.4f})")

# ==========================================
# 9. SAVE RESULTS
# ==========================================

results_df = pd.DataFrame(results)

results_df.to_csv(OUTPUT_PATH, index=False)

print("\n==========================================")
print("PAIRED BOOTSTRAP COMPLETED")
print("==========================================")

print("Valid bootstrap samples:", valid_iterations)
print("Results saved to:", OUTPUT_PATH)

print("\nInterpretation:")
print("Positive difference = Original model performs better.")
print("Negative difference = No-age model performs better.")
print("If the 95% CI excludes zero, the paired")
print("bootstrap indicates a difference at this level.")
