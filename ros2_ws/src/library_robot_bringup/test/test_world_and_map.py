"""Check that the map, the world and the book catalog agree with each other."""
import math
import os
import xml.etree.ElementTree as ET

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, '..')
BOOKS = os.path.join(PKG, '..', 'library_robot_mission', 'config', 'books.yaml')
ROBOT_RADIUS = 0.22


def load_map():
    with open(os.path.join(PKG, 'maps', 'library_map.yaml')) as f:
        meta = yaml.safe_load(f)
    with open(os.path.join(PKG, 'maps', meta['image']), 'rb') as f:
        data = f.read()
    # P5 header: magic, a comment line, width height, maxval
    lines = data.split(b'\n', 4)
    assert lines[0] == b'P5'
    width, height = (int(v) for v in lines[2].split())
    pixels = lines[4]
    assert len(pixels) == width * height
    return meta, width, height, pixels


def pixel(meta, width, height, pixels, x, y):
    res = meta['resolution']
    i = int((x - meta['origin'][0]) / res)
    j = int((y - meta['origin'][1]) / res)
    if not (0 <= i < width and 0 <= j < height):
        return None
    return pixels[(height - 1 - j) * width + i]  # PGM rows start at the top


def all_places():
    with open(BOOKS) as f:
        catalog = yaml.safe_load(f)
    places = {'desk': catalog['desk'], 'dock': catalog['dock']}
    places.update(catalog['books'])
    return places


def test_map_metadata():
    meta, width, height, _ = load_map()
    assert meta['resolution'] == 0.05
    assert width > 0 and height > 0


def test_every_pickup_pose_has_room_for_the_robot():
    meta, width, height, pixels = load_map()
    for name, p in all_places().items():
        for k in range(16):
            a = 2 * math.pi * k / 16
            for r in (0.0, ROBOT_RADIUS + 0.1):
                value = pixel(meta, width, height, pixels,
                              p['x'] + r * math.cos(a), p['y'] + r * math.sin(a))
                assert value == 254, f'{name}: not free at radius {r:.2f} m'


def test_every_book_faces_a_shelf():
    meta, width, height, pixels = load_map()
    with open(BOOKS) as f:
        books = yaml.safe_load(f)['books']
    for name, p in books.items():
        hit = None
        for k in range(1, 40):  # look ahead up to 2 m
            d = k * 0.05
            v = pixel(meta, width, height, pixels,
                      p['x'] + d * math.cos(p['yaw']), p['y'] + d * math.sin(p['yaw']))
            if v == 0:
                hit = d
                break
        assert hit is not None and hit < 1.0, f'{name}: no shelf within 1 m ahead'


def test_world_is_valid_sdf_with_the_needed_systems():
    root = ET.parse(os.path.join(PKG, 'worlds', 'library.sdf')).getroot()
    world = root.find('world')
    plugins = {p.get('filename') for p in world.findall('plugin')}
    assert 'gz-sim-sensors-system' in plugins  # needed for the lidar
    assert 'gz-sim-physics-system' in plugins
    names = {m.get('name') for m in world.findall('model')}
    assert {'shelf_a', 'shelf_b', 'shelf_c', 'circulation_desk'} <= names


def test_yaml_configs_parse():
    for name in ('nav2_params.yaml', 'slam_params.yaml', 'gz_bridge.yaml'):
        with open(os.path.join(PKG, 'config', name)) as f:
            assert yaml.safe_load(f)


def test_nav2_uses_the_frames_the_simulation_publishes():
    with open(os.path.join(PKG, 'config', 'nav2_params.yaml')) as f:
        params = yaml.safe_load(f)
    assert params['amcl']['ros__parameters']['base_frame_id'] == 'base_footprint'
    for costmap in ('local_costmap', 'global_costmap'):
        p = params[costmap][costmap]['ros__parameters']
        assert p['robot_base_frame'] == 'base_footprint'
