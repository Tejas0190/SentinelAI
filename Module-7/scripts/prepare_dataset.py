
import pandas as pd
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"

train_path = DATASET_DIR / "UNSW_NB15_training-set.csv"
test_path = DATASET_DIR / "UNSW_NB15_testing-set.csv"

# Load datasets
train = pd.read_csv(train_path)
test = pd.read_csv(test_path)

print("Original training shape:", train.shape)
print("Original testing shape:", test.shape)

# Remove identifier and attack category
drop_columns = ["id", "attack_cat"]

train = train.drop(columns=drop_columns)
test = test.drop(columns=drop_columns)

# Identify categorical columns
categorical_columns = ["proto", "service", "state"]

# One-hot encode categorical features
train = pd.get_dummies(
    train,
    columns=categorical_columns,
    dtype=int
)

test = pd.get_dummies(
    test,
    columns=categorical_columns,
    dtype=int
)

# Align training and testing columns
X_train = train.drop(columns=["label"])
y_train = train["label"]

X_test = test.drop(columns=["label"])
y_test = test["label"]

X_train, X_test = X_train.align(
    X_test,
    join="outer",
    axis=1,
    fill_value=0
)

# Save processed datasets
X_train.to_csv(DATASET_DIR / "X_train.csv", index=False)
X_test.to_csv(DATASET_DIR / "X_test.csv", index=False)

y_train.to_csv(DATASET_DIR / "y_train.csv", index=False)
y_test.to_csv(DATASET_DIR / "y_test.csv", index=False)

print("\nPreprocessing completed.")

print("Training features:", X_train.shape)
print("Testing features:", X_test.shape)

print("Training labels:", y_train.shape)
print("Testing labels:", y_test.shape)

print("\nTraining label distribution:")
print(y_train.value_counts())

print("\nTesting label distribution:")
print(y_test.value_counts())

print("\nAll processed files saved successfully.")
