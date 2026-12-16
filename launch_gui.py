#!/usr/bin/env python3
"""
QET GUI Launcher

This script helps launch the QET GUI application and manages dependencies.
"""

import sys
import subprocess
import os
from pathlib import Path


def check_dependencies():
    """Check if required dependencies are installed"""
    required_packages = [
        ('PySide6', 'PySide6'),
        ('pandas', 'pandas'),
        ('numpy', 'numpy')
    ]
    
    missing_packages = []
    
    for package_name, import_name in required_packages:
        try:
            __import__(import_name)
            print(f"✓ {package_name} is installed")
        except ImportError:
            print(f"✗ {package_name} is missing")
            missing_packages.append(package_name)
    
    return missing_packages


def install_dependencies(packages):
    """Install missing dependencies"""
    if not packages:
        return True
    
    print(f"\nInstalling missing packages: {', '.join(packages)}")
    
    try:
        for package in packages:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
        print("✓ All packages installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install packages: {e}")
        return False


def launch_gui():
    """Launch the QET GUI application"""
    try:
        # Import and run the GUI
        from qet_gui import main
        main()
    except ImportError as e:
        print(f"Failed to import GUI application: {e}")
        print("Make sure qet_gui.py is in the same directory as this launcher.")
        return False
    except Exception as e:
        print(f"Error launching GUI: {e}")
        return False


def main():
    """Main launcher function"""
    print("QET GUI Launcher")
    print("=" * 40)
    
    # Check current directory
    current_dir = Path.cwd()
    print(f"Current directory: {current_dir}")
    
    # Check if required files exist
    required_files = [
        'qet_gui.py',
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
        print("Please make sure all QET analysis files are in the current directory.")
        return False
    
    print("\nChecking dependencies...")
    missing_packages = check_dependencies()
    
    if missing_packages:
        response = input(f"\nInstall missing packages? (y/n): ").lower().strip()
        if response == 'y':
            if not install_dependencies(missing_packages):
                return False
        else:
            print("Cannot proceed without required packages.")
            return False
    
    print("\nLaunching QET GUI Application...")
    return launch_gui()


if __name__ == "__main__":
    try:
        success = main()
        if not success:
            input("\nPress Enter to exit...")
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        input("Press Enter to exit...")
