
import pandas as pd
import joblib

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"

# Load model and preprocessing pipeline
model = joblib.load(
    MODEL_DIR / "isolation_forest_model.pkl"
)

preprocessor = joblib.load(
    MODEL_DIR / "anomaly_preprocessor.pkl"
)

# Load normal training records
X_train = pd.read_csv(
    DATASET_DIR / "normal_training_data.csv"
)

X_processed = preprocessor.transform(X_train)

# Generate predictions and scores
predictions = model.predict(X_processed)
scores = model.decision_function(X_processed)

# Summarize results
results = pd.DataFrame({
    "prediction": predictions,
    "anomaly_score": scores
})

print("NORMAL TRAINING DATA ANALYSIS")
print("\nPrediction distribution:")
print(results["prediction"].value_counts())

print("\nAnomaly score statistics:")
print(results["anomaly_score"].describe())

print("\nSample predictions:")
print(results.head(10).to_string(index=False))

print("\nInterpretation:")
print("1 = Normal")
print("-1 = Anomaly")
print("Lower decision scores indicate more anomalous records.")
