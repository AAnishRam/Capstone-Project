-- Class 4: Business Insights Queries
-- 10 key business insights from Adventure Works data

USE adventureworks;

-- =====================================================
-- INSIGHT 1: Top 10 Customers by Revenue
-- =====================================================
SELECT 
    'Top 10 Customers by Revenue' as insight_name,
    ROW_NUMBER() OVER (ORDER BY cs.total_spent DESC) as rank_position,
    c.full_name,
    c.email_address,
    c.occupation,
    c.yearly_income,
    cs.total_orders,
    cs.total_spent,
    cs.avg_order_value,
    cs.customer_tier,
    DATEDIFF(cs.last_purchase_date, cs.first_purchase_date) as customer_lifetime_days
FROM dim_customers c
JOIN customer_summary cs ON c.customer_id = cs.customer_id
ORDER BY cs.total_spent DESC
LIMIT 10;

-- =====================================================
-- INSIGHT 2: Monthly Sales Trend Analysis
-- =====================================================
SELECT 
    'Monthly Sales Trend' as insight_name,
    d.year,
    d.month,
    d.month_name,
    COUNT(DISTINCT f.sales_order_number) as total_orders,
    SUM(f.sales_amount) as total_revenue,
    AVG(f.sales_amount) as avg_order_value,
    SUM(f.profit_amount) as total_profit,
    ROUND((SUM(f.profit_amount) / SUM(f.sales_amount)) * 100, 2) as profit_margin_percent,
    LAG(SUM(f.sales_amount)) OVER (ORDER BY d.year, d.month) as previous_month_revenue,
    ROUND(((SUM(f.sales_amount) - LAG(SUM(f.sales_amount)) OVER (ORDER BY d.year, d.month)) / 
           LAG(SUM(f.sales_amount)) OVER (ORDER BY d.year, d.month)) * 100, 2) as revenue_growth_percent
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;

-- =====================================================
-- INSIGHT 3: Product Category Performance
-- =====================================================
SELECT 
    'Product Category Performance' as insight_name,
    p.product_category,
    COUNT(DISTINCT p.product_id) as total_products,
    COUNT(DISTINCT f.sales_order_number) as total_orders,
    SUM(f.order_quantity) as total_quantity_sold,
    SUM(f.sales_amount) as total_revenue,
    AVG(f.sales_amount) as avg_order_value,
    SUM(f.profit_amount) as total_profit,
    ROUND((SUM(f.profit_amount) / SUM(f.sales_amount)) * 100, 2) as profit_margin_percent,
    RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) as revenue_rank
FROM dim_products p
LEFT JOIN fact_sales f ON p.product_id = f.product_id
GROUP BY p.product_category
ORDER BY total_revenue DESC;

-- =====================================================
-- INSIGHT 4: Customer Segmentation Analysis
-- =====================================================
SELECT 
    'Customer Segmentation' as insight_name,
    c.income_category,
    c.education,
    c.gender,
    COUNT(DISTINCT c.customer_id) as customer_count,
    AVG(cs.total_spent) as avg_customer_value,
    AVG(cs.total_orders) as avg_orders_per_customer,
    AVG(cs.avg_order_value) as avg_order_value,
    COUNT(CASE WHEN cs.customer_tier IN ('Gold', 'Platinum', 'Diamond') THEN 1 END) as high_value_customers,
    ROUND((COUNT(CASE WHEN cs.customer_tier IN ('Gold', 'Platinum', 'Diamond') THEN 1 END) / 
           COUNT(DISTINCT c.customer_id)) * 100, 2) as high_value_percentage
FROM dim_customers c
LEFT JOIN customer_summary cs ON c.customer_id = cs.customer_id
WHERE c.income_category IS NOT NULL
GROUP BY c.income_category, c.education, c.gender
ORDER BY avg_customer_value DESC;

-- =====================================================
-- INSIGHT 5: Seasonal Sales Patterns
-- =====================================================
SELECT 
    'Seasonal Sales Patterns' as insight_name,
    d.quarter,
    CASE d.quarter
        WHEN 1 THEN 'Q1 (Jan-Mar)'
        WHEN 2 THEN 'Q2 (Apr-Jun)'
        WHEN 3 THEN 'Q3 (Jul-Sep)'
        WHEN 4 THEN 'Q4 (Oct-Dec)'
    END as quarter_name,
    d.month_name,
    COUNT(DISTINCT f.sales_order_number) as total_orders,
    SUM(f.sales_amount) as total_revenue,
    AVG(f.sales_amount) as avg_order_value,
    RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) as revenue_rank,
    ROUND((SUM(f.sales_amount) / (SELECT SUM(sales_amount) FROM fact_sales)) * 100, 2) as revenue_percentage
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY d.quarter, d.month_name, d.month
ORDER BY d.quarter, d.month;

-- =====================================================
-- INSIGHT 6: Territory Performance Analysis
-- =====================================================
SELECT 
    'Territory Performance' as insight_name,
    t.region,
    t.country,
    COUNT(DISTINCT f.customer_id) as unique_customers,
    COUNT(DISTINCT f.sales_order_number) as total_orders,
    SUM(f.sales_amount) as total_revenue,
    AVG(f.sales_amount) as avg_order_value,
    SUM(f.profit_amount) as total_profit,
    ROUND((SUM(f.profit_amount) / SUM(f.sales_amount)) * 100, 2) as profit_margin_percent,
    RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) as revenue_rank,
    ROUND((SUM(f.sales_amount) / (SELECT SUM(sales_amount) FROM fact_sales)) * 100, 2) as market_share_percent
FROM dim_sales_territory t
LEFT JOIN fact_sales f ON t.territory_id = f.territory_id
GROUP BY t.region, t.country
ORDER BY total_revenue DESC;

-- =====================================================
-- INSIGHT 7: Top Performing Products
-- =====================================================
SELECT 
    'Top Performing Products' as insight_name,
    ROW_NUMBER() OVER (ORDER BY ps.total_revenue DESC) as rank_position,
    p.product_name,
    p.product_category,
    p.product_subcategory,
    p.price_category,
    ps.total_orders,
    ps.total_quantity_sold,
    ps.total_revenue,
    ps.avg_order_value,
    ps.total_profit,
    ps.profit_margin_percent,
    ps.performance_category
FROM dim_products p
JOIN product_performance_summary ps ON p.product_id = ps.product_id
ORDER BY ps.total_revenue DESC
LIMIT 20;

-- =====================================================
-- INSIGHT 8: Customer Retention Analysis
-- =====================================================
SELECT 
    'Customer Retention Analysis' as insight_name,
    CASE 
        WHEN cs.customer_lifetime_days = 0 THEN 'One-time Purchase'
        WHEN cs.customer_lifetime_days BETWEEN 1 AND 30 THEN '1-30 Days'
        WHEN cs.customer_lifetime_days BETWEEN 31 AND 90 THEN '31-90 Days'
        WHEN cs.customer_lifetime_days BETWEEN 91 AND 180 THEN '91-180 Days'
        WHEN cs.customer_lifetime_days BETWEEN 181 AND 365 THEN '181-365 Days'
        WHEN cs.customer_lifetime_days > 365 THEN '365+ Days'
        ELSE 'Unknown'
    END as retention_period,
    COUNT(DISTINCT cs.customer_id) as customer_count,
    AVG(cs.total_orders) as avg_orders,
    AVG(cs.total_spent) as avg_revenue,
    AVG(cs.avg_order_value) as avg_order_value,
    ROUND((COUNT(DISTINCT cs.customer_id) / (SELECT COUNT(*) FROM customer_summary)) * 100, 2) as percentage_of_customers
FROM customer_summary cs
GROUP BY 
    CASE 
        WHEN cs.customer_lifetime_days = 0 THEN 'One-time Purchase'
        WHEN cs.customer_lifetime_days BETWEEN 1 AND 30 THEN '1-30 Days'
        WHEN cs.customer_lifetime_days BETWEEN 31 AND 90 THEN '31-90 Days'
        WHEN cs.customer_lifetime_days BETWEEN 91 AND 180 THEN '91-180 Days'
        WHEN cs.customer_lifetime_days BETWEEN 181 AND 365 THEN '181-365 Days'
        WHEN cs.customer_lifetime_days > 365 THEN '365+ Days'
        ELSE 'Unknown'
    END
ORDER BY avg_revenue DESC;

-- =====================================================
-- INSIGHT 9: Day of Week Sales Analysis
-- =====================================================
SELECT 
    'Day of Week Sales Analysis' as insight_name,
    d.day_of_week,
    d.day_name,
    d.is_weekend,
    COUNT(DISTINCT f.sales_order_number) as total_orders,
    SUM(f.sales_amount) as total_revenue,
    AVG(f.sales_amount) as avg_order_value,
    COUNT(DISTINCT f.customer_id) as unique_customers,
    ROUND((SUM(f.sales_amount) / (SELECT SUM(sales_amount) FROM fact_sales)) * 100, 2) as revenue_percentage,
    RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) as revenue_rank
FROM fact_sales f
JOIN dim_date d ON f.order_date_key = d.date_key
GROUP BY d.day_of_week, d.day_name, d.is_weekend
ORDER BY d.day_of_week;

-- =====================================================
-- INSIGHT 10: Price Category vs Customer Income Analysis
-- =====================================================
SELECT 
    'Price vs Income Analysis' as insight_name,
    p.price_category,
    c.income_category,
    COUNT(DISTINCT f.sales_order_number) as total_orders,
    COUNT(DISTINCT f.customer_id) as unique_customers,
    SUM(f.sales_amount) as total_revenue,
    AVG(f.sales_amount) as avg_order_value,
    SUM(f.order_quantity) as total_quantity,
    ROUND((SUM(f.sales_amount) / SUM(SUM(f.sales_amount)) OVER ()) * 100, 2) as revenue_percentage
FROM fact_sales f
JOIN dim_products p ON f.product_id = p.product_id
JOIN dim_customers c ON f.customer_id = c.customer_id
WHERE p.price_category IS NOT NULL AND c.income_category IS NOT NULL
GROUP BY p.price_category, c.income_category
ORDER BY p.price_category, c.income_category;

-- =====================================================
-- INSIGHT SUMMARY VIEW
-- =====================================================
CREATE OR REPLACE VIEW v_business_insights_summary AS
SELECT 
    'Business KPIs Summary' as insight_type,
    (SELECT COUNT(DISTINCT customer_id) FROM customer_summary) as total_customers,
    (SELECT COUNT(DISTINCT product_id) FROM product_performance_summary) as total_products,
    (SELECT COUNT(DISTINCT sales_order_number) FROM fact_sales) as total_orders,
    (SELECT ROUND(SUM(sales_amount), 2) FROM fact_sales) as total_revenue,
    (SELECT ROUND(AVG(sales_amount), 2) FROM fact_sales) as avg_order_value,
    (SELECT ROUND(SUM(profit_amount), 2) FROM fact_sales) as total_profit,
    (SELECT ROUND((SUM(profit_amount) / SUM(sales_amount)) * 100, 2) FROM fact_sales) as overall_profit_margin,
    (SELECT COUNT(*) FROM customer_summary WHERE customer_tier IN ('Gold', 'Platinum', 'Diamond')) as high_value_customers,
    (SELECT product_category FROM dim_products p JOIN product_performance_summary ps ON p.product_id = ps.product_id ORDER BY ps.total_revenue DESC LIMIT 1) as top_product_category,
    (SELECT region FROM dim_sales_territory t JOIN fact_sales f ON t.territory_id = f.territory_id GROUP BY t.region ORDER BY SUM(f.sales_amount) DESC LIMIT 1) as top_region;