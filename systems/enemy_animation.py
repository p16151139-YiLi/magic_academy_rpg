"""Enemy animation phase selection shared between game renderer and QA.

Normal enemies keep their approved 6+6 atlases. Elite 6+12 atlases use
separate windup, active and recover segments so three-hit combos and double
charges cannot accidentally show their impact pose during the telegraph.
"""


def choose_enemy_frame(enemy, meta):
    total=int(meta['frames'])
    if total < 6:
        raise ValueError('enemy move atlas needs at least six frames')
    move=enemy.current_move
    if move is not None and enemy.phase in ('telegraph','active','recover'):
        attack_total=int(meta.get('attack_frames',total))
        phase_counts=meta.get('attack_phase_counts',(3,2,attack_total-5))
        if len(phase_counts)!=3 or sum(map(int,phase_counts))!=attack_total or min(phase_counts)<1:
            raise ValueError('enemy attack atlas phase ranges invalid')
        offsets={'telegraph':0,'active':int(phase_counts[0]),
                 'recover':int(phase_counts[0])+int(phase_counts[1])}
        duration_key={'telegraph':'windup','active':'active','recover':'recovery'}[enemy.phase]
        duration=max(.001,float(move[duration_key]))
        ratio=min(.999,max(0.,enemy.phase_elapsed/duration))
        count=int(phase_counts[('telegraph','active','recover').index(enemy.phase)])
        return ('attack',offsets[enemy.phase]+min(count-1,int(ratio*count)))
    if enemy.phase in ('approach','reposition','return','patrol'):
        stride=max(.1,float(meta.get('walk_stride_px',10)))
        return ('move',int(enemy.walk_distance/stride)%total)
    return ('move',0)
