
import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"

TRAIN_FILE = DATASET_DIR / "UNSW_NB15_training-set.csv"
TEST_FILE = DATASET_DIR / "UNSW_NB15_testing-set.csv"

# Load datasets
print("Loading UNSW-NB15 datasets...")

train_df = pd.read_csv(TRAIN_FILE)
test_df = pd.read_csv(TEST_FILE)

print(f"Training records: {len(train_df)}")
print(f"Testing records: {len(test_df)}")

# Separate normal traffic from attack traffic
normal_train = train_df[train_df["label"] == 0].copy()

print("\nNormal-only training dataset:")
print(f"Records: {len(normal_train)}")

# Remove identifiers and labels
excluded_columns = ["id", "attack_cat", "label"]

X_train = normal_train.drop(columns=excluded_columns)
X_test = test_df.drop(columns=excluded_columns)

# Preserve test labels separately for evaluation
y_test = test_df["label"].copy()

# Save prepared datasets
X_train.to_csv(DATASET_DIR / "normal_training_data.csv", index=False)
X_test.to_csv(DATASET_DIR / "testing_features.csv", index=False)
y_test.to_csv(DATASET_DIR / "testing_labels.csv", index=False)

print("\nDataset preparation completed.")
print(f"Training features: {X_train.shape}")
print(f"Testing features: {X_test.shape}")

print("\nTraining labels used: None")
print("Testing labels preserved separately for evaluation.")
