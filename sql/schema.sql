-- =============================================================================
-- Retail Sales Data Engineering Pipeline
-- File: sql/schema.sql
-- Purpose: Create the MySQL database and sales table.
-- =============================================================================

-- 1. Create the database if it does not already exist.
--    A database is a container that holds related tables.
CREATE DATABASE IF NOT EXISTS retail_db;

-- 2. Select retail_db so all following commands run inside it.
USE retail_db;

-- 3. Create the sales table with beginner-friendly, accurate data types.
--    - VARCHAR(n): variable-length text up to n characters
--    - DATE:       calendar date stored as YYYY-MM-DD
--    - INT:        whole number (no decimals)
--    - DECIMAL(10, 2): exact number up to 10 digits, 2 after the decimal point
--                      (best for money because it avoids float rounding bugs)
--    - PRIMARY KEY: uniquely identifies every row and prevents duplicate order IDs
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
