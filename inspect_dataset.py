
import json
from pathlib import Path
import pandas as pd

raw_dir = Path("data/raw")

print("\n========== README ==========")
print((raw_dir / "README.md").read_text(encoding="utf-8"))

print("\n========== COST SHEET ==========")
with open(raw_dir / "cost_sheet.json", encoding="utf-8") as file:
    print(json.dumps(json.load(file), indent=4))

csv_files = [
    "cost_rider_by_hour.csv",
    "stores.csv",
    "riders.csv",
    "customers.csv",
    "experiment_assignment.csv",
    "orders.csv"
]

for filename in csv_files:
    filepath = raw_dir / filename
    print(f"\n========== {filename} ==========")

    df = pd.read_csv(filepath)

    print("Rows:", f"{len(df):,}")
    print("Columns:", len(df.columns))
    print("\nColumn names:")
    print(df.columns.tolist())
    print("\nData types:")
    print(df.dtypes)
    print("\nFirst 3 records:")
    print(df.head(3).to_string(index=False))
    print("\nMissing values:")
    print(df.isnull().sum())
