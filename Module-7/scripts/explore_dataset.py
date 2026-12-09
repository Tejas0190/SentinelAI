
import pandas as pd
from pathlib import Path

# Locate dataset directory independently of terminal location
BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"

train_file = DATASET_DIR / "UNSW_NB15_training-set.csv"
test_file = DATASET_DIR / "UNSW_NB15_testing-set.csv"

train = pd.read_csv(train_file)
test = pd.read_csv(test_file)

datasets = {
    "TRAINING DATASET": train,
    "TESTING DATASET": test
}

for name, df in datasets.items():

    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)

    print("\n1. Dataset shape:")
    print(df.shape)

    print("\n2. Missing values:")
    print(df.isnull().sum().sort_values(ascending=False).head(15))

    print("\n3. Duplicate rows:")
    print(df.duplicated().sum())

    print("\n4. Data types:")
    print(df.dtypes.value_counts())

    print("\n5. Binary label distribution:")
    print(df["label"].value_counts())

    print("\n6. Attack category distribution:")
    print(df["attack_cat"].value_counts(dropna=False))

    print("\n7. Categorical columns:")
    print(df.select_dtypes(include=["object"]).columns.tolist())

    print("\n8. Numerical columns:")
    print(df.select_dtypes(include=["number"]).columns.tolist())

print("\nDataset exploration completed.")
