#!/usr/bin/env python3
"""
JLCPCB BOM Validation Tool
Validates parts availability against inventory, orders, and other sources

Usage:
    python bom_validate.py                                   # Use default files
    python bom_validate.py --summary                         # Summary only
    python bom_validate.py --bom file1.csv --bom file2.csv   # Multiple BOMs
    python bom_validate.py --inventory custom_inventory.xlsx # Custom inventory
"""

import argparse
import json
import os
import sys
import pandas as pd
from typing import Dict, List, Optional, Tuple


class BOMValidator:
    """Clean BOM validation tool with flexible file handling"""
    
    def __init__(self, file_paths: dict = None, manufacturing_qty: dict = None):
        self.file_paths = file_paths or {}
        self.manufacturing_qty = manufacturing_qty or {}
        self.requirements = {}
        self.validated_parts = []
        self.shortage_parts = []
        self.at_risk_parts = []
        
        # Load configuration
        self.orders = self._load_orders()
        self.substitutions = self._load_substitutions()
        self.status_groups = {
            'validated': ['Complete', 'Separately Ordered'],
            'at_risk': ['Reviewing', 'Awaiting Quote'], 
            'shortage': ['Not Found', 'Missing']
        }
        
        # Load and process data
        self._load_data()
        self._calculate_requirements()
    
    def _load_data(self):
        """Load BOM and inventory data"""
        try:
            # Load BOM files
            self.boms = {}
            if 'bom_files' in self.file_paths:
                # Multiple BOM files
                for i, bom_file in enumerate(self.file_paths['bom_files'], 1):
                    self.boms[f'bom{i}'] = pd.read_csv(bom_file)
            else:
                # Default or legacy structure
                magnet_path = self.file_paths.get('magnet_bom', '../manufacturing/magnet-v1.1/BOM-magnet_revised20250626.csv')
                pellet_path = self.file_paths.get('pellet_bom', '../manufacturing/pellet-v1.2/BOM-pellet.csv')
                self.boms['magnet'] = pd.read_csv(magnet_path)
                self.boms['pellet'] = pd.read_csv(pellet_path)
            
            # Load inventory
            inventory_path = self.file_paths.get('inventory', '../Parts Inventory on JLCPCB.xlsx')
            self.inventory = pd.read_excel(inventory_path, engine='openpyxl')
            
        except Exception as e:
            print(f"Error loading data files: {e}")
            sys.exit(1)
    
    def _calculate_requirements(self):
        """Calculate total component requirements from all BOMs"""
        for bom_name, bom_df in self.boms.items():
            board_qty = self.manufacturing_qty.get(f'{bom_name}_boards', 20)
            
            for _, row in bom_df.iterrows():
                part = str(row['LCSC'])
                qty_per_board = int(row['Quantity'])
                total_needed = qty_per_board * board_qty
                
                if part in self.requirements:
                    self.requirements[part][f'{bom_name}_qty'] = total_needed
                    self.requirements[part]['total_needed'] += total_needed
                else:
                    self.requirements[part] = {
                        'total_needed': total_needed,
                        'component': row.get('Comment', ''),
                        'designator': row.get('Designator', ''),
                        'footprint': row.get('Footprint', ''),
                        f'{bom_name}_qty': total_needed
                    }
    
    def _load_orders(self) -> dict:
        """Load order data from JSON or use defaults"""
        try:
            if os.path.exists('orders.json'):
                with open('orders.json', 'r') as f:
                    return json.load(f)
        except:
            pass
        return {}
    
    def _load_substitutions(self) -> dict:
        """Load substitution data from JSON or use defaults"""
        try:
            if os.path.exists('substitutions.json'):
                with open('substitutions.json', 'r') as f:
                    return json.load(f)
        except:
            pass
        return {}
    
    def validate_all_parts(self):
        """Validate all parts against available sources"""
        print(f"Validating {len(self.requirements)} parts...")
        
        for part_num, details in self.requirements.items():
            status = self._get_part_status(part_num)
            available_qty = self._get_inventory_qty(part_num)
            
            part_info = {
                'part_num': part_num,
                'component': details['component'],
                'total_needed': details['total_needed'],
                'available': available_qty,
                'shortage': max(0, details['total_needed'] - available_qty),
                'status': status
            }
            
            # Add BOM-specific quantities
            for key, value in details.items():
                if key.endswith('_qty'):
                    part_info[key] = value
            
            # Categorize
            if status in self.status_groups['shortage']:
                self.shortage_parts.append(part_info)
            elif status in self.status_groups['at_risk']:
                self.at_risk_parts.append(part_info)
            else:
                self.validated_parts.append(part_info)
    
    def _get_part_status(self, part_num: str) -> str:
        """Get part status from orders or substitutions"""
        # Check substitutions first
        if part_num in self.substitutions:
            substitute = self.substitutions[part_num]
            return self.orders.get(substitute, {}).get('status', 'Not Found')
        
        # Check direct orders
        return self.orders.get(part_num, {}).get('status', 'Not Found')
    
    def _get_inventory_qty(self, part_num: str) -> int:
        """Get available quantity from inventory"""
        try:
            match = self.inventory[self.inventory['JLCPCB Part #'] == part_num]
            if not match.empty:
                return int(match.iloc[0].get('Stock Qty', 0))
        except:
            pass
        return 0
    
    def print_summary(self):
        """Print validation summary"""
        total_parts = len(self.requirements)
        
        print(f"\n{'='*60}")
        print(f"BOM VALIDATION SUMMARY".center(60))
        print(f"{'='*60}")
        
        # Show manufacturing info
        total_components = sum(d['total_needed'] for d in self.requirements.values())
        print(f"Manufacturing:")
        for bom_name in self.boms.keys():
            qty = self.manufacturing_qty.get(f'{bom_name}_boards', 20)
            print(f"  - {bom_name}: {qty} boards")
        print(f"  - Total parts: {total_parts}")
        print(f"  - Total components: {total_components:,}")
        
        # Show status
        print(f"\nParts Status:")
        print(f"  ✓ Ready: {len(self.validated_parts)}/{total_parts}")
        print(f"  ⚠ At Risk: {len(self.at_risk_parts)}/{total_parts}") 
        print(f"  ✗ Shortage: {len(self.shortage_parts)}/{total_parts}")
        
        status = "✓ READY" if len(self.shortage_parts) == 0 else "✗ BLOCKED"
        print(f"\nStatus: {status}")
        
        if len(self.shortage_parts) > 0:
            print(f"Action required: {len(self.shortage_parts)} parts need ordering")
    
    def print_shortages(self):
        """Print detailed shortage information"""
        if not self.shortage_parts:
            print("\n✓ No shortages - ready for manufacturing!")
            return
        
        print(f"\n{'='*80}")
        print(f"SHORTAGE DETAILS".center(80))
        print(f"{'='*80}")
        
        for part in self.shortage_parts:
            print(f"\nPart: {part['part_num']}")
            print(f"  Description: {part['component']}")
            print(f"  Required: {part['total_needed']}")
            print(f"  Available: {part['available']}")
            print(f"  Short: {part['shortage']}")
            print(f"  Status: {part['status']}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='JLCPCB BOM Validation Tool')
    
    # File inputs
    parser.add_argument('--bom', action='append', 
                       help='BOM CSV file (can be used multiple times)')
    parser.add_argument('--inventory', 
                       help='Parts inventory Excel file')
    parser.add_argument('--orders',
                       help='Orders JSON file')
    parser.add_argument('--substitutions',
                       help='Substitutions JSON file')
    
    # Manufacturing quantities
    parser.add_argument('--qty', action='append', type=int,
                       help='Board quantities (one per BOM file)')
    
    # Output options
    parser.add_argument('--summary', action='store_true',
                       help='Show summary only')
    parser.add_argument('--shortages', action='store_true', 
                       help='Show shortage details')
    parser.add_argument('--export', action='store_true',
                       help='Export shortage list')
    
    args = parser.parse_args()
    
    # Build configuration
    file_paths = {}
    manufacturing_qty = {}
    
    if args.bom:
        file_paths['bom_files'] = args.bom
        # Set quantities
        if args.qty:
            if len(args.qty) != len(args.bom):
                print(f"Error: {len(args.qty)} quantities for {len(args.bom)} BOM files")
                sys.exit(1)
            manufacturing_qty = {f"bom{i+1}_boards": qty 
                               for i, qty in enumerate(args.qty)}
        else:
            manufacturing_qty = {f"bom{i+1}_boards": 20 
                               for i in range(len(args.bom))}
    
    if args.inventory:
        file_paths['inventory'] = args.inventory
    
    # Create and run validator
    validator = BOMValidator(file_paths, manufacturing_qty)
    validator.validate_all_parts()
    
    if args.shortages:
        validator.print_shortages()
    elif args.summary:
        validator.print_summary()
    else:
        validator.print_summary()
        if validator.shortage_parts:
            validator.print_shortages()
    
    if args.export and validator.shortage_parts:
        # Simple export
        with open('shortages.txt', 'w') as f:
            f.write("SHORTAGE LIST\n=============\n\n")
            for part in validator.shortage_parts:
                f.write(f"{part['part_num']}: {part['component']} "
                       f"(need {part['total_needed']}, have {part['available']})\n")
        print("\nShortage list exported to shortages.txt")


if __name__ == '__main__':
    main()