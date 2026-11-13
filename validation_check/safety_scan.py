"""
validation_check/safety_scan.py
Task 1: Safety scan for hardcoded secrets, patient-like data.
Read-only on project files. Writes report only.
"""
import os, re, csv

SKIP_DIRS = {'mataguard_env', '.pytest_cache', '__pycache__', 'validation_check',
             '.git', 'flask_session', 'data'}
TEXT_EXTS = {'.py', '.html', '.js', '.json', '.md', '.txt', '.sh',
             '.yml', '.yaml', '.env', '.cfg', '.ini', '.toml', '.css'}

SECRET_PATTERNS = {
    'hardcoded_secret_key': re.compile(r"SECRET_KEY\s*=\s*['\"](?!os\.environ|getenv|\$\{)[^'\"]{6,}", re.I),
    'api_key_assignment':   re.compile(r"(?:api[_-]?key|token|password|passwd|credential)\s*=\s*['\"][^'\"]{6,}", re.I),
    'aws_access_key':       re.compile(r"AKIA[0-9A-Z]{16}"),
    'private_key_header':   re.compile(r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"),
    'connection_string':    re.compile(r"(?:mongodb|postgres|mysql|redis|amqp)://[^\s'\"]+"),
    'jwt_secret':           re.compile(r"jwt[_-]?secret\s*=\s*['\"][^'\"]{6,}", re.I),
    'flask_secret_literal': re.compile(r"app\.secret_key\s*=\s*['\"][^'\"]{4,}", re.I),
}

# Patient-like data: columns that look like real patient identifiers
PATIENT_PATTERNS = {
    'phone_number':  re.compile(r'\b(?:\+91|0)?[6-9]\d{9}\b'),
    'aadhaar_like':  re.compile(r'\b\d{4}\s\d{4}\s\d{4}\b'),
    'email_address': re.compile(r'\b[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}\b'),
    'name_dob_pair': re.compile(r'(?i)(?:name|patient|dob|date.of.birth)\s*[=:,]\s*["\']?[A-Z][a-z]+'),
}

hits = []

for root, dirs, files in os.walk('.'):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for fname in files:
        ext = os.path.splitext(fname)[1].lower()
        if ext not in TEXT_EXTS and fname != '.env':
            continue
        path = os.path.join(root, fname)
        rel  = path.replace('.\\', '').replace('\\', '/')
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                for lineno, line in enumerate(f, 1):
                    for pat_name, pat in {**SECRET_PATTERNS, **PATIENT_PATTERNS}.items():
                        if pat.search(line):
                            # Redact the actual value
                            safe = re.sub(r"(['\"])([^'\"]{3})[^'\"]+(['\"])",
                                          r"\1\2[REDACTED]\3", line.strip())
                            hits.append((rel, lineno, pat_name, safe[:120]))
        except Exception:
            pass

print("=== SAFETY SCAN RESULTS ===")
print(f"Total hits: {len(hits)}\n")
for rel, lineno, ptype, snippet in hits:
    print(f"  {rel}:{lineno}  [{ptype}]")
    print(f"    {snippet}")
print("\n=== END SAFETY SCAN ===")

