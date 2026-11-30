"""Transient world-space illusion shared by both enemy combat systems."""
from dataclasses import dataclass


@dataclass
class MirrorDecoy:
    position: tuple
    remaining: float = 3.0
    hits: int = 2
    appearance: object = None

    @property
    def active(self):
        return self.remaining > 1e-8 and self.hits > 0

    @property
    def x(self):
        return self.position[0]

    @property
    def y(self):
        return self.position[1]

    radius = 12

    def take_hit(self, *_):
        self.hits -= 1
