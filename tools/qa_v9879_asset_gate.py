"""V9.8.79 asset regression gate. This checks that known-bad compositions were entirely reverted.
It does NOT approve new animation, and never patches or crops artwork.
"""
from pathlib import Path
from PIL import Image
import hashlib,json,sys
BASE=Path(__file__).resolve().parents[1]
manifest=json.loads((BASE/'V9_8_79_RECOVERY_MANIFEST.json').read_text(encoding='utf-8'))
fail=[];total=0
for rel,meta in manifest['restored_entire_png_from_v9875'].items():
 p=BASE/rel;total+=1
 if not p.is_file():fail.append(f'MISSING {rel}');continue
 if hashlib.sha256(p.read_bytes()).hexdigest()!=meta['sha256']:fail.append(f'ALTERED FULL IMAGE {rel}')
 with Image.open(p) as im:
  if im.mode!='RGBA':fail.append(f'NOT RGBA {rel}')
  if list(im.size)!=meta['size']:fail.append(f'WRONG ATLAS DIMENSIONS {rel}')
  if im.getextrema()[-1]==(255,255):fail.append(f'NO ALPHA TRANSPARENCY {rel}')
# Display logic events must retain their original frames, never shifted to hide art problems.
spec=(BASE/'systems/skill_animation_timeline.py').read_text(encoding='utf-8')
for needle in ("'balanced_slash'", "'balanced_arrow'", "'melee_empowered_slash'"):
 total+=1
 if needle not in spec:fail.append(f'MISSING TIMELINE {needle}')
print(f'RECOVERY BASELINE GATE: {total-len(fail)}/{total} checks pass; errors={len(fail)}')
for f in fail:print('FAIL',f)
print('VISUAL ART ACCEPTANCE: NOT CHECKED (this is not a finished combat-animation release)')
sys.exit(1 if fail else 0)
