"""The whole demo: simulation + Nav2 + the FetchBook action server.

Then, in another terminal:
    ros2 run library_robot_mission fetch_book --list
    ros2 run library_robot_mission fetch_book ros2-from-scratch
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    bringup = FindPackageShare('library_robot_bringup')
    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument('pick_time', default_value='3.0'),

        IncludeLaunchDescription(
            PathJoinSubstitution([bringup, 'launch', 'navigation.launch.py']),
            launch_arguments={'headless': LaunchConfiguration('headless'),
                              'rviz': LaunchConfiguration('rviz')}.items()),

        Node(package='library_robot_mission', executable='fetch_book_server',
             output='screen',
             parameters=[{'use_sim_time': True,
                          'pick_time': ParameterValue(LaunchConfiguration('pick_time'),
                                                      value_type=float)}]),
    ])
