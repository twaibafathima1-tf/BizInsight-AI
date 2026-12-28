import os
from functools import wraps
import pandas as pd
from flask import Flask, Response, redirect, render_template, request, session, url_for
from fpdf import FPDF, XPos, YPos
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
import config
from analysis.data_cleaning import clean_sales_data
from analysis.business_metrics import calculate_kpis
from analysis.sales_analysis import build_charts_and_breakdowns
from ai.business_assistant import generate_executive_summary, answer_business_question
from database.db import (
    init_db,
    create_user,
    get_user_by_email,
    get_user_by_id,
    save_report,
    get_all_reports,
    get_report_by_id,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-on-render")
os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
init_db()


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


def get_user_cleaned_path(report_id=None):
    uid = session["user_id"]
    if report_id is not None:
        return os.path.join(config.UPLOAD_FOLDER, f"user_{uid}_report_{report_id}.csv")
    return os.path.join(config.UPLOAD_FOLDER, f"user_{uid}_cleaned.csv")


def pdf_safe(text):
    """Replace characters unsupported by built-in PDF Helvetica font."""
    return str(text).replace("₹", "Rs. ").encode("latin-1", "replace").decode("latin-1")


@app.context_processor
def inject_current_user():
    user = None
    if "user_id" in session:
        user = get_user_by_id(session["user_id"])
    return {"current_user": user}


@app.route("/")
def home():
    return render_template(
        "index.html",
        app_name=config.APP_NAME,
        tagline="Turn raw sales CSV and Excel files into clear business insights.",
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 6:
            return render_template("register.html", error="Please enter your name, email, and a password of at least 6 characters.")

        password_hash = generate_password_hash(password)
        user_id = create_user(name, email, password_hash)
        if user_id is None:
            return render_template("register.html", error="An account with that email already exists. Please log in.")

        session["user_id"] = user_id
        return redirect(url_for("upload"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = get_user_by_email(email)
        if not user or not check_password_hash(user["password_hash"], password):
            return render_template("login.html", error="Invalid email or password.")

        session["user_id"] = user["id"]
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or file.filename == "":
            return render_template("upload.html", error="Please choose a CSV or Excel file.")

        filename = secure_filename(file.filename)
        if not filename.lower().endswith((".csv", ".xlsx")):
            return render_template("upload.html", error="Only .csv and .xlsx files are supported.")

        filepath = os.path.join(config.UPLOAD_FOLDER, f"user_{session['user_id']}_{filename}")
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

            kpis = calculate_kpis(cleaned_df)
            exec_summary = generate_executive_summary(cleaned_df)["summary"]
            report_id = save_report(filename, kpis, exec_summary, user_id=session["user_id"])

            # Save both latest snapshot and per-report snapshot
            cleaned_df.to_csv(get_user_cleaned_path(), index=False)
            cleaned_df.to_csv(get_user_cleaned_path(report_id), index=False)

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


@app.route("/load_demo", methods=["POST"])
@login_required
def load_demo():
    demo_path = os.path.join(config.UPLOAD_FOLDER, "sample_sales.csv")
    if not os.path.exists(demo_path):
        return render_template("upload.html", error="Demo file (sample_sales.csv) was not found.")

    df = pd.read_csv(demo_path)
    cleaned_df, _ = clean_sales_data(df)
    if cleaned_df is None or cleaned_df.empty:
        return render_template("upload.html", error="Could not load demo data.")

    kpis = calculate_kpis(cleaned_df)
    exec_summary = generate_executive_summary(cleaned_df)["summary"]
    report_id = save_report("sample_sales.csv (Demo)", kpis, exec_summary, user_id=session["user_id"])

    cleaned_df.to_csv(get_user_cleaned_path(), index=False)
    cleaned_df.to_csv(get_user_cleaned_path(report_id), index=False)

    return redirect(url_for("dashboard", report_id=report_id))


@app.route("/dashboard")
@login_required
def dashboard():
    report_id = request.args.get("report_id", type=int)
    if report_id is not None:
        report = get_report_by_id(report_id, user_id=session["user_id"])
        report_path = get_user_cleaned_path(report_id)
        if report and os.path.exists(report_path):
            cleaned_path = report_path
        else:
            cleaned_path = get_user_cleaned_path()
    else:
        cleaned_path = get_user_cleaned_path()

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
@login_required
def reports():
    reports_list = get_all_reports(user_id=session["user_id"])
    return render_template("reports.html", reports=reports_list)


@app.route("/download_report/<int:report_id>")
@login_required
def download_report(report_id):
    report = get_report_by_id(report_id, user_id=session["user_id"])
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


@app.route("/download_report_pdf/<int:report_id>")
@login_required
def download_report_pdf(report_id):
    report = get_report_by_id(report_id, user_id=session["user_id"])
    if not report:
        return "Report not found", 404

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header bar
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_xy(15, 9)
    pdf.cell(0, 10, "BizInsight AI - Sales Report")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(15, 20)
    pdf.cell(0, 6, pdf_safe(f"Generated for: {report['filename']}   |   Date: {report['uploaded_at']}"))

    # KPI Summary
    pdf.set_text_color(15, 23, 42)
    pdf.set_xy(15, 42)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "Key Performance Metrics", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 11)
    pdf.set_fill_color(241, 245, 249)
    metrics = [
        ("Total Orders", str(report["total_orders"])),
        ("Total Revenue", f"Rs. {report['total_revenue']:,.2f}"),
        ("Gross Profit", f"Rs. {report['gross_profit']:,.2f}"),
        ("Profit Margin", f"{report['profit_margin']}%"),
    ]
    for label, value in metrics:
        pdf.set_x(15)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(60, 9, label, border=1, fill=True)
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(120, 9, pdf_safe(value), border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # Executive Summary
    pdf.ln(8)
    pdf.set_x(15)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, "Executive Summary", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)
    pdf.set_x(15)
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(180, 7, pdf_safe(report["summary_text"]))

    pdf_bytes = bytes(pdf.output())
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=bizinsight_report_{report_id}.pdf"},
    )


@app.route("/about")
def about():
    return f"<h1>About {config.APP_NAME}</h1><p>Built with Python, Flask, and Pandas.</p>"


if __name__ == "__main__":
    app.run(debug=config.DEBUG)