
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

MODEL_PATH = MODEL_DIR / "careline_no_age_v2_model.joblib"
THRESHOLD_PATH = MODEL_DIR / "careline_no_age_v2_threshold.json"


# ==========================================
# 2. EXPERIMENT CONFIGURATION
# ==========================================

FEATURES = [
    "waiting_days",
    "appointment_weekday",
    "appointment_month",
]

TARGET = "No-show"
TARGET_RECALL = 0.70

# Chronological proportions
TRAIN_END = 0.60
CALIBRATION_END = 0.75
THRESHOLD_END = 0.85


# ==========================================
# 3. LOAD AND ALIGN DATA
# ==========================================

print("Loading Careline training dataset...")

df = pd.read_csv(DATA_PATH)
original = pd.read_csv(ORIGINAL_DATA_PATH)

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

df = df.iloc[order].reset_index(drop=True)
original = original.iloc[order].reset_index(drop=True)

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
# 4. FOUR-WAY CHRONOLOGICAL SPLIT
# ==========================================

unique_dates = (
    original["AppointmentDay"]
    .drop_duplicates()
    .sort_values()
    .reset_index(drop=True)
)

date_count = len(unique_dates)

train_end = int(date_count * TRAIN_END)
calibration_end = int(date_count * CALIBRATION_END)
threshold_end = int(date_count * THRESHOLD_END)

if min(
    train_end,
    calibration_end - train_end,
    threshold_end - calibration_end,
    date_count - threshold_end,
) <= 0:
    raise ValueError(
        "Not enough distinct appointment dates for this split."
    )

train_cutoff = unique_dates.iloc[train_end - 1]
calibration_cutoff = unique_dates.iloc[calibration_end - 1]
threshold_cutoff = unique_dates.iloc[threshold_end - 1]

sorted_dates = original["AppointmentDay"]

train_mask = sorted_dates <= train_cutoff

calibration_mask = (
    (sorted_dates > train_cutoff)
    & (sorted_dates <= calibration_cutoff)
)

threshold_mask = (
    (sorted_dates > calibration_cutoff)
    & (sorted_dates <= threshold_cutoff)
)

test_mask = sorted_dates > threshold_cutoff


def select_rows(data, mask):
    return data.loc[mask].reset_index(drop=True)


X_train = select_rows(X, train_mask)
y_train = select_rows(y, train_mask)

X_cal = select_rows(X, calibration_mask)
y_cal = select_rows(y, calibration_mask)

X_threshold = select_rows(X, threshold_mask)
y_threshold = select_rows(y, threshold_mask)

X_test = select_rows(X, test_mask)
y_test = select_rows(y, test_mask)


def print_partition(name, mask):
    dates = sorted_dates.loc[mask]

    print(f"\n{name}")
    print("Records:", len(dates))
    print("Distinct dates:", dates.nunique())
    print("Date range:", dates.min(), "to", dates.max())


print("\n===== FOUR-WAY CHRONOLOGICAL SPLIT =====")

print_partition("TRAINING", train_mask)
print_partition("CALIBRATION", calibration_mask)
print_partition("THRESHOLD SELECTION", threshold_mask)
print_partition("FINAL TEST", test_mask)

for name, labels in [
    ("Training", y_train),
    ("Calibration", y_cal),
    ("Threshold selection", y_threshold),
    ("Test", y_test),
]:
    if labels.nunique() < 2:
        raise ValueError(
            f"{name} partition does not contain both target classes."
        )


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

print("\nTraining age-based Careline model...")

model.fit(X_train, y_train)

print("Training completed.")


# ==========================================
# 8. CALIBRATION — CALIBRATION DATA ONLY
# ==========================================

print("\nCalibrating using calibration partition...")

calibrated_model = CalibratedClassifierCV(
    estimator=FrozenEstimator(model),
    method="sigmoid",
)

calibrated_model.fit(X_cal, y_cal)

print("Calibration completed.")


# ==========================================
# 9. THRESHOLD SELECTION — SEPARATE DATA
# ==========================================

print("\nSelecting threshold using separate partition...")

threshold_probabilities = (
    calibrated_model.predict_proba(X_threshold)[:, 1]
)

precisions, recalls, thresholds = precision_recall_curve(
    y_threshold,
    threshold_probabilities,
)

eligible_indices = [
    i
    for i, recall in enumerate(recalls[:-1])
    if recall >= TARGET_RECALL
]

if not eligible_indices:
    raise ValueError(
        "Target recall could not be achieved on threshold data."
    )

best_index = max(
    eligible_indices,
    key=lambda i: precisions[i],
)

best_threshold = float(thresholds[best_index])

threshold_predictions = (
    threshold_probabilities >= best_threshold
).astype(int)

threshold_precision = precision_score(
    y_threshold,
    threshold_predictions,
    zero_division=0,
)

threshold_recall = recall_score(
    y_threshold,
    threshold_predictions,
    zero_division=0,
)

threshold_f1 = f1_score(
    y_threshold,
    threshold_predictions,
    zero_division=0,
)

print("\n===== THRESHOLD SELECTION RESULTS =====")
print("Selected threshold:", best_threshold)
print("Precision:", threshold_precision)
print("Recall:", threshold_recall)
print("F1:", threshold_f1)


# ==========================================
# 10. FINAL TEST — EVALUATE ONCE
# ==========================================

print("\n===== FINAL TEST EVALUATION =====")

test_probabilities = (
    calibrated_model.predict_proba(X_test)[:, 1]
)

test_predictions = (
    test_probabilities >= best_threshold
).astype(int)

roc_auc = roc_auc_score(y_test, test_probabilities)
pr_auc = average_precision_score(y_test, test_probabilities)

precision = precision_score(
    y_test,
    test_predictions,
    zero_division=0,
)

recall = recall_score(
    y_test,
    test_predictions,
    zero_division=0,
)

f1 = f1_score(
    y_test,
    test_predictions,
    zero_division=0,
)

print("ROC-AUC:", round(roc_auc, 4))
print("PR-AUC:", round(pr_auc, 4))
print("Precision:", round(precision, 4))
print("Recall:", round(recall, 4))
print("F1:", round(f1, 4))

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
# 11. SAVE MODEL AND EXPERIMENT METADATA
# ==========================================

joblib.dump(calibrated_model, MODEL_PATH)

metadata = {
    "model_name": "Careline No-Age Model V2",
    "model_version": "2.0",
    "features": FEATURES,
    "target": TARGET,
    "threshold": best_threshold,
    "target_recall": TARGET_RECALL,
    "split": {
        "training": TRAIN_END,
        "calibration": CALIBRATION_END - TRAIN_END,
        "threshold_selection": THRESHOLD_END - CALIBRATION_END,
        "test": 1.0 - THRESHOLD_END,
    },
    "date_boundaries": {
        "training_end": str(train_cutoff),
        "calibration_end": str(calibration_cutoff),
        "threshold_selection_end": str(threshold_cutoff),
    },
    "record_counts": {
        "training": len(X_train),
        "calibration": len(X_cal),
        "threshold_selection": len(X_threshold),
        "test": len(X_test),
    },
    "calibration_method": "sigmoid",
    "threshold_selection_method": (
        "Maximum precision subject to recall >= 0.70 "
        "on separate threshold-selection data"
    ),
    "threshold_metrics": {
        "precision": float(threshold_precision),
        "recall": float(threshold_recall),
        "f1": float(threshold_f1),
    },
    "test_metrics": {
        "roc_auc": float(roc_auc),
        "pr_auc": float(pr_auc),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
    },
    "training_dataset": "Medical Appointment No Shows",
    "training_dataset_records": len(df),
    "note": (
        "Research candidate. Dataset is historical Brazilian data. "
        "Requires independent local validation before operational use."
    ),
}

with THRESHOLD_PATH.open("w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=4)


print("\n==========================================")
print("CARELINE AGE-BASED V2 TRAINING COMPLETED")
print("==========================================")

print("Model saved:", MODEL_PATH)
print("Metadata saved:", THRESHOLD_PATH)
