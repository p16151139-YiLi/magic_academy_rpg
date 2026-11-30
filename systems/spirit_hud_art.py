"""Draws the animated battle-will HUD directly on the actual game Surface."""
from pathlib import Path
import pygame

ROOT=Path(__file__).resolve().parents[1]/'assets/ui/v9893'

class SpiritHUDArt:
    WIDTH=320
    HEIGHT=18
    MAX_SPIRIT=50.0

    def __init__(self):
        self.track=None
        self.fill_frames=[]
        self.tip_frames=[]

    def load(self):
        if self.track is not None or pygame.display.get_surface() is None:
            return
        self.track=pygame.image.load(str(ROOT/'spirit_track.png')).convert_alpha()
        sheet=pygame.image.load(str(ROOT/'spirit_fill_12.png')).convert_alpha()
        tips=pygame.image.load(str(ROOT/'spirit_tip_12.png')).convert_alpha()
        assert self.track.get_size()==(320,18)
        assert sheet.get_size()==(320*12,18)
        assert tips.get_size()==(32*12,32)
        self.fill_frames=[sheet.subsurface(pygame.Rect(i*320,0,320,18)).copy() for i in range(12)]
        self.tip_frames=[tips.subsurface(pygame.Rect(i*32,0,32,32)).copy() for i in range(12)]

    def draw(self,screen,combat,x,y):
        self.load()
        if self.track is None:return
        value=max(0.,min(50.,float(getattr(combat,'spirit_display',combat.spirit))))
        time=max(0.,float(getattr(combat,'spirit_fx_clock',0.)))
        frame=int(time*18.)%12
        screen.blit(self.track,(x,y))
        fraction=value/self.MAX_SPIRIT
        visible=int(312*fraction)
        if visible:
            # Clip to the actual in-game meter amount; never fake a filled bar
            # as part of an unchanged image.
            screen.blit(self.fill_frames[frame],(x,y),area=pygame.Rect(0,0,visible+4,18))
        gain=float(getattr(combat,'spirit_gain_pulse',0.))
        spend=float(getattr(combat,'spirit_spent_pulse',0.))
        if (gain>0 or spend>0) and visible>0:
            icon=self.tip_frames[min(11,int(time*20)%12)].copy()
            icon.set_alpha(round(225*min(1.,max(gain/.48,spend/.55))))
            screen.blit(icon,(x+min(300,visible)-11,y-7))
