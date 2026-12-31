"""Clean raw retail sales CSV data using Pandas.

This script reads the raw dataset, fixes common data quality issues,
calculates total_amount, and saves the cleaned dataset to data/processed/.
"""

from pathlib import Path
import pandas as pd

# Build file paths relative to the project root so the script works
# no matter which folder you run it from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "retail_sales_raw.csv"
CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "retail_sales_cleaned.csv"


DATE_FORMATS = ["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y"]


def parse_order_date(value):
    """Parse one date string safely without swapping year-month-day.

    Why not just use pd.to_datetime(..., format='mixed', dayfirst=True)?
    Because dayfirst=True can misread ISO dates like '2026-03-01' as Jan 3!
    Checking explicit formats keeps every date accurate and predictable.
    """
    if pd.isna(value):
        return pd.NaT

    text = str(value).strip()
    for date_format in DATE_FORMATS:
        parsed = pd.to_datetime(text, format=date_format, errors="coerce")
        if pd.notna(parsed):
            return parsed

    return pd.NaT


def load_raw_data(file_path):
    """Read the raw CSV file into a Pandas DataFrame."""
    return pd.read_csv(file_path)


def inspect_data(df, label="Raw data"):
    """Print basic summary info so beginners can see what is inside the DataFrame."""
    print(f"\n--- {label} Inspection ---")
    print(f"Rows: {len(df)}, Columns: {len(df.columns)}")
    print("Column names:", list(df.columns))
    print("Missing values per column:")
    print(df.isna().sum())


def clean_sales_data(df):
    """Clean raw sales records and return a clean, analysis-ready DataFrame."""
    # Work on a copy so we never accidentally change the original DataFrame.
    cleaned = df.copy()
    initial_rows = len(cleaned)

    # 1. Clean extra whitespace from text columns.
    #    Example: "  mumbai " becomes "mumbai", "  Wireless Mouse  " becomes "Wireless Mouse".
    text_columns = ["order_id", "customer_name", "product", "category", "city"]
    for column in text_columns:
        cleaned[column] = cleaned[column].astype("string").str.strip()
        # Turn empty strings ("") into proper missing values (pd.NA).
        cleaned[column] = cleaned[column].replace("", pd.NA)

    # Standardize city capitalization (e.g., "mumbai" -> "Mumbai").
    cleaned["city"] = cleaned["city"].str.title()

    # 2. Remove exact duplicate rows so we do not double-count sales.
    rows_before_dedup = len(cleaned)
    cleaned = cleaned.drop_duplicates()
    duplicates_removed = rows_before_dedup - len(cleaned)
    print(f"\nDuplicate rows removed: {duplicates_removed}")

    # 3. Handle missing values.
    #    Strategy A (Fill): If only customer_name is missing, keep the sale
    #    and label the customer as "Unknown Customer".
    missing_customers = int(cleaned["customer_name"].isna().sum())
    cleaned["customer_name"] = cleaned["customer_name"].fillna("Unknown Customer")
    print(f"Missing customer names filled with 'Unknown Customer': {missing_customers}")

    #    Strategy B (Drop): Drop rows missing order_id, product, category, or city
    #    because we cannot reliably group or analyze those orders.
    rows_before_drop = len(cleaned)
    cleaned = cleaned.dropna(subset=["order_id", "product", "category", "city"])
    dropped_missing_fields = rows_before_drop - len(cleaned)
    print(f"Rows dropped for missing order_id/product/category/city: {dropped_missing_fields}")

    # 4. Standardize order_date to YYYY-MM-DD.
    #    parse_order_date() checks explicit formats so '2026-03-01' stays March 1
    #    and '12/01/2026' is read as January 12. Invalid dates become NaT.
    cleaned["order_date"] = cleaned["order_date"].apply(parse_order_date)
    invalid_dates = int(cleaned["order_date"].isna().sum())
    cleaned = cleaned.dropna(subset=["order_date"])
    cleaned["order_date"] = cleaned["order_date"].dt.strftime("%Y-%m-%d")
    print(f"Rows dropped for invalid dates: {invalid_dates}")

    # 5. Convert quantity and price to numbers.
    #    Text like "two" becomes NaN so we can filter it out cleanly.
    cleaned["quantity"] = pd.to_numeric(cleaned["quantity"], errors="coerce")
    cleaned["price"] = pd.to_numeric(cleaned["price"], errors="coerce")

    # 6. Keep only rows with positive quantity (> 0) and positive price (> 0).
    rows_before_numeric_filter = len(cleaned)
    cleaned = cleaned.dropna(subset=["quantity", "price"])
    cleaned = cleaned[(cleaned["quantity"] > 0) & (cleaned["price"] > 0)]
    invalid_numeric_rows = rows_before_numeric_filter - len(cleaned)
    print(f"Rows dropped for missing or invalid quantity/price: {invalid_numeric_rows}")

    # Store quantity as a whole number and price rounded to 2 decimals.
    cleaned["quantity"] = cleaned["quantity"].astype(int)
    cleaned["price"] = cleaned["price"].round(2)

    # 7. Ensure order_id is unique (required because order_id is the SQL PRIMARY KEY).
    rows_before_pk = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["order_id"], keep="first")
    extra_id_dups = rows_before_pk - len(cleaned)
    if extra_id_dups > 0:
        print(f"Extra duplicate order_id rows removed: {extra_id_dups}")

    # 8. Calculate total_amount = quantity * price.
    cleaned["total_amount"] = (cleaned["quantity"] * cleaned["price"]).round(2)

    # Keep columns in a clean, logical order and sort by date then order_id.
    column_order = [
        "order_id",
        "order_date",
        "customer_name",
        "product",
        "category",
        "quantity",
        "price",
        "total_amount",
        "city",
    ]
    cleaned = cleaned[column_order].sort_values(["order_date", "order_id"])
    cleaned = cleaned.reset_index(drop=True)

    print(f"Cleaning complete: {initial_rows} raw rows -> {len(cleaned)} clean rows.")
    return cleaned


def save_cleaned_data(df, output_path):
    """Save the cleaned DataFrame to CSV (creating the folder if needed)."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Saved cleaned dataset to: {output_path}")


def run_cleaning(raw_path=RAW_DATA_PATH, output_path=CLEANED_DATA_PATH):
    """Run the full read -> inspect -> clean -> save flow."""
    raw_df = load_raw_data(raw_path)
    inspect_data(raw_df, label="Raw Data")
    cleaned_df = clean_sales_data(raw_df)
    inspect_data(cleaned_df, label="Cleaned Data")
    save_cleaned_data(cleaned_df, output_path)
    return cleaned_df


if __name__ == "__main__":
    run_cleaning()
