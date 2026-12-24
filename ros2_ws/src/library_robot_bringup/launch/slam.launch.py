"""Map the library: the simulation + slam_toolbox + RViz.

Drive with teleop_twist_keyboard, then save the map:
    ros2 run teleop_twist_keyboard teleop_twist_keyboard
    ros2 run nav2_map_server map_saver_cli -f ~/library_map
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    bringup = FindPackageShare('library_robot_bringup')
    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('rviz', default_value='true'),

        IncludeLaunchDescription(
            PathJoinSubstitution([bringup, 'launch', 'sim.launch.py']),
            launch_arguments={'headless': LaunchConfiguration('headless')}.items()),

        IncludeLaunchDescription(
            PathJoinSubstitution(
                [FindPackageShare('slam_toolbox'), 'launch', 'online_async_launch.py']),
            launch_arguments={
                'slam_params_file': PathJoinSubstitution([bringup, 'config', 'slam_params.yaml']),
                'use_sim_time': 'true'}.items()),

        Node(package='rviz2', executable='rviz2', output='log',
             arguments=['-d', PathJoinSubstitution([bringup, 'rviz', 'library.rviz'])],
             parameters=[{'use_sim_time': True}],
             condition=IfCondition(LaunchConfiguration('rviz'))),
    ])
