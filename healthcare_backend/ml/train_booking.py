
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
    classification_report,
    confusion_matrix,
    roc_auc_score,
    average_precision_score,
    precision_recall_curve
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


# ==========================================
# 1. PATH CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "appointments_cleaned.csv"
ORIGINAL_DATA_PATH = BASE_DIR / "data" / "appointments_delayed.csv"

MODEL_DIR = BASE_DIR / "ml" / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "careline_booking_model.joblib"
THRESHOLD_PATH = MODEL_DIR / "careline_booking_threshold.json"


# ==========================================
# 2. LOAD DATA
# ==========================================

print("Loading Careline appointment dataset...")

df = pd.read_csv(DATA_PATH)
original = pd.read_csv(ORIGINAL_DATA_PATH)

print("Dataset shape:", df.shape)


# ==========================================
# 3. DEFINE FEATURES AND TARGET
# ==========================================

FEATURES = [
    "Age",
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
    raise ValueError("Unexpected or missing target labels.")

print("\nTarget distribution:")
print(y.value_counts())


# ==========================================
# 4. CHRONOLOGICAL DATA SPLIT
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

X = X.iloc[order].reset_index(drop=True)
y = y.iloc[order].reset_index(drop=True)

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

sorted_dates = original.loc[
    order, "AppointmentDay"
].reset_index(drop=True)

train_mask = sorted_dates <= train_cutoff

validation_mask = (
    (sorted_dates > train_cutoff)
    & (sorted_dates <= validation_cutoff)
)

test_mask = sorted_dates > validation_cutoff

X_train = X.loc[train_mask].reset_index(drop=True)
y_train = y.loc[train_mask].reset_index(drop=True)

X_val = X.loc[validation_mask].reset_index(drop=True)
y_val = y.loc[validation_mask].reset_index(drop=True)

X_test = X.loc[test_mask].reset_index(drop=True)
y_test = y.loc[test_mask].reset_index(drop=True)

print("\n===== CHRONOLOGICAL DATA SPLIT =====")

print("Training records:", len(X_train))
print("Validation records:", len(X_val))
print("Testing records:", len(X_test))

print("\nTraining dates:")
print(sorted_dates[train_mask].min(), "to",
      sorted_dates[train_mask].max())

print("\nValidation dates:")
print(sorted_dates[validation_mask].min(), "to",
      sorted_dates[validation_mask].max())

print("\nTesting dates:")
print(sorted_dates[test_mask].min(), "to",
      sorted_dates[test_mask].max())


# ==========================================
# 5. PREPROCESSING
# ==========================================

numeric_features = [
    "Age",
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
# 6. RANDOM FOREST MODEL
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
# 7. TRAIN MODEL
# ==========================================

print("\nTraining Careline booking model...")

model.fit(X_train, y_train)

print("Training completed!")


# ==========================================
# 8. CALIBRATE USING VALIDATION DATA
# ==========================================

print("\nCalibrating model using validation data...")

calibrated_model = CalibratedClassifierCV(
    estimator=FrozenEstimator(model),
    method="sigmoid"
)

calibrated_model.fit(X_val, y_val)

print("Calibration completed!")


# ==========================================
# 9. VALIDATION EVALUATION
# ==========================================

val_probabilities = calibrated_model.predict_proba(X_val)[:, 1]

print("\n===== CALIBRATED VALIDATION RESULTS =====")

print("ROC-AUC:", roc_auc_score(y_val, val_probabilities))
print("PR-AUC:", average_precision_score(y_val, val_probabilities))


# ==========================================
# 10. SELECT THRESHOLD USING VALIDATION DATA
# ==========================================

precisions, recalls, thresholds = precision_recall_curve(
    y_val,
    val_probabilities
)

eligible = recalls[:-1] >= 0.70

if not eligible.any():
    raise ValueError(
        "No threshold achieves the required validation recall."
    )

eligible_indices = [
    i for i, valid_threshold in enumerate(eligible)
    if valid_threshold
]

best_index = max(
    eligible_indices,
    key=lambda i: precisions[i]
)

best_threshold = float(thresholds[best_index])

print("\n===== CALIBRATED THRESHOLD =====")

print("Threshold:", best_threshold)
print("Validation precision:", precisions[best_index])
print("Validation recall:", recalls[best_index])


# ==========================================
# 11. VALIDATION CLASSIFICATION
# ==========================================

val_predictions = (
    val_probabilities >= best_threshold
).astype(int)

print("\nValidation classification report:")

print(
    classification_report(
        y_val,
        val_predictions,
        zero_division=0
    )
)

print("Validation confusion matrix:")
print(confusion_matrix(y_val, val_predictions))


# ==========================================
# 12. FINAL TEST EVALUATION
# ==========================================

test_probabilities = calibrated_model.predict_proba(X_test)[:, 1]

test_predictions = (
    test_probabilities >= best_threshold
).astype(int)

print("\n===== CALIBRATED TEST RESULTS =====")

print("Threshold:", best_threshold)

print("ROC-AUC:", roc_auc_score(y_test, test_probabilities))

print(
    "PR-AUC:",
    average_precision_score(y_test, test_probabilities)
)

print("\nTest classification report:")

print(
    classification_report(
        y_test,
        test_predictions,
        zero_division=0
    )
)

print("Test confusion matrix:")
print(confusion_matrix(y_test, test_predictions))


# ==========================================
# 13. SAVE CALIBRATED MODEL
# ==========================================

joblib.dump(calibrated_model, MODEL_PATH)

with open(THRESHOLD_PATH, "w") as file:
    json.dump(
        {
            "threshold": best_threshold,
            "calibration": "sigmoid",
            "target_validation_recall": 0.70
        },
        file,
        indent=4
    )

print("\n===================================")
print("CALIBRATED CARELINE MODEL SAVED")
print("===================================")

print("Model:", MODEL_PATH)
print("Threshold:", THRESHOLD_PATH)
