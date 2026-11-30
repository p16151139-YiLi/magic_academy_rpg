"""Player sprite motion state with profession-specific one-shot action poses.

AGI modifies movement speed via the controller, not attack/casting speed.
The actual skill rules and damage timings remain in CombatSkills.
"""


class PlayerAnimator:
    # Visual cadence only, not damage or skill cooldown values.
    PROFESSION_TIMINGS = {
        'melee_mage': {'idle': 0.29, 'walk': 0.095, 'attack': 0.095,
                       'cast': 0.105, 'hurt': 0.105},
        'ranged_mage': {'idle': 0.32, 'walk': 0.14, 'attack': 0.12,
                        'cast': 0.095, 'hurt': 0.14},
        'balanced_mage': {'idle': 0.27, 'walk': 0.115, 'attack': 0.11,
                          'cast': 0.11, 'hurt': 0.12},
    }

    def __init__(self, class_id='balanced_mage'):
        self.class_id=class_id
        self.state='idle'
        self.direction='down'
        self.frame_index=0
        self.elapsed=0.0
        self.animations={}
        self.frame_duration=self.PROFESSION_TIMINGS.get(
            class_id, self.PROFESSION_TIMINGS['balanced_mage']).copy()
        self.locomotion=('idle','down')
        self.action_remaining=0.0
        self.action_total=0.0

    def register(self,state,direction,frames):
        self.animations[(state,direction)]=frames

    def set_animation(self,state,direction):
        """Movement updates should never cancel an in-progress skill pose."""
        if state in ('idle','walk'):
            self.locomotion=(state,direction)
        if self.action_remaining>0:
            return
        if state!=self.state or direction!=self.direction:
            self.state=state
            self.direction=direction
            self.frame_index=0
            self.elapsed=0.0

    def play_once(self,state,direction=None,duration=None):
        """One-shot attack/cast/hurt, resumes current movement automatically."""
        if state not in ('attack','cast','hurt'):
            return False
        if state!='hurt' and self.action_remaining>0 and self.state=='hurt':
            return False
        direction=direction or self.direction
        frames=self.animations.get((state,direction),[])
        if not frames:
            return False
        if duration is None:
            duration=self.frame_duration.get(state,0.12)*len(frames)
        self.state=state
        self.direction=direction
        self.frame_index=0
        self.elapsed=0.0
        self.action_remaining=max(0.001,float(duration))
        self.action_total=self.action_remaining
        return True

    def cancel_action(self):
        self.action_remaining=0.0
        self.action_total=0.0
        self.state,self.direction=self.locomotion
        self.frame_index=0
        self.elapsed=0.0

    def update(self,dt):
        dt=max(0.0,float(dt))
        frames=self.animations.get((self.state,self.direction),[])
        if self.action_remaining>0:
            self.action_remaining=max(0.,self.action_remaining-dt)
            if self.action_remaining==0.:
                self.cancel_action()
                return
            # Stretch the full visual sequence over the chosen action duration.
            progress=1-self.action_remaining/max(self.action_total,0.001)
            self.frame_index=min(len(frames)-1,int(progress*len(frames))) if frames else 0
            return
        if not frames:return
        self.elapsed+=dt
        duration=max(0.025,self.frame_duration.get(self.state,0.15))
        while self.elapsed>=duration:
            self.elapsed-=duration
            self.frame_index=(self.frame_index+1)%len(frames)

    def get_frame(self):
        frames=self.animations.get((self.state,self.direction),[])
        if not frames:return None
        return frames[self.frame_index%len(frames)]
