
from pathlib import Path
import duckdb

PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "zippto_clean.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

try:
    print("\n========================================")
    print("NIGHT-ENABLED STORES BY CITY")
    print("========================================")

    query = """
        SELECT
            city,
            COUNT(*) FILTER (
                WHERE night_enabled = TRUE
            ) AS night_enabled_stores
        FROM stores
        GROUP BY city
        ORDER BY city
    """

    print(con.execute(query).df().to_string(index=False))

    print("\n========================================")
    print("TOTAL NIGHT-ENABLED STORES")
    print("========================================")

    total = con.execute("""
        SELECT COUNT(*)
        FROM stores
        WHERE night_enabled = TRUE
    """).fetchone()[0]

    print(f"Total: {total}")

    print("\n========================================")
    print("FIXED NIGHT STORE COST")
    print("========================================")

    nights = 56
    cost_per_store_per_night = 2300
    night_orders = 29343

    total_cost = total * cost_per_store_per_night * nights
    cost_per_order = total_cost / night_orders

    print(f"Stores: {total}")
    print(f"Operating nights: {nights}")
    print(f"Cost per store/night: Rs. {cost_per_store_per_night:,.2f}")
    print(f"Total fixed cost: Rs. {total_cost:,.2f}")
    print(f"Fixed cost per night order: Rs. {cost_per_order:,.2f}")

finally:
    con.close()
