"""Gazebo Harmonic library world + the robot + the ROS-Gazebo bridge.

Arguments:
    headless:=true   run Gazebo without its window (server only, for CI)
    x:=1.0 y:=1.0 yaw:=0.0   where the robot starts (the charging dock)
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    bringup = FindPackageShare('library_robot_bringup')
    world = PathJoinSubstitution([bringup, 'worlds', 'library.sdf'])
    bridge_config = PathJoinSubstitution([bringup, 'config', 'gz_bridge.yaml'])
    urdf = PathJoinSubstitution(
        [FindPackageShare('library_robot_description'), 'urdf', 'library_robot.urdf.xacro'])
    gz_launch = PathJoinSubstitution(
        [FindPackageShare('ros_gz_sim'), 'launch', 'gz_sim.launch.py'])

    headless = LaunchConfiguration('headless')
    robot_description = ParameterValue(Command(['xacro ', urdf]), value_type=str)

    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('x', default_value='1.0'),
        DeclareLaunchArgument('y', default_value='1.0'),
        DeclareLaunchArgument('yaw', default_value='0.0'),

        # Gazebo: with its window, or as a headless server with offscreen rendering
        IncludeLaunchDescription(
            gz_launch,
            launch_arguments={'gz_args': [world, ' -r'], 'on_exit_shutdown': 'true'}.items(),
            condition=UnlessCondition(headless)),
        IncludeLaunchDescription(
            gz_launch,
            launch_arguments={'gz_args': [world, ' -r -s --headless-rendering'],
                              'on_exit_shutdown': 'true'}.items(),
            condition=IfCondition(headless)),

        Node(package='robot_state_publisher', executable='robot_state_publisher',
             parameters=[{'robot_description': robot_description, 'use_sim_time': True}]),

        Node(package='ros_gz_sim', executable='create', output='screen',
             arguments=['-topic', 'robot_description', '-name', 'library_robot',
                        '-x', LaunchConfiguration('x'), '-y', LaunchConfiguration('y'),
                        '-z', '0.02', '-Y', LaunchConfiguration('yaw')]),

        Node(package='ros_gz_bridge', executable='parameter_bridge', output='screen',
             parameters=[{'config_file': bridge_config, 'use_sim_time': True}]),
    ])
