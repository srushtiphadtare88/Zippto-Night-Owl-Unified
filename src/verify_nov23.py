from pathlib import Path
import duckdb

PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "zippto_clean.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

query = """
SELECT
    CAST(r.created_at_ist AS DATE) AS refund_date,
    CAST(d.created_at_ist AS DATE) AS original_order_date,
    COUNT(*) AS refund_rows,
    COUNT(DISTINCT d.order_id) AS matched_orders
FROM all_clean_orders r
JOIN delivered_orders d
    ON REGEXP_REPLACE(r.order_id, '-R$', '') = d.order_id
WHERE CAST(r.created_at_ist AS DATE) = DATE '2026-11-23'
  AND r.status = 'REFUNDED'
GROUP BY 1, 2;
"""

print(con.execute(query).fetchdf().to_string(index=False))

con.close()