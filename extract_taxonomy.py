import re
import pandas as pd
from typing import List, Dict
import json

class BISICDataExtractor:
    """Extract and organize BISIC classification data"""
    
    def __init__(self, text: str):
        self.text = text
        self.classifications = []
        
    def extract_divisions(self) -> List[Dict]:
        """Extract all divisions with their codes and descriptions"""
        divisions = []
        
        # Pattern for divisions like "Division 01: Crop and Animal Production..."
        pattern = r'Division\s+(\d+):\s+([^\n]+)'
        matches = re.finditer(pattern, self.text)
        
        for match in matches:
            divisions.append({
                'division_code': match.group(1),
                'division_name': match.group(2).strip(),
                'type': 'Division'
            })
        
        return divisions
    
    def extract_groups_and_classes(self) -> List[Dict]:
        """Extract groups and classes with their codes"""
        classifications = []
        
        # Pattern for codes like "0111 Growing of Cereals..."
        pattern = r'(\d{3,4})\s+([^\n]+?)(?:\n|$)'
        matches = re.finditer(pattern, self.text)
        
        for match in matches:
            code = match.group(1)
            description = match.group(2).strip()
            
            # Skip if it's just a page number or table of contents
            if len(description) < 10 or description.endswith('...'):
                continue
                
            classifications.append({
                'code': code,
                'description': description,
                'level': self._determine_level(code)
            })
        
        return classifications
    
    def _determine_level(self, code: str) -> str:
        """Determine if code is a group or class"""
        if len(code) == 3:
            return 'Group'
        elif len(code) == 4:
            return 'Class'
        return 'Unknown'
    
    def extract_sections(self) -> List[Dict]:
        """Extract main sections (e.g., AGRICULTURE, FORESTRY AND FISHING)"""
        sections = []
        
        # Pattern for all-caps section headers
        pattern = r'^([A-Z][A-Z\s,;&-]+)$'
        
        for line in self.text.split('\n'):
            line = line.strip()
            if len(line) > 15 and len(line) < 100 and line.isupper():
                # Filter out common headers/footers
                if not any(x in line for x in ['DECEMBER', 'BOTSWANA', 'CLASSIFICATION', 'PAGE']):
                    sections.append({
                        'section_name': line,
                        'type': 'Section'
                    })
        
        return sections
    
    def extract_detailed_descriptions(self) -> List[Dict]:
        """Extract detailed descriptions from the definitions section"""
        descriptions = []
        
        # Pattern for detailed class descriptions
        pattern = r'(\d{4})\s+([^:]+):\s*(.+?)(?=\n\d{4}\s+|\n\n[A-Z]|\Z)'
        matches = re.finditer(pattern, self.text, re.DOTALL)
        
        for match in matches:
            descriptions.append({
                'code': match.group(1),
                'title': match.group(2).strip(),
                'description': match.group(3).strip()[:500]  # Limit length
            })
        
        return descriptions
    
    def create_hierarchical_structure(self) -> Dict:
        """Create a hierarchical structure of the classification"""
        divisions = self.extract_divisions()
        classifications = self.extract_groups_and_classes()
        
        hierarchy = {}
        
        for div in divisions:
            div_code = div['division_code']
            hierarchy[div_code] = {
                'name': div['division_name'],
                'groups': {}
            }
        
        for cls in classifications:
            code = cls['code']
            div_code = code[:2].lstrip('0') or '0'
            
            if div_code in hierarchy:
                if len(code) == 3:
                    hierarchy[div_code]['groups'][code] = {
                        'name': cls['description'],
                        'classes': {}
                    }
                elif len(code) == 4:
                    group_code = code[:3]
                    if group_code in hierarchy[div_code]['groups']:
                        hierarchy[div_code]['groups'][group_code]['classes'][code] = {
                            'name': cls['description']
                        }
        
        return hierarchy
    
    def export_to_dataframes(self) -> Dict[str, pd.DataFrame]:
        """Export data to pandas DataFrames for easy analysis"""
        return {
            'divisions': pd.DataFrame(self.extract_divisions()),
            'classifications': pd.DataFrame(self.extract_groups_and_classes()),
            'sections': pd.DataFrame(self.extract_sections()),
            'descriptions': pd.DataFrame(self.extract_detailed_descriptions())
        }
    
    def export_to_csv(self, output_prefix: str = 'bisic'):
        """Export all data to CSV files"""
        dataframes = self.export_to_dataframes()
        
        for name, df in dataframes.items():
            if not df.empty:
                filename = f"{output_prefix}_{name}.csv"
                df.to_csv(filename, index=False)
                print(f"Exported {len(df)} records to {filename}")
    
    def export_to_json(self, filename: str = 'bisic_hierarchy.json'):
        """Export hierarchical structure to JSON"""
        hierarchy = self.create_hierarchical_structure()
        
        with open(filename, 'w') as f:
            json.dump(hierarchy, f, indent=2)
        
        print(f"Exported hierarchy to {filename}")
    
    def get_summary_statistics(self) -> Dict:
        """Get summary statistics about the classification"""
        dfs = self.export_to_dataframes()
        
        return {
            'total_divisions': len(dfs['divisions']),
            'total_classifications': len(dfs['classifications']),
            'total_groups': len(dfs['classifications'][dfs['classifications']['level'] == 'Group']),
            'total_classes': len(dfs['classifications'][dfs['classifications']['level'] == 'Class']),
            'total_sections': len(dfs['sections'])
        }


# Example usage
if __name__ == "__main__":
    # Read the document text (you would paste your document text here)
    with open('Botswana International Standard Industrial Classifications.pdf', 'r', encoding='utf-8') as f:
        document_text = f.read()
    
    # Create extractor instance
    extractor = BISICDataExtractor(document_text)
    
    # Get summary statistics
    stats = extractor.get_summary_statistics()
    print("\n=== BISIC Data Summary ===")
    for key, value in stats.items():
        print(f"{key}: {value}")
    
    # Export to CSV files
    print("\n=== Exporting to CSV ===")
    extractor.export_to_csv()
    
    # Export to JSON
    print("\n=== Exporting to JSON ===")
    extractor.export_to_json()
    
    # Display sample data
    print("\n=== Sample Divisions ===")
    dfs = extractor.export_to_dataframes()
    print(dfs['divisions'].head(10))
    
    print("\n=== Sample Classifications ===")
    print(dfs['classifications'].head(10))