
import json
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# 1. CITY STANDARDIZATION
# --------------------------------------------------

CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

LAUNCH_TS = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)


def clean_city(series):
    return (
        series.astype("string")
        .str.strip()
        .str.lower()
        .map(CITY_MAP)
    )


# --------------------------------------------------
# 2. CONVERT TIMESTAMPS INTO IST
# --------------------------------------------------

def parse_ist_timestamps(df):

    raw_ts = df["created_at"].astype("string").str.strip()

    utc_mask = raw_ts.str.endswith("Z", na=False)

    utc_count = int(utc_mask.sum())

    ts_ist = pd.Series(
        pd.NaT,
        index=df.index,
        dtype="datetime64[ns, Asia/Kolkata]"
    )

    # Convert UTC timestamps into IST
    ts_ist.loc[utc_mask] = (
        pd.to_datetime(raw_ts.loc[utc_mask], utc=True)
        .dt.tz_convert("Asia/Kolkata")
    )

    # Naive timestamps are already IST
    ts_ist.loc[~utc_mask] = (
        pd.to_datetime(raw_ts.loc[~utc_mask])
        .dt.tz_localize("Asia/Kolkata")
    )

    return ts_ist, utc_count


# --------------------------------------------------
# 3. MAIN DATA CLEANING FUNCTION
# --------------------------------------------------

def run_cleaning(
    raw_dir=Path("data/raw"),
    processed_dir=Path("data/processed")
):

    processed_dir.mkdir(parents=True, exist_ok=True)

    # Read raw files
    orders_raw = pd.read_csv(raw_dir / "orders.csv")

    experiment = pd.read_csv(
        raw_dir / "experiment_assignment.csv"
    )

    rider_costs = pd.read_csv(
        raw_dir / "cost_rider_by_hour.csv"
    )

    cost_sheet = json.loads(
        (raw_dir / "cost_sheet.json").read_text(
            encoding="utf-8"
        )
    )

    audit_stats = {
        "raw_rows": len(orders_raw)
    }

    orders = orders_raw.copy()

    # --------------------------------------------------
    # STEP 1: TIMESTAMP CONVERSION
    # --------------------------------------------------

    orders["created_at_ist"], audit_stats["raw_utc_rows"] = (
        parse_ist_timestamps(orders)
    )

    assert orders["created_at_ist"].isna().sum() == 0

    # --------------------------------------------------
    # STEP 2: CITY STANDARDIZATION
    # --------------------------------------------------

    orders["city"] = clean_city(orders["city"])

    assert orders["city"].isna().sum() == 0, (
        "Unmapped city found!"
    )

    # --------------------------------------------------
    # STEP 3: REMOVE DUPLICATE ORDER IDs
    # --------------------------------------------------

    # Prefer app records when duplicate copies exist
    orders["source_priority"] = (
        orders["source_system"]
        .map({"app": 0, "legacy_pos": 1})
        .fillna(2)
    )

    orders = orders.sort_values(
        ["order_id", "source_priority"],
        kind="stable"
    )

    duplicate_count = int(
        orders["order_id"].duplicated().sum()
    )

    audit_stats["duplicates_removed"] = duplicate_count

    orders = orders.drop_duplicates(
        subset=["order_id"],
        keep="first"
    ).copy()

    orders = orders.drop(
        columns=["source_priority"]
    ).reset_index(drop=True)

    # --------------------------------------------------
    # STEP 4: REMOVE TEST ORDERS
    # --------------------------------------------------

    test_count = int(orders["is_test"].sum())

    audit_stats["test_orders_removed_after_dedup"] = (
        test_count
    )

    orders = orders[
        ~orders["is_test"]
    ].copy().reset_index(drop=True)

    # --------------------------------------------------
    # STEP 5: CREATE TIME FEATURES
    # --------------------------------------------------

    orders["order_date_ist"] = (
        orders["created_at_ist"].dt.date
    )

    orders["order_hour_ist"] = (
        orders["created_at_ist"].dt.hour
    )

    # Night means 12 AM to before 4 AM IST
    orders["is_night"] = (
        orders["order_hour_ist"].between(0, 3)
    )

    # Identify orders placed after launch
    orders["is_post_launch"] = (
        orders["created_at_ist"] >= LAUNCH_TS
    )

    # Week number from the beginning of the dataset
    dataset_start = pd.Timestamp(
        "2026-08-03 00:00:00",
        tz="Asia/Kolkata"
    )

    orders["week_num"] = (
        (
            orders["created_at_ist"] - dataset_start
        ).dt.days // 7
    ) + 1

    # --------------------------------------------------
    # STEP 6: SEPARATE ORDER TYPES
    # --------------------------------------------------

    delivered = orders[
        orders["status"] == "DELIVERED"
    ].copy()

    cancelled = orders[
        orders["status"] == "CANCELLED"
    ].copy()

    refunds = orders[
        orders["status"] == "REFUNDED"
    ].copy()

    # --------------------------------------------------
    # STEP 7: LINK REFUNDS TO ORIGINAL ORDERS
    # --------------------------------------------------

    refunds["base_order_id"] = (
        refunds["order_id"]
        .str.replace(r"-R$", "", regex=True)
    )

    refund_agg = (
        refunds.groupby(
            "base_order_id",
            as_index=False
        )["gmv"]
        .sum()
        .rename(
            columns={
                "base_order_id": "order_id",
                "gmv": "refund_gmv"
            }
        )
    )

    delivered = delivered.merge(
        refund_agg,
        on="order_id",
        how="left",
        validate="one_to_one"
    )

    delivered["refund_gmv"] = (
        delivered["refund_gmv"].fillna(0.0)
    )

    delivered["is_refunded"] = (
        delivered["refund_gmv"] < 0
    )

    delivered["net_gmv"] = (
        delivered["gmv"] + delivered["refund_gmv"]
    )

    # Refunds inherit the original order's date,
    # city and night/day classification.

    # --------------------------------------------------
    # STEP 8: ON-TIME DELIVERY
    # --------------------------------------------------

    delivered["is_on_time"] = (
        delivered["delivered_minutes"]
        <= delivered["promised_minutes"]
    )

    # --------------------------------------------------
    # STEP 9: ADD RIDER COSTS
    # --------------------------------------------------

    delivered = delivered.merge(
        rider_costs.rename(
            columns={"hour": "order_hour_ist"}
        ),
        on="order_hour_ist",
        how="left",
        validate="many_to_one"
    )

    assert delivered["rider_cost_per_order"].isna().sum() == 0, (
        "Missing rider costs. Check cost_rider_by_hour.csv."
    )

    # --------------------------------------------------
    # STEP 10: CALCULATE UNIT ECONOMICS
    # --------------------------------------------------

    gross_margin_rate = (
        cost_sheet["gross_margin_on_goods"]
    )

    packaging_cost = (
        cost_sheet["packaging_cost_per_order"]
    )

    delivered["net_revenue_gross"] = (
        gross_margin_rate
        * (delivered["gmv"] - delivered["discount"])
        + delivered["delivery_fee"]
    )

    delivered["net_revenue_after_refund"] = (
        gross_margin_rate
        * (delivered["net_gmv"] - delivered["discount"])
        + delivered["delivery_fee"]
    )

    delivered["packaging_cost"] = packaging_cost

    delivered["cm_before_store_gross"] = (
        delivered["net_revenue_gross"]
        - delivered["rider_cost_per_order"]
        - delivered["packaging_cost"]
    )

    delivered["cm_before_store_after_refund"] = (
        delivered["net_revenue_after_refund"]
        - delivered["rider_cost_per_order"]
        - delivered["packaging_cost"]
    )

    # Fixed night store costs will be allocated
    # separately during the unit economics analysis.

    # --------------------------------------------------
    # STEP 11: ADD EXPERIMENT GROUP
    # --------------------------------------------------

    delivered = delivered.merge(
        experiment[
            ["customer_id", "experiment_group", "assigned_at"]
        ],
        on="customer_id",
        how="left",
        validate="many_to_one"
    )

    assert delivered["experiment_group"].notna().all(), (
        "Some customers have no experiment assignment."
    )

    # --------------------------------------------------
    # STEP 12: AUDIT STATISTICS
    # --------------------------------------------------

    audit_stats["clean_delivered_all_weeks"] = len(
        delivered
    )

    audit_stats["clean_cancelled_all_weeks"] = len(
        cancelled
    )

    audit_stats["clean_refund_rows_all_weeks"] = len(
        refunds
    )

    audit_stats["clean_all_order_rows"] = len(
        orders
    )

    # --------------------------------------------------
    # STEP 13: SAVE CLEANED DATA
    # --------------------------------------------------

    delivered.to_parquet(
        processed_dir / "delivered_orders.parquet",
        index=False
    )

    orders.to_parquet(
        processed_dir / "all_clean_orders.parquet",
        index=False
    )

    return audit_stats


# --------------------------------------------------
# 14. RUN PROGRAM
# --------------------------------------------------

if __name__ == "__main__":

    stats = run_cleaning()

    print("\n========== DATA CLEANING REPORT ==========\n")

    for key, value in stats.items():
        print(f"{key}: {value:,}")

    print("\nCleaned files saved successfully!")
