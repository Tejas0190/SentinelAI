
from pathlib import Path

import joblib
import pandas as pd
import numpy as np


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

MODULE_7 = Path(__file__).resolve().parents[2] / "Module-7"
MODULE_9 = Path(__file__).resolve().parents[2] / "Module-9"

MODEL_PATH = MODULE_7 / "models" / "final_threat_detection_model.pkl"
X_PATH = MODULE_7 / "dataset" / "X_test.csv"
Y_PATH = MODULE_7 / "dataset" / "y_test.csv"

REPORT_DIR = MODULE_9 / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD MODEL AND DATA
# --------------------------------------------------

print("\n[1/5] Loading model and datasets...")

bundle = joblib.load(MODEL_PATH)

model = bundle["model"]
features = bundle["feature_columns"]
threshold = float(bundle["threshold"])

X = pd.read_csv(X_PATH)[features]
y = pd.read_csv(Y_PATH).iloc[:, 0].astype(int)

if len(X) != len(y):
    raise ValueError("Feature and label row counts do not match.")

print("Records:", len(X))
print("Features:", len(features))
print("Threshold:", threshold)


# --------------------------------------------------
# GENERATE PREDICTIONS
# --------------------------------------------------

print("\n[2/5] Generating predictions...")

probabilities = model.predict_proba(X)[:, 1]
predictions = (probabilities >= threshold).astype(int)

results = pd.DataFrame({
    "record_index": np.arange(len(X)),
    "actual_label": y.values,
    "predicted_label": predictions,
    "attack_probability": probabilities,
    "threshold": threshold
})

conditions = [
    (results["actual_label"] == 1) & (results["predicted_label"] == 1),
    (results["actual_label"] == 0) & (results["predicted_label"] == 0),
    (results["actual_label"] == 0) & (results["predicted_label"] == 1),
    (results["actual_label"] == 1) & (results["predicted_label"] == 0)
]

labels = [
    "TRUE_POSITIVE",
    "TRUE_NEGATIVE",
    "FALSE_POSITIVE",
    "FALSE_NEGATIVE"
]

results["classification"] = np.select(
    conditions,
    labels,
    default="UNKNOWN"
)

# Save all prediction results.
results.to_csv(
    REPORT_DIR / "prediction_classification_results.csv",
    index=False
)


# --------------------------------------------------
# ERROR INVESTIGATION
# --------------------------------------------------

print("\n[3/5] Investigating prediction errors...")

false_positives = results[
    results.classification == "FALSE_POSITIVE"
].copy()

false_negatives = results[
    results.classification == "FALSE_NEGATIVE"
].copy()

false_positives.sort_values(
    "attack_probability",
    ascending=False,
    inplace=True
)

false_negatives.sort_values(
    "attack_probability",
    ascending=True,
    inplace=True
)

false_positives.to_csv(
    REPORT_DIR / "false_positive_records.csv",
    index=False
)

false_negatives.to_csv(
    REPORT_DIR / "false_negative_records.csv",
    index=False
)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\n[4/5] Generating error summary...")

summary = pd.DataFrame({
    "classification": [
        "TRUE_POSITIVE",
        "TRUE_NEGATIVE",
        "FALSE_POSITIVE",
        "FALSE_NEGATIVE"
    ],
    "count": [
        int((results.classification == "TRUE_POSITIVE").sum()),
        int((results.classification == "TRUE_NEGATIVE").sum()),
        len(false_positives),
        len(false_negatives)
    ]
})

summary.to_csv(
    REPORT_DIR / "prediction_error_summary.csv",
    index=False
)

print("\nClassification summary:")
print(summary.to_string(index=False))

print("\nFalse positive rate:",
      round(len(false_positives) / (y == 0).sum() * 100, 2), "%")

print("False negative rate:",
      round(len(false_negatives) / (y == 1).sum() * 100, 2), "%")


# --------------------------------------------------
# FINAL OUTPUT
# --------------------------------------------------

print("\n[5/5] Prediction error analysis completed.")

print("False positive records:", len(false_positives))
print("False negative records:", len(false_negatives))

print("\nGenerated reports:")
print("prediction_classification_results.csv")
print("false_positive_records.csv")
print("false_negative_records.csv")
print("prediction_error_summary.csv")

print("\nModule 9 prediction error investigation successful.")
