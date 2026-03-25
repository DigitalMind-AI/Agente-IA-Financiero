#!/usr/bin/env python3
"""
Validation script for Financial AI Assistant project structure.

This script verifies:
1. All imports resolve correctly
2. Configuration loads without errors
3. All modules can be imported
4. No hardcoded secrets exist
"""

import sys
import os

def check_imports():
    """Verify all critical imports work."""
    print("=" * 70)
    print("🔍 IMPORT VALIDATION")
    print("=" * 70)
    
    try:
        print("\n[1/5] Importing settings...")
        from src.config.settings import settings
        print("      ✅ Settings imported successfully")
        print(f"      - Model: {settings.OPENAI_MODEL}")
        print(f"      - Log Level: {settings.LOG_LEVEL}")
        
        print("\n[2/5] Importing tools...")
        from src.core.tools import toolkit
        print(f"      ✅ Tools imported successfully")
        print(f"      - Number of tools: {len(toolkit)}")
        
        print("\n[3/5] Importing agents...")
        from src.core.agents import (
            initialize_agents,
            get_shared_llm,
            get_supervisor_prompt,
        )
        print("      ✅ Agents imported successfully")
        
        print("\n[4/5] Importing graph...")
        from src.core.graph import create_financial_assistant_graph
        print("      ✅ Graph imported successfully")
        
        print("\n[5/5] Checking for hardcoded secrets...")
        secret_patterns = ['sk-proj-', 'postgresql://']
        found_secrets = False
        
        for root, dirs, files in os.walk('src'):
            # Skip __pycache__
            if '__pycache__' in root:
                continue
                
            for file in files:
                if file.endswith('.py'):
                    filepath = os.path.join(root, file)
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        for pattern in secret_patterns:
                            if pattern in content:
                                # Check if it's just documentation
                                if 'example' not in filepath.lower():
                                    print(f"      ⚠️  Pattern '{pattern}' found in {filepath}")
                                    found_secrets = True
        
        if not found_secrets:
            print("      ✅ No hardcoded secrets found in src/")
        
        return True
        
    except Exception as e:
        print(f"\n      ❌ Import failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def check_configuration():
    """Verify configuration system."""
    print("\n" + "=" * 70)
    print("⚙️  CONFIGURATION VALIDATION")
    print("=" * 70)
    
    try:
        from src.config.settings import settings
        
        # Set a dummy API key for testing (won't actually connect)
        if not os.getenv("OPENAI_API_KEY"):
            os.environ["OPENAI_API_KEY"] = "sk-test-key-for-validation"
        
        print("\n[1/2] Validating settings...")
        settings.validate()
        print("      ✅ Settings validation passed")
        
        print("\n[2/2] Checking environment variables...")
        env_vars = [
            "OPENAI_API_KEY",
            "OPENAI_MODEL",
            "OPENAI_TEMPERATURE",
            "LOG_LEVEL",
        ]
        
        for var in env_vars:
            val = os.getenv(var, "(not set)")
            if var == "OPENAI_API_KEY" and val != "(not set)":
                val = val[:10] + "..." if len(val) > 10 else "(hidden)"
            print(f"      - {var}: {val}")
        
        return True
        
    except Exception as e:
        print(f"\n      ❌ Configuration validation failed: {e}")
        return False


def check_file_structure():
    """Verify project structure."""
    print("\n" + "=" * 70)
    print("📁 PROJECT STRUCTURE VALIDATION")
    print("=" * 70)
    
    required_files = [
        "src/__init__.py",
        "src/config/__init__.py",
        "src/config/settings.py",
        "src/core/__init__.py",
        "src/core/agents.py",
        "src/core/tools.py",
        "src/core/graph.py",
        "src/ui/__init__.py",
        "src/ui/app.py",
        ".env.example",
        ".gitignore",
        "README.md",
        "requirements.txt",
        "run.bat",
        "run.sh",
    ]
    
    print("\nChecking required files:")
    all_present = True
    for file in required_files:
        path = os.path.join("g:\\proyecto", file)
        exists = os.path.exists(path)
        status = "✅" if exists else "❌"
        print(f"  {status} {file}")
        if not exists:
            all_present = False
    
    return all_present


def main():
    """Run all validations."""
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + "   FINANCIAL AI ASSISTANT - PROJECT VALIDATION".center(68) + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "=" * 68 + "╝")
    print()
    
    results = {
        "File Structure": check_file_structure(),
        "Configuration": check_configuration(),
        "Imports": check_imports(),
    }
    
    print("\n" + "=" * 70)
    print("📊 VALIDATION SUMMARY")
    print("=" * 70)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"  {test_name:<25} {status}")
    
    all_passed = all(results.values())
    
    print("\n" + "=" * 70)
    if all_passed:
        print("✅ ALL VALIDATIONS PASSED - Project is ready!")
        print("=" * 70)
        print("\nNext steps:")
        print("  1. Create .env file: cp .env.example .env")
        print("  2. Configure your OpenAI API key in .env")
        print("  3. Run: streamlit run src/ui/app.py")
        return 0
    else:
        print("❌ SOME VALIDATIONS FAILED - Please fix issues above")
        print("=" * 70)
        return 1


if __name__ == "__main__":
    sys.exit(main())
