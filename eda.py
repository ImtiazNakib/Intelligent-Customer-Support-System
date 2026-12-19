
import pandas as pd
import matplotlib.pyplot as plt

# Load cleaned dataset
df = pd.read_csv("support_tickets_cleaned.csv")

# 1. Dataset overview
print("Dataset Shape:", df.shape)
print("\nColumn Names:")
print(df.columns.tolist())

# 2. Missing values
print("\nMissing Values:")
print(df.isnull().sum())

# 3. Ticket type distribution
print("\nTicket Types:")
print(df["type"].value_counts())

# 4. Priority distribution
print("\nPriority Levels:")
print(df["priority"].value_counts())

# 5. Department distribution
print("\nSupport Departments:")
print(df["queue"].value_counts())

# 6. Customer message lengths
df["message_length"] = df["body"].fillna("").str.len()

print("\nMessage Length Statistics:")
print(df["message_length"].describe())

# 7. Create charts
columns = ["type", "priority", "queue"]

for column in columns:
    plt.figure(figsize=(10, 5))
    df[column].value_counts().plot(kind="bar")
    plt.title(f"{column.capitalize()} Distribution")
    plt.xlabel(column.capitalize())
    plt.ylabel("Number of Tickets")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.show()

# 8. Message length histogram
plt.figure(figsize=(10, 5))
df["message_length"].hist(bins=30)
plt.title("Customer Message Length Distribution")
plt.xlabel("Number of Characters")
plt.ylabel("Number of Tickets")
plt.tight_layout()
plt.show()

print("\nEDA completed successfully!")
