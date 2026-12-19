
import pandas as pd
import os
import joblib

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# 1. Load cleaned dataset
df = pd.read_csv("support_tickets_cleaned.csv")

# 2. Prepare text input
df["subject"] = df["subject"].fillna("")
df["body"] = df["body"].fillna("")

df["text"] = (
    df["subject"] + " " + df["body"]
).str.strip()

# 3. Remove empty text and missing labels
df = df.dropna(subset=["queue"])
df = df[df["text"] != ""]

# 4. Select input and target
X = df["text"]
y = df["queue"]

# 5. Split dataset: 80% training, 20% testing
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# 6. Create TF-IDF + Logistic Regression model
model = Pipeline([
    ("tfidf", TfidfVectorizer(
        max_features=10000,
        ngram_range=(1, 2),
        stop_words="english"
    )),
    ("classifier", LogisticRegression(
        max_iter=1000,
        class_weight="balanced"
    ))
])

# 7. Train the model
print("Department model training started...")
model.fit(X_train, y_train)

# 8. Make predictions
y_pred = model.predict(X_test)

# 9. Evaluate performance
print("\nAccuracy:", accuracy_score(y_test, y_pred))

print("\nClassification Report:")
print(classification_report(
    y_test,
    y_pred,
    zero_division=0
))

print("\nClass order:", model.classes_)

print("\nConfusion Matrix:")
print(confusion_matrix(
    y_test,
    y_pred,
    labels=model.classes_
))

# 10. Save the trained model
os.makedirs("models", exist_ok=True)

joblib.dump(
    model,
    "models/department_classifier.pkl"
)

print("\nDepartment model saved successfully!")
