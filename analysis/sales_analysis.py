import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from analysis.business_metrics import add_financial_columns


def calculate_health_score(df, by_date):
    """Transparent 0-100 Business Health Score calculated from real data."""
    revenue = float(df["Revenue"].sum())
    profit = float(df["Profit"].sum())
    orders = int(len(df))
    unique_products = int(df["Product"].nunique()) if "Product" in df.columns else 0
    margin = (profit / revenue * 100.0) if revenue > 0 else 0.0

    # 1. Margin component (max 40 pts; 40%+ margin earns full score)
    margin_pts = max(0.0, min((margin / 40.0) * 40.0, 40.0))

    # 2. Trend component (max 30 pts based on daily revenue slope)
    trend_note = "Insufficient dates"
    trend_pts = 18.0
    if len(by_date) >= 2:
        temp = by_date.copy()
        temp["Date_dt"] = pd.to_datetime(temp["Date"], errors="coerce")
        temp = temp.dropna(subset=["Date_dt"]).sort_values("Date_dt")
        if len(temp) >= 2:
            x = (temp["Date_dt"] - temp["Date_dt"].min()).dt.days.to_numpy(dtype=float)
            y = temp["Revenue"].to_numpy(dtype=float)
            slope, _ = np.polyfit(x, y, 1)
            if slope > 0:
                trend_pts = 30.0
                trend_note = "Upward revenue trend"
            elif slope == 0:
                trend_pts = 20.0
                trend_note = "Flat revenue trend"
            else:
                trend_pts = 12.0
                trend_note = "Downward trend — monitor sales"

    # 3. Product diversity (max 15 pts; 5+ unique products = full score)
    diversity_pts = min(unique_products * 3.0, 15.0)

    # 4. Order volume (max 15 pts; 8+ orders = full score)
    volume_pts = min(orders * 2.0, 15.0)

    score = int(round(min(margin_pts + trend_pts + diversity_pts + volume_pts, 100.0)))

    if score >= 80:
        label = "Excellent!"
        color = "#16a34a"
        message = "Your sales metrics are strong across margin and trend."
    elif score >= 60:
        label = "Good"
        color = "#0284c7"
        message = "Solid performance with room to lift margin or order volume."
    elif score >= 40:
        label = "Fair"
        color = "#d97706"
        message = "Watch your costs and focus on top-performing products."
    else:
        label = "Needs Attention"
        color = "#dc2626"
        message = "Low margin or declining trend — review pricing and costs."

    # SVG ring math (radius 52 -> circumference ≈ 326.7)
    circumference = 326.7
    dash_offset = round(circumference * (1 - score / 100.0), 1)

    return {
        "score": score,
        "label": label,
        "color": color,
        "message": message,
        "dash_offset": dash_offset,
        "margin_pts": round(margin_pts, 1),
        "trend_pts": round(trend_pts, 1),
        "trend_note": trend_note,
        "diversity_pts": round(diversity_pts, 1),
        "volume_pts": round(volume_pts, 1),
    }


def build_forecast_chart(by_date, days_ahead=30):
    """Build a 30-day linear trend revenue forecast using NumPy."""
    if len(by_date) < 2:
        return "", None

    temp = by_date.copy()
    temp["Date_dt"] = pd.to_datetime(temp["Date"], errors="coerce")
    temp = temp.dropna(subset=["Date_dt"]).sort_values("Date_dt")
    if len(temp) < 2:
        return "", None

    start_date = temp["Date_dt"].min()
    x_hist = (temp["Date_dt"] - start_date).dt.days.to_numpy(dtype=float)
    y_hist = temp["Revenue"].to_numpy(dtype=float)

    slope, intercept = np.polyfit(x_hist, y_hist, 1)

    last_date = temp["Date_dt"].max()
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=days_ahead, freq="D")
    x_future = (future_dates - start_date).days.to_numpy(dtype=float)
    y_future = np.maximum(slope * x_future + intercept, 0.0)

    forecast_fig = go.Figure()
    forecast_fig.add_trace(
        go.Scatter(
            x=temp["Date_dt"],
            y=y_hist,
            mode="lines+markers",
            name="Actual Revenue",
            line=dict(color="#2563eb", width=2.5),
        )
    )
    forecast_fig.add_trace(
        go.Scatter(
            x=future_dates,
            y=y_future,
            mode="lines",
            name="30-Day Forecast",
            line=dict(color="#7c3aed", width=2.5, dash="dash"),
        )
    )
    forecast_fig.update_layout(
        title="Sales Forecast (Next 30 Days)",
        xaxis_title="Date",
        yaxis_title="Revenue (₹)",
        margin=dict(l=20, r=20, t=50, b=75),
        height=320,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="top", y=-0.26, xanchor="center", x=0.5),
    )

    forecast_total = round(float(np.sum(y_future)), 2)
    return forecast_fig.to_html(full_html=False, include_plotlyjs=False), forecast_total


def build_charts_and_breakdowns(df):
    """Analyze sales by date, category, product, and region, and build Plotly charts."""
    if df is None or df.empty:
        return None

    df = add_financial_columns(df)

    by_date = (
        df.groupby("Date", as_index=False)[["Revenue", "Profit"]]
        .sum()
        .sort_values("Date")
    )
    by_category = (
        df.groupby("Category", as_index=False)[["Revenue", "Profit"]]
        .sum()
        .sort_values("Revenue", ascending=False)
    )
    by_region = (
        df.groupby("Region", as_index=False)[["Revenue", "Profit"]]
        .sum()
        .sort_values("Revenue", ascending=False)
    )
    by_product = (
        df.groupby("Product", as_index=False)[["Quantity", "Revenue", "Profit"]]
        .sum()
        .sort_values("Revenue", ascending=False)
    )

    trend_fig = px.line(
        by_date,
        x="Date",
        y="Revenue",
        markers=True,
        title="Revenue Trend",
    )
    trend_fig.update_traces(line=dict(color="#2563eb", width=2.5), marker=dict(size=7))
    trend_fig.update_layout(
        margin=dict(l=20, r=20, t=42, b=20),
        height=300,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )

    category_fig = px.bar(
        by_category,
        x="Category",
        y="Revenue",
        color="Category",
        title="Sales by Category",
        color_discrete_sequence=["#2563eb", "#06b6d4", "#7c3aed", "#10b981", "#f59e0b"],
    )
    category_fig.update_layout(
        margin=dict(l=20, r=20, t=42, b=20),
        height=300,
        showlegend=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )

    region_fig = px.bar(
        by_region,
        x="Region",
        y="Profit",
        color="Region",
        title="Gross Profit by Region",
        color_discrete_sequence=["#4f46e5", "#ef4444", "#10b981", "#a855f7"],
    )
    region_fig.update_layout(
        margin=dict(l=20, r=20, t=42, b=20),
        height=300,
        showlegend=False,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )

    forecast_chart, forecast_total = build_forecast_chart(by_date, days_ahead=30)
    health = calculate_health_score(df, by_date)

    return {
        "trend_chart": trend_fig.to_html(full_html=False, include_plotlyjs=True),
        "category_chart": category_fig.to_html(full_html=False, include_plotlyjs=False),
        "region_chart": region_fig.to_html(full_html=False, include_plotlyjs=False),
        "forecast_chart": forecast_chart,
        "forecast_total": forecast_total,
        "health": health,
        "top_products": by_product.to_dict(orient="records"),
    }