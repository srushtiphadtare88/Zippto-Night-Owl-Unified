
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

from dashboard.charts import (
    plot_city_cm,
    plot_hourly_margin_and_orders,
    plot_novelty_curve,
    plot_unit_economics_waterfall,
)
from dashboard.chatbot import ask_data


# =========================================================
# 1. CONFIGURATION
# =========================================================

PROJECT_DIR = Path(__file__).resolve().parent
DB_PATH = PROJECT_DIR / "data" / "zippto_clean.duckdb"

CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🦉",
    layout="wide",
)

st.title("🦉 Zippto Night Owl — Analytics Dashboard")

st.caption(
    "Post-launch analysis | 28 September – 22 November 2026 | "
    "316,981 cleaned delivered orders across four cities"
)


# =========================================================
# 2. SESSION STATE
# =========================================================

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# =========================================================
# 3. DATABASE CONNECTION
# =========================================================

@st.cache_resource
def get_connection():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    return duckdb.connect(
        str(DB_PATH),
        read_only=True,
    )


try:
    con = get_connection().cursor()

except Exception as error:
    st.error(
        f"Could not connect to the database: {error}"
    )
    st.stop()


# =========================================================
# 4. SIDEBAR FILTERS
# =========================================================

st.sidebar.header("Dashboard Filters")

selected_cities = st.sidebar.multiselect(
    "Cities",
    options=CITIES,
    default=CITIES,
)

hour_band = st.sidebar.selectbox(
    "Hour Band (IST)",
    options=[
        "Night (00:00–04:00)",
        "Day (04:00–24:00)",
        "All Hours (00:00–24:00)",
    ],
    index=0,
)

selected_weeks = st.sidebar.slider(
    "Week Range",
    min_value=1,
    max_value=16,
    value=(9, 16),
)

experiment_group = st.sidebar.selectbox(
    "Experiment Group",
    options=[
        "All Users",
        "free_delivery",
        "control",
    ],
)

if not selected_cities:
    st.warning(
        "Please select at least one city."
    )
    st.stop()


# =========================================================
# 5. SAFE FILTER CONSTRUCTION
# =========================================================

city_placeholders = ", ".join(
    ["?"] * len(selected_cities)
)

where_clauses = [
    f"city IN ({city_placeholders})",
    "week_num BETWEEN ? AND ?",
]

filter_params = (
    list(selected_cities)
    + [
        selected_weeks[0],
        selected_weeks[1],
    ]
)

if hour_band == "Night (00:00–04:00)":

    where_clauses.append(
        "is_night = TRUE"
    )

elif hour_band == "Day (04:00–24:00)":

    where_clauses.append(
        "is_night = FALSE"
    )

if experiment_group != "All Users":

    where_clauses.append(
        "experiment_group = ?"
    )

    filter_params.append(
        experiment_group
    )

where_sql = " AND ".join(
    where_clauses
)

post_launch_weeks = [
    week
    for week in range(
        selected_weeks[0],
        selected_weeks[1] + 1,
    )
    if week >= 9
]

number_of_nights = (
    len(post_launch_weeks) * 7
)

include_store_cost = (
    hour_band != "Day (04:00–24:00)"
    and number_of_nights > 0
)

fixed_cost_multiplier = (
    number_of_nights
    if include_store_cost
    else 0
)


# =========================================================
# 6. DASHBOARD TABS
# =========================================================

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Business & Unit Economics",
    "🧪 Free-Delivery Experiment",
    "📋 Official 12 Questions",
    "💬 Ask the Data",
])


# =========================================================
# TAB 1: BUSINESS & UNIT ECONOMICS
# =========================================================

with tab1:

    st.subheader(
        "Business Performance Overview"
    )

    # -----------------------------------------------------
    # KPI QUERY
    # -----------------------------------------------------

    kpi_query = f"""
        WITH filtered AS (
            SELECT *
            FROM delivered_orders
            WHERE {where_sql}
        ),

        cust_counts AS (
            SELECT
                COUNT(DISTINCT customer_id) AS buyers,

                COUNT(
                    DISTINCT CASE
                        WHEN order_cnt >= 2
                        THEN customer_id
                    END
                ) AS repeat_buyers

            FROM (
                SELECT
                    customer_id,
                    COUNT(*) AS order_cnt
                FROM filtered
                GROUP BY customer_id
            )
        ),

        store_fixed AS (
            SELECT
                COUNT(*) * 2300.0 * ? AS fixed_cost

            FROM stores

            WHERE night_enabled = TRUE
            AND city IN ({city_placeholders})
        )

        SELECT
            COUNT(f.order_id) AS orders,

            COALESCE(
                SUM(f.gmv), 0
            ) AS gross_gmv,

            COALESCE(
                SUM(f.net_gmv), 0
            ) AS net_gmv,

            COALESCE(
                AVG(f.gmv), 0
            ) AS aov,

            COALESCE(
                100.0 * AVG(
                    CASE
                        WHEN f.is_on_time THEN 1.0
                        ELSE 0.0
                    END
                ),
                0
            ) AS on_time_pct,

            COALESCE(
                AVG(f.net_revenue_after_refund),
                0
            ) AS avg_net_rev,

            COALESCE(
                AVG(f.rider_cost_per_order),
                0
            ) AS avg_rider,

            COALESCE(
                AVG(f.packaging_cost),
                0
            ) AS avg_pkg,

            COALESCE(
                SUM(f.cm_before_store_after_refund),
                0
            ) AS total_var_cm,

            MAX(s.fixed_cost) AS total_fixed_cost,

            MAX(c.buyers) AS buyers,

            MAX(c.repeat_buyers) AS repeat_buyers

        FROM filtered f
        CROSS JOIN cust_counts c
        CROSS JOIN store_fixed s
    """

    kpi_params = (
        filter_params
        + [fixed_cost_multiplier]
        + list(selected_cities)
    )

    kpi_df = con.execute(
        kpi_query,
        kpi_params,
    ).df()

    row = kpi_df.iloc[0]

    orders_count = int(row["orders"])

    fixed_cost = float(
        row["total_fixed_cost"]
    )

    cm_per_order = (
        (
            float(row["total_var_cm"])
            - fixed_cost
        ) / orders_count
        if orders_count > 0
        else 0.0
    )

    store_cost_per_order = (
        fixed_cost / orders_count
        if orders_count > 0
        else 0.0
    )

    repeat_rate = (
        row["repeat_buyers"]
        / row["buyers"] * 100
        if row["buyers"] > 0
        else 0.0
    )

    # -----------------------------------------------------
    # KPI CARDS
    # -----------------------------------------------------

    c1, c2, c3, c4, c5, c6 = st.columns(6)

    c1.metric(
        "Delivered Orders",
        f"{orders_count:,}",
    )

    c2.metric(
        "Net GMV",
        f"₹{row['net_gmv']:,.0f}",
    )

    c3.metric(
        "AOV (GMV)",
        f"₹{row['aov']:,.2f}",
    )

    c4.metric(
        "CM / Order",
        f"₹{cm_per_order:,.2f}",
    )

    c5.metric(
        "Repeat Rate",
        f"{repeat_rate:.2f}%",
    )

    c6.metric(
        "On-Time Delivery",
        f"{row['on_time_pct']:.2f}%",
    )

    if orders_count == 0:

        st.warning(
            "No orders match the selected filters."
        )

    # -----------------------------------------------------
    # UNIT ECONOMICS WATERFALL
    # -----------------------------------------------------

    st.subheader(
        "Unit Economics"
    )

    left, right = st.columns(2)

    with left:

        st.plotly_chart(
            plot_unit_economics_waterfall(
                avg_net_rev=float(row["avg_net_rev"]),
                avg_rider=float(row["avg_rider"]),
                avg_pkg=float(row["avg_pkg"]),
                avg_store=store_cost_per_order,
                title=f"Unit Economics — {hour_band}",
            ),
            use_container_width=True,
        )

    # -----------------------------------------------------
    # CITY CONTRIBUTION MARGIN
    # -----------------------------------------------------

    with right:

        city_query = f"""
            WITH city_ord AS (
                SELECT
                    city,
                    COUNT(*) AS orders,

                    SUM(
                        cm_before_store_after_refund
                    ) AS var_cm

                FROM delivered_orders

                WHERE {where_sql}

                GROUP BY city
            ),

            city_fc AS (
                SELECT
                    city,

                    COUNT(*) * 2300.0 * ? AS fixed_cost

                FROM stores

                WHERE night_enabled = TRUE
                AND city IN ({city_placeholders})

                GROUP BY city
            )

            SELECT
                f.city,

                COALESCE(
                    o.orders, 0
                ) AS orders,

                COALESCE(
                    o.var_cm, 0
                ) AS var_cm,

                f.fixed_cost,

                CASE
                    WHEN COALESCE(o.orders, 0) > 0

                    THEN (
                        COALESCE(o.var_cm, 0)
                        - f.fixed_cost
                    ) / o.orders

                    ELSE 0.0

                END AS cm_per_order

            FROM city_fc f

            LEFT JOIN city_ord o USING (city)

            ORDER BY cm_per_order DESC
        """

        city_params = (
            filter_params
            + [fixed_cost_multiplier]
            + list(selected_cities)
        )

        city_df = con.execute(
            city_query,
            city_params,
        ).df()

        st.plotly_chart(
            plot_city_cm(city_df),
            use_container_width=True,
        )

    # -----------------------------------------------------
    # HOURLY PERFORMANCE
    # -----------------------------------------------------

    st.subheader(
        "Hourly Orders and Contribution Margin"
    )

    hourly_query = f"""
        WITH hr_ord AS (
            SELECT
                order_hour_ist,
                is_night,

                COUNT(*) AS orders,

                SUM(
                    cm_before_store_after_refund
                ) AS var_cm

            FROM delivered_orders

            WHERE {where_sql}

            GROUP BY order_hour_ist, is_night
        ),

        tot_night AS (
            SELECT
                COALESCE(
                    SUM(orders), 0
                ) AS night_orders

            FROM hr_ord

            WHERE is_night = TRUE
        ),

        tot_fc AS (
            SELECT
                COUNT(*) * 2300.0 * ? AS fixed_cost

            FROM stores

            WHERE night_enabled = TRUE
            AND city IN ({city_placeholders})
        )

        SELECT
            h.order_hour_ist,

            h.orders,

            CASE

                WHEN h.is_night
                    AND n.night_orders > 0

                THEN (
                    h.var_cm
                    - (
                        f.fixed_cost
                        * h.orders
                        / n.night_orders
                    )
                ) / h.orders

                ELSE h.var_cm / h.orders

            END AS cm_per_order

        FROM hr_ord h

        CROSS JOIN tot_night n

        CROSS JOIN tot_fc f

        ORDER BY h.order_hour_ist
    """

    hourly_params = (
        filter_params
        + [fixed_cost_multiplier]
        + list(selected_cities)
    )

    hourly_df = con.execute(
        hourly_query,
        hourly_params,
    ).df()

    if not hourly_df.empty:

        st.plotly_chart(
            plot_hourly_margin_and_orders(hourly_df),
            use_container_width=True,
        )

    # -----------------------------------------------------
    # STORE-LEVEL DRILL DOWN
    # -----------------------------------------------------

    st.subheader(
        "🔍 Store-Level Drill-Down"
    )

    drill_city = st.selectbox(
        "Select City",
        options=selected_cities,
    )

    store_query = f"""
        WITH s_ord AS (
            SELECT
                store_id,

                COUNT(*) AS orders,

                ROUND(
                    SUM(net_gmv), 2
                ) AS net_gmv,

                ROUND(
                    AVG(gmv), 2
                ) AS aov,

                ROUND(
                    100.0 * AVG(
                        CASE
                            WHEN is_on_time THEN 1.0
                            ELSE 0.0
                        END
                    ),
                    2
                ) AS on_time_pct,

                SUM(
                    cm_before_store_after_refund
                ) AS var_cm

            FROM delivered_orders

            WHERE {where_sql}
            AND city = ?

            GROUP BY store_id
        )

        SELECT
            s.store_id,
            s.city,
            s.night_enabled,

            COALESCE(
                o.orders, 0
            ) AS orders,

            COALESCE(
                o.net_gmv, 0.0
            ) AS net_gmv,

            COALESCE(
                o.aov, 0.0
            ) AS aov,

            COALESCE(
                o.on_time_pct, 0.0
            ) AS on_time_pct,

            ROUND(
                COALESCE(o.var_cm, 0.0), 2
            ) AS variable_cm,

            CASE
                WHEN s.night_enabled
                THEN 2300.0 * ?
                ELSE 0.0
            END AS fixed_store_cost,

            CASE
                WHEN COALESCE(o.orders, 0) > 0

                THEN ROUND(
                    (
                        COALESCE(o.var_cm, 0.0)
                        - CASE
                            WHEN s.night_enabled
                            THEN 2300.0 * ?
                            ELSE 0.0
                          END
                    ) / o.orders,
                    2
                )

                ELSE NULL

            END AS cm_per_order

        FROM stores s

        LEFT JOIN s_ord o USING (store_id)

        WHERE s.city = ?

        ORDER BY cm_per_order DESC NULLS LAST
    """

    store_params = (
        filter_params
        + [
            drill_city,
            fixed_cost_multiplier,
            fixed_cost_multiplier,
            drill_city,
        ]
    )

    store_df = con.execute(
        store_query,
        store_params,
    ).df()

    st.dataframe(
        store_df,
        use_container_width=True,
    )


# =========================================================
# TAB 2: FREE-DELIVERY EXPERIMENT
# =========================================================

with tab2:

    st.subheader(
        "Free-Delivery vs. Control Experiment"
    )

    st.caption(
        "Overall experiment results for the eight post-launch weeks."
    )

    weekly_df = con.execute("""
        WITH weeks AS (
            SELECT UNNEST(
                [9, 10, 11, 12, 13, 14, 15, 16]
            ) AS week_num
        ),

        grid AS (
            SELECT
                e.customer_id,
                e.experiment_group,
                w.week_num

            FROM experiment_assignment e

            CROSS JOIN weeks w
        ),

        wk_ord AS (
            SELECT
                customer_id,
                week_num,

                COUNT(*) AS night_orders

            FROM delivered_orders

            WHERE is_post_launch = TRUE
            AND is_night = TRUE

            GROUP BY customer_id, week_num
        )

        SELECT
            g.week_num,

            g.week_num - 8 AS launch_week,

            ROUND(
                AVG(
                    CASE
                        WHEN g.experiment_group = 'control'
                        THEN COALESCE(o.night_orders, 0)
                    END
                ),
                4
            ) AS control_orders_per_user,

            ROUND(
                AVG(
                    CASE
                        WHEN g.experiment_group = 'free_delivery'
                        THEN COALESCE(o.night_orders, 0)
                    END
                ),
                4
            ) AS free_delivery_orders_per_user

        FROM grid g

        LEFT JOIN wk_ord o

        ON g.customer_id = o.customer_id
        AND g.week_num = o.week_num

        GROUP BY g.week_num

        ORDER BY g.week_num
    """).df()

    weekly_df["lift_pct"] = (
        (
            weekly_df["free_delivery_orders_per_user"]
            - weekly_df["control_orders_per_user"]
        )
        / weekly_df["control_orders_per_user"]
        * 100
    ).round(2)

    st.plotly_chart(
        plot_novelty_curve(weekly_df),
        use_container_width=True,
    )

    st.subheader(
        "Key Statistical Takeaways"
    )

    st.markdown("""
    **1. Order Lift (+14.85%)**

    Free delivery increased night orders per assigned user
    from 0.6501 to 0.7467. This result was statistically significant
    (p = 1.66e-10).

    **2. Conversion Did Not Increase Significantly**

    Conversion was 21.18% for control and 21.53% for free delivery.
    The difference was not statistically significant (p = 0.377).

    **3. Contribution Margin Declined**

    Variable contribution margin per assigned user fell from
    ₹38.44 to ₹25.71, a decline of ₹12.73
    (p = 7.31e-54).

    **4. Novelty Effect Decayed**

    The order lift declined from +36.57% in launch week 1
    to approximately zero by launch week 8.

    **Business recommendation:** Avoid blanket free delivery.
    Test targeted offers and measure incremental profitability.
    """)

    st.dataframe(
        weekly_df,
        use_container_width=True,
    )


# =========================================================
# TAB 3: OFFICIAL 12 BUSINESS QUESTIONS
# =========================================================

with tab3:

    st.subheader(
        "Official 12 Business Questions — Answer Key"
    )

    answers = pd.DataFrame(
        [
            (
                "1",
                "Clean delivered orders (all weeks)",
                "316,981",
            ),
            (
                "2",
                "Net GMV by city since launch",
                "Bengaluru ₹3,21,23,771.74; "
                "Mumbai ₹2,91,64,027.49; "
                "Gurugram ₹1,70,17,372.66; "
                "Hyderabad ₹1,68,15,852.52",
            ),
            (
                "3",
                "Night share of orders since launch",
                "16.89% (29,343 of 173,726 orders)",
            ),
            (
                "4",
                "Average Order Value",
                "Night ₹475.08; Day ₹575.30",
            ),
            (
                "5",
                "On-time delivery percentage",
                "Night 80.31%; Day 66.58%",
            ),
            (
                "6",
                "Contribution margin per order",
                "Night -₹24.36; Day +₹94.88",
            ),
            (
                "7",
                "Most negative night CM city",
                "Hyderabad (-₹54.67/order)",
            ),
            (
                "8",
                "Night repeat rate",
                "85.72%",
            ),
            (
                "9",
                "Refund value rate",
                "Night 2.72%; Day 1.81%",
                
            ),
            (
                "10",
                "Duplicate rows removed",
                "3,702",
            ),
            (
                "11",
                "Raw UTC timestamp rows",
                "102,224",
            ),
            (
                "12",
                "Experiment night orders per assigned user",
                "Free delivery 0.7467; Control 0.6501; "
                "Lift +14.85%",
            ),
        ],
        columns=[
            "Q#",
            "Business Question",
            "Official Cleaned Answer",
        ],
    )

    st.dataframe(
        answers,
        use_container_width=True,
        hide_index=True,
    )


# =========================================================
# TAB 4: ASK THE DATA CHATBOT
# =========================================================

with tab4:

    st.subheader(
        "💬 Ask the Data"
    )

    st.caption(
        "Your AI business analytics assistant for Zippto Night Owl."
    )

    # -----------------------------------------------------
    # WELCOME SECTION
    # -----------------------------------------------------

    if not st.session_state.chat_history:

        st.markdown("""
        ### Welcome to Zippto Night Owl Analytics Assistant! 🦉

        What would you like to explore today?

        I can help you understand business performance,
        unit economics, city performance, customer behaviour,
        and the free-delivery experiment.
        """)

        st.divider()

        # Quick topic buttons
        st.markdown(
            "**Choose an area to explore:**"
        )

        topic_columns = st.columns(4)

        topic_questions = [
            (
                "💰 Unit Economics",
                "Compare night and day contribution margin after refunds."
            ),
            (
                "🏙️ City Performance",
                "Which city has the worst night contribution margin?"
            ),
            (
                "🧪 Experiment",
                "Compare free delivery and control groups."
            ),
            (
                "👥 Customer Behaviour",
                "What is the night repeat customer rate?"
            ),
        ]

        for index, (label, question) in enumerate(topic_questions):

            if topic_columns[index].button(
                label,
                key=f"topic_{index}",
                use_container_width=True,
            ):

                st.session_state.pending_question = question

        # Official questions
        with st.expander(
            "📋 Choose from 12 suggested business questions below, or type any other question if you'd like to know something else."
        ):

            official_questions = [
                "How many clean delivered orders are there?",
                "What is the net GMV by city since launch?",
                "What percentage of orders are night orders?",
                "Compare night and day average order value.",
                "Compare night and day on-time delivery percentages.",
                "Compare night and day contribution margin per order.",
                "Which city has the most negative night contribution margin?",
                "What is the night repeat customer rate?",
                "Compare night and day refund value rates.",
                "How many duplicate rows were removed?",
                "How many raw rows had UTC timestamps?",
                "Compare free-delivery and control night orders per assigned user.",
            ]

            for index, question in enumerate(official_questions):

                if st.button(
                    f"{index + 1}. {question}",
                    key=f"official_question_{index}",
                    use_container_width=True,
                ):

                    st.session_state.pending_question = question

        st.divider()

    # -----------------------------------------------------
    # CHAT CONTROLS
    # -----------------------------------------------------

    control_col1, control_col2 = st.columns(
        [3, 1]
    )

    with control_col1:

        show_technical = st.checkbox(
            "Show technical SQL and raw results",
            value=False,
            help=(
                "Enable this to inspect validated SQL "
                "and the underlying query results."
            ),
        )

    with control_col2:

        if st.button(
            "🗑️ Clear chat",
            use_container_width=True,
        ):

            st.session_state.chat_history = []
            st.session_state.pending_question = None
            st.rerun()

    # -----------------------------------------------------
    # DISPLAY PREVIOUS CONVERSATION
    # -----------------------------------------------------

    for message in st.session_state.chat_history:

        with st.chat_message(
            message["role"]
        ):

            st.markdown(
                message["content"]
            )

            if (
                show_technical
                and message["role"] == "assistant"
                and message.get("sql")
            ):

                with st.expander(
                    "Validated DuckDB SQL"
                ):

                    st.code(
                        message["sql"],
                        language="sql",
                    )

                    result_data = message.get("data")

                    if (
                        isinstance(result_data, pd.DataFrame)
                        and not result_data.empty
                    ):

                        st.dataframe(
                            result_data,
                            use_container_width=True,
                        )

    # -----------------------------------------------------
    # USER INPUT
    # -----------------------------------------------------

    user_query = st.chat_input(
        "Ask your business question..."
    )

    # A suggested question has priority.
    prompt = st.session_state.pending_question

    if prompt is not None:

        st.session_state.pending_question = None

    elif user_query:

        prompt = user_query

    # -----------------------------------------------------
    # PROCESS QUESTION
    # -----------------------------------------------------

    if prompt:

        # Save current user question.
        st.session_state.chat_history.append({
            "role": "user",
            "content": prompt,
        })

        # Show current question.
        with st.chat_message("user"):

            st.markdown(prompt)

        # Pass previous messages to the chatbot.
        # Exclude the latest unanswered user question.
        previous_history = (
            st.session_state.chat_history[:-1]
        )

        # Run the assistant.
        with st.chat_message("assistant"):

            with st.spinner(
                "Analyzing your question..."
            ):

                response = ask_data(
                    prompt,
                    history=previous_history,
                )

            answer = response.get(
                "answer",
                "I could not generate an answer."
            )

            error = response.get("error")

            st.markdown(answer)

            if error:

                st.error(error)

            # Show technical details only when requested.
            if show_technical:

                if response.get("sql"):

                    with st.expander(
                        "Validated DuckDB SQL",
                        expanded=True,
                    ):

                        st.code(
                            response["sql"],
                            language="sql",
                        )

                        result_data = response.get("data")

                        if (
                            isinstance(result_data, pd.DataFrame)
                            and not result_data.empty
                        ):

                            st.dataframe(
                                result_data,
                                use_container_width=True,
                            )

        # Save assistant response and technical details.
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": answer,
            "sql": response.get("sql"),
            "data": response.get("data"),
        })

        # Keep only the latest 12 messages.
        st.session_state.chat_history = (
            st.session_state.chat_history[-12:]
        )

        # Rerun so the complete conversation is rendered
        # consistently on the next interaction.
        st.rerun()
