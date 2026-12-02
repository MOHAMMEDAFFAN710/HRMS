
import pandas as pd
from pathlib import Path

# ==========================================
# 1. FILE PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = BASE_DIR / "appointments_delayed.csv"
OUTPUT_FILE = BASE_DIR / "appointments_cleaned.csv"

# ==========================================
# 2. LOAD DATASET
# ==========================================

print("Loading appointment dataset...")

df = pd.read_csv(INPUT_FILE)

original_count = len(df)

print(f"Original records: {original_count}")

# ==========================================
# 3. CONVERT DATE COLUMNS
# ==========================================

df["ScheduledDay"] = pd.to_datetime(
    df["ScheduledDay"],
    utc=True,
    errors="coerce"
)

df["AppointmentDay"] = pd.to_datetime(
    df["AppointmentDay"],
    utc=True,
    errors="coerce"
)

# ==========================================
# 4. REMOVE INVALID DATES
# ==========================================

invalid_dates = (
    df["ScheduledDay"].isna()
    | df["AppointmentDay"].isna()
)

print("Invalid date records:", invalid_dates.sum())

df = df.loc[~invalid_dates].copy()

# ==========================================
# 5. CALCULATE WAITING DAYS
# ==========================================

df["waiting_days"] = (
    df["AppointmentDay"].dt.normalize()
    - df["ScheduledDay"].dt.normalize()
).dt.days

# Remove appointments dated before scheduling
negative_waiting = df["waiting_days"] < 0

print(
    "Negative waiting-time records removed:",
    negative_waiting.sum()
)

df = df.loc[~negative_waiting].copy()

# ==========================================
# 6. CLEAN AGE
# ==========================================

invalid_age = df["Age"] < 0

print("Invalid age records removed:", invalid_age.sum())

df = df.loc[~invalid_age].copy()

# Keep unusual but potentially valid ages.
# We are not deleting ages above 100.

# ==========================================
# 7. FEATURE ENGINEERING
# ==========================================

df["appointment_weekday"] = (
    df["AppointmentDay"].dt.day_of_week
)

df["appointment_month"] = (
    df["AppointmentDay"].dt.month
)

# ==========================================
# 8. SELECT MODEL FEATURES
# ==========================================

selected_columns = [
    "Age",
    "Gender",
    "waiting_days",
    "appointment_weekday",
    "appointment_month",
    "SMS_received",
    "No-show"
]

cleaned_df = df[selected_columns].copy()

# ==========================================
# 9. VALIDATE TARGET
# ==========================================

print("\nTarget values:")
print(cleaned_df["No-show"].value_counts(dropna=False))

# ==========================================
# 10. SAVE CLEANED DATASET
# ==========================================

cleaned_df.to_csv(OUTPUT_FILE, index=False)

print("\n===================================")
print("DATA CLEANING COMPLETED")
print("===================================")

print("Original records:", original_count)
print("Cleaned records:", len(cleaned_df))
print("Records removed:", original_count - len(cleaned_df))
print("Missing values:", cleaned_df.isnull().sum().sum())

print("\nFinal columns:")
print(cleaned_df.columns.tolist())

print("\nCleaned dataset saved to:")
print(OUTPUT_FILE)
