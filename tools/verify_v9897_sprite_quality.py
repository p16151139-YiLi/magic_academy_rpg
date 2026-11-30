"""Verified import checks for AI-written RGBA sheets: geometry, layout, source.
No claim of runtime SDL proof is made. A game-screenshot QA is still required.
"""
import json,hashlib,sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
MAN=json.loads((ROOT/'assets/effects/skills/v9896/manifest.json').read_text('utf8'))
results={};all_good=True
for row in MAN['sheets']:
 p=ROOT/row['file']; name=row['skill']; result={'file':row['file'],'source_kind':row.get('generation_method','')}
 if not p.exists():
  result['integrity']='MISSING';all_good=False;results[name]=result;continue
 with Image.open(p) as im:
  w,h=row['frame_size'];n=row['frames_per_direction']
  result.update(mode=im.mode,actual_size=im.size,direction_count=4,frame_count=n*4)
  result['integrity']='PASS' if im.mode=='RGBA' and im.size==(w*n,h*4) else 'FAIL'
  if result['integrity']!='PASS':all_good=False;results[name]=result;continue
  alpha=np.asarray(im.getchannel('A'))
  result['has_alpha']=bool(alpha.min()==0 and alpha.max()>250)
  bounds=[];hashes=[]
  for r in range(4):
   for c in range(n):
    tile=alpha[r*h:(r+1)*h,c*w:(c+1)*w]
    mask=tile>32
    if mask.any():
     y,x=np.where(mask)
     bounds.append([int(x.min()),int(y.min()),int(x.max()),int(y.max())])
    else:bounds.append(None)
    hashes.append(hashlib.sha256(im.crop((c*w,r*h,(c+1)*w,(r+1)*h)).tobytes()).hexdigest())
  result['distinct_frames']=len(set(hashes)); result['frame_bounds']=bounds
  result['empty_frames']=sum(b is None for b in bounds)
  result['edge_touch_frames']=sum(1 for b in bounds if b and (b[0]<=2 or b[1]<=2 or b[2]>=w-3 or b[3]>=h-3))
  result['provisional_visual_gate']=('REVIEW_REGENERATE' if result['edge_touch_frames'] or result['empty_frames'] else 'NO_OBVIOUS_CROPPING')
  result['generation_approved']=row.get('generation_method','').startswith('AI image generation')
  if name=='melee_last_stand' and result['edge_touch_frames']:
   result['visual_approved']=False
 results[name]=result
out={'source_version':MAN['version'],'source_images_checked':len(results),'layout_checks_pass':all_good,
    'visual_release_approved':False,'genuine_sdl_screenshots_created':False,
    'results':results}
(ROOT/'V9_8_97_AI_SPRITE_INTEGRITY_QA.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print('Check',len(results),'atlases, geometry:',all_good,'AI-only:',sum(v.get('generation_approved',False) for v in results.values()))
print('melee_last_stand edge touch frames:',results['melee_last_stand']['edge_touch_frames'])
if not all_good:raise SystemExit(1)
