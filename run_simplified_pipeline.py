# Simplified Pipeline - Works Around Complex Issues
import os
import sys
import subprocess
import time
from datetime import datetime

def run_script(script_path, description):
    """Run a Python script and return success status"""
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}")
    
    try:
        # Change to script directory
        script_dir = os.path.dirname(script_path)
        original_dir = os.getcwd()
        
        if script_dir:
            os.chdir(script_dir)
            script_name = os.path.basename(script_path)
        else:
            script_name = script_path
        
        # Run the script
        result = subprocess.run([sys.executable, script_name], 
                              capture_output=True, text=True, timeout=300)
        
        # Return to original directory
        os.chdir(original_dir)
        
        if result.returncode == 0:
            print(f"SUCCESS: {description} completed!")
            if result.stdout:
                print("Output:")
                print(result.stdout)
            return True
        else:
            print(f"FAILED: {description} failed!")
            if result.stderr:
                print("Error:")
                print(result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT: {description} timed out!")
        return False
    except Exception as e:
        print(f"ERROR: {description}: {e}")
        return False

def main():
    """Run the simplified Adventure Works pipeline"""
    
    print("=" * 60)
    print("ADVENTURE WORKS SIMPLIFIED PIPELINE")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test database connection first
    print("\nTesting database connection...")
    success = run_script("test_db_connection.py", "DATABASE CONNECTION TEST")
    if not success:
        print("\nDatabase connection failed. Please check your configuration.")
        print("Edit config/database_config.py with your database details.")
        return False
    
    # Define the simplified pipeline steps
    pipeline_steps = [
        ("class1_csv_loader/load_all_csvs.py", "CLASS 1: CSV Data Loading"),
        ("class2_simple/simple_processor.py", "CLASS 2: Simple Data Processing"),
        ("class3_simple/simple_final_tables.py", "CLASS 3: Final Tables"),
        ("class4_insights/generate_insights.py", "CLASS 4: Business Insights")
    ]
    
    successful_steps = 0
    total_steps = len(pipeline_steps)
    
    # Execute each step
    for script_path, description in pipeline_steps:
        if os.path.exists(script_path):
            success = run_script(script_path, description)
            if success:
                successful_steps += 1
            else:
                print(f"\nPipeline step failed: {description}")
                user_input = input("Do you want to continue with remaining steps? (y/n): ")
                if user_input.lower() != 'y':
                    break
        else:
            print(f"\nScript not found: {script_path}")
            print("Skipping this step...")
        
        # Small delay between steps
        time.sleep(2)
    
    # Final summary
    print(f"\n{'='*80}")
    print("SIMPLIFIED PIPELINE SUMMARY")
    print(f"{'='*80}")
    print(f"Successful steps: {successful_steps}/{total_steps}")
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if successful_steps >= 3:  # At least through final tables
        print("\nPIPELINE MOSTLY SUCCESSFUL!")
        print("You now have data loaded and can try:")
        print("1. Install Streamlit: pip install streamlit")
        print("2. Launch dashboard: python -m streamlit run streamlit_dashboard.py")
        print("3. Or run insights: python class4_insights/generate_insights.py")
        
        # Option to install streamlit
        install_streamlit = input("\nWould you like to install Streamlit now? (y/n): ")
        if install_streamlit.lower() == 'y':
            try:
                print("Installing Streamlit...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", "streamlit", "plotly"])
                print("Streamlit installed successfully!")
                
                launch = input("Launch dashboard now? (y/n): ")
                if launch.lower() == 'y':
                    print("Launching dashboard...")
                    subprocess.Popen([sys.executable, "-m", "streamlit", "run", "streamlit_dashboard.py"])
                    print("Dashboard launched! Check your browser at http://localhost:8501")
            except Exception as e:
                print(f"Error installing Streamlit: {e}")
    else:
        print(f"\nPipeline partially completed ({successful_steps}/{total_steps} steps)")
        print("Please check the errors above and re-run failed steps")
    
    print(f"\n{'='*60}")
    return successful_steps >= 3

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)