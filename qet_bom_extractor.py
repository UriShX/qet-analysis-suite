#!/usr/bin/env python3
"""
QET BOM Extractor

This script extracts Bill of Materials (BOM) information from QElectroTech (.qet) files
and exports it to a CSV file with the following columns:
- Item Number (sequential numbering)
- Reference Designator (element label)
- Quantity
- Description
- Manufacturer
- Manufacturer Part Number
- Function
- Formula (element type)
- Element Type
- Folio Number
- Position in Folio (X, Y coordinates)
- Element UUID
"""

import xml.etree.ElementTree as ET
import csv
import os
import sys
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

from qet_table_export import write_csv, write_xlsx


# BOM columns, and the bom_item key backing each one, in order
BOM_COLUMNS = (
    ('Item Number', 'item_number'),
    ('Reference Designators', 'reference_designators'),
    ('Quantity', 'quantity'),
    ('Description', 'description'),
    ('Manufacturer', 'manufacturer'),
    ('Manufacturer Part Number', 'manufacturer_part_number'),
    ('Function', 'function'),
    ('Formula', 'formula'),
    ('Unity', 'unity'),
    ('Supplier', 'supplier'),
    ('Supplier Reference', 'supplier_reference'),
    ('Plant', 'plant'),
    ('Location', 'location'),
    ('Comment', 'comment'),
    ('Element Type', 'element_type'),
    ('Folios', 'folios'),
    ('Example UUID', 'example_uuid'),
    ('Example Position X', 'example_position_x'),
    ('Example Position Y', 'example_position_y'),
)

# Detailed (ungrouped) columns, and the element key backing each one
DETAIL_COLUMNS = (
    ('Reference Designator', 'label'),
    ('Description', 'description'),
    ('Manufacturer', 'manufacturer'),
    ('Manufacturer Part Number', 'manufacturer_reference'),
    ('Function', 'function'),
    ('Formula', 'formula'),
    ('Unity', 'unity'),
    ('Supplier', 'supplier'),
    ('Supplier Reference', 'supplier_reference'),
    ('Plant', 'plant'),
    ('Location', 'location'),
    ('Comment', 'comment'),
    ('Element Type', 'type'),
    ('Folio Number', 'folio'),
    ('Folio Title', 'folio_title'),
    ('Position X', 'x'),
    ('Position Y', 'y'),
    ('UUID', 'uuid'),
)


class QETBOMExtractor:
    def __init__(self, qet_file_path: str):
        self.qet_file_path = qet_file_path
        self.tree = None
        self.root = None
        self.elements = []
        self.bom_items = []
        self.write_xlsx = True  # also emit workbooks with text-typed cells

    def load_qet_file(self):
        """Load and parse the QET file"""
        try:
            self.tree = ET.parse(self.qet_file_path)
            self.root = self.tree.getroot()
            print(f"Successfully loaded QET file: {self.qet_file_path}")
        except ET.ParseError as e:
            print(f"Error parsing QET file: {e}")
            return False
        except FileNotFoundError:
            print(f"QET file not found: {self.qet_file_path}")
            return False
        return True
    
    def extract_elements(self):
        """Extract element information from the QET file"""
        print("Extracting elements...")
        
        # Find all diagrams/folios
        for folio_num, diagram in enumerate(self.root.findall('.//diagram'), 1):
            folio_order = diagram.get('order', str(folio_num))
            folio_title = diagram.get('title', f'Folio {folio_order}')
            
            # Find all elements in this folio
            for element in diagram.findall('.//element'):
                element_data = self.extract_element_data(element, folio_order, folio_title)
                if element_data and self.is_physical_component(element_data):
                    self.elements.append(element_data)
        
        print(f"Extracted {len(self.elements)} physical components")
    
    def is_physical_component(self, element_data: Dict) -> bool:
        """Determine if an element represents a physical component for BOM"""
        # Skip certain types that are typically not physical components
        element_type = element_data.get('type', '').lower()
        label = element_data.get('label', '').lower()
        
        # Skip folio references, going arrows, etc.
        skip_types = [
            'folio_referencing',
            'going_arrow',
            'coming_arrow',
            'reportfolio',
            'terminal_strip'
        ]
        
        for skip_type in skip_types:
            if skip_type in element_type:
                return False
        
        # Include components that have meaningful labels or formulas, even without manufacturer info
        if element_data.get('label'):
            # Skip if label looks like a wire/conductor reference
            if label.startswith('_') or 'wire' in label or 'conductor' in label:
                return False
            return True
            
        # Include components with any meaningful information
        if (element_data.get('description') or 
            element_data.get('manufacturer') or 
            element_data.get('manufacturer_reference') or
            element_data.get('function') or
            element_data.get('formula')):
            return True
            
        return False
    
    def extract_element_data(self, element_elem, folio_order: str, folio_title: str) -> Optional[Dict]:
        """Extract data from a single element"""
        
        uuid = element_elem.get('uuid', '')
        element_type = element_elem.get('type', '')
        x = element_elem.get('x', '0')
        y = element_elem.get('y', '0')
        
        # Extract element information
        element_info = {}
        for info in element_elem.findall('.//elementInformation'):
            name = info.get('name', '')
            show = info.get('show', '1')
            text = info.text or ''
            
            if show == '1':  # Only include shown information
                element_info[name] = text
        
        # Get label from elementInformation or dynamic text
        label = element_info.get('label', '')
        if not label:
            dynamic_text = element_elem.find('.//dynamic_elmt_text[info_name="label"]')
            if dynamic_text is not None:
                text_elem = dynamic_text.find('text')
                if text_elem is not None:
                    label = text_elem.text or ""
        
        return {
            'uuid': uuid,
            'label': label,
            'description': element_info.get('description', ''),
            'manufacturer': element_info.get('manufacturer', ''),
            'manufacturer_reference': element_info.get('manufacturer_reference', ''),
            'function': element_info.get('function', ''),
            'formula': element_info.get('formula', ''),
            'unity': element_info.get('unity', ''),
            'supplier': element_info.get('supplier', ''),
            'supplier_reference': element_info.get('supplier_reference', ''),
            'plant': element_info.get('plant', ''),
            'location': element_info.get('location', ''),
            'comment': element_info.get('comment', ''),
            'type': element_type,
            'x': x,
            'y': y,
            'folio': folio_order,
            'folio_title': folio_title
        }
    
    def generate_bom(self):
        """Generate BOM by grouping similar components"""
        print("Generating BOM...")
        
        # Group components by their key characteristics
        component_groups = defaultdict(list)
        
        for element in self.elements:
            # Create a key for grouping similar components
            # Components are considered the same if they have:
            # - Same manufacturer part number
            # - Same description
            # - Same manufacturer
            # - Same function
            
            key_parts = []
            if element.get('manufacturer_reference'):
                key_parts.append(('mfr_ref', element['manufacturer_reference'].strip().lower()))
            if element.get('description'):
                key_parts.append(('desc', element['description'].strip().lower()))
            if element.get('manufacturer'):
                key_parts.append(('mfr', element['manufacturer'].strip().lower()))
            if element.get('function'):
                key_parts.append(('func', element['function'].strip().lower()))
            
            # If no meaningful distinguishing data, use element type and formula for grouping
            if not key_parts:
                # Use element type (.elmt file) and formula to group similar components
                if element.get('type'):
                    key_parts.append(('type', element['type'].strip().lower()))
                if element.get('formula'):
                    key_parts.append(('formula', element['formula'].strip().lower()))
                
                # If still no grouping criteria, fall back to label
                if not key_parts:
                    key_parts.append(('label', element['label']))
            
            group_key = tuple(sorted(key_parts))
            component_groups[group_key].append(element)
        
        # Create BOM items from grouped components
        item_number = 1
        for group_key, components in component_groups.items():
            # Use the first component as the representative
            representative = components[0]
            
            # Collect all reference designators
            ref_designators = [comp['label'] for comp in components if comp['label']]
            ref_designators.sort()  # Sort for consistency
            
            # Collect all folios where this component appears
            folios = list(set([comp['folio'] for comp in components if comp['folio']]))
            folios.sort()
            
            bom_item = {
                'item_number': item_number,
                'reference_designators': ', '.join(ref_designators),
                'quantity': len(components),
                'description': representative.get('description', ''),
                'manufacturer': representative.get('manufacturer', ''),
                'manufacturer_part_number': representative.get('manufacturer_reference', ''),
                'function': representative.get('function', ''),
                'formula': representative.get('formula', ''),
                'unity': representative.get('unity', ''),
                'supplier': representative.get('supplier', ''),
                'supplier_reference': representative.get('supplier_reference', ''),
                'plant': representative.get('plant', ''),
                'location': representative.get('location', ''),
                'comment': representative.get('comment', ''),
                'element_type': representative.get('type', ''),
                'folios': ', '.join(folios),
                'example_uuid': representative.get('uuid', ''),
                'example_position_x': representative.get('x', ''),
                'example_position_y': representative.get('y', '')
            }
            
            self.bom_items.append(bom_item)
            item_number += 1
        
        # Sort BOM items by reference designator for better readability
        self.bom_items.sort(key=lambda x: x['reference_designators'])
        
        # Renumber items after sorting
        for i, item in enumerate(self.bom_items, 1):
            item['item_number'] = i
        
        print(f"Generated BOM with {len(self.bom_items)} unique components")
    
    def export_to_csv(self, output_file: str):
        """Export BOM data to CSV, and to a workbook whose cells are typed as text.

        The .xlsx matters here: every IEC 81346 reference designator starts with
        "-", so Excel reads "-KA1" in a .csv as the formula =-KA1 and shows 0 --
        which looks exactly like the labels having gone missing.
        """
        print(f"Exporting BOM to CSV: {output_file}")

        if not self.bom_items:
            print("No BOM items found to export")
            return

        headers = [header for header, _ in BOM_COLUMNS]
        rows = [[item[field] for _, field in BOM_COLUMNS] for item in self.bom_items]

        write_csv(output_file, headers, rows)
        if self.write_xlsx:
            xlsx_file = os.path.splitext(output_file)[0] + '.xlsx'
            print(f"Exporting BOM to XLSX: {xlsx_file}")
            write_xlsx(xlsx_file, headers, rows, sheet_title='BOM')

    def export_detailed_csv(self, output_file: str):
        """Export detailed component list (not grouped) to CSV and XLSX"""
        print(f"Exporting detailed component list to CSV: {output_file}")

        if not self.elements:
            print("No elements found to export")
            return

        headers = [header for header, _ in DETAIL_COLUMNS]
        rows = [[element[field] for _, field in DETAIL_COLUMNS] for element in self.elements]

        write_csv(output_file, headers, rows)
        if self.write_xlsx:
            xlsx_file = os.path.splitext(output_file)[0] + '.xlsx'
            print(f"Exporting detailed component list to XLSX: {xlsx_file}")
            write_xlsx(xlsx_file, headers, rows, sheet_title='Components')


    def print_summary(self):
        """Print a summary of extracted data"""
        print("\n" + "="*60)
        print("BOM EXTRACTION SUMMARY")
        print("="*60)
        print(f"Total Physical Components: {len(self.elements)}")
        print(f"Unique BOM Items: {len(self.bom_items)}")
        
        if self.bom_items:
            total_quantity = sum(item['quantity'] for item in self.bom_items)
            print(f"Total Component Count: {total_quantity}")
            
            print(f"\nTop 10 Components by Quantity:")
            sorted_items = sorted(self.bom_items, key=lambda x: x['quantity'], reverse=True)
            for item in sorted_items[:10]:
                ref_desc = item['reference_designators'][:50] + '...' if len(item['reference_designators']) > 50 else item['reference_designators']
                print(f"  {item['quantity']}x - {ref_desc}")
                if item['description']:
                    print(f"      {item['description']}")
            
            print(f"\nManufacturers:")
            manufacturers = {}
            for item in self.bom_items:
                mfr = item['manufacturer'] or 'Unknown'
                manufacturers[mfr] = manufacturers.get(mfr, 0) + item['quantity']
            
            for mfr, count in sorted(manufacturers.items(), key=lambda x: x[1], reverse=True):
                if mfr != 'Unknown' or count > 0:
                    print(f"  {mfr}: {count} components")
        
        print("="*60)
    
    def run(self, output_csv: str = None, detailed_csv: str = None):
        """Main execution method"""
        if not self.load_qet_file():
            return False
        
        self.extract_elements()
        self.generate_bom()
        
        if output_csv is None:
            # Generate output filename based on input filename
            base_name = os.path.splitext(os.path.basename(self.qet_file_path))[0]
            output_csv = f"{base_name}_BOM.csv"
            output_csv = os.path.join(os.path.dirname(self.qet_file_path), output_csv)
        
        if detailed_csv is None:
            # Generate detailed output filename based on input filename
            base_name = os.path.splitext(os.path.basename(self.qet_file_path))[0]
            detailed_csv = f"{base_name}_components_detailed.csv"
            detailed_csv = os.path.join(os.path.dirname(self.qet_file_path), detailed_csv)
        
        self.export_to_csv(output_csv)
        self.export_detailed_csv(detailed_csv)
        self.print_summary()
        
        return True


def main():
    """Main function"""
    args = [a for a in sys.argv[1:] if a != '--no-xlsx']
    write_xlsx_files = '--no-xlsx' not in sys.argv[1:]

    if not args:
        print("Usage: python qet_bom_extractor.py <qet_file> [output_bom_csv] "
              "[detailed_csv] [--no-xlsx]")
        print("Example: python qet_bom_extractor.py CCASGEN00000018.qet")
        print("  Writes both .csv (literal values, UTF-8 with BOM) and .xlsx whose")
        print("  cells are typed as text, so Excel shows '-KA1' rather than")
        print("  evaluating it as the formula =-KA1.")
        print("  --no-xlsx  write only the .csv files")
        return

    qet_file = args[0]
    output_bom_csv = args[1] if len(args) > 1 else None
    detailed_csv = args[2] if len(args) > 2 else None

    # Check if file exists
    if not os.path.exists(qet_file):
        print(f"Error: QET file not found: {qet_file}")
        return

    print(f"Starting QET BOM Extraction...")
    print(f"Input file: {qet_file}")

    extractor = QETBOMExtractor(qet_file)
    extractor.write_xlsx = write_xlsx_files
    success = extractor.run(output_bom_csv, detailed_csv)
    
    if success:
        print(f"\nBOM extraction completed successfully!")
    else:
        print(f"\nBOM extraction failed!")


if __name__ == "__main__":
    main()
