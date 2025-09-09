-- Class 2: Stored Procedures for Adventure Works
-- This file contains stored procedures for data processing and transformation

USE adventureworks;

DELIMITER //

-- 1. Procedure to clean and standardize customer data
CREATE OR REPLACE PROCEDURE sp_clean_customer_data()
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    
    START TRANSACTION;
    
    -- Create cleaned customer table if not exists
    CREATE TABLE IF NOT EXISTS clean_customers AS
    SELECT DISTINCT
        customerkey,
        TRIM(UPPER(firstname)) as firstname,
        TRIM(UPPER(lastname)) as lastname,
        CASE 
            WHEN gender IN ('M', 'Male', 'MALE') THEN 'M'
            WHEN gender IN ('F', 'Female', 'FEMALE') THEN 'F'
            ELSE 'Unknown'
        END as gender,
        CASE 
            WHEN emailaddress REGEXP '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$' 
            THEN LOWER(TRIM(emailaddress))
            ELSE NULL
        END as emailaddress,
        CASE 
            WHEN yearlyincome REGEXP '^[0-9]+$' THEN CAST(yearlyincome AS UNSIGNED)
            ELSE NULL
        END as yearlyincome,
        TRIM(education) as education,
        TRIM(occupation) as occupation,
        CASE 
            WHEN maritalstatus IN ('M', 'Married', 'MARRIED') THEN 'Married'
            WHEN maritalstatus IN ('S', 'Single', 'SINGLE') THEN 'Single'
            ELSE 'Unknown'
        END as maritalstatus,
        CURRENT_TIMESTAMP as processed_at
    FROM stg_customers
    WHERE customerkey IS NOT NULL;
    
    COMMIT;
    
    SELECT CONCAT('Cleaned ', ROW_COUNT(), ' customer records') as result;
END//

-- 2. Procedure to aggregate sales data by territory
CREATE OR REPLACE PROCEDURE sp_sales_by_territory()
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    
    START TRANSACTION;
    
    -- Create sales summary table
    CREATE TABLE IF NOT EXISTS sales_territory_summary AS
    SELECT 
        st.salesterritorykey,
        st.region,
        st.country,
        COUNT(DISTINCT s.salesordernumber) as total_orders,
        COUNT(DISTINCT s.customerkey) as unique_customers,
        SUM(CAST(s.salesamount AS DECIMAL(15,2))) as total_sales,
        AVG(CAST(s.salesamount AS DECIMAL(15,2))) as avg_order_value,
        MIN(STR_TO_DATE(s.orderdate, '%m/%d/%Y')) as first_order_date,
        MAX(STR_TO_DATE(s.orderdate, '%m/%d/%Y')) as last_order_date,
        CURRENT_TIMESTAMP as processed_at
    FROM stg_sales s
    LEFT JOIN stg_salesterritory st ON s.salesterritorykey = st.salesterritorykey
    WHERE s.salesamount IS NOT NULL 
      AND s.salesamount REGEXP '^[0-9.]+$'
    GROUP BY st.salesterritorykey, st.region, st.country;
    
    COMMIT;
    
    SELECT CONCAT('Created territory summary for ', ROW_COUNT(), ' territories') as result;
END//

-- 3. Procedure to calculate product performance metrics
CREATE OR REPLACE PROCEDURE sp_product_performance()
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    
    START TRANSACTION;
    
    -- Create product performance table
    CREATE TABLE IF NOT EXISTS product_performance AS
    SELECT 
        p.productkey,
        p.productname,
        p.productcategory,
        p.productsubcategory,
        COUNT(DISTINCT s.salesordernumber) as total_orders,
        SUM(CAST(s.orderquantity AS UNSIGNED)) as total_quantity_sold,
        SUM(CAST(s.salesamount AS DECIMAL(15,2))) as total_revenue,
        AVG(CAST(s.salesamount AS DECIMAL(15,2))) as avg_revenue_per_order,
        CAST(p.productcost AS DECIMAL(15,2)) as product_cost,
        (SUM(CAST(s.salesamount AS DECIMAL(15,2))) - 
         (SUM(CAST(s.orderquantity AS UNSIGNED)) * CAST(p.productcost AS DECIMAL(15,2)))) as total_profit,
        CASE 
            WHEN CAST(p.productcost AS DECIMAL(15,2)) > 0 
            THEN (AVG(CAST(s.salesamount AS DECIMAL(15,2))) - CAST(p.productcost AS DECIMAL(15,2))) / CAST(p.productcost AS DECIMAL(15,2)) * 100
            ELSE NULL
        END as profit_margin_percent,
        CURRENT_TIMESTAMP as processed_at
    FROM stg_products p
    LEFT JOIN stg_sales s ON p.productkey = s.productkey
    WHERE s.salesamount IS NOT NULL 
      AND s.salesamount REGEXP '^[0-9.]+$'
      AND s.orderquantity REGEXP '^[0-9]+$'
    GROUP BY p.productkey, p.productname, p.productcategory, p.productsubcategory, p.productcost;
    
    COMMIT;
    
    SELECT CONCAT('Calculated performance for ', ROW_COUNT(), ' products') as result;
END//

-- 4. Procedure to create time-based sales analysis
CREATE OR REPLACE PROCEDURE sp_sales_time_analysis()
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    
    START TRANSACTION;
    
    -- Create time-based sales analysis
    CREATE TABLE IF NOT EXISTS sales_time_analysis AS
    SELECT 
        YEAR(STR_TO_DATE(orderdate, '%m/%d/%Y')) as sales_year,
        MONTH(STR_TO_DATE(orderdate, '%m/%d/%Y')) as sales_month,
        MONTHNAME(STR_TO_DATE(orderdate, '%m/%d/%Y')) as month_name,
        QUARTER(STR_TO_DATE(orderdate, '%m/%d/%Y')) as sales_quarter,
        DAYOFWEEK(STR_TO_DATE(orderdate, '%m/%d/%Y')) as day_of_week,
        DAYNAME(STR_TO_DATE(orderdate, '%m/%d/%Y')) as day_name,
        COUNT(DISTINCT salesordernumber) as total_orders,
        COUNT(DISTINCT customerkey) as unique_customers,
        SUM(CAST(salesamount AS DECIMAL(15,2))) as total_sales,
        AVG(CAST(salesamount AS DECIMAL(15,2))) as avg_order_value,
        SUM(CAST(orderquantity AS UNSIGNED)) as total_quantity,
        CURRENT_TIMESTAMP as processed_at
    FROM stg_sales
    WHERE orderdate IS NOT NULL 
      AND STR_TO_DATE(orderdate, '%m/%d/%Y') IS NOT NULL
      AND salesamount REGEXP '^[0-9.]+$'
    GROUP BY 
        YEAR(STR_TO_DATE(orderdate, '%m/%d/%Y')),
        MONTH(STR_TO_DATE(orderdate, '%m/%d/%Y')),
        QUARTER(STR_TO_DATE(orderdate, '%m/%d/%Y')),
        DAYOFWEEK(STR_TO_DATE(orderdate, '%m/%d/%Y'));
    
    COMMIT;
    
    SELECT CONCAT('Created time analysis for ', ROW_COUNT(), ' time periods') as result;
END//

-- 5. Procedure to identify top customers
CREATE OR REPLACE PROCEDURE sp_top_customers_analysis()
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    
    START TRANSACTION;
    
    -- Create top customers analysis
    CREATE TABLE IF NOT EXISTS top_customers_analysis AS
    SELECT 
        c.customerkey,
        CONCAT(c.firstname, ' ', c.lastname) as customer_name,
        c.education,
        c.occupation,
        c.yearlyincome,
        COUNT(DISTINCT s.salesordernumber) as total_orders,
        SUM(CAST(s.salesamount AS DECIMAL(15,2))) as total_spent,
        AVG(CAST(s.salesamount AS DECIMAL(15,2))) as avg_order_value,
        SUM(CAST(s.orderquantity AS UNSIGNED)) as total_items_purchased,
        MIN(STR_TO_DATE(s.orderdate, '%m/%d/%Y')) as first_purchase_date,
        MAX(STR_TO_DATE(s.orderdate, '%m/%d/%Y')) as last_purchase_date,
        DATEDIFF(MAX(STR_TO_DATE(s.orderdate, '%m/%d/%Y')), 
                 MIN(STR_TO_DATE(s.orderdate, '%m/%d/%Y'))) as customer_lifetime_days,
        CASE 
            WHEN SUM(CAST(s.salesamount AS DECIMAL(15,2))) >= 5000 THEN 'Premium'
            WHEN SUM(CAST(s.salesamount AS DECIMAL(15,2))) >= 2000 THEN 'Gold'
            WHEN SUM(CAST(s.salesamount AS DECIMAL(15,2))) >= 500 THEN 'Silver'
            ELSE 'Bronze'
        END as customer_tier,
        CURRENT_TIMESTAMP as processed_at
    FROM stg_customers c
    INNER JOIN stg_sales s ON c.customerkey = s.customerkey
    WHERE s.salesamount REGEXP '^[0-9.]+$'
      AND s.orderquantity REGEXP '^[0-9]+$'
    GROUP BY c.customerkey, c.firstname, c.lastname, c.education, c.occupation, c.yearlyincome;
    
    COMMIT;
    
    SELECT CONCAT('Analyzed ', ROW_COUNT(), ' customers') as result;
END//

-- 6. Master procedure to run all transformations
CREATE OR REPLACE PROCEDURE sp_run_all_transformations()
BEGIN
    DECLARE done INT DEFAULT FALSE;
    DECLARE result_msg TEXT;
    
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        GET DIAGNOSTICS CONDITION 1
            @sqlstate = RETURNED_SQLSTATE, 
            @errno = MYSQL_ERRNO, 
            @text = MESSAGE_TEXT;
        SELECT CONCAT('Error: ', @errno, ' (', @sqlstate, '): ', @text) as error_message;
        RESIGNAL;
    END;
    
    SELECT 'Starting all data transformations...' as status;
    
    CALL sp_clean_customer_data();
    CALL sp_sales_by_territory();
    CALL sp_product_performance();
    CALL sp_sales_time_analysis();
    CALL sp_top_customers_analysis();
    
    SELECT 'All transformations completed successfully!' as final_status;
    
END//

DELIMITER ;

-- Grant permissions (adjust as needed)
-- GRANT EXECUTE ON PROCEDURE sp_clean_customer_data TO 'your_user'@'localhost';
-- GRANT EXECUTE ON PROCEDURE sp_sales_by_territory TO 'your_user'@'localhost';
-- GRANT EXECUTE ON PROCEDURE sp_product_performance TO 'your_user'@'localhost';
-- GRANT EXECUTE ON PROCEDURE sp_sales_time_analysis TO 'your_user'@'localhost';
-- GRANT EXECUTE ON PROCEDURE sp_top_customers_analysis TO 'your_user'@'localhost';
-- GRANT EXECUTE ON PROCEDURE sp_run_all_transformations TO 'your_user'@'localhost';