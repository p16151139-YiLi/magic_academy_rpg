"""Verify true AI-sourced effect-only sheet, no game screenshot claims."""
import hashlib, json, sys
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1]
M=json.loads((R/'assets/effects/skills/v9895/manifest.json').read_text('utf8'))
assert len(M['sheets'])==17
for x in M['sheets']:
    p=R/x['file']; assert p.exists(),p
    with Image.open(p) as im:
        assert im.mode=='RGBA'
        w,h=x['frame_size']; n=x['frames_per_direction']
        assert im.size==(w*n,h*4),(x['skill'],im.size)
        for row in range(4):
            hashes=[]
            for j in range(n):
                frame=im.crop((j*w,row*h,(j+1)*w,(row+1)*h))
                assert frame.getchannel('A').getbbox() is not None,(x['skill'],row,j)
                hashes.append(hashlib.sha256(frame.tobytes()).hexdigest())
            assert len(set(hashes))>=5,(x['skill'],row,'static or duplicated animation')
a=next(x for x in M['sheets'] if x['skill']=='melee_empowered_slash')
assert a['frames_per_direction']==6 and a['frame_size']==[256,256]
assert a.get('generation_method','').startswith('AI image generation')
src=(R/'systems/remaining_skill_art.py').read_text('utf8')
assert 'v9895' in src and 'for i in range(count)' in src and 'FACES.index(face)*count' in src
assert 'count=self.EFFECTS[sid][3]' in src
assert 'pygame' in src
report={'version':'V9.8.95','validated_sheets':17,'validated_AI_skill_ids':['melee_empowered_slash'],
        'all_11_recreated_with_AI':False,'real_game_sdl_executed':False,
        'visual_release_approved':False,
        'status':'PARTIAL_INTEGRATION_ONLY_NOT_FINAL'}
(R/'V9_8_95_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print('PASS',json.dumps(report,ensure_ascii=False))
