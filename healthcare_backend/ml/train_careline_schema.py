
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
    precision_recall_curve,
    precision_score,
    recall_score,
    f1_score,
)
from sklearn.pipeline import Pipeline

# ==========================================
# 1. PATH CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data" / "appointments_cleaned.csv"
ORIGINAL_DATA_PATH = BASE_DIR / "data" / "appointments_delayed.csv"

MODEL_DIR = BASE_DIR / "ml" / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "careline_schema_model.joblib"
THRESHOLD_PATH = MODEL_DIR / "careline_schema_threshold.json"

# ==========================================
# 2. LOAD DATA
# ==========================================

print("Loading Careline-compatible training dataset...")

df = pd.read_csv(DATA_PATH)
original = pd.read_csv(ORIGINAL_DATA_PATH)

# ==========================================
# 3. FEATURES AND TARGET
# ==========================================

FEATURES = [
    "Age",
    "waiting_days",
    "appointment_weekday",
    "appointment_month",
]

TARGET = "No-show"

X = df[FEATURES].copy()

y = df[TARGET].map({
    "No": 0,
    "Yes": 1,
})

if y.isna().any():
    raise ValueError("Unexpected or missing target labels.")

print("Dataset shape:", df.shape)
print("\nTarget distribution:")
print(y.value_counts())

# ==========================================
# 4. RECREATE CHRONOLOGICAL SPLIT
# ==========================================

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

sorted_dates = (
    original.loc[order, "AppointmentDay"]
    .reset_index(drop=True)
)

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
print("Training:", len(X_train))
print("Validation:", len(X_val))
print("Testing:", len(X_test))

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

numeric_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
])

preprocessor = ColumnTransformer([
    ("numeric", numeric_pipeline, FEATURES),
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
    n_jobs=-1,
)

model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", classifier),
])

# ==========================================
# 7. TRAIN
# ==========================================

print("\nTraining Careline schema-compatible model...")

model.fit(X_train, y_train)

print("Training completed.")

# ==========================================
# 8. CALIBRATE USING VALIDATION DATA
# ==========================================

print("\nCalibrating using validation data...")

calibrated_model = CalibratedClassifierCV(
    estimator=FrozenEstimator(model),
    method="sigmoid",
)

calibrated_model.fit(X_val, y_val)

print("Calibration completed.")

# ==========================================
# 9. SELECT THRESHOLD ON VALIDATION DATA
# ==========================================

val_probabilities = calibrated_model.predict_proba(X_val)[:, 1]

precisions, recalls, thresholds = precision_recall_curve(
    y_val,
    val_probabilities,
)

eligible_indices = [
    i for i, recall in enumerate(recalls[:-1])
    if recall >= 0.70
]

if not eligible_indices:
    raise ValueError(
        "The model did not achieve the required validation recall."
    )

best_index = max(
    eligible_indices,
    key=lambda i: precisions[i],
)

best_threshold = float(thresholds[best_index])

val_predictions = (
    val_probabilities >= best_threshold
).astype(int)

print("\n===== VALIDATION RESULTS =====")
print("Selected threshold:", best_threshold)

print(
    "Validation precision:",
    precision_score(y_val, val_predictions, zero_division=0),
)

print(
    "Validation recall:",
    recall_score(y_val, val_predictions, zero_division=0),
)

print(
    "Validation F1:",
    f1_score(y_val, val_predictions, zero_division=0),
)

# ==========================================
# 10. FINAL TEST EVALUATION
# ==========================================

print("\n===== FINAL TEST EVALUATION =====")

test_probabilities = calibrated_model.predict_proba(X_test)[:, 1]

test_predictions = (
    test_probabilities >= best_threshold
).astype(int)

roc_auc = roc_auc_score(y_test, test_probabilities)
pr_auc = average_precision_score(y_test, test_probabilities)

precision = precision_score(
    y_test, test_predictions, zero_division=0
)

recall = recall_score(
    y_test, test_predictions, zero_division=0
)

f1 = f1_score(
    y_test, test_predictions, zero_division=0
)

print("ROC-AUC:", round(float(roc_auc), 4))
print("PR-AUC:", round(float(pr_auc), 4))
print("Precision:", round(float(precision), 4))
print("Recall:", round(float(recall), 4))
print("F1:", round(float(f1), 4))

print("\nConfusion matrix:")
print(confusion_matrix(y_test, test_predictions))

print("\nClassification report:")
print(
    classification_report(
        y_test,
        test_predictions,
        target_names=["Attended", "No-show"],
        zero_division=0,
    )
)

# ==========================================
# 11. SAVE MODEL AND THRESHOLD
# ==========================================

joblib.dump(calibrated_model, MODEL_PATH)

threshold_data = {
    "model_name": "Careline Schema-Compatible No-Show Model",
    "model_version": "1.0",
    "threshold": best_threshold,
    "features": FEATURES,
    "target": TARGET,
    "selection_method": (
        "Maximum validation precision subject to recall >= 0.70"
    ),
    "validation_precision": float(
        precision_score(y_val, val_predictions, zero_division=0)
    ),
    "validation_recall": float(
        recall_score(y_val, val_predictions, zero_division=0)
    ),
    "test_roc_auc": float(roc_auc),
    "test_pr_auc": float(pr_auc),
    "test_precision": float(precision),
    "test_recall": float(recall),
    "test_f1": float(f1),
    "training_dataset": "Medical Appointment No Shows",
    "training_dataset_records": int(len(df)),
    "test_records": int(len(X_test)),
    "note": (
        "Research candidate. Requires local Careline validation "
        "before operational use."
    ),
}

with THRESHOLD_PATH.open("w", encoding="utf-8") as file:
    json.dump(threshold_data, file, indent=4)

print("\n==========================================")
print("CARELINE MODEL TRAINING COMPLETED")
print("==========================================")

print("Model saved:", MODEL_PATH)
print("Threshold saved:", THRESHOLD_PATH)
