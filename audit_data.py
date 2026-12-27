from pathlib import Path
import pandas as pd

raw_dir = Path("data/raw")

orders = pd.read_csv(raw_dir / "orders.csv")
customers = pd.read_csv(raw_dir / "customers.csv")
stores = pd.read_csv(raw_dir / "stores.csv")
riders = pd.read_csv(raw_dir / "riders.csv")
exp = pd.read_csv(raw_dir / "experiment_assignment.csv")

print("=== 1. RAW ROW COUNTS ===")
print(f"orders: {len(orders):,}")
print(f"customers: {len(customers):,} (unique IDs: {customers['customer_id'].nunique():,})")
print(f"stores: {len(stores):,} (unique IDs: {stores['store_id'].nunique():,})")
print(f"riders: {len(riders):,} (unique IDs: {riders['rider_id'].nunique():,})")
print(f"experiment: {len(exp):,} (unique IDs: {exp['customer_id'].nunique():,})")

print("\n=== 2. ORDER STATUS BREAKDOWN ===")
print(orders["status"].value_counts(dropna=False))

print("\n=== 3. TEST ORDERS (is_test) ===")
print(orders["is_test"].value_counts(dropna=False))
print("\nCross-tab is_test vs status:")
print(pd.crosstab(orders["is_test"], orders["status"]))

print("\n=== 4. CITY SPELLINGS ACROSS ALL TABLES ===")
print("orders['city']:", orders["city"].value_counts(dropna=False).to_dict())
print("customers['city']:", customers["city"].value_counts(dropna=False).to_dict())
print("stores['city']:", stores["city"].value_counts(dropna=False).to_dict())
print("riders['city']:", riders["city"].value_counts(dropna=False).to_dict())

print("\n=== 5. SOURCE_SYSTEM & TIMESTAMP FORMATS ===")
print("source_system counts:")
print(orders["source_system"].value_counts(dropna=False))
orders["ends_with_Z"] = orders["created_at"].str.endswith("Z", na=False)
orders["has_T"] = orders["created_at"].str.contains("T", na=False)
orders["has_offset"] = orders["created_at"].str.contains(r"[+-]\d{2}:?\d{2}$", regex=True, na=False)
print("\nCross-tab source_system vs timestamp patterns:")
print(orders.groupby(["source_system", "ends_with_Z", "has_T", "has_offset"]).size())

print("\n=== 6. DUPLICATE CHECKS ===")
print("Exact full-row duplicates:", orders.duplicated().sum())
print("Duplicate (order_id, status) pairs:", orders.duplicated(subset=["order_id", "status"]).sum())
print("Duplicate order_id overall:", orders.duplicated(subset=["order_id"]).sum())

# Check if any duplicate rows differ only by created_at format or whitespace
dup_ids = orders[orders.duplicated(subset=["order_id", "status"], keep=False)].sort_values(["order_id", "status"])
print("\nSample duplicate (order_id, status) rows (first 6):")
print(dup_ids.head(6).to_string())

print("\n=== 7. REFUND LINKAGE & NEGATIVE VALUES ===")
refunds = orders[orders["status"] == "REFUNDED"]
print(f"Total REFUNDED rows: {len(refunds):,}")
print("Do all REFUNDED order_ids exist in DELIVERED rows?",
      refunds["order_id"].isin(orders[orders["status"] == "DELIVERED"]["order_id"]).value_counts().to_dict())
print("Min/Max GMV for DELIVERED:", orders[orders["status"] == "DELIVERED"]["gmv"].min(), orders[orders["status"] == "DELIVERED"]["gmv"].max())
print("Min/Max GMV for REFUNDED:", refunds["gmv"].min(), refunds["gmv"].max())
print("\nSample REFUNDED rows with their matching original order:")
sample_ref_ids = refunds["order_id"].head(2).tolist()
print(orders[orders["order_id"].isin(sample_ref_ids)].sort_values(["order_id", "status"]).to_string())

print("\n=== 8. STORES & NIGHT ENABLED ===")
print(stores.to_string())

print("\n=== 9. MISSING VALUES IN ALL TABLES ===")

tables = {
    "orders": orders.drop(columns=["ends_with_Z", "has_T", "has_offset"]),
    "customers": customers,
    "stores": stores,
    "riders": riders,
    "experiment": exp
}

for name, df in tables.items():
    print(f"\n{name}:")
    print(df.isnull().sum())


print("\n=== 10. REFUND AMOUNT CHECK ===")

print("Total negative GMV rows:",
      (orders["gmv"] < 0).sum())

print("Total negative GMV:",
      orders.loc[orders["gmv"] < 0, "gmv"].sum())


print("\n=== 11. DUPLICATED DIMENSION IDs ===")

for name, df, col in [
    ("customers", customers, "customer_id"),
    ("stores", stores, "store_id"),
    ("riders", riders, "rider_id"),
    ("experiment", exp, "customer_id")
]:
    print(name, "duplicate IDs:", df[col].duplicated().sum())
