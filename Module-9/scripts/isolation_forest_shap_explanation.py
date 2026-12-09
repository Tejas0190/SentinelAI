
from pathlib import Path
import joblib
import pandas as pd
import numpy as np
import shap
import matplotlib.pyplot as plt

MODULE_8 = Path(__file__).resolve().parents[2] / "Module-8"
MODULE_9 = Path(__file__).resolve().parents[2] / "Module-9"

MODEL_PATH = MODULE_8 / "models" / "optimized_isolation_forest.pkl"
PREPROCESSOR_PATH = MODULE_8 / "models" / "optimized_anomaly_preprocessor.pkl"
FEATURES_PATH = MODULE_8 / "dataset" / "testing_features.csv"
RESULTS_PATH = MODULE_8 / "reports" / "final_anomaly_test_results.csv"

REPORT_DIR = MODULE_9 / "reports"
VISUAL_DIR = MODULE_9 / "visualizations"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
VISUAL_DIR.mkdir(parents=True, exist_ok=True)

print("\n[1/7] Loading model and data...")

model = joblib.load(MODEL_PATH)
preprocessor = joblib.load(PREPROCESSOR_PATH)

X = pd.read_csv(FEATURES_PATH)
results = pd.read_csv(RESULTS_PATH)

threshold = float(results["threshold"].iloc[0])

print("Original records:", len(X))
print("Original features:", X.shape[1])
print("Threshold:", threshold)

print("\n[2/7] Transforming data...")

transformed = preprocessor.transform(X)

if hasattr(transformed, "toarray"):
    transformed = transformed.toarray()

transformed = np.asarray(transformed, dtype=float)

feature_names = preprocessor.get_feature_names_out().tolist()

if transformed.shape[1] != model.n_features_in_:
    raise ValueError("Transformed features do not match model input.")

print("Transformed shape:", transformed.shape)
print("Feature names:", len(feature_names))

print("\n[3/7] Selecting representative records...")

selected_indices = {
    "TRUE_NEGATIVE": 0,
    "FALSE_POSITIVE": 1,
    "FALSE_NEGATIVE": 247,
    "TRUE_POSITIVE": 243
}

for category, index in selected_indices.items():
    print(
        category,
        "| Index:", index,
        "| Actual:", results.loc[index, "actual_label"],
        "| Predicted:", results.loc[index, "predicted_label"],
        "| Score:", results.loc[index, "anomaly_score"]
    )

selected_positions = list(selected_indices.values())
X_explain = transformed[selected_positions]

print("\n[4/7] Preparing numerical background data...")

normal_indices = results[
    (results["actual_label"] == 0) &
    (results["predicted_label"] == 0)
].index

background_indices = normal_indices[:20].to_numpy()
background = transformed[background_indices]

print("Background records:", len(background))
print("Background feature count:", background.shape[1])

print("\n[5/7] Calculating SHAP explanations...")

def predict_anomaly_score(data):
    data = np.asarray(data, dtype=float)
    return model.decision_function(data)

masker = shap.maskers.Independent(background)

explainer = shap.PermutationExplainer(
    predict_anomaly_score,
    masker
)

explanations = explainer(
    X_explain,
    max_evals=2 * len(feature_names) + 1
)

print("SHAP calculation completed.")
print("Explanation shape:", explanations.values.shape)

print("\n[6/7] Generating reports and visualizations...")

for position, (category, record_index) in enumerate(
    selected_indices.items()
):
    shap_values = explanations.values[position]
    feature_values = X_explain[position]

    explanation_df = pd.DataFrame({
        "feature": feature_names,
        "transformed_value": feature_values,
        "shap_value": shap_values,
        "absolute_shap": np.abs(shap_values)
    })

    explanation_df.sort_values(
        "absolute_shap",
        ascending=False,
        inplace=True
    )

    report_path = REPORT_DIR / (
        f"isolation_{category.lower()}_record_{record_index}.csv"
    )

    explanation_df.to_csv(report_path, index=False)

    print("\n" + "=" * 55)
    print(category, "- Record", record_index)
    print("Actual label:", results.loc[record_index, "actual_label"])
    print("Predicted label:", results.loc[record_index, "predicted_label"])
    print("Anomaly score:", results.loc[record_index, "anomaly_score"])
    print("\nTop 10 influential features:")
    print(explanation_df.head(10).to_string(index=False))

    base_value = np.asarray(
        explanations.base_values
    ).reshape(-1)[position]

    explanation = shap.Explanation(
        values=shap_values,
        base_values=base_value,
        data=feature_values,
        feature_names=feature_names
    )

    plt.figure(figsize=(11, 7))

    shap.plots.waterfall(
        explanation,
        max_display=12,
        show=False
    )

    plt.title(f"{category} - Record {record_index}")
    plt.tight_layout()

    chart_path = VISUAL_DIR / (
        f"isolation_{category.lower()}_record_{record_index}.png"
    )

    plt.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close()

    print("Report saved:", report_path.name)
    print("Chart saved:", chart_path.name)

print("\n[7/7] Isolation Forest SHAP analysis completed.")

print("\nGenerated:")
print("4 individual CSV reports")
print("4 SHAP waterfall charts")

print("\nModule 9 Isolation Forest explainability successful.")
