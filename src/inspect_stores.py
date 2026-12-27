
import duckdb

con = duckdb.connect(
    "data/zippto_clean.duckdb",
    read_only=True
)

query = """
SELECT
    city,
    COUNT(*) AS total_stores,
    SUM(
        CASE WHEN night_enabled THEN 1 ELSE 0 END
    ) AS night_enabled_stores
FROM stores
GROUP BY city
ORDER BY city
"""

print("\nSTORE SUMMARY:")
print(con.execute(query).fetchdf().to_string(index=False))

con.close()
