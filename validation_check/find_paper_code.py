import json
import glob
import re

for nb_path in glob.glob('notebooks/*.ipynb'):
    print("=" * 60)
    print("Notebook:", nb_path)
    with open(nb_path, 'r', encoding='utf-8') as f:
        nb = json.load(f)
    for i, cell in enumerate(nb['cells']):
        src = ''.join(cell.get('source', []))
        outputs = cell.get('outputs', [])
        out_text = ''
        for out in outputs:
            if 'text' in out:
                out_text += ''.join(out['text'])
            elif 'data' in out and 'text/plain' in out['data']:
                out_text += ''.join(out['data']['text/plain'])
        
        combined = src + "\n" + out_text
        keywords = ['0.837', '0.8209', '0.8550', '0.6532', '0.8198', '0.8357', 'ablation', 'EnhancedDHSFeatures', 'promotion', 'recall']
        found = [k for k in keywords if k in combined]
        if found:
            print(f"Cell {i} ({cell.get('cell_type')}) matched {found}:")
            # print snippets
            lines = [l for l in combined.split('\n') if any(k in l for k in found)]
            for l in lines[:5]:
                print("   ", l.strip()[:120])

