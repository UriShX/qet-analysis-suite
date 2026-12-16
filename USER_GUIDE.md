# QET Analysis Suite - Complete User Guide

## Overview

The QET Analysis Suite provides comprehensive tools for analyzing QElectroTech (.qet) files. This suite includes both command-line tools and graphical user interfaces for extracting and analyzing electrical component and wiring information.

## File Structure

```
QET_export/
├── Core Analysis Tools
│   ├── qet_bom_extractor.py       # BOM extraction engine
│   ├── qet_conductor_extractor.py # Conductor extraction engine
│   ├── view_bom.py                # BOM analysis utilities
│   └── view_conductors.py         # Conductor analysis utilities
│
├── GUI Applications
│   ├── qet_gui.py                 # Full-featured PySide6 GUI
│   ├── qet_simple_gui.py          # Simple tkinter GUI
│   └── launch_universal.py        # Universal GUI launcher
│
├── Launchers & Setup
│   ├── launch_gui.py              # Basic launcher
│   ├── launch_qet_gui.bat         # Windows batch launcher
│   └── requirements.txt           # Python dependencies
│
├── Documentation
│   ├── README.md                  # Main documentation
│   └── USER_GUIDE.md              # This file
│
├── Templates (Optional)
│   ├── index.html                 # Web template
│   └── diagram.html               # Diagram template
│
└── Generated Files (Examples)
    ├── CCASGEN00000018_BOM.csv
    ├── CCASGEN00000018_components_detailed.csv
    ├── CCASGEN00000018_conductors.csv
    └── *_analysis.txt
```

## Installation Options

### Option 1: Quick Start (Recommended)
1. Double-click `launch_qet_gui.bat` (Windows) or run:
   ```bash
   python launch_universal.py
   ```
2. The launcher will automatically handle dependencies

### Option 2: Manual Setup
1. Install Python 3.7+ if not already installed
2. Install dependencies:
   ```bash
   pip install pandas numpy
   # Optional for full GUI:
   pip install PySide6
   ```
3. Run the application:
   ```bash
   python qet_simple_gui.py  # Simple GUI
   # or
   python qet_gui.py         # Full GUI (requires PySide6)
   ```

### Option 3: Virtual Environment (Advanced)
1. Create virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # Linux/Mac
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run application

### Option 4: Migration from PySide2
If you have an existing installation with PySide2:
1. Run the migration script:
   ```bash
   python migrate_to_pyside6.py
   ```
2. The script will automatically:
   - Uninstall PySide2
   - Install PySide6 and dependencies
   - Test the installation
   - Create verification scripts

## Features

### QET File Analysis
- Import and parse QET (QElectroTech) project files
- Extract component information (references, values, locations)
- Generate Bill of Materials (BOM) automatically
- Extract conductor/wiring information

### PDF Document Viewing
- Built-in PDF viewer with PySide6's native support
- Zoom in/out capabilities
- Page navigation
- Print functionality

### CSV Data Management
- View generated BOM and conductor lists
- Advanced filtering and sorting options
- Export capabilities
- Data validation and statistics

### Multiple GUI Options
- **PySide6 GUI** (`qet_gui.py`): Full-featured modern interface with PDF support
- **Tkinter GUI** (`qet_simple_gui.py`): Lightweight fallback option
- **Universal Launcher** (`launch_universal.py`): Automatically detects best available GUI

### Data Export Formats
- CSV files for BOM and conductor lists
- Excel format support (.xlsx)
- Detailed component analysis reports
- SQLite database integration

## GUI Applications

### Simple GUI (qet_simple_gui.py)
- **Framework**: tkinter (built-in with Python)
- **Advantages**: No external dependencies, maximum compatibility
- **Features**: All core analysis features, basic interface
- **Best for**: Quick analysis, systems with limited dependencies

### Full Featured GUI (qet_gui.py)
- **Framework**: PySide6/Qt
- **Advantages**: Professional interface, PDF viewing, advanced features
- **Features**: PDF viewer, advanced data visualization, modern UI
- **Best for**: Professional use, comprehensive analysis

## Command Line Tools

### BOM Extractor
```bash
python qet_bom_extractor.py input.qet [output_bom.csv] [detailed.csv]
```

**Output Files:**
- `*_BOM.csv`: Grouped bill of materials
- `*_components_detailed.csv`: Individual component list

### Conductor Extractor
```bash
python qet_conductor_extractor.py input.qet [output_conductors.csv]
```

**Output Files:**
- `*_conductors.csv`: Complete conductor/wire list

### Analysis Viewers
```bash
python view_bom.py bom_file.csv
python view_conductors.py conductors_file.csv
```

## Usage Workflows

### Workflow 1: Quick Analysis
1. Launch GUI: `python launch_universal.py`
2. Load QET file using "Browse QET File"
3. Click "Analyze All" for complete analysis
4. View results and generated CSV files

### Workflow 2: Detailed Component Analysis
1. Extract BOM: `python qet_bom_extractor.py project.qet`
2. View detailed analysis: `python view_bom.py project_BOM.csv`
3. Open CSV in spreadsheet software for further analysis

### Workflow 3: Wiring Analysis
1. Extract conductors: `python qet_conductor_extractor.py project.qet`
2. View conductor analysis: `python view_conductors.py project_conductors.csv`
3. Generate connection reports

### Workflow 4: Comprehensive Project Analysis
1. Use GUI for initial analysis
2. Export filtered data from CSV viewer
3. Generate custom reports
4. Integrate with external tools

## File Formats

### Input Files
- **.qet**: QElectroTech project files (XML-based)
- **.pdf**: Documentation files (GUI only)
- **.csv**: Previously generated analysis files

### Output Files

#### BOM CSV Structure
| Column | Description |
|--------|-------------|
| Item Number | Sequential item numbering |
| Reference Designators | Component labels (R1, C2, etc.) |
| Quantity | Number of identical components |
| Description | Component description |
| Manufacturer | Component manufacturer |
| Manufacturer Part Number | Official part number |
| Function | Component function/type |
| Formula | QET element formula |
| Unity | Unit specification |
| Supplier | Supplier information |
| Element Type | QET element type |
| Folios | Diagram pages |
| Position | X,Y coordinates |

#### Conductor CSV Structure
| Column | Description |
|--------|-------------|
| Text | Conductor number/name |
| Function | Conductor function |
| Voltage/Protocol | Electrical specifications |
| Conductor Color | Wire color |
| Conductor Section | Wire cross-section |
| Starting Element | Source component |
| Ending Element | Destination component |
| Terminal Information | Connection points |
| Folio Information | Diagram location |

## Advanced Features

### Data Filtering
- **GUI**: Use search boxes to filter data in real-time
- **Command Line**: Use grep or spreadsheet tools

### Custom Reports
- Modify analysis scripts to generate custom reports
- Use pandas for advanced data manipulation
- Export filtered data for external processing

### Batch Processing
```bash
# Process multiple files
for file in *.qet; do
    python qet_bom_extractor.py "$file"
    python qet_conductor_extractor.py "$file"
done
```

### Integration with External Tools
- **Excel/LibreOffice**: Open CSV files directly
- **Database**: Import CSV files into databases
- **CAD Tools**: Use coordinate information for placement
- **ERP Systems**: Import BOM data for procurement

## Troubleshooting

### Common Issues

#### "No module named 'PySide6'"
- **Solution**: Use simple GUI or install PySide6:
  ```bash
  pip install PySide6
  ```

#### "No module named 'pandas'"
- **Solution**: Install pandas:
  ```bash
  pip install pandas
  ```

#### QET File Parsing Errors
- **Cause**: Corrupted or unsupported QET file format
- **Solution**: 
  - Verify file is valid QElectroTech project
  - Try opening in QElectroTech first
  - Check file permissions

#### CSV Loading Issues
- **Cause**: Encoding or format problems
- **Solution**:
  - Ensure UTF-8 encoding
  - Check for special characters
  - Verify CSV format

#### Performance Issues
- **Large Files**: Use command-line tools for better performance
- **Memory**: Close unused applications, use 64-bit Python
- **Filtering**: Apply filters to reduce data size

### Error Messages

#### "Error parsing QET file"
- File may be corrupted or not a valid QET file
- Check file size and try opening in QElectroTech

#### "No physical components found"
- QET file may contain only wiring/connections
- Check if elements have proper labels and information

#### "Export failed"
- Check file permissions in output directory
- Ensure output path exists and is writable

## Performance Optimization

### For Large Projects
1. **Use Command Line**: Faster than GUI for batch processing
2. **Filter Early**: Apply filters before analysis
3. **Memory Management**: Close other applications
4. **Storage**: Use SSD for better I/O performance

### Batch Processing Tips
1. **Script Automation**: Create batch scripts for repetitive tasks
2. **Error Handling**: Include error checking in batch scripts
3. **Logging**: Add logging for tracking progress
4. **Parallel Processing**: Process multiple files simultaneously

## Customization

### Modifying Analysis Logic
1. **BOM Grouping**: Edit `generate_bom()` method
2. **Component Filtering**: Modify `is_physical_component()`
3. **Output Format**: Customize CSV headers and content
4. **Analysis Reports**: Extend viewer scripts

### Adding New Features
1. **GUI Extensions**: Add new tabs or dialogs
2. **Export Formats**: Support additional output formats
3. **Data Sources**: Support other CAD file formats
4. **Integration**: Add API endpoints or database connections

### Creating Custom Reports
```python
# Example: Custom BOM analysis
import pandas as pd

def custom_bom_analysis(csv_file):
    df = pd.read_csv(csv_file)
    
    # Group by manufacturer
    mfr_summary = df.groupby('Manufacturer').agg({
        'Quantity': 'sum',
        'Reference Designators': 'count'
    })
    
    # Save custom report
    mfr_summary.to_csv('manufacturer_summary.csv')
```

## API Reference

### QETBOMExtractor Class
```python
extractor = QETBOMExtractor(qet_file_path)
success = extractor.run(output_csv, detailed_csv)

# Properties
extractor.elements      # List of extracted elements
extractor.bom_items     # List of BOM items
```

### QETConductorExtractor Class
```python
extractor = QETConductorExtractor(qet_file_path)
success = extractor.run(output_csv)

# Properties
extractor.conductors    # List of conductors
extractor.elements_map  # Element UUID mapping
extractor.terminals_map # Terminal UUID mapping
```

## Best Practices

### File Organization
1. **Project Structure**: Keep QET files and outputs organized
2. **Naming Convention**: Use consistent file naming
3. **Version Control**: Track changes to analysis scripts
4. **Backup**: Regularly backup project files

### Analysis Workflow
1. **Validation**: Always validate QET files first
2. **Documentation**: Document custom analysis procedures
3. **Review**: Review generated reports for accuracy
4. **Archive**: Keep copies of final reports

### Data Management
1. **Format Standards**: Maintain consistent CSV formats
2. **Data Quality**: Check for missing or incorrect data
3. **Integration**: Plan for data integration with other systems
4. **Updates**: Keep analysis tools updated

## Support and Maintenance

### Regular Updates
1. **Python Dependencies**: Keep pandas and other libraries updated
2. **QET Compatibility**: Test with new QElectroTech versions
3. **Bug Fixes**: Report and fix issues promptly

### Community Support
1. **Documentation**: Contribute to documentation
2. **Bug Reports**: Report issues with detailed information
3. **Feature Requests**: Suggest improvements
4. **Code Contributions**: Submit improvements and fixes

### Backup and Recovery
1. **Script Backup**: Keep copies of customized scripts
2. **Data Backup**: Regular backup of project data
3. **Configuration**: Document custom configurations
4. **Recovery Plan**: Have procedures for data recovery

---

## Quick Reference

### Essential Commands
```bash
# Launch GUI
python launch_universal.py

# Quick BOM extraction
python qet_bom_extractor.py project.qet

# Quick conductor extraction
python qet_conductor_extractor.py project.qet

# View BOM analysis
python view_bom.py project_BOM.csv

# View conductor analysis
python view_conductors.py project_conductors.csv
```

### File Extensions
- `.qet` - QElectroTech project files
- `.csv` - Analysis output files
- `.txt` - Analysis reports
- `.py` - Python scripts
- `.bat` - Windows batch files

### Key Directories
- Input: QET project files
- Output: Same directory as input (by default)
- Scripts: Analysis and GUI tools
- Templates: HTML templates (optional)

This comprehensive guide should help you effectively use the QET Analysis Suite for your electrical engineering projects.
