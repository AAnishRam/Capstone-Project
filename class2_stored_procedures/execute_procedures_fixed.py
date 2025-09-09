# Class 2: Stored Procedures Executor
import os
import sys
import time
from sqlalchemy import create_engine, text

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig

class StoredProcedureExecutor:
    """Execute Adventure Works stored procedures"""
    
    def __init__(self):
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
        
    def execute_sql_file(self, sql_file_path):
        """Execute SQL file for creating stored procedures"""
        print(f"Executing SQL file: {os.path.basename(sql_file_path)}")
        
        try:
            with open(sql_file_path, 'r', encoding='utf-8') as file:
                sql_content = file.read()
            
            # Split into individual statements (procedures)
            procedures = sql_content.split('DELIMITER $$')
            
            with self.engine.connect() as conn:
                for i, procedure_content in enumerate(procedures):
                    if procedure_content.strip():
                        try:
                            # Clean up the procedure content
                            cleaned_content = procedure_content.replace('$$', '').strip()
                            if cleaned_content:
                                # Split by semicolons but be careful with procedure bodies
                                statements = self._split_statements(cleaned_content)
                                
                                for statement in statements:
                                    if statement.strip():
                                        conn.execute(text(statement))
                                        conn.commit()
                        except Exception as e:
                            print(f"Warning in procedure {i+1}: {str(e)[:100]}...")
            
            print("SQL file executed successfully")
            return True
            
        except Exception as e:
            print(f"Error executing SQL file: {e}")
            return False
    
    def _split_statements(self, content):
        """Smart split SQL statements while preserving procedure bodies"""
        statements = []
        current_statement = ""
        in_procedure = False
        
        lines = content.split('\n')
        for line in lines:
            stripped_line = line.strip().upper()
            
            if 'CREATE PROCEDURE' in stripped_line or 'CREATE OR REPLACE PROCEDURE' in stripped_line:
                in_procedure = True
            
            current_statement += line + '\n'
            
            if line.strip().endswith(';'):
                if not in_procedure or 'END' in stripped_line:
                    statements.append(current_statement.strip())
                    current_statement = ""
                    in_procedure = False
        
        if current_statement.strip():
            statements.append(current_statement.strip())
        
        return statements
    
    def check_staging_tables(self):
        """Check if required staging tables exist"""
        print("Checking staging tables...")
        
        required_tables = ['stg_customers', 'stg_products', 'stg_sales', 'stg_salesterritory']
        
        try:
            with self.engine.connect() as conn:
                for table in required_tables:
                    result = conn.execute(text(f"SHOW TABLES LIKE '{table}'"))
                    if not result.fetchone():
                        print(f"Missing required table: {table}")
                        return False
                    else:
                        # Check row count
                        count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                        count = count_result.scalar()
                        print(f"   {table}: {count:,} records")
                
                print("All required staging tables found!")
                return True
                
        except Exception as e:
            print(f"Error checking staging tables: {e}")
            return False
    
    def execute_procedure(self, procedure_name, params=None):
        """Execute a stored procedure"""
        print(f"Executing procedure: {procedure_name}")
        
        try:
            with self.engine.connect() as conn:
                if params:
                    result = conn.execute(text(f"CALL {procedure_name}({params})"))
                else:
                    result = conn.execute(text(f"CALL {procedure_name}()"))
                
                conn.commit()
                
                # Try to get result if any
                try:
                    rows = result.fetchall()
                    if rows:
                        print(f"   Procedure returned {len(rows)} rows")
                except:
                    pass  # Some procedures don't return results
                
                print(f"   {procedure_name} executed successfully")
                return True
                
        except Exception as e:
            print(f"Error executing {procedure_name}: {e}")
            return False
    
    def get_transformation_summary(self):
        """Get summary of data transformations"""
        print("\nTransformation Summary:")
        
        summary_queries = [
            ("Cleaned Customers", "SELECT COUNT(*) FROM dim_customers WHERE full_name IS NOT NULL"),
            ("Sales Records", "SELECT COUNT(*) FROM fact_sales"),
            ("Product Categories", "SELECT COUNT(DISTINCT product_category) FROM dim_products"),
            ("Sales Territories", "SELECT COUNT(*) FROM dim_sales_territory")
        ]
        
        try:
            with self.engine.connect() as conn:
                for description, query in summary_queries:
                    try:
                        result = conn.execute(text(query))
                        count = result.scalar()
                        print(f"   {description}: {count:,}")
                    except Exception as e:
                        print(f"   {description}: Error - {e}")
        except Exception as e:
            print(f"Error getting summary: {e}")

def main():
    """Main execution function"""
    print("=" * 60)
    print("ADVENTURE WORKS STORED PROCEDURES - CLASS 2")
    print("=" * 60)
    
    executor = StoredProcedureExecutor()
    
    # Step 1: Check prerequisites
    print("\nStep 1: Checking prerequisites...")
    if not executor.check_staging_tables():
        print("Required staging tables not found!")
        print("Please run Class 1 (CSV Loader) first")
        return False
    
    # Step 2: Create stored procedures
    print("\nStep 2: Creating stored procedures...")
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sql_file = os.path.join(current_dir, "create_procedures.sql")
    
    if not executor.execute_sql_file(sql_file):
        print("Failed to create stored procedures")
        return False
    
    # Step 3: Execute transformations
    print("\nStep 3: Running data transformations...")
    
    procedures = [
        "sp_clean_customer_data",
        "sp_sales_by_territory", 
        "sp_product_performance",
        "sp_sales_time_analysis",
        "sp_top_customers_analysis"
    ]
    
    successful_procedures = 0
    
    for procedure in procedures:
        time.sleep(1)  # Small delay between procedures
        if executor.execute_procedure(procedure):
            successful_procedures += 1
    
    # Step 4: Summary
    print("\n" + "=" * 60)
    print("EXECUTION SUMMARY")
    print("=" * 60)
    print(f"Successful procedures: {successful_procedures}/{len(procedures)}")
    
    if successful_procedures == len(procedures):
        print("All stored procedures executed successfully!")
        executor.get_transformation_summary()
        print("\nClass 2 completed! Ready for Class 3 (Final Tables)")
        return True
    else:
        print("Some procedures failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)