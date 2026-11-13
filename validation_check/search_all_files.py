import os

target_patterns = ['0.837', '0.8209', '0.8550', '0.6532', '0.8198', '0.8357', '0.945', '0.963', '52/55', '203']

for root, dirs, files in os.walk('.'):
    # skip env and cache
    if any(x in root for x in ['mataguard_env', '.pytest_cache', '.git']):
        continue
    for f in files:
        if f.endswith(('.py', '.json', '.md', '.txt', '.csv', '.ipynb', '.html', '.sh', '.yml')):
            path = os.path.join(root, f)
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as fp:
                    content = fp.read()
                    for p in target_patterns:
                        if p in content:
                            print(f"MATCH: {p} in {path}")
            except Exception as e:
                pass

