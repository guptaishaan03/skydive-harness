"""Run: python tools/check_permissions.py
Exit 0 = all granted, 2 = something denied, 3 = unknown/unsupported."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from harness.permissions import check_permissions, exit_code, format_report

if __name__ == "__main__":
    results = check_permissions()
    print(format_report(results))
    raise SystemExit(exit_code(results))
