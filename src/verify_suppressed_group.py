
import duckdb

connection = duckdb.connect(
    "data/zippto_clean.duckdb",
    read_only=True
)

query = """
SELECT
    COUNT(*) AS orders,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    ROUND(
        SUM(cm_before_store_after_refund), 2
    ) AS variable_cm
FROM delivered_orders
WHERE
    city = 'Hyderabad'
    AND week_num = 2
    AND order_hour_ist = 6
    AND experiment_group = 'control'
"""

result = connection.execute(query).fetchdf()

print("\nSUPPRESSED GROUP DETAILS:")
print(result.to_string(index=False))

connection.close()
