"""One source of truth for Magic Burst's four muzzle anchors.

Coordinates are pixel positions measured in the release frames of
``burst_cast_actor_4dir_12.png`` (160x112 cells). The player collision
rect is 24x18 and the actor is rendered midbottom=(rect.centerx,
rect.bottom+7), so sprite top-left is (player.centerx-80,player.centery-96).

Visual art, world ray, wall clipping, and damage must share the same source.
Only Magic Burst uses these offsets; approved other skills are unchanged.
"""
from math import hypot

FACE_AXES = {'down': (0.,1.), 'left': (-1.,0.),
             'right': (1.,0.), 'up': (0.,-1.)}
# Ring/core centers manually inspected in the final charged actor frame.
# All y positions use the in-game player controller's 24x18 foot collision
# rectangle rather than treating the 112-px art frame as its physics box.
BURST_RING_IN_CELL = {'down': (80,55), 'left': (56,54),
                      'right': (108,54), 'up': (80,32)}
BURST_CELL_SIZE = (160,112)
PLAYER_COLLIDER_SIZE = (24,18)
PLAYER_DRAW_BOTTOM_BONUS = 7


def burst_face(direction):
    """Match the four-direction player animator's dominant-axis facing."""
    if isinstance(direction,str):
        if direction not in FACE_AXES:raise ValueError(direction)
        return direction
    dx,dy = float(direction[0]),float(direction[1])
    return ('right' if dx>=0 else 'left') if abs(dx)>=abs(dy) else (
        'down' if dy>=0 else 'up')


def burst_direction(direction):
    """Only this authored 4-dir skill snaps attack to its actual pose."""
    return FACE_AXES[burst_face(direction)]


def burst_muzzle_offset(face):
    """Relative to player.collider.rect.center, in world pixels."""
    fx,fy=BURST_RING_IN_CELL[burst_face(face)]
    return (fx-BURST_CELL_SIZE[0]/2,
            fy - BURST_CELL_SIZE[1] + PLAYER_COLLIDER_SIZE[1]/2 + PLAYER_DRAW_BOTTOM_BONUS)


def burst_muzzle(center,direction):
    ox,oy=burst_muzzle_offset(direction)
    return (float(center[0])+ox,float(center[1])+oy)


def burst_beam_end(start,direction,reach=650):
    dx,dy=burst_direction(direction)
    return (start[0]+reach*dx,start[1]+reach*dy)
