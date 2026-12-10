"""V9.8.67 balanced mage authored weapon and independent transparent skill FX.

The permanent bow/blade are artist sprite assets, not line drawings.
The launch, slash and beam are independent effects, separate from the
V9.8.63 player model. Rendering never changes world hitboxes or combat stats.
"""
from pathlib import Path
import math
import pygame
from systems.skill_animation_timeline import BALANCED_TIMELINES


class BalancedSkillArtwork:
    ROOT = Path(__file__).resolve().parents[1] / 'assets/effects/skills/balanced_mage'
    # V9.8.93: retire the 4x3 legacy passive images. Distinct 4x12 alpha
    # animation layers now belong solely to RemainingSkillArtwork.
    CAST_FILES = {}
    def __init__(self):
        self.loaded=False
        self.weapons={}
        self.summons={}
        self.cast={}
        self.projectiles={}
        # V9.8.68: RGBA artist-authored beam assets for all four facings.
        self.blade_summons={}
        self.blade_idles={}
        # V9.8.69: blue-energy-only layers extracted from approved actor+FX
        # concepts. Keep the V9.8.63 actor visible exactly once.
        self.transition_fx={}
        self.arrow_draw_fx=[]
        self.slash_fx=[]  # V9.8.70: separate 12-frame melee arc, not a projectile
        self.energy_bow=None
        # V9.8.71 battle-ready original actor replacement: one actor, no floating book.
        self.combat_actors={}
        self.combat_actions={}
        self.combat_walks={}
        self.combat_casts={}  # V9.8.73: separate casting animation for other skills/hurt
        self.slash_four_dir={}
        # V9.8.88: dedicated burst casting actor and INDEPENDENT new 4-dir
        # beam FX. Neither uses the old generic ranged cast nor old beam.
        self.burst_combat_actors=[]
        self.burst_beam_fx={}
        self.burst_plasma=[]

    def load(self):
        if self.loaded or pygame.display.get_surface() is None:
            return
        self.loaded=True
        for name in ('bow','blade'):
            fp=self.ROOT / f'{name}_ready.png'
            if fp.exists():self.weapons[name]=pygame.image.load(str(fp)).convert_alpha()
            fp=self.ROOT / f'{name}_summon.png'
            if fp.exists():self.summons[name]=self._split(fp,12 if name=='blade' else 6,1)
        for face in ('down','left','right','up'):
            summon_path=self.ROOT/f'blade_summon_{face}.png'
            idle_path=self.ROOT/f'blade_idle_{face}.png'
            if summon_path.exists():
                self.blade_summons[face]=self._split(summon_path,12,1)
            if idle_path.exists():
                self.blade_idles[face]=self._split(idle_path,4,1)
        # Do not load V9.8.87 burst_charge_4dir_12.png: new actor contains
        # its own short-range charge, while the NEW beam has independent art.
        fp=self.ROOT/'burst_beam_4dir_12.png'
        if fp.exists():
            slices=self._split(fp,12,4)
            self.burst_beam_fx={face:slices[row*12:(row+1)*12]
                                for row,face in enumerate(('down','left','right','up'))}
        fp=self.ROOT/'burst_plasma_new_6.png'
        if fp.exists():self.burst_plasma=self._split(fp,6,1)
        char_root=Path(__file__).resolve().parents[1]/'assets/characters/sprites/balanced_mage'
        burst_actor_path=char_root/'burst_cast_actor_4dir_12.png'
        if burst_actor_path.exists():
            self.burst_combat_actors=self._split(burst_actor_path,12,4)
        for form in ('ranged','melee'):
            path=char_root/f'combat_ready_{form}.png'
            if path.exists():
                self.combat_actors[form]=self._split(path,1,4)
            action=char_root/f'combat_action_{form}.png'
            walk=char_root/f'combat_walk_{form}.png'
            cast=char_root/f'combat_cast_{form}.png'
            if action.exists():self.combat_actions[form]=self._split(action,12,4)
            if walk.exists():self.combat_walks[form]=self._split(walk,6,4)
            if cast.exists():self.combat_casts[form]=self._split(cast,8,4)
        fp=self.ROOT/'bow_ready_energy.png'
        if fp.exists():self.energy_bow=self._split(fp,1,1)[0]
        for sid,filename in self.CAST_FILES.items():
            fp=self.ROOT/filename
            if fp.exists():self.cast[sid]=self._split(fp,4,3)
        for sid,fn,cols in [('balanced_arrow','arrow_projectile_8.png',8)]:
            fp=self.ROOT/fn
            if fp.exists():self.projectiles[sid]=self._split(fp,cols,1)

    @staticmethod
    def _split(path,cols,rows):
        sheet=pygame.image.load(str(path)).convert_alpha()
        w,h=sheet.get_size()
        if w%cols or h%rows:
            raise ValueError(f'技能精靈圖格數不正確：{path} {w}x{h}')
        fw,fh=w//cols,h//rows
        return [sheet.subsurface(pygame.Rect((i%cols)*fw,(i//cols)*fh,fw,fh)).copy()
                for i in range(cols*rows)]

    @staticmethod
    def cardinal(direction):
        return direction if isinstance(direction,str) else (
            'right' if abs(direction[0])>=abs(direction[1]) and direction[0]>=0 else
            'left' if abs(direction[0])>=abs(direction[1]) else
            'down' if direction[1]>=0 else 'up')

    @staticmethod
    def _direct(image,face):
        if face=='left':return pygame.transform.flip(image,True,False)
        # Bow and blade keep their recognizable silhouette for up/down; do not
        # falsely flip a front-facing RPG actor into a different class/model.
        return image

    @staticmethod
    def _aim_art(image,face):
        """Arrow VFX is authored facing right; align it to four directions."""
        if face=='left':return pygame.transform.flip(image,True,False)
        if face=='up':return pygame.transform.rotate(image,90)
        if face=='down':return pygame.transform.rotate(image,-90)
        return image

    @staticmethod
    def weapon_offset(face):
        """Consistent location shared by the idle and transformation effects."""
        return ((18 if face=='right' else -18 if face=='left' else 13),
                (6 if face=='down' else -5 if face=='up' else 3))

    @staticmethod
    def select_combat_pose(form, state, action_skill, action_state, action_progress,
                           walk_frame):
        """Single priority table: hurt > actual skill > cast > walk > idle.

        Selection is pure and safe to inspect independently of Pygame.  A
        walk input cannot interrupt a still-active attack or magic charge.
        """
        progress=max(0.,min(.999999,float(action_progress)))
        if action_state=='hurt':
            return ('cast',min(7,int((1.-progress)*8)))
        if action_skill=='balanced_burst' and form=='ranged' and action_state in ('cast','attack'):
            return ('burst',min(11,int(progress*12)))
        if ((action_skill=='balanced_slash' and form=='melee') or
                (action_skill=='balanced_arrow' and form=='ranged')):
            return ('action',min(11,int(progress*12)))
        if action_state in ('cast','attack'):
            return ('cast',min(7,int(progress*8)))
        if state=='walk':
            return ('walk',int(walk_frame)%6)
        return ('idle',0)

    def draw_combat_actor(self,surface,actor_rect,form,direction,elapsed=0.,
                          state='idle',action_skill=None,action_progress=0.,
                          walk_frame=0,action_state='idle'):
        """Use one actor per frame; no detached weapons or static override.

        Action effects are separate and hit/release still belong to the
        gameplay's 12-frame SkillTimeline, not to this drawing method.
        """
        self.load()
        face=self.cardinal(direction)
        face_index={'down':0,'left':1,'right':2,'up':3}[face]
        kind,frame_index=self.select_combat_pose(form,state,action_skill,
                                                action_state,action_progress,walk_frame)
        catalog={'action':(self.combat_actions,12),
                 'cast':(self.combat_casts,8),
                 'walk':(self.combat_walks,6),
                 'idle':(self.combat_actors,1)}
        if kind=='burst':
            frames,count=self.burst_combat_actors,12
        else:
            frames,count=(catalog[kind][0].get(form),catalog[kind][1])
        if not frames:
            # Do not let malformed/missing sheet indices crash gameplay.
            frames=self.combat_actors.get(form)
            count=1
            frame_index=0
        if not frames:return False
        img=frames[face_index*count+frame_index]
        at=img.get_rect(midbottom=(actor_rect.centerx,actor_rect.bottom+7))
        surface.blit(img,at)
        return True

    def draw_weapon(self,surface,actor_rect,form,direction,elapsed=0.):
        self.load()
        kind='blade' if form=='melee' else 'bow'
        face=self.cardinal(direction)
        if kind=='bow' and self.energy_bow is not None:
            # Match the blue-magic bow shown during transformation and release.
            img=self._direct(self.energy_bow,face)
        elif kind=='blade' and face in self.blade_idles:
            frames=self.blade_idles[face]
            source=frames[int(max(0.,elapsed)/.14)%len(frames)]
            size=(96,65)
            img=pygame.transform.smoothscale(source,size)
        else:
            source=self.weapons.get(kind)
            if source is None:return False
            size=(74,50) if kind=='bow' else (96,65)
            img=pygame.transform.smoothscale(source,size)
            img=self._direct(img,face)
        offset_x,offset_y=self.weapon_offset(face)
        # Art contains a BEAM only, never the silver-haired demo character.
        # Its magic origin stays next to the in-game balanced mage's hand.
        cx=actor_rect.centerx+offset_x+(8 if kind=='bow' and face=='right' else -8 if kind=='bow' and face=='left' else 0)
        cy=actor_rect.centery+offset_y
        surface.blit(img,img.get_rect(center=(cx,cy)))
        return True

    def draw_swing_weapon(self,surface,actor_rect,direction,progress):
        """V9.8.70: the *held* beam blade follows the melee swing, not flight.

        Use exactly the same actor identity and artist blade images already
        present in V9.8.68.  The rotating blade and slash crescent are distinct
        overlays; neither creates an enemy/world projectile.
        """
        self.load()
        face=self.cardinal(direction)
        frames=self.blade_idles.get(face)
        if not frames:return False
        p=max(0.,min(1.,float(progress)))
        i=min(len(frames)-1,int(p*len(frames)))
        base=pygame.transform.smoothscale(frames[i],(88,60))
        # An arc of rotation: backward wind-up -> forward strike -> recover.
        # Artwork itself stays attached to the avatar's hand near its pivot.
        phases=(70,65,50,30,14,0,-16,-38,-37,-27,-13,0)
        frame=min(11,int(p*12))
        angle=phases[frame]
        if face in ('left','up'):angle=-angle
        img=pygame.transform.rotate(base,angle)
        wx,wy=self.weapon_offset(face)
        x=actor_rect.centerx+wx
        y=actor_rect.centery+wy
        surface.blit(img,img.get_rect(center=(round(x),round(y))))
        return True

    def draw_actions(self,screen,camera,actions,player_position=None):
        self.load()
        for action in actions:
            sid=action.get('sid','')
            if not sid.startswith('balanced_'):continue
            pos=(player_position if action.get('anchor')=='player' and player_position is not None
                 else action.get('pos'))
            if pos is None:continue
            direction=action.get('direction',(0,1))
            face=self.cardinal(direction)
            elapsed=float(action.get('elapsed',0.0))
            duration=max(.001,float(action.get('duration',.45)))
            progress=min(1,elapsed/duration)
            if sid in ('balanced_form_to_ranged','balanced_form_to_melee'):
                # V9.8.90: four-direction effect-only transition is handled
                # by RemainingSkillArtwork, not the old direction-agnostic layer.
                continue
            if sid in ('balanced_spirit_gain','balanced_spirit_spend',
                       'balanced_spirit_decay','balanced_lifesteal',
                       'balanced_haste','balanced_drive'):
                # Renderer for each of these is the NEW 4-direction effect-only atlas.
                continue
            if sid=='balanced_burst':
                # Magic Burst's NEW actor includes its own charge/hand motion.
                # Drawing the old standalone charge creates a duplicate ring.
                continue
            if sid in ('balanced_slash','balanced_arrow'):
                # V9.8.81: the approved balanced slash crescent and bow-draw
                # sequence are baked directly into the balanced mage combat
                # action actor sheets. Skip stand-alone overlay FX here to
                # avoid duplicated slash arcs / duplicated magical bows.
                # Gameplay damage, release timing and hit logic stay unchanged.
                continue
            elif sid in self.transition_fx or (sid=='balanced_arrow' and self.arrow_draw_fx):
                # Independently composited 112x144 transparent magic only.
                # Never stamp a second actor over the original player sprite.
                frames=(self.arrow_draw_fx if sid=='balanced_arrow'
                        else self.transition_fx[sid])
                idx=min(len(frames)-1,int(progress*len(frames)))
                img=(self._aim_art(frames[idx],face) if sid=='balanced_arrow'
                     else self._direct(frames[idx],face))
                ox,oy=self.weapon_offset(face)
                if face=='right':ox+=8
                if face=='left':ox-=8
                x=pos[0]-camera.x+ox
                # PlayerEntity uses a 96px actor midbottom=rect.bottom+7;
                # with the 18px controller this puts its center at y-32.
                y=pos[1]-camera.y-32+oy
            elif sid in ('balanced_form_to_ranged','balanced_form_to_melee'):
                weapon='bow' if sid.endswith('ranged') else 'blade'
                if weapon=='blade' and face in self.blade_summons:
                    frames=self.blade_summons[face]
                    size=(96,65)
                    directed=False
                else:
                    frames=self.summons.get(weapon,[])
                    size=(160,108)
                    directed=True
                if not frames:continue
                i=min(len(frames)-1,int(progress*len(frames)))
                img=pygame.transform.smoothscale(frames[i],size)
                offx,offy=self.weapon_offset(face)
                x=pos[0]-camera.x+offx
                y=pos[1]-camera.y-25+offy
                if directed:img=self._direct(img,face)
            else:
                frames=self.cast.get(sid)
                if not frames:continue
                i=min(len(frames)-1,int(progress*len(frames)))
                img=pygame.transform.smoothscale(frames[i],(256,144))
                x=pos[0]-camera.x;y=pos[1]-camera.y-35
                img=self._direct(img,face)
            screen.blit(img,img.get_rect(center=(round(x),round(y))))

    @staticmethod
    def burst_beam_geometry(start,end):
        """Pure geometry: the VFX follows the collision segment exactly."""
        dx=float(end[0])-float(start[0])
        dy=float(end[1])-float(start[1])
        length=math.hypot(dx,dy)
        return (length, ((float(start[0])+float(end[0]))/2.,
                         (float(start[1])+float(end[1]))/2.),
                -math.degrees(math.atan2(dy,dx)))

    def _draw_burst_beam(self,screen,camera,fx):
        """V9.8.88: brand-new 4-dir beam art, exactly the COLLISION ray length.

        A 181px artist frame is NOT the projectile's range. Extract only its
        central plasma texture, stretch that to the actual world collision
        segment, and overlay its new gold-blue portal near the casting hand.
        This avoids the up/down sprite-cell-length bug and preserves all
        four cardinal directions (with rotation for diagonal aiming).
        """
        start,end=fx['start'],fx['end']
        length,world_mid,angle=self.burst_beam_geometry(start,end)
        if length<.5:return True
        dx=float(end[0])-float(start[0])
        dy=float(end[1])-float(start[1])
        face=self.cardinal((dx,dy))
        frames=self.burst_beam_fx.get(face)
        if not frames:return False
        elapsed=max(0.,float(fx.get('elapsed',0.)))
        # Full-width immediately upon the game's 0.35s damage event, with
        # lightly varying artist texture during the following 0.3s.
        # The full artist atlas supplies the four face-specific magic portals.
        # Its freely composed vertical tiles bleed across grid boundaries, so
        # the luminous body of the beam is a separate, pre-cleaned plasma
        # strip derived from that NEW approved artwork. This is always
        # stretched to the *actual* hit segment, never to a fixed image range.
        if not self.burst_plasma:return False
        idx=min(5,int(elapsed/.05))
        span=max(1,round(length))
        width=max(4,round(float(fx.get('width',72))))
        beam=pygame.transform.smoothscale(self.burst_plasma[idx],(span,width))
        # Protect the in-actor charged ring and the mage's hands from a
        # full-opacity 72px strip on top of them (most visible up/down).
        # The first ~54px become a smooth connection FROM the ring, not a
        # duplicate floating portal. The ray geometry itself is unchanged.
        fade=min(span,54)
        if fade>1:
            mask=pygame.Surface((fade,width),pygame.SRCALPHA)
            for xx in range(fade):
                opacity_at_x=round(255*(xx/(fade-1))**1.55)
                mask.fill((255,255,255,opacity_at_x),(xx,0,1,width))
            beam.blit(mask,(0,0),special_flags=pygame.BLEND_RGBA_MULT)
        remaining=float(fx.get('remaining',.3))
        opacity=max(0,min(255,round(255*min(1.,remaining/.11))))
        if opacity<255:beam.set_alpha(opacity)
        rotated=pygame.transform.rotate(beam,angle)
        screen.blit(rotated,rotated.get_rect(center=(
            round(world_mid[0]-camera.x),round(world_mid[1]-camera.y))))
        # The new casting ACTOR already contains the gold-blue circular
        # portal centered on this very collision origin. Do not stamp a
        # second portal another 42 px downrange; that caused the doubled
        # rings and displaced beam/actor join in the user's screenshots.
        # Both ray endpoints were computed in CombatSkills from this muzzle.
        return True

    @classmethod
    def arrow_draw_position(cls, effect):
        """Start the arrow at the bow in the approved frame, then join its hit path."""
        face = cls.cardinal(effect['direction'])
        # F10 bow anchors relative to the center of the 24x18 foot collider.
        anchors = {'down': (0, -32), 'left': (-31, -47),
                   'right': (31, -47), 'up': (1, -71)}
        dx, dy = anchors[face]
        blend = max(0.0, 1.0 - effect.get('elapsed', 0.0) / .18)
        x, y = effect['position']
        return x + dx * blend, y + dy * blend

    def draw_projectile_or_beam(self,screen,camera,fx):
        self.load()
        sid=fx.get('sid')
        if sid=='balanced_burst':
            return self._draw_burst_beam(screen,camera,fx)
        frames=self.projectiles.get(sid)
        if not frames:return False
        # The projectile/beam is a textured, authored transparent sprite,
        # not pygame.draw.line. Its position and extent use the collision ray.
        if sid=='balanced_arrow':
            # Arrow art loops while the arrow *actually flies*, rather than
            # progressing against a two-second lifetime that ends too early.
            idx=int(max(0.,fx.get('elapsed',0.))*16)%len(frames)
        else:
            idx=min(len(frames)-1,int((1-min(1,fx.get('remaining',0)/.3))*len(frames)))
        src=frames[idx]
        if sid=='balanced_arrow':
            center=self.arrow_draw_position(fx);direction=fx['direction']
            base=pygame.transform.smoothscale(src,(120,60))
        else:
            a=fx['start'];b=fx['end'];center=((a[0]+b[0])/2,(a[1]+b[1])/2)
            direction=(b[0]-a[0],b[1]-a[1]);length=max(1,math.hypot(*direction))
            base=pygame.transform.smoothscale(src,(max(1,round(length)),max(4,round(fx['width']))))
        angle=-math.degrees(math.atan2(direction[1],direction[0]))
        img=pygame.transform.rotate(base,angle)
        screen.blit(img,img.get_rect(center=(round(center[0]-camera.x),round(center[1]-camera.y))))
        return True
