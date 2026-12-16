#!/usr/bin/env python3
"""
PySide6 Migration Script

This script helps migrate from PySide2 to PySide6 and installs the necessary dependencies.
"""

import sys
import subprocess
import os
from pathlib import Path


def run_command(command, description):
    """Run a command and return success status"""
    print(f"Running: {description}")
    try:
        result = subprocess.run(command, shell=True, check=True, 
                              capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        if result.stdout:
            print(f"Output: {result.stdout.strip()}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed")
        print(f"Error: {e.stderr}")
        return False


def check_python_version():
    """Check if Python version is compatible with PySide6"""
    version = sys.version_info
    print(f"Python version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print("❌ PySide6 requires Python 3.7 or higher")
        return False
    
    print("✅ Python version is compatible with PySide6")
    return True


def uninstall_pyside2():
    """Uninstall PySide2 if present"""
    print("\n=== UNINSTALLING PYSIDE2 ===")
    
    # Check if PySide2 is installed
    try:
        import PySide2
        print("PySide2 is currently installed, removing...")
        success = run_command(
            f"{sys.executable} -m pip uninstall PySide2 -y",
            "Uninstalling PySide2"
        )
        if success:
            print("✅ PySide2 uninstalled successfully")
        return success
    except ImportError:
        print("PySide2 is not installed, skipping uninstall")
        return True


def install_pyside6():
    """Install PySide6 and dependencies"""
    print("\n=== INSTALLING PYSIDE6 AND DEPENDENCIES ===")
    
    packages = [
        ("PySide6", "PySide6 GUI framework"),
        ("pandas", "Data analysis library"),
        ("numpy", "Numerical computing library")
    ]
    
    success = True
    for package, description in packages:
        if not run_command(
            f"{sys.executable} -m pip install {package} --upgrade",
            f"Installing {description}"
        ):
            success = False
    
    return success


def test_imports():
    """Test if all required modules can be imported"""
    print("\n=== TESTING IMPORTS ===")
    
    modules = [
        ("PySide6.QtCore", "PySide6 Core"),
        ("PySide6.QtWidgets", "PySide6 Widgets"),
        ("PySide6.QtGui", "PySide6 GUI"),
        ("pandas", "Pandas"),
        ("numpy", "NumPy"),
    ]
    
    success = True
    for module, description in modules:
        try:
            __import__(module)
            print(f"✅ {description}: Available")
        except ImportError as e:
            print(f"❌ {description}: Failed to import - {e}")
            success = False
    
    return success


def test_pdf_support():
    """Test PDF support availability"""
    print("\n=== TESTING PDF SUPPORT ===")
    
    try:
        from PySide6.QtPdf import QPdfDocument
        from PySide6.QtPdfWidgets import QPdfView
        print("✅ PDF support: Available")
        return True
    except ImportError as e:
        print(f"⚠ PDF support: Limited - {e}")
        print("  PDF viewing may not work in the full GUI")
        return False


def test_gui_applications():
    """Test if GUI applications can be imported"""
    print("\n=== TESTING GUI APPLICATIONS ===")
    
    # Change to script directory
    script_dir = Path(__file__).parent
    original_cwd = Path.cwd()
    
    try:
        os.chdir(script_dir)
        
        # Test simple GUI (should always work)
        try:
            import qet_simple_gui
            print("✅ Simple GUI (tkinter): Import successful")
            simple_gui_ok = True
        except ImportError as e:
            print(f"❌ Simple GUI (tkinter): Import failed - {e}")
            simple_gui_ok = False
        
        # Test full GUI (requires PySide6)
        try:
            import qet_gui
            print("✅ Full GUI (PySide6): Import successful")
            full_gui_ok = True
        except ImportError as e:
            print(f"❌ Full GUI (PySide6): Import failed - {e}")
            full_gui_ok = False
        
        # Test universal launcher
        try:
            import launch_universal
            print("✅ Universal Launcher: Import successful")
            launcher_ok = True
        except ImportError as e:
            print(f"❌ Universal Launcher: Import failed - {e}")
            launcher_ok = False
        
        return simple_gui_ok, full_gui_ok, launcher_ok
        
    finally:
        os.chdir(original_cwd)


def create_test_script():
    """Create a test script to verify the installation"""
    print("\n=== CREATING TEST SCRIPT ===")
    
    test_script_content = '''#!/usr/bin/env python3
"""
PySide6 Installation Test

This script tests if PySide6 and all dependencies are properly installed.
"""

def test_basic_gui():
    """Test basic PySide6 GUI functionality"""
    try:
        from PySide6.QtWidgets import QApplication, QLabel, QWidget, QVBoxLayout
        from PySide6.QtCore import Qt
        
        # Create application (don't show window in test)
        app = QApplication([])
        
        # Create a simple widget
        widget = QWidget()
        layout = QVBoxLayout()
        label = QLabel("PySide6 Test - Installation Successful!")
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)
        widget.setLayout(layout)
        
        print("✅ Basic PySide6 GUI functionality works")
        return True
        
    except Exception as e:
        print(f"❌ Basic PySide6 GUI test failed: {e}")
        return False

def main():
    """Main test function"""
    print("PySide6 Installation Test")
    print("=" * 40)
    
    success = test_basic_gui()
    
    if success:
        print("\\n🎉 PySide6 installation test passed!")
        print("You can now run the QET GUI applications:")
        print("  python launch_universal.py")
        print("  python qet_gui.py")
        print("  python qet_simple_gui.py")
    else:
        print("\\n❌ PySide6 installation test failed!")
        print("Please check the error messages above.")
    
    return success

if __name__ == "__main__":
    main()
'''
    
    try:
        with open("test_pyside6.py", "w", encoding="utf-8") as f:
            f.write(test_script_content)
        print("✅ Test script created: test_pyside6.py")
        return True
    except Exception as e:
        print(f"❌ Failed to create test script: {e}")
        return False


def main():
    """Main migration function"""
    print("QET Analysis Suite - PySide6 Migration")
    print("=" * 50)
    print("This script will migrate your QET Analysis Suite from PySide2 to PySide6")
    print()
    
    # Check Python version
    if not check_python_version():
        print("\n❌ Migration failed: Incompatible Python version")
        return False
    
    # Ask for confirmation
    response = input("Proceed with PySide6 migration? (y/n): ").lower().strip()
    if response != 'y':
        print("Migration cancelled.")
        return False
    
    # Step 1: Uninstall PySide2
    if not uninstall_pyside2():
        print("⚠ Warning: Failed to uninstall PySide2, continuing anyway...")
    
    # Step 2: Install PySide6 and dependencies
    if not install_pyside6():
        print("\n❌ Migration failed: Could not install required packages")
        return False
    
    # Step 3: Test imports
    if not test_imports():
        print("\n❌ Migration failed: Import tests failed")
        return False
    
    # Step 4: Test PDF support
    pdf_support = test_pdf_support()
    
    # Step 5: Test GUI applications
    simple_ok, full_ok, launcher_ok = test_gui_applications()
    
    # Step 6: Create test script
    test_script_created = create_test_script()
    
    # Summary
    print("\n" + "=" * 50)
    print("MIGRATION SUMMARY")
    print("=" * 50)
    
    print(f"✅ PySide6 Installation: Success")
    print(f"✅ Dependencies: Success")
    print(f"{'✅' if pdf_support else '⚠'} PDF Support: {'Available' if pdf_support else 'Limited'}")
    print(f"{'✅' if simple_ok else '❌'} Simple GUI: {'Working' if simple_ok else 'Failed'}")
    print(f"{'✅' if full_ok else '❌'} Full GUI: {'Working' if full_ok else 'Failed'}")
    print(f"{'✅' if launcher_ok else '❌'} Universal Launcher: {'Working' if launcher_ok else 'Failed'}")
    print(f"{'✅' if test_script_created else '❌'} Test Script: {'Created' if test_script_created else 'Failed'}")
    
    if full_ok and simple_ok and launcher_ok:
        print("\n🎉 Migration completed successfully!")
        print("\nNext steps:")
        print("1. Run the test script: python test_pyside6.py")
        print("2. Launch the GUI: python launch_universal.py")
        print("3. Try the full GUI: python qet_gui.py")
        
        if test_script_created:
            print("\nRunning automatic test...")
            run_command(f"{sys.executable} test_pyside6.py", "Running installation test")
        
        return True
    else:
        print("\n⚠ Migration completed with issues!")
        print("Some GUI applications may not work properly.")
        print("Check the error messages above for details.")
        return False


if __name__ == "__main__":
    try:
        success = main()
        if not success:
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nMigration cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Migration failed with unexpected error: {e}")
        sys.exit(1)
    
    input("\nPress Enter to exit...")
