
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
    confusion_matrix
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

# Load original training dataset
df = pd.read_csv(
    DATASET_DIR / "UNSW_NB15_training-set.csv"
)

X = df.drop(columns=["id", "attack_cat", "label"])
y = df["label"]

# Reproduce the same validation split
X_train, X_val, y_train, y_val = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# Select only normal training records
X_normal = X_train[y_train == 0]

# Prepare features
categorical = ["proto", "service", "state"]
numerical = [
    col for col in X.columns
    if col not in categorical
]

preprocessor = ColumnTransformer([
    ("num", StandardScaler(), numerical),
    ("cat", OneHotEncoder(handle_unknown="ignore"), categorical)
])

X_normal_processed = preprocessor.fit_transform(X_normal)
X_val_processed = preprocessor.transform(X_val)

# Train Isolation Forest
model = IsolationForest(
    n_estimators=200,
    contamination="auto",
    random_state=42,
    n_jobs=-1
)

model.fit(X_normal_processed)

# Obtain validation decision scores
scores = model.decision_function(X_val_processed)

# Calculate thresholds using normal validation scores
normal_scores = scores[y_val.to_numpy() == 0]

targets = [0.05, 0.10, 0.15, 0.20]
results = []

for target_fpr in targets:

    # Lower scores are more anomalous.
    threshold = np.quantile(normal_scores, target_fpr)

    predictions = (scores < threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_val,
        predictions,
        labels=[0, 1]
    ).ravel()

    actual_fpr = fp / (fp + tn)
    precision = precision_score(
        y_val, predictions, zero_division=0
    )
    recall = recall_score(
        y_val, predictions, zero_division=0
    )
    f1 = f1_score(
        y_val, predictions, zero_division=0
    )

    results.append({
        "target_fpr": target_fpr,
        "threshold": threshold,
        "actual_fpr": actual_fpr,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "true_positives": tp
    })

comparison = pd.DataFrame(results)

comparison.to_csv(
    REPORT_DIR / "operational_threshold_comparison.csv",
    index=False
)

print("\nOPERATIONAL THRESHOLD COMPARISON")
print(
    comparison.to_string(
        index=False,
        formatters={
            "target_fpr": "{:.2%}".format,
            "threshold": "{:.6f}".format,
            "actual_fpr": "{:.2%}".format,
            "precision": "{:.4f}".format,
            "recall": "{:.4f}".format,
            "f1_score": "{:.4f}".format
        }
    )
)

print("\nComparison saved successfully.")
