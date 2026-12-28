import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from analysis.business_metrics import add_financial_columns


def build_forecast_chart(by_date, days_ahead=30):
    """Build a 30-day linear trend revenue forecast using NumPy."""
    if len(by_date) < 2:
        return "", None

    temp = by_date.copy()
    temp["Date_dt"] = pd.to_datetime(temp["Date"], errors="coerce")
    temp = temp.dropna(subset=["Date_dt"]).sort_values("Date_dt")
    if len(temp) < 2:
        return "", None

    # Convert dates to numeric day offsets for linear regression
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
            line=dict(color="#0284c7", width=2.5),
        )
    )
    forecast_fig.add_trace(
        go.Scatter(
            x=future_dates,
            y=y_future,
            mode="lines",
            name="30-Day Forecast",
            line=dict(color="#f97316", width=2.5, dash="dash"),
        )
    )
    forecast_fig.update_layout(
        title="30-Day Revenue Forecast (Linear Trend)",
        xaxis_title="Date",
        yaxis_title="Revenue (₹)",
        margin=dict(l=20, r=20, t=45, b=20),
        height=340,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    forecast_total = round(float(np.sum(y_future)), 2)
    return forecast_fig.to_html(full_html=False, include_plotlyjs=False), forecast_total


def build_charts_and_breakdowns(df):
    """Analyze sales by date, category, product, and region, and build Plotly charts."""
    if df is None or df.empty:
        return None

    df = add_financial_columns(df)

    # 1. Grouped breakdowns using Pandas groupby()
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

    # 2. Interactive Plotly charts
    trend_fig = px.line(
        by_date,
        x="Date",
        y="Revenue",
        markers=True,
        title="Revenue Trend Over Time",
    )
    trend_fig.update_layout(margin=dict(l=20, r=20, t=40, b=20), height=320)

    category_fig = px.bar(
        by_category,
        x="Category",
        y="Revenue",
        color="Category",
        title="Revenue by Category",
    )
    category_fig.update_layout(
        margin=dict(l=20, r=20, t=40, b=20), height=320, showlegend=False
    )

    region_fig = px.bar(
        by_region,
        x="Region",
        y="Profit",
        color="Region",
        title="Gross Profit by Region",
    )
    region_fig.update_layout(
        margin=dict(l=20, r=20, t=40, b=20), height=320, showlegend=False
    )

    forecast_chart, forecast_total = build_forecast_chart(by_date, days_ahead=30)

    return {
        "trend_chart": trend_fig.to_html(full_html=False, include_plotlyjs=True),
        "category_chart": category_fig.to_html(full_html=False, include_plotlyjs=False),
        "region_chart": region_fig.to_html(full_html=False, include_plotlyjs=False),
        "forecast_chart": forecast_chart,
        "forecast_total": forecast_total,
        "top_products": by_product.to_dict(orient="records"),
    }