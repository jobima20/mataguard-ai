import json

for nb_name in ['notebooks/Week1_DataPrep.ipynb', 'notebooks/Phase2_BaselineModels.ipynb']:
    print("=" * 80)
    print("FILE:", nb_name)
    with open(nb_name, 'r', encoding='utf-8') as f:
        nb = json.load(f)
    for i, cell in enumerate(nb['cells']):
        if cell['cell_type'] == 'code':
            src = ''.join(cell.get('source', []))
            print(f"--- Cell {i} ---")
            print(src[:500])

