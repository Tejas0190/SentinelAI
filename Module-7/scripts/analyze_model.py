
import pandas as pd
import joblib

from pathlib import Path
from sklearn.metrics import confusion_matrix

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

# Load trained model
model = joblib.load(MODEL_DIR / "random_forest_model.pkl")

# Load test features and labels
X_test = pd.read_csv(DATASET_DIR / "X_test.csv")
y_test = pd.read_csv(DATASET_DIR / "y_test.csv").squeeze("columns")

# Load original testing dataset for readable investigation
original_test = pd.read_csv(
    DATASET_DIR / "UNSW_NB15_testing-set.csv"
)

# Generate predictions
predictions = model.predict(X_test)

# Calculate confusion matrix
tn, fp, fn, tp = confusion_matrix(
    y_test, predictions, labels=[0, 1]
).ravel()

false_positive_rate = fp / (fp + tn)
false_negative_rate = fn / (fn + tp)

print("=" * 55)
print("MODEL ERROR ANALYSIS")
print("=" * 55)

print("True Negatives:", tn)
print("False Positives:", fp)
print("False Negatives:", fn)
print("True Positives:", tp)

print("\nFalse Positive Rate:",
      round(false_positive_rate * 100, 2), "%")

print("False Negative Rate:",
      round(false_negative_rate * 100, 2), "%")

# Feature importance
importance = pd.DataFrame({
    "feature": X_test.columns,
    "importance": model.feature_importances_
})

importance = importance.sort_values(
    by="importance",
    ascending=False
)

print("\nTOP 20 IMPORTANT FEATURES")
print(importance.head(20).to_string(index=False))

importance.head(20).to_csv(
    REPORT_DIR / "top_20_feature_importance.csv",
    index=False
)

# Identify incorrect predictions
investigation = original_test.copy()

investigation["predicted_label"] = predictions
investigation["actual_label"] = y_test.values

# False positives: normal traffic classified as attack
false_positives = investigation[
    (investigation["actual_label"] == 0) &
    (investigation["predicted_label"] == 1)
]

# False negatives: attacks classified as normal
false_negatives = investigation[
    (investigation["actual_label"] == 1) &
    (investigation["predicted_label"] == 0)
]

false_positives.to_csv(
    REPORT_DIR / "false_positive_samples.csv",
    index=False
)

false_negatives.to_csv(
    REPORT_DIR / "false_negative_samples.csv",
    index=False
)

print("\nFALSE POSITIVE RECORDS:", len(false_positives))
print("FALSE NEGATIVE RECORDS:", len(false_negatives))

print("\nAnalysis files saved in reports folder.")
