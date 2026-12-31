"""Run the complete Retail Sales ETL pipeline with one command.

Usage:
    python src/main.py
"""

import sys

from clean_data import CLEANED_DATA_PATH, RAW_DATA_PATH, run_cleaning
from load_data import load_csv_to_mysql


def run_pipeline():
    """Execute Extract -> Transform -> Save -> Load in sequence."""
    print("==============================================")
    print("  RETAIL SALES DATA ENGINEERING PIPELINE")
    print("==============================================")

    # Step 1 & 2: Read raw CSV, clean it, and save the processed CSV.
    print("\n[STEP 1/2] Reading, cleaning, and saving retail sales data...")
    try:
        cleaned_df = run_cleaning(RAW_DATA_PATH, CLEANED_DATA_PATH)
        print(f"[OK] Cleaning finished. Ready rows: {len(cleaned_df)}")
    except Exception as error:
        print(f"[ERROR] Cleaning step failed: {error}")
        return False

    # Step 3: Load cleaned CSV records into MySQL.
    print("\n[STEP 2/2] Loading cleaned records into MySQL...")
    try:
        loaded_count = load_csv_to_mysql(CLEANED_DATA_PATH)
        print(f"[OK] Database load finished. Records processed: {loaded_count}")
    except Exception as error:
        print(f"[ERROR] Database load step failed: {error}")
        print(
            "Tip: Check README.md for MySQL setup instructions "
            "and make sure your .env file has valid credentials."
        )
        return False

    print("\n==============================================")
    print("  PIPELINE COMPLETED SUCCESSFULLY")
    print("==============================================")
    return True


if __name__ == "__main__":
    success = run_pipeline()
    # Return exit code 0 on success, 1 on failure (standard CLI convention).
    sys.exit(0 if success else 1)
