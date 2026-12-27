from pathlib import Path
import duckdb

PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "zippto_clean.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
SELECT
    city,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_gmv), 2) AS refund_gmv,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM delivered_orders
WHERE is_post_launch = TRUE
GROUP BY city
ORDER BY net_gmv DESC;
"""

result = con.execute(query).fetchdf()

print("\n" + "=" * 65)
print("Q2: NET GMV BY CITY SINCE LAUNCH")
print("=" * 65)
print(result.to_string(index=False))
print("=" * 65)

print("\nTOTAL NET GMV:", round(result["net_gmv"].sum(), 2))

con.close()