"""Pillow visual cross-check of game's ORIGINAL actor frames and live VFX sources.
Not an SDL/GameScene screenshot; same actor source and transparent FX atlases as runtime.
"""
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1]
out=root/'QA_v9899_character_with_effects'
out.mkdir(exist_ok=True)
arr=[
 ('近戰強化斬擊_角色同步','melee_mage/attack.png',6,4,'melee_empowered_slash_ai_authored_4dir_6.png','right',132,'front',22),
 ('近戰防禦轉化_角色同步','melee_mage/cast.png',6,4,'melee_defense_conversion_ai_4dir_6.png','down',166,'behind',0),
 ('遠程魔力盾_角色同步','ranged_mage/cast.png',6,4,'ranged_mana_shield_ai_4dir_6.png','down',184,'behind',0),
 ('均衡戰意累積_角色同步','balanced_mage/combat_ready_melee.png',1,4,'balanced_spirit_gain_ai_4dir_6.png','down',130,'behind',0),
 ('均衡生命萃取_角色同步','balanced_mage/combat_cast_melee.png',8,4,'balanced_lifesteal_ai_4dir_6.png','left',142,'front',0),
]
face_map={'down':0,'left':1,'right':2,'up':3}
for name,player_file,actor_cols,actor_rows,effect_file,face,size,depth,reach in arr:
 actor=Image.open(root/'assets/characters/sprites'/player_file).convert('RGBA')
 fx=Image.open(root/'assets/effects/skills/v9898'/effect_file).convert('RGBA')
 assert fx.size==(1536,1024)
 aw,ah=actor.width//actor_cols,actor.height//actor_rows
 assert actor.width%actor_cols==0 and actor.height%actor_rows==0
 face_idx=face_map[face]
 frames=[]
 for i in range(12):
  bg=Image.new('RGBA',(280,260),(28,32,52,255))
  # No invented game environment. Ground line helps visual check of original foot anchor.
  draw=ImageDraw.Draw(bg)
  draw.ellipse((96,201,184,215),fill=(11,16,28,130))
  ai=min(actor_cols-1,int(i/12*actor_cols))
  a=actor.crop((ai*aw,face_idx*ah,(ai+1)*aw,(face_idx+1)*ah))
  if actor_cols in (6,4):
   a=a.resize((96,96),Image.Resampling.NEAREST)
  fidx=min(5,int(i/12*6))
  f=fx.crop((fidx*256,face_idx*256,(fidx+1)*256,(face_idx+1)*256))
  f=f.resize((size,size),Image.Resampling.NEAREST)
  ax=140-a.width//2
  ay=203-a.height
  fy=171-size//2
  fx_=140-size//2+reach
  if depth=='behind':
   bg.alpha_composite(f,(fx_,fy))
   bg.alpha_composite(a,(ax,ay))
  else:
   bg.alpha_composite(a,(ax,ay))
   bg.alpha_composite(f,(fx_,fy))
  frames.append(bg.convert('RGB'))
 filepath=out/(name+'.gif')
 frames[0].save(filepath,save_all=True,append_images=frames[1:],duration=90,loop=0,optimize=True)
 print(filepath.name,filepath.stat().st_size)
