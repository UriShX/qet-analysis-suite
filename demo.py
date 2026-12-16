#!/usr/bin/env python3
"""
QET Analysis Suite - Demo Script

This script demonstrates the capabilities of the QET Analysis Suite
by running a sample analysis on the existing CCASGEN00000018.qet file.
"""

import os
import sys
from pathlib import Path


def demo_command_line_tools():
    """Demonstrate command-line tools"""
    print("QET Analysis Suite - Command Line Demo")
    print("="*50)
    
    # Check if sample QET file exists
    qet_file = "CCASGEN00000018.qet"
    if not Path(qet_file).exists():
        print(f"❌ Sample QET file '{qet_file}' not found.")
        print("Please ensure the QET file is in the current directory.")
        return False
    
    print(f"✅ Found sample QET file: {qet_file}")
    
    # Check if analysis tools exist
    tools = [
        "qet_bom_extractor.py",
        "qet_conductor_extractor.py",
        "view_bom.py",
        "view_conductors.py"
    ]
    
    for tool in tools:
        if not Path(tool).exists():
            print(f"❌ Missing tool: {tool}")
            return False
        print(f"✅ Found tool: {tool}")
    
    print("\n" + "="*50)
    print("DEMO 1: BOM Extraction")
    print("="*50)
    
    try:
        # Import and run BOM extractor
        from qet_bom_extractor import QETBOMExtractor
        
        print("Running BOM extraction...")
        extractor = QETBOMExtractor(qet_file)
        success = extractor.run()
        
        if success:
            print("✅ BOM extraction completed successfully!")
            print(f"📄 Generated: {qet_file.replace('.qet', '_BOM.csv')}")
            print(f"📄 Generated: {qet_file.replace('.qet', '_components_detailed.csv')}")
            
            # Show summary
            print(f"\n📊 Summary:")
            print(f"   • Total Physical Components: {len(extractor.elements)}")
            print(f"   • Unique BOM Items: {len(extractor.bom_items)}")
            if extractor.bom_items:
                total_qty = sum(item['quantity'] for item in extractor.bom_items)
                print(f"   • Total Component Count: {total_qty}")
        else:
            print("❌ BOM extraction failed!")
            
    except Exception as e:
        print(f"❌ Error during BOM extraction: {e}")
    
    print("\n" + "="*50)
    print("DEMO 2: Conductor Extraction")
    print("="*50)
    
    try:
        # Import and run conductor extractor
        from qet_conductor_extractor import QETConductorExtractor
        
        print("Running conductor extraction...")
        extractor = QETConductorExtractor(qet_file)
        success = extractor.run()
        
        if success:
            print("✅ Conductor extraction completed successfully!")
            print(f"📄 Generated: {qet_file.replace('.qet', '_conductors.csv')}")
            
            # Show summary
            print(f"\n📊 Summary:")
            print(f"   • Total Elements: {len(extractor.elements_map)}")
            print(f"   • Total Terminals: {len(extractor.terminals_map)}")
            print(f"   • Total Conductors: {len(extractor.conductors)}")
        else:
            print("❌ Conductor extraction failed!")
            
    except Exception as e:
        print(f"❌ Error during conductor extraction: {e}")
    
    print("\n" + "="*50)
    print("DEMO 3: Generated Files")
    print("="*50)
    
    # List generated files
    base_name = qet_file.replace('.qet', '')
    generated_files = [
        f"{base_name}_BOM.csv",
        f"{base_name}_components_detailed.csv", 
        f"{base_name}_conductors.csv"
    ]
    
    for file in generated_files:
        if Path(file).exists():
            size = Path(file).stat().st_size
            print(f"✅ {file} ({size:,} bytes)")
        else:
            print(f"❌ {file} (not found)")
    
    print("\n" + "="*50)
    print("DEMO COMPLETE")
    print("="*50)
    print("You can now:")
    print("1. Open the generated CSV files in Excel or any spreadsheet application")
    print("2. Run the GUI applications to view and analyze the data:")
    print("   • python qet_simple_gui.py")
    print("   • python launch_universal.py")
    print("3. Use the analysis viewers:")
    print(f"   • python view_bom.py {base_name}_BOM.csv")
    print(f"   • python view_conductors.py {base_name}_conductors.csv")
    
    return True


def demo_gui_availability():
    """Check GUI availability"""
    print("\n" + "="*50)
    print("GUI AVAILABILITY CHECK")
    print("="*50)
    
    # Check tkinter (Simple GUI)
    try:
        import tkinter
        print("✅ tkinter GUI: Available (Simple GUI)")
        tkinter_available = True
    except ImportError:
        print("❌ tkinter GUI: Not Available")
        tkinter_available = False
    
    # Check PySide6 (Full GUI)
    try:
        import PySide6
        print("✅ PySide6 GUI: Available (Full Featured GUI)")
        pyside6_available = True
    except ImportError:
        print("❌ PySide6 GUI: Not Available")
        pyside6_available = False
    
    # Check pandas
    try:
        import pandas as pd
        print(f"✅ pandas: Available (v{pd.__version__})")
        pandas_available = True
    except ImportError:
        print("❌ pandas: Not Available (limited analysis features)")
        pandas_available = False
    
    print("\nRecommended Actions:")
    if not pandas_available:
        print("• Install pandas: pip install pandas")
    
    if not pyside6_available and tkinter_available:
        print("• For full GUI features, install PySide6: pip install PySide6")
        print("• Simple GUI is available with tkinter")
    elif not tkinter_available and not pyside6_available:
        print("• Install GUI framework: pip install PySide6")
        print("• Or check tkinter installation")
    
    return tkinter_available or pyside6_available


def main():
    """Main demo function"""
    print("QET Analysis Suite - Complete Demonstration")
    print("="*60)
    print("This demo will show you all the capabilities of the QET Analysis Suite.")
    print()
    
    # Change to script directory
    script_dir = Path(__file__).parent
    if script_dir != Path.cwd():
        print(f"Changing to script directory: {script_dir}")
        os.chdir(script_dir)
    
    # Check dependencies
    print("Checking dependencies...")
    
    required_modules = ['xml.etree.ElementTree', 'csv', 'os', 'sys']
    for module in required_modules:
        try:
            __import__(module)
            print(f"✅ {module}")
        except ImportError:
            print(f"❌ {module} (critical - should be built-in)")
    
    # Run command-line demo
    success = demo_command_line_tools()
    
    if not success:
        print("\n❌ Command-line demo failed. Please check your setup.")
        return
    
    # Check GUI availability
    gui_available = demo_gui_availability()
    
    # Final recommendations
    print("\n" + "="*60)
    print("NEXT STEPS")
    print("="*60)
    
    if gui_available:
        print("🚀 Ready to use! Try these commands:")
        print()
        print("Launch Universal GUI (recommended):")
        print("   python launch_universal.py")
        print()
        print("Launch Simple GUI directly:")
        print("   python qet_simple_gui.py")
        print()
    else:
        print("⚠ GUI not available. You can still use command-line tools:")
        print()
    
    print("Command-line analysis:")
    print("   python qet_bom_extractor.py your_file.qet")
    print("   python qet_conductor_extractor.py your_file.qet")
    print()
    
    print("View analysis results:")
    qet_base = "CCASGEN00000018"
    print(f"   python view_bom.py {qet_base}_BOM.csv")
    print(f"   python view_conductors.py {qet_base}_conductors.csv")
    print()
    
    print("📚 For detailed instructions, see:")
    print("   • README.md - Overview and quick start")
    print("   • USER_GUIDE.md - Comprehensive guide")
    
    print("\n✨ Demo completed successfully!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nDemo cancelled by user.")
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        print("Please check your Python installation and file permissions.")
    
    input("\nPress Enter to exit...")
