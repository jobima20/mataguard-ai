import json

with open('notebooks/Phase2_BaselineModels.ipynb', 'r', encoding='utf-8') as f:
    nb = json.load(f)

for i, cell in enumerate(nb['cells']):
    print(f"=== Phase2 Cell {i} ({cell['cell_type']}) ===")
    print(''.join(cell.get('source', [])))
    outputs = cell.get('outputs', [])
    for out in outputs:
        if 'text' in out:
            print("--- Output ---")
            print(''.join(out['text']))

