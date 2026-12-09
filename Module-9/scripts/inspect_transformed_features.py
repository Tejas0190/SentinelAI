
from pathlib import Path
import joblib
import pandas as pd

MODULE_8 = Path(__file__).resolve().parents[2] / "Module-8"

PREPROCESSOR_PATH = (
    MODULE_8 / "models" / "optimized_anomaly_preprocessor.pkl"
)

FEATURES_PATH = (
    MODULE_8 / "dataset" / "testing_features.csv"
)

print("\n[1/3] Loading preprocessor and dataset...")

preprocessor = joblib.load(PREPROCESSOR_PATH)
X = pd.read_csv(FEATURES_PATH)

print("Original features:", X.shape[1])

print("\n[2/3] Transforming dataset...")

X_transformed = preprocessor.transform(X)

print("Transformed features:", X_transformed.shape[1])

print("\n[3/3] Extracting transformed feature names...")

feature_names = preprocessor.get_feature_names_out()

print("Feature names count:", len(feature_names))

for index, name in enumerate(feature_names):
    print(f"{index + 1}. {name}")

print("\nTransformed feature inspection completed.")
