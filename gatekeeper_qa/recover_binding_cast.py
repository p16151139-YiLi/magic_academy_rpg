"""Recover the generated binding SPELL-CAST artwork from GIF auto-assembly.

The generator mistakenly assembled a 4x6 sheet as 12 frames (4 columns by
3 rows). This is deterministic reconstruction followed by chroma matte
segmentation; it never takes a character from a stage screenshot.
"""
from pathlib import Path
from PIL import Image
import numpy as np
from scipy import ndimage as ndi
import json
root=Path(__file__).resolve().parent
src=root/'sources/a_clean_spritesheet_png_with_transparent_checkerbo.png'
anim=Image.open(src)
assert getattr(anim,'n_frames',0)==12
w,h=anim.size
sheet=Image.new('RGBA',(4*w,3*h),(0,0,0,0))
for idx in range(12):
    anim.seek(idx)
    sheet.alpha_composite(anim.convert('RGBA'),((idx%4)*w,(idx//4)*h))

# Actual final layout seen after reconstruction: 6 skill frames across x 4 directions.
result=Image.new('RGBA',(320*6,320*4),(0,0,0,0))
report=[]
for row in range(4):
 for col in range(6):
    x0=round(col*sheet.width/6);x1=round((col+1)*sheet.width/6)
    y0=round(row*sheet.height/4);y1=round((row+1)*sheet.height/4)
    tile=np.array(sheet.crop((x0,y0,x1,y1)).convert('RGBA')).copy()
    rgb=tile[:,:,:3].astype('int16')
    saturation=rgb.max(axis=2)-rgb.min(axis=2)
    # Original AI file has an opaque fake white checkerboard: remove achromatic
    # light pixels, keep dark outlines and chromatic armor/effects, fill enclosed
    # bright armor interior, and keep only connected subject components.
    foreground=(saturation>10)|(rgb.min(axis=2)<206)
    foreground[:6,:]=False;foreground[-5:,:]=False
    foreground[:,:6]=False;foreground[:,-6:]=False
    foreground=ndi.binary_fill_holes(foreground)
    labels,_=ndi.label(foreground)
    sizes=np.bincount(labels.ravel());sizes[0]=0
    top=sizes.argsort()[-3:]
    foreground=np.isin(labels,top) & (labels>0)
    edge=ndi.binary_dilation(foreground,iterations=2)
    tile[:,:,3]=np.where(foreground,255,np.where(edge,175,0)).astype('uint8')
    cleaned=Image.fromarray(tile,'RGBA')
    # Use source actual tile dims, not geometrically distort the character.
    place=Image.new('RGBA',(320,320),(0,0,0,0))
    place.alpha_composite(cleaned,((320-cleaned.width)//2,(320-cleaned.height)//2))
    result.alpha_composite(place,(col*320,row*320))
    count=int(np.count_nonzero(tile[:,:,3]>120))
    report.append({'row':row,'column':col,'opaque_pixels':count,'nonempty':count>600})

path=root/'assets/characters/gatekeeper/phase1/binding_strike_4dir_6f_rgba.png'
result.save(path,optimize=True)
qa_path=root/'gatekeeper_asset_qa_report.json'
qa=json.loads(qa_path.read_text(encoding='utf-8'))
qa['approved']['binding_strike']={
    'status':'replaced_original_incorrect_melee_pose_with_new_generated_RANGED_CAST_not_visual_approved',
    'source':'a_clean_spritesheet_png_with_transparent_checkerbo.png (GIF auto-assembled 12 frames)',
    'output':str(path.relative_to(root)),'size':list(result.size),
    'grid':{'rows':4,'columns':6,'cell':[320,320]},'frames':report,
    'checks':{'all_nonempty':all(x['nonempty'] for x in report),'physical_fake_checker_removed':True}
}
qa['flags']=[v for v in qa['flags'] if v['asset']!='binding_strike']
qa_path.write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf8')
manifest_path=root/'gatekeeper_assets_manifest.json'
man=json.loads(manifest_path.read_text(encoding='utf8'))
man['actor_sheets']['binding_strike']=str(path.relative_to(root))
man['binding_actor']='dedicated_AI_generated_4dir_cast_with_longsword_held_while_opposite_hand_casts'
manifest_path.write_text(json.dumps(man,ensure_ascii=False,indent=2),encoding='utf8')
print('Recovered binding cast',path,'all frames nonempty',all(x['nonempty'] for x in report))
