
from pathlib import Path
import duckdb

PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "zippto_clean.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

try:
    checks = {
        "Refund linkage": """
            SELECT
                COUNT(*) AS refund_rows,
                COUNT(*) FILTER (
                    WHERE d.order_id IS NOT NULL
                ) AS matched_refunds,
                COUNT(*) FILTER (
                    WHERE d.order_id IS NULL
                ) AS unmatched_refunds
            FROM all_clean_orders r
            LEFT JOIN delivered_orders d
                ON d.order_id = regexp_replace(
                    r.order_id, '-R$', ''
                )
            WHERE r.status = 'REFUNDED'
        """,

        "Refund amount checks": """
            SELECT
                COUNT(*) FILTER (
                    WHERE refund_gmv > 0
                ) AS positive_refund_totals,
                COUNT(*) FILTER (
                    WHERE refund_gmv < 0
                ) AS negative_refund_totals,
                COUNT(*) FILTER (
                    WHERE ABS(refund_gmv) > gmv
                ) AS refunds_above_original_gmv
            FROM delivered_orders
        """,

        "Cost checks": """
            SELECT
                COUNT(*) FILTER (
                    WHERE rider_cost_per_order IS NULL
                ) AS missing_rider_costs,
                COUNT(*) FILTER (
                    WHERE rider_cost_per_order < 0
                ) AS negative_rider_costs,
                COUNT(*) FILTER (
                    WHERE packaging_cost IS NULL
                       OR packaging_cost < 0
                ) AS invalid_packaging_costs
            FROM delivered_orders
        """,

        "Financial summary": """
            SELECT
                COUNT(*) AS delivered_orders,
                ROUND(SUM(gmv), 2) AS gross_gmv,
                ROUND(SUM(refund_gmv), 2) AS refund_gmv,
                ROUND(AVG(cm_before_store_after_refund), 2)
                    AS avg_variable_cm_after_refund,
                ROUND(SUM(cm_before_store_after_refund), 2)
                    AS total_variable_cm_after_refund
            FROM delivered_orders
        """
    }

    for title, query in checks.items():
        print("\n" + "=" * 60)
        print(title)
        print("=" * 60)
        print(con.execute(query).df().to_string(index=False))

finally:
    con.close()
