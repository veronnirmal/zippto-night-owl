-- Zippto Night Owl Business Analysis
-- SQL Engine: DuckDB
-- Run from the project root after generating processed datasets.


CREATE OR REPLACE VIEW raw_orders AS
SELECT * FROM read_csv_auto('data/raw/orders.csv');

CREATE OR REPLACE VIEW cleaned_orders AS
SELECT * FROM read_parquet('data/processed/orders_cleaned.parquet');

CREATE OR REPLACE VIEW costed_orders AS
SELECT * FROM read_parquet('data/processed/orders_costed.parquet');

CREATE OR REPLACE VIEW assignments AS
SELECT * FROM read_parquet('data/processed/experiment_assignment.parquet');

CREATE OR REPLACE VIEW store_costs AS
SELECT * FROM read_csv_auto(
    'outputs/financial_analysis/store_night_costs.csv'
);

-- ============================================================
-- Q01 - Total delivered orders after cleaning
-- ============================================================

SELECT
    COUNT(*) AS total_delivered_orders
FROM cleaned_orders
WHERE status = 'DELIVERED';

-- ============================================================
-- Q02 - Net GMV by city since launch
-- ============================================================

SELECT
    RANK() OVER (
        ORDER BY SUM(net_gmv) DESC
    ) AS city_rank,
    city,
    ROUND(SUM(net_gmv), 2) AS total_net_gmv
FROM costed_orders
GROUP BY city
ORDER BY city_rank;

-- ============================================================
-- Q03 - Percentage of night orders since launch
-- ============================================================

SELECT
    COUNT(*) AS total_orders,

    COUNT(*) FILTER (
        WHERE hour_band = 'Night'
    ) AS night_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE hour_band = 'Night'
        ) / COUNT(*),
        2
    ) AS night_order_share_pct

FROM costed_orders;

-- ============================================================
-- Q04 - Average order value by hour band
-- ============================================================

SELECT
    hour_band,
    COUNT(*) AS total_orders,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM costed_orders
GROUP BY hour_band
ORDER BY hour_band;

-- ============================================================
-- Q05 - On-time delivery percentage by hour band
-- ============================================================

SELECT
    hour_band,

    COUNT(*) AS total_orders,

    SUM(
        CASE
            WHEN delivered_minutes <= promised_minutes
            THEN 1
            ELSE 0
        END
    ) AS on_time_orders,

    ROUND(
        100.0 * AVG(
            CASE
                WHEN delivered_minutes <= promised_minutes
                THEN 1
                ELSE 0
            END
        ),
        2
    ) AS on_time_percentage

FROM costed_orders
GROUP BY hour_band
ORDER BY hour_band;

-- ============================================================
-- Q06 - Contribution margin per order by hour band
-- ============================================================

WITH order_economics AS (

    SELECT
        hour_band,
        COUNT(*) AS total_orders,

        SUM(
            0.22 * (gmv - discount)
            + delivery_fee
            - rider_cost
            - packaging_cost
        ) AS variable_contribution

    FROM costed_orders
    GROUP BY hour_band
),

fixed_cost AS (

    SELECT
        SUM(fixed_store_cost) AS total_store_cost
    FROM store_costs
)

SELECT
    hour_band,
    total_orders,

    ROUND(
        variable_contribution
        - CASE
            WHEN hour_band = 'Night'
            THEN total_store_cost
            ELSE 0
          END,
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            variable_contribution
            - CASE
                WHEN hour_band = 'Night'
                THEN total_store_cost
                ELSE 0
              END
        ) / total_orders,
        2
    ) AS cm_per_order

FROM order_economics
CROSS JOIN fixed_cost
ORDER BY hour_band;

-- ============================================================
-- Q07 - City with the most negative contribution margin per night order
-- ============================================================

WITH city_orders AS (

    SELECT
        city,
        COUNT(*) AS total_orders,

        SUM(
            0.22 * (gmv - discount)
            + delivery_fee
            - rider_cost
            - packaging_cost
        ) AS variable_cm

    FROM costed_orders
    WHERE hour_band = 'Night'
    GROUP BY city
),

city_costs AS (

    SELECT
        city,
        SUM(fixed_store_cost) AS fixed_cost

    FROM store_costs
    GROUP BY city
)

SELECT
    o.city,
    o.total_orders,

    ROUND(
        o.variable_cm - c.fixed_cost,
        2
    ) AS total_cm,

    ROUND(
        (o.variable_cm - c.fixed_cost)
        / o.total_orders,
        2
    ) AS cm_per_order

FROM city_orders o

JOIN city_costs c
    ON o.city = c.city

ORDER BY
    (o.variable_cm - c.fixed_cost)
    / o.total_orders ASC

LIMIT 1;

-- ============================================================
-- Q08 - Night repeat rate among customers with at least one night order
-- ============================================================

WITH customer_frequency AS (

    SELECT
        customer_id,
        COUNT(*) AS night_order_count

    FROM costed_orders

    WHERE hour_band = 'Night'

    GROUP BY customer_id
)

SELECT
    COUNT(*) AS total_night_customers,

    COUNT(*) FILTER (
        WHERE night_order_count >= 2
    ) AS repeat_customers,

    COUNT(*) FILTER (
        WHERE night_order_count = 1
    ) AS one_time_customers,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_order_count >= 2
        ) / COUNT(*),
        2
    ) AS repeat_rate_pct

FROM customer_frequency;

-- ============================================================
-- Q09 - Refunded GMV as a percentage of GMV by hour band
-- ============================================================

SELECT
    hour_band,

    ROUND(
        SUM(gmv), 2
    ) AS total_gmv,

    ROUND(
        SUM(refund_amount), 2
    ) AS refunded_gmv,

    ROUND(
        100.0 * SUM(refund_amount)
        / NULLIF(SUM(gmv), 0),
        2
    ) AS refund_rate_pct

FROM costed_orders

GROUP BY hour_band

ORDER BY hour_band;

-- ============================================================
-- Q10 - Number of duplicate order rows removed
-- ============================================================

SELECT
    COUNT(*) AS raw_records,

    COUNT(
        DISTINCT order_id
    ) AS unique_order_ids,

    COUNT(*) - COUNT(
        DISTINCT order_id
    ) AS duplicate_rows_removed

FROM raw_orders;

-- ============================================================
-- Q11 - Number of raw records with UTC timestamps
-- ============================================================

SELECT
    COUNT(*) AS total_raw_records,

    COUNT(*) FILTER (
        WHERE source_system = 'legacy_pos'
    ) AS utc_records,

    COUNT(*) FILTER (
        WHERE source_system = 'app'
    ) AS ist_records,

    COUNT(*) FILTER (
        WHERE created_at LIKE '%Z'
    ) AS utc_timestamp_validation

FROM raw_orders;

-- ============================================================
-- Q12 - Night orders per assigned user and free-delivery lift
-- ============================================================

WITH customer_night_orders AS (

    SELECT
        customer_id,
        COUNT(*) AS night_orders

    FROM costed_orders

    WHERE hour_band = 'Night'

    GROUP BY customer_id
),

assigned_customers AS (

    SELECT
        a.customer_id,
        a.experiment_group,

        COALESCE(
            n.night_orders, 0
        ) AS night_orders

    FROM assignments a

    LEFT JOIN customer_night_orders n
        ON a.customer_id = n.customer_id
),

group_metrics AS (

    SELECT
        experiment_group,

        COUNT(*) AS assigned_users,

        SUM(night_orders) AS total_night_orders,

        AVG(night_orders) AS orders_per_user

    FROM assigned_customers

    GROUP BY experiment_group
),

comparison AS (

    SELECT
        f.assigned_users AS free_users,

        c.assigned_users AS control_users,

        f.total_night_orders AS free_orders,

        c.total_night_orders AS control_orders,

        f.orders_per_user AS free_frequency,

        c.orders_per_user AS control_frequency

    FROM group_metrics f

    CROSS JOIN group_metrics c

    WHERE f.experiment_group = 'free_delivery'
      AND c.experiment_group = 'control'
)

SELECT
    free_users,
    control_users,
    free_orders,
    control_orders,

    ROUND(
        free_frequency, 6
    ) AS free_orders_per_user,

    ROUND(
        control_frequency, 6
    ) AS control_orders_per_user,

    ROUND(
        100.0 * (
            free_frequency - control_frequency
        ) / NULLIF(control_frequency, 0),
        2
    ) AS lift_percentage

FROM comparison;

