# Class 3: Setup Final Schema and Load Data
import os
import sys
import time
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig

class FinalSchemaManager:
    """Manage final production schema and data loading"""
    
    def __init__(self):
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
    
    def execute_sql_file(self, sql_file_path):
        """Execute SQL file for schema creation"""
        print(f"Executing SQL file: {os.path.basename(sql_file_path)}")
        
        try:
            with open(sql_file_path, 'r', encoding='utf-8') as file:
                sql_content = file.read()
            
            # Split into individual statements
            statements = []
            current_statement = ""
            
            for line in sql_content.split('\n'):
                line = line.strip()
                if not line or line.startswith('--'):
                    continue
                
                current_statement += line + ' '
                
                if line.endswith(';'):
                    statements.append(current_statement.strip())
                    current_statement = ""
            
            # Execute statements
            with self.engine.connect() as conn:
                for i, statement in enumerate(statements):
                    if statement:
                        try:
                            conn.execute(text(statement))
                            conn.commit()
                        except Exception as e:
                            print(f"Warning in statement {i+1}: {str(e)[:100]}...")
            
            print("Schema created successfully")
            return True
            
        except Exception as e:
            print(f"Error executing SQL file: {e}")
            return False
    
    def populate_date_dimension(self, start_year=2020, end_year=2025):
        """Populate date dimension table"""
        print(f"Populating date dimension ({start_year}-{end_year})...")
        
        try:
            with self.engine.connect() as conn:
                # Clear existing data
                conn.execute(text("DELETE FROM dim_date"))
                
                start_date = datetime(start_year, 1, 1)
                end_date = datetime(end_year, 12, 31)
                current_date = start_date
                
                batch_size = 1000
                batch_data = []
                
                while current_date <= end_date:
                    date_key = int(current_date.strftime('%Y%m%d'))
                    
                    batch_data.append({
                        'date_key': date_key,
                        'full_date': current_date.strftime('%Y-%m-%d'),
                        'year': current_date.year,
                        'quarter': (current_date.month - 1) // 3 + 1,
                        'month': current_date.month,
                        'month_name': current_date.strftime('%B'),
                        'week_of_year': current_date.isocalendar()[1],
                        'day_of_month': current_date.day,
                        'day_of_week': current_date.isoweekday(),
                        'day_name': current_date.strftime('%A'),
                        'is_holiday': 0  # Can be updated later with actual holidays
                    })
                    
                    if len(batch_data) >= batch_size:
                        self._insert_date_batch(conn, batch_data)
                        batch_data = []
                    
                    current_date += timedelta(days=1)
                
                # Insert remaining data
                if batch_data:
                    self._insert_date_batch(conn, batch_data)
                
                conn.commit()
                
                # Get count
                result = conn.execute(text("SELECT COUNT(*) FROM dim_date"))
                count = result.scalar()
                print(f"Inserted {count:,} date records")
                
            return True
            
        except Exception as e:
            print(f"Error populating date dimension: {e}")
            return False
    
    def _insert_date_batch(self, conn, batch_data):
        """Insert batch of date records"""
        if not batch_data:
            return
        
        values = []
        for record in batch_data:
            values.append(f"({record['date_key']}, '{record['full_date']}', {record['year']}, "
                         f"{record['quarter']}, {record['month']}, '{record['month_name']}', "
                         f"{record['week_of_year']}, {record['day_of_month']}, {record['day_of_week']}, "
                         f"'{record['day_name']}', {record['is_holiday']})")
        
        sql = f"""
        INSERT INTO dim_date 
        (date_key, full_date, year, quarter, month, month_name, week_of_year, 
         day_of_month, day_of_week, day_name, is_holiday)
        VALUES {', '.join(values)}
        """
        
        conn.execute(text(sql))
    
    def load_dimension_data(self):
        """Load data from staging tables to dimension tables"""
        print("Loading dimension data...")
        
        try:
            with self.engine.connect() as conn:
                # Load customers
                print("   Loading customers...")
                conn.execute(text("""
                    INSERT INTO dim_customers 
                    (customer_id, first_name, last_name, gender, email_address, 
                     yearly_income, education, occupation, marital_status)
                    SELECT DISTINCT
                        CAST(customerkey AS UNSIGNED),
                        TRIM(UPPER(firstname)),
                        TRIM(UPPER(lastname)),
                        CASE 
                            WHEN gender IN ('M', 'Male', 'MALE') THEN 'M'
                            WHEN gender IN ('F', 'Female', 'FEMALE') THEN 'F'
                            ELSE 'Unknown'
                        END,
                        CASE 
                            WHEN emailaddress REGEXP '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$' 
                            THEN LOWER(TRIM(emailaddress))
                            ELSE NULL
                        END,
                        CASE 
                            WHEN yearlyincome REGEXP '^[0-9]+$' THEN CAST(yearlyincome AS DECIMAL(15,2))
                            ELSE NULL
                        END,
                        TRIM(education),
                        TRIM(occupation),
                        CASE 
                            WHEN maritalstatus IN ('M', 'Married', 'MARRIED') THEN 'Married'
                            WHEN maritalstatus IN ('S', 'Single', 'SINGLE') THEN 'Single'
                            ELSE 'Unknown'
                        END
                    FROM stg_customers
                    WHERE customerkey IS NOT NULL 
                      AND customerkey REGEXP '^[0-9]+$'
                    ON DUPLICATE KEY UPDATE
                        first_name = VALUES(first_name),
                        last_name = VALUES(last_name),
                        gender = VALUES(gender),
                        email_address = VALUES(email_address),
                        yearly_income = VALUES(yearly_income),
                        education = VALUES(education),
                        occupation = VALUES(occupation),
                        marital_status = VALUES(marital_status)
                """))
                
                # Load products
                print("   Loading products...")
                conn.execute(text("""
                    INSERT INTO dim_products 
                    (product_id, product_name, product_category, product_subcategory, 
                     product_cost, product_price)
                    SELECT DISTINCT
                        CAST(productkey AS UNSIGNED),
                        TRIM(productname),
                        TRIM(productcategory),
                        TRIM(productsubcategory),
                        CASE 
                            WHEN productcost REGEXP '^[0-9.]+$' THEN CAST(productcost AS DECIMAL(15,2))
                            ELSE 0
                        END,
                        CASE 
                            WHEN productcost REGEXP '^[0-9.]+$' THEN CAST(productcost AS DECIMAL(15,2)) * 1.3
                            ELSE 0
                        END
                    FROM stg_products
                    WHERE productkey IS NOT NULL 
                      AND productkey REGEXP '^[0-9]+$'
                      AND productname IS NOT NULL
                    ON DUPLICATE KEY UPDATE
                        product_name = VALUES(product_name),
                        product_category = VALUES(product_category),
                        product_subcategory = VALUES(product_subcategory),
                        product_cost = VALUES(product_cost),
                        product_price = VALUES(product_price)
                """))
                
                # Load territories
                print("   Loading territories...")
                conn.execute(text("""
                    INSERT INTO dim_sales_territory 
                    (territory_id, region, country)
                    SELECT DISTINCT
                        CAST(salesterritorykey AS UNSIGNED),
                        TRIM(region),
                        TRIM(country)
                    FROM stg_salesterritory
                    WHERE salesterritorykey IS NOT NULL 
                      AND salesterritorykey REGEXP '^[0-9]+$'
                      AND region IS NOT NULL
                      AND country IS NOT NULL
                    ON DUPLICATE KEY UPDATE
                        region = VALUES(region),
                        country = VALUES(country)
                """))
                
                conn.commit()
                print("Dimension data loaded successfully")
                return True
                
        except Exception as e:
            print(f"Error loading dimension data: {e}")
            return False
    
    def load_fact_data(self):
        """Load data into fact table"""
        print("Loading fact data...")
        
        try:
            with self.engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO fact_sales 
                    (sales_order_number, customer_id, product_id, territory_id, 
                     order_date_key, order_quantity, unit_price, unit_cost, sales_amount)
                    SELECT 
                        s.salesordernumber,
                        CAST(s.customerkey AS UNSIGNED),
                        CAST(s.productkey AS UNSIGNED),
                        CAST(s.salesterritorykey AS UNSIGNED),
                        CAST(DATE_FORMAT(STR_TO_DATE(s.orderdate, '%m/%d/%Y'), '%Y%m%d') AS UNSIGNED),
                        CASE 
                            WHEN s.orderquantity REGEXP '^[0-9]+$' THEN CAST(s.orderquantity AS UNSIGNED)
                            ELSE 1
                        END,
                        CASE 
                            WHEN s.salesamount REGEXP '^[0-9.]+$' AND s.orderquantity REGEXP '^[0-9]+$' 
                            THEN CAST(s.salesamount AS DECIMAL(15,2)) / CAST(s.orderquantity AS UNSIGNED)
                            ELSE 0
                        END,
                        COALESCE(p.product_cost, 0),
                        CASE 
                            WHEN s.salesamount REGEXP '^[0-9.]+$' THEN CAST(s.salesamount AS DECIMAL(15,2))
                            ELSE 0
                        END
                    FROM stg_sales s
                    LEFT JOIN dim_products p ON CAST(s.productkey AS UNSIGNED) = p.product_id
                    WHERE s.salesordernumber IS NOT NULL
                      AND s.customerkey REGEXP '^[0-9]+$'
                      AND s.productkey REGEXP '^[0-9]+$'
                      AND STR_TO_DATE(s.orderdate, '%m/%d/%Y') IS NOT NULL
                      AND EXISTS (SELECT 1 FROM dim_customers WHERE customer_id = CAST(s.customerkey AS UNSIGNED))
                      AND EXISTS (SELECT 1 FROM dim_products WHERE product_id = CAST(s.productkey AS UNSIGNED))
                      AND EXISTS (SELECT 1 FROM dim_date WHERE date_key = CAST(DATE_FORMAT(STR_TO_DATE(s.orderdate, '%m/%d/%Y'), '%Y%m%d') AS UNSIGNED))
                """))
                
                conn.commit()
                
                # Get count
                result = conn.execute(text("SELECT COUNT(*) FROM fact_sales"))
                count = result.scalar()
                print(f"Loaded {count:,} sales records")
                
                return True
                
        except Exception as e:
            print(f"Error loading fact data: {e}")
            return False
    
    def update_summary_tables(self):
        """Update aggregated summary tables"""
        print("Updating summary tables...")
        
        try:
            with self.engine.connect() as conn:
                # Update customer summary
                print("   Updating customer summary...")
                conn.execute(text("""
                    INSERT INTO customer_summary 
                    (customer_id, total_orders, total_spent, avg_order_value, 
                     total_items_purchased, first_purchase_date, last_purchase_date, customer_tier)
                    SELECT 
                        f.customer_id,
                        COUNT(DISTINCT f.sales_order_number),
                        SUM(f.sales_amount),
                        AVG(f.sales_amount),
                        SUM(f.order_quantity),
                        MIN(d.full_date),
                        MAX(d.full_date),
                        CASE 
                            WHEN SUM(f.sales_amount) >= 10000 THEN 'Diamond'
                            WHEN SUM(f.sales_amount) >= 5000 THEN 'Platinum'
                            WHEN SUM(f.sales_amount) >= 2000 THEN 'Gold'
                            WHEN SUM(f.sales_amount) >= 500 THEN 'Silver'
                            ELSE 'Bronze'
                        END
                    FROM fact_sales f
                    JOIN dim_date d ON f.order_date_key = d.date_key
                    GROUP BY f.customer_id
                    ON DUPLICATE KEY UPDATE
                        total_orders = VALUES(total_orders),
                        total_spent = VALUES(total_spent),
                        avg_order_value = VALUES(avg_order_value),
                        total_items_purchased = VALUES(total_items_purchased),
                        first_purchase_date = VALUES(first_purchase_date),
                        last_purchase_date = VALUES(last_purchase_date),
                        customer_tier = VALUES(customer_tier)
                """))
                
                # Update product performance
                print("   Updating product performance...")
                conn.execute(text("""
                    INSERT INTO product_performance_summary 
                    (product_id, total_orders, total_quantity_sold, total_revenue, 
                     total_profit, avg_order_value, profit_margin_percent, performance_category)
                    SELECT 
                        f.product_id,
                        COUNT(DISTINCT f.sales_order_number),
                        SUM(f.order_quantity),
                        SUM(f.sales_amount),
                        SUM(f.profit_amount),
                        AVG(f.sales_amount),
                        AVG(CASE WHEN f.unit_cost > 0 THEN ((f.unit_price - f.unit_cost) / f.unit_cost) * 100 ELSE NULL END),
                        CASE 
                            WHEN SUM(f.sales_amount) >= 50000 THEN 'Top Performer'
                            WHEN SUM(f.sales_amount) >= 20000 THEN 'Good Performer'
                            WHEN SUM(f.sales_amount) >= 5000 THEN 'Average'
                            ELSE 'Poor Performer'
                        END
                    FROM fact_sales f
                    GROUP BY f.product_id
                    ON DUPLICATE KEY UPDATE
                        total_orders = VALUES(total_orders),
                        total_quantity_sold = VALUES(total_quantity_sold),
                        total_revenue = VALUES(total_revenue),
                        total_profit = VALUES(total_profit),
                        avg_order_value = VALUES(avg_order_value),
                        profit_margin_percent = VALUES(profit_margin_percent),
                        performance_category = VALUES(performance_category)
                """))
                
                conn.commit()
                print("Summary tables updated successfully")
                return True
                
        except Exception as e:
            print(f"Error updating summary tables: {e}")
            return False
    
    def get_schema_summary(self):
        """Get summary of final schema"""
        print("\nSchema Summary:")
        
        tables = [
            'dim_customers', 'dim_products', 'dim_sales_territory', 'dim_date',
            'fact_sales', 'customer_summary', 'product_performance_summary'
        ]
        
        try:
            with self.engine.connect() as conn:
                for table in tables:
                    try:
                        result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                        count = result.scalar()
                        print(f"   {table}: {count:,} records")
                    except:
                        print(f"   {table}: Table not found")
                        
        except Exception as e:
            print(f"Error getting schema summary: {e}")

def main():
    """Main execution function"""
    print("=" * 60)
    print("ADVENTURE WORKS FINAL SCHEMA - CLASS 3")
    print("=" * 60)
    
    manager = FinalSchemaManager()
    
    # Step 1: Create schema
    print("\nStep 1: Creating final schema...")
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sql_file = os.path.join(current_dir, "create_final_tables.sql")
    
    if not manager.execute_sql_file(sql_file):
        print("Failed to create schema")
        return False
    
    # Step 2: Populate date dimension
    print("\nStep 2: Populating date dimension...")
    if not manager.populate_date_dimension():
        print("Failed to populate date dimension")
        return False
    
    # Step 3: Load dimension data
    print("\nStep 3: Loading dimension data...")
    if not manager.load_dimension_data():
        print("Failed to load dimension data")
        return False
    
    # Step 4: Load fact data
    print("\nStep 4: Loading fact data...")
    if not manager.load_fact_data():
        print("Failed to load fact data")
        return False
    
    # Step 5: Update summary tables
    print("\nStep 5: Updating summary tables...")
    if not manager.update_summary_tables():
        print("Failed to update summary tables")
        return False
    
    # Step 6: Summary
    print("\n" + "=" * 60)
    print("FINAL SCHEMA SUMMARY")
    print("=" * 60)
    
    manager.get_schema_summary()
    
    print("\nClass 3 completed successfully!")
    print("Production schema is ready for Class 4 (Insights)")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)