
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# ==========================================
# 1. LOAD CLEANED DATA
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

df = pd.read_csv(BASE_DIR / "appointments_cleaned.csv")

sns.set_theme(style="whitegrid")

# Convert target labels into readable categories
df["Attendance"] = df["No-show"].map({
    "No": "Attended",
    "Yes": "Missed"
})

# ==========================================
# 2. TARGET DISTRIBUTION
# ==========================================

plt.figure(figsize=(7, 5))

sns.countplot(
    data=df,
    x="Attendance",
    hue="Attendance",
    order=["Attended", "Missed"],
    palette="Set2",
    legend=False
)

plt.title("Appointment Attendance Distribution")
plt.xlabel("Appointment Outcome")
plt.ylabel("Number of Appointments")
plt.tight_layout()
plt.savefig(BASE_DIR / "01_attendance_distribution.png")
plt.show()

# ==========================================
# 3. WAITING DAYS VS NO-SHOW
# ==========================================

plt.figure(figsize=(9, 5))

sns.boxplot(
    data=df,
    x="Attendance",
    y="waiting_days",
    hue="Attendance",
    order=["Attended", "Missed"],
    palette="Set2",
    legend=False
)

plt.title("Waiting Days vs Appointment Outcome")
plt.xlabel("Appointment Outcome")
plt.ylabel("Waiting Days")
plt.tight_layout()
plt.savefig(BASE_DIR / "02_waiting_days.png")
plt.show()

# ==========================================
# 4. AGE VS NO-SHOW
# ==========================================

plt.figure(figsize=(9, 5))

sns.histplot(
    data=df,
    x="Age",
    hue="Attendance",
    bins=30,
    multiple="dodge"
)

plt.title("Age Distribution by Appointment Outcome")
plt.xlabel("Patient Age")
plt.ylabel("Number of Appointments")
plt.tight_layout()
plt.savefig(BASE_DIR / "03_age_distribution.png")
plt.show()

# ==========================================
# 5. SMS VS NO-SHOW
# ==========================================

sms_analysis = pd.crosstab(
    df["SMS_received"],
    df["Attendance"],
    normalize="index"
) * 100

print("\n===== SMS ATTENDANCE PERCENTAGES =====")
print(sms_analysis)

sms_analysis.plot(
    kind="bar",
    figsize=(8, 5),
    color=["#4CAF50", "#FF7043"]
)

plt.title("Attendance Percentage by SMS Receipt")
plt.xlabel("SMS Received (0 = No, 1 = Yes)")
plt.ylabel("Percentage")
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig(BASE_DIR / "04_sms_analysis.png")
plt.show()

# ==========================================
# 6. WEEKDAY VS NO-SHOW
# ==========================================

weekday_names = {
    0: "Monday",
    1: "Tuesday",
    2: "Wednesday",
    3: "Thursday",
    4: "Friday",
    5: "Saturday",
    6: "Sunday"
}

weekday_analysis = pd.crosstab(
    df["appointment_weekday"],
    df["Attendance"],
    normalize="index"
) * 100

weekday_analysis.index = weekday_analysis.index.map(
    weekday_names
)

print("\n===== WEEKDAY ATTENDANCE PERCENTAGES =====")
print(weekday_analysis)

weekday_analysis.plot(
    kind="bar",
    figsize=(10, 5)
)

plt.title("Appointment Outcomes by Weekday")
plt.xlabel("Weekday")
plt.ylabel("Percentage")
plt.xticks(rotation=30)
plt.tight_layout()
plt.savefig(BASE_DIR / "05_weekday_analysis.png")
plt.show()

# ==========================================
# 7. CORRELATION ANALYSIS
# ==========================================

numeric_df = df[
    [
        "Age",
        "waiting_days",
        "appointment_weekday",
        "appointment_month",
        "SMS_received"
    ]
].copy()

numeric_df["No-show-target"] = (
    df["No-show"].map({"No": 0, "Yes": 1})
)

plt.figure(figsize=(9, 6))

sns.heatmap(
    numeric_df.corr(),
    annot=True,
    cmap="coolwarm",
    fmt=".2f"
)

plt.title("Feature Correlation Heatmap")
plt.tight_layout()
plt.savefig(BASE_DIR / "06_correlation_heatmap.png")
plt.show()

print("\nEDA COMPLETED SUCCESSFULLY")
