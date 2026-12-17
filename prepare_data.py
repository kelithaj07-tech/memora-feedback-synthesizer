
import pandas as pd
import os

print("Starting Memora dataset preparation...")

# 1. Read the original Amazon reviews dataset
file_path = "dataset/Reviews.csv"

df = pd.read_csv(
    file_path,
    usecols=[
        "ProductId",
        "Score",
        "Time",
        "Summary",
        "Text"
    ]
)

print("Original reviews loaded:", len(df))

# 2. Remove records without review text
df = df.dropna(subset=["Text"])

# 3. Combine review heading and review text
df["feedback"] = (
    df["Summary"].fillna("").astype(str)
    + ". "
    + df["Text"].astype(str)
)

# 4. Convert Unix timestamp into date
df["date"] = pd.to_datetime(
    df["Time"],
    unit="s",
    errors="coerce"
).dt.strftime("%Y-%m-%d")

# 5. Prepare product and rating
df["product"] = df["ProductId"].astype(str)

df["rating"] = pd.to_numeric(
    df["Score"],
    errors="coerce"
)

# 6. Remove invalid records
df = df.dropna(
    subset=["date", "rating", "feedback"]
)

df = df[df["feedback"].str.strip() != ""]

df = df.drop_duplicates(
    subset=["product", "date", "feedback"]
)

# 7. Select a sample of 500 records
sample_size = min(500, len(df))

df = df.sample(
    n=sample_size,
    random_state=42
)

# 8. Sort by date
df = df.sort_values("date").reset_index(drop=True)

# 9. Keep required columns
final_df = df[
    ["date", "product", "feedback", "rating"]
].copy()

# 10. Create output directory
os.makedirs("data", exist_ok=True)

# 11. Save complete dataset
final_df.to_csv(
    "data/memora_feedback.csv",
    index=False
)

# 12. Divide into older and newer feedback
split = int(len(final_df) * 0.70)

older = final_df.iloc[:split]
newer = final_df.iloc[split:]

older.to_csv(
    "data/older_feedback.csv",
    index=False
)

newer.to_csv(
    "data/newer_feedback.csv",
    index=False
)

# 13. Display results
print("\nDATASET PREPARATION COMPLETED!")
print("--------------------------------")
print("Total reviews:", len(final_df))
print("Older reviews:", len(older))
print("Newer reviews:", len(newer))
print("Date range:", final_df["date"].min(),
      "to", final_df["date"].max())

print("\nSample records:")
print(final_df.head())

print("\nGenerated files:")
print("data/memora_feedback.csv")
print("data/older_feedback.csv")
print("data/newer_feedback.csv")
