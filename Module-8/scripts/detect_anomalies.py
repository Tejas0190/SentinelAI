
import pandas as pd
import joblib

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

# Load trained components
model = joblib.load(
    MODEL_DIR / "isolation_forest_model.pkl"
)

preprocessor = joblib.load(
    MODEL_DIR / "anomaly_preprocessor.pkl"
)

# Load testing features
X_test = pd.read_csv(
    DATASET_DIR / "testing_features.csv"
)

print("Loading testing traffic...")
print("Records:", len(X_test))

# Transform testing features
X_test_processed = preprocessor.transform(X_test)

# Generate anomaly predictions
predictions = model.predict(X_test_processed)
scores = model.decision_function(X_test_processed)

# Convert predictions into readable labels
results = pd.DataFrame({
    "prediction": predictions,
    "anomaly_score": scores
})

results["detection"] = results["prediction"].map({
    1: "NORMAL",
    -1: "ANOMALY"
})

# Save detection results
output_file = REPORT_DIR / "anomaly_detection_results.csv"

results.to_csv(output_file, index=False)

print("\nDetection completed.")
print("\nDetection distribution:")
print(results["detection"].value_counts())

print("\nAnomaly score statistics:")
print(results["anomaly_score"].describe())

print("\nSample anomalies:")
print(
    results[results["prediction"] == -1]
    .head(10)
    .to_string(index=False)
)

print("\nResults saved to:", output_file)
