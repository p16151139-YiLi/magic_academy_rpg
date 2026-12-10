"""Run the current release checks in isolated Python processes."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, 'SDL_VIDEODRIVER': 'dummy', 'SDL_AUDIODRIVER': 'dummy'}
CHECKS = [
    ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_v990*.py', '-v'],
    ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_player_experience.py', '-v'],
    ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_project_integrity.py', '-v'],
    ['-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_opening_sdl.py', '-v'],
]

if __name__ == '__main__':
    results = [subprocess.run([sys.executable, *check], cwd=ROOT, env=ENV).returncode
               for check in CHECKS]
    raise SystemExit(1 if any(results) else 0)
