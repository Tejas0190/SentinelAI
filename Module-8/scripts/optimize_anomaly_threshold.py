
import pandas as pd
import numpy as np
import joblib

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    accuracy_score,
    confusion_matrix
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

MODEL_DIR.mkdir(exist_ok=True)
REPORT_DIR.mkdir(exist_ok=True)

# Load original training dataset
df = pd.read_csv(
    DATASET_DIR / "UNSW_NB15_training-set.csv"
)

# Separate features and labels
X = df.drop(columns=["id", "attack_cat", "label"])
y = df["label"]

# Split into training and validation datasets
X_train, X_val, y_train, y_val = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# Train only on normal traffic
X_normal = X_train[y_train == 0]

print("Training records:", len(X_normal))
print("Validation records:", len(X_val))
print("Normal validation records:", (y_val == 0).sum())
print("Attack validation records:", (y_val == 1).sum())

# Identify feature types
categorical_features = ["proto", "service", "state"]

numerical_features = [
    col for col in X.columns
    if col not in categorical_features
]

# Build preprocessing pipeline
preprocessor = ColumnTransformer(
    transformers=[
        ("numerical", StandardScaler(), numerical_features),
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            categorical_features
        )
    ]
)

# Fit preprocessing only on normal training traffic
X_normal_processed = preprocessor.fit_transform(X_normal)
X_val_processed = preprocessor.transform(X_val)

# Train Isolation Forest
print("\nTraining Isolation Forest...")

model = IsolationForest(
    n_estimators=200,
    contamination="auto",
    random_state=42,
    n_jobs=-1
)

model.fit(X_normal_processed)

# Obtain decision scores
scores = model.decision_function(X_val_processed)

# Test different score quantiles
quantiles = [0.80, 0.85, 0.90, 0.925, 0.95, 0.975, 0.99]

results = []

for q in quantiles:

    threshold = np.quantile(scores, q)

    # Lower scores indicate more anomalous records
    predictions = (scores < threshold).astype(int)

    precision = precision_score(
        y_val, predictions, zero_division=0
    )

    recall = recall_score(
        y_val, predictions, zero_division=0
    )

    f1 = f1_score(
        y_val, predictions, zero_division=0
    )

    accuracy = accuracy_score(y_val, predictions)

    tn, fp, fn, tp = confusion_matrix(
        y_val, predictions, labels=[0, 1]
    ).ravel()

    fpr = fp / (fp + tn)
    fnr = fn / (fn + tp)

    results.append({
        "quantile": q,
        "threshold": threshold,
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
    })

# Create comparison table
comparison = pd.DataFrame(results)

comparison.to_csv(
    REPORT_DIR / "threshold_comparison.csv",
    index=False
)

# Select highest F1 threshold
best_result = comparison.loc[
    comparison["f1_score"].idxmax()
]

best_threshold = best_result["threshold"]

# Save model and preprocessing pipeline
joblib.dump(
    model,
    MODEL_DIR / "optimized_isolation_forest.pkl"
)

joblib.dump(
    preprocessor,
    MODEL_DIR / "optimized_anomaly_preprocessor.pkl"
)

joblib.dump(
    float(best_threshold),
    MODEL_DIR / "optimal_threshold.pkl"
)

print("\nTHRESHOLD COMPARISON")
print(
    comparison[
        ["quantile", "threshold", "precision",
         "recall", "f1_score", "false_positive_rate"]
    ].to_string(index=False)
)

print("\nBEST VALIDATION THRESHOLD")
print("Threshold:", best_threshold)
print("Precision:", best_result["precision"])
print("Recall:", best_result["recall"])
print("F1-score:", best_result["f1_score"])
print("False-positive rate:", best_result["false_positive_rate"])

print("\nOptimized model and threshold saved successfully.")
