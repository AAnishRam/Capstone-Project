# Install Dependencies Script
import subprocess
import sys

def install_dependencies():
    """Install required packages for Adventure Works"""
    print("Installing Adventure Works dependencies...")
    print("This may take a few minutes...")
    
    packages = [
        "pandas",
        "sqlalchemy", 
        "pymysql",
        "cryptography",
        "openpyxl",
        "xlsxwriter",
        "scikit-learn",
        "matplotlib",
        "seaborn",
        "streamlit",
        "plotly",
        "joblib",
        "numpy"
    ]
    
    try:
        # Upgrade pip first
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        
        # Install packages one by one to see progress
        for package in packages:
            print(f"Installing {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        
        print("\nAll packages installed successfully!")
        print("You can now run: python run_complete_pipeline.py")
        return True
        
    except Exception as e:
        print(f"Error installing packages: {e}")
        return False

if __name__ == "__main__":
    install_dependencies()
    input("Press Enter to exit...")