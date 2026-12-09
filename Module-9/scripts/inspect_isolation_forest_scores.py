
from pathlib import Path
import joblib
import pandas as pd
import numpy as np

MODULE_8 = Path(__file__).resolve().parents[2] / "Module-8"

MODEL_PATH = MODULE_8 / "models" / "optimized_isolation_forest.pkl"
PREPROCESSOR_PATH = MODULE_8 / "models" / "optimized_anomaly_preprocessor.pkl"
FEATURES_PATH = MODULE_8 / "dataset" / "testing_features.csv"
RESULTS_PATH = MODULE_8 / "reports" / "final_anomaly_test_results.csv"

print("\n[1/5] Loading artifacts...")

model = joblib.load(MODEL_PATH)
preprocessor = joblib.load(PREPROCESSOR_PATH)

X = pd.read_csv(FEATURES_PATH)
results = pd.read_csv(RESULTS_PATH)

threshold = float(results["threshold"].iloc[0])

print("Records:", len(X))
print("Operational threshold:", threshold)

print("\n[2/5] Comparing anomaly score calculations...")

transformed = preprocessor.transform(X)

decision_scores = model.decision_function(transformed)
sample_scores = model.score_samples(transformed)

saved_scores = results["anomaly_score"].to_numpy()

print("Saved score range:",
      saved_scores.min(), "to", saved_scores.max())

print("Decision function range:",
      decision_scores.min(), "to", decision_scores.max())

print("Score samples range:",
      sample_scores.min(), "to", sample_scores.max())

print("Saved score matches decision_function:",
      np.allclose(saved_scores, decision_scores, atol=1e-8))

print("Saved score matches score_samples:",
      np.allclose(saved_scores, sample_scores, atol=1e-8))

print("\n[3/5] Checking threshold logic...")

anomaly_if_below = (saved_scores < threshold).astype(int)
anomaly_if_above = (saved_scores >= threshold).astype(int)

print("Predictions if score is below threshold = anomaly:",
      pd.Series(anomaly_if_below).value_counts().to_dict())

print("Predictions if score is above threshold = anomaly:",
      pd.Series(anomaly_if_above).value_counts().to_dict())

print("\nSaved prediction counts:")
print(results["predicted_label"].value_counts().to_dict())

print("\nSaved detection categories:")
print(results["detection"].value_counts().to_dict())

print("\n[4/5] Checking actual versus predicted labels...")

print(pd.crosstab(
    results["actual_label"],
    results["predicted_label"],
    rownames=["Actual"],
    colnames=["Predicted"]
))

print("\nActual label and detection mapping:")
print(pd.crosstab(
    results["actual_label"],
    results["detection"]
))

print("\n[5/5] Selecting example records...")

for actual in sorted(results["actual_label"].unique()):
    for predicted in sorted(results["predicted_label"].unique()):
        subset = results[
            (results["actual_label"] == actual) &
            (results["predicted_label"] == predicted)
        ]

        if not subset.empty:
            index = subset.index[0]
            print(
                f"Actual={actual}, Predicted={predicted}, "
                f"Record index={index}, "
                f"Score={saved_scores[index]:.8f}, "
                f"Detection={results.loc[index, 'detection']}"
            )

print("\nScore inspection completed.")
