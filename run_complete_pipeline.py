# Master Script to Run Complete Adventure Works Pipeline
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
            print(f"{description} completed successfully!")
            if result.stdout:
                print("Output:")
                print(result.stdout)
            return True
        else:
            print(f"{description} failed!")
            if result.stderr:
                print("Error:")
                print(result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print(f"{description} timed out!")
        return False
    except Exception as e:
        print(f"💥 Error running {description}: {e}")
        return False

def main():
    """Run the complete Adventure Works data pipeline"""
    
    print("=" * 60)
    print("ADVENTURE WORKS COMPLETE DATA PIPELINE")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Define the pipeline steps
    pipeline_steps = [
        ("class1_csv_loader/load_all_csvs.py", "CLASS 1: CSV Data Loading"),
        ("class2_stored_procedures/execute_procedures.py", "CLASS 2: Stored Procedures"),
        ("class3_final_tables/setup_final_schema.py", "CLASS 3: Final Tables & Schema"),
        ("class4_insights/generate_insights.py", "CLASS 4: Business Insights"),
        ("class5_machine_learning/ml_analytics.py", "CLASS 5: Machine Learning Analytics")
    ]
    
    successful_steps = 0
    total_steps = len(pipeline_steps)
    
    # Execute each step
    for script_path, description in pipeline_steps:
        success = run_script(script_path, description)
        if success:
            successful_steps += 1
        else:
            print(f"\nPipeline step failed: {description}")
            user_input = input("Do you want to continue with remaining steps? (y/n): ")
            if user_input.lower() != 'y':
                break
        
        # Small delay between steps
        time.sleep(2)
    
    # Final summary
    print(f"\n{'='*80}")
    print("PIPELINE EXECUTION SUMMARY")
    print(f"{'='*80}")
    print(f"Successful steps: {successful_steps}/{total_steps}")
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if successful_steps == total_steps:
        print("\nCONGRATULATIONS!")
        print("Complete Adventure Works pipeline executed successfully!")
        print("\nNext Steps:")
        print("1. Launch the Streamlit dashboard:")
        print("   streamlit run streamlit_dashboard.py")
        print("\n2. Check generated files:")
        print("   - Excel insights in class4_insights/")
        print("   - ML models in class5_machine_learning/models/")
        print("   - Visualizations in class5_machine_learning/visualizations/")
        print("\n3. Explore the interactive dashboard for:")
        print("   - Executive summary & KPIs")
        print("   - Sales analytics & trends")
        print("   - Customer insights & segmentation")
        print("   - Product performance analysis")
        print("   - ML predictions & forecasts")
        print("   - Real-time monitoring")
        
        # Option to auto-launch dashboard
        launch_dashboard = input("\nWould you like to launch the dashboard now? (y/n): ")
        if launch_dashboard.lower() == 'y':
            print("\nLaunching Adventure Works Dashboard...")
            try:
                subprocess.Popen([sys.executable, "-m", "streamlit", "run", "streamlit_dashboard.py"])
                print("Dashboard launched! Check your browser at http://localhost:8501")
            except Exception as e:
                print(f"Error launching dashboard: {e}")
                print("You can manually launch it with: streamlit run streamlit_dashboard.py")
    else:
        print(f"\nPipeline partially completed ({successful_steps}/{total_steps} steps)")
        print("Please check the errors above and re-run failed steps")
    
    print(f"\n{'='*60}")
    return successful_steps == total_steps

if __name__ == "__main__":
    success = main()
    input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)