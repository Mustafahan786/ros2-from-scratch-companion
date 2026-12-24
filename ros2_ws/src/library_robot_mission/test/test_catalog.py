"""Unit tests for the book catalog."""
import math
import os

from library_robot_mission.catalog import load_catalog, parse_catalog, yaw_to_quaternion
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
BOOKS = os.path.join(HERE, '..', 'config', 'books.yaml')

PLACE = {'x': 1.0, 'y': 2.0, 'yaw': 0.0}


def test_shipped_catalog_loads():
    catalog = load_catalog(BOOKS)
    assert 'ros2-from-scratch' in catalog.books
    assert catalog.desk.name == 'circulation desk'


def test_find_ignores_case_and_spaces():
    catalog = load_catalog(BOOKS)
    assert catalog.find('  ROS2 From Scratch ').book_id == 'ros2-from-scratch'
    assert catalog.find('ROS2-FROM-SCRATCH').book_id == 'ros2-from-scratch'
    assert catalog.find('no-such-book') is None


def test_missing_books_section_is_an_error():
    with pytest.raises(ValueError):
        parse_catalog({'desk': PLACE, 'dock': PLACE})


def test_bad_pose_is_an_error():
    data = {'desk': PLACE, 'dock': PLACE,
            'books': {'b': {'x': 'left', 'y': 0, 'yaw': 0}}}
    with pytest.raises(ValueError):
        parse_catalog(data)


def test_yaw_out_of_range_is_an_error():
    data = {'desk': PLACE, 'dock': PLACE,
            'books': {'b': {'x': 0, 'y': 0, 'yaw': 7.0}}}
    with pytest.raises(ValueError):
        parse_catalog(data)


@pytest.mark.parametrize('yaw', [0.0, math.pi / 2, -math.pi / 2, math.pi])
def test_quaternion_is_unit_and_round_trips(yaw):
    x, y, z, w = yaw_to_quaternion(yaw)
    assert x == 0.0 and y == 0.0
    assert math.isclose(z * z + w * w, 1.0)
    back = math.atan2(2 * w * z, 1 - 2 * z * z)
    assert math.isclose(math.cos(back), math.cos(yaw), abs_tol=1e-9)
    assert math.isclose(math.sin(back), math.sin(yaw), abs_tol=1e-9)
