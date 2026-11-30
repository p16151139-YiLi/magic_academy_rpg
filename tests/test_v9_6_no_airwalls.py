"""Foot collider + independent chair obstacles: every original portal remains reachable."""
import json
from collections import deque
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STEP=16
for file in (ROOT/'data/maps').glob('*.json'):
    m=json.loads(file.read_text(encoding='utf-8'))
    solids=m['collision_rects']+[part for c in m.get('chairs',[]) for part in (c['collision_rects']+[c['seat_block_rect']])]
    w,h=m['width'],m['height']
    def clear(node):
        x,y=(node[0]+.5)*STEP,(node[1]+.5)*STEP
        if x-12<0 or y-9<0 or x+12>w or y+9>h:return False
        return not any(x+12>a and x-12<a+c and y+9>b and y-9<b+d
                       for a,b,c,d in solids)
    def closest(center):
        x,y=center; options=[]
        for col in range(max(0,int((x-150)//STEP)),min(int(w/STEP),int((x+150)//STEP))+1):
            for row in range(max(0,int((y-150)//STEP)),min(int(h/STEP),int((y+150)//STEP))+1):
                v=(col,row)
                if clear(v):options.append(v)
        return min(options,key=lambda t:((t[0]+.5)*STEP-x)**2+((t[1]+.5)*STEP-y)**2) if options else None
    start=closest(m['spawn_points']['default'])
    assert start,(m['id'],'blocked spawn')
    queue=deque([start]);seen={start}
    while queue:
        x,y=queue.popleft()
        for node in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if node not in seen and clear(node):seen.add(node);queue.append(node)
    for ex in m['exits']:
        x,y,ww,hh=ex.get('approach_rect',ex['rect'])
        target=closest((x+ww/2,y+hh/2))
        assert target in seen,(m['id'],ex['id'],'air wall or disconnected exit')
    print('PASS V9.6 passages:',m['id'],'chairs',len(m.get('chairs',[])),'accessible cells',len(seen))
print('PASS V9.6: all seven map entrances remain connected with independent chairs')
