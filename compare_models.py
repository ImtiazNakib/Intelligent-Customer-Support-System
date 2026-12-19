
import pandas as pd
import joblib
import os

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.metrics import accuracy_score, f1_score

# Load dataset
df = pd.read_csv("support_tickets_cleaned.csv")

df["subject"] = df["subject"].fillna("")
df["body"] = df["body"].fillna("")

df["text"] = (
    df["subject"] + " " + df["body"]
).str.strip()

# Compare models for three tasks
tasks = {
    "type": "type_classifier.pkl",
    "priority": "priority_classifier.pkl",
    "queue": "department_classifier.pkl"
}

os.makedirs("models", exist_ok=True)

for target, filename in tasks.items():

    print(f"\n===== {target.upper()} CLASSIFICATION =====")

    data = df.dropna(subset=[target])
    data = data[data["text"] != ""]

    X = data["text"]
    y = data[target]

    # Same split used for Logistic Regression
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    # Load previously trained Logistic Regression
    lr_model = joblib.load("models/" + filename)

    lr_pred = lr_model.predict(X_test)

    lr_accuracy = accuracy_score(y_test, lr_pred)
    lr_f1 = f1_score(y_test, lr_pred, average="macro")

    # Train Linear SVM
    svm_model = Pipeline([
        ("tfidf", TfidfVectorizer(
            max_features=10000,
            ngram_range=(1, 2),
            stop_words="english"
        )),
        ("classifier", LinearSVC(
            class_weight="balanced",
            random_state=42
        ))
    ])

    print("Training Linear SVM...")
    svm_model.fit(X_train, y_train)

    svm_pred = svm_model.predict(X_test)

    svm_accuracy = accuracy_score(y_test, svm_pred)
    svm_f1 = f1_score(y_test, svm_pred, average="macro")

    print(f"Logistic Regression Accuracy: {lr_accuracy:.4f}")
    print(f"Logistic Regression Macro F1: {lr_f1:.4f}")

    print(f"Linear SVM Accuracy: {svm_accuracy:.4f}")
    print(f"Linear SVM Macro F1: {svm_f1:.4f}")

    # Save SVM model
    svm_filename = f"models/{target}_svm.pkl"
    joblib.dump(svm_model, svm_filename)

    print(f"SVM model saved: {svm_filename}")

print("\nModel comparison completed!")
