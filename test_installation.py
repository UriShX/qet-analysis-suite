#!/usr/bin/env python3
"""
QET Analysis Suite - Installation Test Script
============================================

This script tests that all components of the QET Analysis Suite are properly installed
and working with PySide6.
"""

import sys
import os

def test_python_version():
    """Test Python version compatibility."""
    print("Testing Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 7:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} is supported")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} is too old (need 3.7+)")
        return False

def test_core_imports():
    """Test core Python libraries."""
    print("\nTesting core libraries...")
    try:
        import pandas as pd
        print(f"✅ pandas {pd.__version__}")
    except ImportError:
        print("❌ pandas not found")
        return False
    
    try:
        import numpy as np
        print(f"✅ numpy {np.__version__}")
    except ImportError:
        print("❌ numpy not found")
        return False
    
    return True

def test_pyside6():
    """Test PySide6 installation."""
    print("\nTesting PySide6...")
    try:
        import PySide6
        print(f"✅ PySide6 {PySide6.__version__}")
        
        # Test key components
        from PySide6.QtWidgets import QApplication, QMainWindow, QWidget
        from PySide6.QtCore import Qt, QThread, Signal
        from PySide6.QtGui import QFont, QAction
        print("✅ PySide6 core components working")
        
        # Test PDF components
        from PySide6.QtPdf import QPdfDocument
        from PySide6.QtPdfWidgets import QPdfView
        print("✅ PySide6 PDF components working")
        
        return True
    except ImportError as e:
        print(f"❌ PySide6 import failed: {e}")
        return False

def test_tkinter():
    """Test tkinter fallback."""
    print("\nTesting tkinter fallback...")
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        print("✅ tkinter available")
        return True
    except ImportError:
        print("❌ tkinter not available")
        return False

def test_qet_tools():
    """Test QET analysis tools."""
    print("\nTesting QET analysis tools...")
    tools = [
        'qet_bom_extractor.py',
        'qet_conductor_extractor.py',
        'view_bom.py',
        'view_conductors.py'
    ]
    
    all_found = True
    for tool in tools:
        if os.path.exists(tool):
            print(f"✅ {tool}")
        else:
            print(f"❌ {tool} not found")
            all_found = False
    
    return all_found

def test_gui_tools():
    """Test GUI applications."""
    print("\nTesting GUI applications...")
    guis = [
        'qet_gui.py',
        'qet_simple_gui.py',
        'launch_universal.py'
    ]
    
    all_found = True
    for gui in guis:
        if os.path.exists(gui):
            print(f"✅ {gui}")
        else:
            print(f"❌ {gui} not found")
            all_found = False
    
    return all_found

def test_import_compatibility():
    """Test that all tools can be imported."""
    print("\nTesting import compatibility...")
    
    try:
        # Test QET extractors
        sys.path.insert(0, '.')
        
        import qet_bom_extractor
        print("✅ qet_bom_extractor imports successfully")
        
        import qet_conductor_extractor  
        print("✅ qet_conductor_extractor imports successfully")
        
        import view_bom
        print("✅ view_bom imports successfully")
        
        import view_conductors
        print("✅ view_conductors imports successfully")
        
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def main():
    """Run all tests."""
    print("QET Analysis Suite - Installation Test")
    print("=" * 50)
    
    tests = [
        test_python_version,
        test_core_imports,
        test_pyside6,
        test_tkinter,
        test_qet_tools,
        test_gui_tools,
        test_import_compatibility
    ]
    
    results = []
    for test in tests:
        try:
            results.append(test())
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append(False)
    
    print("\n" + "=" * 50)
    print("INSTALLATION TEST SUMMARY")
    print("=" * 50)
    
    if all(results):
        print("✅ ALL TESTS PASSED!")
        print("\nYour QET Analysis Suite installation is ready to use!")
        print("\nTo launch the application:")
        print("1. python launch_universal.py  # Recommended")
        print("2. python qet_gui.py          # Full PySide6 GUI")
        print("3. python qet_simple_gui.py   # Tkinter fallback")
    else:
        print("❌ SOME TESTS FAILED!")
        print("\nPlease check the error messages above and:")
        print("1. Install missing dependencies with: pip install pandas numpy PySide6")
        print("2. Verify all script files are present")
        print("3. Run this test again")
    
    return all(results)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
