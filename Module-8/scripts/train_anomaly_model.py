
import pandas as pd
import joblib

from pathlib import Path
from sklearn.ensemble import IsolationForest

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"

# Load preprocessed normal training data
preprocessor = joblib.load(
    MODEL_DIR / "anomaly_preprocessor.pkl"
)

X_train = pd.read_csv(
    DATASET_DIR / "normal_training_data.csv"
)

X_train_processed = preprocessor.transform(X_train)

print("Training Isolation Forest...")
print("Training records:", X_train_processed.shape[0])
print("Features:", X_train_processed.shape[1])

# Initialize model
model = IsolationForest(
    n_estimators=200,
    contamination=0.05,
    random_state=42,
    n_jobs=-1
)

# Train without labels
model.fit(X_train_processed)

# Save model
joblib.dump(
    model,
    MODEL_DIR / "isolation_forest_model.pkl"
)

print("\nModel training completed.")
print("Model saved successfully.")
print("Training method: Unsupervised learning")
print("Training labels used: None")
