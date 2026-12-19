
"""
Intelligent Customer Support System
ML Model Evaluation

Reconstructs the original held-out test split
from the existing training scripts.

Does not retrain or overwrite saved models.
"""

from pathlib import Path
import hashlib
import json

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "support_tickets_cleaned.csv"
MODEL_DIR = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "evaluation_results"

OUTPUT_DIR.mkdir(exist_ok=True)

CONFIG = {
    "ticket_type": {
        "target": "type",
        "model": "type_classifier.pkl"
    },
    "priority": {
        "target": "priority",
        "model": "priority_classifier.pkl"
    },
    "department": {
        "target": "queue",
        "model": "department_classifier.pkl"
    }
}


# ==========================================
# 2. RECONSTRUCT ORIGINAL SPLIT
# ==========================================

def prepare_test_data(df, target):

    data = df.copy()

    # Same preprocessing as training scripts
    data["subject"] = data["subject"].fillna("")
    data["body"] = data["body"].fillna("")

    data["text"] = (
        data["subject"] + " " + data["body"]
    ).str.strip()

    data = data.dropna(subset=[target])
    data = data[data["text"] != ""]

    X = data["text"]
    y = data[target]

    X_train, X_test, y_train, y_test = (
        train_test_split(
            X,
            y,
            test_size=0.2,
            random_state=42,
            stratify=y
        )
    )

    return X_test, y_test


# ==========================================
# 3. EVALUATE ONE MODEL
# ==========================================

def evaluate_model(df, name, config):

    print("\n" + "=" * 60)
    print(f"EVALUATING: {name.upper()}")
    print("=" * 60)

    model_path = MODEL_DIR / config["model"]
    target = config["target"]

    if not model_path.exists():
        print(f"ERROR: Model not found: {model_path}")
        return None

    if target not in df.columns:
        print(f"ERROR: Target column missing: {target}")
        return None

    model = joblib.load(model_path)

    if not isinstance(model, Pipeline):
        print("ERROR: Saved model is not a Pipeline.")
        return None

    X_test, y_test = prepare_test_data(
        df,
        target
    )

    print(f"Model: {config['model']}")
    print(f"Test samples: {len(X_test)}")

    # Use existing trained model
    y_pred = model.predict(X_test)

    # ======================================
    # 4. PERFORMANCE METRICS
    # ======================================

    accuracy = accuracy_score(y_test, y_pred)

    precision = precision_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0
    )

    recall = recall_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0
    )

    f1 = f1_score(
        y_test,
        y_pred,
        average="weighted",
        zero_division=0
    )

    print("\nMODEL PERFORMANCE")
    print("-" * 40)

    print(f"Accuracy : {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall   : {recall:.4f}")
    print(f"F1-score : {f1:.4f}")

    # ======================================
    # 5. CLASSIFICATION REPORT
    # ======================================

    report = classification_report(
        y_test,
        y_pred,
        zero_division=0
    )

    print("\nCLASSIFICATION REPORT")
    print(report)

    report_file = (
        OUTPUT_DIR /
        f"{name}_classification_report.txt"
    )

    report_file.write_text(
        report,
        encoding="utf-8"
    )

    # ======================================
    # 6. SAVE PREDICTIONS
    # ======================================

    predictions = pd.DataFrame({
        "text": X_test.to_numpy(),
        "actual": y_test.to_numpy(),
        "predicted": y_pred
    })

    predictions["correct"] = (
        predictions["actual"] ==
        predictions["predicted"]
    )

    predictions.to_csv(
        OUTPUT_DIR / f"{name}_predictions.csv",
        index=False
    )

    # ======================================
    # 7. CONFUSION MATRIX
    # ======================================

    labels = list(model.classes_)

    cm = confusion_matrix(
        y_test,
        y_pred,
        labels=labels
    )

    fig, ax = plt.subplots(
        figsize=(max(8, len(labels) * 1.5), 7)
    )

    display = ConfusionMatrixDisplay(
        confusion_matrix=cm,
        display_labels=labels
    )

    display.plot(
        ax=ax,
        cmap="Blues",
        xticks_rotation=45,
        colorbar=False
    )

    ax.set_title(
        f"{name.replace('_', ' ').title()} "
        "Confusion Matrix"
    )

    fig.tight_layout()

    fig.savefig(
        OUTPUT_DIR / f"{name}_confusion_matrix.png",
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)

    return {
        "model": name,
        "test_samples": len(X_test),
        "accuracy": round(accuracy, 4),
        "precision_weighted": round(precision, 4),
        "recall_weighted": round(recall, 4),
        "f1_weighted": round(f1, 4)
    }


# ==========================================
# 8. MAIN
# ==========================================

def main():

    print("=" * 60)
    print("CUSTOMER SUPPORT ML MODEL EVALUATION")
    print("=" * 60)

    if not DATA_PATH.exists():
        print(f"Dataset not found: {DATA_PATH}")
        return

    df = pd.read_csv(DATA_PATH)

    # Dataset fingerprint for reproducibility
    dataset_hash = hashlib.sha256(
        DATA_PATH.read_bytes()
    ).hexdigest()

    metadata = {
        "dataset": DATA_PATH.name,
        "dataset_sha256": dataset_hash,
        "test_size": 0.2,
        "random_state": 42,
        "stratify": "target labels",
        "models": CONFIG,
        "note": (
            "Test splits reconstructed from the "
            "training scripts. Valid as held-out "
            "only if the dataset and saved models "
            "are unchanged since training."
        )
    }

    with open(
        OUTPUT_DIR / "evaluation_metadata.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(metadata, file, indent=4)

    results = []

    for name, config in CONFIG.items():

        result = evaluate_model(
            df,
            name,
            config
        )

        if result is not None:
            results.append(result)

    if results:

        summary = pd.DataFrame(results)

        summary.to_csv(
            OUTPUT_DIR / "evaluation_summary.csv",
            index=False
        )

        print("\n" + "=" * 60)
        print("FINAL EVALUATION SUMMARY")
        print("=" * 60)

        print(summary.to_string(index=False))

        print(
            "\nResults saved in:",
            OUTPUT_DIR
        )

    else:

        print("\nNo models evaluated successfully.")


if __name__ == "__main__":
    main()
