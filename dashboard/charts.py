
import pandas as pd
import plotly.graph_objects as go


# ---------------------------------------------------------
# COMMON HELPER FUNCTIONS
# ---------------------------------------------------------

GREEN = "#10B981"
RED = "#EF4444"
BLUE = "#2563EB"
GREY = "#64748B"


def empty_chart(message: str, title: str) -> go.Figure:
    """Display a friendly message when chart data is unavailable."""
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(size=15, color=GREY),
    )
    fig.update_layout(
        title=title,
        height=400,
        template="plotly_white",
    )
    return fig


def validate_columns(df: pd.DataFrame, columns: list) -> None:
    """Check whether the required columns exist."""
    missing = [col for col in columns if col not in df.columns]

    if missing:
        raise ValueError(
            f"Missing required chart columns: {missing}"
        )


def format_layout(fig: go.Figure, height: int = 400) -> go.Figure:
    """Apply common dashboard formatting."""
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=50, r=50, t=75, b=50),
        hoverlabel=dict(font_size=12),
        title_font=dict(size=17),
    )
    return fig


# ---------------------------------------------------------
# 1. UNIT ECONOMICS WATERFALL
# ---------------------------------------------------------

def plot_unit_economics_waterfall(
    avg_net_rev: float,
    avg_rider: float,
    avg_pkg: float,
    avg_store: float,
    title: str = "Unit Economics Waterfall per Order (₹)",
) -> go.Figure:

    values = [avg_net_rev, avg_rider, avg_pkg, avg_store]

    if not all(pd.notna(v) for v in values):
        raise ValueError("Waterfall inputs must be valid numbers.")

    if any(v < 0 for v in values[1:]):
        raise ValueError("Cost inputs must be non-negative.")

    cm_final = avg_net_rev - avg_rider - avg_pkg - avg_store

    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=[
                "relative",
                "relative",
                "relative",
                "relative",
                "total",
            ],
            x=[
                "Net Revenue",
                "Rider Cost",
                "Packaging Cost",
                "Allocated Store Fixed Cost",
                "Contribution Margin",
            ],
            y=[
                avg_net_rev,
                -avg_rider,
                -avg_pkg,
                -avg_store,
                0,
            ],
            text=[
                f"₹{avg_net_rev:,.2f}",
                f"-₹{avg_rider:,.2f}",
                f"-₹{avg_pkg:,.2f}",
                f"-₹{avg_store:,.2f}",
                f"₹{cm_final:,.2f}",
            ],
            textposition="outside",
            increasing=dict(marker=dict(color=GREEN)),
            decreasing=dict(marker=dict(color=RED)),
            totals=dict(
                marker=dict(
                    color=BLUE if cm_final >= 0 else RED
                )
            ),
            connector=dict(line=dict(color="#94A3B8")),
            hovertemplate="%{x}<br>₹%{y:,.2f}<extra></extra>",
        )
    )

    fig.update_layout(
        title=title,
        yaxis_title="₹ per Order",
        yaxis=dict(tickprefix="₹", zeroline=True),
        showlegend=False,
    )

    return format_layout(fig, 420)


# ---------------------------------------------------------
# 2. HOURLY DELIVERED ORDERS AND CONTRIBUTION MARGIN
# ---------------------------------------------------------

def plot_hourly_margin_and_orders(
    df_hourly: pd.DataFrame,
) -> go.Figure:

    title = "Delivered Orders & Contribution Margin per Order by Hour (IST)"

    if df_hourly.empty:
        return empty_chart("No hourly data available.", title)

    required = [
        "order_hour_ist",
        "orders",
        "cm_per_order",
    ]

    validate_columns(df_hourly, required)

    df = df_hourly[required].copy()

    for col in required:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna().sort_values("order_hour_ist")

    if df.empty:
        return empty_chart("No valid hourly data available.", title)

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=df["order_hour_ist"],
            y=df["orders"],
            name="Delivered Orders",
            marker_color=BLUE,
            opacity=0.8,
            yaxis="y",
            hovertemplate=(
                "Hour: %{x}:00<br>"
                "Orders: %{y:,.0f}<extra></extra>"
            ),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df["order_hour_ist"],
            y=df["cm_per_order"],
            name="CM per Order",
            mode="lines+markers",
            line=dict(color=GREEN, width=3),
            marker=dict(size=7),
            yaxis="y2",
            hovertemplate=(
                "Hour: %{x}:00<br>"
                "CM: ₹%{y:,.2f}<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title=title,
        xaxis=dict(
            title="Hour of Day (IST)",
            dtick=1,
        ),
        yaxis=dict(
            title="Delivered Orders",
            side="left",
        ),
        yaxis2=dict(
            title="Contribution Margin per Order (₹)",
            side="right",
            overlaying="y",
            zeroline=True,
            zerolinecolor="black",
            zerolinewidth=1,
            tickprefix="₹",
),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )

    return format_layout(fig, 430)


# ---------------------------------------------------------
# 3. CITY-WISE CONTRIBUTION MARGIN
# ---------------------------------------------------------

def plot_city_cm(
    df_city: pd.DataFrame,
) -> go.Figure:

    title = "Contribution Margin per Order by City (After Fixed Store Costs)"

    if df_city.empty:
        return empty_chart("No city-wise data available.", title)

    required = ["city", "cm_per_order"]
    validate_columns(df_city, required)

    df = df_city[required].copy()

    df["cm_per_order"] = pd.to_numeric(
        df["cm_per_order"],
        errors="coerce",
    )

    df = df.dropna(subset=["city", "cm_per_order"])

    if df.empty:
        return empty_chart("No valid city-wise data available.", title)

    colors = [
        GREEN if value >= 0 else RED
        for value in df["cm_per_order"]
    ]

    fig = go.Figure(
        go.Bar(
            x=df["city"],
            y=df["cm_per_order"],
            marker_color=colors,
            text=[
                f"₹{value:,.2f}"
                for value in df["cm_per_order"]
            ],
            textposition="outside",
            hovertemplate=(
                "City: %{x}<br>"
                "CM per Order: ₹%{y:,.2f}<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title=title,
        xaxis_title="City",
        yaxis=dict(
            title="Contribution Margin per Order (₹)",
            tickprefix="₹",
            zeroline=True,
        ),
        showlegend=False,
    )

    return format_layout(fig, 420)


# ---------------------------------------------------------
# 4. WEEKLY NOVELTY DECAY
# ---------------------------------------------------------

def plot_novelty_curve(
    df_weekly: pd.DataFrame,
) -> go.Figure:

    title = "Novelty Decay: Weekly Night Orders per Assigned User"

    if df_weekly.empty:
        return empty_chart("No weekly experiment data available.", title)

    required = [
        "launch_week",
        "control_orders_per_user",
        "free_delivery_orders_per_user",
    ]

    validate_columns(df_weekly, required)

    df = df_weekly[required].copy()

    for col in required:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna().sort_values("launch_week")

    if df.empty:
        return empty_chart("No valid weekly experiment data available.", title)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["launch_week"],
            y=df["control_orders_per_user"],
            name="Control (₹25 Fee)",
            mode="lines+markers",
            line=dict(color=GREY, width=3),
            marker=dict(size=8),
            hovertemplate=(
                "Week: %{x}<br>"
                "Control: %{y:.4f} orders/user"
                "<extra></extra>"
            ),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df["launch_week"],
            y=df["free_delivery_orders_per_user"],
            name="Free Delivery (₹0 Fee)",
            mode="lines+markers",
            line=dict(color=BLUE, width=3),
            marker=dict(size=8),
            hovertemplate=(
                "Week: %{x}<br>"
                "Free Delivery: %{y:.4f} orders/user"
                "<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title=title,
        xaxis=dict(
            title="Launch Week",
            dtick=1,
        ),
        yaxis_title="Night Orders per Assigned User",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )

    return format_layout(fig, 420)
