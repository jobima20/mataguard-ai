import os
import re

print("Starting inventory check...")

def search_files(pattern, extensions=('.py', '.html', '.js', '.json', '.md', '.txt', '.sh', '.yml')):
    matches = []
    regex = re.compile(pattern, re.IGNORECASE)
    for root, dirs, files in os.walk('.'):
        if any(x in root for x in ['mataguard_env', '.pytest_cache', '.git', 'validation_check']):
            continue
        for f in files:
            if f.endswith(extensions):
                p = os.path.join(root, f)
                try:
                    with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                        for idx, line in enumerate(fp, 1):
                            if regex.search(line):
                                matches.append((p, idx, line.strip()))
                except Exception:
                    pass
    return matches

items = {
    "scheme eligibility engine (scheme, eligib)": r"(scheme|eligib)",
    "rate limits (10/min, 5/min)": r"(rate[_\s-]?limit|10/min|5/min|limiter)",
    "batch limit 10": r"batch.*10|limit.*10|10.*batch",
    "CSRF": r"(csrf|CSRFProtect)",
    "service worker": r"(serviceWorker|service[_\s]worker|sw\.js)",
    "SHAP top-5 in API response": r"(shap|top.*5|shap_explanation)",
    "promotion gate >= 0.80": r"(promotion|0\.80|recall.*>=.*0\.8|target_achievement)",
    "automated tests": r"(def test_|class Test)",
    "model card": r"(model[_\s-]?card|MODEL_CARD)",
    "pinned requirements": r"([=~]=)"
}

for desc, pat in items.items():
    print("=" * 60)
    print(f"CHECKING: {desc}")
    res = search_files(pat)
    if res:
        print(f"YES - Found {len(res)} matches. Sample matches:")
        for path, line_no, text in res[:5]:
            print(f"  {path}:{line_no} -> {text[:100]}")
    else:
        print("NO - No matches found.")

