
import pandas as pd

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score
)

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"

df = pd.read_csv(
    DATASET_DIR / "UNSW_NB15_training-set.csv"
)

X = df.drop(columns=["id", "attack_cat", "label"])
y = df["label"]

X = pd.get_dummies(
    X,
    columns=["proto", "service", "state"],
    dtype=int
)

X_train, X_val, y_train, y_val = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

model = RandomForestClassifier(
    n_estimators=100,
    random_state=42,
    n_jobs=-1,
    class_weight="balanced",
    min_samples_leaf=3
)

print("Training model...")
model.fit(X_train, y_train)

probabilities = model.predict_proba(X_val)[:, 1]

thresholds = [0.30, 0.40, 0.50, 0.60, 0.70, 0.80]

print("\nTHRESHOLD COMPARISON")
print("=" * 85)

results = []

for threshold in thresholds:

    predictions = (probabilities >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_val,
        predictions,
        labels=[0, 1]
    ).ravel()

    fpr = fp / (fp + tn)

    results.append({
        "Threshold": threshold,
        "Precision": precision_score(
            y_val, predictions, zero_division=0
        ),
        "Recall": recall_score(
            y_val, predictions, zero_division=0
        ),
        "F1 Score": f1_score(
            y_val, predictions, zero_division=0
        ),
        "False Positive Rate": fpr,
        "False Positives": fp,
        "False Negatives": fn
    })

results_df = pd.DataFrame(results)

print(results_df.to_string(index=False))

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

results_df.to_csv(
    REPORT_DIR / "threshold_comparison.csv",
    index=False
)

print("\nResults saved to reports/threshold_comparison.csv")
