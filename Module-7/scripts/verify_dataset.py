
import pandas as pd
from pathlib import Path

dataset_dir = Path("../dataset")

files = [
    "UNSW_NB15_training-set.csv",
    "UNSW_NB15_testing-set.csv"
]

for filename in files:
    file_path = dataset_dir / filename

    print("\n" + "=" * 60)
    print(f"FILE: {filename}")
    print("=" * 60)

    df = pd.read_csv(file_path)

    print("Rows:", len(df))
    print("Columns:", len(df.columns))
    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nLabel distribution:")
    if "label" in df.columns:
        print(df["label"].value_counts(dropna=False))
    else:
        print("Label column not found.")

    print("\nFirst 5 records:")
    print(df.head())
