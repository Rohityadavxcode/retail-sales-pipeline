# Beginner Learning Guide: Retail Sales Data Engineering Pipeline

Welcome! This guide explains every part of this project in **simple English and Hinglish**. You do not need any previous Data Engineering experience.

---

## 1. What Is an ETL Pipeline?

**ETL** stands for **Extract -> Transform -> Load**.

- **Extract:** Read messy raw data from a source (`data/raw/retail_sales_raw.csv`).
- **Transform:** Clean the data, fix mistakes, and calculate new columns (`src/clean_data.py`).
- **Load:** Save clean data into a database (`src/load_data.py` -> MySQL `retail_db.sales`).

**Hinglish:**
Sochiye ki ek factory hai:
- **Extract** = kachha maal (raw data) lena.
- **Transform** = kachhe maal ko saaf karke sahi shape dena (cleaning & calculation).
- **Load** = final product ko godown (MySQL database) mein safely rakhna, jisse baad mein reports ban sakein.

---

## 2. How Data Moves Between Files

```text
data/raw/retail_sales_raw.csv   (RAW / MESSY - never edit this directly!)
            |
            v
    src/clean_data.py           (Reads, inspects, cleans, calculates total_amount)
            |
            v
data/processed/retail_sales_cleaned.csv   (CLEAN CSV - ready to load)
            |
            v
     src/load_data.py           (Reads clean CSV, reads .env, inserts into MySQL)
            |
            v
    MySQL: retail_db.sales      (Permanent structured table)
            |
            v
     sql/analysis.sql           (Answers 7 business questions)
```

`src/main.py` acts like a remote control: it runs `clean_data.py` first, and then `load_data.py`.

---

## 3. Why Each Technology and Library Is Used

| Tool / Library | Simple English | Hinglish |
| --- | --- | --- |
| **Python** | Main programming language that runs our scripts | Pipeline ka dimaag / automation script likhne ke liye |
| **Pandas** | Python library for reading, cleaning, and transforming tables (DataFrames) | Excel jaisa data Python ke andar handle karne ke liye |
| **MySQL** | Relational database to store clean data safely | Clean data ko permanently aur structured tarike se store karne ka system |
| **SQL** | Language used to create tables and ask questions about data | Database se baat karne aur report nikalne ki bhasha |
| **mysql-connector-python** | Bridge that lets Python connect to MySQL | Python ko MySQL se connect karne wala driver |
| **python-dotenv** | Reads secret settings from `.env` file | Passwords ko code ke bahar safely rakhne ke liye |
| **Git & GitHub** | Version control and online code hosting | Code ka history/backup rakhne aur portfolio dikhane ke liye |

---

## 4. Database Concepts Explained From Zero

In `sql/schema.sql`, we use these key words:

- **Database (`retail_db`):** A container (folder) that holds related tables.
  *Hinglish:* Ek bada folder jisme project ke saare tables rakhe jaate hain.
- **Table (`sales`):** Stores data in rows (orders) and columns (fields like `product`, `price`).
  *Hinglish:* Excel sheet jisme rows = har order, columns = details.
- **PRIMARY KEY (`order_id`):** A unique ID for every row. MySQL stops duplicate IDs from entering.
  *Hinglish:* Roll number ya Aadhaar number jaisa unique ID — do orders ka same ID nahi ho sakta.
- **`VARCHAR(n)`:** Variable-length text, up to `n` characters (e.g., `VARCHAR(100)` for `customer_name`).
  *Hinglish:* Text data store karne ke liye, jaise naam, city, product.
- **`INT`:** Whole number without decimals (used for `quantity`).
  *Hinglish:* Poora number (1, 2, 5 — decimal nahi).
- **`DECIMAL(10, 2)`:** Exact number with up to 10 digits total and 2 digits after the decimal point (best for money like `price` and `total_amount`).
  *Hinglish:* Paise store karne ke liye best type, kyunki rounding error nahi hota.
- **`DATE`:** Calendar date stored in `YYYY-MM-DD` format (e.g., `2026-01-05`).
  *Hinglish:* Standard tarikh format.

---

## 5. Every Python File Explained

### A. `src/clean_data.py`

**Important variables:**
- `PROJECT_ROOT`: Finds the main project folder automatically using `Path(__file__).resolve().parent.parent`.
- `RAW_DATA_PATH`: Path to `data/raw/retail_sales_raw.csv`.
- `CLEANED_DATA_PATH`: Path to `data/processed/retail_sales_cleaned.csv`.
- `cleaned`: A copy of the raw DataFrame (`df.copy()`) so we never mutate the original data by mistake.
- `text_columns`: List of text columns we trim (`order_id`, `customer_name`, `product`, `category`, `city`).
- `column_order`: Controls the exact order of columns in the final CSV.

**Important functions:**
1. `parse_order_date(value)`: Tries explicit date formats (`%Y-%m-%d`, `%Y/%m/%d`, `%d/%m/%Y`, `%d-%m-%Y`) one by one so ISO dates like `2026-03-01` never get swapped to `2026-01-03` by `dayfirst=True`. Invalid dates return `pd.NaT`.
2. `load_raw_data(file_path)`: Uses `pd.read_csv(file_path)` to read the CSV into a DataFrame.
3. `inspect_data(df, label)`: Prints row count, column count, column names, and missing value counts (`df.isna().sum()`).
4. `clean_sales_data(df)`:
   - Strips extra spaces (`.str.strip()`) and turns `""` into `pd.NA`.
   - Converts `city` to Title Case (`.str.title()`, so `"  mumbai "` -> `"Mumbai"`).
   - Removes exact duplicate rows (`.drop_duplicates()`).
   - Fills missing `customer_name` with `"Unknown Customer"` (we keep the sale because the revenue still matters!).
   - Drops rows missing `order_id`, `product`, `category`, or `city` (we cannot analyze those properly).
   - Converts `order_date` using `.apply(parse_order_date)` and drops invalid dates like `"bad_date"` or `"2026-13-45"`.
   - Converts `quantity` and `price` with `pd.to_numeric(..., errors="coerce")`, turning `"two"` into `NaN`.
   - Filters out rows where `quantity <= 0` or `price <= 0`.
   - Ensures `order_id` is unique (needed for MySQL `PRIMARY KEY`).
   - Calculates `total_amount = (quantity * price).round(2)`.
5. `save_cleaned_data(df, output_path)`: Creates `data/processed/` if missing and writes the CSV with `index=False`.
6. `run_cleaning(...)`: Runs all steps in order.

**Small Pandas example:**
```python
import pandas as pd

df = pd.DataFrame({"price": [100, 200], "quantity": [2, 3]})
df["total_amount"] = df["price"] * df["quantity"]
print(df)
```

---

### B. `src/load_data.py`

**Important variables:**
- `ENV_PATH`: Path to the `.env` file holding your real MySQL password (ignored by Git!).
- `CREATE_TABLE_SQL`: Safety check SQL that creates the `sales` table if it does not exist yet.
- `UPSERT_SALE_SQL`: Uses `%s` placeholders (**parameterized query**) and `ON DUPLICATE KEY UPDATE`.
  *Hinglish:* Agar aap pipeline dobara chalayenge, toh same `order_id` duplicate nahi hoga — balki safely update ho jayega. Isko **idempotent** loading kehte hain.

**Important functions:**
1. `get_db_config()`: Calls `load_dotenv(ENV_PATH)` and reads `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` with `os.getenv(...)`.
2. `validate_db_config(config)`: Stops immediately with a clear `ValueError` if `.env` values are missing.
3. `connect_to_mysql(config)`: Opens a connection using `mysql.connector.connect(...)`.
4. `build_record_tuple(row)`: Converts one Pandas row into a plain Python tuple `(str, str, ..., int, float, float, str)` so MySQL connector never confuses Pandas types.
5. `load_csv_to_mysql(csv_path)`:
   - Reads cleaned CSV.
   - Runs `cursor.executemany(UPSERT_SALE_SQL, records)` for safe batch insertion.
   - Calls `connection.commit()` to save changes permanently.
   - Calls `connection.rollback()` if an error occurs so partial broken data is undone.
   - Always closes `cursor` and `connection` inside `finally`.

**Why parameterized SQL (`%s`) matters:**
Never write `f"INSERT INTO sales VALUES ('{product}')"`. If a product name has a quote (`'`), it breaks SQL and opens security holes (SQL injection). Using `%s` lets MySQL safely handle the values.

---

### C. `src/main.py`

**Important function:**
- `run_pipeline()`:
  1. Calls `run_cleaning(...)` inside `try / except`.
  2. Calls `load_csv_to_mysql(...)` inside `try / except`.
  3. Prints clear `[OK]` or `[ERROR]` messages and returns `True` or `False`.
  4. `sys.exit(0 if success else 1)` tells Ubuntu/GitHub/schedulers whether the run passed (`0`) or failed (`1`).

---

## 6. Every SQL Query Explained (`sql/analysis.sql`)

1. **Total Revenue** (`SUM(total_amount)`):
   Adds every order's total amount. *Hinglish:* Kul kamai.
2. **Top Five Selling Products** (`GROUP BY product`, `ORDER BY total_units_sold DESC`, `LIMIT 5`):
   Counts total units sold per product and keeps the top 5. *Hinglish:* Sabse zyada bikne wale 5 items.
3. **Highest Revenue Generating City** (`GROUP BY city`, `ORDER BY city_revenue DESC`, `LIMIT 1`):
   Finds which city brings the most money. *Hinglish:* Sabse zyada kamai wala shehar.
4. **Total Products Sold** (`SUM(quantity)`):
   Adds up all units sold across all orders. *Hinglish:* Kul kitne items bike.
5. **Monthly Revenue** (`DATE_FORMAT(order_date, '%Y-%m')`, `GROUP BY sales_month`):
   Groups sales by year-month (`2026-01`, `2026-02`, ...). *Hinglish:* Har mahine ki alag kamai.
6. **Best Performing Product Category** (`GROUP BY category`, `ORDER BY category_revenue DESC`, `LIMIT 1`):
   Finds which category earned the most. *Hinglish:* Sabse best category.
7. **Average Order Value (AOV)** (`AVG(total_amount)`):
   Average spend per order. *Hinglish:* Ek order par average kitne rupaye kharch hote hain.

---

## 7. What You Can Modify Independently

Once you run the pipeline, try changing:
- New rows in `data/raw/retail_sales_raw.csv` (always keep a backup copy of the original!).
- Cleaning rules in `src/clean_data.py` (for example, changing `"Unknown Customer"` to `"Guest"`).
- Extra analysis queries in `sql/analysis.sql`.
- Table columns in `sql/schema.sql` and `src/load_data.py`.

---

## 8. Common Errors and Solutions

| Error | Why It Happens | How to Fix |
| --- | --- | --- |
| `ModuleNotFoundError: No module named 'pandas'` | You ran system `python3` instead of `.venv/bin/python` | Activate venv: `source .venv/bin/activate` |
| `ValueError: Missing MySQL configuration in .env` | `.env` file does not exist or has empty values | Copy `.env.example` to `.env` and fill in your credentials |
| `Access denied for user` (Error 1045 / 1698) | Wrong MySQL username/password or `auth_socket` root login | Create a dedicated MySQL user with password (steps in `README.md`) |
| `Unknown database 'retail_db'` (Error 1049) | `sql/schema.sql` has not been run yet | Run `mysql -u <user> -p < sql/schema.sql` |
| `FileNotFoundError: retail_sales_cleaned.csv` | You ran `load_data.py` before `clean_data.py` | Run `python src/clean_data.py` or `python src/main.py` |
| `Can't connect to MySQL server` (Error 2003) | MySQL service is stopped | Run `sudo systemctl start mysql` |

---

## 9. Ten Self-Modification Tasks (Practice Without AI!)

Try these one by one. Hints are provided — try coding first before searching!

1. **Add a new product:** Add 2–3 orders for a new product (e.g., `"Tablet"`) to `data/raw/retail_sales_raw.csv`, re-run the pipeline, and check if it appears in `retail_sales_cleaned.csv`.
   *Hint:* Make sure every new row uses a unique `order_id` like `ORD1040`.

2. **Add a new city:** Add orders from a new city (e.g., `"Jaipur"` or `"Kolkata"`), intentionally typing one in lowercase (`"jaipur"`). Verify that `clean_data.py` converts it to `"Jaipur"`.
   *Hint:* Look at `.str.title()` in `src/clean_data.py`.

3. **Replace the dataset:** Create your own small CSV (15 rows of bookstore or cafe sales) and pass its path into `run_cleaning(...)`.
   *Hint:* Keep the same 8 column names first so nothing breaks.

4. **Add a discount column:** Add a `discount_percent` column (like `0`, `5`, `10`) to a copy of the raw CSV, then calculate `final_amount` in `src/clean_data.py`.
   *Hint:* `final_amount = total_amount * (1 - discount_percent / 100)`.

5. **Calculate profit:** Add a `cost_price` column (what the shop paid) and calculate `profit = (price - cost_price) * quantity`.
   *Hint:* Remember to filter out invalid negative `cost_price` values just like `price`.

6. **Create another SQL query:** In `sql/analysis.sql`, write a query to find the **top 3 customers by total spending** (excluding `"Unknown Customer"`).
   *Hint:* Use `WHERE customer_name <> 'Unknown Customer'`, `GROUP BY`, `ORDER BY ... DESC`, and `LIMIT 3`.

7. **Change the monthly revenue analysis:** Modify Query 5 in `sql/analysis.sql` to also show `average_order_value` for each month.
   *Hint:* Add `ROUND(AVG(total_amount), 2) AS avg_order_value` inside the `SELECT`.

8. **Add a new data validation rule:** Reject any order whose `quantity` is greater than `100` (suspicious bulk typo) in `src/clean_data.py`.
   *Hint:* Update the filter `(cleaned["quantity"] > 0) & (cleaned["quantity"] <= 100)`.

9. **Modify the database schema:** Add an `order_year INT` column (or `loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`) to `sql/schema.sql` and update `src/load_data.py` so it loads properly.
   *Hint:* Match the column list in `CREATE TABLE`, `INSERT`, and `build_record_tuple`.

10. **Add a new pipeline feature:** Add a simple summary report printout at the end of `src/clean_data.py` (or a new `src/report.py`) showing total revenue, top city, and total units sold directly from the cleaned CSV.
    *Hint:* Use `df["total_amount"].sum()` and `df.groupby("city")["total_amount"].sum().idxmax()`.
