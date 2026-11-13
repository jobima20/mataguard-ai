"""
Step 4: Grep ALL committable text files for retired claims/strings.
Patterns (case-insensitive): state-aware, NFHS, 83.7, 94.5, 0.8209,
0.908, 90.8, 16.7, accuracy (as a metric claim), 98%
Excludes: mataguard_env/, __pycache__/, validation_check/ (we own these),
          .git/, backup_*, *.pkl, *.joblib, *.zip, *.png
"""
import os, re

ROOT = os.path.join(os.path.dirname(__file__), '..')

# Patterns to search
PATTERNS = [
    r'state-aware',
    r'NFHS',
    r'83\.7',
    r'94\.5',
    r'0\.8209',
    r'0\.908',
    r'90\.8',
    r'16\.7',
    r'accuracy[\s]*[:=]?\s*0\.\d{2,}',  # accuracy as a metric claim
    r'98\s*%',
]

COMPILED = [(p, re.compile(p, re.IGNORECASE)) for p in PATTERNS]

SKIP_DIRS = {'.git', 'mataguard_env', '__pycache__', 'backup_20261113_001951',
             'flask_session', '.pytest_cache', 'node_modules'}
SKIP_EXTS = {'.pkl', '.joblib', '.h5', '.zip', '.png', '.jpg', '.jpeg',
             '.gif', '.ico', '.woff', '.woff2', '.ttf', '.eot', '.pyc',
             '.db', '.sqlite', '.xlsx', '.xls'}
TEXT_EXTS = {'.py', '.html', '.js', '.json', '.md', '.txt', '.csv',
             '.sh', '.yml', '.yaml', '.cfg', '.ini', '.toml', '.css', '.env'}

hits = []

for dirpath, dirnames, filenames in os.walk(ROOT):
    # Prune skip dirs
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and 'backup_' not in d]
    
    # Skip validation_check itself (we own it, but DO scan README.md, results.md, final_numbers.md)
    rel_dir = os.path.relpath(dirpath, ROOT)
    if rel_dir.startswith('validation_check') and rel_dir != 'validation_check':
        continue
    
    for fname in filenames:
        ext = os.path.splitext(fname)[1].lower()
        if ext in SKIP_EXTS:
            continue
        if ext not in TEXT_EXTS and fname not in {'.env', '.gitignore', 'Makefile', 'Dockerfile'}:
            continue
        
        fpath = os.path.join(dirpath, fname)
        rel_path = os.path.relpath(fpath, ROOT)
        
        try:
            with open(fpath, 'r', encoding='utf-8', errors='replace') as f:
                for lineno, line in enumerate(f, 1):
                    for pat_str, pat_re in COMPILED:
                        if pat_re.search(line):
                            hits.append((rel_path, lineno, pat_str, line.rstrip()))
        except Exception as e:
            hits.append((rel_path, 0, 'READ_ERROR', str(e)))

print(f"\n{'='*70}")
print(f"GREP SCRUB — {len(hits)} hits")
print(f"{'='*70}\n")

# Group by file
from collections import defaultdict
by_file = defaultdict(list)
for rel_path, lineno, pat, line in hits:
    by_file[rel_path].append((lineno, pat, line))

for rel_path in sorted(by_file):
    print(f"\n--- {rel_path} ---")
    for lineno, pat, line in by_file[rel_path]:
        print(f"  L{lineno} [{pat}]: {line[:120]}")

print(f"\n{'='*70}")
print("FILES WITH HITS:")
for rel_path in sorted(by_file):
    is_editable = rel_path.endswith('.md') or rel_path.endswith('.txt') or rel_path.endswith('.html')
    print(f"  {'EDITABLE' if is_editable else 'REPORT-ONLY':12s}  {rel_path}")
print(f"{'='*70}\n")

