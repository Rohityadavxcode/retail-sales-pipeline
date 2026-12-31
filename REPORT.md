# Project Report: Retail Sales Data Engineering Pipeline

## 1. Project Overview

This report documents the design, implementation, testing, and verified outputs of the **Retail Sales Data Engineering Pipeline** built using Python, Pandas, MySQL, and SQL on Ubuntu 26.04.1 LTS.

- **Raw dataset:** 42 realistic retail sales records (`data/raw/retail_sales_raw.csv`)
- **Cleaned dataset:** 29 validated records (`data/processed/retail_sales_cleaned.csv`)
- **Date coverage:** `2026-01-05` to `2026-04-23`
- **Database target:** MySQL 8.4 (`retail_db.sales`)

---

## 2. Why This Project Was Created

Beginners often learn Python syntax, Pandas commands, and SQL queries separately without seeing how they connect in a real workflow. This project bridges that gap with a small, readable, end-to-end ETL pipeline that solves real data quality problems and stores analysis-ready data in a relational database.

---

## 3. Why Each Technology & Library Was Selected

| Technology / Library | Installed Version | Why It Was Selected |
| --- | --- | --- |
| **Python** | 3.14.4 | Beginner-friendly language widely used in Data Engineering |
| **Pandas** | 3.1.2 | Clean, concise API for reading CSVs, handling nulls, duplicates, and calculations |
| **MySQL** | 8.4.13 | Industry-standard relational database; already installed and active on Ubuntu |
| **SQL** | — | Standard language for schema definition and business analytics |
| **mysql-connector-python** | 26.10.0 | Official MySQL driver for Python supporting parameterized queries and transactions |
| **python-dotenv** | 1.2.5 | Keeps DB passwords out of source code using a `.env` file |
| **unittest (stdlib)** | Built-in | Runs automated tests without adding extra dependencies |
| **Git & GitHub** | Git 2.53.0 | Version control and portfolio publishing |

Heavy distributed tools (Spark, Kafka, Airflow, Kubernetes, Docker) were intentionally excluded because they add unnecessary complexity for a 42-row beginner pipeline.

---

## 4. ETL Explanation

1. **Extract (`src/clean_data.py`):** Reads `data/raw/retail_sales_raw.csv` without modifying the original raw file.
2. **Transform (`src/clean_data.py`):** Trims whitespace, standardizes city names, removes exact duplicates, handles missing values, parses dates explicitly into `YYYY-MM-DD`, removes invalid numeric values, ensures unique `order_id`, and computes `total_amount = quantity * price`.
3. **Load (`src/load_data.py`):** Reads `data/processed/retail_sales_cleaned.csv`, validates `.env` credentials, connects to MySQL, creates the `sales` table if missing, and runs a parameterized `INSERT ... ON DUPLICATE KEY UPDATE` batch inside a transaction (`commit` on success, `rollback` on failure).

---

## 5. Data Cleaning Logic & Verified Counts

Raw file inspection:
- Total raw rows: **42**
- Raw missing cells: `customer_name` (2), `product` (1), `quantity` (1), `price` (1), `city` (1)

Cleaning steps applied in order:
1. Trim whitespace on text columns, convert `""` to `pd.NA`, normalize `city` to Title Case (`"  mumbai "` -> `"Mumbai"`, `"bengaluru"` -> `"Bengaluru"`).
2. Exact duplicate rows removed: **3** (`ORD1005`, `ORD1012`, `ORD1021`).
3. Missing `customer_name` filled with `"Unknown Customer"`: **2** (`ORD1007`, `ORD1036`). Filling preserves valid revenue while keeping missing identity transparent.
4. Rows dropped for missing `order_id`, `product`, `category`, or `city`: **2** (`ORD1014` missing city, `ORD1026` missing product).
5. Rows dropped for invalid dates: **2** (`ORD1017` = `bad_date`, `ORD1025` = `2026-13-45`). Explicit format parsing converted `12/01/2026` -> `2026-01-12`, `2026/01/28` -> `2026-01-28`, and `05-03-2026` -> `2026-03-05` without swapping ISO dates.
6. Rows dropped for missing or invalid `quantity`/`price`: **6** (`ORD1009` qty `-1`, `ORD1016` qty `0`, `ORD1019` missing price, `ORD1023` qty `"two"`, `ORD1031` missing qty, `ORD1038` qty `-3`).
7. Calculated `total_amount = round(quantity * price, 2)` and sorted by `order_date`, `order_id`.

Final result: **42 raw rows -> 29 clean rows (0 missing values, 0 duplicates).**

Check sum: `42 - 3 - 2 - 2 - 6 = 29`.

---

## 6. Database Design (`sql/schema.sql`)

```sql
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
```

- `order_id` is the `PRIMARY KEY`, guaranteeing one row per order and enabling idempotent `ON DUPLICATE KEY UPDATE` loads.
- `DECIMAL(10, 2)` and `DECIMAL(12, 2)` store currency exactly, avoiding floating-point rounding drift.
- `NOT NULL` enforces data completeness at the database layer.

---

## 7. SQL Query Explanations (`sql/analysis.sql`)

1. **Total Revenue:** `SUM(total_amount)` measures total sales earned.
2. **Top Five Selling Products:** `GROUP BY product`, sorted by `SUM(quantity) DESC` with revenue tie-breaker, `LIMIT 5`.
3. **Highest Revenue Generating City:** `GROUP BY city`, sorted by `SUM(total_amount) DESC`, `LIMIT 1`.
4. **Total Products Sold:** `SUM(quantity)` tracks total units shipped.
5. **Monthly Revenue:** `DATE_FORMAT(order_date, '%Y-%m')` groups orders chronologically to show trends.
6. **Best Performing Category:** `GROUP BY category`, sorted by `SUM(total_amount) DESC`, `LIMIT 1`.
7. **Average Order Value (AOV):** `AVG(total_amount)` tracks average spend per order.

---

## 8. Execution Flow

1. User runs `python src/main.py`.
2. `main.py` executes `run_cleaning()` -> prints inspection summaries -> writes `data/processed/retail_sales_cleaned.csv`.
3. `main.py` executes `load_csv_to_mysql()` -> reads `.env` -> connects to MySQL -> ensures `sales` table exists -> runs parameterized batch UPSERT -> commits transaction -> prints row count.
4. On any error, `main.py` prints a clear `[ERROR]` message and exits with status code `1`.

---

## 9. Testing Results (Actual, Verified)

| Test Area | Result | Evidence |
| --- | --- | --- |
| Raw CSV reading | **PASS** | Loaded 42 rows with all 8 expected columns |
| Duplicate removal | **PASS** | Removed 3 exact duplicate rows |
| Missing value handling | **PASS** | Filled 2 customer names; dropped 2 rows missing product/city |
| Date conversion (including ISO day/month accuracy) | **PASS** | Caught and fixed `dayfirst=True` bug; 2 invalid dates dropped; `2026-03-01` verified as March 1 |
| Invalid quantity / missing price filtering | **PASS** | Dropped 6 rows (`-1`, `0`, `-3`, `"two"`, missing qty, missing price) |
| Revenue calculation | **PASS** | Verified `total_amount == round(quantity * price, 2)` on all 29 rows |
| Missing `.env` validation | **PASS** | `src/main.py` exited with code `1` and clear `.env` setup message |
| Simulated MySQL error handling | **PASS** | `load_csv_to_mysql` raised `RuntimeError` cleanly without hiding the error |
| Unit test suite (`tests/test_pipeline.py`) | **PASS** | `Ran 6 tests in 0.026s — OK` |
| **Live MySQL insertion & `sql/analysis.sql` execution** | **PENDING MANUAL SETUP** | MySQL 8.4.13 is running (`active`), but `root@localhost` requires `auth_socket` (Error 1698) and no passworded user / `.env` exists yet |

> **Honesty note:** No live MySQL rows were inserted or queried during automated build because database credentials are not configured yet. Follow the MySQL setup commands in `README.md` to execute `src/load_data.py` and `sql/analysis.sql` live.

---

## 10. Business Insights (Cross-Checked via Pandas on Cleaned CSV)

*The values below were calculated directly from `data/processed/retail_sales_cleaned.csv` using Pandas to verify the same logic defined in `sql/analysis.sql`:*

- **Total Orders:** 29
- **Total Revenue:** ₹249,950.00
- **Total Units Sold:** 64
- **Average Order Value (AOV):** ₹8,618.97
- **Top City:** **Mumbai** — ₹70,150.00 (28.07% of revenue)
- **Best Category:** **Electronics** — ₹168,150.00 across 29 units (67.27% of revenue)

**Top 5 Selling Products (by units sold):**

| Product | Units Sold | Product Revenue (₹) |
| --- | ---: | ---: |
| Wireless Mouse | 9 | 6,750.00 |
| Cotton T-Shirt | 7 | 4,550.00 |
| USB-C Hub | 5 | 6,000.00 |
| Notebook Pack | 5 | 1,250.00 |
| Headphones | 4 | 11,200.00 |

**Monthly Revenue:**

| Month | Orders | Monthly Revenue (₹) |
| --- | ---: | ---: |
| 2026-01 | 9 | 91,050.00 |
| 2026-02 | 6 | 30,550.00 |
| 2026-03 | 8 | 88,350.00 |
| 2026-04 | 6 | 40,000.00 |

**City Revenue:**

| City | Revenue (₹) |
| --- | ---: |
| Mumbai | 70,150.00 |
| Hyderabad | 64,200.00 |
| Bengaluru | 46,700.00 |
| Pune | 28,650.00 |
| Delhi | 22,350.00 |
| Chennai | 17,900.00 |

**Category Revenue:**

| Category | Units Sold | Revenue (₹) |
| --- | ---: | ---: |
| Electronics | 29 | 168,150.00 |
| Furniture | 7 | 37,500.00 |
| Home Appliances | 11 | 24,400.00 |
| Apparel | 12 | 18,650.00 |
| Stationery | 5 | 1,250.00 |

**Key takeaway:** January and March peaked sharply because each month included a high-ticket Laptop sale (₹55,000). **Wireless Mouse** led unit volume, while **Electronics** dominated revenue.

---

## 11. Challenges Faced & Fixed

1. **Silent Date Swapping Bug in Pandas:** Using `pd.to_datetime(..., format="mixed", dayfirst=True)` misread ISO dates like `2026-03-01` as `2026-01-03` (January 3 instead of March 1). Caught by inspecting the cleaned CSV and monthly revenue breakdown. **Fix:** Replaced with an explicit `parse_order_date()` helper checking `["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y"]` in order, plus unit tests covering both ISO and DD-MM-YYYY formats.
2. **MySQL Local Authentication:** Ubuntu's default MySQL 8.4 uses `auth_socket` for `root@localhost` (Error 1698). Documented the exact commands to create a dedicated `retail_user` and `.env` file instead of hardcoding credentials.

---

## 12. What Was Learned

- Why raw data must never be edited or overwritten directly.
- Difference between filling missing values (`customer_name`) vs dropping incomplete rows (`product`, `city`, `price`).
- Why explicit date parsing beats guesswork when formats are mixed.
- How parameterized SQL queries and `ON DUPLICATE KEY UPDATE` make pipelines safe and re-runnable.
- Why automated verification catches subtle bugs that look fine at first glance.

---

## 13. Future Improvements

- Add structured Python `logging` to write execution history to a log file.
- Export SQL analysis results automatically into a CSV summary report or simple Matplotlib chart.
- Add a rejection log (`data/processed/rejected_rows.csv`) so bad rows can be audited instead of simply dropped.
- Integrate with a real MySQL user in local CI once credentials are configured.

---

## 14. Conclusion

The **Retail Sales Data Engineering Pipeline** is clean, modular, tested, and ready for GitHub publication. All independent ETL stages, documentation, unit tests, and security hygiene checks are complete; only the local MySQL user/password setup in `.env` remains before executing live database loads and SQL queries.
