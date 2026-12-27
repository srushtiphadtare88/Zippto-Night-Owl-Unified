
from pathlib import Path
import duckdb

PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "zippto_clean.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

try:
    query = """
        SELECT
            COUNT(*) AS night_orders,

            COUNT(DISTINCT order_date_ist)
                AS night_operating_days,

            ROUND(AVG(gmv), 2)
                AS avg_gmv,

            ROUND(AVG(refund_gmv), 2)
                AS avg_refund_gmv,

            ROUND(AVG(rider_cost_per_order), 2)
                AS avg_rider_cost,

            ROUND(AVG(packaging_cost), 2)
                AS avg_packaging_cost,

            ROUND(AVG(cm_before_store_after_refund), 2)
                AS avg_variable_cm,

            ROUND(SUM(cm_before_store_after_refund), 2)
                AS total_variable_cm

        FROM delivered_orders

        WHERE is_post_launch = TRUE
          AND is_night = TRUE
    """

    print("\nPOST-LAUNCH NIGHT ECONOMICS")
    print("=" * 55)

    print(
        con.execute(query).df().to_string(index=False)
    )

    print("\nSTORE TABLE STRUCTURE")
    print("=" * 55)

    print(
        con.execute("DESCRIBE stores").df().to_string(index=False)
    )

    print("\nSTORE SAMPLE")
    print("=" * 55)

    print(
        con.execute("SELECT * FROM stores LIMIT 5")
        .df()
        .to_string(index=False)
    )

finally:
    con.close()

