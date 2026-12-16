import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.sales_analysis import build_tables, clean_data, load_data, run_analysis


class SalesAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.sample = pd.DataFrame(
            {
                " Sales ": [100, 100, 250, 80],
                "Quantityordered": [2, 2, 5, 1],
                "Orderdate": ["2024-01-15", "2024-01-15", "2024-02-02", "bad-date"],
                "Productline": ["Cars", "Cars", "Planes", "Cars"],
                "Territory": ["North", "North", "South", "North"],
                "Ordernumber": [1001, 1001, 1002, 1003],
            }
        )

    def test_cleaning_normalizes_fields_and_reports_changes(self):
        data, quality = clean_data(self.sample)

        self.assertEqual(list(data.columns)[:2], ["Sales", "Quantity Ordered"])
        self.assertEqual(quality["exact_duplicate_rows_removed"], 1)
        self.assertEqual(quality["invalid_dates"], 1)
        self.assertEqual(len(data), 3)

    def test_cleaning_rejects_colliding_normalized_columns(self):
        raw = pd.DataFrame({"Sales": [100.0], "Revenue": [50.0]})

        with self.assertRaisesRegex(ValueError, r"Sales.*Sales.*Revenue"):
            clean_data(raw)

    def test_load_data_reports_missing_input_file(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "missing.csv"

            with self.assertRaisesRegex(FileNotFoundError, "Dataset not found"):
                load_data(input_path)

    def test_load_data_requires_sales_column(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "without_sales.csv"
            pd.DataFrame({"Quantityordered": [2]}).to_csv(input_path, index=False)

            with self.assertRaisesRegex(ValueError, "must contain a sales or revenue column"):
                load_data(input_path)

    def test_tables_use_existing_product_territory_and_date_columns(self):
        data, _ = clean_data(self.sample)
        tables = build_tables(data)

        self.assertIn("sales_by_product_line", tables)
        self.assertIn("sales_by_territory", tables)
        self.assertIn("monthly_sales", tables)
        self.assertIn("metric_correlations", tables)
        self.assertNotIn("Ordernumber", tables["metric_correlations"].columns)
        self.assertEqual(tables["sales_by_product_line"].iloc[0]["Product Line"], "Planes")
        self.assertNotIn("profit", tables)

    def test_end_to_end_run_exports_tables_and_supported_charts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "sales.csv"
            output_dir = root / "results"
            self.sample.to_csv(input_path, index=False)

            result = run_analysis(input_path, output_dir)

            self.assertTrue((output_dir / "tables" / "run_summary.json").is_file())
            self.assertTrue((output_dir / "tables" / "sales_by_product_line.csv").is_file())
            self.assertTrue((output_dir / "figures" / "sales_by_territory.png").is_file())
            self.assertGreater(len(result["charts"]), 0)


if __name__ == "__main__":
    unittest.main()