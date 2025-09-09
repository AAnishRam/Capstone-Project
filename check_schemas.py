# Check Table Schemas - Utility Script
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from config.database_config import DatabaseConfig
    from sqlalchemy import create_engine, text
    
    print("Checking staging table schemas...")
    
    # Create engine
    engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
    
    # Tables to check
    tables_to_check = [
        'stg_customers',
        'stg_products', 
        'stg_territories',
        'stg_sales_2015',
        'stg_sales_2016',
        'stg_sales_2017'
    ]
    
    with engine.connect() as conn:
        for table in tables_to_check:
            print(f"\n{'='*50}")
            print(f"SCHEMA FOR: {table}")
            print(f"{'='*50}")
            
            try:
                # Get column information
                result = conn.execute(text(f"DESCRIBE {table}"))
                columns = result.fetchall()
                
                print("Column Name".ljust(25) + "Type".ljust(20) + "Null".ljust(8) + "Key")
                print("-" * 60)
                
                for col in columns:
                    field = str(col[0]).ljust(25)
                    type_info = str(col[1]).ljust(20)
                    null_info = str(col[2]).ljust(8)
                    key_info = str(col[3])
                    print(f"{field}{type_info}{null_info}{key_info}")
                
                # Get sample data
                sample_result = conn.execute(text(f"SELECT * FROM {table} LIMIT 3"))
                sample_data = sample_result.fetchall()
                
                if sample_data:
                    print(f"\nSample data (first 3 rows):")
                    column_names = [col[0] for col in columns]
                    print(" | ".join([name[:15].ljust(15) for name in column_names]))
                    print("-" * (16 * len(column_names)))
                    
                    for row in sample_data:
                        values = [str(val)[:15].ljust(15) if val is not None else "NULL".ljust(15) for val in row]
                        print(" | ".join(values))
                        
            except Exception as e:
                print(f"Error checking {table}: {e}")
    
    print(f"\n{'='*60}")
    print("Schema check completed!")
    
except Exception as e:
    print(f"Error: {e}")

input("Press Enter to continue...")