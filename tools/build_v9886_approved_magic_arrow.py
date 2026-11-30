"""Rebuilds the approved V9.8.86 Magic Arrow 4x12 runtime atlas from the
approved 4x11 source sheet. Requires Pillow, and does not alter any other skill.

This script preserves the source actor, spell, and four cardinal directions.
The source image has 11 hand-authored frames per direction. A single stable
bow-charge hold is inserted per row to match the 12-frame gameplay timeline.
This is intentionally not represented as 12 new unique drawn frames.
"""
from pathlib import Path
import hashlib
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs/arrow_v9886/approved_magic_arrow_4dir_11frames.png'
DEST = ROOT / 'assets/characters/sprites/balanced_mage/combat_action_ranged.png'
COLS_SOURCE, ROWS = 11, 4
CELL_W, CELL_H = 160, 112
# The approved sheet was drawn as 11 sprites per row with 181px spacing.
# Its alpha art begins well within these crop windows. No scaling is applied
# independently per frame; consequently the mage cannot randomly grow.
X_CENTERS = [155 + col * 181 for col in range(COLS_SOURCE)]
SOURCE_ROW_HEIGHT = 181
SOURCE_CROP_HALF = 90
SCALE_FRAME = (105, 105)
POSITION = (27, 6)
# One inserted bow charge hold at output F08. Source F09 becomes output F10,
# aligned to the unchanged gameplay release event at index 9 / 0.300 s.
FRAME_MAP = [0, 1, 2, 3, 4, 5, 6, 6, 7, 8, 9, 10]


def build() -> Image.Image:
    source = Image.open(SOURCE).convert('RGBA')
    if source.size != (2172, 724):
        raise ValueError(f'Approved source was changed: size={source.size}')
    atlas = Image.new('RGBA', (12 * CELL_W, ROWS * CELL_H), (0, 0, 0, 0))
    for row in range(ROWS):
        y0 = row * SOURCE_ROW_HEIGHT
        for dest_col, source_col in enumerate(FRAME_MAP):
            cx = X_CENTERS[source_col]
            patch = source.crop((cx-SOURCE_CROP_HALF, y0, cx+SOURCE_CROP_HALF+1,
                                 y0+SOURCE_ROW_HEIGHT))
            if patch.getbbox() is None:
                raise ValueError(f'Empty art for face={row}, frame={source_col}')
            patch = patch.resize(SCALE_FRAME, Image.Resampling.LANCZOS)
            x = dest_col * CELL_W + POSITION[0]
            y = row * CELL_H + POSITION[1]
            atlas.alpha_composite(patch, (x, y))
    DEST.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(DEST, optimize=True)
    print('Runtime atlas:', DEST, atlas.size, hashlib.sha256(DEST.read_bytes()).hexdigest())
    return atlas


if __name__ == '__main__':
    build()
