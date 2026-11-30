"""V9.8.66: four-direction casting offsets measured from the in-game 64px
ranged_mage/cast.png (rendered at 96px).  Pure geometry, no Pygame needed.

The star mage remains the same character in every facing.  The staff crystal
gets its own VFX origin; Meteor Shower impacts at the clamped world target,
not at a misleading sideways-rotated decal.
"""

DIRECTIONS=('down','left','right','up')
# Pixel centers of the existing star staff jewel in each row of cast.png.
# Inspect before changing the actor sheet or its 96x96 display size.
STAFF_JEWEL_PX64={
    'down': (16,11),
    'left': (14,19),
    'right': (44,19),
    'up': (48,14),
}


def cardinal_from_aim(direction, fallback='down'):
    """Choose the actor facing from the SAME vector stored by CombatSkills."""
    if direction is None:return fallback
    dx,dy=map(float,direction)
    if abs(dx)+abs(dy)<1e-8:return fallback
    if abs(dx)>abs(dy):return 'right' if dx>0 else 'left'
    return 'down' if dy>0 else 'up'


def staff_jewel_world(player_world_center, facing):
    """Actual star jewel position when PlayerEntity draws 64px actor at 96px.

    PlayerController footprint is 24x18 and sprite midbottom is foot.bottom+7.
    This is independent of the actor's current animation frame and camera.
    """
    if facing not in STAFF_JEWEL_PX64:raise ValueError(facing)
    x,y=map(float,player_world_center)
    px,py=STAFF_JEWEL_PX64[facing]
    # 96px actor image left=footprint center-48; top=center+9+7-96=center-80.
    return (x-48+px*1.5,y-80+py*1.5)


def meteor_sheet_center_for_target(target, size):
    """Place the source meteor circle (y~173 of 256) on the actual hit point.

    The tall falling meteors extend UP from the circle.  Do not simply center
    the 256px source canvas on the target, which displaces the ground ring.
    """
    x,y=map(float,target)
    return (x,y-(173-128)*float(size)/256.)


def directional_preview_target(actor, facing, distance=165):
    """Review-only world goal; live Meteor uses actual mouse + obstruction."""
    x,y=actor
    delta={'down':(0,1),'left':(-1,0),'right':(1,0),'up':(0,-1)}[facing]
    return (x+delta[0]*distance,y+delta[1]*distance)
