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
- Starting Folio (the sheet the starting element sits on) and its title
- Ending Element UUID and Label
- Ending Terminal Name and UUID
- Ending Folio (the sheet the ending element sits on) and its title
- Folio Number (every sheet the wire runs through, once cross-folio runs are merged)
- Position in Folio (X, Y coordinates)
"""

import xml.etree.ElementTree as ET
import csv
import os
import re
import sys
from typing import Dict, List, Tuple, Optional

from qet_table_export import write_csv, write_xlsx


# A conductor endpoint is written by QET in one of two ways:
#   terminal1="{uuid}"  -> the uuid of a terminal in the element *definition*
#                          (shared by every instance of that element type), and
#                          element1="{uuid}" names the element instance.
#   terminal1="7"       -> the integer id="" of a <terminal> inside the element
#                          *instance*, unique only within its own folio, and no
#                          element1 attribute is written at all.
# Both must be handled or whole components silently vanish from the export.
UUID_RE = re.compile(r'^\{[0-9a-fA-F-]{36}\}$')

# Terminals are drawn with a short stalk; the definition stores the outer end of
# the stalk while an element instance stores the inner connection point. To match
# an instance terminal back to its named definition terminal we shift the
# definition point inward along the terminal's orientation before comparing.
TERMINAL_STALK = 4
INWARD_OFFSET = {'n': (0, 1), 's': (0, -1), 'e': (-1, 0), 'w': (1, 0)}

# The per-endpoint fields carried on every conductor, as "<start|end>_<field>"
ENDPOINT_FIELDS = ('element_uuid', 'element_label', 'terminal_name', 'terminal_uuid',
                   'element_type', 'element_position_x', 'element_position_y',
                   'folio', 'folio_title')

# An element definition declares itself a cross-folio reference through link_type.
# This is library-independent, unlike the symbol's path in the collection.
REPORT_LINK_TYPES = {'next_report', 'previous_report'}

# Output columns, and the conductor key backing each one, in order.
CSV_COLUMNS = (
    ('Text', 'text'),
    ('Function', 'function'),
    ('Voltage/Protocol', 'voltage_protocol'),
    ('Conductor Color', 'conductor_color'),
    ('Conductor Section', 'conductor_section'),
    ('Starting Element UUID', 'start_element_uuid'),
    ('Starting Element Label', 'start_element_label'),
    ('Starting Terminal Name', 'start_terminal_name'),
    ('Starting Terminal UUID', 'start_terminal_uuid'),
    ('Starting Folio', 'start_folio'),
    ('Starting Folio Title', 'start_folio_title'),
    ('Ending Element UUID', 'end_element_uuid'),
    ('Ending Element Label', 'end_element_label'),
    ('Ending Terminal Name', 'end_terminal_name'),
    ('Ending Terminal UUID', 'end_terminal_uuid'),
    ('Ending Folio', 'end_folio'),
    ('Ending Folio Title', 'end_folio_title'),
    ('Folio Number', 'folio'),
    ('Folio Title', 'folio_title'),
    ('Position X', 'position_x'),
    ('Position Y', 'position_y'),
    ('Start Element Type', 'start_element_type'),
    ('End Element Type', 'end_element_type'),
    ('Start Element Position X', 'start_element_position_x'),
    ('Start Element Position Y', 'start_element_position_y'),
    ('End Element Position X', 'end_element_position_x'),
    ('End Element Position Y', 'end_element_position_y'),
)
CSV_HEADERS = [header for header, _ in CSV_COLUMNS]
CSV_FIELDS = [field for _, field in CSV_COLUMNS]


def _as_float(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _rotate(x: float, y: float, quarter_turns: int) -> Tuple[float, float]:
    for _ in range(quarter_turns % 4):
        x, y = -y, x
    return x, y


def _greedy_match(points, candidates):
    """Match each point to a distinct candidate, nearest pairs first.

    Returns (matched candidate payloads, total distance, worst distance), or
    (None, ...) if there are not enough candidates to cover every point.
    """
    if len(candidates) < len(points):
        return None, 0.0, 0.0

    pairs = []
    for pi, (px, py) in enumerate(points):
        for ci, ((cx, cy), payload) in enumerate(candidates):
            pairs.append((((px - cx) ** 2 + (py - cy) ** 2) ** 0.5, pi, ci))
    pairs.sort()

    assigned = [None] * len(points)
    used_candidates = set()
    total = worst = 0.0
    remaining = len(points)
    for distance, pi, ci in pairs:
        if remaining == 0:
            break
        if assigned[pi] is not None or ci in used_candidates:
            continue
        assigned[pi] = candidates[ci][1]
        used_candidates.add(ci)
        total += distance
        worst = max(worst, distance)
        remaining -= 1

    if remaining:
        return None, 0.0, 0.0
    return assigned, total, worst


class QETConductorExtractor:
    def __init__(self, qet_file_path: str):
        self.qet_file_path = qet_file_path
        self.tree = None
        self.root = None
        self.elements_map = {}  # UUID -> element info
        self.terminals_map = {}  # UUID -> terminal info
        self.cross_folio_links = {}  # UUID -> UUID mapping for cross-folio connections
        self.conductors = []
        self.definitions = {}  # definition path -> list of definition terminal dicts
        self.def_terminal_names = {}  # definition terminal UUID -> terminal name
        self.terminal_index = {}  # (folio, instance terminal id) -> endpoint info
        self.unmerged_groups = []  # cross-folio runs without exactly two real ends
        self.write_xlsx = True  # also emit a workbook with text-typed cells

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
    
    def build_definitions_map(self):
        """Index the embedded element definitions in <collection> by their path.

        An element instance's type attribute ("embed://import/foo.elmt") maps to a
        definition path ("import/foo.elmt"), which is where terminal *names* and the
        link_type live. Basenames are not unique across categories, so the full path
        is used.
        """
        collection = self.root.find('.//collection')
        if collection is None:
            return

        def walk(node, prefix):
            for child in node:
                if child.tag == 'category':
                    walk(child, prefix + [child.get('name', '')])
                elif child.tag == 'element':
                    path = '/'.join(prefix + [child.get('name', '')])
                    terminals = []
                    for terminal in child.iter('terminal'):
                        if terminal.get('uuid') is None:
                            continue
                        info = {
                            'uuid': terminal.get('uuid'),
                            'name': terminal.get('name', '') or '',
                            'x': _as_float(terminal.get('x')),
                            'y': _as_float(terminal.get('y')),
                            'orientation': terminal.get('orientation', ''),
                            'type': terminal.get('type', ''),
                        }
                        terminals.append(info)
                        self.def_terminal_names[info['uuid']] = info['name']
                    link_type = ''
                    for definition in child.iter('definition'):
                        link_type = definition.get('link_type', '')
                        break
                    self.definitions[path] = {'terminals': terminals,
                                              'link_type': link_type}

        walk(collection, [])
        print(f"Indexed {len(self.definitions)} element definitions "
              f"({len(self.def_terminal_names)} named terminals)")

    def build_elements_map(self):
        """Build a mapping of element UUIDs to element information"""
        print("Building elements map...")

        # Terminal names come from the embedded definitions, so index those first
        self.build_definitions_map()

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

                    label = self._element_label(element)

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

                    # Instance terminals carry an integer id="" that is unique only
                    # within this folio, so the index must be keyed per folio.
                    instance_terminals = element.findall('.//terminal')
                    names = self._match_instance_terminal_names(element, instance_terminals)

                    for terminal, term_name in zip(instance_terminals, names):
                        term_id = terminal.get('uuid') or terminal.get('id')
                        if not term_id:
                            continue
                        info = {
                            'uuid': term_id,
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
                        self.terminal_index[(folio_order, term_id)] = info
                        # Kept for the summary counts the GUIs read; ambiguous for
                        # integer ids, so endpoint resolution uses terminal_index.
                        self.terminals_map.setdefault(term_id, info)

        print(f"Found {len(self.elements_map)} elements and "
              f"{len(self.terminal_index)} instance terminals")

    @staticmethod
    def _element_label(element) -> str:
        """Read an element instance's label from wherever QET happens to store it."""
        label_elem = element.find('./elementInformations/elementInformation[@name="label"]')
        if label_elem is None:
            label_elem = element.find('.//elementInformation[@name="label"]')
        if label_elem is not None and label_elem.text:
            return label_elem.text.strip()

        # Fall back to the dynamic text bound to the label field
        for dynamic_text in element.findall('.//dynamic_elmt_text'):
            info_name = dynamic_text.find('info_name')
            if info_name is not None and (info_name.text or '') == 'label':
                text_elem = dynamic_text.find('text')
                if text_elem is not None and text_elem.text:
                    return text_elem.text.strip()
        return ""

    def _definition_for(self, element) -> Dict:
        """The embedded definition for an element instance, via its type attribute."""
        path = element.get('type', '').replace('embed://', '')
        return self.definitions.get(path, {})

    def is_folio_reference(self, element) -> bool:
        """Is this element a cross-folio reference (a going/coming arrow)?

        The definition's link_type is the authoritative marker and is independent of
        which library the symbol came from. Matching on the type path instead breaks
        as soon as a project uses its own symbol library: an IEC library storing the
        arrows at "UltraLight_IEC/02going_arrow.elmt" has no "folio_referencing" in
        the path, so every cross-folio wire stops dead at the arrow.
        """
        link_type = self._definition_for(element).get('link_type', '')
        if link_type in REPORT_LINK_TYPES:
            return True

        # Fall back to naming for projects whose definitions are not embedded
        element_type = element.get('type', '')
        basename = element_type.rsplit('/', 1)[-1]
        return ('folio_referencing' in element_type
                or 'going_arrow' in basename or 'coming_arrow' in basename)

    def _match_instance_terminal_names(self, element, instance_terminals) -> List[str]:
        """Recover terminal names for an element instance.

        Instance terminals store only x/y/id, never a name. The names live in the
        definition, in a different order, offset by the terminal stalk length and
        rotated by the instance's orientation. Rather than assume QET's rotation
        convention, try all four rotations and keep the one that yields the best
        one-to-one match; give up (blank names) instead of guessing wrong.
        """
        def_terminals = self._definition_for(element).get('terminals', [])
        if not def_terminals or len(instance_terminals) == 0:
            return [''] * len(instance_terminals)

        points = [(_as_float(t.get('x')), _as_float(t.get('y'))) for t in instance_terminals]

        best = None
        for use_stalk in (True, False):
            for rotation in range(4):
                candidates = []
                for dt in def_terminals:
                    dx, dy = dt['x'], dt['y']
                    if use_stalk:
                        ox, oy = INWARD_OFFSET.get(dt['orientation'], (0, 0))
                        dx += ox * TERMINAL_STALK
                        dy += oy * TERMINAL_STALK
                    candidates.append((_rotate(dx, dy, rotation), dt))

                assigned, total, worst = _greedy_match(points, candidates)
                if assigned is None:
                    continue
                score = (worst, total)
                if best is None or score < best[0]:
                    best = (score, assigned)

        # Require every instance terminal to sit within a small radius of a distinct
        # definition terminal; otherwise the mapping is not trustworthy.
        if best is None or best[0][0] > TERMINAL_STALK * 1.5:
            return [''] * len(instance_terminals)
        return [dt['name'] for dt in best[1]]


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
        
        # Position
        x = conductor_elem.get('x', '0')
        y = conductor_elem.get('y', '0')

        start = self.resolve_endpoint(conductor_elem, folio_order, '1')
        end = self.resolve_endpoint(conductor_elem, folio_order, '2')

        return {
            'text': num,
            'function': function,
            'voltage_protocol': tension_protocol,
            'conductor_color': conductor_color,
            'conductor_section': conductor_section,
            'start_element_uuid': start['element_uuid'],
            'start_element_label': start['element_label'],
            'start_terminal_name': start['terminal_name'],
            'start_terminal_uuid': start['terminal_ref'],
            'start_folio': start['element_folio'],
            'start_folio_title': start['element_folio_title'],
            'end_element_uuid': end['element_uuid'],
            'end_element_label': end['element_label'],
            'end_terminal_name': end['terminal_name'],
            'end_terminal_uuid': end['terminal_ref'],
            'end_folio': end['element_folio'],
            'end_folio_title': end['element_folio_title'],
            'folio': folio_order,
            'folio_title': folio_title,
            'position_x': x,
            'position_y': y,
            'start_element_type': start['element_type'],
            'end_element_type': end['element_type'],
            'start_element_position_x': start['element_x'],
            'start_element_position_y': start['element_y'],
            'end_element_position_x': end['element_x'],
            'end_element_position_y': end['element_y']
        }

    def resolve_endpoint(self, conductor_elem, folio_order: str, side: str) -> Dict:
        """Resolve one end of a conductor to its element and terminal.

        Handles both endpoint encodings QET emits. When element{side} is absent the
        endpoint is an integer instance-terminal id, which is resolved through the
        owning element in the *same folio* -- these ids repeat across folios, so a
        global lookup silently attributes wires to the wrong component.
        """
        terminal_ref = conductor_elem.get(f'terminal{side}', '') or ''
        element_uuid = conductor_elem.get(f'element{side}', '') or ''
        terminal_name = conductor_elem.get(f'terminalname{side}', '') or ''

        # The instance terminal behind this endpoint, if it is an integer id
        instance_terminal = {}
        if terminal_ref and not UUID_RE.match(terminal_ref):
            instance_terminal = self.terminal_index.get((folio_order, terminal_ref), {})
            if not element_uuid:
                element_uuid = instance_terminal.get('element_uuid', '')

        element_info = self.elements_map.get(element_uuid, {})

        # Prefer the label cached on the conductor, then the element's own label
        element_label = (conductor_elem.get(f'element{side}_label', '') or '').strip()
        if not element_label:
            element_label = element_info.get('label', '') or instance_terminal.get('element_label', '')

        # Terminal name: the conductor's cached name, then the definition terminal
        # it points at, then the name recovered for the instance terminal.
        if not terminal_name:
            terminal_name = self.def_terminal_names.get(terminal_ref, '')
        if not terminal_name:
            terminal_name = instance_terminal.get('name', '')

        return {
            'element_uuid': element_uuid,
            'element_label': element_label,
            'element_type': element_info.get('type', ''),
            'element_x': element_info.get('x', ''),
            'element_y': element_info.get('y', ''),
            'element_folio': element_info.get('folio', ''),
            'element_folio_title': element_info.get('folio_title', ''),
            'terminal_ref': terminal_ref,
            'terminal_name': terminal_name,
        }

    def build_rows(self) -> List[List[str]]:
        """Every conductor as a list of values, in CSV_HEADERS order."""
        rows = []
        for conductor in self.conductors:
            rows.append([conductor[key] for key in CSV_FIELDS])
        return rows

    def export_to_csv(self, output_file: str):
        """Export conductor data to CSV file (literal values, UTF-8 with BOM)."""
        print(f"Exporting to CSV: {output_file}")

        if not self.conductors:
            print("No conductors found to export")
            return

        write_csv(output_file, CSV_HEADERS, self.build_rows())

    def export_to_xlsx(self, output_file: str):
        """Export to a workbook with every cell explicitly typed as text."""
        if not self.conductors:
            return

        print(f"Exporting to XLSX: {output_file}")
        write_xlsx(output_file, CSV_HEADERS, self.build_rows(), sheet_title='Conductors')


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
    
    def build_cross_folio_links(self):
        """Build mapping of cross-folio element connections"""
        print("Building cross-folio links...")
        
        # Find all going and coming arrows with their links
        arrows = 0
        dangling = 0
        for diagram in self.root.findall('.//diagram'):
            for element in diagram.findall('.//element'):
                uuid = element.get('uuid')

                if not self.is_folio_reference(element):
                    continue
                arrows += 1

                # Find the linked UUID
                link_elem = element.find('.//link_uuid')
                if link_elem is not None and link_elem.get('uuid'):
                    linked_uuid = link_elem.get('uuid')
                    # Create bidirectional mapping
                    self.cross_folio_links[uuid] = linked_uuid
                    self.cross_folio_links[linked_uuid] = uuid
                else:
                    dangling += 1

        print(f"Found {arrows} folio-reference arrows, "
              f"{len(self.cross_folio_links) // 2} cross-folio link pairs")
        if dangling:
            print(f"WARNING: {dangling} folio arrow(s) have no link target; wires "
                  f"through them cannot be joined to their far end")
    
    def merge_cross_folio_conductors(self):
        """Merge conductors that are connected across folios"""
        print("Merging cross-folio conductors...")
        
        # Group conductors by their cross-folio connections
        conductor_groups = []
        processed_conductors = set()
        
        for i, conductor in enumerate(self.conductors):
            if i in processed_conductors:
                continue
                
            # Start a new group with this conductor
            conductor_group = [conductor]
            processed_conductors.add(i)
            
            # Check if this conductor connects to cross-folio elements
            start_uuid = conductor.get('start_element_uuid')
            end_uuid = conductor.get('end_element_uuid')
            
            # Find conductors that continue this one across folios
            self._find_continuing_conductors(conductor, conductor_group, processed_conductors)
            
            conductor_groups.append(conductor_group)
        
        # Replace conductors list with merged conductors
        merged_conductors = []
        for group in conductor_groups:
            if len(group) == 1:
                # Single conductor, no merging needed
                merged_conductors.append(group[0])
            else:
                # Merge multiple conductors into one continuous conductor
                merged_conductor = self._merge_conductor_group(group)
                merged_conductors.append(merged_conductor)
        
        original_count = len(self.conductors)
        self.conductors = merged_conductors
        merged_count = len(self.conductors)
        
        print(f"Merged {original_count} conductors into {merged_count} continuous conductors")

        if self.unmerged_groups:
            print(f"WARNING: {len(self.unmerged_groups)} cross-folio run(s) did not "
                  f"have exactly two real endpoints; their endpoints are unchanged:")
            for text, count in self.unmerged_groups[:10]:
                print(f"  {text or '(unnamed)'}: {count} non-arrow endpoint(s)")
    
    def _find_continuing_conductors(self, current_conductor, conductor_group, processed_conductors):
        """Recursively find conductors that continue the current one across folios"""
        current_start = current_conductor.get('start_element_uuid')
        current_end = current_conductor.get('end_element_uuid')
        
        # Check if either end connects to a cross-folio element
        for link_uuid in [current_start, current_end]:
            if link_uuid in self.cross_folio_links:
                linked_uuid = self.cross_folio_links[link_uuid]
                
                # Find conductors that connect to the linked element
                for i, other_conductor in enumerate(self.conductors):
                    if i in processed_conductors:
                        continue
                        
                    other_start = other_conductor.get('start_element_uuid')
                    other_end = other_conductor.get('end_element_uuid')
                    
                    # Check if this conductor connects to the linked cross-folio element
                    if linked_uuid in [other_start, other_end]:
                        conductor_group.append(other_conductor)
                        processed_conductors.add(i)
                        
                        # Recursively find more continuing conductors
                        self._find_continuing_conductors(other_conductor, conductor_group, processed_conductors)
                        break
    
    def _merge_conductor_group(self, conductor_group):
        """Merge a group of conductors into one continuous conductor"""
        # Use the first conductor as the base
        merged = conductor_group[0].copy()
        
        # Find the two real ends of the continuous run. "start" and "end" only
        # record which attribute slot QET used, not a direction, so searching for
        # the first conductor with a non-arrow *start* fails whenever both real
        # ends happen to sit in element2 slots -- the merged wire then reports a
        # folio-reference arrow as one of its endpoints, on the wrong sheet.
        # Instead, collect every endpoint in the group and keep the ones that are
        # not folio-reference arrows: those are the extremities of the run.
        extremities = []
        for conductor in conductor_group:
            for side in ('start', 'end'):
                element_uuid = conductor.get(f'{side}_element_uuid')
                if not element_uuid or element_uuid in self.cross_folio_links:
                    continue
                endpoint = {field: conductor[f'{side}_{field}'] for field in ENDPOINT_FIELDS}
                if endpoint not in extremities:
                    extremities.append(endpoint)

        if len(extremities) == 2:
            for side, endpoint in zip(('start', 'end'), extremities):
                merged.update({f'{side}_{field}': value
                               for field, value in endpoint.items()})
        else:
            # Not a simple two-ended run (a stub, a tee, or an unresolved chain);
            # leave the base conductor's endpoints rather than invent a pairing.
            self.unmerged_groups.append((merged.get('text', ''), len(extremities)))


        # Combine text information, prioritizing non-empty values. Keep first-seen
        # order rather than set() order, which varies between runs with Python's
        # string hash randomisation and makes every re-export a spurious diff.
        for field in ['text', 'function', 'voltage_protocol', 'conductor_color', 'conductor_section']:
            values = [c.get(field, '') for c in conductor_group if c.get(field, '')]
            if values:
                unique_values = list(dict.fromkeys(values))
                merged[field] = ' / '.join(unique_values)
        
        # Collect all folios this conductor spans
        folios = []
        for conductor in conductor_group:
            folio = conductor.get('folio', '')
            if folio and folio not in folios:
                folios.append(folio)
        
        if len(folios) > 1:
            merged['folio'] = ', '.join(sorted(folios))
            merged['folio_title'] = f"Spans folios {merged['folio']}"
        
        return merged

    def run(self, output_csv: str = None):
        """Main execution method"""
        if not self.load_qet_file():
            return False
        
        self.build_elements_map()
        self.build_cross_folio_links()
        self.extract_conductors()
        self.report_unresolved_endpoints()
        self.merge_cross_folio_conductors()
        self.report_incomplete_folio_runs()
        
        if output_csv is None:
            # Generate output filename based on input filename
            base_name = os.path.splitext(os.path.basename(self.qet_file_path))[0]
            output_csv = f"{base_name}_conductors.csv"
            output_csv = os.path.join(os.path.dirname(self.qet_file_path), output_csv)
        
        self.export_to_csv(output_csv)
        if self.write_xlsx:
            self.export_to_xlsx(os.path.splitext(output_csv)[0] + '.xlsx')
        self.print_summary()
        
        return True
    
    def report_incomplete_folio_runs(self):
        """Report wires that still end on a folio arrow after merging.

        This means the arrow's partner on the other sheet has nothing wired to it,
        so the wire really does stop at the folio boundary -- a gap in the drawing
        rather than a gap in this script.
        """
        stranded = []
        for conductor in self.conductors:
            for side in ('start', 'end'):
                if conductor[f'{side}_element_uuid'] in self.cross_folio_links:
                    stranded.append((conductor['text'], conductor[f'{side}_folio'],
                                     conductor[f'{side}_element_label'], side))

        if not stranded:
            return
        print(f"WARNING: {len(stranded)} wire end(s) stop at a folio reference whose "
              f"partner has no conductor attached (check the drawing):")
        for text, folio, label, side in stranded[:20]:
            print(f"  {text or '(unnamed)'}: {side} stops on folio {folio} "
                  f"at cross-reference {label!r}")

    def report_unresolved_endpoints(self):
        """Warn about conductor ends that could not be traced to a component.

        Silence here is what let eight relays disappear from the export, so any
        endpoint that still has no element is called out explicitly.
        """
        unresolved = []
        for conductor in self.conductors:
            for side in ('start', 'end'):
                if not conductor[f'{side}_element_uuid']:
                    unresolved.append((conductor['text'], conductor['folio'], side,
                                       conductor[f'{side}_terminal_uuid']))

        if not unresolved:
            print("All conductor endpoints resolved to elements")
            return

        print(f"WARNING: {len(unresolved)} conductor endpoint(s) could not be "
              f"traced to an element:")
        for text, folio, side, ref in unresolved[:20]:
            print(f"  conductor {text or '(unnamed)'} folio {folio}: "
                  f"{side} terminal {ref or '(none)'}")
        if len(unresolved) > 20:
            print(f"  ... and {len(unresolved) - 20} more")


def main():
    """Main function"""
    args = [a for a in sys.argv[1:] if a != '--no-xlsx']
    write_xlsx = '--no-xlsx' not in sys.argv[1:]

    if not args:
        print("Usage: python qet_conductor_extractor.py <qet_file> [output_csv] [--no-xlsx]")
        print("Example: python qet_conductor_extractor.py CCASGEN00000018.qet")
        print("  Writes both a .csv (literal values, UTF-8 with BOM) and a .xlsx")
        print("  whose cells are typed as text, so Excel shows '-XD1' rather than")
        print("  evaluating it as the formula =-XD1.")
        print("  --no-xlsx  write only the .csv")
        return

    qet_file = args[0]
    output_csv = args[1] if len(args) > 1 else None

    # Check if file exists
    if not os.path.exists(qet_file):
        print(f"Error: QET file not found: {qet_file}")
        return

    print(f"Starting QET Conductor Extraction...")
    print(f"Input file: {qet_file}")

    extractor = QETConductorExtractor(qet_file)
    extractor.write_xlsx = write_xlsx
    success = extractor.run(output_csv)
    
    if success:
        print(f"\nExtraction completed successfully!")
    else:
        print(f"\nExtraction failed!")


if __name__ == "__main__":
    main()
