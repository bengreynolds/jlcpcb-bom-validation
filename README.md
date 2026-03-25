# JLCPCB BOM Validation Tool

A clean, simple tool for validating BOM parts against inventory and orders for manufacturing readiness.

## Quick Start

```bash
# Basic validation with default files
python bom_validate.py

# Custom BOM files with inventory
python bom_validate.py --bom design1.csv --bom design2.csv --inventory parts.xlsx

# Specify manufacturing quantities  
python bom_validate.py --bom magnet.csv --bom pellet.csv --qty 25 --qty 30

# Show only shortages
python bom_validate.py --shortages

# Export shortage list
python bom_validate.py --shortages --export
```

## File Requirements

### BOM Files (CSV)
Required columns:
- `LCSC`: Part number
- `Quantity`: Quantity per board
- `Comment`: Part description (optional)

### Inventory File (Excel)
Required columns:
- `JLCPCB Part #`: Part number
- `Stock Qty`: Available quantity

### Configuration Files (JSON)
- `orders.json`: Current orders with status
- `substitutions.json`: Part substitutions

## Commands

### Basic Usage
```bash
python bom_validate.py               # Full validation
python bom_validate.py --summary     # Summary only  
python bom_validate.py --shortages   # Show shortage details
```

### Multiple BOMs
```bash
# Validate multiple BOM files
python bom_validate.py --bom file1.csv --bom file2.csv --bom file3.csv

# With custom quantities (must match BOM count)
python bom_validate.py --bom file1.csv --bom file2.csv --qty 20 --qty 30
```

### Custom Files
```bash
# Custom inventory
python bom_validate.py --inventory my_inventory.xlsx

# Custom configuration  
python bom_validate.py --orders my_orders.json --substitutions my_subs.json
```

## Output

### Status Categories
- **✓ Ready**: Parts available (Complete, Separately Ordered)
- **⚠ At Risk**: Parts pending (Reviewing, Awaiting Quote)
- **✗ Shortage**: Parts missing (Not Found)

### Example Output
```
BOM VALIDATION SUMMARY
======================
Manufacturing:
  - bom1: 20 boards
  - bom2: 30 boards  
  - Total parts: 45
  - Total components: 1,250

Parts Status:
  ✓ Ready: 40/45
  ⚠ At Risk: 3/45
  ✗ Shortage: 2/45

Status: ✗ BLOCKED
Action required: 2 parts need ordering
```

## Installation

Requirements:
- Python 3.7+
- pandas
- openpyxl

```bash
pip install pandas openpyxl
```

## Files

- `bom_validate.py` - Main validation script
- `orders.json` - Order tracking data
- `substitutions.json` - Part substitution mappings

Clean, simple, ready to use.