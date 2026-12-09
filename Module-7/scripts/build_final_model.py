
import pandas as pd
import joblib

from pathlib import Path
from sklearn.ensemble import RandomForestClassifier

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"

MODEL_DIR.mkdir(exist_ok=True)

# Load the complete official training dataset
df = pd.read_csv(
    DATASET_DIR / "UNSW_NB15_training-set.csv"
)

# Separate features and target
X = df.drop(columns=["id", "attack_cat", "label"])
y = df["label"]

# Encode categorical features using training data only
X = pd.get_dummies(
    X,
    columns=["proto", "service", "state"],
    dtype=int
)

feature_columns = X.columns.tolist()

print("Training records:", len(X))
print("Features:", len(feature_columns))

# Configure final model
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42,
    n_jobs=-1,
    class_weight="balanced",
    min_samples_leaf=3
)

print("\nTraining final model...")
model.fit(X, y)

# Save model and its preprocessing information
model_bundle = {
    "model": model,
    "feature_columns": feature_columns,
    "threshold": 0.40
}

model_path = MODEL_DIR / "final_threat_detection_model.pkl"

joblib.dump(model_bundle, model_path)

print("\nFinal model training completed.")
print("Model saved:", model_path)
print("Detection threshold:", model_bundle["threshold"])
print("Saved feature count:", len(feature_columns))
