import unittest
import pandas as pd
from analysis.data_cleaning import clean_sales_data
from analysis.business_metrics import calculate_kpis
from ai.business_assistant import answer_business_question


class TestBizInsight(unittest.TestCase):
    def setUp(self):
        self.sample_df = pd.DataFrame(
            [
                {
                    "Order_ID": 1,
                    "Date": "2026-01-05",
                    "Product": "Wireless Mouse",
                    "Category": "Electronics",
                    "Region": "South",
                    "Quantity": 2,
                    "Unit_Price": 500,
                    "Unit_Cost": 300,
                },
                {
                    "Order_ID": 1,
                    "Date": "2026-01-05",
                    "Product": "Wireless Mouse",
                    "Category": "Electronics",
                    "Region": "South",
                    "Quantity": 2,
                    "Unit_Price": 500,
                    "Unit_Cost": 300,
                },
                {
                    "Order_ID": 2,
                    "Date": "2026-01-06",
                    "Product": "Desk Lamp",
                    "Category": "Home Office",
                    "Region": "North",
                    "Quantity": None,
                    "Unit_Price": 1000,
                    "Unit_Cost": 600,
                },
            ]
        )

    def test_clean_sales_data_removes_duplicates_and_missing(self):
        cleaned, summary = clean_sales_data(self.sample_df)
        self.assertEqual(summary["original_rows"], 3)
        self.assertEqual(summary["duplicates_removed"], 1)
        self.assertEqual(summary["invalid_rows_removed"], 1)
        self.assertEqual(summary["cleaned_rows"], 1)
        self.assertEqual(len(cleaned), 1)

    def test_clean_sales_data_rejects_missing_columns(self):
        bad_df = pd.DataFrame([{"Order_ID": 1, "Product": "Mouse"}])
        cleaned, summary = clean_sales_data(bad_df)
        self.assertIsNone(cleaned)
        self.assertIn("error", summary)

    def test_calculate_kpis(self):
        cleaned, _ = clean_sales_data(self.sample_df)
        kpis = calculate_kpis(cleaned)
        self.assertEqual(kpis["total_revenue"], 1000.0)
        self.assertEqual(kpis["total_cost"], 600.0)
        self.assertEqual(kpis["gross_profit"], 400.0)
        self.assertEqual(kpis["profit_margin"], 40.0)
        self.assertEqual(kpis["total_orders"], 1)

    def test_ai_question_names_top_profit_product(self):
        cleaned, _ = clean_sales_data(self.sample_df)
        answer = answer_business_question(cleaned, "Which product made the most profit?")
        self.assertIn("Wireless Mouse", answer)
        self.assertIn("400.00", answer)


if __name__ == "__main__":
    unittest.main()