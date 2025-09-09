# Quick fix script for Unicode issues
import os
import re

def remove_emojis_from_file(file_path):
    """Remove emoji characters from a Python file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Remove common emojis used in the project
        emoji_patterns = [
            r'🏭', r'📊', r'✅', r'❌', r'🚀', r'📁', r'💰', r'📈', r'📦', 
            r'👥', r'🌟', r'🌍', r'🏆', r'🔄', r'📅', r'💎', r'🔍', r'⚙️',
            r'📜', r'⚠️', r'📋', r'🎉', r'✨', r'💡', r'🎯', r'🤖', r'🔮',
            r'💾', r'🏋️', r'🎊', r'⏰', r'🏢', r'🛒', r'💵', r'⭐'
        ]
        
        for pattern in emoji_patterns:
            content = re.sub(pattern + r'\s*', '', content)
        
        # Write back
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"Fixed: {os.path.basename(file_path)}")
        return True
        
    except Exception as e:
        print(f"Error fixing {file_path}: {e}")
        return False

def main():
    """Fix all Python files"""
    files_to_fix = [
        "class1_csv_loader/load_all_csvs.py",
        "class1_csv_loader/csv_loader.py", 
        "class2_stored_procedures/execute_procedures.py",
        "class3_final_tables/setup_final_schema.py",
        "class4_insights/generate_insights.py",
        "class5_machine_learning/ml_analytics.py",
        "run_complete_pipeline.py"
    ]
    
    print("Fixing Unicode issues in Python files...")
    
    for file_path in files_to_fix:
        if os.path.exists(file_path):
            remove_emojis_from_file(file_path)
        else:
            print(f"File not found: {file_path}")
    
    print("\nAll files fixed! You can now run the pipeline.")

if __name__ == "__main__":
    main()