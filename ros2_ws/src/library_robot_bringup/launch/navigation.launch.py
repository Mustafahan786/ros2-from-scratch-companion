"""Navigate in the library: the simulation + Nav2 on the saved map + RViz.

Nav2's servers are started one by one here (instead of nav2_bringup's
bringup_launch.py), so you can see exactly which nodes Nav2 needs and which
lifecycle manager brings each one up.
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

LOCALIZATION = ['map_server', 'amcl']
NAVIGATION = ['controller_server', 'planner_server', 'behavior_server', 'bt_navigator']


def generate_launch_description():
    bringup = FindPackageShare('library_robot_bringup')
    params = PathJoinSubstitution([bringup, 'config', 'nav2_params.yaml'])
    map_yaml = LaunchConfiguration('map')
    sim = {'use_sim_time': True}

    def server(package, name):
        return Node(package=package, executable=name, name=name, output='screen',
                    parameters=[params, sim])

    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument(
            'map', default_value=PathJoinSubstitution([bringup, 'maps', 'library_map.yaml'])),

        IncludeLaunchDescription(
            PathJoinSubstitution([bringup, 'launch', 'sim.launch.py']),
            launch_arguments={'headless': LaunchConfiguration('headless')}.items()),

        # Localization: the saved map, and AMCL to find the robot on it
        Node(package='nav2_map_server', executable='map_server', name='map_server',
             output='screen', parameters=[params, sim, {'yaml_filename': map_yaml}]),
        server('nav2_amcl', 'amcl'),
        Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
             name='lifecycle_manager_localization', output='screen',
             parameters=[sim, {'autostart': True, 'node_names': LOCALIZATION}]),

        # Navigation: plan, follow, recover, and the behavior tree that runs them
        server('nav2_controller', 'controller_server'),
        server('nav2_planner', 'planner_server'),
        server('nav2_behaviors', 'behavior_server'),
        server('nav2_bt_navigator', 'bt_navigator'),
        Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
             name='lifecycle_manager_navigation', output='screen',
             parameters=[sim, {'autostart': True, 'node_names': NAVIGATION}]),

        Node(package='rviz2', executable='rviz2', output='log',
             arguments=['-d', PathJoinSubstitution([bringup, 'rviz', 'library.rviz'])],
             parameters=[sim],
             condition=IfCondition(LaunchConfiguration('rviz'))),
    ])
