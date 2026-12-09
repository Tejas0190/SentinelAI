
import pandas as pd
import joblib

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

# Load detection results and actual labels
results = pd.read_csv(
    REPORT_DIR / "anomaly_detection_results.csv"
)

y_true = pd.read_csv(
    DATASET_DIR / "testing_labels.csv"
)["label"]

# Convert Isolation Forest output:
# 1 = Normal, -1 = Anomaly
# Ground truth: 0 = Normal, 1 = Attack
y_pred = (results["prediction"] == -1).astype(int)

# Calculate metrics
accuracy = accuracy_score(y_true, y_pred)
precision = precision_score(y_true, y_pred)
recall = recall_score(y_true, y_pred)
f1 = f1_score(y_true, y_pred)

tn, fp, fn, tp = confusion_matrix(
    y_true, y_pred, labels=[0, 1]
).ravel()

fpr = fp / (fp + tn)
fnr = fn / (fn + tp)

print("=" * 55)
print("ANOMALY DETECTION MODEL EVALUATION")
print("=" * 55)

print(f"\nAccuracy:           {accuracy:.4f} ({accuracy*100:.2f}%)")
print(f"Attack Precision:   {precision:.4f} ({precision*100:.2f}%)")
print(f"Attack Recall:      {recall:.4f} ({recall*100:.2f}%)")
print(f"F1 Score:           {f1:.4f} ({f1*100:.2f}%)")
print(f"False Positive Rate:{fpr:.4f} ({fpr*100:.2f}%)")
print(f"False Negative Rate:{fnr:.4f} ({fnr*100:.2f}%)")

print("\nCONFUSION MATRIX")
print("TN:", tn)
print("FP:", fp)
print("FN:", fn)
print("TP:", tp)

print("\nCLASSIFICATION REPORT")
print(classification_report(
    y_true,
    y_pred,
    target_names=["Normal", "Attack"],
    zero_division=0
))

# Save evaluation summary
summary = pd.DataFrame([{
    "accuracy": accuracy,
    "precision": precision,
    "recall": recall,
    "f1_score": f1,
    "false_positive_rate": fpr,
    "false_negative_rate": fnr,
    "true_negatives": tn,
    "false_positives": fp,
    "false_negatives": fn,
    "true_positives": tp
}])

summary.to_csv(
    REPORT_DIR / "anomaly_evaluation_summary.csv",
    index=False
)

print("\nEvaluation summary saved successfully.")
