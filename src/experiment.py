from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy import stats


# ---------------------------------------------------------
# PROJECT SETTINGS
# ---------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "zippto_clean.duckdb"

TREATMENT = "free_delivery"
CONTROL = "control"

# Launch weeks in the dataset
LAUNCH_WEEKS = list(range(9, 17))


# ---------------------------------------------------------
# STATISTICAL FUNCTIONS
# ---------------------------------------------------------

def two_prop_ztest(x1, n1, x2, n2):
    """
    Two-proportion z-test.

    Group 1 = Free delivery
    Group 2 = Control
    """

    if n1 == 0 or n2 == 0:
        return np.nan, np.nan, np.nan, np.nan, np.nan, np.nan

    p1 = x1 / n1
    p2 = x2 / n2
    difference = p1 - p2

    pooled = (x1 + x2) / (n1 + n2)

    pooled_se = np.sqrt(
        pooled * (1 - pooled) * (1 / n1 + 1 / n2)
    )

    if pooled_se == 0:
        p_value = 1.0
    else:
        z_stat = difference / pooled_se
        p_value = 2 * stats.norm.sf(abs(z_stat))

    # Unpooled standard error for the confidence interval
    unpooled_se = np.sqrt(
        p1 * (1 - p1) / n1
        + p2 * (1 - p2) / n2
    )

    ci_low = difference - 1.96 * unpooled_se
    ci_high = difference + 1.96 * unpooled_se

    lift = (
        (difference / p2) * 100
        if p2 != 0
        else np.nan
    )

    return p1, p2, difference, lift, p_value, ci_low, ci_high


def welch_ttest(group1, group2):
    """
    Welch's t-test for two independent groups.

    Inputs should contain one value per user.
    """

    a = pd.to_numeric(
        pd.Series(group1), errors="coerce"
    ).dropna().to_numpy(dtype=float)

    b = pd.to_numeric(
        pd.Series(group2), errors="coerce"
    ).dropna().to_numpy(dtype=float)

    if len(a) < 2 or len(b) < 2:
        return np.nan, np.nan, np.nan, np.nan, np.nan, np.nan

    mean1 = np.mean(a)
    mean2 = np.mean(b)
    difference = mean1 - mean2

    test = stats.ttest_ind(
        a,
        b,
        equal_var=False,
        nan_policy="omit"
    )

    # Welch-Satterthwaite degrees of freedom
    var1 = np.var(a, ddof=1)
    var2 = np.var(b, ddof=1)

    term1 = var1 / len(a)
    term2 = var2 / len(b)

    standard_error = np.sqrt(term1 + term2)

    denominator = (
        (term1 ** 2) / (len(a) - 1)
        + (term2 ** 2) / (len(b) - 1)
    )

    if denominator == 0:
        degrees_freedom = len(a) + len(b) - 2
    else:
        degrees_freedom = (
            (term1 + term2) ** 2
        ) / denominator

    critical_value = stats.t.ppf(
        0.975,
        degrees_freedom
    )

    ci_low = difference - critical_value * standard_error
    ci_high = difference + critical_value * standard_error

    lift = (
        (difference / mean2) * 100
        if mean2 != 0
        else np.nan
    )

    return (
        mean1,
        mean2,
        difference,
        lift,
        test.pvalue,
        ci_low,
        ci_high
    )


def format_pvalue(value):
    if pd.isna(value):
        return "N/A"
    return f"{value:.4e}"


def print_test_result(
    metric,
    result,
    unit="",
    percentage=False
):
    """
    Print a consistent treatment-versus-control result.
    """

    mean1, mean2, diff, lift, pvalue, ci_low, ci_high = result

    if pd.isna(mean1):
        print(f"{metric}: Not enough data")
        return

    if percentage:
        print(f"\n{metric}")
        print(f"  Control:       {mean2 * 100:.2f}%")
        print(f"  Free delivery: {mean1 * 100:.2f}%")
        print(f"  Difference:    {diff * 100:+.2f} percentage points")
        print(f"  95% CI:        [{ci_low * 100:+.2f}, {ci_high * 100:+.2f}] pp")
    else:
        print(f"\n{metric}")
        print(f"  Control:       {unit}{mean2:,.4f}")
        print(f"  Free delivery: {unit}{mean1:,.4f}")
        print(f"  Difference:    {unit}{diff:+,.4f}")
        print(f"  95% CI:        [{unit}{ci_low:+,.4f}, {unit}{ci_high:+,.4f}]")

    print(f"  Relative lift: {lift:+.2f}%" if pd.notna(lift) else "  Relative lift: N/A")
    print(f"  p-value:       {format_pvalue(pvalue)}")

    if pd.notna(pvalue):
        if pvalue < 0.05:
            print("  Result:        Statistically significant at 5% level")
        else:
            print("  Result:        Not statistically significant at 5% level")


# ---------------------------------------------------------
# RANDOMIZATION CHECK HELPERS
# ---------------------------------------------------------

def find_signup_cohort_column(con):
    """
    Find an available signup cohort/date column.
    Returns None if the customers table has no suitable column.
    """

    columns = [
        row[0]
        for row in con.execute(
            "DESCRIBE customers"
        ).fetchall()
    ]

    candidates = [
        "signup_cohort",
        "signup_month",
        "signup_date",
        "created_at",
        "customer_created_at",
        "registration_date",
        "registered_at"
    ]

    lower_map = {
        column.lower(): column
        for column in columns
    }

    for candidate in candidates:
        if candidate in lower_map:
            return lower_map[candidate]

    return None


def run_randomization_check(con):
    print("\n" + "=" * 75)
    print("1. RANDOMIZATION CHECK")
    print("=" * 75)

    # A. City balance
    city_balance = con.execute("""
        SELECT
            c.city,
            COUNT(*) FILTER (
                WHERE e.experiment_group = 'control'
            ) AS control_users,
            COUNT(*) FILTER (
                WHERE e.experiment_group = 'free_delivery'
            ) AS free_delivery_users,
            COUNT(*) AS total_users
        FROM experiment_assignment e
        JOIN customers c
            USING (customer_id)
        GROUP BY c.city
        ORDER BY c.city
    """).df()

    print("\nA. City-wise assignment balance")
    print(city_balance.to_string(index=False))

    # B. Signup cohort balance
    cohort_column = find_signup_cohort_column(con)

    print("\nB. Signup cohort balance")

    if cohort_column is None:
        print(
            "No recognized signup cohort/date column was found "
            "in the customers table."
        )
        print(
            "Available customer columns:",
            [
                row[0]
                for row in con.execute(
                    "DESCRIBE customers"
                ).fetchall()
            ]
        )
    else:
        # Safely quote the discovered column name
        quoted_column = '"' + cohort_column.replace('"', '""') + '"'

        cohort_sql = f"""
            SELECT
                CAST(c.{quoted_column} AS VARCHAR) AS signup_cohort,
                COUNT(*) FILTER (
                    WHERE e.experiment_group = 'control'
                ) AS control_users,
                COUNT(*) FILTER (
                    WHERE e.experiment_group = 'free_delivery'
                ) AS free_delivery_users,
                COUNT(*) AS total_users
            FROM experiment_assignment e
            JOIN customers c
                USING (customer_id)
            GROUP BY 1
            ORDER BY 1
        """

        cohort_balance = con.execute(cohort_sql).df()
        print(f"Using customers.{cohort_column}")
        print(cohort_balance.to_string(index=False))

    # C. Pre-launch behaviour
    pre_launch = con.execute("""
        WITH pre_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS pre_orders,
                SUM(gmv) AS pre_gmv,
                COUNT(*) FILTER (
                    WHERE is_night = TRUE
                ) AS pre_night_orders,
                COUNT(*) FILTER (
                    WHERE is_night = FALSE
                ) AS pre_day_orders
            FROM delivered_orders
            WHERE is_post_launch = FALSE
            GROUP BY customer_id
        )
        SELECT
            e.experiment_group,
            COUNT(*) AS assigned_users,
            ROUND(
                AVG(COALESCE(p.pre_orders, 0)),
                4
            ) AS avg_pre_orders_per_user,
            ROUND(
                AVG(COALESCE(p.pre_gmv, 0)),
                2
            ) AS avg_pre_gmv_per_user,
            ROUND(
                AVG(COALESCE(p.pre_night_orders, 0)),
                4
            ) AS avg_pre_night_orders_per_user,
            ROUND(
                AVG(COALESCE(p.pre_day_orders, 0)),
                4
            ) AS avg_pre_day_orders_per_user
        FROM experiment_assignment e
        LEFT JOIN pre_orders p
            USING (customer_id)
        GROUP BY e.experiment_group
        ORDER BY e.experiment_group
    """).df()

    print("\nC. Pre-launch behaviour balance (Weeks 1–8)")
    print(pre_launch.to_string(index=False))


# ---------------------------------------------------------
# USER-LEVEL POST-LAUNCH DATA
# ---------------------------------------------------------

def build_user_metrics(con):
    """
    One row per assigned user.

    Users with no post-launch orders remain in the dataset
    with zero values. This is important for intent-to-treat
    analysis.
    """

    return con.execute("""
        WITH night_agg AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders,
                SUM(gmv) AS night_gmv,
                SUM(delivery_fee) AS night_delivery_fee,
                SUM(cm_before_store_after_refund) AS night_variable_cm
            FROM delivered_orders
            WHERE
                is_post_launch = TRUE
                AND is_night = TRUE
            GROUP BY customer_id
        ),

        day_agg AS (
            SELECT
                customer_id,
                COUNT(*) AS day_orders,
                SUM(gmv) AS day_gmv
            FROM delivered_orders
            WHERE
                is_post_launch = TRUE
                AND is_night = FALSE
            GROUP BY customer_id
        )

        SELECT
            e.customer_id,
            e.experiment_group,

            COALESCE(n.night_orders, 0) AS night_orders,
            COALESCE(n.night_gmv, 0) AS night_gmv,
            COALESCE(n.night_delivery_fee, 0) AS night_delivery_fee,
            COALESCE(n.night_variable_cm, 0) AS night_variable_cm,

            CASE
                WHEN COALESCE(n.night_orders, 0) > 0
                THEN 1 ELSE 0
            END AS converted_night,

            CASE
                WHEN COALESCE(n.night_orders, 0) > 0
                THEN n.night_gmv / n.night_orders
                ELSE NULL
            END AS user_night_aov,

            CASE
                WHEN COALESCE(n.night_orders, 0) > 0
                THEN n.night_delivery_fee / n.night_orders
                ELSE NULL
            END AS user_delivery_fee_per_order,

            CASE
                WHEN COALESCE(n.night_orders, 0) > 0
                THEN n.night_variable_cm / n.night_orders
                ELSE NULL
            END AS user_variable_cm_per_order,

            COALESCE(d.day_orders, 0) AS day_orders,
            COALESCE(d.day_gmv, 0) AS day_gmv

        FROM experiment_assignment e
        LEFT JOIN night_agg n
            USING (customer_id)
        LEFT JOIN day_agg d
            USING (customer_id)
    """).df()


# ---------------------------------------------------------
# CORE TREATMENT EFFECTS
# ---------------------------------------------------------

def run_treatment_effects(con, user_df):
    print("\n" + "=" * 75)
    print("2. EXPERIMENT TREATMENT EFFECTS")
    print("=" * 75)

    fd = user_df[
        user_df["experiment_group"] == TREATMENT
    ].copy()

    ctrl = user_df[
        user_df["experiment_group"] == CONTROL
    ].copy()

    print(f"\nAssigned free-delivery users: {len(fd):,}")
    print(f"Assigned control users:       {len(ctrl):,}")

    print("\nA. Night conversion rate")

    x1 = int(fd["converted_night"].sum())
    n1 = len(fd)

    x2 = int(ctrl["converted_night"].sum())
    n2 = len(ctrl)

    conversion = two_prop_ztest(x1, n1, x2, n2)

    print(f"Control conversion:       {conversion[1] * 100:.2f}%")
    print(f"Free-delivery conversion: {conversion[0] * 100:.2f}%")
    print(f"Difference:               {conversion[2] * 100:+.2f} percentage points")
    print(f"Relative lift:             {conversion[3]:+.2f}%")
    print(f"95% CI:                    [{conversion[5] * 100:+.2f}, {conversion[6] * 100:+.2f}] pp")
    print(f"p-value:                   {format_pvalue(conversion[4])}")

    if conversion[4] < 0.05:
        print("Result: Statistically significant at 5% level")
    else:
        print("Result: Not statistically significant at 5% level")

    # B. Night orders per assigned user
    print("\nB. Night orders per assigned user")
    result = welch_ttest(
        fd["night_orders"],
        ctrl["night_orders"]
    )
    print_test_result(
        "Night orders per assigned user",
        result
    )

    # C. Night orders per active buyer
    print("\nC. Night orders per active night buyer")

    fd_active = fd.loc[
        fd["night_orders"] > 0,
        "night_orders"
    ]

    ctrl_active = ctrl.loc[
        ctrl["night_orders"] > 0,
        "night_orders"
    ]

    result = welch_ttest(fd_active, ctrl_active)
    print_test_result(
        "Night orders per active night buyer",
        result
    )

    # D. AOV, using user-level average AOV
    print("\nD. Night AOV (GMV per order)")

    result = welch_ttest(
        fd["user_night_aov"].dropna(),
        ctrl["user_night_aov"].dropna()
    )

    print_test_result(
        "Average user-level night AOV",
        result,
        unit="₹"
    )

    # E. Delivery fee per order
    print("\nE. Delivery fee per night order")

    result = welch_ttest(
        fd["user_delivery_fee_per_order"].dropna(),
        ctrl["user_delivery_fee_per_order"].dropna()
    )

    print_test_result(
        "Average user-level delivery fee per night order",
        result,
        unit="₹"
    )

    # F. Variable contribution margin per order
    print("\nF. Variable contribution margin per night order")

    result = welch_ttest(
        fd["user_variable_cm_per_order"].dropna(),
        ctrl["user_variable_cm_per_order"].dropna()
    )

    print_test_result(
        "Average user-level variable CM per night order",
        result,
        unit="₹"
    )

    # G. Variable contribution margin per assigned user
    print("\nG. Variable contribution margin per assigned user")

    result = welch_ttest(
        fd["night_variable_cm"],
        ctrl["night_variable_cm"]
    )

    print_test_result(
        "Night variable CM per assigned user",
        result,
        unit="₹"
    )

    # H. Estimated fee revenue gap
    print("\nH. Estimated delivery-fee revenue gap")

    fd_orders = int(fd["night_orders"].sum())

    control_fee = (
        ctrl["night_delivery_fee"].sum()
        / ctrl["night_orders"].sum()
        if ctrl["night_orders"].sum() > 0
        else np.nan
    )

    treatment_fee = (
        fd["night_delivery_fee"].sum()
        / fd["night_orders"].sum()
        if fd["night_orders"].sum() > 0
        else np.nan
    )

    if pd.notna(control_fee) and pd.notna(treatment_fee):
        fee_gap_per_order = control_fee - treatment_fee
        estimated_fee_gap = fee_gap_per_order * fd_orders

        print(f"Control average fee/order:       ₹{control_fee:.2f}")
        print(f"Free-delivery average fee/order: ₹{treatment_fee:.2f}")
        print(f"Observed fee difference/order:   ₹{fee_gap_per_order:.2f}")
        print(
            "Estimated fee revenue gap:     "
            f"₹{estimated_fee_gap:,.2f}"
        )
        print(
            "Note: This is a control-rate benchmark estimate, "
            "not a directly observed accounting cost."
        )
    else:
        print("Could not calculate the delivery-fee revenue gap.")

    # I. Day orders per assigned user
    print("\nI. Day orders per assigned user")

    result = welch_ttest(
        fd["day_orders"],
        ctrl["day_orders"]
    )

    print_test_result(
        "Day orders per assigned user",
        result
    )

    # J. Summary table
    summary = pd.DataFrame({
        "Group": ["Control", "Free delivery"],
        "Assigned users": [len(ctrl), len(fd)],
        "Night buyers": [
            int(ctrl["converted_night"].sum()),
            int(fd["converted_night"].sum())
        ],
        "Night orders": [
            int(ctrl["night_orders"].sum()),
            int(fd["night_orders"].sum())
        ],
        "Night orders/user": [
            ctrl["night_orders"].mean(),
            fd["night_orders"].mean()
        ],
        "Variable CM/user": [
            ctrl["night_variable_cm"].mean(),
            fd["night_variable_cm"].mean()
        ]
    })

    print("\nK. Group-level summary")
    print(summary.to_string(index=False, float_format=lambda x: f"{x:,.4f}"))


# ---------------------------------------------------------
# NOVELTY EFFECT
# ---------------------------------------------------------

def run_novelty_check(con):
    print("\n" + "=" * 75)
    print("3. NOVELTY EFFECT CHECK")
    print("=" * 75)

    # Create a complete user x week grid.
    # Users with zero orders in a week are included.

    weekly = con.execute("""
        WITH weeks AS (
            SELECT UNNEST(?) AS week_num
        ),

        user_week_grid AS (
            SELECT
                e.customer_id,
                e.experiment_group,
                w.week_num
            FROM experiment_assignment e
            CROSS JOIN weeks w
        ),

        weekly_orders AS (
            SELECT
                customer_id,
                week_num,
                COUNT(*) AS night_orders
            FROM delivered_orders
            WHERE
                is_post_launch = TRUE
                AND is_night = TRUE
                AND week_num BETWEEN 9 AND 16
            GROUP BY customer_id, week_num
        )

        SELECT
            g.week_num,
            g.week_num - 8 AS launch_week,

            AVG(
                CASE
                    WHEN g.experiment_group = 'control'
                    THEN COALESCE(o.night_orders, 0)
                END
            ) AS control_orders_per_user,

            AVG(
                CASE
                    WHEN g.experiment_group = 'free_delivery'
                    THEN COALESCE(o.night_orders, 0)
                END
            ) AS free_delivery_orders_per_user

        FROM user_week_grid g
        LEFT JOIN weekly_orders o
            ON g.customer_id = o.customer_id
            AND g.week_num = o.week_num

        GROUP BY g.week_num
        ORDER BY g.week_num
    """, [LAUNCH_WEEKS]).df()

    weekly["lift_pct"] = np.where(
        weekly["control_orders_per_user"] != 0,
        (
            (
                weekly["free_delivery_orders_per_user"]
                - weekly["control_orders_per_user"]
            )
            / weekly["control_orders_per_user"]
        ) * 100,
        np.nan
    )

    weekly = weekly.round(4)

    print("\nWeekly night orders per assigned user")
    print(weekly.to_string(index=False))

    print(
        "\nInterpretation: Check whether the free-delivery lift "
        "rises, remains stable, or declines from launch Week 1 "
        "through launch Week 8."
    )


# ---------------------------------------------------------
# BONUS: DAY ORDERING BEHAVIOUR
# ---------------------------------------------------------

def run_day_order_bonus(con):
    print("\n" + "=" * 75)
    print("4. BONUS: DAY ORDERING BEHAVIOUR")
    print("=" * 75)

    bonus = con.execute("""
        WITH user_activity AS (
            SELECT
                e.customer_id,
                e.experiment_group,

                COUNT(*) FILTER (
                    WHERE
                        d.is_post_launch = FALSE
                        AND d.is_night = FALSE
                ) AS pre_day_orders,

                COUNT(*) FILTER (
                    WHERE
                        d.is_post_launch = TRUE
                        AND d.is_night = TRUE
                ) AS post_night_orders,

                COUNT(*) FILTER (
                    WHERE
                        d.is_post_launch = TRUE
                        AND d.is_night = FALSE
                ) AS post_day_orders,

                SUM(
                    CASE
                        WHEN
                            d.is_post_launch = TRUE
                            AND d.is_night = FALSE
                        THEN d.gmv
                        ELSE 0
                    END
                ) AS post_day_gmv

            FROM experiment_assignment e
            LEFT JOIN delivered_orders d
                USING (customer_id)

            GROUP BY
                e.customer_id,
                e.experiment_group
        )

        SELECT
            CASE
                WHEN post_night_orders > 0
                THEN 'Night Users'
                ELSE 'Day-Only / Non-Night Users'
            END AS segment,

            COUNT(*) AS users,

            ROUND(
                AVG(pre_day_orders),
                3
            ) AS avg_pre_day_orders,

            ROUND(
                AVG(post_day_orders),
                3
            ) AS avg_post_day_orders,

            ROUND(
                AVG(post_day_orders) - AVG(pre_day_orders),
                3
            ) AS change_in_day_orders,

            ROUND(
                AVG(post_day_gmv),
                2
            ) AS avg_post_day_gmv

        FROM user_activity
        GROUP BY 1
        ORDER BY 1
    """).df()

    print(
        "\nDay-order behaviour: pre-launch vs post-launch"
    )
    print(bonus.to_string(index=False))

    print(
        "\nNote: This is a descriptive segment comparison. "
        "Night-user status is determined after launch, so this "
        "comparison alone does not establish that night ordering "
        "caused a change in day ordering."
    )


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def run_experiment_analysis():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"DuckDB database not found: {DB_PATH}"
        )

    con = duckdb.connect(
        str(DB_PATH),
        read_only=True
    )

    try:
        print("=" * 75)
        print("ZIPPTO NIGHT OWL - EXPERIMENT ANALYSIS (M4)")
        print("=" * 75)

        run_randomization_check(con)

        user_df = build_user_metrics(con)

        run_treatment_effects(
            con,
            user_df
        )

        run_novelty_check(con)

        run_day_order_bonus(con)

        print("\n" + "=" * 75)
        print("M4 EXPERIMENT ANALYSIS COMPLETED")
        print("=" * 75)

    finally:
        con.close()


if __name__ == "__main__":
    run_experiment_analysis()