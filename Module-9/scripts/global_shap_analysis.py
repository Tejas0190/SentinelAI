
from pathlib import Path

import joblib
import shap
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

MODULE_7 = Path(__file__).resolve().parents[2] / "Module-7"
MODULE_9 = Path(__file__).resolve().parents[2] / "Module-9"

MODEL_PATH = MODULE_7 / "models" / "final_threat_detection_model.pkl"
DATA_PATH = MODULE_7 / "dataset" / "X_test.csv"

REPORT_DIR = MODULE_9 / "reports"
VISUAL_DIR = MODULE_9 / "visualizations"

SAMPLE_SIZE = 100
RANDOM_STATE = 42

REPORT_DIR.mkdir(parents=True, exist_ok=True)
VISUAL_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. LOAD MODEL
# --------------------------------------------------

print("\n[1/6] Loading Module 7 model...")

bundle = joblib.load(MODEL_PATH)

model = bundle["model"]
feature_columns = bundle["feature_columns"]

print("Model:", type(model).__name__)
print("Features:", len(feature_columns))
print("Classification threshold:", bundle["threshold"])


# --------------------------------------------------
# 3. LOAD TEST DATA
# --------------------------------------------------

print("\n[2/6] Loading test dataset...")

X_test = pd.read_csv(DATA_PATH)

missing_features = [
    col for col in feature_columns if col not in X_test.columns
]

if missing_features:
    raise ValueError(
        f"Missing model features in test dataset: {missing_features}"
    )

X_test = X_test[feature_columns]

if len(X_test) > SAMPLE_SIZE:
    X_sample = X_test.sample(
        n=SAMPLE_SIZE,
        random_state=RANDOM_STATE
    )
else:
    X_sample = X_test.copy()

print("Records selected:", len(X_sample))
print("Input shape:", X_sample.shape)


# --------------------------------------------------
# 4. CALCULATE SHAP VALUES
# --------------------------------------------------

print("\n[3/6] Creating SHAP TreeExplainer...")

explainer = shap.TreeExplainer(model)

print("Calculating SHAP values...")

shap_values = explainer.shap_values(X_sample)

# Binary classification: select class 1 (attack).
if isinstance(shap_values, list):
    attack_shap_values = shap_values[1]
else:
    if shap_values.ndim == 3:
        attack_shap_values = shap_values[:, :, 1]
    elif shap_values.ndim == 2:
        attack_shap_values = shap_values
    else:
        raise ValueError(
            f"Unexpected SHAP output dimensions: {shap_values.shape}"
        )

print("SHAP output shape:", attack_shap_values.shape)


# --------------------------------------------------
# 5. GENERATE GLOBAL FEATURE IMPORTANCE
# --------------------------------------------------

print("\n[4/6] Calculating global feature importance...")

importance = pd.DataFrame({
    "feature": feature_columns,
    "mean_absolute_shap": abs(attack_shap_values).mean(axis=0),
    "mean_shap": attack_shap_values.mean(axis=0)
})

importance = importance.sort_values(
    by="mean_absolute_shap",
    ascending=False
).reset_index(drop=True)

importance.insert(
    0,
    "rank",
    range(1, len(importance) + 1)
)

csv_path = REPORT_DIR / "global_shap_feature_importance.csv"

importance.to_csv(csv_path, index=False)

print("\nTop 20 influential features:")
print(importance.head(20).to_string(index=False))


# --------------------------------------------------
# 6. GENERATE VISUALIZATIONS
# --------------------------------------------------

print("\n[5/6] Generating SHAP visualizations...")

# Global SHAP bar chart
plt.figure(figsize=(12, 9))

top_features = importance.head(20).sort_values(
    "mean_absolute_shap",
    ascending=True
)

plt.barh(
    top_features["feature"],
    top_features["mean_absolute_shap"]
)

plt.xlabel("Mean Absolute SHAP Value")
plt.ylabel("Network Feature")
plt.title("Top 20 Global SHAP Features - Attack Classification")
plt.tight_layout()

bar_path = VISUAL_DIR / "global_shap_bar.png"
plt.savefig(bar_path, dpi=300, bbox_inches="tight")
plt.close()


# SHAP summary plot
plt.figure(figsize=(12, 9))

shap.summary_plot(
    attack_shap_values,
    X_sample,
    feature_names=feature_columns,
    max_display=20,
    show=False
)

plt.title("SHAP Summary - Attack Classification")
plt.tight_layout()

summary_path = VISUAL_DIR / "global_shap_summary.png"
plt.savefig(summary_path, dpi=300, bbox_inches="tight")
plt.close()


# --------------------------------------------------
# 7. FINAL SUMMARY
# --------------------------------------------------

print("\n[6/6] Global SHAP analysis completed.")

print("\nGenerated files:")
print("CSV report:", csv_path)
print("Feature importance chart:", bar_path)
print("SHAP summary chart:", summary_path)

print("\nTop 5 influential features:")

for _, row in importance.head(5).iterrows():
    print(
        f"{int(row['rank'])}. {row['feature']} "
        f"| Mean absolute SHAP: {row['mean_absolute_shap']:.6f}"
    )

print("\nModule 9 global explainability analysis successful.")
