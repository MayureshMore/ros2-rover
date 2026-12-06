"""Saved maps load: every .yaml in maps/ points at a readable .pgm of the stated size."""

from pathlib import Path

import pytest
import yaml

MAPS = Path(__file__).resolve().parents[1] / 'maps'


def pgm_size(path):
    """Width and height from a binary PGM header (comments allowed)."""
    data = path.read_bytes()
    fields, pos = [], 0
    while len(fields) < 4:
        while data[pos : pos + 1].isspace():
            pos += 1
        if data[pos : pos + 1] == b'#':
            pos = data.index(b'\n', pos) + 1
            continue
        end = pos
        while not data[end : end + 1].isspace():
            end += 1
        fields.append(data[pos:end])
        pos = end
    assert fields[0] == b'P5', f'{path.name} is not a binary PGM'
    width, height = int(fields[1]), int(fields[2])
    assert len(data) - (pos + 1) == width * height, f'{path.name} pixel data is truncated'
    return width, height


@pytest.mark.parametrize('meta', sorted(MAPS.glob('*.yaml')), ids=lambda p: p.stem)
def test_map_loads(meta):
    info = yaml.safe_load(meta.read_text())
    image = MAPS / info['image']
    assert image.exists()
    assert image.stat().st_size < 1_000_000  # pre-commit rejects files over 1 MB
    width, height = pgm_size(image)
    assert info['resolution'] == pytest.approx(0.05)  # slam_toolbox.yaml resolution
    assert len(info['origin']) == 3 and width > 0 and height > 0


def test_sim_room_map_is_room_sized():
    info = yaml.safe_load((MAPS / 'rover_room_sim.yaml').read_text())
    width, height = pgm_size(MAPS / info['image'])
    # The world's room is 6 x 4 m inside its walls.
    assert width * info['resolution'] == pytest.approx(6.0, abs=0.3)
    assert height * info['resolution'] == pytest.approx(4.0, abs=0.3)
