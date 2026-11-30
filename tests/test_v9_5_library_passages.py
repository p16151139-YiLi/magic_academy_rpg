"""No pygame: ensure the library entrance can reach free aisles."""
import json
from pathlib import Path
from collections import deque
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/'data/maps/academy_library.json').read_text(encoding='utf-8'))
rects=d['collision_rects']
def clear(x,y):
    if not (15<=x<=d['width']-15 and 15<=y<=d['height']-15):return False
    x0,y0,x1,y1=x-12,y-9,x+12,y+9
    return all(x1<=a or x0>=a+w or y1<=b or y0>=b+h for a,b,w,h in rects)
step=8
start=(838//step*step,752//step*step)
assert clear(*start)
q=deque([start]);seen={start}
while q:
    p=q.popleft()
    for dx,dy in ((step,0),(-step,0),(0,step),(0,-step)):
        u=(p[0]+dx,p[1]+dy)
        if u not in seen and clear(*u):
            seen.add(u);q.append(u)
for label,(x,y) in {'east shelf aisle':(1450,680),
                    'west desk aisle':(665,680),
                    'exit corridor':(840,817),
                    'middle open floor':(1010,555)}.items():
    goal=(x//step*step,y//step*step)
    assert goal in seen,(label,goal,len(seen))
print('PASS V9.5: walkable library corridors reachable with player foot collider')
