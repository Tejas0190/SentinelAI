
import pandas as pd

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"

# Load the testing dataset
df = pd.read_csv(
    DATASET_DIR / "UNSW_NB15_testing-set.csv"
)

# Remove ground-truth and identifier columns
live_data = df.drop(
    columns=["id", "label", "attack_cat"]
)

# Save unlabelled network-flow records
output_file = DATASET_DIR / "live_network_traffic.csv"

live_data.to_csv(output_file, index=False)

print("Unlabelled input dataset created.")
print("Records:", len(live_data))
print("Columns:", len(live_data.columns))
print("Output:", output_file)

print("\nAvailable input columns:")
print(live_data.columns.tolist())
