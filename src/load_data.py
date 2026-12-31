"""Load cleaned retail sales CSV data into MySQL safely.

Uses environment variables from .env (never hardcoded passwords),
parameterized SQL queries, and UPSERT logic to avoid duplicate records.
"""

import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "retail_sales_cleaned.csv"
ENV_PATH = PROJECT_ROOT / ".env"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS sales (
    order_id VARCHAR(20) PRIMARY KEY,
    order_date DATE NOT NULL,
    customer_name VARCHAR(100) NOT NULL,
    product VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    quantity INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    total_amount DECIMAL(12, 2) NOT NULL,
    city VARCHAR(50) NOT NULL
);
"""

# Parameterized SQL query using %s placeholders.
# This protects against SQL injection and avoids syntax bugs from quotes/text.
# ON DUPLICATE KEY UPDATE ensures re-running the pipeline does not fail or
# create duplicate orders.
UPSERT_SALE_SQL = """
INSERT INTO sales (
    order_id,
    order_date,
    customer_name,
    product,
    category,
    quantity,
    price,
    total_amount,
    city
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    order_date = VALUES(order_date),
    customer_name = VALUES(customer_name),
    product = VALUES(product),
    category = VALUES(category),
    quantity = VALUES(quantity),
    price = VALUES(price),
    total_amount = VALUES(total_amount),
    city = VALUES(city);
"""


def get_db_config():
    """Load MySQL connection settings from .env or environment variables."""
    load_dotenv(ENV_PATH)

    port_text = os.getenv("DB_PORT", "3306")
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(port_text),
        "user": os.getenv("DB_USER", ""),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "retail_db"),
    }


def validate_db_config(config):
    """Stop early with a clear message if required DB settings are missing."""
    required_keys = ["host", "user", "password", "database"]
    missing = [key for key in required_keys if not config.get(key)]

    if missing:
        raise ValueError(
            "Missing MySQL configuration in .env: "
            + ", ".join(missing)
            + ". Copy .env.example to .env and fill in your local MySQL credentials."
        )


def connect_to_mysql(config):
    """Open and return a connection to the MySQL database."""
    return mysql.connector.connect(
        host=config["host"],
        port=config["port"],
        user=config["user"],
        password=config["password"],
        database=config["database"],
    )


def build_record_tuple(row):
    """Convert one DataFrame row into a plain Python tuple for MySQL."""
    return (
        str(row["order_id"]),
        str(row["order_date"]),
        str(row["customer_name"]),
        str(row["product"]),
        str(row["category"]),
        int(row["quantity"]),
        float(row["price"]),
        float(row["total_amount"]),
        str(row["city"]),
    )


def load_csv_to_mysql(csv_path=CLEANED_DATA_PATH):
    """Read the cleaned CSV and insert/update every row in MySQL."""
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Cleaned CSV not found at {csv_path}. Run src/clean_data.py first."
        )

    config = get_db_config()
    validate_db_config(config)

    sales_df = pd.read_csv(csv_path)
    records = [build_record_tuple(row) for _, row in sales_df.iterrows()]

    connection = None
    cursor = None

    try:
        print(f"Connecting to MySQL database '{config['database']}' on {config['host']}...")
        connection = connect_to_mysql(config)
        cursor = connection.cursor()

        # Make sure the sales table exists before inserting rows.
        cursor.execute(CREATE_TABLE_SQL)

        # Insert all rows in one parameterized batch.
        cursor.executemany(UPSERT_SALE_SQL, records)

        # Save (commit) all changes permanently to MySQL.
        connection.commit()

        # Verify total row count inside the table.
        cursor.execute("SELECT COUNT(*) FROM sales;")
        total_in_table = cursor.fetchone()[0]

        print(f"Processed {len(records)} records into MySQL table 'sales'.")
        print(f"Total rows currently stored in 'sales': {total_in_table}")
        return len(records)

    except Error as error:
        if connection is not None and connection.is_connected():
            # Undo partial changes if something goes wrong mid-transaction.
            connection.rollback()
        raise RuntimeError(f"MySQL error while loading data: {error}") from error

    finally:
        # Always close cursor and connection to free database resources.
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    load_csv_to_mysql()
