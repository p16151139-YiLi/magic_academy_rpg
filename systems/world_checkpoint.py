"""Save and validate the current player's map and foot position."""
from pathlib import Path

from systems.save_store import read_json, write_json

PATH = Path(__file__).resolve().parents[1] / 'data/player/location.json'


def read_checkpoint():
    data = read_json(PATH, {})
    if not isinstance(data, dict):
        return None
    position = data.get('position')
    if (not isinstance(data.get('map_id'), str)
            or not isinstance(data.get('class_id'), str)
            or not isinstance(position, list) or len(position) != 2
            or any(type(value) is not int for value in position)):
        return None
    return data


def write_checkpoint(map_id, position, class_id):
    data = {'map_id': map_id, 'position': list(position), 'class_id': class_id}
    if read_checkpoint() != data:
        write_json(PATH, data)
