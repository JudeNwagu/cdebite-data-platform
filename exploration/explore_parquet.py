import sys

import pandas as pd

# Show every column instead of hiding the middle ones with "..."
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

file_path = sys.argv[1]
key_column = sys.argv[2]

data = pd.read_parquet(file_path)

print("Rows and columns:", data.shape)
print()
print("Column types:")
print(data.dtypes)
print()
print("First 3 rows:")
print(data.head(3))
print()
print("Missing values per column:")
print(data.isnull().sum())
print()
print(f"Duplicate {key_column} values:", data[key_column].duplicated().sum())
print()

# Timestamps: look at the range and the raw format of a few values
timestamp_columns = ["event_timestamp", "ping_timestamp", "ingested_at", "received_at"]
for column in timestamp_columns:
    if column in data.columns:
        print(column, "-> earliest:", data[column].min(), "| latest:", data[column].max())
        print("   sample values:", data[column].head(3).tolist())
print()

# Text columns where casing or spelling problems would show up
category_columns = ["event_name", "device_platform", "city", "courier_status"]
for column in category_columns:
    if column in data.columns:
        print(f"Values in {column}:")
        print(data[column].value_counts(dropna=False))
        print()

if "event_properties" in data.columns:
    print("Sample event_properties:")
    print(data["event_properties"].head(3).tolist())