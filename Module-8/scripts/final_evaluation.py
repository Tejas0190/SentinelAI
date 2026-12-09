
import pandas as pd
import numpy as np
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

# Load optimized model and preprocessor
model = joblib.load(
    MODEL_DIR / "optimized_isolation_forest.pkl"
)

preprocessor = joblib.load(
    MODEL_DIR / "optimized_anomaly_preprocessor.pkl"
)

# Load the selected 20% FPR operating threshold
threshold_table = pd.read_csv(
    REPORT_DIR / "operational_threshold_comparison.csv"
)

selected_row = threshold_table.loc[
    np.isclose(threshold_table["target_fpr"], 0.20)
].iloc[0]

threshold = float(selected_row["threshold"])

joblib.dump(
    threshold,
    MODEL_DIR / "operational_threshold.pkl"
)

# Load untouched testing data
X_test = pd.read_csv(
    DATASET_DIR / "testing_features.csv"
)

labels_df = pd.read_csv(
    DATASET_DIR / "testing_labels.csv"
)

if "label" in labels_df.columns:
    y_test = labels_df["label"].astype(int)
else:
    y_test = labels_df.iloc[:, -1].astype(int)

# Transform test features
X_test_processed = preprocessor.transform(X_test)

# Generate anomaly scores
scores = model.decision_function(X_test_processed)

# Lower scores indicate more anomalous records
predictions = (scores < threshold).astype(int)

# Calculate evaluation metrics
tn, fp, fn, tp = confusion_matrix(
    y_test,
    predictions,
    labels=[0, 1]
).ravel()

accuracy = accuracy_score(y_test, predictions)
precision = precision_score(
    y_test, predictions, zero_division=0
)
recall = recall_score(
    y_test, predictions, zero_division=0
)
f1 = f1_score(
    y_test, predictions, zero_division=0
)

fpr = fp / (fp + tn)
fnr = fn / (fn + tp)

# Save individual detection results
results = pd.DataFrame({
    "actual_label": y_test,
    "anomaly_score": scores,
    "threshold": threshold,
    "predicted_label": predictions,
    "detection": np.where(
        predictions == 1, "ANOMALY", "NORMAL"
    )
})

results.to_csv(
    REPORT_DIR / "final_anomaly_test_results.csv",
    index=False
)

# Save evaluation summary
summary = pd.DataFrame([{
    "selected_target_fpr": 0.20,
    "selected_threshold": threshold,
    "accuracy": accuracy,
    "attack_precision": precision,
    "attack_recall": recall,
    "f1_score": f1,
    "false_positive_rate": fpr,
    "false_negative_rate": fnr,
    "true_negatives": tn,
    "false_positives": fp,
    "false_negatives": fn,
    "true_positives": tp
}])

summary.to_csv(
    REPORT_DIR / "final_anomaly_evaluation_summary.csv",
    index=False
)

print("\nFINAL TEST DATASET EVALUATION")
print("--------------------------------")
print(f"Selected threshold: {threshold:.8f}")
print(f"Accuracy: {accuracy:.4f}")
print(f"Attack precision: {precision:.4f}")
print(f"Attack recall: {recall:.4f}")
print(f"F1-score: {f1:.4f}")
print(f"False-positive rate: {fpr:.4f}")
print(f"False-negative rate: {fnr:.4f}")

print("\nCONFUSION MATRIX")
print(confusion_matrix(y_test, predictions, labels=[0, 1]))

print("\nCLASSIFICATION REPORT")
print(classification_report(
    y_test,
    predictions,
    target_names=["Normal", "Attack"],
    zero_division=0
))

print("\nFILES SAVED")
print("final_anomaly_test_results.csv")
print("final_anomaly_evaluation_summary.csv")
print("operational_threshold.pkl")
