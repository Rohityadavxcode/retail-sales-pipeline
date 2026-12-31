# Retail Sales Data Engineering Pipeline (Python, Pandas & MySQL)

A beginner-friendly, end-to-end **ETL (Extract, Transform, Load)** portfolio project built with **Python, Pandas, MySQL, and SQL**. It cleans messy retail sales data, validates business rules, loads clean records safely into MySQL without duplicates, and answers 7 business analytics questions with SQL.

## Project Demo Video

[![Watch Retail Sales Pipeline Demo](demo/project-poster.jpg)](demo/project-demo.mp4)

- **Watch / Download the 45-second explainer video:** [demo/project-demo.mp4](demo/project-demo.mp4)

---

## Problem Statement

Raw retail sales CSV files often contain real-world data quality issues:
- Exact duplicate order rows that double-count revenue
- Missing values (blank customer names, products, prices, cities, quantities)
- Inconsistent and invalid dates (`12/01/2026`, `2026/01/28`, `05-03-2026`, `bad_date`, `2026-13-45`)
- Invalid quantities (negative numbers, zero, non-numeric text like `"two"`)
- Inconsistent text spacing and capitalization (`"  mumbai "`, `"bengaluru"`)

This pipeline automates turning that messy raw CSV into a clean, reliable MySQL table ready for SQL reporting.

---

## Technology Stack

- **Python 3** — pipeline orchestration and automation
- **Pandas** — CSV reading, cleaning, transformation, and validation
- **MySQL 8** — structured relational storage (`retail_db.sales`)
- **SQL** — schema design and business analytics queries
- **mysql-connector-python** — Python-to-MySQL database driver
- **python-dotenv** — secure credential loading via `.env`
- **Git & GitHub** — version control and portfolio hosting

---

## Architecture

```text
Raw CSV (data/raw/retail_sales_raw.csv)
            │
            ▼
  src/clean_data.py  (Extract & Transform using Pandas)
            │
            ▼
Cleaned CSV (data/processed/retail_sales_cleaned.csv)
            │
            ▼
  src/load_data.py   (Load into MySQL using .env + parameterized UPSERT)
            │
            ▼
   MySQL: retail_db.sales
            │
            ▼
   sql/analysis.sql  (7 Business Intelligence Queries)
```

`src/main.py` runs both the cleaning step and the database loading step with a single command.

---

## Project Folder Structure

```text
retail-sales-pipeline/
├── data/
│   ├── raw/
│   │   └── retail_sales_raw.csv         # Original messy dataset (42 rows, untouched)
│   └── processed/
│       └── retail_sales_cleaned.csv     # Cleaned dataset (29 rows, generated)
├── src/
│   ├── clean_data.py                    # Data inspection, cleaning & total_amount
│   ├── load_data.py                     # Safe MySQL loader (UPSERT + .env)
│   └── main.py                          # Single-command ETL pipeline runner
├── sql/
│   ├── schema.sql                       # Database & table creation SQL
│   └── analysis.sql                     # 7 SQL business queries (EN + Hinglish)
├── tests/
│   └── test_pipeline.py                 # Unit tests using Python unittest
├── .env.example                         # Credential template (safe to commit)
├── .gitignore                           # Excludes .venv, __pycache__, .env
├── requirements.txt                     # Pinned Python dependencies
├── README.md                            # Project overview & setup guide
├── REPORT.md                            # Detailed project & testing report
└── LEARNING_GUIDE.md                    # Beginner guide (EN + Hinglish) + 10 tasks
```

---

## Installation Instructions (Ubuntu)

### 1. Create and activate the Python virtual environment

```bash
cd ~/retail-sales-pipeline
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Set up the MySQL database and user

Make sure MySQL is running:

```bash
sudo systemctl status mysql
```

Create the database and table using `sql/schema.sql`, then create a dedicated local user (never use `root` with an empty password in scripts):

```bash
sudo mysql < sql/schema.sql
sudo mysql -e "
CREATE USER IF NOT EXISTS 'retail_user'@'localhost' IDENTIFIED BY 'ChooseAStrongPassword123!';
GRANT ALL PRIVILEGES ON retail_db.* TO 'retail_user'@'localhost';
FLUSH PRIVILEGES;
"
```

### 3. Configure `.env`

Copy `.env.example` to `.env` and fill in your local credentials:

```bash
cp .env.example .env
nano .env
```

Example `.env`:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=retail_user
DB_PASSWORD=ChooseAStrongPassword123!
DB_NAME=retail_db
```

> **Security:** `.env` is listed in `.gitignore`, so your password will never be committed to GitHub.

---

## Execution Instructions

### Run the full pipeline

```bash
source .venv/bin/activate
python src/main.py
```

### Run individual steps

```bash
# Step 1: Only clean the raw CSV
python src/clean_data.py

# Step 2: Only load cleaned CSV into MySQL (requires .env + MySQL user)
python src/load_data.py
```

### Run unit tests

```bash
python -m unittest tests/test_pipeline.py -v
```

### Run SQL business analysis (after MySQL setup & loading)

```bash
mysql -u retail_user -p retail_db < sql/analysis.sql
```

---

## Sample Output (Actual Run)

```text
==============================================
  RETAIL SALES DATA ENGINEERING PIPELINE
==============================================

[STEP 1/2] Reading, cleaning, and saving retail sales data...
Duplicate rows removed: 3
Missing customer names filled with 'Unknown Customer': 2
Rows dropped for missing order_id/product/category/city: 2
Rows dropped for invalid dates: 2
Rows dropped for missing or invalid quantity/price: 6
Cleaning complete: 42 raw rows -> 29 clean rows.
Saved cleaned dataset to: /home/rohit-yadav/retail-sales-pipeline/data/processed/retail_sales_cleaned.csv
[OK] Cleaning finished. Ready rows: 29
```

*(Step 2 requires your local `.env` MySQL credentials. Without `.env`, `src/main.py` exits cleanly with code `1` and displays clear setup guidance instead of hiding the error.)*

---

## Documentation

- **[LEARNING_GUIDE.md](LEARNING_GUIDE.md)** — Beginner-friendly English + Hinglish walkthrough of every file, function, SQL query, common errors, and 10 self-modification practice tasks.
- **[REPORT.md](REPORT.md)** — Complete engineering report with ETL design, data cleaning logic, testing results, verified business metrics, challenges, and future improvements.
