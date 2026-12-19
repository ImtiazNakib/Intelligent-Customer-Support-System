
"""
Intelligent Customer Support System
Logistic Regression vs Linear SVM Evaluation

Evaluates 6 existing trained models:
- Ticket Type: LR vs SVM
- Priority: LR vs SVM
- Department: LR vs SVM

Uses reconstructed 80/20 stratified test splits.
Does not train or overwrite any model.
"""

from pathlib import Path
import hashlib
import json

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report
)


# ==================================================
# 1. FILE PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "support_tickets_cleaned.csv"
MODEL_DIR = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "comparison_results"

OUTPUT_DIR.mkdir(exist_ok=True)


# ==================================================
# 2. MODEL CONFIGURATION
# ==================================================

TASKS = {
    "Ticket Type": {
        "target": "type",
        "lr": "type_classifier.pkl",
        "svm": "type_svm.pkl"
    },
    "Priority": {
        "target": "priority",
        "lr": "priority_classifier.pkl",
        "svm": "priority_svm.pkl"
    },
    "Department": {
        "target": "queue",
        "lr": "department_classifier.pkl",
        "svm": "queue_svm.pkl"
    }
}


# ==================================================
# 3. RECREATE ORIGINAL TEST SPLIT
# ==================================================

def get_test_data(df, target):

    data = df.copy()

    data["subject"] = data["subject"].fillna("")
    data["body"] = data["body"].fillna("")

    data["text"] = (
        data["subject"] + " " + data["body"]
    ).str.strip()

    data = data.dropna(subset=[target])
    data = data[data["text"] != ""]

    X = data["text"]
    y = data[target]

    _, X_test, _, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    return X_test, y_test


# ==================================================
# 4. EVALUATE SAVED MODEL
# ==================================================

def evaluate_model(task, model_type, filename, X_test, y_test):

    model_path = MODEL_DIR / filename

    if not model_path.exists():
        print(f"SKIPPED: {filename} not found.")
        return None

    try:
        model = joblib.load(model_path)
        predictions = model.predict(X_test)

    except Exception as error:
        print(f"ERROR evaluating {filename}: {error}")
        return None

    scores = {
        "Task": task,
        "Model": model_type,
        "Test Samples": len(y_test),
        "Accuracy": accuracy_score(y_test, predictions),
        "Precision": precision_score(
            y_test,
            predictions,
            average="weighted",
            zero_division=0
        ),
        "Recall": recall_score(
            y_test,
            predictions,
            average="weighted",
            zero_division=0
        ),
        "Weighted F1": f1_score(
            y_test,
            predictions,
            average="weighted",
            zero_division=0
        ),
        "Macro F1": f1_score(
            y_test,
            predictions,
            average="macro",
            zero_division=0
        )
    }

    print(
        f"{model_type}: "
        f"Accuracy={scores['Accuracy']:.4f}, "
        f"Weighted F1={scores['Weighted F1']:.4f}, "
        f"Macro F1={scores['Macro F1']:.4f}"
    )

    report = classification_report(
        y_test,
        predictions,
        zero_division=0
    )

    safe_task = task.lower().replace(" ", "_")
    safe_model = model_type.lower().replace(" ", "_")

    report_path = (
        OUTPUT_DIR /
        f"{safe_task}_{safe_model}_report.txt"
    )

    report_path.write_text(
        report,
        encoding="utf-8"
    )

    return scores


# ==================================================
# 5. CREATE COMPARISON CHART
# ==================================================

def create_chart(results_df):

    task_names = list(TASKS.keys())
    metrics = ["Accuracy", "Weighted F1", "Macro F1"]

    x = np.arange(len(task_names))
    width = 0.35

    for metric in metrics:

        lr_scores = []
        svm_scores = []

        for task in task_names:

            lr_row = results_df[
                (results_df["Task"] == task)
                & (results_df["Model"] == "Logistic Regression")
            ]

            svm_row = results_df[
                (results_df["Task"] == task)
                & (results_df["Model"] == "Linear SVM")
            ]

            lr_scores.append(
                lr_row[metric].iloc[0]
                if not lr_row.empty else np.nan
            )

            svm_scores.append(
                svm_row[metric].iloc[0]
                if not svm_row.empty else np.nan
            )

        fig, ax = plt.subplots(figsize=(10, 6))

        bars_lr = ax.bar(
            x - width / 2,
            lr_scores,
            width,
            label="Logistic Regression"
        )

        bars_svm = ax.bar(
            x + width / 2,
            svm_scores,
            width,
            label="Linear SVM"
        )

        ax.set_title(
            f"Logistic Regression vs Linear SVM - {metric}"
        )
        ax.set_xlabel("Classification Task")
        ax.set_ylabel(metric)
        ax.set_xticks(x)
        ax.set_xticklabels(task_names)
        ax.set_ylim(0, 1.05)
        ax.legend()

        for bars in [bars_lr, bars_svm]:
            for bar in bars:
                height = bar.get_height()

                if np.isfinite(height):
                    ax.annotate(
                        f"{height * 100:.1f}%",
                        (
                            bar.get_x() + bar.get_width() / 2,
                            height
                        ),
                        ha="center",
                        va="bottom"
                    )

        fig.tight_layout()

        filename = (
            metric.lower().replace(" ", "_")
            + "_comparison.png"
        )

        fig.savefig(
            OUTPUT_DIR / filename,
            dpi=200,
            bbox_inches="tight"
        )

        plt.close(fig)

        print(f"Chart saved: {filename}")


# ==================================================
# 6. MAIN PROGRAM
# ==================================================

def main():

    print("=" * 65)
    print("LOGISTIC REGRESSION VS LINEAR SVM COMPARISON")
    print("=" * 65)

    if not DATA_PATH.exists():
        print(f"Dataset not found: {DATA_PATH}")
        return

    df = pd.read_csv(DATA_PATH)
    results = []

    for task, config in TASKS.items():

        print("\n" + "=" * 65)
        print(f"EVALUATING: {task.upper()}")
        print("=" * 65)

        X_test, y_test = get_test_data(
            df,
            config["target"]
        )

        print(f"Test samples: {len(y_test)}")

        models = [
            ("Logistic Regression", config["lr"]),
            ("Linear SVM", config["svm"])
        ]

        for model_type, filename in models:

            result = evaluate_model(
                task,
                model_type,
                filename,
                X_test,
                y_test
            )

            if result is not None:
                results.append(result)

    if not results:
        print("\nNo models evaluated successfully.")
        return

    results_df = pd.DataFrame(results)

    results_df.to_csv(
        OUTPUT_DIR / "model_comparison.csv",
        index=False
    )

    print("\n" + "=" * 65)
    print("FINAL MODEL COMPARISON")
    print("=" * 65)

    print(
        results_df.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}"
        )
    )

    print("\nBEST MODEL PER TASK (BY MACRO F1)")
    print("-" * 45)

    for task in TASKS:

        subset = results_df[
            results_df["Task"] == task
        ]

        if subset.empty:
            continue

        best = subset.loc[
            subset["Macro F1"].idxmax()
        ]

        print(
            f"{task}: {best['Model']} "
            f"(Macro F1: {best['Macro F1']:.4f})"
        )

    create_chart(results_df)

    metadata = {
        "dataset": DATA_PATH.name,
        "dataset_sha256": hashlib.sha256(
            DATA_PATH.read_bytes()
        ).hexdigest(),
        "test_size": 0.2,
        "random_state": 42,
        "stratified": True,
        "models_retrained": False,
        "note": (
            "Reconstructed original test splits using "
            "the verified training configurations. "
            "Held-out validity assumes the dataset "
            "and saved models have not changed."
        )
    }

    with open(
        OUTPUT_DIR / "comparison_metadata.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(metadata, file, indent=4)

    print("\nComparison completed successfully!")
    print(f"Results saved in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
