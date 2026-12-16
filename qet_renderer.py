#!/usr/bin/env python3
"""
QET File Renderer - A web-based viewer for QElectroTech (.qet) files
Renders electrical schematics from QET XML format in a web browser
"""

from flask import Flask, render_template, jsonify, request
import xml.etree.ElementTree as ET
import json
import os
import re
from pathlib import Path

app = Flask(__name__)

class QETRenderer:
    def __init__(self, qet_file_path):
        self.qet_file_path = qet_file_path
        self.project_data = None
        self.diagrams = []
        self.parse_qet_file()
    
    def parse_qet_file(self):
        """Parse the QET XML file and extract diagram information"""
        try:
            tree = ET.parse(self.qet_file_path)
            root = tree.getroot()
            
            # Extract project information
            self.project_data = {
                'title': root.get('title', 'Untitled Project'),
                'version': root.get('version', 'Unknown'),
                'diagrams': []
            }
            
            # Find all diagrams
            for diagram in root.findall('.//diagram'):
                diagram_info = self.parse_diagram(diagram)
                if diagram_info:
                    self.project_data['diagrams'].append(diagram_info)
                    
        except ET.ParseError as e:
            print(f"Error parsing QET file: {e}")
        except Exception as e:
            print(f"Unexpected error: {e}")
    
    def parse_diagram(self, diagram_element):
        """Extract information from a single diagram"""
        diagram_data = {
            'title': diagram_element.get('title', 'Untitled Diagram'),
            'author': diagram_element.get('author', 'Unknown'),
            'date': diagram_element.get('date', ''),
            'order': int(diagram_element.get('order', 0)),
            'width': int(diagram_element.get('cols', 17)) * int(diagram_element.get('colsize', 60)),
            'height': int(diagram_element.get('rows', 8)) * int(diagram_element.get('rowsize', 80)),
            'cols': int(diagram_element.get('cols', 17)),
            'rows': int(diagram_element.get('rows', 8)),
            'colsize': int(diagram_element.get('colsize', 60)),
            'rowsize': int(diagram_element.get('rowsize', 80)),
            'elements': [],
            'conductors': [],
            'texts': []
        }
        
        # Parse elements
        elements = diagram_element.find('elements')
        if elements is not None:
            for element in elements.findall('element'):
                try:
                    element_data = self.parse_element(element)
                    if element_data:
                        diagram_data['elements'].append(element_data)
                except Exception as e:
                    print(f"Warning: Could not parse element: {e}")
                    continue
        
        # Parse conductors (connections)
        conductors = diagram_element.find('conductors')
        if conductors is not None:
            for conductor in conductors.findall('conductor'):
                conductor_data = self.parse_conductor(conductor)
                if conductor_data:
                    diagram_data['conductors'].append(conductor_data)
        
        return diagram_data
    
    def parse_element(self, element):
        """Parse an individual element (component)"""
        try:
            element_data = {
                'type': element.get('type', ''),
                'x': float(element.get('x', 0)),
                'y': float(element.get('y', 0)),
                'orientation': int(element.get('orientation', 0)),
                'uuid': element.get('uuid', ''),
                'prefix': element.get('prefix', ''),
                'terminals': [],
                'texts': [],
                'label': ''
            }
            
            # Parse terminals
            terminals = element.find('terminals')
            if terminals is not None:
                for terminal in terminals.findall('terminal'):
                    terminal_data = {
                        'id': terminal.get('id', ''),
                        'x': float(terminal.get('x', 0)),
                        'y': float(terminal.get('y', 0)),
                        'orientation': int(terminal.get('orientation', 0))
                    }
                    element_data['terminals'].append(terminal_data)
            
            # Parse dynamic texts (labels)
            dynamic_texts = element.find('dynamic_texts')
            if dynamic_texts is not None:
                for text_elem in dynamic_texts.findall('dynamic_elmt_text'):
                    text_content = text_elem.find('text')
                    if text_content is not None and text_content.text:
                        element_data['texts'].append({
                            'text': text_content.text,
                            'x': float(text_elem.get('x', 0)),
                            'y': float(text_elem.get('y', 0)),
                            'rotation': float(text_elem.get('rotation', 0))
                        })
                        if not element_data['label']:  # Use first text as label
                            element_data['label'] = text_content.text
            
            return element_data
            
        except Exception as e:
            print(f"Error parsing element: {e}")
            return None
    
    def parse_conductor(self, conductor):
        """Parse a conductor (wire/connection)"""
        conductor_data = {
            'terminal1': conductor.get('terminal1', ''),
            'terminal2': conductor.get('terminal2', ''),
            'type': conductor.get('type', 'simple'),
            'function': conductor.get('function', ''),
            'tension_protocol': conductor.get('tension_protocol', ''),
            'color': conductor.get('color', '#000000'),
            'sections': []
        }
        
        # Parse conductor segments
        for segment in conductor.findall('segment'):
            segment_data = {
                'length': float(segment.get('length', 0)),
                'orientation': segment.get('orientation', 'horizontal')
            }
            conductor_data['sections'].append(segment_data)
        
        return conductor_data
    
    def get_project_data(self):
        """Return the parsed project data"""
        return self.project_data

# Global renderer instance
renderer = None

@app.route('/')
def index():
    """Main page showing project overview"""
    if not renderer or not renderer.project_data:
        return "Error: Could not load QET file", 500
    
    return render_template('index.html', project=renderer.project_data)

@app.route('/diagram/<int:diagram_id>')
def view_diagram(diagram_id):
    """View a specific diagram"""
    if not renderer or not renderer.project_data:
        return "Error: Could not load QET file", 500
    
    diagrams = renderer.project_data.get('diagrams', [])
    diagram = None
    
    for d in diagrams:
        if d.get('order') == diagram_id:
            diagram = d
            break
    
    if not diagram:
        return f"Diagram {diagram_id} not found", 404
    
    return render_template('diagram.html', diagram=diagram, project=renderer.project_data)

@app.route('/api/project')
def api_project():
    """API endpoint to get project data as JSON"""
    if not renderer:
        return jsonify({'error': 'No QET file loaded'}), 500
    
    return jsonify(renderer.get_project_data())

@app.route('/api/diagram/<int:diagram_id>')
def api_diagram(diagram_id):
    """API endpoint to get specific diagram data"""
    if not renderer or not renderer.project_data:
        return jsonify({'error': 'No QET file loaded'}), 500
    
    diagrams = renderer.project_data.get('diagrams', [])
    for diagram in diagrams:
        if diagram.get('order') == diagram_id:
            return jsonify(diagram)
    
    return jsonify({'error': f'Diagram {diagram_id} not found'}), 404

def create_templates():
    """Create HTML templates for the web interface"""
    templates_dir = Path('templates')
    templates_dir.mkdir(exist_ok=True)
    
    # Main index template
    index_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QET Renderer - {{ project.title }}</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .header {
            border-bottom: 2px solid #3498db;
            padding-bottom: 20px;
            margin-bottom: 20px;
        }
        .project-title {
            color: #2c3e50;
            margin: 0;
        }
        .project-info {
            color: #7f8c8d;
            margin: 5px 0;
        }
        .diagram-list {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }
        .diagram-card {
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 20px;
            background: #fafafa;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .diagram-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(0,0,0,0.15);
        }
        .diagram-title {
            color: #2c3e50;
            margin: 0 0 10px 0;
            font-size: 1.2em;
        }
        .diagram-info {
            color: #7f8c8d;
            font-size: 0.9em;
            margin: 5px 0;
        }
        .view-button {
            display: inline-block;
            background: #3498db;
            color: white;
            padding: 10px 20px;
            text-decoration: none;
            border-radius: 5px;
            margin-top: 10px;
            transition: background 0.2s;
        }
        .view-button:hover {
            background: #2980b9;
        }
        .stats {
            display: flex;
            gap: 20px;
            margin-top: 10px;
        }
        .stat {
            background: #ecf0f1;
            padding: 5px 10px;
            border-radius: 3px;
            font-size: 0.8em;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1 class="project-title">{{ project.title }}</h1>
            <div class="project-info">Version: {{ project.version }}</div>
            <div class="project-info">Diagrams: {{ project.diagrams|length }}</div>
        </div>
        
        <div class="diagram-list">
            {% for diagram in project.diagrams %}
            <div class="diagram-card">
                <h3 class="diagram-title">{{ diagram.title }}</h3>
                <div class="diagram-info">Author: {{ diagram.author }}</div>
                <div class="diagram-info">Date: {{ diagram.date }}</div>
                <div class="diagram-info">Page {{ diagram.order }}</div>
                
                <div class="stats">
                    <div class="stat">{{ diagram.elements|length }} Elements</div>
                    <div class="stat">{{ diagram.conductors|length }} Conductors</div>
                    <div class="stat">{{ diagram.cols }}×{{ diagram.rows }} Grid</div>
                </div>
                
                <a href="/diagram/{{ diagram.order }}" class="view-button">View Diagram</a>
            </div>
            {% endfor %}
        </div>
    </div>
</body>
</html>"""
    
    # Diagram view template
    diagram_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ diagram.title }} - {{ project.title }}</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .header {
            padding: 20px;
            border-bottom: 2px solid #3498db;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .header-left h1 {
            margin: 0;
            color: #2c3e50;
        }
        .header-info {
            color: #7f8c8d;
            font-size: 0.9em;
        }
        .back-button {
            background: #95a5a6;
            color: white;
            padding: 10px 20px;
            text-decoration: none;
            border-radius: 5px;
        }
        .back-button:hover {
            background: #7f8c8d;
        }
        .diagram-container {
            position: relative;
            overflow: auto;
            max-height: 80vh;
            background: #ffffff;
        }
        .diagram-svg {
            display: block;
            margin: 20px auto;
            border: 1px solid #ddd;
            background: white;
        }
        .grid-line {
            stroke: #e0e0e0;
            stroke-width: 0.5;
        }
        .element {
            fill: #3498db;
            stroke: #2c3e50;
            stroke-width: 2;
        }
        .element-text {
            font-family: Arial, sans-serif;
            font-size: 10px;
            fill: #2c3e50;
            text-anchor: middle;
        }
        .conductor {
            stroke: #e74c3c;
            stroke-width: 2;
            fill: none;
        }
        .terminal {
            fill: #f39c12;
            stroke: #d68910;
            stroke-width: 1;
        }
        .info-panel {
            position: fixed;
            top: 20px;
            right: 20px;
            background: rgba(255,255,255,0.95);
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.2);
            max-width: 300px;
            font-size: 0.9em;
        }
        .info-panel h3 {
            margin: 0 0 10px 0;
            color: #2c3e50;
        }
        .info-item {
            margin: 5px 0;
            color: #34495e;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="header-left">
                <h1>{{ diagram.title }}</h1>
                <div class="header-info">
                    Author: {{ diagram.author }} | Date: {{ diagram.date }} | Page {{ diagram.order }}
                </div>
            </div>
            <a href="/" class="back-button">← Back to Project</a>
        </div>
        
        <div class="diagram-container">
            <svg class="diagram-svg" width="{{ diagram.width }}" height="{{ diagram.height }}" viewBox="0 0 {{ diagram.width }} {{ diagram.height }}">
                <!-- Grid -->
                {% for i in range(0, diagram.cols + 1) %}
                <line class="grid-line" x1="{{ i * diagram.colsize }}" y1="0" x2="{{ i * diagram.colsize }}" y2="{{ diagram.height }}"/>
                {% endfor %}
                {% for i in range(0, diagram.rows + 1) %}
                <line class="grid-line" x1="0" y1="{{ i * diagram.rowsize }}" x2="{{ diagram.width }}" y2="{{ i * diagram.rowsize }}"/>
                {% endfor %}
                
                <!-- Elements -->
                {% for element in diagram.elements %}
                <g class="element-group">
                    <!-- Element representation (simplified rectangle) -->
                    <rect class="element" x="{{ element.x - 15 }}" y="{{ element.y - 10 }}" width="30" height="20" rx="3"/>
                    
                    <!-- Element terminals -->
                    {% for terminal in element.terminals %}
                    <circle class="terminal" cx="{{ element.x + terminal.x }}" cy="{{ element.y + terminal.y }}" r="3"/>
                    {% endfor %}
                    
                    <!-- Element text/label -->
                    {% if element.label %}
                    <text class="element-text" x="{{ element.x }}" y="{{ element.y - 15 }}">{{ element.label }}</text>
                    {% endif %}
                    
                    <!-- Additional texts -->
                    {% for text in element.texts %}
                    <text class="element-text" x="{{ element.x + text.x }}" y="{{ element.y + text.y }}" transform="rotate({{ text.rotation }}, {{ element.x + text.x }}, {{ element.y + text.y }})">{{ text.text }}</text>
                    {% endfor %}
                </g>
                {% endfor %}
                
                <!-- Conductors (simplified as straight lines for now) -->
                {% for conductor in diagram.conductors %}
                <line class="conductor" x1="100" y1="100" x2="200" y2="150"/>
                {% endfor %}
            </svg>
        </div>
    </div>
    
    <div class="info-panel">
        <h3>Diagram Info</h3>
        <div class="info-item"><strong>Elements:</strong> {{ diagram.elements|length }}</div>
        <div class="info-item"><strong>Conductors:</strong> {{ diagram.conductors|length }}</div>
        <div class="info-item"><strong>Grid:</strong> {{ diagram.cols }}×{{ diagram.rows }}</div>
        <div class="info-item"><strong>Size:</strong> {{ diagram.width }}×{{ diagram.height }}px</div>
    </div>
</body>
</html>"""
    
    # Write templates
    with open(templates_dir / 'index.html', 'w', encoding='utf-8') as f:
        f.write(index_html)
    
    with open(templates_dir / 'diagram.html', 'w', encoding='utf-8') as f:
        f.write(diagram_html)

def main():
    global renderer
    
    # Create templates
    create_templates()
    
    # Find QET file in current directory
    qet_files = list(Path('.').glob('*.qet'))
    if not qet_files:
        print("No .qet files found in current directory")
        return
    
    qet_file = qet_files[0]  # Use first QET file found
    print(f"Loading QET file: {qet_file}")
    
    # Initialize renderer
    renderer = QETRenderer(qet_file)
    
    if not renderer.project_data:
        print("Failed to parse QET file")
        return
    
    print(f"Loaded project: {renderer.project_data['title']}")
    print(f"Found {len(renderer.project_data['diagrams'])} diagrams")
    
    # Start Flask server
    print("\nStarting QET Renderer Server...")
    print("Open your web browser and go to: http://localhost:5000")
    print("Press Ctrl+C to stop the server")
    
    app.run(host='0.0.0.0', port=5000, debug=True)

if __name__ == '__main__':
    main()
