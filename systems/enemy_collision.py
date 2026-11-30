"""World-space enemy/terrain geometry. No pygame dependency.

The attack blockers intentionally reuse the map's real collision rectangles.
Future battle maps may supply terrain_policies objects to describe low covers,
transparent fences etc. A solid map rectangle blocks ALL combat channels by
DEFAULT; an explicit override is required to let an attack pass through.
"""
from dataclasses import dataclass
from math import hypot
from typing import Optional


@dataclass(frozen=True)
class RectF:
    x: float
    y: float
    width: float
    height: float

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)

    @property
    def left(self): return self.x
    @property
    def right(self): return self.x + self.width
    @property
    def top(self): return self.y
    @property
    def bottom(self): return self.y + self.height

    def inflated(self, px, py):
        return RectF(self.x - px, self.y - py,
                     self.width + 2 * px, self.height + 2 * py)

    def intersects(self, other):
        return (self.left < other.right and self.right > other.left and
                self.top < other.bottom and self.bottom > other.top)

    def contains(self, point):
        x, y = point
        return self.left <= x <= self.right and self.top <= y <= self.bottom


def rect_of(value):
    if isinstance(value, RectF):
        return value
    if isinstance(value, dict):
        if 'rect' in value:
            return rect_of(value['rect'])
        return RectF(float(value['x']), float(value['y']),
                     float(value.get('width', value.get('w'))),
                     float(value.get('height', value.get('h'))))
    if isinstance(value, (list, tuple)) and len(value) == 4:
        return RectF(*map(float, value))
    return RectF(float(value.x), float(value.y), float(value.width), float(value.height))


@dataclass(frozen=True)
class Terrain:
    rect: RectF
    blocks_move: bool = True
    blocks_los: bool = True
    blocks_projectile: bool = True
    blocks_beam: bool = True
    blocks_melee: bool = True
    blocks_aoe: bool = True
    blocks_dash: bool = True

    def blocks(self, channel):
        aliases = {'movement': 'move', 'vision': 'los', 'ground': 'aoe'}
        key = aliases.get(channel, channel)
        return bool(getattr(self, 'blocks_' + key))


def terrain_from(value):
    if isinstance(value, Terrain): return value
    if hasattr(value, 'blocks') and hasattr(value, 'rect'): return value
    if isinstance(value, dict):
        # Policy objects are additive and can be reused by later battle maps.
        # 'floor' permits both walking and attacks. 'fence' blocks walking only.
        kind = value.get('type', 'wall')
        if kind not in ('wall', 'cover', 'fence', 'floor'):
            raise ValueError('unsupported terrain type: ' + str(kind))
        presets = {
            'wall': dict(),
            'cover': dict(blocks_los=False, blocks_projectile=True,
                          blocks_beam=True, blocks_aoe=True),
            'fence': dict(blocks_los=False, blocks_projectile=False,
                          blocks_beam=False, blocks_melee=True, blocks_aoe=False),
            'floor': dict.fromkeys(('blocks_move', 'blocks_los', 'blocks_projectile',
                                    'blocks_beam', 'blocks_melee', 'blocks_aoe',
                                    'blocks_dash'), False),
        }
        overrides = dict(presets[kind])
        for name in Terrain.__dataclass_fields__:
            if name.startswith('blocks_') and name in value:
                overrides[name] = bool(value[name])
        return Terrain(rect_of(value), **overrides)
    return Terrain(rect_of(value))


def terrain_list(solids, extra=()):
    return [terrain_from(i) for i in list(solids) + list(extra)]


def first_rect_fraction(a, b, rect, margin_x=0, margin_y=0) -> Optional[float]:
    """Exact segment-vs-inflated AABB; returns fraction [0,1] or None."""
    r = rect_of(rect).inflated(float(margin_x), float(margin_y))
    dx, dy = float(b[0]) - float(a[0]), float(b[1]) - float(a[1])
    t0, t1 = 0.0, 1.0
    for start, speed, low, high in ((a[0], dx, r.left, r.right),
                                    (a[1], dy, r.top, r.bottom)):
        if abs(speed) < 1e-12:
            if not (low <= start <= high): return None
        else:
            near, far = (low - start) / speed, (high - start) / speed
            if near > far: near, far = far, near
            t0 = max(t0, near)
            t1 = min(t1, far)
            if t0 > t1: return None
    return max(0.0, t0)


def first_block(a, b, terrain, channel, radius=0, margin_y=None):
    if margin_y is None: margin_y = radius
    closest = None
    for obj in terrain:
        item = terrain_from(obj)
        if not item.blocks(channel): continue
        t = first_rect_fraction(a, b, item.rect, radius, margin_y)
        if t is not None and (closest is None or t < closest):
            closest = t
    return closest


def line_clear(a, b, terrain, channel='los'):
    return first_block(a, b, terrain, channel) is None


def point_clear(point, size, terrain, bounds=None, ignore=()):
    w, h = size
    actor = RectF(point[0] - w / 2, point[1] - h / 2, w, h)
    if bounds is not None:
        limit = rect_of(bounds)
        if (actor.left < limit.left or actor.right > limit.right or
                actor.top < limit.top or actor.bottom > limit.bottom):
            return False
    return not any(actor.intersects(terrain_from(obj).rect)
                   for obj in list(terrain) + list(ignore)
                   if terrain_from(obj).blocks_move)


def swept_move(pos, delta, size, terrain, bounds=None, ignore=(), channel='move'):
    """Axis sweep with sliding; cannot tunnel through thin solid at large dt."""
    x, y = map(float, pos)
    w, h = map(float, size)
    blockers = list(terrain) + list(ignore)
    for axis in (0, 1):
        distance = float(delta[axis])
        if abs(distance) < 1e-12: continue
        start = (x, y)
        end = (x + distance, y) if axis == 0 else (x, y + distance)
        fraction = first_block(start, end, blockers, channel, w / 2, h / 2)
        if fraction is not None:
            # A tiny world-space guard stops overlap caused by float roundoff.
            fraction = max(0.0, fraction - min(0.0001, 0.001 / abs(distance)))
        else:
            fraction = 1.0
        if axis == 0: x += distance * fraction
        else: y += distance * fraction
        if bounds is not None:
            limit = rect_of(bounds)
            x = max(limit.left + w/2, min(x, limit.right - w/2))
            y = max(limit.top + h/2, min(y, limit.bottom - h/2))
    return x, y


def in_cone(origin, facing, target, distance, half_angle, body_radius=0):
    dx, dy = target[0] - origin[0], target[1] - origin[1]
    r = hypot(dx, dy)
    if r > distance + body_radius: return False
    if r <= body_radius: return True
    dot = (dx * facing[0] + dy * facing[1]) / max(r, 1e-8)
    from math import cos, radians
    return dot >= cos(radians(half_angle))


def aoe_reaches(center, target, radius, target_radius, terrain):
    if hypot(target[0] - center[0], target[1] - center[1]) > radius + target_radius:
        return False
    return line_clear(center, target, terrain, 'aoe')
