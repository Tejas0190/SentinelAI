
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

MODULE_9 = Path(__file__).resolve().parents[2] / "Module-9"

REPORT_DIR = MODULE_9 / "reports"
VISUAL_DIR = MODULE_9 / "visualizations"

VISUAL_DIR.mkdir(parents=True, exist_ok=True)

print("\n[1/6] Loading Random Forest global importance...")

rf_path = REPORT_DIR / "global_shap_feature_importance.csv"

if not rf_path.exists():
    raise FileNotFoundError(f"Missing file: {rf_path}")

rf = pd.read_csv(rf_path)

required_rf = {"feature", "mean_absolute_shap"}

if not required_rf.issubset(rf.columns):
    raise ValueError(
        "Random Forest global report is missing required columns."
    )

rf = rf[["feature", "mean_absolute_shap"]].copy()
rf.rename(
    columns={"mean_absolute_shap": "rf_mean_absolute_shap"},
    inplace=True
)

print("Random Forest features:", len(rf))

print("\n[2/6] Loading Isolation Forest local explanations...")

if_files = [
    REPORT_DIR / "isolation_true_negative_record_0.csv",
    REPORT_DIR / "isolation_false_positive_record_1.csv",
    REPORT_DIR / "isolation_false_negative_record_247.csv",
    REPORT_DIR / "isolation_true_positive_record_243.csv"
]

if_reports = []

for path in if_files:
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    df = pd.read_csv(path)

    required_if = {"feature", "absolute_shap"}

    if not required_if.issubset(df.columns):
        raise ValueError(
            f"{path.name} is missing required columns."
        )

    df = df[["feature", "absolute_shap"]].copy()
    df["record_report"] = path.stem

    if_reports.append(df)

if_all = pd.concat(if_reports, ignore_index=True)

print("Isolation Forest explanation records:", len(if_reports))
print("Total local feature contributions:", len(if_all))

print("\n[3/6] Mapping transformed features to original features...")

categorical_groups = ["proto", "service", "state"]

def normalize_feature(feature):
    feature = str(feature)

    # Remove preprocessing transformer prefixes.
    for prefix in ["numerical__", "categorical__"]:
        if feature.startswith(prefix):
            feature = feature[len(prefix):]

    # Group one-hot encoded categorical columns.
    for group in categorical_groups:
        if feature.startswith(group + "_"):
            return group

    return feature

rf["original_feature"] = rf["feature"].apply(normalize_feature)
if_all["original_feature"] = if_all["feature"].apply(normalize_feature)

# Aggregate one-hot encoded features into their original feature group.
rf_grouped = (
    rf.groupby("original_feature", as_index=False)
    ["rf_mean_absolute_shap"].sum()
)

# Average absolute local SHAP contributions across four examples.
if_grouped = (
    if_all.groupby("original_feature", as_index=False)
    ["absolute_shap"].mean()
    .rename(
        columns={"absolute_shap": "if_mean_absolute_local_shap"}
    )
)

comparison = pd.merge(
    rf_grouped,
    if_grouped,
    on="original_feature",
    how="outer"
)

comparison.fillna(0, inplace=True)

comparison["rf_rank"] = (
    comparison["rf_mean_absolute_shap"]
    .rank(ascending=False, method="min")
)

comparison["if_local_rank"] = (
    comparison["if_mean_absolute_local_shap"]
    .rank(ascending=False, method="min")
)

comparison.sort_values(
    "rf_mean_absolute_shap",
    ascending=False,
    inplace=True
)

comparison_path = REPORT_DIR / "model_explainability_comparison.csv"
comparison.to_csv(comparison_path, index=False)

print("Comparison report saved:", comparison_path.name)

print("\n[4/6] Generating Isolation Forest local summary...")

local_summary = (
    if_all.groupby(
        ["record_report", "original_feature"],
        as_index=False
    )["absolute_shap"].sum()
)

local_summary.rename(
    columns={"absolute_shap": "absolute_shap_contribution"},
    inplace=True
)

local_summary_path = (
    REPORT_DIR / "isolation_forest_local_feature_summary.csv"
)

local_summary.to_csv(local_summary_path, index=False)

print("Local summary saved:", local_summary_path.name)

print("\n[5/6] Generating comparison visualization...")

top_features = comparison.sort_values(
    "rf_mean_absolute_shap",
    ascending=False
).head(15)

top_features = top_features.sort_values(
    "rf_mean_absolute_shap",
    ascending=True
)

y = np.arange(len(top_features))
height = 0.38

plt.figure(figsize=(12, 8))

plt.barh(
    y - height / 2,
    top_features["rf_mean_absolute_shap"],
    height,
    label="Random Forest global mean |SHAP|"
)

plt.barh(
    y + height / 2,
    top_features["if_mean_absolute_local_shap"],
    height,
    label="Isolation Forest mean local |SHAP|"
)

plt.yticks(y, top_features["original_feature"])
plt.xlabel("Mean absolute SHAP contribution")
plt.ylabel("Original feature")
plt.title("Random Forest vs Isolation Forest Explainability")
plt.legend()
plt.tight_layout()

chart_path = VISUAL_DIR / "model_explainability_comparison.png"
plt.savefig(chart_path, dpi=150, bbox_inches="tight")
plt.close()

print("Comparison chart saved:", chart_path.name)

print("\n[6/6] Displaying top features...")

print("\nRandom Forest global top 15:")
print(
    rf_grouped.sort_values(
        "rf_mean_absolute_shap",
        ascending=False
    ).head(15).to_string(index=False)
)

print("\nIsolation Forest local top 15:")
print(
    if_grouped.sort_values(
        "if_mean_absolute_local_shap",
        ascending=False
    ).head(15).to_string(index=False)
)

print("\nComparison completed successfully.")

print("\nGenerated reports:")
print("model_explainability_comparison.csv")
print("isolation_forest_local_feature_summary.csv")

print("\nGenerated visualization:")
print("model_explainability_comparison.png")

print(
    "\nIMPORTANT: Random Forest values are global importance "
    "from a 500-record sample. Isolation Forest values are "
    "mean local absolute contributions from four selected records. "
    "They are not directly comparable as equivalent global metrics."
)
