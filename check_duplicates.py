import pandas as pd

orders = pd.read_csv("data/raw/orders.csv")

# Convert timestamps to IST correctly (timezone-safe for Pandas 2.3)
utc_mask = orders["created_at"].str.endswith("Z", na=False)

orders["ts_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

orders.loc[utc_mask, "ts_ist"] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"], utc=True
    ).dt.tz_convert("Asia/Kolkata")
)

orders.loc[~utc_mask, "ts_ist"] = (
    pd.to_datetime(
        orders.loc[~utc_mask, "created_at"]
    ).dt.tz_localize("Asia/Kolkata")
)

# Standardize city names for comparison
city_map = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

orders["city_clean"] = (
    orders["city"].str.strip().str.lower().map(city_map)
)

# Check repeated order IDs by status
repeated = orders[orders.duplicated("order_id", keep=False)]

print("\n=== 1. REPEATED ORDER IDs BY STATUS ===")
print(repeated.groupby("status").size())

print("\nDistinct repeated order IDs:",
      repeated["order_id"].nunique())

# Check if any repeated order_id has conflicting statuses (e.g., DELIVERED vs CANCELLED)
status_conflicts = (repeated.groupby("order_id")["status"].nunique() > 1).sum()
print("Repeated order IDs with conflicting status:", status_conflicts)

# Focus on delivered orders
delivered = orders[orders["status"] == "DELIVERED"].copy()

duplicate_delivered = delivered[
    delivered.duplicated("order_id", keep=False)
]

print("\n=== 2. DELIVERED DUPLICATE SUMMARY ===")
print("Repeated delivered rows:", len(duplicate_delivered))
print("Distinct repeated delivered IDs:",
      duplicate_delivered["order_id"].nunique())

# Compare important fields within each repeated delivered order
check_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_clean",
    "ts_ist",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

differences = (
    duplicate_delivered.groupby("order_id")[check_columns]
    .nunique(dropna=False)
)

conflicts = differences[(differences > 1).any(axis=1)]

print("\n=== 3. CONFLICTING DELIVERED ORDER IDs ===")
print("Number of IDs with conflicting details:", len(conflicts))

print("\nConflict counts by column:")
print((differences > 1).sum())

# Show sample duplicate records
print("\n=== 4. SAMPLE DUPLICATE DELIVERED RECORDS ===")
sample_ids = duplicate_delivered["order_id"].drop_duplicates().head(5)

print(
    duplicate_delivered[
        duplicate_delivered["order_id"].isin(sample_ids)
    ][
        ["order_id", "source_system", "city", "city_clean",
         "created_at", "ts_ist", "gmv", "is_test"]
    ].to_string(index=False)
)

# Check duplicate refund IDs separately
refunds = orders[orders["status"] == "REFUNDED"]

print("\n=== 5. REFUND DUPLICATE CHECK ===")
print("Repeated refund rows:",
      refunds.duplicated("order_id", keep=False).sum())
print("Distinct repeated refund IDs:",
      refunds.loc[
          refunds.duplicated("order_id", keep=False), "order_id"
      ].nunique())
