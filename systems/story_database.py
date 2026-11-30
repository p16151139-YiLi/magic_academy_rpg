"""Versioned story continuity and dialogue used by the game."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def chronicle():
    path = Path(__file__).resolve().parents[1] / 'data/story/chronicle.json'
    return json.loads(path.read_text(encoding='utf-8'))


def scene_pages(scene_id):
    return tuple(chronicle()['scenes'][scene_id])
