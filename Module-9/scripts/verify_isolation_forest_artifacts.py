
from pathlib import Path
import joblib
import pandas as pd

MODULE_8 = Path(__file__).resolve().parents[2] / "Module-8"

MODEL_PATH = MODULE_8 / "models" / "optimized_isolation_forest.pkl"
PREPROCESSOR_PATH = MODULE_8 / "models" / "optimized_anomaly_preprocessor.pkl"
THRESHOLD_PATH = MODULE_8 / "models" / "operational_threshold.pkl"

FEATURES_PATH = MODULE_8 / "dataset" / "testing_features.csv"
LABELS_PATH = MODULE_8 / "dataset" / "testing_labels.csv"
RESULTS_PATH = MODULE_8 / "reports" / "final_anomaly_test_results.csv"

print("\n[1/5] Checking artifact files...")

for path in [
    MODEL_PATH,
    PREPROCESSOR_PATH,
    THRESHOLD_PATH,
    FEATURES_PATH,
    LABELS_PATH,
    RESULTS_PATH
]:
    print(f"{path.name}: {'FOUND' if path.exists() else 'MISSING'}")

if not all(path.exists() for path in [
    MODEL_PATH, PREPROCESSOR_PATH, THRESHOLD_PATH,
    FEATURES_PATH, LABELS_PATH, RESULTS_PATH
]):
    raise FileNotFoundError("One or more required Module 8 artifacts are missing.")

print("\n[2/5] Loading model and preprocessor...")

model = joblib.load(MODEL_PATH)
preprocessor = joblib.load(PREPROCESSOR_PATH)
threshold = joblib.load(THRESHOLD_PATH)

print("Model type:", type(model).__name__)
print("Model expected features:", model.n_features_in_)
print("Preprocessor type:", type(preprocessor).__name__)
print("Operational threshold:", threshold)

print("\n[3/5] Checking feature compatibility...")

X = pd.read_csv(FEATURES_PATH)
y = pd.read_csv(LABELS_PATH)
results = pd.read_csv(RESULTS_PATH)

print("Testing feature shape:", X.shape)
print("Testing label shape:", y.shape)
print("Final results shape:", results.shape)

transformed = preprocessor.transform(X)

print("Transformed feature shape:", transformed.shape)
print("Model feature count:", model.n_features_in_)

if transformed.shape[1] != model.n_features_in_:
    raise ValueError("Model and preprocessor feature counts do not match.")

if len(X) != len(y) or len(X) != len(results):
    raise ValueError("Dataset and result row counts do not match.")

print("\n[4/5] Checking saved evaluation results...")

print("Result columns:", results.columns.tolist())

if "anomaly_score" in results.columns:
    print("Anomaly score range:",
          results["anomaly_score"].min(),
          "to",
          results["anomaly_score"].max())

if "predicted_label" in results.columns:
    print("Prediction counts:")
    print(results["predicted_label"].value_counts().to_dict())

if "actual_label" in results.columns:
    print("Actual label counts:")
    print(results["actual_label"].value_counts().to_dict())

print("\n[5/5] Artifact verification completed.")
print("Share this complete output before proceeding.")
