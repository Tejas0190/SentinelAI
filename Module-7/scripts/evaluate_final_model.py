
import pandas as pd
import joblib

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

# Load final model bundle
bundle = joblib.load(
    MODEL_DIR / "final_threat_detection_model.pkl"
)

model = bundle["model"]
feature_columns = bundle["feature_columns"]
threshold = bundle["threshold"]

# Load official testing dataset
test = pd.read_csv(
    DATASET_DIR / "UNSW_NB15_testing-set.csv"
)

X_test = test.drop(
    columns=["id", "attack_cat", "label"]
)

y_test = test["label"]

# Apply the same encoding
X_test = pd.get_dummies(
    X_test,
    columns=["proto", "service", "state"],
    dtype=int
)

# Align testing features with training features
X_test = X_test.reindex(
    columns=feature_columns,
    fill_value=0
)

# Generate attack probabilities
probabilities = model.predict_proba(X_test)[:, 1]

# Apply selected threshold
predictions = (probabilities >= threshold).astype(int)

# Calculate metrics
accuracy = accuracy_score(y_test, predictions)

report = classification_report(
    y_test,
    predictions,
    labels=[0, 1],
    target_names=["Normal", "Attack"],
    zero_division=0
)

matrix = confusion_matrix(
    y_test,
    predictions,
    labels=[0, 1]
)

tn, fp, fn, tp = matrix.ravel()

fpr = fp / (fp + tn)
fnr = fn / (fn + tp)

print("=" * 65)
print("FINAL THREAT DETECTION MODEL - TEST RESULTS")
print("=" * 65)

print("Detection threshold:", threshold)
print("Testing records:", len(X_test))
print("Features:", X_test.shape[1])

print("\nAccuracy:", round(accuracy * 100, 2), "%")
print("False Positive Rate:", round(fpr * 100, 2), "%")
print("False Negative Rate:", round(fnr * 100, 2), "%")

print("\nClassification Report:")
print(report)

print("Confusion Matrix:")
print(matrix)

# Save evaluation report
with open(
    REPORT_DIR / "final_model_evaluation.txt",
    "w"
) as file:

    file.write("FINAL THREAT DETECTION MODEL EVALUATION\n\n")
    file.write(f"Threshold: {threshold}\n")
    file.write(f"Accuracy: {accuracy * 100:.2f}%\n")
    file.write(f"False Positive Rate: {fpr * 100:.2f}%\n")
    file.write(f"False Negative Rate: {fnr * 100:.2f}%\n\n")
    file.write(report)
    file.write("\nConfusion Matrix:\n")
    file.write(str(matrix))

print("\nEvaluation saved to reports/final_model_evaluation.txt")
