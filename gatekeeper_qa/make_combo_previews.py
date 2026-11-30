"""Generate small, explicitly NON-GAMESCENE independent-track GIF demonstrations."""
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent
actor_dir=root/'assets/characters/gatekeeper/phase1'
fx_dir=root/'assets/effects/gatekeeper'
qa=root/'qa';qa.mkdir(exist_ok=True)
metas={'binding_projectile':(160,160),'binding_impact':(160,160),'lightning_warning':(160,160),'lightning_strike':(160,256),'fire_warning':(160,160),'fire_fall':(160,256),'fire_impact':(160,160),'equipment_lock':(160,160)}
fx={name:Image.open(fx_dir/f'{name}_8f.png').convert('RGBA') for name in metas}
def tile(name,idx):
 w,h=metas[name]
 return fx[name].crop((idx*w,0,(idx+1)*w,h))
for body,bonus in [('charged_slash','lightning'),('binding_strike','lightning'),('fire_rain','lightning'),('charged_slash','equipment_break')]:
 base=Image.open(actor_dir/f'{body}_4dir_6f_rgba.png').convert('RGBA')
 frames=[]
 for i in range(18):
  canvas=Image.new('RGBA',(720,400),(25,38,56,255));d=ImageDraw.Draw(canvas)
  d.rectangle((20,20,700,380),outline=(66,86,114),width=2)
  for x in range(20,720,40):d.line((x,20,x,380),fill=(43,58,76),width=1)
  for y in range(20,400,40):d.line((20,y,700,y),fill=(43,58,76),width=1)
  f=min(5,i//3)
  sprite=base.crop((f*320,0,(f+1)*320,320)).resize((245,245),Image.Resampling.NEAREST)
  canvas.alpha_composite(sprite,(90,86))
  if bonus=='lightning':
   if i<11:canvas.alpha_composite(tile('lightning_warning',min(7,i//2)),(490,213))
   else:canvas.alpha_composite(tile('lightning_strike',min(7,i-11)),(490,46))
  if bonus=='equipment_break':canvas.alpha_composite(tile('equipment_lock',min(7,i%8)),(455,190))
  if body=='binding_strike':
   if 3<=i<14:
    x=245+(i-3)*24
    canvas.alpha_composite(tile('binding_projectile',i%8),(x,171))
   if i>=13:canvas.alpha_composite(tile('binding_impact',min(7,i-13)),(490,211))
  if body=='fire_rain':
   for j,(x,y) in enumerate(((395,214),(492,280),(598,219))):
    t=i-j*2
    if 1<=t<9:canvas.alpha_composite(tile('fire_warning',min(7,t-1)),(x-80,y-78))
    elif 9<=t<16:canvas.alpha_composite(tile('fire_fall',min(7,t-9)),(x-80,y-215))
  frames.append(canvas.convert('RGB'))
 path=qa/f'COMBO_{body}_and_{bonus}_corrected_v2.gif'
 frames[0].save(path,save_all=True,append_images=frames[1:],duration=110,loop=0,optimize=False)
 print(path.name)
