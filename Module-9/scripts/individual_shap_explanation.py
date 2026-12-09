
from pathlib import Path

import joblib
import shap
import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

MODULE_7 = Path(__file__).resolve().parents[2] / "Module-7"
MODULE_9 = Path(__file__).resolve().parents[2] / "Module-9"

MODEL_PATH = MODULE_7 / "models" / "final_threat_detection_model.pkl"
DATA_PATH = MODULE_7 / "dataset" / "X_test.csv"

REPORT_DIR = MODULE_9 / "reports"
VISUAL_DIR = MODULE_9 / "visualizations"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
VISUAL_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. LOAD MODEL AND DATA
# --------------------------------------------------

print("\n[1/6] Loading model and test data...")

bundle = joblib.load(MODEL_PATH)

model = bundle["model"]
feature_columns = bundle["feature_columns"]
threshold = float(bundle["threshold"])

X_test = pd.read_csv(DATA_PATH)
X_test = X_test[feature_columns]

print("Model loaded:", type(model).__name__)
print("Input records:", len(X_test))
print("Features:", len(feature_columns))
print("Threshold:", threshold)


# --------------------------------------------------
# 3. GENERATE PREDICTIONS
# --------------------------------------------------

print("\n[2/6] Generating model predictions...")

probabilities = model.predict_proba(X_test)[:, 1]

predictions = (probabilities >= threshold).astype(int)

attack_indices = np.where(predictions == 1)[0]
normal_indices = np.where(predictions == 0)[0]

if len(attack_indices) == 0 or len(normal_indices) == 0:
    raise ValueError(
        "Test data must contain at least one predicted attack "
        "and one predicted normal record."
    )

# Select one example from each predicted class.
attack_index = int(attack_indices[0])
normal_index = int(normal_indices[0])

print("Predicted attacks:", len(attack_indices))
print("Predicted normal:", len(normal_indices))

print("Selected attack record:", attack_index)
print("Selected normal record:", normal_index)


# --------------------------------------------------
# 4. CALCULATE SHAP VALUES
# --------------------------------------------------

print("\n[3/6] Calculating individual SHAP explanations...")

explainer = shap.TreeExplainer(model)

selected_indices = [attack_index, normal_index]
selected_data = X_test.iloc[selected_indices]

raw_shap = explainer.shap_values(selected_data)

# Handle SHAP output formats across versions.
if isinstance(raw_shap, list):
    attack_values = raw_shap[1]
    base_value = np.asarray(explainer.expected_value)[1]

elif isinstance(raw_shap, np.ndarray) and raw_shap.ndim == 3:
    attack_values = raw_shap[:, :, 1]
    base_value = np.asarray(explainer.expected_value)[1]

elif isinstance(raw_shap, np.ndarray) and raw_shap.ndim == 2:
    attack_values = raw_shap
    expected = np.asarray(explainer.expected_value)

    if expected.ndim == 0:
        base_value = float(expected)
    else:
        base_value = float(expected[-1])

else:
    raise ValueError(
        f"Unsupported SHAP output format: {type(raw_shap)}"
    )


# --------------------------------------------------
# 5. CREATE INDIVIDUAL EXPLANATIONS
# --------------------------------------------------

print("\n[4/6] Creating individual explanation reports...")


def create_explanation(position, record_index, label):

    values = attack_values[position]
    record = selected_data.iloc[position]

    contributions = pd.DataFrame({
        "feature": feature_columns,
        "feature_value": record.values,
        "shap_value": values,
        "absolute_shap": np.abs(values)
    })

    contributions = contributions.sort_values(
        "absolute_shap",
        ascending=False
    ).reset_index(drop=True)

    contributions.insert(
        0,
        "rank",
        range(1, len(contributions) + 1)
    )

    # Save complete contribution report.
    csv_path = REPORT_DIR / f"{label}_record_{record_index}_shap.csv"
    contributions.to_csv(csv_path, index=False)

    # Save a waterfall visualization.
    explanation = shap.Explanation(
        values=values,
        base_values=base_value,
        data=record.values,
        feature_names=feature_columns
    )

    plt.figure(figsize=(12, 9))

    shap.plots.waterfall(
        explanation,
        max_display=15,
        show=False
    )

    plt.title(
        f"SHAP Explanation - {label.upper()} Record {record_index}"
    )

    plt.tight_layout()

    image_path = VISUAL_DIR / f"{label}_record_{record_index}_waterfall.png"

    plt.savefig(
        image_path,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    probability = float(probabilities[record_index])

    print(f"\n{label.upper()} RECORD")
    print("Record index:", record_index)
    print("Attack probability:", round(probability, 6))
    print("Classification threshold:", threshold)
    print("Top 10 contributing features:")

    print(
        contributions.head(10)[
            ["feature", "feature_value", "shap_value"]
        ].to_string(index=False)
    )

    print("CSV report:", csv_path)
    print("Waterfall plot:", image_path)

    return {
        "record_index": record_index,
        "predicted_label": label,
        "attack_probability": probability,
        "threshold": threshold,
        "csv_report": str(csv_path),
        "waterfall_plot": str(image_path)
    }


# --------------------------------------------------
# 6. GENERATE BOTH EXPLANATIONS
# --------------------------------------------------

attack_result = create_explanation(
    position=0,
    record_index=attack_index,
    label="attack"
)

normal_result = create_explanation(
    position=1,
    record_index=normal_index,
    label="normal"
)

summary = pd.DataFrame([
    attack_result,
    normal_result
])

summary.to_csv(
    REPORT_DIR / "individual_explanation_summary.csv",
    index=False
)

print("\n[6/6] Individual SHAP analysis completed.")
print("Summary report:", REPORT_DIR / "individual_explanation_summary.csv")
print("\nModule 9 individual explainability successful.")
