# BizInsight AI

A full-stack sales analytics and AI business assistant web application built with **Python, Flask, Pandas, NumPy, Plotly, and SQLite**.

## Key Features
- **CSV & Excel Upload:** Upload `.csv` or `.xlsx` sales files with automated column validation, duplicate removal, and missing/invalid row filtering.
- **Business Analytics Engine:** Calculates Total Revenue, Gross Profit, Profit Margin, and Total Orders using vectorized Pandas & NumPy operations.
- **Interactive Dashboard:** Explore revenue trends, category performance, regional profit, and top-performing products with interactive Plotly charts and date/category filters.
- **Grounded AI Business Assistant:** Generates executive summaries, trend explanations, and actionable recommendations strictly from calculated metrics (with optional Gemini API support via `GEMINI_API_KEY`).
- **SQLite Report History & Downloads:** Persists upload history in `bizinsight.db` and exports downloadable `.txt` business summaries.

## Tech Stack
- **Backend:** Python, Flask
- **Data & Charts:** Pandas, NumPy, Openpyxl, Plotly
- **Frontend:** HTML5, CSS3, JavaScript, Jinja2
- **Database:** SQLite (`sqlite3`)
- **Testing:** `unittest`

## Setup & Run Locally
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py