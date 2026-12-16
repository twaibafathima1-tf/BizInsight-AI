import plotly.express as px
from analysis.business_metrics import add_financial_columns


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

    return {
        "trend_chart": trend_fig.to_html(full_html=False, include_plotlyjs=True),
    
        "category_chart": category_fig.to_html(full_html=False, include_plotlyjs=False),
        "region_chart": region_fig.to_html(full_html=False, include_plotlyjs=False),
        "top_products": by_product.to_dict(orient="records"),
    }