# Class 2: Execute Stored Procedures
import os
import sys
import time
from sqlalchemy import create_engine, text

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.database_config import DatabaseConfig

class StoredProcedureExecutor:
    """Execute stored procedures for data transformation"""
    
    def __init__(self):
        self.engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
    
    def execute_sql_file(self, sql_file_path):
        """Execute SQL file containing stored procedure definitions"""
        print(f"Executing SQL file: {os.path.basename(sql_file_path)}")
        
        try:
            with open(sql_file_path, 'r', encoding='utf-8') as file:
                sql_content = file.read()
            
            # Split by delimiter changes and procedure definitions
            statements = []
            current_statement = ""
            
            for line in sql_content.split('\n'):
                if line.strip().upper().startswith('DELIMITER'):
                    if current_statement.strip():
                        statements.append(current_statement.strip())
                        current_statement = ""
                    continue
                
                current_statement += line + '\n'
                
                # Check for procedure end
                if line.strip().upper().endswith('END//') or line.strip().upper() == 'END;':
                    statements.append(current_statement.strip())
                    current_statement = ""
            
            # Add any remaining statement
            if current_statement.strip():
                statements.append(current_statement.strip())
            
            # Execute each statement
            with self.engine.connect() as conn:
                for i, statement in enumerate(statements):
                    if statement and not statement.strip().startswith('--'):
                        try:
                            # Remove // delimiter if present
                            clean_statement = statement.replace('//', ';').strip()
                            if clean_statement.endswith(';'):
                                clean_statement = clean_statement[:-1]
                            
                            conn.execute(text(clean_statement))
                            conn.commit()
                        except Exception as e:
                            print(f"Error in statement {i+1}: {str(e)[:100]}...")
                            continue
            
            print("SQL file executed successfully")
            return True
            
        except Exception as e:
            print(f"Error executing SQL file: {e}")
            return False
    
    def execute_procedure(self, procedure_name, params=None):
        """Execute a single stored procedure"""
        print(f"🔧 Executing procedure: {procedure_name}")
        
        try:
            with self.engine.connect() as conn:
                if params:
                    result = conn.execute(text(f"CALL {procedure_name}({', '.join(['%s'] * len(params))})"), params)
                else:
                    result = conn.execute(text(f"CALL {procedure_name}()"))
                
                # Fetch result if any
                try:
                    rows = result.fetchall()
                    if rows:
                        for row in rows:
                            print(f"   {row[0]}")
                except:
                    pass
                
                conn.commit()
            
            print(f"Procedure {procedure_name} completed successfully")
            return True
            
        except Exception as e:
            print(f"Error executing procedure {procedure_name}: {e}")
            return False
    
    def check_staging_tables(self):
        """Check if staging tables exist"""
        print("Checking staging tables...")
        
        expected_tables = ['stg_customers', 'stg_sales', 'stg_products', 'stg_salesterritory']
        
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SHOW TABLES LIKE 'stg_%'"))
                existing_tables = [row[0] for row in result.fetchall()]
                
                print(f"Found {len(existing_tables)} staging tables:")
                for table in existing_tables:
                    # Get row count
                    count_result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    row_count = count_result.scalar()
                    print(f"   {table}: {row_count:,} rows")
                
                missing_tables = [table for table in expected_tables if table not in existing_tables]
                if missing_tables:
                    print(f"Missing tables: {', '.join(missing_tables)}")
                    return False
                
                return True
                
        except Exception as e:
            print(f"Error checking staging tables: {e}")
            return False
    
    def get_transformation_summary(self):
        """Get summary of transformed data"""
        print("\nTransformation Summary:")
        
        tables_to_check = [
            'clean_customers',
            'sales_territory_summary', 
            'product_performance',
            'sales_time_analysis',
            'top_customers_analysis'
        ]
        
        try:
            with self.engine.connect() as conn:
                for table in tables_to_check:
                    try:
                        result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                        count = result.scalar()
                        print(f"   {table}: {count:,} records")
                    except:
                        print(f"   {table}: Table not found")
                        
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