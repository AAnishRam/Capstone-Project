# Class 1: Main script to load all CSV files
import os
import glob
import sys
from csv_loader import CSVLoader

def main():
    """Load all AdventureWorks CSV files"""
    print("=" * 60)
    print("ADVENTURE WORKS CSV LOADER - CLASS 1")
    print("=" * 60)
    
    # Initialize loader
    loader = CSVLoader(load_mode="replace")
    
    # Find CSV files
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    csv_dir = os.path.join(project_root, "data")
    
    # Look for CSV files in multiple locations
    search_paths = [
        os.path.join(csv_dir, "AdventureWorks_*.csv"),
        os.path.join(project_root, "AdventureWorks_*.csv"),
        os.path.join(project_root, "Staging_Load", "AdventureWorks_*.csv"),
        "AdventureWorks_*.csv"  # Current directory
    ]
    
    csv_files = []
    for search_path in search_paths:
        found_files = glob.glob(search_path)
        csv_files.extend(found_files)
    
    # Remove duplicates
    csv_files = list(set(csv_files))
    
    if not csv_files:
        print("WARNING: No CSV files found matching pattern 'AdventureWorks_*.csv'")
        print("Searched in:")
        for path in search_paths:
            print(f"   - {path}")
        print("\nPlease ensure CSV files are in one of the above locations")
        return False
    
    print(f"Found {len(csv_files)} CSV files to process:")
    for i, csv_file in enumerate(csv_files, 1):
        print(f"   {i}. {os.path.basename(csv_file)}")
    
    print("\n" + "=" * 60)
    
    # Process each file
    successful_loads = 0
    failed_loads = 0
    
    for i, csv_file in enumerate(csv_files, 1):
        print(f"\n[{i}/{len(csv_files)}] Processing: {os.path.basename(csv_file)}")
        
        # Generate table name
        base_name = os.path.basename(csv_file)
        table_name = base_name.replace("AdventureWorks_", "").replace(".csv", "").lower()
        table_name = f"stg_{table_name}"  # Add staging prefix
        
        print(f"Target table: {table_name}")
        
        # Load the file
        success = loader.load_csv_to_mysql(csv_file, table_name)
        
        if success:
            successful_loads += 1
        else:
            failed_loads += 1
    
    # Summary
    print("\n" + "=" * 60)
    print("LOADING SUMMARY")
    print("=" * 60)
    print(f"Successful loads: {successful_loads}")
    print(f"Failed loads: {failed_loads}")
    print(f"Total files processed: {len(csv_files)}")
    
    # Get audit summary
    try:
        audit_summary = loader.get_audit_summary()
        if audit_summary:
            print(f"Total records inserted: {audit_summary[3]:,}")
            print(f"Average load time: {audit_summary[4]} seconds")
    except Exception as e:
        print(f"Could not retrieve audit summary: {e}")
    
    print("\nClass 1 (CSV Loading) completed!")
    
    if failed_loads == 0:
        print("All files loaded successfully! Ready for Class 2 (Stored Procedures)")
        return True
    else:
        print("Some files failed to load. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)