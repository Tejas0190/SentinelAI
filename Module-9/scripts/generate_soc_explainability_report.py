
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime

MODULE_8 = Path(__file__).resolve().parents[2] / "Module-8"
MODULE_9 = Path(__file__).resolve().parents[2] / "Module-9"

REPORT_DIR = MODULE_9 / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH = REPORT_DIR / "Module_9_SOC_Explainability_Report.md"

print("\n[1/8] Loading model evaluation reports...")

rf_results = pd.read_csv(
    REPORT_DIR / "prediction_classification_results.csv"
)

rf_global = pd.read_csv(
    REPORT_DIR / "global_shap_feature_importance.csv"
)

rf_comparison = pd.read_csv(
    REPORT_DIR / "model_explainability_comparison.csv"
)

if_results = pd.read_csv(
    MODULE_8 / "reports" / "final_anomaly_test_results.csv"
)

if_summary = pd.read_csv(
    REPORT_DIR / "prediction_error_summary.csv"
)

print("Random Forest records:", len(rf_results))
print("Isolation Forest records:", len(if_results))

print("\n[2/8] Calculating Random Forest metrics...")

def calculate_metrics(actual, predicted):
    actual = np.asarray(actual)
    predicted = np.asarray(predicted)

    tp = int(((actual == 1) & (predicted == 1)).sum())
    tn = int(((actual == 0) & (predicted == 0)).sum())
    fp = int(((actual == 0) & (predicted == 1)).sum())
    fn = int(((actual == 1) & (predicted == 0)).sum())

    total = tp + tn + fp + fn

    accuracy = (tp + tn) / total if total else 0
    precision = tp / (tp + fp) if (tp + fp) else 0
    recall = tp / (tp + fn) if (tp + fn) else 0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )
    fpr = fp / (fp + tn) if (fp + tn) else 0
    fnr = fn / (fn + tp) if (fn + tp) else 0

    return {
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "Accuracy": accuracy,
        "Precision": precision,
        "Recall": recall,
        "F1": f1,
        "FPR": fpr,
        "FNR": fnr,
        "Total": total
    }

rf_metrics = calculate_metrics(
    rf_results["actual_label"],
    rf_results["predicted_label"]
)

if_metrics = calculate_metrics(
    if_results["actual_label"],
    if_results["predicted_label"]
)

print("Random Forest metrics calculated.")
print("Isolation Forest metrics calculated.")

print("\n[3/8] Extracting global feature importance...")

rf_top = rf_global.sort_values(
    "mean_absolute_shap",
    ascending=False
).head(15)

rf_feature_lines = []

for _, row in rf_top.iterrows():
    rf_feature_lines.append(
        f"| {row['feature']} | {row['mean_absolute_shap']:.6f} |"
    )

print("Random Forest top features:", len(rf_top))

print("\n[4/8] Extracting individual explanations...")

individual_files = {
    "Random Forest - Attack prediction": (
        REPORT_DIR / "attack_record_0_shap.csv"
    ),
    "Random Forest - Normal prediction": (
        REPORT_DIR / "normal_record_8_shap.csv"
    ),
    "Isolation Forest - True Negative": (
        REPORT_DIR / "isolation_true_negative_record_0.csv"
    ),
    "Isolation Forest - False Positive": (
        REPORT_DIR / "isolation_false_positive_record_1.csv"
    ),
    "Isolation Forest - False Negative": (
        REPORT_DIR / "isolation_false_negative_record_247.csv"
    ),
    "Isolation Forest - True Positive": (
        REPORT_DIR / "isolation_true_positive_record_243.csv"
    )
}

individual_sections = []

for title, path in individual_files.items():

    if not path.exists():
        print("WARNING: Missing explanation:", path.name)
        continue

    df = pd.read_csv(path)

    if "absolute_shap" in df.columns:
        df["importance"] = df["absolute_shap"]
        value_column = "shap_value"
    elif "shap" in df.columns:
        df["importance"] = df["shap"].abs()
        value_column = "shap"
    else:
        raise ValueError(
            f"Unexpected SHAP columns in {path.name}: {df.columns.tolist()}"
        )

    df.sort_values("importance", ascending=False, inplace=True)

    lines = [
        f"### {title}",
        "",
        "| Feature | Feature value | SHAP contribution |",
        "|---|---:|---:|"
    ]

    for _, row in df.head(10).iterrows():
        feature = row["feature"]
        feature_value = row.get(
            "feature_value",
            row.get("value", row.get("transformed_value", "N/A"))
        )
        shap_value = row[value_column]

        lines.append(
            f"| {feature} | {feature_value} | {shap_value:.6f} |"
        )

    individual_sections.append("\n".join(lines))

print("Individual explanations processed:", len(individual_sections))

print("\n[5/8] Preparing cross-model comparison...")

comparison_top = rf_comparison.sort_values(
    "rf_mean_absolute_shap",
    ascending=False
).head(15)

comparison_lines = [
    "| Feature | RF global mean absolute SHAP | IF mean local absolute SHAP |",
    "|---|---:|---:|"
]

for _, row in comparison_top.iterrows():
    comparison_lines.append(
        f"| {row['original_feature']} | "
        f"{row['rf_mean_absolute_shap']:.6f} | "
        f"{row['if_mean_absolute_local_shap']:.6f} |"
    )

print("Cross-model comparison prepared.")

print("\n[6/8] Generating SOC observations...")

shared_features = sorted(
    set(
        rf_comparison.loc[
            rf_comparison["rf_mean_absolute_shap"] > 0,
            "original_feature"
        ]
    ) &
    set(
        rf_comparison.loc[
            rf_comparison["if_mean_absolute_local_shap"] > 0,
            "original_feature"
        ]
    )
)

shared_text = ", ".join(shared_features)

rf_top_names = ", ".join(rf_top.head(5)["feature"].astype(str))
if_top_names = ", ".join(
    rf_comparison.sort_values(
        "if_mean_absolute_local_shap",
        ascending=False
    ).head(5)["original_feature"].astype(str)
)

print("Shared features:", shared_text)

print("\n[7/8] Building final report...")

def percent(value):
    return f"{value * 100:.2f}%"

def metric_table(metrics):
    return f"""
| Metric | Result |
|---|---:|
| Total records | {metrics['Total']:,} |
| True positives | {metrics['TP']:,} |
| True negatives | {metrics['TN']:,} |
| False positives | {metrics['FP']:,} |
| False negatives | {metrics['FN']:,} |
| Accuracy | {percent(metrics['Accuracy'])} |
| Precision | {percent(metrics['Precision'])} |
| Recall | {percent(metrics['Recall'])} |
| F1 score | {percent(metrics['F1'])} |
| False positive rate | {percent(metrics['FPR'])} |
| False negative rate | {percent(metrics['FNR'])} |
"""

report = f"""# Module 9 — SOC Analyst Explainability Report

**Course:** AI-Powered Threat Detection & Security Analytics

**Report generated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

**Project:** Module 9 — Explainable AI for Security Analytics

---

## 1. Executive Summary

This report consolidates the explainability and prediction error investigation
of two machine learning models used for network threat detection:

1. Random Forest — supervised classification model from Module 7.
2. Isolation Forest — unsupervised anomaly detection model from Module 8.

The purpose is to demonstrate how an SOC analyst can examine model decisions,
identify incorrect predictions, understand influential network features,
and make informed decisions about security alerts.

The models were evaluated using 82,332 test records each.

### Key observations

- Random Forest achieved {percent(rf_metrics['Recall'])} attack recall.
- Isolation Forest achieved {percent(if_metrics['Recall'])} attack recall.
- Random Forest produced {rf_metrics['FP']:,} false positives.
- Isolation Forest produced {if_metrics['FP']:,} false positives.
- Both models identified influential network traffic characteristics.
- Explainability provides insight into model behavior but does not establish
  the actual cause or intent of network activity.

---

## 2. Random Forest — Supervised Threat Detection

The Random Forest model uses labelled training examples to learn distinctions
between normal and attack traffic.

**Model threshold:** 0.40

### 2.1 Evaluation results

{metric_table(rf_metrics)}

### 2.2 Interpretation

The model achieved {percent(rf_metrics['Recall'])} attack recall.
This means it detected a large proportion of the labelled attack records.

However, its false positive rate was {percent(rf_metrics['FPR'])}.
This indicates that a substantial proportion of normal records were
incorrectly classified as attacks.

From an SOC perspective, these alerts require additional investigation
before escalation.

### 2.3 Global SHAP feature importance

The following features had the highest mean absolute SHAP values
in the 500-record explanation sample.

| Feature | Mean absolute SHAP |
|---|---:|
{chr(10).join(rf_feature_lines)}

The strongest feature in this sample was `sttl`.

Mean absolute SHAP represents the average magnitude of a feature's
contribution to the model output. It does not indicate causation.

---

## 3. Isolation Forest — Unsupervised Anomaly Detection

Isolation Forest identifies records that differ from patterns learned
during training.

**Operational anomaly threshold:** 0.0595386869174855

A decision score below the threshold is classified as an anomaly.
A score at or above the threshold is classified as normal.

### 3.1 Evaluation results

{metric_table(if_metrics)}

### 3.2 Interpretation

The model detected {if_metrics['TP']:,} labelled attack records.
It also missed {if_metrics['FN']:,} labelled attacks.

Its false positive rate was {percent(if_metrics['FPR'])}.

This demonstrates that an anomaly is not necessarily an attack.
Unusual but legitimate traffic can also be flagged.

### 3.3 Local SHAP explanations

The four selected records represented:

- True Negative: Record 0
- False Positive: Record 1
- False Negative: Record 247
- True Positive: Record 243

SHAP explained the Isolation Forest decision function.
Higher decision scores indicate more normal behavior, while lower
scores indicate more anomalous behavior.

{chr(10).join(individual_sections)}

---

## 4. Cross-Model Explainability Comparison

The following comparison combines the Random Forest global importance
with the mean local absolute SHAP contributions from four selected
Isolation Forest records.

| Feature | RF global mean absolute SHAP | IF mean local absolute SHAP |
|---|---:|---:|
{chr(10).join(comparison_lines)}

### 4.1 Shared influential features

The comparison identifies these features as having non-zero
importance in both explanation summaries:

{shared_text}

### 4.2 Interpretation

Random Forest learns relationships between network features and
known attack labels.

Isolation Forest identifies deviations from the learned distribution
of normal network activity.

The different rankings are expected because the models have different
objectives and output functions.

**Important methodological limitation:** These importance values are
not directly comparable as equivalent global metrics. Random Forest
importance comes from a 500-record sample, while Isolation Forest
importance is averaged across four selected local explanations.

A full global comparison would require a consistent representative
sample and the same aggregation methodology for both models.

---

## 5. Prediction Error Analysis

### 5.1 False positives

A false positive occurs when normal traffic is classified as malicious.

Potential operational consequences:

- Unnecessary SOC alerts.
- Increased analyst workload.
- Investigation of legitimate network activity.
- Alert fatigue if false positives are frequent.

Recommended investigation:

1. Review the source and destination context.
2. Examine protocol, service, packet rates, and connection state.
3. Correlate with firewall, endpoint, DNS, and authentication logs.
4. Check whether the behavior is expected for the application.
5. Record the analyst's final disposition.

### 5.2 False negatives

A false negative occurs when an actual attack is classified as normal.

Potential consequences:

- Malicious activity may remain undetected.
- An attacker may continue operating.
- Related alerts may be missed or delayed.

Recommended investigation:

1. Review known attack indicators.
2. Check traffic patterns across related records.
3. Correlate with endpoint and identity telemetry.
4. Investigate unusual source and destination relationships.
5. Use threat intelligence and incident context.

---

## 6. SOC Analyst Findings

Based on the completed experiments:

1. High model confidence does not guarantee a correct classification.
2. An anomaly does not automatically represent malicious activity.
3. SHAP helps analysts understand which features influenced a model output.
4. False-positive and false-negative investigations are necessary
   for assessing operational usefulness.
5. Multiple detection methods can provide complementary security signals.
6. Model outputs should be correlated with additional security telemetry
   before incident escalation.

---

## 7. Operational Recommendations

### Alert validation

Do not automatically escalate every model-generated alert.
Correlate alerts with network, endpoint, identity, and application telemetry.

### Threshold management

Review detection thresholds against operational requirements.
A threshold that improves recall may also increase false positives.

### Explainability

Preserve model explanations with alert records so analysts can understand
the features influencing each decision.

### Model monitoring

Monitor false-positive rates, false-negative rates, data drift,
and changes in network traffic patterns.

### Human oversight

Keep an analyst involved in high-impact security decisions.
Model explanations should support, not replace, security investigation.

---

## 8. Limitations

- Evaluation results depend on the benchmark dataset and its labels.
- Benchmark performance does not guarantee equivalent production performance.
- SHAP values describe model output behavior, not causal relationships.
- Individual explanations depend on the selected background data.
- The Isolation Forest comparison uses only four selected local explanations.
- The cross-model feature comparison uses different sampling scopes.
- Encoded categorical feature explanations require careful interpretation.
- The models do not independently establish attacker identity or intent.

---

## 9. Conclusion

This practical demonstrated how explainability techniques can be used
to investigate supervised and unsupervised network threat detection models.

Random Forest explanations showed which network features influenced
label-based attack predictions.

Isolation Forest explanations showed which transformed network features
influenced anomaly scores.

By combining model evaluation, local explanations, global importance,
and prediction error investigation, SOC analysts can make better-informed
decisions about AI-generated security alerts.

**Module 9 practical activity: Explainable AI for Security Analytics — completed.**

---

**End of Report**
"""

OUTPUT_PATH.write_text(report, encoding="utf-8")

print("\n[8/8] Report generation completed.")

print("\nReport saved:")
print(OUTPUT_PATH)

print("\nRandom Forest accuracy:", percent(rf_metrics["Accuracy"]))
print("Isolation Forest accuracy:", percent(if_metrics["Accuracy"]))

print("\nSOC Explainability Report generated successfully.")
