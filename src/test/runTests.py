"""Runs the whole test suite. Open this file in VS Code and press Run (no command line needed)."""
from pathlib import Path
 
import pytest
 
# ---------- settings ----------
ONLY = None   # e.g. "bloom" to run only tests whose name contains "bloom"; None runs everything
# ------------------------------
 
HERE = Path(__file__).resolve().parent
# Works whether this file lives in src/run/ or inside src/tests/ itself.
TESTS_DIR = HERE if (HERE / "conftest.py").exists() else HERE.parent / "tests"
 
# Collect any file starting with "test": test_bloom.py (snake_case) and testBloom.py (camelCase) both work.
PATTERN = "test*.py"
 
if not list(TESTS_DIR.glob(PATTERN)):
    print(f"No test files ({PATTERN}) found in {TESTS_DIR}")
else:
    args = [str(TESTS_DIR), "-v", "-o", f"python_files={PATTERN}"]
    if ONLY:
        args += ["-k", ONLY]
    pytest.main(args)
 