
import pandas as pd

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"
REPORT_DIR = BASE_DIR / "reports"

input_file = DATASET_DIR / "live_network_traffic.csv"
output_file = REPORT_DIR / "live_detection_results.csv"
alerts_file = REPORT_DIR / "live_soc_alerts.csv"

input_df = pd.read_csv(input_file)
results = pd.read_csv(output_file)
alerts = pd.read_csv(alerts_file)

checks = {
    "Input contains no ground-truth labels":
        not any(
            col in input_df.columns
            for col in ["label", "attack_cat", "id"]
        ),

    "Input and output record counts match":
        len(input_df) == len(results),

    "Every record has a prediction":
        results["prediction"].notna().all(),

    "Probabilities are within 0 and 1":
        results["attack_probability"].between(0, 1).all(),

    "Predictions contain only NORMAL or ATTACK":
        results["prediction"].isin(
            ["NORMAL", "ATTACK"]
        ).all(),

    "Alert count matches ATTACK predictions":
        len(alerts) == (results["prediction"] == "ATTACK").sum(),

    "No ground-truth labels in detection output":
        not any(
            col in results.columns
            for col in ["label", "attack_cat", "id"]
        )
}

print("=" * 65)
print("DETECTION PIPELINE VALIDATION")
print("=" * 65)

for description, passed in checks.items():
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {description}")

print("\nTotal checks:", len(checks))
print("Passed:", sum(checks.values()))
print("Failed:", len(checks) - sum(checks.values()))

if all(checks.values()):
    print("\nDETECTION PIPELINE VALIDATION SUCCESSFUL")
else:
    print("\nVALIDATION FAILED - INVESTIGATION REQUIRED")
