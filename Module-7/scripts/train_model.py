
import pandas as pd
import joblib

from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

# Load processed data
X_train = pd.read_csv(DATASET_DIR / "X_train.csv")
X_test = pd.read_csv(DATASET_DIR / "X_test.csv")

y_train = pd.read_csv(DATASET_DIR / "y_train.csv").squeeze("columns")
y_test = pd.read_csv(DATASET_DIR / "y_test.csv").squeeze("columns")

print("Training model...")
print("Training records:", len(X_train))
print("Testing records:", len(X_test))
print("Features:", X_train.shape[1])

# Initialize Random Forest
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42,
    n_jobs=-1,
    class_weight="balanced"
)

# Train model
model.fit(X_train, y_train)

print("\nModel training completed.")

# Save trained model
model_path = MODEL_DIR / "random_forest_model.pkl"
joblib.dump(model, model_path)

print("Model saved:", model_path)

# Evaluate on official test dataset
predictions = model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)

print("\nModel Accuracy:", round(accuracy * 100, 2), "%")

print("\nClassification Report:")
report = classification_report(
    y_test,
    predictions,
    target_names=["Normal", "Attack"],
    zero_division=0
)

print(report)

print("\nConfusion Matrix:")
matrix = confusion_matrix(y_test, predictions)
print(matrix)

# Save evaluation report
with open(REPORT_DIR / "model_evaluation.txt", "w") as file:
    file.write("RANDOM FOREST MODEL EVALUATION\n\n")
    file.write(f"Accuracy: {accuracy * 100:.2f}%\n\n")
    file.write(report)
    file.write("\nConfusion Matrix:\n")
    file.write(str(matrix))

print("\nEvaluation report saved successfully.")
