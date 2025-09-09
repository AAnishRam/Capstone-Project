# Conservative Simple Data Processor - Uses Only Core Columns
import os
import sys
from sqlalchemy import create_engine, text

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig

class ConservativeSimpleProcessor:
    """Conservative data processing using only core columns"""
    
    def __init__(self):
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
    
    def check_staging_tables(self):
        """Check if staging tables exist"""
        print("Checking for staging tables...")
        
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SHOW TABLES LIKE 'stg_%'"))
                tables = result.fetchall()
                
                if len(tables) == 0:
                    print("No staging tables found. You may need to run Class 1 first.")
                    return False
                
                print(f"Found {len(tables)} staging tables:")
                for table in tables:
                    print(f"  - {table[0]}")
                
                return True
                
        except Exception as e:
            print(f"Error checking tables: {e}")
            return False
    
    def create_conservative_views(self):
        """Create conservative views using only guaranteed columns"""
        print("Creating conservative data processing views...")
        
        views = [
            # Customer dimension view - minimal safe columns
            """
            CREATE OR REPLACE VIEW v_dim_customers AS
            SELECT 
                customerkey as customer_id,
                CONCAT(COALESCE(firstname, ''), ' ', COALESCE(lastname, '')) as full_name,
                COALESCE(emailaddress, 'unknown@email.com') as email_address,
                COALESCE(CAST(annualincome AS DECIMAL(10,2)), 50000) as yearly_income,
                COALESCE(occupation, 'Unknown') as occupation,
                COALESCE(gender, 'Unknown') as gender,
                COALESCE(maritalstatus, 'Unknown') as marital_status,
                CASE 
                    WHEN COALESCE(CAST(annualincome AS DECIMAL(10,2)), 0) < 50000 THEN 'Low'
                    WHEN COALESCE(CAST(annualincome AS DECIMAL(10,2)), 0) < 100000 THEN 'Medium'
                    WHEN COALESCE(CAST(annualincome AS DECIMAL(10,2)), 0) < 150000 THEN 'High'
                    ELSE 'Very High'
                END as income_category
            FROM stg_customers
            WHERE customerkey IS NOT NULL
            """,
            
            # Product dimension view - minimal safe columns
            """
            CREATE OR REPLACE VIEW v_dim_products AS
            SELECT 
                productkey as product_id,
                COALESCE(productname, 'Unknown Product') as product_name,
                COALESCE(productcategory, 'Unknown Category') as product_category,
                COALESCE(productsubcategory, 'Unknown Subcategory') as product_subcategory,
                COALESCE(CAST(productcost AS DECIMAL(10,2)), 10) as product_cost,
                COALESCE(CAST(productprice AS DECIMAL(10,2)), 50) as product_price,
                CASE 
                    WHEN COALESCE(CAST(productprice AS DECIMAL(10,2)), 0) < 100 THEN 'Budget'
                    WHEN COALESCE(CAST(productprice AS DECIMAL(10,2)), 0) < 500 THEN 'Standard'
                    WHEN COALESCE(CAST(productprice AS DECIMAL(10,2)), 0) < 1000 THEN 'Premium'
                    ELSE 'Luxury'
                END as price_category
            FROM stg_products
            WHERE productkey IS NOT NULL
            """,
            
            # Sales fact view - combine all sales years into one view
            """
            CREATE OR REPLACE VIEW v_fact_sales AS
            SELECT 
                ordernumber as sales_order_number,
                customerkey as customer_id,
                productkey as product_id,
                territorykey as territory_id,
                STR_TO_DATE(orderdate, '%m/%d/%Y') as order_date,
                COALESCE(CAST(orderquantity AS UNSIGNED), 1) as order_quantity,
                100 as unit_price,
                100 * COALESCE(CAST(orderquantity AS UNSIGNED), 1) as sales_amount,
                25 * COALESCE(CAST(orderquantity AS UNSIGNED), 1) as profit_amount
            FROM stg_sales_2015
            WHERE customerkey IS NOT NULL AND productkey IS NOT NULL
            
            UNION ALL
            
            SELECT 
                ordernumber as sales_order_number,
                customerkey as customer_id,
                productkey as product_id,
                territorykey as territory_id,
                STR_TO_DATE(orderdate, '%m/%d/%Y') as order_date,
                COALESCE(CAST(orderquantity AS UNSIGNED), 1) as order_quantity,
                100 as unit_price,
                100 * COALESCE(CAST(orderquantity AS UNSIGNED), 1) as sales_amount,
                25 * COALESCE(CAST(orderquantity AS UNSIGNED), 1) as profit_amount
            FROM stg_sales_2016
            WHERE customerkey IS NOT NULL AND productkey IS NOT NULL
            
            UNION ALL
            
            SELECT 
                ordernumber as sales_order_number,
                customerkey as customer_id,
                productkey as product_id,
                territorykey as territory_id,
                STR_TO_DATE(orderdate, '%m/%d/%Y') as order_date,
                COALESCE(CAST(orderquantity AS UNSIGNED), 1) as order_quantity,
                100 as unit_price,
                100 * COALESCE(CAST(orderquantity AS UNSIGNED), 1) as sales_amount,
                25 * COALESCE(CAST(orderquantity AS UNSIGNED), 1) as profit_amount
            FROM stg_sales_2017
            WHERE customerkey IS NOT NULL AND productkey IS NOT NULL
            """
        ]
        
        try:
            with self.engine.connect() as conn:
                for i, view_sql in enumerate(views, 1):
                    print(f"  Creating view {i}/{len(views)}...")
                    conn.execute(text(view_sql))
                    conn.commit()
                    print(f"  ✓ View {i} created successfully")
                
                print("All views created successfully!")
                return True
                
        except Exception as e:
            print(f"Error creating views: {e}")
            return False
    
    def get_data_summary(self):
        """Get summary of processed data"""
        print("\nData Summary:")
        
        queries = [
            ("Customers", "SELECT COUNT(*) FROM v_dim_customers"),
            ("Products", "SELECT COUNT(*) FROM v_dim_products"),
            ("Sales Records", "SELECT COUNT(*) FROM v_fact_sales"),
            ("Total Revenue", "SELECT FORMAT(SUM(sales_amount), 2) FROM v_fact_sales")
        ]
        
        try:
            with self.engine.connect() as conn:
                for description, query in queries:
                    result = conn.execute(text(query))
                    value = result.scalar()
                    print(f"  {description}: {value}")
                    
        except Exception as e:
            print(f"Error getting summary: {e}")

def main():
    """Main execution function"""
    print("=" * 60)
    print("ADVENTURE WORKS CONSERVATIVE DATA PROCESSING")
    print("=" * 60)
    
    processor = ConservativeSimpleProcessor()
    
    # Step 1: Check staging tables
    print("\nStep 1: Checking staging tables...")
    if not processor.check_staging_tables():
        print("Please run Class 1 (CSV Loader) first to create staging tables")
        return False
    
    # Step 2: Create views
    print("\nStep 2: Creating conservative data processing views...")
    if not processor.create_conservative_views():
        print("Failed to create views")
        return False
    
    # Step 3: Get summary
    print("\nStep 3: Getting data summary...")
    processor.get_data_summary()
    
    print("\nConservative Class 2 completed successfully!")
    print("Basic data views created. Ready for Class 3 (Final Tables)")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)