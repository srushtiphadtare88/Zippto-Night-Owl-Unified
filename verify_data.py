
import pandas as pd

# Load original data
orders = pd.read_csv("data/raw/orders.csv")

# 1. Convert timestamps to IST
utc_mask = orders["created_at"].str.endswith("Z", na=False)

ts_ist = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

ts_ist.loc[utc_mask] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"],
        utc=True
    ).dt.tz_convert("Asia/Kolkata")
)

ts_ist.loc[~utc_mask] = (
    pd.to_datetime(
        orders.loc[~utc_mask, "created_at"]
    ).dt.tz_localize("Asia/Kolkata")
)

orders["ts_ist"] = ts_ist

print("\n=== 1. TIMESTAMP VERIFICATION ===")
print("UTC rows:", utc_mask.sum())
print("IST rows:", (~utc_mask).sum())
print("Missing IST timestamps:", orders["ts_ist"].isna().sum())
print("Min IST:", orders["ts_ist"].min())
print("Max IST:", orders["ts_ist"].max())

# 2. Duplicate order IDs
print("\n=== 2. DUPLICATE ORDER CHECK ===")

print("All repeated order IDs:",
      orders["order_id"].duplicated().sum())

print("Duplicate IDs in test orders:",
      orders.loc[orders["is_test"], "order_id"].duplicated().sum())

print("Duplicate IDs in non-test orders:",
      orders.loc[~orders["is_test"], "order_id"].duplicated().sum())

# 3. Refund linkage
print("\n=== 3. REFUND LINKAGE ===")

orders["base_order_id"] = orders["order_id"].str.replace(
    r"-R$", "", regex=True
)

delivered_ids = set(
    orders.loc[orders["status"] == "DELIVERED", "order_id"]
)

test_ids = set(
    orders.loc[orders["is_test"], "order_id"]
)

refunds = orders[orders["status"] == "REFUNDED"].copy()

print("Total refund rows:", len(refunds))

print(
    "Refunds matching delivered order IDs:",
    refunds["base_order_id"].isin(delivered_ids).sum()
)

print(
    "Refunds matching test order IDs:",
    refunds["base_order_id"].isin(test_ids).sum()
)

print(
    "Unlinked refund rows:",
    (~refunds["base_order_id"].isin(delivered_ids)).sum()
)

print(
    "Duplicate REFUNDED order IDs:",
    refunds["order_id"].duplicated().sum()
)

# 4. Sample refund matching
print("\n=== 4. SAMPLE REFUND MATCHING ===")

sample_ids = refunds["base_order_id"].head(5)

print(
    orders[
        orders["order_id"].isin(sample_ids)
        | orders["order_id"].isin(refunds["order_id"].head(5))
    ][["order_id", "status", "gmv", "ts_ist"]].to_string(index=False)
)

print("\n=== VERIFICATION COMPLETED ===")
