
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"
REPORT_DIR = BASE_DIR / "reports"

# Load original testing data and final model results
original = pd.read_csv(
    DATASET_DIR / "UNSW_NB15_testing-set.csv"
)

results = pd.read_csv(
    REPORT_DIR / "final_anomaly_test_results.csv"
)

# Validate row counts before joining by row position
if len(original) != len(results):
    raise ValueError(
        f"Row count mismatch: original={len(original)}, "
        f"results={len(results)}"
    )

# Combine original network attributes with detection results
investigation = original.copy()

investigation["anomaly_score"] = results["anomaly_score"].values
investigation["threshold"] = results["threshold"].values
investigation["predicted_label"] = results["predicted_label"].values
investigation["detection"] = results["detection"].values

if not (
    investigation["label"].values
    == results["actual_label"].values
).all():
    raise ValueError("Actual labels do not match original testing data.")

# Identify investigation categories
investigation["investigation_type"] = "TRUE_NEGATIVE"

investigation.loc[
    (investigation["label"] == 0) &
    (investigation["predicted_label"] == 1),
    "investigation_type"
] = "FALSE_POSITIVE"

investigation.loc[
    (investigation["label"] == 1) &
    (investigation["predicted_label"] == 0),
    "investigation_type"
] = "FALSE_NEGATIVE"

investigation.loc[
    (investigation["label"] == 1) &
    (investigation["predicted_label"] == 1),
    "investigation_type"
] = "TRUE_POSITIVE"

# 1. Most suspicious records: lowest anomaly scores
suspicious = investigation.sort_values(
    "anomaly_score",
    ascending=True
).head(100)

suspicious.to_csv(
    REPORT_DIR / "top_100_suspicious_records.csv",
    index=False
)

# 2. False positives: normal traffic flagged as anomalous
false_positives = investigation[
    investigation["investigation_type"] == "FALSE_POSITIVE"
]

false_positives.to_csv(
    REPORT_DIR / "false_positive_investigation.csv",
    index=False
)

# 3. False negatives: attacks missed by the model
false_negatives = investigation[
    investigation["investigation_type"] == "FALSE_NEGATIVE"
]

false_negatives.to_csv(
    REPORT_DIR / "false_negative_investigation.csv",
    index=False
)

# 4. Correctly detected attacks
true_positives = investigation[
    investigation["investigation_type"] == "TRUE_POSITIVE"
]

# 5. Protocol and service analysis of detected anomalies
anomalies = investigation[
    investigation["predicted_label"] == 1
]

protocol_summary = (
    anomalies.groupby("proto")
    .size()
    .reset_index(name="anomaly_count")
    .sort_values("anomaly_count", ascending=False)
)

service_summary = (
    anomalies.groupby("service")
    .size()
    .reset_index(name="anomaly_count")
    .sort_values("anomaly_count", ascending=False)
)

protocol_summary.to_csv(
    REPORT_DIR / "anomaly_protocol_summary.csv",
    index=False
)

service_summary.to_csv(
    REPORT_DIR / "anomaly_service_summary.csv",
    index=False
)

# 6. Attack category analysis
detected_categories = (
    true_positives.groupby("attack_cat")
    .size()
    .reset_index(name="detected_count")
    .sort_values("detected_count", ascending=False)
)

missed_categories = (
    false_negatives.groupby("attack_cat")
    .size()
    .reset_index(name="missed_count")
    .sort_values("missed_count", ascending=False)
)

detected_categories.to_csv(
    REPORT_DIR / "detected_attack_categories.csv",
    index=False
)

missed_categories.to_csv(
    REPORT_DIR / "missed_attack_categories.csv",
    index=False
)

# Display investigation findings
print("\nANOMALY INVESTIGATION SUMMARY")
print("--------------------------------")
print("Total records:", len(investigation))
print("Total anomalies:", len(anomalies))
print("True positives:", len(true_positives))
print("False positives:", len(false_positives))
print("False negatives:", len(false_negatives))

print("\nTOP 10 MOST SUSPICIOUS RECORDS")
print(
    suspicious[
        ["proto", "service", "state", "anomaly_score",
         "attack_cat", "investigation_type"]
    ].head(10).to_string(index=False)
)

print("\nTOP PROTOCOLS IN DETECTED ANOMALIES")
print(protocol_summary.head(10).to_string(index=False))

print("\nTOP SERVICES IN DETECTED ANOMALIES")
print(service_summary.head(10).to_string(index=False))

print("\nMOST DETECTED ATTACK CATEGORIES")
print(detected_categories.head(10).to_string(index=False))

print("\nMOST MISSED ATTACK CATEGORIES")
print(missed_categories.head(10).to_string(index=False))

print("\nInvestigation reports saved successfully.")
