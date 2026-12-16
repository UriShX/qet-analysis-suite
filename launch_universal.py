#!/usr/bin/env python3
"""
QET GUI Launcher - Universal

This script detects available GUI frameworks and launches the appropriate version
of the QET Analysis Suite.
"""

import sys
import os
import subprocess
from pathlib import Path


def check_pyside6():
    """Check if PySide6 is available"""
    try:
        import PySide6
        return True, PySide6.__version__
    except ImportError:
        return False, None


def check_pandas():
    """Check if pandas is available"""
    try:
        import pandas as pd
        return True, pd.__version__ 
    except ImportError:
        return False, None


def install_package(package_name):
    """Install a package using pip"""
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', package_name])
        return True
    except subprocess.CalledProcessError:
        return False


def main():
    """Main launcher function"""
    print("QET Analysis Suite - Universal Launcher")
    print("="*50)
    
    # Check current directory
    required_files = [
        'qet_bom_extractor.py',
        'qet_conductor_extractor.py', 
        'view_bom.py',
        'view_conductors.py'
    ]
    
    missing_files = []
    for file in required_files:
        if not Path(file).exists():
            missing_files.append(file)
        else:
            print(f"✓ Found {file}")
    
    if missing_files:
        print(f"\n✗ Missing required files: {', '.join(missing_files)}")
        print("Please ensure all QET analysis files are in the current directory.")
        input("Press Enter to exit...")
        return False
    
    print("\nChecking GUI framework availability...")
    
    # Check PySide6
    pyside6_available, pyside6_version = check_pyside6()
    print(f"PySide6: {'✓' if pyside6_available else '✗'} {pyside6_version or 'Not available'}")
    
    # Check pandas
    pandas_available, pandas_version = check_pandas()
    print(f"pandas: {'✓' if pandas_available else '✗'} {pandas_version or 'Not available'}")
    
    # Check tkinter (should be built-in)
    try:
        import tkinter
        tkinter_available = True
        print(f"tkinter: ✓ Built-in")
    except ImportError:
        tkinter_available = False
        print(f"tkinter: ✗ Not available")
    
    print("\nAvailable GUI options:")
    
    # Determine which GUIs are available
    options = []
    
    if pyside6_available and pandas_available:
        options.append(("1", "Full Featured GUI (PySide6)", "qet_gui.py"))
        print("1. Full Featured GUI (PySide6) - Recommended")
        print("   - Advanced PDF viewing")
        print("   - Professional interface")
        print("   - Full analysis capabilities")
    
    if tkinter_available:
        options.append(("2", "Simple GUI (tkinter)", "qet_simple_gui.py"))
        print("2. Simple GUI (tkinter) - Maximum Compatibility")
        print("   - Basic interface using built-in tkinter")
        print("   - All analysis features")
        print("   - No additional dependencies")
    
    if not pandas_available:
        print("\n⚠ Warning: pandas not available")
        print("  Some analysis features may be limited")
        response = input("Install pandas now? (y/n): ").lower().strip()
        if response == 'y':
            print("Installing pandas...")
            if install_package('pandas'):
                print("✓ pandas installed successfully")
                pandas_available = True
            else:
                print("✗ Failed to install pandas")
    
    if not options:
        print("\n✗ No GUI frameworks available!")
        print("Please install PySide6 or ensure tkinter is available.")
        input("Press Enter to exit...")
        return False
    
    # Get user choice
    if len(options) == 1:
        choice = options[0][0]
        print(f"\nAutomatically selecting: {options[0][1]}")
    else:
        print(f"\nSelect an option (1-{len(options)}):")
        while True:
            try:
                choice = input("Choice: ").strip()
                if any(opt[0] == choice for opt in options):
                    break
                else:
                    print("Invalid choice. Please try again.")
            except KeyboardInterrupt:
                print("\nCancelled by user.")
                return False
    
    # Launch selected GUI
    selected_option = next(opt for opt in options if opt[0] == choice)
    gui_file = selected_option[2]
    
    print(f"\nLaunching {selected_option[1]}...")
    
    try:
        if gui_file == "qet_gui.py":
            from qet_gui import main as gui_main
        else:
            from qet_simple_gui import main as gui_main
        
        gui_main()
        return True
        
    except ImportError as e:
        print(f"✗ Failed to import GUI module: {e}")
        
        # Try to install missing dependencies
        if "PySide6" in str(e) and gui_file == "qet_gui.py":
            response = input("Install PySide6? (y/n): ").lower().strip()
            if response == 'y':
                print("Installing PySide6...")
                if install_package('PySide6'):
                    print("✓ PySide6 installed. Please restart the launcher.")
                else:
                    print("✗ Failed to install PySide6")
                    print("Will try to launch simple GUI instead...")
                    try:
                        from qet_simple_gui import main as simple_main
                        simple_main()
                        return True
                    except Exception as e2:
                        print(f"✗ Simple GUI also failed: {e2}")
        
        input("Press Enter to exit...")
        return False
        
    except Exception as e:
        print(f"✗ Error launching GUI: {e}")
        input("Press Enter to exit...")
        return False


if __name__ == "__main__":
    try:
        success = main()
        if not success:
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        input("Press Enter to exit...")
        sys.exit(1)
