
-- ============================================================
-- ZIPPTO NIGHT OWL
-- FINAL REPORT VALIDATION QUERIES
-- Database: data/zippto_clean.duckdb
-- SQL dialect: DuckDB
--
-- Business definitions:
-- Night: 00:00-03:59 IST
-- Launch: 28 September 2026
-- Analysis end: 22 November 2026
-- Gross margin on goods: 22%
-- Packaging cost: Rs. 7 per order
-- Night rider cost: Rs. 58 per order
-- Fixed store cost: Rs. 2,300 per enabled store per night
-- Night-enabled stores: 16
-- Analysis nights: 56
-- ============================================================


-- ------------------------------------------------------------
-- QUERY 1: TOTAL CLEANED DELIVERED ORDERS (REPORT Q1)
-- Expected: 316,981
-- ------------------------------------------------------------

SELECT
    COUNT(*) AS total_delivered_orders
FROM delivered_orders;


-- ------------------------------------------------------------
-- QUERY 2: NET GMV BY CITY SINCE LAUNCH (REPORT Q2)
-- ------------------------------------------------------------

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


-- ------------------------------------------------------------
-- QUERY 3: NIGHT ORDER SHARE SINCE LAUNCH (REPORT Q3)
-- Expected: 29,343 night orders; 16.89%
-- ------------------------------------------------------------

SELECT
    COUNT(*) AS total_post_launch_orders,
    COUNT(*) FILTER (WHERE is_night = TRUE) AS night_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE is_night = TRUE)
        / COUNT(*),
        2
    ) AS night_order_share_pct
FROM delivered_orders
WHERE is_post_launch = TRUE;


-- ------------------------------------------------------------
-- QUERY 4: NIGHT VS DAY AVERAGE ORDER VALUE (REPORT Q4)
-- ------------------------------------------------------------

SELECT
    CASE
        WHEN is_night THEN 'Night'
        ELSE 'Day'
    END AS period,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM delivered_orders
WHERE is_post_launch = TRUE
GROUP BY is_night
ORDER BY is_night DESC;


-- ------------------------------------------------------------
-- QUERY 5: ON-TIME DELIVERY RATE (REPORT Q5)
-- ------------------------------------------------------------

SELECT
    CASE
        WHEN is_night THEN 'Night'
        ELSE 'Day'
    END AS period,
    COUNT(*) AS orders,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE is_on_time = TRUE)
        / COUNT(*),
        2
    ) AS on_time_delivery_pct
FROM delivered_orders
WHERE is_post_launch = TRUE
GROUP BY is_night
ORDER BY is_night DESC;


-- ------------------------------------------------------------
-- QUERY 6: NIGHT VS DAY CONTRIBUTION (REPORT Q6)
-- Night contribution includes allocated fixed store cost.
-- Day contribution uses variable contribution.
-- ------------------------------------------------------------

WITH night_totals AS (
    SELECT
        COUNT(*) AS night_orders
    FROM delivered_orders
    WHERE is_post_launch = TRUE
      AND is_night = TRUE
),
fixed_cost AS (
    SELECT
        16 * 2300.0 * 56 AS total_night_fixed_cost
),
contribution AS (
    SELECT
        CASE
            WHEN is_night THEN 'Night'
            ELSE 'Day'
        END AS period,
        COUNT(*) AS orders,
        AVG(cm_before_store_after_refund)
            AS variable_cm_per_order
    FROM delivered_orders
    WHERE is_post_launch = TRUE
    GROUP BY is_night
)
SELECT
    c.period,
    c.orders,
    ROUND(c.variable_cm_per_order, 2)
        AS variable_cm_per_order,
    ROUND(
        CASE
            WHEN c.period = 'Night'
            THEN c.variable_cm_per_order
                 - f.total_night_fixed_cost / n.night_orders
            ELSE c.variable_cm_per_order
        END,
        2
    ) AS final_cm_per_order
FROM contribution c
CROSS JOIN night_totals n
CROSS JOIN fixed_cost f
ORDER BY c.period;


-- ------------------------------------------------------------
-- QUERY 7: CITY-WISE NIGHT CONTRIBUTION (REPORT Q7)
-- ------------------------------------------------------------



WITH city_contribution AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        AVG(cm_before_store_after_refund)
            AS variable_cm_per_order
    FROM delivered_orders
    WHERE is_post_launch = TRUE
      AND is_night = TRUE
    GROUP BY city
)
SELECT
    city,
    night_orders,
    ROUND(variable_cm_per_order, 2)
        AS variable_cm_per_order,
    ROUND(
        variable_cm_per_order
        - (4 * 2300.0 * 56) / night_orders,
        2
    ) AS final_cm_per_order
FROM city_contribution
ORDER BY final_cm_per_order DESC;
-- ------------------------------------------------------------
-- QUERY 8: NIGHT REPEAT CUSTOMER RATE (REPORT Q8)
-- Expected: 8,968 buyers; 7,687 repeat buyers; 85.72%
-- ------------------------------------------------------------

WITH night_customers AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_post_launch = TRUE
      AND is_night = TRUE
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_buyers,
    COUNT(*) FILTER (
        WHERE night_order_count >= 2
    ) AS repeat_night_buyers,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_order_count >= 2
        ) / COUNT(*),
        2
    ) AS repeat_customer_rate_pct
FROM night_customers;


-- ------------------------------------------------------------
-- QUERY 9: NIGHT VS DAY REFUND VALUE RATE (REPORT Q9)
-- ------------------------------------------------------------
-- QUERY 9: NIGHT VS DAY REFUND VALUE RATE

SELECT
    CASE
        WHEN is_night THEN 'Night'
        ELSE 'Day'
    END AS period,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(ABS(refund_gmv)), 2) AS refund_amount,
    ROUND(
        100.0 * SUM(ABS(refund_gmv))
        / NULLIF(SUM(gmv), 0),
        2
    ) AS refund_value_rate_pct
FROM delivered_orders
WHERE is_post_launch = TRUE
GROUP BY is_night
ORDER BY is_night DESC;

-- ------------------------------------------------------------
-- OFFICIAL Q10: DUPLICATE ORDER ROWS REMOVED
-- Expected: 3,702
-- ------------------------------------------------------------

SELECT
    COUNT(*) - COUNT(DISTINCT order_id)
        AS duplicate_rows_removed
FROM read_csv_auto('data/raw/orders.csv');


-- ------------------------------------------------------------
-- OFFICIAL Q11: RAW ROWS WITH UTC TIMESTAMPS
-- Expected: 102,224
-- ------------------------------------------------------------

SELECT
    COUNT(*) FILTER (
        WHERE ends_with(
            TRIM(created_at),
            'Z'
        )
    ) AS raw_utc_timestamp_rows
FROM read_csv(
    'data/raw/orders.csv',
    all_varchar = TRUE
);




-- ------------------------------------------------------------
-- OFFICIAL Q12: FREE-DELIVERY EXPERIMENT
-- Expected:
-- Control: 0.6501 night orders per assigned user
-- Free delivery: 0.7467
-- Lift: approximately 14.85%
-- ------------------------------------------------------------

WITH night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_post_launch = TRUE
      AND is_night = TRUE
    GROUP BY customer_id
),
group_metrics AS (
    SELECT
        a.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(n.night_order_count, 0))
            AS total_night_orders,
        AVG(COALESCE(n.night_order_count, 0))
            AS night_orders_per_user
    FROM experiment_assignment a
    LEFT JOIN night_orders n
        ON a.customer_id = n.customer_id
    GROUP BY a.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(night_orders_per_user, 4)
        AS night_orders_per_assigned_user,
    ROUND(
        100.0 * (
            MAX(CASE
                WHEN experiment_group = 'free_delivery'
                THEN night_orders_per_user
            END) OVER ()
            /
            MAX(CASE
                WHEN experiment_group = 'control'
                THEN night_orders_per_user
            END) OVER () - 1
        ),
        2
    ) AS relative_lift_pct
FROM group_metrics
ORDER BY experiment_group;


-- ------------------------------------------------------------
-- SUPPLEMENTAL 1: NIGHT UNIT ECONOMICS (REPORT M2)
-- ------------------------------------------------------------

SELECT
    COUNT(*) AS night_orders,
    ROUND(AVG(net_revenue_after_refund), 2)
        AS revenue_after_refund_per_order,
    ROUND(AVG(rider_cost_per_order), 2)
        AS rider_cost_per_order,
    ROUND(AVG(packaging_cost), 2)
        AS packaging_cost_per_order,
    ROUND(AVG(cm_before_store_after_refund), 2)
        AS variable_contribution_per_order,
    ROUND(16 * 2300.0 * 56 / COUNT(*), 2)
        AS fixed_store_cost_per_order,
    ROUND(
        AVG(cm_before_store_after_refund)
        - (16 * 2300.0 * 56 / COUNT(*)),
        2
    ) AS final_contribution_per_order
FROM delivered_orders
WHERE is_post_launch = TRUE
  AND is_night = TRUE;
