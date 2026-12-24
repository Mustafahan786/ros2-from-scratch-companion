"""Check that the xacro builds a valid robot with the frames Nav2 needs."""
import os
import xml.etree.ElementTree as ET

import xacro

HERE = os.path.dirname(os.path.abspath(__file__))
URDF = os.path.join(HERE, '..', 'urdf', 'library_robot.urdf.xacro')


def _robot():
    return ET.fromstring(xacro.process_file(URDF).toxml())


def test_frames_exist():
    links = {link.get('name') for link in _robot().findall('link')}
    for name in ('base_footprint', 'base_link', 'lidar_link',
                 'left_wheel_link', 'right_wheel_link'):
        assert name in links


def test_tree_is_connected():
    robot = _robot()
    links = {link.get('name') for link in robot.findall('link')}
    children = {j.find('child').get('link') for j in robot.findall('joint')}
    roots = links - children
    assert roots == {'base_footprint'}


def test_wheels_are_continuous():
    joints = {j.get('name'): j.get('type') for j in _robot().findall('joint')}
    assert joints['left_wheel_joint'] == 'continuous'
    assert joints['right_wheel_joint'] == 'continuous'


def test_masses_are_positive():
    for inertial in _robot().iter('inertial'):
        assert float(inertial.find('mass').get('value')) > 0.0
