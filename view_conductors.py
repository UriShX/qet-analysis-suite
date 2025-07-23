#!/usr/bin/env python3
"""
QET Conductor CSV Viewer

Simple script to view and analyze the extracted conductor data from QET files.
"""

import pandas as pd
import sys
import os


def main():
    if len(sys.argv) < 2:
        print("Usage: python view_conductors.py <csv_file>")
        print("Example: python view_conductors.py CCASGEN00000018_conductors.csv")
        return
    
    csv_file = sys.argv[1]
    
    if not os.path.exists(csv_file):
        print(f"Error: CSV file not found: {csv_file}")
        return
    
    try:
        # Read the CSV file
        df = pd.read_csv(csv_file)
        
        print(f"QET Conductor Analysis: {csv_file}")
        print("=" * 60)
        print(f"Total Conductors: {len(df)}")
        print()
        
        # Display conductor summary by function
        print("Conductors by Function:")
        function_counts = df['Function'].fillna('No Function').value_counts()
        for func, count in function_counts.items():
            print(f"  {func}: {count}")
        print()
        
        # Display conductor summary by voltage
        print("Conductors by Voltage/Protocol:")
        voltage_counts = df['Voltage/Protocol'].fillna('No Voltage').value_counts()
        for volt, count in voltage_counts.items():
            print(f"  {volt}: {count}")
        print()
        
        # Display conductor summary by color
        print("Conductors by Color:")
        color_counts = df['Conductor Color'].fillna('No Color').value_counts()
        for color, count in color_counts.items():
            print(f"  {color}: {count}")
        print()
        
        # Display first few rows
        print("First 10 conductors:")
        print("-" * 60)
        display_cols = ['Text', 'Function', 'Voltage/Protocol', 'Conductor Color', 
                       'Conductor Section', 'Starting Element Label', 'Starting Terminal Name',
                       'Ending Element Label', 'Ending Terminal Name']
        
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.max_colwidth', 20)
        
        print(df[display_cols].head(10).to_string(index=False))
        
        # Show connections summary
        print("\n" + "=" * 60)
        print("Connection Summary:")
        print("=" * 60)
        
        connections = df.groupby(['Starting Element Label', 'Ending Element Label']).size().reset_index(name='Count')
        connections = connections.sort_values('Count', ascending=False)
        
        print("Most common connections:")
        for _, row in connections.head(10).iterrows():
            print(f"  {row['Starting Element Label']} → {row['Ending Element Label']}: {row['Count']} connections")
        
    except Exception as e:
        print(f"Error reading CSV file: {e}")


if __name__ == "__main__":
    main()
