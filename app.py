import os
import pandas as pd
from flask import Flask, Response, render_template, request
from werkzeug.utils import secure_filename
import config
from analysis.data_cleaning import clean_sales_data
from analysis.business_metrics import calculate_kpis
from analysis.sales_analysis import build_charts_and_breakdowns
from ai.business_assistant import generate_executive_summary, answer_business_question
from database.db import init_db, save_report, get_all_reports, get_report_by_id

app = Flask(__name__)
os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
init_db()


@app.route("/")
def home():
    return render_template(
        "index.html",
        app_name=config.APP_NAME,
        tagline="Turn raw sales CSV and Excel files into clear business insights.",
    )


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or file.filename == "":
            return render_template("upload.html", error="Please choose a CSV or Excel file.")

        filename = secure_filename(file.filename)
        if not filename.lower().endswith((".csv", ".xlsx")):
            return render_template("upload.html", error="Only .csv and .xlsx files are supported.")

        filepath = os.path.join(config.UPLOAD_FOLDER, filename)
        file.save(filepath)

        try:
            if filename.lower().endswith(".csv"):
                df = pd.read_csv(filepath)
            else:
                df = pd.read_excel(filepath)

            cleaned_df, summary = clean_sales_data(df)
            if cleaned_df is None:
                return render_template("upload.html", error=summary["error"])

            if cleaned_df.empty:
                return render_template("upload.html", error="All rows were removed during cleaning. Check your data values.")

            cleaned_path = os.path.join(config.UPLOAD_FOLDER, "latest_cleaned.csv")
            cleaned_df.to_csv(cleaned_path, index=False)

            kpis = calculate_kpis(cleaned_df)
            exec_summary = generate_executive_summary(cleaned_df)["summary"]
            save_report(filename, kpis, exec_summary)

            preview_html = cleaned_df.head(10).to_html(classes="data-table", index=False)
            return render_template(
                "upload.html",
                filename=filename,
                summary=summary,
                preview_table=preview_html,
                total_rows=len(cleaned_df),
                total_cols=len(cleaned_df.columns),
            )
        except Exception as e:
            return render_template("upload.html", error=f"Could not read file: {e}")

    return render_template("upload.html")


@app.route("/dashboard")
def dashboard():
    cleaned_path = os.path.join(config.UPLOAD_FOLDER, "latest_cleaned.csv")
    if not os.path.exists(cleaned_path):
        return render_template("dashboard.html", has_data=False)

    df = pd.read_csv(cleaned_path)
    categories = sorted(df["Category"].dropna().unique().tolist())

    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")
    selected_category = request.args.get("category", "All")
    question = request.args.get("question", "")

    if start_date:
        df = df[df["Date"] >= start_date]
    if end_date:
        df = df[df["Date"] <= end_date]
    if selected_category and selected_category != "All":
        df = df[df["Category"] == selected_category]

    if df.empty:
        return render_template(
            "dashboard.html",
            has_data=True,
            kpis=None,
            charts=None,
            categories=categories,
            selected_category=selected_category,
            start_date=start_date,
            end_date=end_date,
            question=question,
        )

    kpis = calculate_kpis(df)
    charts = build_charts_and_breakdowns(df)
    ai_insights = generate_executive_summary(df)
    ai_answer = answer_business_question(df, question) if question.strip() else ""

    return render_template(
        "dashboard.html",
        has_data=True,
        kpis=kpis,
        charts=charts,
        ai_insights=ai_insights,
        ai_answer=ai_answer,
        categories=categories,
        selected_category=selected_category,
        start_date=start_date,
        end_date=end_date,
        question=question,
    )


@app.route("/reports")
def reports():
    reports_list = get_all_reports()
    return render_template("reports.html", reports=reports_list)


@app.route("/download_report/<int:report_id>")
def download_report(report_id):
    report = get_report_by_id(report_id)
    if not report:
        return "Report not found", 404

    content = (
        f"BizInsight AI — Business Sales Report\n"
        f"{'=' * 42}\n"
        f"File Name     : {report['filename']}\n"
        f"Uploaded On   : {report['uploaded_at']}\n"
        f"Total Orders  : {report['total_orders']}\n"
        f"Total Revenue : ₹{report['total_revenue']:,.2f}\n"
        f"Gross Profit  : ₹{report['gross_profit']:,.2f}\n"
        f"Profit Margin : {report['profit_margin']}%\n\n"
        f"Executive Summary:\n{report['summary_text']}\n"
    )
    return Response(
        content,
        mimetype="text/plain; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=bizinsight_report_{report_id}.txt"},
    )


@app.route("/about")
def about():
    return f"<h1>About {config.APP_NAME}</h1><p>Built with Python, Flask, and Pandas.</p>"


if __name__ == "__main__":
    app.run(debug=config.DEBUG)