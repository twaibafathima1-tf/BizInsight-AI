import pandas as pd

REQUIRED_COLUMNS = [
    "Order_ID",
    "Date",
    "Product",
    "Category",
    "Region",
    "Quantity",
    "Unit_Price",
    "Unit_Cost",
]


def clean_sales_data(df):
    """Validate columns, remove duplicates, and clean invalid or missing rows."""
    df = df.copy()
    df.columns = df.columns.str.strip()

    # 1. Validate required column names
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        return None, {
            "error": f"Missing required columns: {', '.join(missing_cols)}"
        }

    original_rows = len(df)

    # 2. Remove duplicate rows
    df = df.drop_duplicates()
    duplicates_removed = original_rows - len(df)

    # 3. Convert numeric and date columns safely
    for col in ["Quantity", "Unit_Price", "Unit_Cost"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    # 4. Drop rows with missing critical values or non-positive numbers
    before_drop = len(df)
    df = df.dropna(subset=["Order_ID", "Date", "Product", "Quantity", "Unit_Price", "Unit_Cost"])
    df = df[(df["Quantity"] > 0) & (df["Unit_Price"] > 0) & (df["Unit_Cost"] >= 0)]
    invalid_rows_removed = before_drop - len(df)

    # Format Date back to clean YYYY-MM-DD text for preview
    df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")

    summary = {
        "original_rows": original_rows,
        "duplicates_removed": duplicates_removed,
        "invalid_rows_removed": invalid_rows_removed,
        "cleaned_rows": len(df),
    }
    return df, summary