
import pandas as pd

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"

# Load original training data
df = pd.read_csv(
    DATASET_DIR / "UNSW_NB15_training-set.csv"
)

# Remove identifier and attack category
X = df.drop(columns=["id", "attack_cat", "label"])
y = df["label"]

# Encode categorical features
X = pd.get_dummies(
    X,
    columns=["proto", "service", "state"],
    dtype=int
)

# Separate training and validation data
X_train, X_val, y_train, y_val = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

print("Training records:", len(X_train))
print("Validation records:", len(X_val))

# Experiment 1: Original class weighting
experiments = {
    "Balanced Random Forest": {
        "class_weight": "balanced",
        "min_samples_leaf": 1
    },

    "Unweighted Random Forest": {
        "class_weight": None,
        "min_samples_leaf": 1
    },

    "Balanced RF - Larger Leaves": {
        "class_weight": "balanced",
        "min_samples_leaf": 3
    }
}

results = []

for name, params in experiments.items():

    print("\nTraining:", name)

    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        n_jobs=-1,
        **params
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_val)

    tn, fp, fn, tp = confusion_matrix(
        y_val,
        predictions,
        labels=[0, 1]
    ).ravel()

    results.append({
        "Model": name,
        "Accuracy": accuracy_score(y_val, predictions),
        "Attack Precision": precision_score(
            y_val, predictions, zero_division=0
        ),
        "Attack Recall": recall_score(
            y_val, predictions, zero_division=0
        ),
        "Attack F1": f1_score(
            y_val, predictions, zero_division=0
        ),
        "False Positive Rate": fp / (fp + tn)
    })

# Display comparison
results_df = pd.DataFrame(results)

print("\n" + "=" * 75)
print("VALIDATION MODEL COMPARISON")
print("=" * 75)

print(results_df.to_string(index=False))

# Save results
REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

results_df.to_csv(
    REPORT_DIR / "model_comparison.csv",
    index=False
)

print("\nComparison saved to reports/model_comparison.csv")
