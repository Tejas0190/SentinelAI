
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
REPORT_DIR = BASE_DIR / "reports"

fp = pd.read_csv(
    REPORT_DIR / "false_positive_samples.csv"
)

print("=" * 60)
print("FALSE POSITIVE INVESTIGATION")
print("=" * 60)

print("\nTotal false positives:", len(fp))

print("\n1. Actual attack category distribution:")
print(fp["attack_cat"].value_counts(dropna=False))

print("\n2. Protocol distribution:")
print(fp["proto"].value_counts().head(10))

print("\n3. Connection state distribution:")
print(fp["state"].value_counts().head(10))

print("\n4. Service distribution:")
print(fp["service"].value_counts().head(10))

print("\n5. Top 10 false positive samples:")

columns = [
    "proto",
    "service",
    "state",
    "dur",
    "spkts",
    "dpkts",
    "sbytes",
    "dbytes",
    "attack_cat",
    "label",
    "predicted_label"
]

print(fp[columns].head(10).to_string(index=False))

print("\nFalse positive investigation completed.")
