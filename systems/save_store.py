"""Persistent save adapter. Browser (Pygbag) -> localStorage, desktop -> JSON files.
The original JSON defaults remain in the packaged game. No secrets/network required.
"""
import hashlib
import json
import os
import copy
import sys
from pathlib import Path

PREFIX = 'magic_academy_phase8_v2:'


PLAYER_DIR = Path(__file__).resolve().parents[1] / 'data/player'
SAVE_FILES = frozenset({'player_data.json', 'inventory.json', 'hotbar.json',
                        'world_state.json', 'location.json'})
SAVE_SLOTS = (1, 2, 3)
_active_slot = 1
# Fingerprints of the bundled samples used by older source builds.
_BUNDLED_SAMPLES = {'player_data.json': 'a5ac253ca7528bebf18fe8b22e8cfeeaae6c52c883f47477ee30ad557d676146', 'inventory.json': 'bc2787935759f722cf87a3723ba1e7183184ff4f55ed7c2b6dab8390bc32e0cc', 'hotbar.json': '490e98a08b5531c4ffccdfaa29cf73445ec577721740c7c484d45cb3c38aea65'}


def activate_slot(slot):
    if slot not in SAVE_SLOTS:
        raise ValueError(f'未知存檔槽：{slot}')
    global _active_slot
    _active_slot = slot


def desktop_data_dir():
    if not getattr(sys, 'frozen', False):
        return None
    xdg = os.environ.get('XDG_DATA_HOME')
    root = Path(xdg) if xdg and Path(xdg).is_absolute() else Path.home() / '.local/share'
    return root / 'magic-academy'


def _slot_path(path, slot):
    if path.parent != PLAYER_DIR or path.name not in SAVE_FILES:
        return path
    desktop = desktop_data_dir()
    if desktop is not None:
        return desktop / 'slots' / str(slot) / path.name
    folder = PLAYER_DIR / 'slots' / str(slot)
    if slot == 1 and not (folder / 'player_data.json').exists():
        if _read_browser(folder / 'player_data.json', _storage()) is None and _has_legacy_slot():
            return path
    return folder / path.name


def slot_player(slot):
    data = read_json(PLAYER_DIR / 'player_data.json', slot=slot)
    if isinstance(data, dict) and data.get('class_id') in (
            'melee_mage', 'ranged_mage', 'balanced_mage'):
        return data
    return None


def slot_has_data(slot):
    return any(_slot_path(PLAYER_DIR / name, slot).exists()
               or read_json(PLAYER_DIR / name, slot=slot) is not None
               for name in SAVE_FILES)


def _storage():
    try:
        import platform
        win = getattr(platform, 'window', None)
        if win is not None:
            return getattr(win, 'localStorage', None)
    except Exception:
        pass
    try:
        import js
        return js.window.localStorage
    except Exception:
        return None


def _key(path):
    path = Path(path)
    return PREFIX + path.as_posix().split('/data/')[-1]


def _restore_browser_text(value):
    # Earlier WebAssembly builds transported UTF-8 as Latin-1 repeatedly.
    if isinstance(value, dict):
        return {key: _restore_browser_text(text) for key, text in value.items()}
    if isinstance(value, list):
        return [_restore_browser_text(text) for text in value]
    if not isinstance(value, str):
        return value
    decoded = value
    while not decoded.isascii():
        try:
            decoded = decoded.encode('latin-1').decode('utf-8')
        except (UnicodeEncodeError, UnicodeDecodeError):
            break
        if any('㐀' <= char <= '鿿' for char in decoded):
            return decoded
    return value


def _read_browser(path, storage):
    if storage is not None and '/data/' in path.as_posix():
        try:
            saved = storage.getItem(_key(path))
            if saved is not None and str(saved) not in ('null', 'undefined', 'None', ''):
                return _restore_browser_text(json.loads(str(saved)))
        except Exception as ex:
            print('localStorage read failed', type(ex).__name__)
    return None


def _is_bundled_sample(path):
    digest = _BUNDLED_SAMPLES.get(path.name)
    if not digest:
        return False
    try:
        return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest() == digest
    except OSError:
        return False


def _has_legacy_slot():
    storage = _storage()
    for name in SAVE_FILES:
        path = PLAYER_DIR / name
        if _read_browser(path, storage) is not None or (path.exists() and not _is_bundled_sample(path)):
            return True
    return False


def read_json(path, default=None, *, slot=None):
    slot = _active_slot if slot is None else slot
    path = _slot_path(Path(path), slot)
    storage = _storage()
    saved = _read_browser(path, storage)
    if saved is not None:
        return saved
    try:
        with path.open(encoding='utf-8') as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return copy.deepcopy(default)


def write_json(path, data):
    path = _slot_path(Path(path), _active_slot)
    dumped = json.dumps(data, ensure_ascii=False, indent=2)
    saved_browser = False
    storage = _storage()
    if storage is not None and '/data/' in path.as_posix():
        try:
            storage.setItem(_key(path), json.dumps(data, ensure_ascii=True))
            saved_browser = True
        except Exception as ex:
            print('localStorage write failed', type(ex).__name__)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(path.name + '.tmp')
        temp.write_text(dumped, encoding='utf-8')
        os.replace(temp, path)
        return
    except OSError:
        if not saved_browser:
            raise
