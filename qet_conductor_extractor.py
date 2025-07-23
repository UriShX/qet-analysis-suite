#!/usr/bin/env python3
"""
QET Conductor Extractor

This script extracts conductor/wire information from QElectroTech (.qet) files
and exports it to a CSV file with the following columns:
- Text (conductor number/name)
- Function
- Voltage/Protocol
- Conductor Color
- Conductor Section
- Starting Element UUID and Label
- Starting Terminal Name and UUID
- Ending Element UUID and Label
- Ending Terminal Name and UUID
- Folio Number
- Position in Folio (X, Y coordinates)
"""

import xml.etree.ElementTree as ET
import csv
import os
import sys
from typing import Dict, List, Tuple, Optional


class QETConductorExtractor:
    def __init__(self, qet_file_path: str):
        self.qet_file_path = qet_file_path
        self.tree = None
        self.root = None
        self.elements_map = {}  # UUID -> element info
        self.terminals_map = {}  # UUID -> terminal info
        self.conductors = []
        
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
    
    def build_elements_map(self):
        """Build a mapping of element UUIDs to element information"""
        print("Building elements map...")
        
        # First, build a map of terminal UUIDs from embedded element definitions
        self.build_terminal_definitions_map()
        
        # Find all diagrams/folios
        for folio_num, diagram in enumerate(self.root.findall('.//diagram'), 1):
            folio_order = diagram.get('order', str(folio_num))
            folio_title = diagram.get('title', f'Folio {folio_order}')
            
            # Find all elements in this folio
            for element in diagram.findall('.//element'):
                uuid = element.get('uuid')
                if uuid:
                    # Get element position
                    x = element.get('x', '0')
                    y = element.get('y', '0')
                    
                    # Get element label
                    label = ""
                    label_elem = element.find('.//elementInformation[@name="label"]')
                    if label_elem is not None:
                        label = label_elem.get('show', '1') == '1' and label_elem.text or ""
                    
                    # Alternative: check dynamic text for label
                    if not label:
                        dynamic_text = element.find('.//dynamic_elmt_text[info_name="label"]')
                        if dynamic_text is not None:
                            text_elem = dynamic_text.find('text')
                            if text_elem is not None:
                                label = text_elem.text or ""
                    
                    # Get element type/description
                    element_type = element.get('type', '')
                    
                    self.elements_map[uuid] = {
                        'uuid': uuid,
                        'label': label,
                        'type': element_type,
                        'x': x,
                        'y': y,
                        'folio': folio_order,
                        'folio_title': folio_title
                    }
                    
                    # Build terminals map for this element (instance terminals)
                    for terminal in element.findall('.//terminal'):
                        # Some terminals have 'uuid' attribute, others have 'id'
                        term_uuid = terminal.get('uuid') or terminal.get('id')
                        term_name = terminal.get('name', '')
                        if term_uuid:
                            self.terminals_map[term_uuid] = {
                                'uuid': term_uuid,
                                'name': term_name,
                                'element_uuid': uuid,
                                'element_label': label,
                                'x': terminal.get('x', '0'),
                                'y': terminal.get('y', '0'),
                                'orientation': terminal.get('orientation', ''),
                                'type': terminal.get('type', ''),
                                'folio': folio_order,
                                'folio_title': folio_title
                            }
        
        print(f"Found {len(self.elements_map)} elements and {len(self.terminals_map)} terminals")
    
    def build_terminal_definitions_map(self):
        """Build a mapping of terminal UUIDs from element definitions"""
        # Look for terminal definitions in element definitions throughout the file
        for terminal in self.root.findall('.//terminal[@uuid]'):
            term_uuid = terminal.get('uuid')
            term_name = terminal.get('name', '')
            if term_uuid:
                self.terminals_map[term_uuid] = {
                    'uuid': term_uuid,
                    'name': term_name,
                    'element_uuid': '',  # Will be filled when we find the actual element
                    'element_label': '',
                    'x': terminal.get('x', '0'),
                    'y': terminal.get('y', '0'),
                    'orientation': terminal.get('orientation', ''),
                    'type': terminal.get('type', ''),
                    'folio': '',
                    'folio_title': ''
                }
    
    def extract_conductors(self):
        """Extract conductor information from the QET file"""
        print("Extracting conductors...")
        
        # Find all conductor elements
        for folio_num, diagram in enumerate(self.root.findall('.//diagram'), 1):
            folio_order = diagram.get('order', str(folio_num))
            folio_title = diagram.get('title', f'Folio {folio_order}')
            
            for conductor in diagram.findall('.//conductor'):
                conductor_data = self.extract_conductor_data(conductor, folio_order, folio_title)
                if conductor_data:
                    self.conductors.append(conductor_data)
        
        print(f"Extracted {len(self.conductors)} conductors")
    
    def extract_conductor_data(self, conductor_elem, folio_order: str, folio_title: str) -> Optional[Dict]:
        """Extract data from a single conductor element"""
        
        # Basic conductor properties
        num = conductor_elem.get('num', '')
        function = conductor_elem.get('function', '')
        tension_protocol = conductor_elem.get('tension_protocol', '')
        conductor_color = conductor_elem.get('conductor_color', '')
        conductor_section = conductor_elem.get('conductor_section', '')
        
        # Terminal connections
        terminal1_uuid = conductor_elem.get('terminal1', '')
        terminal2_uuid = conductor_elem.get('terminal2', '')
        element1_uuid = conductor_elem.get('element1', '')
        element2_uuid = conductor_elem.get('element2', '')
        
        # Position
        x = conductor_elem.get('x', '0')
        y = conductor_elem.get('y', '0')
        
        # Get terminal and element information
        terminal1_info = self.terminals_map.get(terminal1_uuid, {})
        terminal2_info = self.terminals_map.get(terminal2_uuid, {})
        element1_info = self.elements_map.get(element1_uuid, {})
        element2_info = self.elements_map.get(element2_uuid, {})
        
        return {
            'text': num,
            'function': function,
            'voltage_protocol': tension_protocol,
            'conductor_color': conductor_color,
            'conductor_section': conductor_section,
            'start_element_uuid': element1_uuid,
            'start_element_label': element1_info.get('label', ''),
            'start_terminal_name': terminal1_info.get('name', ''),
            'start_terminal_uuid': terminal1_uuid,
            'end_element_uuid': element2_uuid,
            'end_element_label': element2_info.get('label', ''),
            'end_terminal_name': terminal2_info.get('name', ''),
            'end_terminal_uuid': terminal2_uuid,
            'folio': folio_order,
            'folio_title': folio_title,
            'position_x': x,
            'position_y': y,
            'start_element_type': element1_info.get('type', ''),
            'end_element_type': element2_info.get('type', ''),
            'start_element_position_x': element1_info.get('x', ''),
            'start_element_position_y': element1_info.get('y', ''),
            'end_element_position_x': element2_info.get('x', ''),
            'end_element_position_y': element2_info.get('y', '')
        }
    
    def export_to_csv(self, output_file: str):
        """Export conductor data to CSV file"""
        print(f"Exporting to CSV: {output_file}")
        
        if not self.conductors:
            print("No conductors found to export")
            return
        
        # Define CSV headers
        headers = [
            'Text',
            'Function', 
            'Voltage/Protocol',
            'Conductor Color',
            'Conductor Section',
            'Starting Element UUID',
            'Starting Element Label',
            'Starting Terminal Name',
            'Starting Terminal UUID',
            'Ending Element UUID',
            'Ending Element Label',
            'Ending Terminal Name',
            'Ending Terminal UUID',
            'Folio Number',
            'Folio Title',
            'Position X',
            'Position Y',
            'Start Element Type',
            'End Element Type',
            'Start Element Position X',
            'Start Element Position Y',
            'End Element Position X',
            'End Element Position Y'
        ]
        
        try:
            with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=headers)
                writer.writeheader()
                
                for conductor in self.conductors:
                    row = {
                        'Text': conductor['text'],
                        'Function': conductor['function'],
                        'Voltage/Protocol': conductor['voltage_protocol'],
                        'Conductor Color': conductor['conductor_color'],
                        'Conductor Section': conductor['conductor_section'],
                        'Starting Element UUID': conductor['start_element_uuid'],
                        'Starting Element Label': conductor['start_element_label'],
                        'Starting Terminal Name': conductor['start_terminal_name'],
                        'Starting Terminal UUID': conductor['start_terminal_uuid'],
                        'Ending Element UUID': conductor['end_element_uuid'],
                        'Ending Element Label': conductor['end_element_label'],
                        'Ending Terminal Name': conductor['end_terminal_name'],
                        'Ending Terminal UUID': conductor['end_terminal_uuid'],
                        'Folio Number': conductor['folio'],
                        'Folio Title': conductor['folio_title'],
                        'Position X': conductor['position_x'],
                        'Position Y': conductor['position_y'],
                        'Start Element Type': conductor['start_element_type'],
                        'End Element Type': conductor['end_element_type'],
                        'Start Element Position X': conductor['start_element_position_x'],
                        'Start Element Position Y': conductor['start_element_position_y'],
                        'End Element Position X': conductor['end_element_position_x'],
                        'End Element Position Y': conductor['end_element_position_y']
                    }
                    writer.writerow(row)
            
            print(f"Successfully exported {len(self.conductors)} conductors to {output_file}")
            
        except Exception as e:
            print(f"Error writing CSV file: {e}")
    
    def print_summary(self):
        """Print a summary of extracted data"""
        print("\n" + "="*60)
        print("EXTRACTION SUMMARY")
        print("="*60)
        print(f"Total Elements: {len(self.elements_map)}")
        print(f"Total Terminals: {len(self.terminals_map)}")
        print(f"Total Conductors: {len(self.conductors)}")
        
        if self.conductors:
            print(f"\nConductor Functions:")
            functions = {}
            for conductor in self.conductors:
                func = conductor['function'] or 'No Function'
                functions[func] = functions.get(func, 0) + 1
            
            for func, count in sorted(functions.items()):
                print(f"  {func}: {count}")
            
            print(f"\nVoltage/Protocol Types:")
            voltages = {}
            for conductor in self.conductors:
                volt = conductor['voltage_protocol'] or 'No Voltage'
                voltages[volt] = voltages.get(volt, 0) + 1
            
            for volt, count in sorted(voltages.items()):
                print(f"  {volt}: {count}")
        
        print("="*60)
    
    def run(self, output_csv: str = None):
        """Main execution method"""
        if not self.load_qet_file():
            return False
        
        self.build_elements_map()
        self.link_terminals_to_elements()
        self.extract_conductors()
        
        if output_csv is None:
            # Generate output filename based on input filename
            base_name = os.path.splitext(os.path.basename(self.qet_file_path))[0]
            output_csv = f"{base_name}_conductors.csv"
            output_csv = os.path.join(os.path.dirname(self.qet_file_path), output_csv)
        
        self.export_to_csv(output_csv)
        self.print_summary()
        
        return True
    
    def link_terminals_to_elements(self):
        """Link terminal UUIDs to actual element instances"""
        print("Linking terminals to elements...")
        
        # For terminals that don't have element info yet, try to find them in conductors
        for folio_num, diagram in enumerate(self.root.findall('.//diagram'), 1):
            folio_order = diagram.get('order', str(folio_num))
            folio_title = diagram.get('title', f'Folio {folio_order}')
            
            for conductor in diagram.findall('.//conductor'):
                terminal1_uuid = conductor.get('terminal1', '')
                terminal2_uuid = conductor.get('terminal2', '')
                element1_uuid = conductor.get('element1', '')
                element2_uuid = conductor.get('element2', '')
                
                # Update terminal info with element references
                if terminal1_uuid and element1_uuid:
                    if terminal1_uuid in self.terminals_map:
                        element1_info = self.elements_map.get(element1_uuid, {})
                        self.terminals_map[terminal1_uuid].update({
                            'element_uuid': element1_uuid,
                            'element_label': element1_info.get('label', ''),
                            'folio': folio_order,
                            'folio_title': folio_title
                        })
                
                if terminal2_uuid and element2_uuid:
                    if terminal2_uuid in self.terminals_map:
                        element2_info = self.elements_map.get(element2_uuid, {})
                        self.terminals_map[terminal2_uuid].update({
                            'element_uuid': element2_uuid,
                            'element_label': element2_info.get('label', ''),
                            'folio': folio_order,
                            'folio_title': folio_title
                        })
        
        # Count terminals with valid element links
        linked_terminals = sum(1 for term in self.terminals_map.values() if term.get('element_uuid'))
        print(f"Linked {linked_terminals} terminals to elements")


def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python qet_conductor_extractor.py <qet_file> [output_csv]")
        print("Example: python qet_conductor_extractor.py CCASGEN00000018.qet")
        return
    
    qet_file = sys.argv[1]
    output_csv = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Check if file exists
    if not os.path.exists(qet_file):
        print(f"Error: QET file not found: {qet_file}")
        return
    
    print(f"Starting QET Conductor Extraction...")
    print(f"Input file: {qet_file}")
    
    extractor = QETConductorExtractor(qet_file)
    success = extractor.run(output_csv)
    
    if success:
        print(f"\nExtraction completed successfully!")
    else:
        print(f"\nExtraction failed!")


if __name__ == "__main__":
    main()
