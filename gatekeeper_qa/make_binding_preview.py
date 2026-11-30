from PIL import Image
from pathlib import Path
root=Path('/mnt/data/gatekeeper_autocheck_v1')
img=Image.open(root/'assets/characters/gatekeeper/phase1/binding_strike_4dir_6f_rgba.png').convert('RGBA')
frames=[]
for f in list(range(6))+list(range(4,-1,-1)):
 canvas=Image.new('RGBA',(640,640),(30,41,56,255))
 for d in range(4):
  tile=img.crop((f*320,d*320,(f+1)*320,(d+1)*320)).resize((310,310),Image.Resampling.NEAREST)
  canvas.alpha_composite(tile,((d%2)*320+5,(d//2)*320+5))
 frames.append(canvas.convert('RGB'))
frames[0].save(root/'qa/binding_strike_CORRECTED_4dir_preview.gif',save_all=True,append_images=frames[1:],duration=165,loop=0,optimize=False)
print('New binding animation preview ready')
