import json

with open('notebooks/Week1_DataPrep.ipynb', 'r', encoding='utf-8') as f:
    nb = json.load(f)

for i, cell in enumerate(nb['cells']):
    print(f"=== Week1 Cell {i} ({cell['cell_type']}) ===")
    print(''.join(cell.get('source', [])))

