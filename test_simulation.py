"""
Test script to verify the simulation setup.
"""
import os
import sys

def check_dependencies():
    """Check if all required dependencies are installed."""
    print("Checking dependencies...")
    
    required_packages = [
        'numpy', 'torch', 'traci', 'gym'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            __import__(package)
            print(f"  [OK] {package}")
        except ImportError:
            print(f"  [X] {package} - MISSING")
            missing.append(package)
    
    if missing:
        print(f"\nMissing packages: {', '.join(missing)}")
        print("Install with: pip install -r requirements.txt")
        return False
    
    return True

def check_sumo():
    """Check if SUMO is installed and accessible."""
    print("\nChecking SUMO installation...")
    
    try:
        import traci
        print("  [OK] traci module available")
        
        # Try to import sumolib
        try:
            import sumolib
            print("  [OK] sumolib available")
        except:
            print("  [WARN] sumolib not available (optional)")
        
        return True
    except ImportError:
        print("  [X] SUMO not found")
        print("  Please install SUMO from https://www.eclipse.org/sumo/")
        print("  Make sure SUMO is in your system PATH")
        return False

def check_files():
    """Check if required files exist."""
    print("\nChecking project files...")
    
    required_files = [
        'main.py',
        'requirements.txt',
        'src/sensor.py',
        'src/rl_agent.py',
        'src/cnn_model.py',
        'src/traffic_override.py',
        'src/lane_priority.py',
        'sumo_config/intersection.sumocfg'
    ]
    
    all_exist = True
    for file in required_files:
        if os.path.exists(file):
            print(f"  [OK] {file}")
        else:
            print(f"  [X] {file} - MISSING")
            all_exist = False
    
    return all_exist

def main():
    """Run all checks."""
    print("=" * 50)
    print("SUMO Traffic Override System - Setup Check")
    print("=" * 50)
    
    deps_ok = check_dependencies()
    sumo_ok = check_sumo()
    files_ok = check_files()
    
    print("\n" + "=" * 50)
    if deps_ok and sumo_ok and files_ok:
        print("[SUCCESS] All checks passed! System is ready.")
        print("\nNext steps:")
        print("1. Create SUMO network (see setup_sumo_network.md)")
        print("2. Run: python main.py sumo_config/intersection.sumocfg")
    else:
        print("[ERROR] Some checks failed. Please fix the issues above.")
    print("=" * 50)

if __name__ == "__main__":
    main()

