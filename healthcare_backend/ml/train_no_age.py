
from pathlib import Path
import json

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.impute import SimpleImputer
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    precision_recall_curve,
    classification_report,
    confusion_matrix,
    f1_score
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


# ==========================================
# 1. PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "appointments_cleaned.csv"
ORIGINAL_PATH = BASE_DIR / "data" / "appointments_delayed.csv"

MODEL_DIR = BASE_DIR / "ml" / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "careline_no_age_model.joblib"
THRESHOLD_PATH = MODEL_DIR / "careline_no_age_threshold.json"


# ==========================================
# 2. LOAD DATA
# ==========================================

print("Loading dataset...")

df = pd.read_csv(DATA_PATH)
original = pd.read_csv(ORIGINAL_PATH)


# ==========================================
# 3. FEATURES
# ==========================================

FEATURES = [
    "Gender",
    "waiting_days",
    "appointment_weekday",
    "appointment_month"
]

TARGET = "No-show"

X = df[FEATURES].copy()

y = df[TARGET].map({
    "No": 0,
    "Yes": 1
})

if y.isna().any():
    raise ValueError("Unexpected target labels.")


# ==========================================
# 4. CHRONOLOGICAL SPLIT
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

X = X.iloc[order].reset_index(drop=True)
y = y.iloc[order].reset_index(drop=True)

unique_dates = (
    original["AppointmentDay"]
    .drop_duplicates()
    .sort_values()
    .reset_index(drop=True)
)

date_count = len(unique_dates)

train_end = int(date_count * 0.70)
validation_end = int(date_count * 0.85)

train_cutoff = unique_dates.iloc[train_end - 1]
validation_cutoff = unique_dates.iloc[validation_end - 1]

sorted_dates = original.loc[
    order, "AppointmentDay"
].reset_index(drop=True)

train_mask = sorted_dates <= train_cutoff

val_mask = (
    (sorted_dates > train_cutoff)
    & (sorted_dates <= validation_cutoff)
)

test_mask = sorted_dates > validation_cutoff

X_train = X.loc[train_mask].reset_index(drop=True)
y_train = y.loc[train_mask].reset_index(drop=True)

X_val = X.loc[val_mask].reset_index(drop=True)
y_val = y.loc[val_mask].reset_index(drop=True)

X_test = X.loc[test_mask].reset_index(drop=True)
y_test = y.loc[test_mask].reset_index(drop=True)

print("\n===== DATA SPLIT =====")
print("Training:", len(X_train))
print("Validation:", len(X_val))
print("Testing:", len(X_test))


# ==========================================
# 5. PREPROCESSING
# ==========================================

numeric_features = [
    "waiting_days",
    "appointment_weekday",
    "appointment_month"
]

categorical_features = ["Gender"]

numeric_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median"))
])

categorical_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", OneHotEncoder(handle_unknown="ignore"))
])

preprocessor = ColumnTransformer([
    ("numeric", numeric_pipeline, numeric_features),
    ("categorical", categorical_pipeline, categorical_features)
])


# ==========================================
# 6. RANDOM FOREST
# ==========================================

classifier = RandomForestClassifier(
    n_estimators=300,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=4,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)

model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", classifier)
])


# ==========================================
# 7. TRAIN
# ==========================================

print("\nTraining model WITHOUT AGE...")

model.fit(X_train, y_train)

print("Training completed!")


# ==========================================
# 8. CALIBRATION
# ==========================================

print("\nCalibrating model...")

calibrated_model = CalibratedClassifierCV(
    estimator=FrozenEstimator(model),
    method="sigmoid"
)

calibrated_model.fit(X_val, y_val)

print("Calibration completed!")


# ==========================================
# 9. THRESHOLD SELECTION
# ==========================================

val_probabilities = calibrated_model.predict_proba(X_val)[:, 1]

precisions, recalls, thresholds = precision_recall_curve(
    y_val,
    val_probabilities
)

eligible = recalls[:-1] >= 0.70

if not eligible.any():
    raise ValueError("Required validation recall was not achieved.")

eligible_indices = [
    i for i, valid_threshold in enumerate(eligible)
    if valid_threshold
]

best_index = max(
    eligible_indices,
    key=lambda i: precisions[i]
)

best_threshold = float(thresholds[best_index])

print("\n===== SELECTED THRESHOLD =====")
print("Threshold:", best_threshold)
print("Validation precision:", precisions[best_index])
print("Validation recall:", recalls[best_index])


# ==========================================
# 10. TEST EVALUATION
# ==========================================

test_probabilities = calibrated_model.predict_proba(X_test)[:, 1]

test_predictions = (
    test_probabilities >= best_threshold
).astype(int)

print("\n===== NO-AGE TEST RESULTS =====")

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
# 11. AGE-GROUP FAIRNESS COMPARISON
# ==========================================

test_original = original.loc[
    order[test_mask.to_numpy()]
].copy().reset_index(drop=True)

age_groups = pd.cut(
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

fairness_data = pd.DataFrame({
    "Age_Group": age_groups,
    "Actual": y_test.to_numpy(),
    "Predicted": test_predictions
})

print("\n===== AGE-GROUP RESULTS WITHOUT AGE FEATURE =====")

for group in fairness_data["Age_Group"].dropna().unique():

    subset = fairness_data[
        fairness_data["Age_Group"] == group
    ]

    tn, fp, fn, tp = confusion_matrix(
        subset["Actual"],
        subset["Predicted"],
        labels=[0, 1]
    ).ravel()

    fpr = fp / (fp + tn) if (fp + tn) else 0
    fnr = fn / (fn + tp) if (fn + tp) else 0

    print(f"\nAge group: {group}")
    print("Records:", len(subset))
    print("No-show rate:", round(subset["Actual"].mean(), 4))
    print("Precision:", round(
        (tp / (tp + fp)) if (tp + fp) else 0, 4
    ))
    print("Recall:", round(
        (tp / (tp + fn)) if (tp + fn) else 0, 4
    ))
    print("False positive rate:", round(fpr, 4))
    print("False negative rate:", round(fnr, 4))


# ==========================================
# 12. SAVE MODEL
# ==========================================

joblib.dump(calibrated_model, MODEL_PATH)

with open(THRESHOLD_PATH, "w") as file:
    json.dump(
        {
            "threshold": best_threshold,
            "calibration": "sigmoid",
            "target_validation_recall": 0.70,
            "features": FEATURES
        },
        file,
        indent=4
    )

print("\n===================================")
print("NO-AGE MODEL SAVED")
print("===================================")
print("Model:", MODEL_PATH)
print("Threshold:", THRESHOLD_PATH)
