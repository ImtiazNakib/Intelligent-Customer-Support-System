
import pandas as pd

# Load dataset
df = pd.read_csv("support_tickets.csv")

# Keep English tickets
df = df[df["language"] == "en"].copy()

# Handle missing values
df["subject"] = df["subject"].fillna("")
df["answer"] = df["answer"].fillna("")

# Remove rows missing essential information
df = df.dropna(subset=[
    "body", "type", "priority", "queue"
])

# Remove exact duplicate records
df = df.drop_duplicates()

# Save cleaned dataset
df.to_csv(
    "support_tickets_cleaned.csv",
    index=False
)

print("Cleaned dataset shape:", df.shape)
print("Preprocessing completed!")
