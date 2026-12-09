
import pandas as pd
from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

BASE = Path(__file__).resolve().parent.parent
REPORTS = BASE / "reports"

# Load existing investigation outputs
results = pd.read_csv(REPORTS / "final_anomaly_test_results.csv")
protocols = pd.read_csv(REPORTS / "anomaly_protocol_summary.csv")
services = pd.read_csv(REPORTS / "anomaly_service_summary.csv")
detected = pd.read_csv(REPORTS / "detected_attack_categories.csv")
missed = pd.read_csv(REPORTS / "missed_attack_categories.csv")
suspicious = pd.read_csv(REPORTS / "top_100_suspicious_records.csv")

y_true = results["actual_label"]
y_pred = results["predicted_label"]

tn, fp, fn, tp = confusion_matrix(
    y_true, y_pred, labels=[0, 1]
).ravel()

accuracy = accuracy_score(y_true, y_pred)
precision = precision_score(y_true, y_pred, zero_division=0)
recall = recall_score(y_true, y_pred, zero_division=0)
f1 = f1_score(y_true, y_pred, zero_division=0)
fpr = fp / (fp + tn)
fnr = fn / (fn + tp)
threshold = results["threshold"].iloc[0]

def make_table(df):
    if df.empty:
        return "No records available."
    return df.to_string(index=False)

report = f"""
# SOC ANOMALY DETECTION REPORT
## AI-Powered Threat Detection & Security Analytics
### Module 8 — Anomaly Detection

---

## 1. Executive Summary

An unsupervised anomaly detection system was developed using
Isolation Forest to identify potentially suspicious network traffic.

The model was trained using normal network records and evaluated
against an independent testing dataset containing normal and
attack traffic.

The final test evaluation produced an accuracy of {accuracy:.2%}
and an attack recall of {recall:.2%}.

The results demonstrate the usefulness of anomaly detection,
while also highlighting false-positive and missed-attack risks.

## 2. Dataset and Methodology

Dataset: UNSW-NB15

Training approach:
- Normal training records were used to fit the anomaly model.
- Categorical features were one-hot encoded.
- Numerical features were standardized.
- Isolation Forest was used for anomaly detection.
- A validation dataset was used to select an operational threshold.
- The final model was evaluated on the separate testing dataset.

Model: Isolation Forest
Number of estimators: 200
Selected threshold: {threshold:.8f}

Lower decision scores indicate more anomalous observations.
Records below the selected threshold were flagged as anomalies.

## 3. Final Test Evaluation

Total testing records: {len(results):,}

Accuracy: {accuracy:.2%}
Attack precision: {precision:.2%}
Attack recall: {recall:.2%}
F1-score: {f1:.2%}
False-positive rate: {fpr:.2%}
False-negative rate: {fnr:.2%}

### Confusion Matrix

| Actual / Predicted | Normal | Attack |
|---|---:|---:|
| Normal | {tn:,} | {fp:,} |
| Attack | {fn:,} | {tp:,} |

### Interpretation

- True positives: {tp:,} attacks correctly detected.
- False positives: {fp:,} normal records incorrectly flagged.
- True negatives: {tn:,} normal records correctly classified.
- False negatives: {fn:,} attacks missed by the model.

## 4. Protocol Analysis

Top protocols among detected anomalies:

{make_table(protocols.head(10))}

## 5. Service Analysis

Top services among detected anomalies:

{make_table(services.head(10))}

## 6. Detected Attack Categories

{make_table(detected.head(10))}

## 7. Missed Attack Categories

{make_table(missed.head(10))}

## 8. Suspicious Record Review

The 100 most suspicious records were exported separately.

File: top_100_suspicious_records.csv

The lowest anomaly scores represent the most anomalous
records according to this model. These records require
contextual investigation before escalation.

## 9. SOC Findings

1. The model successfully identified a substantial number
   of attack records.
2. The false-positive rate indicates a significant alert
   investigation workload.
3. Exploits, Fuzzers, and Reconnaissance include notable
   numbers of missed attack records.
4. Protocol and service frequency alone cannot establish
   malicious activity.
5. Anomaly alerts should be correlated with additional
   network and security telemetry.

## 10. Limitations

- UNSW-NB15 is a benchmark dataset, not live production traffic.
- The model may flag legitimate but unusual network behavior.
- Some attacks can resemble normal network activity.
- The validation false-positive target did not remain constant
  on the independent test dataset.
- The results should not be interpreted as production readiness.

## 11. Recommendations

- Correlate anomaly alerts with firewall, endpoint, and
  authentication logs.
- Investigate repeated suspicious behavior and related
  source/destination activity.
- Review false positives and missed attacks regularly.
- Monitor detection performance as network behavior changes.
- Evaluate the model on representative real-world traffic
  before production deployment.

## 12. Conclusion

This module demonstrated an unsupervised network anomaly
detection workflow using Isolation Forest.

The practical exercise covered normal-only model training,
feature preprocessing, anomaly scoring, threshold selection,
independent testing, and SOC-oriented investigation.

The model is suitable as an educational demonstration and
baseline for further experimentation. It requires additional
validation and tuning before operational deployment.

---

End of Report
"""

output = REPORTS / "Module_8_SOC_Anomaly_Detection_Report.md"
output.write_text(report, encoding="utf-8")

print("SOC report generated successfully.")
print(f"Report location: {output}")
print(f"Total test records: {len(results):,}")
print(f"Accuracy: {accuracy:.2%}")
print(f"Attack recall: {recall:.2%}")
print(f"False-positive rate: {fpr:.2%}")
print(f"False-negative rate: {fnr:.2%}")
