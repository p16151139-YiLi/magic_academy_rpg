"""V9.8.10 full test entrypoint; static-only is DIAGNOSTIC and exits 2."""
from pathlib import Path
import subprocess,sys
script=Path(__file__).resolve().parent/'run_v9810_tests.py'
raise SystemExit(subprocess.run([sys.executable,str(script),*sys.argv[1:]]).returncode)
