# Simplified Class 3: Create Final Tables
import os
import sys
from sqlalchemy import create_engine, text

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig

class SimpleFinalTables:
    """Create simplified final tables"""
    
    def __init__(self):
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
    
    def create_final_tables(self):
        """Create final dimension and fact tables"""
        print("Creating final tables...")
        
        tables_sql = [
            # Date dimension
            """
            CREATE TABLE IF NOT EXISTS dim_date (
                date_key INT PRIMARY KEY,
                date_value DATE NOT NULL,
                year INT NOT NULL,
                quarter INT NOT NULL,
                month INT NOT NULL,
                month_name VARCHAR(20) NOT NULL,
                day_of_month INT NOT NULL,
                day_of_week INT NOT NULL,
                day_name VARCHAR(20) NOT NULL,
                is_weekend TINYINT DEFAULT 0
            )
            """,
            
            # Customer dimension
            """
            CREATE TABLE IF NOT EXISTS dim_customers (
                customer_id INT PRIMARY KEY,
                full_name VARCHAR(100),
                email_address VARCHAR(100),
                yearly_income DECIMAL(10,2),
                occupation VARCHAR(50),
                gender VARCHAR(10),
                marital_status VARCHAR(20),
                education VARCHAR(50),
                income_category VARCHAR(20)
            )
            """,
            
            # Product dimension
            """
            CREATE TABLE IF NOT EXISTS dim_products (
                product_id INT PRIMARY KEY,
                product_name VARCHAR(200),
                product_category VARCHAR(50),
                product_subcategory VARCHAR(50),
                product_cost DECIMAL(10,2),
                product_price DECIMAL(10,2),
                profit_margin DECIMAL(10,2),
                price_category VARCHAR(20)
            )
            """,
            
            # Territory dimension
            """
            CREATE TABLE IF NOT EXISTS dim_sales_territory (
                territory_id INT PRIMARY KEY,
                region VARCHAR(50),
                country VARCHAR(50),
                territory_name VARCHAR(100)
            )
            """,
            
            # Sales fact table
            """
            CREATE TABLE IF NOT EXISTS fact_sales (
                sales_id INT AUTO_INCREMENT PRIMARY KEY,
                sales_order_number VARCHAR(50),
                customer_id INT,
                product_id INT,
                territory_id INT,
                order_date_key INT,
                order_date DATE,
                order_quantity INT,
                unit_price DECIMAL(10,2),
                sales_amount DECIMAL(10,2),
                profit_amount DECIMAL(10,2),
                INDEX idx_customer (customer_id),
                INDEX idx_product (product_id),
                INDEX idx_territory (territory_id),
                INDEX idx_date (order_date_key),
                INDEX idx_order_date (order_date)
            )
            """
        ]
        
        try:
            with self.engine.connect() as conn:
                for i, table_sql in enumerate(tables_sql, 1):
                    conn.execute(text(table_sql))
                    conn.commit()
                    print(f"  Created table {i}/{len(tables_sql)}")
                
                print("All tables created successfully!")
                return True
                
        except Exception as e:
            print(f"Error creating tables: {e}")
            return False
    
    def populate_date_dimension(self):
        """Populate date dimension with basic date range"""
        print("Populating date dimension...")
        
        try:
            with self.engine.connect() as conn:
                # Clear existing data
                conn.execute(text("DELETE FROM dim_date"))
                
                # Insert dates for 2020-2025
                conn.execute(text("""
                    INSERT INTO dim_date (
                        date_key, date_value, year, quarter, month, month_name,
                        day_of_month, day_of_week, day_name, is_weekend
                    )
                    SELECT 
                        DATE_FORMAT(d.date_val, '%Y%m%d') as date_key,
                        d.date_val,
                        YEAR(d.date_val) as year,
                        QUARTER(d.date_val) as quarter,
                        MONTH(d.date_val) as month,
                        MONTHNAME(d.date_val) as month_name,
                        DAY(d.date_val) as day_of_month,
                        DAYOFWEEK(d.date_val) as day_of_week,
                        DAYNAME(d.date_val) as day_name,
                        CASE WHEN DAYOFWEEK(d.date_val) IN (1,7) THEN 1 ELSE 0 END as is_weekend
                    FROM (
                        SELECT DATE('2020-01-01') + INTERVAL n DAY as date_val
                        FROM (
                            SELECT a.N + b.N * 10 + c.N * 100 + d.N * 1000 as n
                            FROM 
                            (SELECT 0 as N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 
                             UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9) a,
                            (SELECT 0 as N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 
                             UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9) b,
                            (SELECT 0 as N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 
                             UNION SELECT 5 UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9) c,
                            (SELECT 0 as N UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4) d
                        ) nums
                        WHERE DATE('2020-01-01') + INTERVAL n DAY <= '2025-12-31'
                    ) d
                """))
                
                conn.commit()
                
                # Check count
                result = conn.execute(text("SELECT COUNT(*) FROM dim_date"))
                count = result.scalar()
                print(f"  Populated {count:,} date records")
                
                return True
                
        except Exception as e:
            print(f"Error populating date dimension: {e}")
            return False
    
    def load_dimension_data(self):
        """Load data into dimension tables"""
        print("Loading dimension data...")
        
        try:
            with self.engine.connect() as conn:
                # Load customers
                conn.execute(text("""
                    INSERT INTO dim_customers 
                    SELECT * FROM v_dim_customers
                    ON DUPLICATE KEY UPDATE
                    full_name = VALUES(full_name),
                    email_address = VALUES(email_address),
                    yearly_income = VALUES(yearly_income),
                    occupation = VALUES(occupation),
                    gender = VALUES(gender),
                    marital_status = VALUES(marital_status),
                    education = VALUES(education),
                    income_category = VALUES(income_category)
                """))
                
                # Load products
                conn.execute(text("""
                    INSERT INTO dim_products 
                    SELECT * FROM v_dim_products
                    ON DUPLICATE KEY UPDATE
                    product_name = VALUES(product_name),
                    product_category = VALUES(product_category),
                    product_subcategory = VALUES(product_subcategory),
                    product_cost = VALUES(product_cost),
                    product_price = VALUES(product_price),
                    profit_margin = VALUES(profit_margin),
                    price_category = VALUES(price_category)
                """))
                
                # Load territories
                conn.execute(text("""
                    INSERT INTO dim_sales_territory (territory_id, region, country, territory_name)
                    SELECT DISTINCT 
                        TerritoryID,
                        COALESCE(Region, 'Unknown') as region,
                        COALESCE(Country, 'Unknown') as country,
                        COALESCE(TerritoryName, CONCAT('Territory ', TerritoryID)) as territory_name
                    FROM stg_salesterritory
                    WHERE TerritoryID IS NOT NULL
                    ON DUPLICATE KEY UPDATE
                    region = VALUES(region),
                    country = VALUES(country),
                    territory_name = VALUES(territory_name)
                """))
                
                conn.commit()
                
                # Get counts
                result = conn.execute(text("SELECT COUNT(*) FROM dim_customers"))
                cust_count = result.scalar()
                
                result = conn.execute(text("SELECT COUNT(*) FROM dim_products"))
                prod_count = result.scalar()
                
                result = conn.execute(text("SELECT COUNT(*) FROM dim_sales_territory"))
                terr_count = result.scalar()
                
                print(f"  Customers: {cust_count:,}")
                print(f"  Products: {prod_count:,}")
                print(f"  Territories: {terr_count:,}")
                
                return True
                
        except Exception as e:
            print(f"Error loading dimension data: {e}")
            return False
    
    def load_fact_data(self):
        """Load sales fact data"""
        print("Loading sales fact data...")
        
        try:
            with self.engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO fact_sales (
                        sales_order_number, customer_id, product_id, territory_id,
                        order_date_key, order_date, order_quantity, unit_price,
                        sales_amount, profit_amount
                    )
                    SELECT 
                        f.sales_order_number,
                        f.customer_id,
                        f.product_id,
                        f.territory_id,
                        DATE_FORMAT(f.order_date, '%Y%m%d') as order_date_key,
                        f.order_date,
                        f.order_quantity,
                        f.unit_price,
                        f.sales_amount,
                        f.profit_amount
                    FROM v_fact_sales f
                    WHERE f.customer_id IN (SELECT customer_id FROM dim_customers)
                      AND f.product_id IN (SELECT product_id FROM dim_products)
                """))
                
                conn.commit()
                
                # Get count
                result = conn.execute(text("SELECT COUNT(*) FROM fact_sales"))
                count = result.scalar()
                
                result = conn.execute(text("SELECT FORMAT(SUM(sales_amount), 2) FROM fact_sales"))
                revenue = result.scalar()
                
                print(f"  Sales records: {count:,}")
                print(f"  Total revenue: ${revenue}")
                
                return True
                
        except Exception as e:
            print(f"Error loading fact data: {e}")
            return False

def main():
    """Main execution function"""
    print("=" * 60)
    print("ADVENTURE WORKS SIMPLE FINAL TABLES - CLASS 3")
    print("=" * 60)
    
    manager = SimpleFinalTables()
    
    # Step 1: Create tables
    print("\nStep 1: Creating final tables...")
    if not manager.create_final_tables():
        return False
    
    # Step 2: Populate date dimension
    print("\nStep 2: Populating date dimension...")
    if not manager.populate_date_dimension():
        return False
    
    # Step 3: Load dimension data
    print("\nStep 3: Loading dimension data...")
    if not manager.load_dimension_data():
        return False
    
    # Step 4: Load fact data
    print("\nStep 4: Loading fact data...")
    if not manager.load_fact_data():
        return False
    
    print("\nClass 3 completed successfully!")
    print("Final tables created and populated. Ready for Class 4 (Insights)")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)