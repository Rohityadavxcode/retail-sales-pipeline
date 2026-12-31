"""Basic unit tests for the Retail Sales Data Engineering Pipeline.

Run with:
    python -m unittest tests/test_pipeline.py -v
"""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

# Add src/ to Python's import path so tests can import our modules directly.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import clean_data  # noqa: E402
import load_data  # noqa: E402


class TestRetailSalesPipeline(unittest.TestCase):
    """Verify CSV loading, data cleaning rules, and safe MySQL config checks."""

    def test_raw_csv_loads_with_expected_columns(self):
        df = clean_data.load_raw_data(clean_data.RAW_DATA_PATH)
        expected_columns = [
            "order_id",
            "order_date",
            "customer_name",
            "product",
            "category",
            "quantity",
            "price",
            "city",
        ]
        self.assertEqual(list(df.columns), expected_columns)
        self.assertGreaterEqual(len(df), 30)

    def test_cleaning_removes_duplicates_and_invalid_rows(self):
        sample = pd.DataFrame(
            [
                {
                    "order_id": "T1",
                    "order_date": "12/01/2026",
                    "customer_name": "Asha",
                    "product": "  Pen ",
                    "category": "Stationery",
                    "quantity": "2",
                    "price": "50.0",
                    "city": "  pune ",
                },
                # Exact duplicate of T1
                {
                    "order_id": "T1",
                    "order_date": "12/01/2026",
                    "customer_name": "Asha",
                    "product": "  Pen ",
                    "category": "Stationery",
                    "quantity": "2",
                    "price": "50.0",
                    "city": "  pune ",
                },
                # ISO date where day <= 12 must NOT swap month and day
                {
                    "order_id": "T2",
                    "order_date": "2026-03-01",
                    "customer_name": "",
                    "product": "Book",
                    "category": "Stationery",
                    "quantity": "3",
                    "price": "100.0",
                    "city": "delhi",
                },
                # YYYY/MM/DD format should also parse cleanly
                {
                    "order_id": "T7",
                    "order_date": "2026/01/28",
                    "customer_name": "Meena",
                    "product": "Marker",
                    "category": "Stationery",
                    "quantity": "1",
                    "price": "40.0",
                    "city": "Mumbai",
                },
                # DD-MM-YYYY format should parse as 5 March 2026
                {
                    "order_id": "T8",
                    "order_date": "05-03-2026",
                    "customer_name": "Kiran",
                    "product": "Folder",
                    "category": "Stationery",
                    "quantity": "2",
                    "price": "25.0",
                    "city": "Chennai",
                },
                # Invalid quantity (-1) should be dropped
                {
                    "order_id": "T3",
                    "order_date": "2026-01-16",
                    "customer_name": "Raj",
                    "product": "Book",
                    "category": "Stationery",
                    "quantity": "-1",
                    "price": "100.0",
                    "city": "Delhi",
                },
                # Invalid quantity (text) should be dropped
                {
                    "order_id": "T4",
                    "order_date": "2026-01-17",
                    "customer_name": "Raj",
                    "product": "Book",
                    "category": "Stationery",
                    "quantity": "two",
                    "price": "100.0",
                    "city": "Delhi",
                },
                # Invalid date should be dropped
                {
                    "order_id": "T5",
                    "order_date": "not-a-date",
                    "customer_name": "Raj",
                    "product": "Book",
                    "category": "Stationery",
                    "quantity": "1",
                    "price": "100.0",
                    "city": "Delhi",
                },
                # Missing price should be dropped
                {
                    "order_id": "T6",
                    "order_date": "2026-01-18",
                    "customer_name": "Raj",
                    "product": "Book",
                    "category": "Stationery",
                    "quantity": "1",
                    "price": None,
                    "city": "Delhi",
                },
            ]
        )

        cleaned = clean_data.clean_sales_data(sample)

        # T1, T7, T2, T8 should remain (sorted by date: Jan 12, Jan 28, Mar 1, Mar 5).
        self.assertEqual(list(cleaned["order_id"]), ["T1", "T7", "T2", "T8"])

        # Check date standardization (no month/day swap!).
        self.assertEqual(
            list(cleaned["order_date"]),
            ["2026-01-12", "2026-01-28", "2026-03-01", "2026-03-05"],
        )

        # Check text trimming and city capitalization.
        self.assertEqual(cleaned.loc[0, "product"], "Pen")
        self.assertEqual(cleaned.loc[0, "city"], "Pune")
        self.assertEqual(cleaned.loc[2, "city"], "Delhi")

        # Check missing customer name handling.
        self.assertEqual(cleaned.loc[2, "customer_name"], "Unknown Customer")

        # Check total_amount calculation.
        self.assertEqual(cleaned.loc[0, "total_amount"], 100.0)
        self.assertEqual(cleaned.loc[2, "total_amount"], 300.0)

    def test_cleaned_full_dataset_has_no_nulls_or_duplicates(self):
        raw_df = clean_data.load_raw_data(clean_data.RAW_DATA_PATH)
        cleaned_df = clean_data.clean_sales_data(raw_df)

        self.assertEqual(int(cleaned_df.isna().sum().sum()), 0)
        self.assertEqual(int(cleaned_df["order_id"].duplicated().sum()), 0)
        self.assertTrue((cleaned_df["quantity"] > 0).all())
        self.assertTrue((cleaned_df["price"] > 0).all())
        expected_total = (cleaned_df["quantity"] * cleaned_df["price"]).round(2)
        self.assertTrue((cleaned_df["total_amount"] == expected_total).all())

    def test_validate_db_config_raises_when_missing_credentials(self):
        bad_config = {
            "host": "localhost",
            "port": 3306,
            "user": "",
            "password": "",
            "database": "retail_db",
        }
        with self.assertRaises(ValueError):
            load_data.validate_db_config(bad_config)

    def test_build_record_tuple_returns_plain_python_types(self):
        row = pd.Series(
            {
                "order_id": "ORD1001",
                "order_date": "2026-01-05",
                "customer_name": "Aarav Sharma",
                "product": "Laptop",
                "category": "Electronics",
                "quantity": 1,
                "price": 55000.0,
                "total_amount": 55000.0,
                "city": "Mumbai",
            }
        )
        record = load_data.build_record_tuple(row)
        self.assertEqual(len(record), 9)
        self.assertIsInstance(record[5], int)
        self.assertIsInstance(record[6], float)
        self.assertIsInstance(record[7], float)

    def test_load_csv_to_mysql_handles_connection_error(self):
        fake_config = {
            "host": "localhost",
            "port": 3306,
            "user": "test_user",
            "password": "test_password",
            "database": "retail_db",
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_csv = Path(temp_dir) / "sample_cleaned.csv"
            pd.DataFrame(
                [
                    {
                        "order_id": "ORD9001",
                        "order_date": "2026-01-05",
                        "customer_name": "Test User",
                        "product": "Pen",
                        "category": "Stationery",
                        "quantity": 2,
                        "price": 10.0,
                        "total_amount": 20.0,
                        "city": "Pune",
                    }
                ]
            ).to_csv(temp_csv, index=False)

            with patch.object(load_data, "get_db_config", return_value=fake_config):
                with patch.object(
                    load_data,
                    "connect_to_mysql",
                    side_effect=load_data.Error("Simulated connection failure"),
                ):
                    with self.assertRaises(RuntimeError):
                        load_data.load_csv_to_mysql(temp_csv)


if __name__ == "__main__":
    unittest.main()
