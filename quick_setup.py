# Quick Setup Script for Adventure Works Analytics
import subprocess
import sys
import os

def install_requirements():
    """Install all required packages"""
    print("🚀 Installing Adventure Works Analytics Dependencies...")
    print("=" * 60)
    
    # List of required packages
    packages = [
        "pandas>=1.5.0",
        "sqlalchemy>=1.4.0", 
        "pymysql>=1.0.0",
        "cryptography>=3.4.0",
        "openpyxl>=3.0.0",
        "xlsxwriter>=3.0.0",
        "scikit-learn>=1.3.0",
        "matplotlib>=3.7.0",
        "seaborn>=0.12.0",
        "streamlit>=1.28.0",
        "plotly>=5.15.0",
        "joblib>=1.3.0",
        "numpy>=1.24.0"
    ]
    
    print("📦 Installing packages:")
    for package in packages:
        print(f"   • {package}")
    
    print("\n⏳ This may take a few minutes...")
    
    try:
        # Install packages
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "--upgrade", "pip"
        ])
        
        subprocess.check_call([
            sys.executable, "-m", "pip", "install"
        ] + packages)
        
        print("\n✅ All packages installed successfully!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error installing packages: {e}")
        print("\n💡 Try running manually:")
        print("pip install -r requirements.txt")
        return False

def verify_installation():
    """Verify all packages are installed correctly"""
    print("\n🔍 Verifying installation...")
    
    test_imports = [
        ("pandas", "pd"),
        ("sqlalchemy", None),
        ("streamlit", "st"),
        ("plotly.express", "px"),
        ("sklearn", None),
        ("matplotlib.pyplot", "plt"),
        ("seaborn", "sns"),
        ("numpy", "np")
    ]
    
    all_good = True
    
    for module, alias in test_imports:
        try:
            if alias:
                exec(f"import {module} as {alias}")
            else:
                exec(f"import {module}")
            print(f"   ✅ {module}")
        except ImportError as e:
            print(f"   ❌ {module}: {e}")
            all_good = False
    
    return all_good

def launch_dashboard():
    """Launch the Streamlit dashboard"""
    print("\n🚀 Launching Adventure Works Dashboard...")
    
    try:
        # Check if streamlit_dashboard.py exists
        if not os.path.exists("streamlit_dashboard.py"):
            print("❌ streamlit_dashboard.py not found in current directory")
            return False
        
        # Launch Streamlit
        subprocess.Popen([
            sys.executable, "-m", "streamlit", "run", "streamlit_dashboard.py",
            "--server.headless", "false",
            "--server.port", "8501"
        ])
        
        print("✅ Dashboard launched successfully!")
        print("🌐 Open your browser and go to: http://localhost:8501")
        return True
        
    except Exception as e:
        print(f"❌ Error launching dashboard: {e}")
        return False

def main():
    """Main setup function"""
    print("🏭" * 20)
    print("🚀 ADVENTURE WORKS ANALYTICS SETUP")
    print("🏭" * 20)
    
    # Step 1: Install packages
    if not install_requirements():
        return False
    
    # Step 2: Verify installation
    if not verify_installation():
        print("\n⚠️ Some packages failed to install properly")
        return False
    
    print("\n✅ All packages installed and verified!")
    
    # Step 3: Option to launch dashboard
    launch = input("\n🚀 Would you like to launch the dashboard now? (y/n): ")
    if launch.lower() == 'y':
        launch_dashboard()
        print("\n💡 The dashboard is running in the background.")
        print("💡 To stop it, press Ctrl+C in the terminal or close this window.")
    
    print("\n🎯 Next Steps:")
    print("1. Run complete pipeline: python run_complete_pipeline.py")
    print("2. Launch dashboard: streamlit run streamlit_dashboard.py")
    print("3. Or use individual class scripts as needed")
    
    print(f"\n{'🏭' * 20}")
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        input("\nPress Enter to exit...")
    sys.exit(0 if success else 1)