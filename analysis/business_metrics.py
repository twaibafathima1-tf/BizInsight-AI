import numpy as np


def add_financial_columns(df):
    """Add Revenue, Cost, and Profit columns to each sales row."""
    df = df.copy()
    df["Revenue"] = df["Quantity"] * df["Unit_Price"]
    df["Cost"] = df["Quantity"] * df["Unit_Cost"]
    df["Profit"] = df["Revenue"] - df["Cost"]
    return df


def calculate_kpis(df):
    """Calculate overall business KPIs using NumPy and Pandas."""
    if df is None or df.empty:
        return {
            "total_revenue": 0.0,
            "total_cost": 0.0,
            "gross_profit": 0.0,
            "profit_margin": 0.0,
            "total_orders": 0,
        }

    df = add_financial_columns(df)

    total_revenue = float(np.round(np.sum(df["Revenue"]), 2))
    total_cost = float(np.round(np.sum(df["Cost"]), 2))
    gross_profit = float(np.round(np.sum(df["Profit"]), 2))
    profit_margin = (
        float(np.round((gross_profit / total_revenue) * 100, 2))
        if total_revenue > 0
        else 0.0
    )

    return {
        "total_revenue": total_revenue,
        "total_cost": total_cost,
        "gross_profit": gross_profit,
        "profit_margin": profit_margin,
        "total_orders": int(len(df)),
    }