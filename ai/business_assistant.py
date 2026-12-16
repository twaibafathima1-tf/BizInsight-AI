import json
import os
import urllib.request
from analysis.business_metrics import add_financial_columns, calculate_kpis


def build_metrics_context(df):
    """Compute verified facts from the DataFrame so the assistant never invents numbers."""
    if df is None or df.empty:
        return None

    df = add_financial_columns(df)
    kpis = calculate_kpis(df)

    by_product = (
        df.groupby("Product", as_index=False)[["Quantity", "Revenue", "Profit"]]
        .sum()
        .sort_values("Revenue", ascending=False)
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
    by_date = (
        df.groupby("Date", as_index=False)[["Revenue", "Profit"]]
        .sum()
        .sort_values("Revenue", ascending=False)
    )

    avg_order_value = round(kpis["total_revenue"] / kpis["total_orders"], 2) if kpis["total_orders"] else 0.0

    return {
        "kpis": kpis,
        "avg_order_value": avg_order_value,
        "products": by_product.to_dict(orient="records"),
        "categories": by_category.to_dict(orient="records"),
        "regions": by_region.to_dict(orient="records"),
        "top_product": by_product.iloc[0].to_dict(),
        "top_profit_product": by_product.sort_values("Profit", ascending=False).iloc[0].to_dict(),
        "top_qty_product": by_product.sort_values("Quantity", ascending=False).iloc[0].to_dict(),
        "lowest_product": by_product.iloc[-1].to_dict(),
        "top_category": by_category.iloc[0].to_dict(),
        "lowest_category": by_category.iloc[-1].to_dict(),
        "top_region": by_region.iloc[0].to_dict(),
        "lowest_region": by_region.iloc[-1].to_dict(),
        "peak_day": by_date.iloc[0].to_dict(),
        "lowest_day": by_date.iloc[-1].to_dict(),
    }


def generate_executive_summary(df):
    """Generate a grounded business summary, trend explanation, and action plan."""
    ctx = build_metrics_context(df)
    if not ctx:
        return {
            "summary": "No sales data available for the selected filters.",
            "trends": [],
            "actions": [],
        }

    k = ctx["kpis"]
    margin = k["profit_margin"]
    margin_health = "healthy" if margin >= 30 else "moderate" if margin >= 15 else "tight"

    summary = (
        f"Across {k['total_orders']} orders, total revenue reached ₹{k['total_revenue']:,.2f} "
        f"with ₹{k['gross_profit']:,.2f} in gross profit ({margin}% {margin_health} margin) "
        f"and an average order value of ₹{ctx['avg_order_value']:,.2f}."
    )

    trends = [
        f"Top category: {ctx['top_category']['Category']} led with ₹{ctx['top_category']['Revenue']:,.2f} in revenue.",
        f"Most profitable product: {ctx['top_profit_product']['Product']} earned ₹{ctx['top_profit_product']['Profit']:,.2f} profit on ₹{ctx['top_profit_product']['Revenue']:,.2f} revenue.",
        f"Strongest region: {ctx['top_region']['Region']} contributed ₹{ctx['top_region']['Revenue']:,.2f}; peak day was {ctx['peak_day']['Date']} (₹{ctx['peak_day']['Revenue']:,.2f}).",
    ]

    actions = [
        f"Prioritize stock and promotions for {ctx['top_profit_product']['Product']} and {ctx['top_category']['Category']}, your highest-profit drivers.",
        f"Boost outreach in {ctx['lowest_region']['Region']} (currently lowest at ₹{ctx['lowest_region']['Revenue']:,.2f}) with targeted bundles or discounts.",
        f"Review pricing or supplier cost for {ctx['lowest_product']['Product']} (₹{ctx['lowest_product']['Revenue']:,.2f} revenue) to lift overall margin.",
    ]

    return {"summary": summary, "trends": trends, "actions": actions}


def _ask_gemini_if_configured(ctx, question):
    """Optional: call Gemini API if GEMINI_API_KEY is set in environment variables."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    prompt = (
        "You are BizInsight AI, a concise business analyst. Answer the user's question using ONLY "
        "the verified JSON metrics below. Never invent numbers. Use ₹ for currency.\n\n"
        f"Metrics JSON:\n{json.dumps(ctx, indent=2)}\n\nQuestion: {question}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None


def answer_business_question(df, question):
    """Answer user questions strictly using calculated metrics (or Gemini API if configured)."""
    ctx = build_metrics_context(df)
    if not ctx:
        return "There is no data matching your current filters to answer that question."

    q = (question or "").strip().lower()
    if not q:
        return "Please enter a question about your revenue, profit, products, categories, or regions."

    # Use live Gemini API if GEMINI_API_KEY is set
    llm_reply = _ask_gemini_if_configured(ctx, question)
    if llm_reply:
        return llm_reply

    k = ctx["kpis"]
    total_rev = k["total_revenue"] or 1

    # 1. Check if user asked about a specific Product, Category, or Region by name
    for p in ctx["products"]:
        if p["Product"].lower() in q:
            share = round((p["Revenue"] / total_rev) * 100, 1)
            margin = round((p["Profit"] / p["Revenue"]) * 100, 1) if p["Revenue"] else 0.0
            return (
                f"{p['Product']} sold {int(p['Quantity'])} units, generating ₹{p['Revenue']:,.2f} "
                f"in revenue ({share}% of total) and ₹{p['Profit']:,.2f} in gross profit ({margin}% margin)."
            )

    for c in ctx["categories"]:
        if c["Category"].lower() in q:
            share = round((c["Revenue"] / total_rev) * 100, 1)
            return (
                f"The {c['Category']} category generated ₹{c['Revenue']:,.2f} in revenue ({share}% of total) "
                f"and ₹{c['Profit']:,.2f} in gross profit."
            )

    for r in ctx["regions"]:
        if r["Region"].lower() in q:
            share = round((r["Revenue"] / total_rev) * 100, 1)
            return (
                f"The {r['Region']} region contributed ₹{r['Revenue']:,.2f} in revenue ({share}% of total) "
                f"and ₹{r['Profit']:,.2f} in gross profit."
            )

    # 2. Product-level questions (checked BEFORE general profit/revenue!)
    if any(word in q for word in ["product", "item", "selling", "sold"]):
        if any(word in q for word in ["lowest", "worst", "least", "bottom"]):
            lp = ctx["lowest_product"]
            return f"Your lowest-revenue product is {lp['Product']} with ₹{lp['Revenue']:,.2f} revenue and ₹{lp['Profit']:,.2f} profit ({int(lp['Quantity'])} units)."
        if any(word in q for word in ["quantity", "units", "most sold"]):
            qp = ctx["top_qty_product"]
            return f"Your highest-volume product is {qp['Product']} with {int(qp['Quantity'])} units sold (₹{qp['Revenue']:,.2f} revenue, ₹{qp['Profit']:,.2f} profit)."
        if "profit" in q:
            pp = ctx["top_profit_product"]
            return f"{pp['Product']} made the most profit at ₹{pp['Profit']:,.2f} (from ₹{pp['Revenue']:,.2f} revenue across {int(pp['Quantity'])} units)."
        tp = ctx["top_product"]
        return f"Your top-revenue product is {tp['Product']} at ₹{tp['Revenue']:,.2f} revenue and ₹{tp['Profit']:,.2f} profit ({int(tp['Quantity'])} units)."

    # 3. Category & Region questions
    if "category" in q or "categories" in q:
        tc, lc = ctx["top_category"], ctx["lowest_category"]
        return f"{tc['Category']} leads all categories with ₹{tc['Revenue']:,.2f} revenue (₹{tc['Profit']:,.2f} profit), while {lc['Category']} is lowest at ₹{lc['Revenue']:,.2f}."

    if "region" in q or "area" in q or "location" in q:
        tr, lr = ctx["top_region"], ctx["lowest_region"]
        return f"{tr['Region']} is your strongest region with ₹{tr['Revenue']:,.2f} revenue (₹{tr['Profit']:,.2f} profit), while {lr['Region']} is lowest at ₹{lr['Revenue']:,.2f}."

    # 4. Date / Peak / Trend questions
    if any(word in q for word in ["day", "date", "peak", "when", "trend"]):
        pk, lw = ctx["peak_day"], ctx["lowest_day"]
        return f"Peak sales occurred on {pk['Date']} (₹{pk['Revenue']:,.2f} revenue, ₹{pk['Profit']:,.2f} profit), while the slowest day was {lw['Date']} (₹{lw['Revenue']:,.2f})."

    # 5. Overall Profit / Revenue / Recommendations
    if any(word in q for word in ["profit", "margin", "cost"]):
        return f"Overall gross profit is ₹{k['gross_profit']:,.2f} on ₹{k['total_cost']:,.2f} cost, giving a {k['profit_margin']}% profit margin."

    if any(word in q for word in ["revenue", "sales", "total", "average", "aov"]):
        return f"Total revenue is ₹{k['total_revenue']:,.2f} across {k['total_orders']} orders, with an average order value of ₹{ctx['avg_order_value']:,.2f}."

    if any(word in q for word in ["recommend", "suggest", "action", "improve", "advice"]):
        exec_data = generate_executive_summary(df)
        return " | ".join(exec_data["actions"])

    exec_data = generate_executive_summary(df)
    return exec_data["summary"] + " " + exec_data["trends"][0]