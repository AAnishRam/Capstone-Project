# Simple Database Connection Test
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from config.database_config import DatabaseConfig
    from sqlalchemy import create_engine, text
    
    print("Testing database connection...")
    
    # Create engine
    engine = create_engine(DatabaseConfig.get_connection_url(), pool_pre_ping=True)
    
    # Test connection
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1 as test"))
        test_value = result.scalar()
        print(f"Database connection successful! Test value: {test_value}")
        
        # Check if we can see tables
        result = conn.execute(text("SHOW TABLES"))
        tables = result.fetchall()
        print(f"Found {len(tables)} tables in database")
        
        for table in tables[:10]:  # Show first 10 tables
            print(f"  - {table[0]}")
        
        if len(tables) > 10:
            print(f"  ... and {len(tables) - 10} more tables")
    
    print("\nDatabase connection test completed successfully!")
    
except ImportError as e:
    print(f"Import error: {e}")
    print("Please make sure config/database_config.py exists and is properly configured")
    
except Exception as e:
    print(f"Database connection failed: {e}")
    print("Please check your database configuration in config/database_config.py")

input("Press Enter to continue...")