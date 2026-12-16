#!/usr/bin/env python3
"""
QET GUI Application

A comprehensive PySide2 GUI application for handling QET files:
- PDF viewing
- QET file import and analysis
- BOM generation and viewing
- Conductor list generation and viewing
- CSV file viewing and analysis
"""

import sys
import os
import csv
import traceback
from pathlib import Path
from typing import Optional, Dict, List

# PySide6 imports
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QTabWidget, QTextEdit, QTableWidget, QTableWidgetItem, QPushButton,
    QFileDialog, QLabel, QProgressBar, QSplitter, QGroupBox, QGridLayout,
    QMessageBox, QStatusBar, QMenuBar, QToolBar, QComboBox,
    QLineEdit, QSpinBox, QCheckBox, QFrame, QScrollArea, QTreeWidget,
    QTreeWidgetItem, QHeaderView, QAbstractItemView
)
from PySide6.QtCore import Qt, QThread, QObject, Signal, QTimer, QSize
from PySide6.QtGui import QIcon, QFont, QPixmap, QPainter, QTextDocument, QColor, QAction

# PDF viewing (using built-in Qt PDF support or fallback)
try:
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtPdfWidgets import QPdfView
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

# Import our existing extractors
from qet_bom_extractor import QETBOMExtractor
from qet_conductor_extractor import QETConductorExtractor
from view_bom import view_bom
from view_conductors import main as view_conductors_main
import pandas as pd


class WorkerThread(QThread):
    """Worker thread for long-running operations"""
    progress = Signal(int)
    status = Signal(str)
    finished = Signal(bool, str)  # success, message
    
    def __init__(self, operation, *args, **kwargs):
        super().__init__()
        self.operation = operation
        self.args = args
        self.kwargs = kwargs
    
    def run(self):
        try:
            result = self.operation(*self.args, **self.kwargs)
            self.finished.emit(True, "Operation completed successfully")
        except Exception as e:
            error_msg = f"Error: {str(e)}\n{traceback.format_exc()}"
            self.finished.emit(False, error_msg)


class PDFViewer(QWidget):
    """PDF Viewer widget"""
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.current_pdf = None
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # Controls
        controls = QHBoxLayout()
        self.load_button = QPushButton("Load PDF")
        self.load_button.clicked.connect(self.load_pdf)
        
        self.page_label = QLabel("Page: 0/0")
        self.prev_button = QPushButton("Previous")
        self.next_button = QPushButton("Next")
        self.zoom_combo = QComboBox()
        self.zoom_combo.addItems(["25%", "50%", "75%", "100%", "125%", "150%", "200%"])
        self.zoom_combo.setCurrentText("100%")
        
        controls.addWidget(self.load_button)
        controls.addWidget(self.page_label)
        controls.addWidget(self.prev_button)
        controls.addWidget(self.next_button)
        controls.addWidget(QLabel("Zoom:"))
        controls.addWidget(self.zoom_combo)
        controls.addStretch()
        
        layout.addLayout(controls)
        
        # PDF Display area
        if PDF_SUPPORT:
            self.pdf_view = QPdfView()
            layout.addWidget(self.pdf_view)
        else:
            self.pdf_label = QLabel("PDF support not available\nInstall: pip install PySide2[PDF]")
            self.pdf_label.setAlignment(Qt.AlignCenter)
            self.pdf_label.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc;")
            layout.addWidget(self.pdf_label)
        
        self.setLayout(layout)
        
    def load_pdf(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open PDF File", "", "PDF Files (*.pdf)"
        )
        if file_path:
            self.open_pdf(file_path)
    
    def open_pdf(self, file_path: str):
        if PDF_SUPPORT:
            try:
                self.current_pdf = QPdfDocument()
                self.current_pdf.load(file_path)
                self.pdf_view.setDocument(self.current_pdf)
                self.page_label.setText(f"Page: 1/{self.current_pdf.pageCount()}")
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to load PDF:\n{str(e)}")
        else:
            QMessageBox.information(self, "Info", f"PDF viewing not supported.\nFile: {file_path}")


class QETAnalyzer(QWidget):
    """QET File Analysis widget"""
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.current_qet_file = None
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # File controls
        file_group = QGroupBox("QET File")
        file_layout = QHBoxLayout()
        
        self.file_label = QLabel("No file selected")
        self.load_button = QPushButton("Load QET File")
        self.load_button.clicked.connect(self.load_qet_file)
        
        file_layout.addWidget(self.file_label)
        file_layout.addWidget(self.load_button)
        file_group.setLayout(file_layout)
        
        # Analysis controls
        analysis_group = QGroupBox("Analysis")
        analysis_layout = QGridLayout()
        
        self.generate_bom_button = QPushButton("Generate BOM")
        self.generate_bom_button.clicked.connect(self.generate_bom)
        self.generate_bom_button.setEnabled(False)
        
        self.generate_conductors_button = QPushButton("Generate Conductor List")
        self.generate_conductors_button.clicked.connect(self.generate_conductors)
        self.generate_conductors_button.setEnabled(False)
        
        self.analyze_all_button = QPushButton("Analyze All")
        self.analyze_all_button.clicked.connect(self.analyze_all)
        self.analyze_all_button.setEnabled(False)
        
        analysis_layout.addWidget(self.generate_bom_button, 0, 0)
        analysis_layout.addWidget(self.generate_conductors_button, 0, 1)
        analysis_layout.addWidget(self.analyze_all_button, 1, 0, 1, 2)
        analysis_group.setLayout(analysis_layout)
        
        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_label = QLabel("")
        
        # Results
        results_group = QGroupBox("Analysis Results")
        results_layout = QVBoxLayout()
        
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setFont(QFont("Consolas", 9))
        
        results_layout.addWidget(self.results_text)
        results_group.setLayout(results_layout)
        
        # Add all to main layout
        layout.addWidget(file_group)
        layout.addWidget(analysis_group)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.status_label)
        layout.addWidget(results_group)
        
        self.setLayout(layout)
    
    def load_qet_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open QET File", "", "QET Files (*.qet)"
        )
        if file_path:
            self.current_qet_file = file_path
            self.file_label.setText(os.path.basename(file_path))
            self.generate_bom_button.setEnabled(True)
            self.generate_conductors_button.setEnabled(True)
            self.analyze_all_button.setEnabled(True)
            
            # Show basic file info
            try:
                file_size = os.path.getsize(file_path)
                self.results_text.setText(f"QET File Loaded: {file_path}\nFile Size: {file_size:,} bytes")
            except Exception as e:
                self.results_text.setText(f"Error reading file info: {str(e)}")
    
    def generate_bom(self):
        if not self.current_qet_file:
            return
            
        self.start_operation("Generating BOM...", self._generate_bom_worker)
    
    def generate_conductors(self):
        if not self.current_qet_file:
            return
            
        self.start_operation("Generating Conductor List...", self._generate_conductors_worker)
    
    def analyze_all(self):
        if not self.current_qet_file:
            return
            
        self.start_operation("Analyzing All...", self._analyze_all_worker)
    
    def start_operation(self, status_text: str, worker_func):
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate
        self.status_label.setText(status_text)
        self.results_text.clear()
        
        # Disable buttons during operation
        self.generate_bom_button.setEnabled(False)
        self.generate_conductors_button.setEnabled(False)
        self.analyze_all_button.setEnabled(False)
        
        # Start worker thread
        self.worker = WorkerThread(worker_func)
        self.worker.finished.connect(self.operation_finished)
        self.worker.start()
    
    def operation_finished(self, success: bool, message: str):
        self.progress_bar.setVisible(False)
        self.status_label.setText("Ready" if success else "Error")
        
        # Re-enable buttons
        self.generate_bom_button.setEnabled(True)
        self.generate_conductors_button.setEnabled(True)
        self.analyze_all_button.setEnabled(True)
        
        if success:
            self.results_text.setTextColor(QColor("green"))
        else:
            self.results_text.setTextColor(QColor("red"))
            
        self.results_text.append(message)
        
        # Reset text color for future messages
        self.results_text.setTextColor(QColor("black"))
    
    def _generate_bom_worker(self):
        """Worker function for BOM generation"""
        extractor = QETBOMExtractor(self.current_qet_file)
        success = extractor.run()
        
        if success:
            # Get output files
            base_name = os.path.splitext(os.path.basename(self.current_qet_file))[0]
            bom_file = os.path.join(os.path.dirname(self.current_qet_file), f"{base_name}_BOM.csv")
            detailed_file = os.path.join(os.path.dirname(self.current_qet_file), f"{base_name}_components_detailed.csv")
            
            result = f"BOM Generation Completed Successfully!\n\n"
            result += f"Generated Files:\n"
            result += f"- {bom_file}\n"
            result += f"- {detailed_file}\n\n"
            result += f"Summary:\n"
            result += f"- Total Physical Components: {len(extractor.elements)}\n"
            result += f"- Unique BOM Items: {len(extractor.bom_items)}\n"
            
            if extractor.bom_items:
                total_qty = sum(item['quantity'] for item in extractor.bom_items)
                result += f"- Total Component Count: {total_qty}\n"
            
            return result
        else:
            raise Exception("BOM extraction failed")
    
    def _generate_conductors_worker(self):
        """Worker function for conductor generation"""
        extractor = QETConductorExtractor(self.current_qet_file)
        success = extractor.run()
        
        if success:
            base_name = os.path.splitext(os.path.basename(self.current_qet_file))[0]
            conductors_file = os.path.join(os.path.dirname(self.current_qet_file), f"{base_name}_conductors.csv")
            
            result = f"Conductor List Generation Completed Successfully!\n\n"
            result += f"Generated Files:\n"
            result += f"- {conductors_file}\n\n"
            result += f"Summary:\n"
            result += f"- Total Elements: {len(extractor.elements_map)}\n"
            result += f"- Total Terminals: {len(extractor.terminals_map)}\n"
            result += f"- Total Conductors: {len(extractor.conductors)}\n"
            
            return result
        else:
            raise Exception("Conductor extraction failed")
    
    def _analyze_all_worker(self):
        """Worker function for complete analysis"""
        results = []
        
        # Generate BOM
        try:
            bom_result = self._generate_bom_worker()
            results.append("=== BOM ANALYSIS ===")
            results.append(bom_result)
        except Exception as e:
            results.append(f"BOM Analysis Failed: {str(e)}")
        
        # Generate Conductors
        try:
            conductor_result = self._generate_conductors_worker()
            results.append("\n=== CONDUCTOR ANALYSIS ===")
            results.append(conductor_result)
        except Exception as e:
            results.append(f"Conductor Analysis Failed: {str(e)}")
        
        return "\n".join(results)


class CSVViewer(QWidget):
    """CSV File Viewer widget"""
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.current_df = None
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # File controls
        file_group = QGroupBox("CSV File")
        file_layout = QHBoxLayout()
        
        self.file_label = QLabel("No file selected")
        self.load_button = QPushButton("Load CSV File")
        self.load_button.clicked.connect(self.load_csv_file)
        
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_data)
        self.refresh_button.setEnabled(False)
        
        file_layout.addWidget(self.file_label)
        file_layout.addWidget(self.load_button)
        file_layout.addWidget(self.refresh_button)
        
        file_group.setLayout(file_layout)
        
        # Analysis controls
        analysis_group = QGroupBox("Analysis")
        analysis_layout = QHBoxLayout()
        
        self.analyze_button = QPushButton("Generate Analysis Report")
        self.analyze_button.clicked.connect(self.generate_analysis)
        self.analyze_button.setEnabled(False)
        
        self.export_button = QPushButton("Export Filtered Data")
        self.export_button.clicked.connect(self.export_filtered)
        self.export_button.setEnabled(False)
        
        analysis_layout.addWidget(self.analyze_button)
        analysis_layout.addWidget(self.export_button)
        analysis_layout.addStretch()
        
        analysis_group.setLayout(analysis_layout)
        
        # Filter controls
        filter_group = QGroupBox("Filters")
        filter_layout = QGridLayout()
        
        self.search_label = QLabel("Search:")
        self.search_input = QLineEdit()
        self.search_input.textChanged.connect(self.apply_filters)
        
        self.column_label = QLabel("Column:")
        self.column_combo = QComboBox()
        self.column_combo.currentTextChanged.connect(self.apply_filters)
        
        filter_layout.addWidget(self.search_label, 0, 0)
        filter_layout.addWidget(self.search_input, 0, 1, 1, 2)
        filter_layout.addWidget(self.column_label, 1, 0)
        filter_layout.addWidget(self.column_combo, 1, 1)
        
        filter_group.setLayout(filter_layout)
        
        # Data table
        self.table = QTableWidget()
        self.table.setSortingEnabled(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        
        # Info panel
        info_group = QGroupBox("Information")
        info_layout = QVBoxLayout()
        
        self.info_text = QTextEdit()
        self.info_text.setReadOnly(True)
        self.info_text.setMaximumHeight(150)
        self.info_text.setFont(QFont("Consolas", 9))
        
        info_layout.addWidget(self.info_text)
        info_group.setLayout(info_layout)
        
        # Splitter for table and info
        splitter = QSplitter(Qt.Vertical)
        
        # Top part: controls and table
        top_widget = QWidget()
        top_layout = QVBoxLayout()
        top_layout.addWidget(file_group)
        top_layout.addWidget(analysis_group)
        top_layout.addWidget(filter_group)
        top_layout.addWidget(self.table)
        top_widget.setLayout(top_layout)
        
        splitter.addWidget(top_widget)
        splitter.addWidget(info_group)
        
        # Set splitter ratios
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        
        layout.addWidget(splitter)
        self.setLayout(layout)
    
    def load_csv_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open CSV File", "", "CSV Files (*.csv)"
        )
        if file_path:
            self.load_csv_data(file_path)
    
    def load_csv_data(self, file_path: str):
        try:
            # Load CSV with pandas
            self.current_df = pd.read_csv(file_path)
            self.current_file_path = file_path
            
            # Update UI
            self.file_label.setText(os.path.basename(file_path))
            self.refresh_button.setEnabled(True)
            self.analyze_button.setEnabled(True)
            self.export_button.setEnabled(True)
            
            # Populate column combo
            self.column_combo.clear()
            self.column_combo.addItem("All Columns")
            self.column_combo.addItems(self.current_df.columns.tolist())
            
            # Load data into table
            self.load_dataframe_to_table(self.current_df)
            
            # Show info
            self.update_info_panel()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load CSV file:\n{str(e)}")
    
    def load_dataframe_to_table(self, df):
        """Load pandas DataFrame into QTableWidget"""
        self.table.setRowCount(len(df))
        self.table.setColumnCount(len(df.columns))
        self.table.setHorizontalHeaderLabels(df.columns.tolist())
        
        # Populate data
        for row in range(len(df)):
            for col in range(len(df.columns)):
                value = df.iloc[row, col]
                # Handle NaN values
                if pd.isna(value):
                    value = ""
                else:
                    value = str(value)
                
                item = QTableWidgetItem(value)
                self.table.setItem(row, col, item)
        
        # Resize columns to content
        self.table.resizeColumnsToContents()
        
        # Set minimum column width
        header = self.table.horizontalHeader()
        for i in range(self.table.columnCount()):
            header.setMinimumSectionSize(100)
    
    def apply_filters(self):
        """Apply search and column filters"""
        if self.current_df is None:
            return
        
        search_text = self.search_input.text().lower()
        selected_column = self.column_combo.currentText()
        
        if not search_text:
            # No filter, show all data
            filtered_df = self.current_df
        else:
            if selected_column == "All Columns":
                # Search in all columns
                mask = self.current_df.astype(str).apply(
                    lambda x: x.str.lower().str.contains(search_text, na=False)
                ).any(axis=1)
            else:
                # Search in specific column
                if selected_column in self.current_df.columns:
                    mask = self.current_df[selected_column].astype(str).str.lower().str.contains(search_text, na=False)
                else:
                    mask = pd.Series([True] * len(self.current_df))
            
            filtered_df = self.current_df[mask]
        
        # Update table with filtered data
        self.load_dataframe_to_table(filtered_df)
        
        # Update info
        self.update_info_panel(filtered_df)
    
    def update_info_panel(self, df=None):
        """Update the information panel"""
        if df is None:
            df = self.current_df
        
        if df is None:
            return
        
        info_text = f"Dataset Information:\n"
        info_text += f"- Total Rows: {len(df):,}\n"
        info_text += f"- Total Columns: {len(df.columns)}\n"
        
        if len(df) > 0:
            info_text += f"\nColumn Summary:\n"
            for col in df.columns:
                non_null_count = df[col].notna().sum()
                null_count = df[col].isna().sum()
                info_text += f"- {col}: {non_null_count:,} values, {null_count} null\n"
        
        self.info_text.setText(info_text)
    
    def refresh_data(self):
        """Refresh the CSV data from file"""
        if hasattr(self, 'current_file_path'):
            self.load_csv_data(self.current_file_path)
    
    def generate_analysis(self):
        """Generate detailed analysis report"""
        if self.current_df is None:
            return
        
        try:
            # Detect file type based on columns and generate appropriate analysis
            columns = self.current_df.columns.tolist()
            
            if 'Reference Designators' in columns and 'Quantity' in columns:
                # BOM file
                self.generate_bom_analysis()
            elif 'Text' in columns and 'Function' in columns and 'Conductor Color' in columns:
                # Conductor file
                self.generate_conductor_analysis()
            else:
                # Generic CSV analysis
                self.generate_generic_analysis()
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate analysis:\n{str(e)}")
    
    def generate_bom_analysis(self):
        """Generate BOM-specific analysis"""
        base_name = os.path.splitext(self.current_file_path)[0]
        analysis_file = f"{base_name}_gui_analysis.txt"
        
        with open(analysis_file, 'w', encoding='utf-8') as f:
            f.write("BOM ANALYSIS REPORT (Generated by QET GUI)\n")
            f.write("="*80 + "\n")
            f.write(f"Source File: {self.current_file_path}\n")
            f.write(f"Total BOM Items: {len(self.current_df)}\n")
            
            if 'Quantity' in self.current_df.columns:
                total_qty = self.current_df['Quantity'].sum()
                f.write(f"Total Component Count: {total_qty}\n\n")
            
            # Manufacturer summary
            if 'Manufacturer' in self.current_df.columns:
                f.write("SUMMARY BY MANUFACTURER\n")
                f.write("="*80 + "\n")
                mfr_summary = self.current_df.groupby('Manufacturer').agg({
                    'Quantity': 'sum',
                    'Reference Designators': 'count'
                }).rename(columns={'Reference Designators': 'Unique Parts'})
                f.write(mfr_summary.to_string())
                f.write("\n\n")
            
            # Function summary
            if 'Function' in self.current_df.columns:
                f.write("SUMMARY BY FUNCTION\n")
                f.write("="*80 + "\n")
                func_summary = self.current_df.groupby('Function').agg({
                    'Quantity': 'sum',
                    'Reference Designators': 'count'
                }).rename(columns={'Reference Designators': 'Unique Parts'})
                f.write(func_summary.to_string())
                f.write("\n\n")
        
        QMessageBox.information(self, "Success", f"Analysis report saved to:\n{analysis_file}")
    
    def generate_conductor_analysis(self):
        """Generate Conductor-specific analysis"""
        base_name = os.path.splitext(self.current_file_path)[0]
        analysis_file = f"{base_name}_gui_analysis.txt"
        
        with open(analysis_file, 'w', encoding='utf-8') as f:
            f.write("CONDUCTOR ANALYSIS REPORT (Generated by QET GUI)\n")
            f.write("="*80 + "\n")
            f.write(f"Source File: {self.current_file_path}\n")
            f.write(f"Total Conductors: {len(self.current_df)}\n\n")
            
            # Function summary
            if 'Function' in self.current_df.columns:
                f.write("CONDUCTORS BY FUNCTION\n")
                f.write("-"*40 + "\n")
                func_counts = self.current_df['Function'].fillna('No Function').value_counts()
                for func, count in func_counts.items():
                    f.write(f"{func}: {count}\n")
                f.write("\n")
            
            # Voltage summary
            if 'Voltage/Protocol' in self.current_df.columns:
                f.write("CONDUCTORS BY VOLTAGE/PROTOCOL\n")
                f.write("-"*40 + "\n")
                voltage_counts = self.current_df['Voltage/Protocol'].fillna('No Voltage').value_counts()
                for volt, count in voltage_counts.items():
                    f.write(f"{volt}: {count}\n")
                f.write("\n")
            
            # Color summary
            if 'Conductor Color' in self.current_df.columns:
                f.write("CONDUCTORS BY COLOR\n")
                f.write("-"*40 + "\n")
                color_counts = self.current_df['Conductor Color'].fillna('No Color').value_counts()
                for color, count in color_counts.items():
                    f.write(f"{color}: {count}\n")
                f.write("\n")
        
        QMessageBox.information(self, "Success", f"Analysis report saved to:\n{analysis_file}")
    
    def generate_generic_analysis(self):
        """Generate generic CSV analysis"""
        base_name = os.path.splitext(self.current_file_path)[0]
        analysis_file = f"{base_name}_gui_analysis.txt"
        
        with open(analysis_file, 'w', encoding='utf-8') as f:
            f.write("CSV ANALYSIS REPORT (Generated by QET GUI)\n")
            f.write("="*80 + "\n")
            f.write(f"Source File: {self.current_file_path}\n")
            f.write(f"Total Rows: {len(self.current_df)}\n")
            f.write(f"Total Columns: {len(self.current_df.columns)}\n\n")
            
            f.write("COLUMN INFORMATION\n")
            f.write("-"*40 + "\n")
            for col in self.current_df.columns:
                non_null = self.current_df[col].notna().sum()
                null_count = self.current_df[col].isna().sum()
                f.write(f"{col}: {non_null} values, {null_count} null\n")
            
            f.write("\n")
            f.write("BASIC STATISTICS\n")
            f.write("-"*40 + "\n")
            f.write(self.current_df.describe(include='all').to_string())
        
        QMessageBox.information(self, "Success", f"Analysis report saved to:\n{analysis_file}")
    
    def export_filtered(self):
        """Export currently filtered data"""
        if self.current_df is None:
            return
        
        # Create filtered dataframe based on current table content
        visible_data = []
        for row in range(self.table.rowCount()):
            row_data = []
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                row_data.append(item.text() if item else "")
            visible_data.append(row_data)
        
        if not visible_data:
            QMessageBox.warning(self, "Warning", "No data to export")
            return
        
        # Get export file path
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Filtered Data", "", "CSV Files (*.csv)"
        )
        
        if file_path:
            try:
                # Create DataFrame from visible data
                columns = [self.table.horizontalHeaderItem(i).text() for i in range(self.table.columnCount())]
                export_df = pd.DataFrame(visible_data, columns=columns)
                
                # Save to CSV
                export_df.to_csv(file_path, index=False)
                QMessageBox.information(self, "Success", f"Data exported to:\n{file_path}")
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export data:\n{str(e)}")


class QETGUIApplication(QMainWindow):
    """Main QET GUI Application"""
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.setup_menu_bar()
        self.setup_tool_bar()
        self.setup_status_bar()
        
    def setup_ui(self):
        self.setWindowTitle("QET Analysis Suite")
        self.setGeometry(100, 100, 1400, 900)
        
        # Create central widget with tabs
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout()
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        
        # PDF Viewer tab
        self.pdf_viewer = PDFViewer()
        self.tab_widget.addTab(self.pdf_viewer, "PDF Viewer")
        
        # QET Analyzer tab
        self.qet_analyzer = QETAnalyzer()
        self.tab_widget.addTab(self.qet_analyzer, "QET Analysis")
        
        # CSV Viewer tab
        self.csv_viewer = CSVViewer()
        self.tab_widget.addTab(self.csv_viewer, "CSV Viewer")
        
        layout.addWidget(self.tab_widget)
        central_widget.setLayout(layout)
        
        # Set application icon (if available)
        try:
            self.setWindowIcon(QIcon("qet_icon.png"))
        except:
            pass
    
    def setup_menu_bar(self):
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        open_pdf_action = QAction("Open PDF", self)
        open_pdf_action.triggered.connect(self.pdf_viewer.load_pdf)
        file_menu.addAction(open_pdf_action)
        
        open_qet_action = QAction("Open QET File", self)
        open_qet_action.triggered.connect(self.qet_analyzer.load_qet_file)
        file_menu.addAction(open_qet_action)
        
        open_csv_action = QAction("Open CSV File", self)
        open_csv_action.triggered.connect(self.csv_viewer.load_csv_file)
        file_menu.addAction(open_csv_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Tools menu
        tools_menu = menubar.addMenu("Tools")
        
        generate_bom_action = QAction("Generate BOM", self)
        generate_bom_action.triggered.connect(self.qet_analyzer.generate_bom)
        tools_menu.addAction(generate_bom_action)
        
        generate_conductors_action = QAction("Generate Conductor List", self)
        generate_conductors_action.triggered.connect(self.qet_analyzer.generate_conductors)
        tools_menu.addAction(generate_conductors_action)
        
        # View menu
        view_menu = menubar.addMenu("View")
        
        pdf_tab_action = QAction("PDF Viewer", self)
        pdf_tab_action.triggered.connect(lambda: self.tab_widget.setCurrentIndex(0))
        view_menu.addAction(pdf_tab_action)
        
        qet_tab_action = QAction("QET Analysis", self)
        qet_tab_action.triggered.connect(lambda: self.tab_widget.setCurrentIndex(1))
        view_menu.addAction(qet_tab_action)
        
        csv_tab_action = QAction("CSV Viewer", self)
        csv_tab_action.triggered.connect(lambda: self.tab_widget.setCurrentIndex(2))
        view_menu.addAction(csv_tab_action)
        
        # Help menu
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def setup_tool_bar(self):
        toolbar = self.addToolBar("Main")
        toolbar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        
        # Quick access buttons
        open_pdf_btn = toolbar.addAction("📄 Open PDF")
        open_pdf_btn.triggered.connect(self.pdf_viewer.load_pdf)
        
        open_qet_btn = toolbar.addAction("⚡ Open QET")
        open_qet_btn.triggered.connect(self.qet_analyzer.load_qet_file)
        
        open_csv_btn = toolbar.addAction("📊 Open CSV")
        open_csv_btn.triggered.connect(self.csv_viewer.load_csv_file)
        
        toolbar.addSeparator()
        
        analyze_all_btn = toolbar.addAction("🔍 Analyze All")
        analyze_all_btn.triggered.connect(self.qet_analyzer.analyze_all)
    
    def setup_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
        
        # Add permanent widgets to status bar
        self.tab_info_label = QLabel("")
        self.status_bar.addPermanentWidget(self.tab_info_label)
        
        # Connect tab change to update status
        self.tab_widget.currentChanged.connect(self.update_status_bar)
    
    def update_status_bar(self, index):
        tab_names = ["PDF Viewer", "QET Analysis", "CSV Viewer"]
        if 0 <= index < len(tab_names):
            self.tab_info_label.setText(f"Current Tab: {tab_names[index]}")
    
    def show_about(self):
        about_text = """
        <h2>QET Analysis Suite</h2>
        <p>A comprehensive GUI application for analyzing QElectroTech (.qet) files.</p>
        
        <h3>Features:</h3>
        <ul>
            <li>PDF document viewing</li>
            <li>QET file import and analysis</li>
            <li>Bill of Materials (BOM) generation</li>
            <li>Conductor list generation</li>
            <li>CSV file viewing and analysis</li>
            <li>Data filtering and export</li>
        </ul>
        
        <p><b>Version:</b> 1.0</p>
        <p><b>Author:</b> QET Analysis Team</p>
        """
        
        QMessageBox.about(self, "About QET Analysis Suite", about_text)
    
    def closeEvent(self, event):
        """Handle application close event"""
        reply = QMessageBox.question(
            self, "Exit", "Are you sure you want to exit?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()


def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("QET Analysis Suite")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("QET Analysis Team")
    
    # Set application style
    app.setStyle("Fusion")
    
    # Create and show main window
    window = QETGUIApplication()
    window.show()
    
    # Start event loop
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
