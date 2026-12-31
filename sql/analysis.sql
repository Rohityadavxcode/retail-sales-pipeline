-- =============================================================================
-- Retail Sales Data Engineering Pipeline
-- File: sql/analysis.sql
-- Purpose: Answer 7 key business questions from the cleaned sales table.
-- =============================================================================

USE retail_db;

-- -----------------------------------------------------------------------------
-- Query 1: Total Revenue
-- English: Adds up total_amount across all valid orders.
-- Hinglish: Sabhi orders ka total_amount jod kar company ki kul kamai nikalta hai.
-- Business importance: Shows overall sales performance at a glance.
-- -----------------------------------------------------------------------------
SELECT
    ROUND(SUM(total_amount), 2) AS total_revenue
FROM sales;

-- -----------------------------------------------------------------------------
-- Query 2: Top Five Selling Products (by Quantity Sold)
-- English: Groups orders by product, sums quantity sold, sorts highest first,
--          and keeps the top 5 rows.
-- Hinglish: Har product ko group karke batata hai ki kaunse 5 products sabse zyada bike.
-- Business importance: Helps teams stock popular items and avoid running out.
-- -----------------------------------------------------------------------------
SELECT
    product,
    SUM(quantity) AS total_units_sold,
    ROUND(SUM(total_amount), 2) AS product_revenue
FROM sales
GROUP BY product
ORDER BY total_units_sold DESC, product_revenue DESC
LIMIT 5;

-- -----------------------------------------------------------------------------
-- Query 3: Highest Revenue Generating City
-- English: Groups sales by city, calculates total revenue per city, and returns
--          the single highest-earning city.
-- Hinglish: Har shehar ki total kamai nikal kar sabse zyada revenue dene wala city dikhata hai.
-- Business importance: Guides marketing spend and warehouse/delivery planning.
-- -----------------------------------------------------------------------------
SELECT
    city,
    ROUND(SUM(total_amount), 2) AS city_revenue
FROM sales
GROUP BY city
ORDER BY city_revenue DESC
LIMIT 1;

-- -----------------------------------------------------------------------------
-- Query 4: Total Products Sold (Total Units)
-- English: Adds up the quantity column for every order.
-- Hinglish: Pure dataset mein kul kitne items (units) bike, uska count nikalta hai.
-- Business importance: Tracks sales volume separately from revenue (high volume vs high price).
-- -----------------------------------------------------------------------------
SELECT
    SUM(quantity) AS total_products_sold
FROM sales;

-- -----------------------------------------------------------------------------
-- Query 5: Monthly Revenue
-- English: Formats order_date into YYYY-MM, groups by month, and sums revenue
--          in chronological order.
-- Hinglish: Har mahine (YYYY-MM) ki alag-alag kamai dikhata hai taaki growth trend dikhe.
-- Business importance: Reveals seasonality, growth trends, and slow months.
-- -----------------------------------------------------------------------------
SELECT
    DATE_FORMAT(order_date, '%Y-%m') AS sales_month,
    COUNT(*) AS total_orders,
    ROUND(SUM(total_amount), 2) AS monthly_revenue
FROM sales
GROUP BY sales_month
ORDER BY sales_month ASC;

-- -----------------------------------------------------------------------------
-- Query 6: Best Performing Product Category
-- English: Groups sales by category, sums revenue, and returns the top category.
-- Hinglish: Kaunsi product category sabse zyada kamai kar rahi hai, woh nikalta hai.
-- Business importance: Shows which category drives the business and deserves investment.
-- -----------------------------------------------------------------------------
SELECT
    category,
    SUM(quantity) AS units_sold,
    ROUND(SUM(total_amount), 2) AS category_revenue
FROM sales
GROUP BY category
ORDER BY category_revenue DESC
LIMIT 1;

-- -----------------------------------------------------------------------------
-- Query 7: Average Order Value (AOV)
-- English: Calculates the average total_amount across all valid orders.
-- Hinglish: Ek average order par customer kitne rupaye kharch karta hai, woh batata hai.
-- Business importance: Higher AOV means more revenue per customer without extra traffic.
-- -----------------------------------------------------------------------------
SELECT
    ROUND(AVG(total_amount), 2) AS average_order_value
FROM sales;
