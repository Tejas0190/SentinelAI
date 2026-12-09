
import pandas as pd
import joblib

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"
DATASET_DIR = BASE_DIR / "dataset"

# Load trained model
bundle = joblib.load(
    MODEL_DIR / "final_threat_detection_model.pkl"
)

model = bundle["model"]
feature_columns = bundle["feature_columns"]
threshold = bundle["threshold"]

# Load unlabelled network traffic
input_file = DATASET_DIR / "live_network_traffic.csv"

df = pd.read_csv(input_file)

print("Loading network traffic...")
print("Records received:", len(df))

# Prepare features
X = pd.get_dummies(
    df,
    columns=["proto", "service", "state"],
    dtype=int
)

# Match training feature structure
X = X.reindex(
    columns=feature_columns,
    fill_value=0
)

# Predict attack probability
probabilities = model.predict_proba(X)[:, 1]

predictions = (probabilities >= threshold).astype(int)

# Generate detection results
results = df.copy()

results["attack_probability"] = probabilities
results["predicted_label"] = predictions

results["prediction"] = results["predicted_label"].map({
    0: "NORMAL",
    1: "ATTACK"
})

# Assign demonstration alert severity
def assign_severity(probability, prediction):

    if prediction == 0:
        return "NONE"

    if probability >= 0.90:
        return "CRITICAL"

    if probability >= 0.70:
        return "HIGH"

    return "MEDIUM"


results["severity"] = [
    assign_severity(probability, prediction)
    for probability, prediction in zip(
        probabilities, predictions
    )
]

# Extract alerts
alerts = results[
    results["predicted_label"] == 1
].copy()

REPORT_DIR.mkdir(exist_ok=True)

# Save detection results
results.to_csv(
    REPORT_DIR / "live_detection_results.csv",
    index=False
)

alerts.to_csv(
    REPORT_DIR / "live_soc_alerts.csv",
    index=False
)

print("\n" + "=" * 60)
print("AI NETWORK THREAT DETECTION")
print("=" * 60)

print("Records analyzed:", len(results))
print("Detection threshold:", threshold)

print("\nPrediction summary:")
print(results["prediction"].value_counts())

print("\nAlert severity distribution:")
print(alerts["severity"].value_counts())

print("\nTotal alerts generated:", len(alerts))

print("\nOutput files:")
print("reports/live_detection_results.csv")
print("reports/live_soc_alerts.csv")

print("\nThreat detection completed successfully.")
