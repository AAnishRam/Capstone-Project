-- Class 3: Final Tables with Constraints
-- Production-ready tables with proper constraints, indexes, and relationships

USE adventureworks;

-- =====================================================
-- 1. CUSTOMERS DIMENSION TABLE
-- =====================================================

DROP TABLE IF EXISTS dim_customers;

CREATE TABLE dim_customers (
    customer_id INT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    full_name VARCHAR(101) GENERATED ALWAYS AS (CONCAT(first_name, ' ', last_name)) STORED,
    gender ENUM('M', 'F', 'Unknown') NOT NULL DEFAULT 'Unknown',
    email_address VARCHAR(255) UNIQUE,
    yearly_income DECIMAL(15,2),
    education VARCHAR(50),
    occupation VARCHAR(100),
    marital_status ENUM('Married', 'Single', 'Unknown') NOT NULL DEFAULT 'Unknown',
    birth_date DATE,
    age_category ENUM('18-25', '26-35', '36-45', '46-55', '56-65', '65+') GENERATED ALWAYS AS (
        CASE 
            WHEN TIMESTAMPDIFF(YEAR, birth_date, CURDATE()) BETWEEN 18 AND 25 THEN '18-25'
            WHEN TIMESTAMPDIFF(YEAR, birth_date, CURDATE()) BETWEEN 26 AND 35 THEN '26-35'
            WHEN TIMESTAMPDIFF(YEAR, birth_date, CURDATE()) BETWEEN 36 AND 45 THEN '36-45'
            WHEN TIMESTAMPDIFF(YEAR, birth_date, CURDATE()) BETWEEN 46 AND 55 THEN '46-55'
            WHEN TIMESTAMPDIFF(YEAR, birth_date, CURDATE()) BETWEEN 56 AND 65 THEN '56-65'
            WHEN TIMESTAMPDIFF(YEAR, birth_date, CURDATE()) > 65 THEN '65+'
            ELSE NULL
        END
    ) STORED,
    income_category ENUM('Low', 'Medium', 'High', 'Very High') GENERATED ALWAYS AS (
        CASE 
            WHEN yearly_income < 30000 THEN 'Low'
            WHEN yearly_income BETWEEN 30000 AND 60000 THEN 'Medium'
            WHEN yearly_income BETWEEN 60001 AND 100000 THEN 'High'
            WHEN yearly_income > 100000 THEN 'Very High'
            ELSE NULL
        END
    ) STORED,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Constraints
    CONSTRAINT chk_yearly_income CHECK (yearly_income >= 0),
    CONSTRAINT chk_email_format CHECK (email_address REGEXP '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

-- Indexes for customers
CREATE INDEX idx_customer_name ON dim_customers(last_name, first_name);
CREATE INDEX idx_customer_email ON dim_customers(email_address);
CREATE INDEX idx_customer_income ON dim_customers(yearly_income);
CREATE INDEX idx_customer_education ON dim_customers(education);
CREATE INDEX idx_customer_occupation ON dim_customers(occupation);

-- =====================================================
-- 2. PRODUCTS DIMENSION TABLE
-- =====================================================

DROP TABLE IF EXISTS dim_products;

CREATE TABLE dim_products (
    product_id INT PRIMARY KEY,
    product_name VARCHAR(255) NOT NULL,
    product_category VARCHAR(100) NOT NULL,
    product_subcategory VARCHAR(100),
    product_cost DECIMAL(15,2) NOT NULL,
    product_price DECIMAL(15,2) NOT NULL,
    profit_margin DECIMAL(5,2) GENERATED ALWAYS AS (
        CASE 
            WHEN product_cost > 0 THEN ((product_price - product_cost) / product_cost) * 100
            ELSE NULL
        END
    ) STORED,
    price_category ENUM('Budget', 'Standard', 'Premium', 'Luxury') GENERATED ALWAYS AS (
        CASE 
            WHEN product_price < 50 THEN 'Budget'
            WHEN product_price BETWEEN 50 AND 200 THEN 'Standard'
            WHEN product_price BETWEEN 201 AND 500 THEN 'Premium'
            WHEN product_price > 500 THEN 'Luxury'
            ELSE NULL
        END
    ) STORED,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Constraints
    CONSTRAINT chk_product_cost CHECK (product_cost >= 0),
    CONSTRAINT chk_product_price CHECK (product_price >= 0),
    CONSTRAINT chk_price_vs_cost CHECK (product_price >= product_cost)
);

-- Indexes for products
CREATE INDEX idx_product_name ON dim_products(product_name);
CREATE INDEX idx_product_category ON dim_products(product_category);
CREATE INDEX idx_product_subcategory ON dim_products(product_subcategory);
CREATE INDEX idx_product_price ON dim_products(product_price);
CREATE INDEX idx_profit_margin ON dim_products(profit_margin);

-- =====================================================
-- 3. SALES TERRITORY DIMENSION TABLE
-- =====================================================

DROP TABLE IF EXISTS dim_sales_territory;

CREATE TABLE dim_sales_territory (
    territory_id INT PRIMARY KEY,
    region VARCHAR(100) NOT NULL,
    country VARCHAR(100) NOT NULL,
    territory_name VARCHAR(150) GENERATED ALWAYS AS (CONCAT(region, ' - ', country)) STORED,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Indexes for territory
CREATE INDEX idx_territory_region ON dim_sales_territory(region);
CREATE INDEX idx_territory_country ON dim_sales_territory(country);

-- =====================================================
-- 4. DATE DIMENSION TABLE
-- =====================================================

DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year INT NOT NULL,
    quarter INT NOT NULL,
    month INT NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    week_of_year INT NOT NULL,
    day_of_month INT NOT NULL,
    day_of_week INT NOT NULL,
    day_name VARCHAR(20) NOT NULL,
    is_weekend BOOLEAN GENERATED ALWAYS AS (day_of_week IN (1, 7)) STORED,
    is_holiday BOOLEAN DEFAULT FALSE,
    fiscal_year INT GENERATED ALWAYS AS (
        CASE 
            WHEN month >= 7 THEN year + 1
            ELSE year
        END
    ) STORED,
    fiscal_quarter INT GENERATED ALWAYS AS (
        CASE 
            WHEN month IN (7, 8, 9) THEN 1
            WHEN month IN (10, 11, 12) THEN 2
            WHEN month IN (1, 2, 3) THEN 3
            WHEN month IN (4, 5, 6) THEN 4
        END
    ) STORED,
    
    -- Constraints
    CONSTRAINT chk_quarter CHECK (quarter BETWEEN 1 AND 4),
    CONSTRAINT chk_month CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT chk_day_of_month CHECK (day_of_month BETWEEN 1 AND 31),
    CONSTRAINT chk_day_of_week CHECK (day_of_week BETWEEN 1 AND 7)
);

-- Indexes for date
CREATE INDEX idx_date_year ON dim_date(year);
CREATE INDEX idx_date_quarter ON dim_date(quarter);
CREATE INDEX idx_date_month ON dim_date(month);
CREATE INDEX idx_date_fiscal_year ON dim_date(fiscal_year);

-- =====================================================
-- 5. SALES FACT TABLE
-- =====================================================

DROP TABLE IF EXISTS fact_sales;

CREATE TABLE fact_sales (
    sales_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    sales_order_number VARCHAR(50) NOT NULL,
    customer_id INT NOT NULL,
    product_id INT NOT NULL,
    territory_id INT,
    order_date_key INT NOT NULL,
    ship_date_key INT,
    order_quantity INT NOT NULL,
    unit_price DECIMAL(15,4) NOT NULL,
    unit_cost DECIMAL(15,4),
    sales_amount DECIMAL(15,2) NOT NULL,
    cost_amount DECIMAL(15,2) GENERATED ALWAYS AS (order_quantity * unit_cost) STORED,
    profit_amount DECIMAL(15,2) GENERATED ALWAYS AS (sales_amount - (order_quantity * unit_cost)) STORED,
    discount_amount DECIMAL(15,2) DEFAULT 0,
    tax_amount DECIMAL(15,2) DEFAULT 0,
    total_amount DECIMAL(15,2) GENERATED ALWAYS AS (sales_amount + tax_amount - discount_amount) STORED,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    CONSTRAINT fk_sales_customer FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    CONSTRAINT fk_sales_product FOREIGN KEY (product_id) REFERENCES dim_products(product_id),
    CONSTRAINT fk_sales_territory FOREIGN KEY (territory_id) REFERENCES dim_sales_territory(territory_id),
    CONSTRAINT fk_sales_order_date FOREIGN KEY (order_date_key) REFERENCES dim_date(date_key),
    CONSTRAINT fk_sales_ship_date FOREIGN KEY (ship_date_key) REFERENCES dim_date(date_key),
    
    -- Check Constraints
    CONSTRAINT chk_order_quantity CHECK (order_quantity > 0),
    CONSTRAINT chk_unit_price CHECK (unit_price >= 0),
    CONSTRAINT chk_unit_cost CHECK (unit_cost >= 0),
    CONSTRAINT chk_sales_amount CHECK (sales_amount >= 0),
    CONSTRAINT chk_discount_amount CHECK (discount_amount >= 0),
    CONSTRAINT chk_tax_amount CHECK (tax_amount >= 0)
);

-- Indexes for fact table
CREATE INDEX idx_sales_customer ON fact_sales(customer_id);
CREATE INDEX idx_sales_product ON fact_sales(product_id);
CREATE INDEX idx_sales_territory ON fact_sales(territory_id);
CREATE INDEX idx_sales_order_date ON fact_sales(order_date_key);
CREATE INDEX idx_sales_order_number ON fact_sales(sales_order_number);
CREATE INDEX idx_sales_amount ON fact_sales(sales_amount);
CREATE UNIQUE INDEX idx_sales_order_product ON fact_sales(sales_order_number, product_id);

-- =====================================================
-- 6. CUSTOMER SUMMARY TABLE (Aggregated)
-- =====================================================

DROP TABLE IF EXISTS customer_summary;

CREATE TABLE customer_summary (
    customer_id INT PRIMARY KEY,
    total_orders INT NOT NULL DEFAULT 0,
    total_spent DECIMAL(15,2) NOT NULL DEFAULT 0,
    avg_order_value DECIMAL(15,2) NOT NULL DEFAULT 0,
    total_items_purchased INT NOT NULL DEFAULT 0,
    first_purchase_date DATE,
    last_purchase_date DATE,
    customer_lifetime_days INT GENERATED ALWAYS AS (
        CASE 
            WHEN first_purchase_date IS NOT NULL AND last_purchase_date IS NOT NULL 
            THEN DATEDIFF(last_purchase_date, first_purchase_date)
            ELSE NULL
        END
    ) STORED,
    customer_tier ENUM('Bronze', 'Silver', 'Gold', 'Platinum', 'Diamond') NOT NULL DEFAULT 'Bronze',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key
    CONSTRAINT fk_summary_customer FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    
    -- Check Constraints
    CONSTRAINT chk_total_orders CHECK (total_orders >= 0),
    CONSTRAINT chk_total_spent CHECK (total_spent >= 0),
    CONSTRAINT chk_avg_order_value CHECK (avg_order_value >= 0),
    CONSTRAINT chk_total_items CHECK (total_items_purchased >= 0)
);

-- =====================================================
-- 7. PRODUCT PERFORMANCE TABLE (Aggregated)
-- =====================================================

DROP TABLE IF EXISTS product_performance_summary;

CREATE TABLE product_performance_summary (
    product_id INT PRIMARY KEY,
    total_orders INT NOT NULL DEFAULT 0,
    total_quantity_sold INT NOT NULL DEFAULT 0,
    total_revenue DECIMAL(15,2) NOT NULL DEFAULT 0,
    total_profit DECIMAL(15,2) NOT NULL DEFAULT 0,
    avg_order_value DECIMAL(15,2) NOT NULL DEFAULT 0,
    profit_margin_percent DECIMAL(5,2),
    performance_rank INT,
    performance_category ENUM('Top Performer', 'Good Performer', 'Average', 'Poor Performer') DEFAULT 'Average',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    -- Foreign Key
    CONSTRAINT fk_performance_product FOREIGN KEY (product_id) REFERENCES dim_products(product_id),
    
    -- Check Constraints
    CONSTRAINT chk_perf_total_orders CHECK (total_orders >= 0),
    CONSTRAINT chk_perf_quantity_sold CHECK (total_quantity_sold >= 0),
    CONSTRAINT chk_perf_revenue CHECK (total_revenue >= 0)
);

-- =====================================================
-- 8. VIEWS FOR EASY QUERYING
-- =====================================================

-- Customer Sales View
CREATE OR REPLACE VIEW v_customer_sales AS
SELECT 
    c.customer_id,
    c.full_name,
    c.email_address,
    c.yearly_income,
    c.income_category,
    c.education,
    c.occupation,
    cs.total_orders,
    cs.total_spent,
    cs.avg_order_value,
    cs.customer_tier,
    cs.first_purchase_date,
    cs.last_purchase_date,
    cs.customer_lifetime_days
FROM dim_customers c
LEFT JOIN customer_summary cs ON c.customer_id = cs.customer_id;

-- Product Sales View
CREATE OR REPLACE VIEW v_product_sales AS
SELECT 
    p.product_id,
    p.product_name,
    p.product_category,
    p.product_subcategory,
    p.product_price,
    p.price_category,
    p.profit_margin,
    ps.total_orders,
    ps.total_quantity_sold,
    ps.total_revenue,
    ps.total_profit,
    ps.performance_category
FROM dim_products p
LEFT JOIN product_performance_summary ps ON p.product_id = ps.product_id;

-- Monthly Sales Summary View
CREATE OR REPLACE VIEW v_monthly_sales_summary AS
SELECT 
    d.year,
    d.month,
    d.month_name,
    d.quarter,
    COUNT(DISTINCT f.sales_order_number) as total_orders,
    COUNT(DISTINCT f.customer_id) as unique_customers,
    SUM(f.sales_amount) as total_sales,
    AVG(f.sales_amount) as avg_order_value,
    SUM(f.order_quantity) as total_quantity,
    SUM(f.profit_amount) as total_profit
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY d.year, d.month, d.month_name, d.quarter
ORDER BY d.year, d.month;

-- Territory Performance View
CREATE OR REPLACE VIEW v_territory_performance AS
SELECT 
    t.territory_id,
    t.region,
    t.country,
    t.territory_name,
    COUNT(DISTINCT f.sales_order_number) as total_orders,
    COUNT(DISTINCT f.customer_id) as unique_customers,
    SUM(f.sales_amount) as total_sales,
    AVG(f.sales_amount) as avg_order_value,
    SUM(f.profit_amount) as total_profit,
    RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) as sales_rank
FROM dim_sales_territory t
LEFT JOIN fact_sales f ON t.territory_id = f.territory_id
GROUP BY t.territory_id, t.region, t.country, t.territory_name
ORDER BY total_sales DESC;