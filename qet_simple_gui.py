#!/usr/bin/env python3
"""
QET Simple GUI Application

A simple tkinter-based GUI application for handling QET files:
- QET file import and analysis
- BOM generation and viewing
- Conductor list generation and viewing
- CSV file viewing and analysis

This version uses tkinter instead of PySide2 for better compatibility.
"""

import sys
import os
import csv
import traceback
import subprocess
import webbrowser
from pathlib import Path
from typing import Optional, Dict, List
import threading

# Tkinter imports (built-in with Python)
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from tkinter.messagebox import askyesno, showinfo, showerror, showwarning

# Import our existing extractors
try:
    from qet_bom_extractor import QETBOMExtractor
    from qet_conductor_extractor import QETConductorExtractor
    import pandas as pd
    ANALYSIS_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Analysis modules not available: {e}")
    ANALYSIS_AVAILABLE = False


class QETSimpleGUI:
    """Simple QET GUI Application using tkinter"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.setup_main_window()
        self.create_widgets()
        self.current_qet_file = None
        self.current_csv_file = None
        
    def setup_main_window(self):
        """Setup the main window"""
        self.root.title("QET Analysis Suite - Simple GUI")
        self.root.geometry("1200x800")
        
        # Make window resizable
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        
        # Create main style
        style = ttk.Style()
        try:
            style.theme_use('clam')  # Use a modern theme if available
        except:
            pass
    
    def create_widgets(self):
        """Create all GUI widgets"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        
        # Create tabs
        self.create_qet_analysis_tab()
        self.create_csv_viewer_tab()
        self.create_about_tab()
        
        # Create status bar
        self.create_status_bar()
    
    def create_status_bar(self):
        """Create status bar at bottom"""
        self.status_frame = ttk.Frame(self.root)
        self.status_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=2)
        
        self.status_label = ttk.Label(self.status_frame, text="Ready")
        self.status_label.pack(side=tk.LEFT)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            self.status_frame, 
            variable=self.progress_var, 
            mode='indeterminate'
        )
        self.progress_bar.pack(side=tk.RIGHT, padx=10)
        self.progress_bar.pack_forget()  # Initially hidden
    
    def create_qet_analysis_tab(self):
        """Create QET Analysis tab"""
        # Create frame for QET analysis
        qet_frame = ttk.Frame(self.notebook)
        self.notebook.add(qet_frame, text="QET Analysis")
        
        # Configure grid weights
        qet_frame.rowconfigure(2, weight=1)  # Results area should expand
        qet_frame.columnconfigure(0, weight=1)
        
        # File selection frame
        file_frame = ttk.LabelFrame(qet_frame, text="QET File", padding=10)
        file_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        file_frame.columnconfigure(0, weight=1)
        
        # File selection widgets
        self.file_var = tk.StringVar(value="No file selected")
        file_label = ttk.Label(file_frame, textvariable=self.file_var)
        file_label.grid(row=0, column=0, sticky="w", padx=5)
        
        load_button = ttk.Button(file_frame, text="Browse QET File", command=self.load_qet_file)
        load_button.grid(row=0, column=1, padx=5)
        
        # Analysis controls frame
        analysis_frame = ttk.LabelFrame(qet_frame, text="Analysis Options", padding=10)
        analysis_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        
        # Analysis buttons
        button_frame = ttk.Frame(analysis_frame)
        button_frame.pack(fill=tk.X)
        
        self.bom_button = ttk.Button(button_frame, text="Generate BOM", 
                                   command=self.generate_bom, state=tk.DISABLED)
        self.bom_button.pack(side=tk.LEFT, padx=5)
        
        self.conductor_button = ttk.Button(button_frame, text="Generate Conductor List", 
                                         command=self.generate_conductors, state=tk.DISABLED)
        self.conductor_button.pack(side=tk.LEFT, padx=5)
        
        self.analyze_all_button = ttk.Button(button_frame, text="Analyze All", 
                                           command=self.analyze_all, state=tk.DISABLED)
        self.analyze_all_button.pack(side=tk.LEFT, padx=5)
        
        # Results frame
        results_frame = ttk.LabelFrame(qet_frame, text="Analysis Results", padding=5)
        results_frame.grid(row=2, column=0, sticky="nsew", padx=5, pady=5)
        results_frame.rowconfigure(0, weight=1)
        results_frame.columnconfigure(0, weight=1)
        
        # Results text widget
        self.results_text = scrolledtext.ScrolledText(results_frame, 
                                                    font=("Consolas", 9),
                                                    wrap=tk.WORD)
        self.results_text.grid(row=0, column=0, sticky="nsew")
        
        # Clear results button
        clear_button = ttk.Button(results_frame, text="Clear Results", 
                                command=lambda: self.results_text.delete(1.0, tk.END))
        clear_button.grid(row=1, column=0, sticky="e", pady=2)
        
    def create_csv_viewer_tab(self):
        """Create CSV Viewer tab"""
        # Create frame for CSV viewer
        csv_frame = ttk.Frame(self.notebook)
        self.notebook.add(csv_frame, text="CSV Viewer")
        
        # Configure grid weights
        csv_frame.rowconfigure(2, weight=1)  # Table should expand
        csv_frame.columnconfigure(0, weight=1)
        
        # File selection frame
        csv_file_frame = ttk.LabelFrame(csv_frame, text="CSV File", padding=10)
        csv_file_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        csv_file_frame.columnconfigure(0, weight=1)
        
        # CSV file selection widgets
        self.csv_file_var = tk.StringVar(value="No file selected")
        csv_file_label = ttk.Label(csv_file_frame, textvariable=self.csv_file_var)
        csv_file_label.grid(row=0, column=0, sticky="w", padx=5)
        
        load_csv_button = ttk.Button(csv_file_frame, text="Browse CSV File", 
                                   command=self.load_csv_file)
        load_csv_button.grid(row=0, column=1, padx=5)
        
        refresh_csv_button = ttk.Button(csv_file_frame, text="Refresh", 
                                      command=self.refresh_csv, state=tk.DISABLED)
        refresh_csv_button.grid(row=0, column=2, padx=5)
        self.refresh_csv_button = refresh_csv_button
        
        # Analysis controls frame
        csv_analysis_frame = ttk.LabelFrame(csv_frame, text="Analysis Options", padding=10)
        csv_analysis_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        
        # Analysis buttons for CSV
        csv_button_frame = ttk.Frame(csv_analysis_frame)
        csv_button_frame.pack(fill=tk.X)
        
        self.analyze_csv_button = ttk.Button(csv_button_frame, text="Generate Analysis Report", 
                                           command=self.analyze_csv, state=tk.DISABLED)
        self.analyze_csv_button.pack(side=tk.LEFT, padx=5)
        
        self.open_csv_button = ttk.Button(csv_button_frame, text="Open in Excel/Calc", 
                                        command=self.open_csv_external, state=tk.DISABLED)
        self.open_csv_button.pack(side=tk.LEFT, padx=5)
        
        # Filter frame
        filter_frame = ttk.Frame(csv_analysis_frame)
        filter_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(filter_frame, text="Search:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_frame, textvariable=self.search_var)
        search_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        search_entry.bind('<KeyRelease>', self.filter_csv_data)
        
        # CSV data display
        csv_data_frame = ttk.LabelFrame(csv_frame, text="CSV Data Preview", padding=5)
        csv_data_frame.grid(row=2, column=0, sticky="nsew", padx=5, pady=5)
        csv_data_frame.rowconfigure(0, weight=1)
        csv_data_frame.columnconfigure(0, weight=1)
        
        # Create treeview for CSV data
        self.csv_tree = ttk.Treeview(csv_data_frame)
        self.csv_tree.grid(row=0, column=0, sticky="nsew")
        
        # Scrollbars for treeview
        csv_v_scrollbar = ttk.Scrollbar(csv_data_frame, orient=tk.VERTICAL, command=self.csv_tree.yview)
        csv_v_scrollbar.grid(row=0, column=1, sticky="ns")
        self.csv_tree.configure(yscrollcommand=csv_v_scrollbar.set)
        
        csv_h_scrollbar = ttk.Scrollbar(csv_data_frame, orient=tk.HORIZONTAL, command=self.csv_tree.xview)
        csv_h_scrollbar.grid(row=1, column=0, sticky="ew")
        self.csv_tree.configure(xscrollcommand=csv_h_scrollbar.set)
        
        # Info frame
        info_frame = ttk.LabelFrame(csv_frame, text="Information", padding=5)
        info_frame.grid(row=3, column=0, sticky="ew", padx=5, pady=5)
        
        self.info_text = tk.Text(info_frame, height=4, font=("Consolas", 9))
        self.info_text.pack(fill=tk.X)
        
    def create_about_tab(self):
        """Create About tab"""
        about_frame = ttk.Frame(self.notebook)
        self.notebook.add(about_frame, text="About")
        
        # Center the content
        about_frame.rowconfigure(0, weight=1)
        about_frame.columnconfigure(0, weight=1)
        
        content_frame = ttk.Frame(about_frame)
        content_frame.grid(row=0, column=0)
        
        # Title
        title_label = ttk.Label(content_frame, text="QET Analysis Suite", 
                              font=("Arial", 16, "bold"))
        title_label.pack(pady=10)
        
        # Description
        desc_text = """A simple GUI application for analyzing QElectroTech (.qet) files.

Features:
• Import and analyze QET files
• Generate Bill of Materials (BOM)
• Extract conductor/wire lists
• View and analyze CSV data
• Generate detailed reports

This lightweight version uses tkinter for maximum compatibility."""
        
        desc_label = ttk.Label(content_frame, text=desc_text, justify=tk.CENTER)
        desc_label.pack(pady=10)
        
        # Version info
        version_label = ttk.Label(content_frame, text="Version 1.0 - Simple Edition", 
                                font=("Arial", 10, "italic"))
        version_label.pack(pady=5)
        
        # Requirements status
        req_frame = ttk.LabelFrame(content_frame, text="Requirements Status", padding=10)
        req_frame.pack(pady=10, fill=tk.X)
        
        # Check requirements
        requirements = [
            ("Python", sys.version.split()[0], True),
            ("tkinter", "Built-in", True),
            ("pandas", self.check_pandas(), self.check_pandas() != "Not available"),
            ("QET Analysis", "Built-in", ANALYSIS_AVAILABLE)
        ]
        
        for name, version, available in requirements:
            status = "✓" if available else "✗"
            color = "green" if available else "red"
            req_label = ttk.Label(req_frame, text=f"{status} {name}: {version}")
            req_label.pack(anchor=tk.W)
    
    def check_pandas(self):
        """Check if pandas is available"""
        try:
            import pandas as pd
            return pd.__version__
        except ImportError:
            return "Not available"
    
    def set_status(self, message):
        """Update status bar message"""
        self.status_label.config(text=message)
        self.root.update_idletasks()
    
    def show_progress(self, show=True):
        """Show or hide progress bar"""
        if show:
            self.progress_bar.pack(side=tk.RIGHT, padx=10)
            self.progress_bar.start()
        else:
            self.progress_bar.stop()
            self.progress_bar.pack_forget()
        self.root.update_idletasks()
    
    def load_qet_file(self):
        """Load QET file"""
        file_path = filedialog.askopenfilename(
            title="Select QET File",
            filetypes=[("QET Files", "*.qet"), ("All Files", "*.*")]
        )
        
        if file_path:
            self.current_qet_file = file_path
            filename = os.path.basename(file_path)
            self.file_var.set(filename)
            
            # Enable analysis buttons
            self.bom_button.config(state=tk.NORMAL)
            self.conductor_button.config(state=tk.NORMAL)
            self.analyze_all_button.config(state=tk.NORMAL)
            
            # Show file info
            try:
                file_size = os.path.getsize(file_path)
                self.results_text.delete(1.0, tk.END)
                self.results_text.insert(tk.END, f"QET File Loaded: {file_path}\n")
                self.results_text.insert(tk.END, f"File Size: {file_size:,} bytes\n")
                self.results_text.insert(tk.END, f"Ready for analysis.\n\n")
            except Exception as e:
                self.results_text.delete(1.0, tk.END)
                self.results_text.insert(tk.END, f"Error reading file info: {str(e)}\n")
    
    def run_analysis_task(self, task_func, task_name):
        """Run analysis task in separate thread"""
        def worker():
            try:
                self.show_progress(True)
                self.set_status(f"Running {task_name}...")
                
                result = task_func()
                
                # Update UI in main thread
                self.root.after(0, lambda: self.analysis_complete(result, True))
                
            except Exception as e:
                error_msg = f"Error in {task_name}:\n{str(e)}\n{traceback.format_exc()}"
                self.root.after(0, lambda: self.analysis_complete(error_msg, False))
        
        # Start worker thread
        thread = threading.Thread(target=worker)
        thread.daemon = True
        thread.start()
    
    def analysis_complete(self, result, success):
        """Handle analysis completion"""
        self.show_progress(False)
        self.set_status("Ready")
        
        if success:
            self.results_text.insert(tk.END, result + "\n\n")
            self.results_text.see(tk.END)
        else:
            self.results_text.insert(tk.END, f"ERROR: {result}\n\n")
            self.results_text.see(tk.END)
    
    def generate_bom(self):
        """Generate BOM"""
        if not self.current_qet_file or not ANALYSIS_AVAILABLE:
            messagebox.showerror("Error", "No QET file loaded or analysis modules not available")
            return
        
        self.run_analysis_task(self._generate_bom_task, "BOM Generation")
    
    def _generate_bom_task(self):
        """BOM generation task"""
        extractor = QETBOMExtractor(self.current_qet_file)
        success = extractor.run()
        
        if success:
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
    
    def generate_conductors(self):
        """Generate conductor list"""
        if not self.current_qet_file or not ANALYSIS_AVAILABLE:
            messagebox.showerror("Error", "No QET file loaded or analysis modules not available")
            return
        
        self.run_analysis_task(self._generate_conductors_task, "Conductor List Generation")
    
    def _generate_conductors_task(self):
        """Conductor generation task"""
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
    
    def analyze_all(self):
        """Analyze all (BOM and conductors)"""
        if not self.current_qet_file or not ANALYSIS_AVAILABLE:
            messagebox.showerror("Error", "No QET file loaded or analysis modules not available")
            return
        
        self.run_analysis_task(self._analyze_all_task, "Complete Analysis")
    
    def _analyze_all_task(self):
        """Complete analysis task"""
        results = []
        
        # Generate BOM
        try:
            bom_result = self._generate_bom_task()
            results.append("=== BOM ANALYSIS ===")
            results.append(bom_result)
        except Exception as e:
            results.append(f"BOM Analysis Failed: {str(e)}")
        
        # Generate Conductors
        try:
            conductor_result = self._generate_conductors_task()
            results.append("\n=== CONDUCTOR ANALYSIS ===")
            results.append(conductor_result)
        except Exception as e:
            results.append(f"Conductor Analysis Failed: {str(e)}")
        
        return "\n".join(results)
    
    def load_csv_file(self):
        """Load CSV file"""
        file_path = filedialog.askopenfilename(
            title="Select CSV File",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        
        if file_path:
            self.load_csv_data(file_path)
    
    def load_csv_data(self, file_path):
        """Load CSV data into viewer"""
        try:
            self.current_csv_file = file_path
            filename = os.path.basename(file_path)
            self.csv_file_var.set(filename)
            
            # Enable buttons
            self.refresh_csv_button.config(state=tk.NORMAL)
            self.analyze_csv_button.config(state=tk.NORMAL)
            self.open_csv_button.config(state=tk.NORMAL)
            
            # Load data with pandas if available
            if ANALYSIS_AVAILABLE:
                try:
                    import pandas as pd
                    self.csv_df = pd.read_csv(file_path)
                    self.load_dataframe_to_tree(self.csv_df)
                    self.update_csv_info()
                    return
                except Exception as e:
                    print(f"Error loading with pandas: {e}")
            
            # Fallback to standard CSV reader
            self.load_csv_with_standard_reader(file_path)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load CSV file:\n{str(e)}")
    
    def load_csv_with_standard_reader(self, file_path):
        """Load CSV using standard library"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                # Detect delimiter
                sample = file.read(1024)
                file.seek(0)
                sniffer = csv.Sniffer()
                delimiter = sniffer.sniff(sample).delimiter
                
                reader = csv.reader(file, delimiter=delimiter)
                data = list(reader)
                
                if data:
                    headers = data[0]
                    rows = data[1:]
                    
                    # Setup treeview
                    self.csv_tree.delete(*self.csv_tree.get_children())
                    self.csv_tree["columns"] = list(range(len(headers)))
                    self.csv_tree["show"] = "headings"
                    
                    # Configure columns
                    for i, header in enumerate(headers):
                        self.csv_tree.heading(i, text=header)
                        self.csv_tree.column(i, width=100, minwidth=50)
                    
                    # Insert data
                    for row in rows:
                        # Pad row if necessary
                        while len(row) < len(headers):
                            row.append("")
                        self.csv_tree.insert("", tk.END, values=row[:len(headers)])
                    
                    # Update info
                    info_text = f"CSV File: {os.path.basename(file_path)}\n"
                    info_text += f"Rows: {len(rows)}, Columns: {len(headers)}\n"
                    info_text += f"Headers: {', '.join(headers[:5])}{'...' if len(headers) > 5 else ''}"
                    
                    self.info_text.delete(1.0, tk.END)
                    self.info_text.insert(tk.END, info_text)
                    
        except Exception as e:
            raise Exception(f"Error reading CSV file: {str(e)}")
    
    def load_dataframe_to_tree(self, df):
        """Load pandas DataFrame to treeview"""
        # Clear existing data
        self.csv_tree.delete(*self.csv_tree.get_children())
        
        # Setup columns
        columns = df.columns.tolist()
        self.csv_tree["columns"] = columns
        self.csv_tree["show"] = "headings"
        
        # Configure column headings and widths
        for col in columns:
            self.csv_tree.heading(col, text=col)
            self.csv_tree.column(col, width=100, minwidth=50)
        
        # Insert data
        for index, row in df.iterrows():
            values = []
            for col in columns:
                value = row[col]
                if pd.isna(value):
                    values.append("")
                else:
                    values.append(str(value))
            self.csv_tree.insert("", tk.END, values=values)
    
    def update_csv_info(self):
        """Update CSV info panel"""
        if hasattr(self, 'csv_df'):
            df = self.csv_df
            info_text = f"CSV File: {os.path.basename(self.current_csv_file)}\n"
            info_text += f"Rows: {len(df)}, Columns: {len(df.columns)}\n"
            info_text += f"Memory usage: {df.memory_usage(deep=True).sum() / 1024:.1f} KB\n"
            
            # Column info
            col_info = []
            for col in df.columns[:3]:  # Show first 3 columns
                non_null = df[col].notna().sum()
                col_info.append(f"{col}: {non_null} values")
            
            if len(df.columns) > 3:
                col_info.append("...")
            
            info_text += f"Columns: {', '.join(col_info)}"
            
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(tk.END, info_text)
    
    def filter_csv_data(self, event=None):
        """Filter CSV data based on search term"""
        if not hasattr(self, 'csv_df'):
            return
        
        search_term = self.search_var.get().lower()
        
        if not search_term:
            # Show all data
            self.load_dataframe_to_tree(self.csv_df)
            return
        
        try:
            # Filter dataframe
            mask = self.csv_df.astype(str).apply(
                lambda x: x.str.lower().str.contains(search_term, na=False)
            ).any(axis=1)
            
            filtered_df = self.csv_df[mask]
            self.load_dataframe_to_tree(filtered_df)
            
            # Update info for filtered data
            info_text = f"Filtered: {len(filtered_df)} of {len(self.csv_df)} rows\n"
            info_text += f"Search term: '{search_term}'\n"
            
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(tk.END, info_text)
            
        except Exception as e:
            print(f"Filter error: {e}")
    
    def refresh_csv(self):
        """Refresh CSV data"""
        if self.current_csv_file:
            self.load_csv_data(self.current_csv_file)
    
    def analyze_csv(self):
        """Generate CSV analysis report"""
        if not self.current_csv_file:
            return
        
        def analysis_task():
            try:
                base_name = os.path.splitext(self.current_csv_file)[0]
                analysis_file = f"{base_name}_gui_analysis.txt"
                
                with open(analysis_file, 'w', encoding='utf-8') as f:
                    f.write("CSV ANALYSIS REPORT (Generated by QET Simple GUI)\n")
                    f.write("="*80 + "\n")
                    f.write(f"Source File: {self.current_csv_file}\n")
                    f.write(f"Analysis Date: {pd.Timestamp.now()}\n\n")
                    
                    if hasattr(self, 'csv_df'):
                        df = self.csv_df
                        f.write(f"Dataset Summary:\n")
                        f.write(f"- Total Rows: {len(df):,}\n")
                        f.write(f"- Total Columns: {len(df.columns)}\n\n")
                        
                        f.write("Column Information:\n")
                        for col in df.columns:
                            non_null = df[col].notna().sum()
                            null_count = df[col].isna().sum()
                            f.write(f"- {col}: {non_null:,} values, {null_count} null\n")
                        
                        f.write("\nBasic Statistics:\n")
                        f.write(df.describe(include='all').to_string())
                    else:
                        f.write("Analysis completed using basic CSV reader.\n")
                        f.write("Install pandas for detailed statistics.\n")
                
                return f"Analysis report saved to:\n{analysis_file}"
                
            except Exception as e:
                raise Exception(f"Failed to generate analysis: {str(e)}")
        
        self.run_analysis_task(analysis_task, "CSV Analysis")
    
    def open_csv_external(self):
        """Open CSV file in external application"""
        if not self.current_csv_file:
            return
        
        try:
            if sys.platform.startswith('win'):
                os.startfile(self.current_csv_file)
            elif sys.platform.startswith('darwin'):
                subprocess.call(['open', self.current_csv_file])
            else:
                subprocess.call(['xdg-open', self.current_csv_file])
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open file:\n{str(e)}")
    
    def run(self):
        """Start the GUI application"""
        try:
            # Center window on screen
            self.root.update_idletasks()
            width = self.root.winfo_width()
            height = self.root.winfo_height()
            x = (self.root.winfo_screenwidth() // 2) - (width // 2)
            y = (self.root.winfo_screenheight() // 2) - (height // 2)
            self.root.geometry(f'{width}x{height}+{x}+{y}')
            
            self.set_status("Ready - QET Analysis Suite")
            self.root.mainloop()
            
        except Exception as e:
            messagebox.showerror("Error", f"Application error:\n{str(e)}")


def main():
    """Main application entry point"""
    try:
        # Check for required modules
        if not ANALYSIS_AVAILABLE:
            response = messagebox.askyesno(
                "Missing Dependencies", 
                "Some analysis features may not work properly.\n"
                "pandas is required for full functionality.\n\n"
                "Continue anyway?"
            )
            if not response:
                return
        
        # Create and run the application
        app = QETSimpleGUI()
        app.run()
        
    except Exception as e:
        messagebox.showerror("Startup Error", f"Failed to start application:\n{str(e)}")


if __name__ == "__main__":
    main()
