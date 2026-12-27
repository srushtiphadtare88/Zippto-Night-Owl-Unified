from pathlib import Path
import duckdb

con = duckdb.connect(
    str(Path("data/zippto_clean.duckdb")),
    read_only=True
)

print("=== CALENDAR NIGHT CHECK ===")
print(con.execute("""
    SELECT
        MIN(order_date_ist) AS first_night,
        MAX(order_date_ist) AS last_night,
        COUNT(DISTINCT order_date_ist) AS dates_with_night_orders
    FROM delivered_orders
    WHERE is_post_launch AND is_night
""").df().to_string(index=False))

print("\n=== REFUND CHECK ===")
print(con.execute("""
    SELECT
        COUNT(*) AS refunded_orders,
        ROUND(SUM(gmv), 2) AS original_gmv,
        ROUND(SUM(refund_gmv), 2) AS refund_gmv,
        ROUND(AVG(gmv), 2) AS average_original_gmv,
        ROUND(AVG(ABS(refund_gmv)), 2) AS average_refund_amount,
        ROUND(SUM(ABS(refund_gmv)) / NULLIF(SUM(gmv), 0) * 100, 2)
            AS refund_percentage
    FROM delivered_orders
    WHERE refund_gmv < 0
""").df().to_string(index=False))

print("\n=== NIGHT-ENABLED STORES ===")
print(con.execute("""
    SELECT city, COUNT(*) AS night_enabled_stores
    FROM stores
    WHERE night_enabled = TRUE
    GROUP BY city
    ORDER BY city
""").df().to_string(index=False))

print("\n=== SAMPLE REFUND RECORDS ===")
print(con.execute("""
    SELECT
        r.order_id AS refund_id,
        r.gmv AS refund_gmv,
        r.discount AS refund_discount,
        r.delivery_fee AS refund_delivery_fee,
        p.order_id AS original_order_id,
        p.gmv AS original_gmv,
        p.discount AS original_discount,
        p.delivery_fee AS original_delivery_fee,
        p.city,
        p.is_night
    FROM all_clean_orders r
    JOIN all_clean_orders p
      ON p.order_id = regexp_replace(r.order_id, '-R$', '')
    WHERE r.status = 'REFUNDED'
    LIMIT 10
""").df().to_string(index=False))

print("\n=== 2026-11-23 ORDERS CHECK ===")
print(con.execute("""
    SELECT status, is_night, COUNT(*) AS rows, MIN(created_at_ist) AS min_ts, MAX(created_at_ist) AS max_ts
    FROM all_clean_orders
    WHERE order_date_ist = DATE '2026-11-23'
    GROUP BY status, is_night
""").df().to_string(index=False))


print("\n=== REFUND DISCOUNT AND DELIVERY FEE CHECK ===")
print(con.execute("""
    SELECT
        COUNT(*) AS refund_rows,
        SUM(CASE WHEN discount != 0 THEN 1 ELSE 0 END)
            AS refunds_with_discount,
        SUM(CASE WHEN delivery_fee != 0 THEN 1 ELSE 0 END)
            AS refunds_with_delivery_fee,
        ROUND(SUM(discount), 2) AS total_refund_discount,
        ROUND(SUM(delivery_fee), 2) AS total_refund_delivery_fee
    FROM all_clean_orders
    WHERE status = 'REFUNDED'
""").df().to_string(index=False))

print("\n=== DATE CONSISTENCY CHECK ===")
print(con.execute("""
    SELECT
        order_id,
        status,
        created_at_ist,
        order_date_ist,
        CAST(created_at_ist AS DATE) AS actual_timestamp_date,
        is_night
    FROM all_clean_orders
    WHERE order_date_ist = DATE '2026-11-23'
    LIMIT 10
""").df().to_string(index=False))
con.close()