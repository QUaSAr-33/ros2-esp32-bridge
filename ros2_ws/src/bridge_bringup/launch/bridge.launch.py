import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_dir = get_package_share_directory('bridge_bringup')
    params_file = os.path.join(pkg_dir, 'config', 'bridge_params.yaml')

    sim_arg = DeclareLaunchArgument('sim_mode', default_value='true')
    sim_mode = LaunchConfiguration('sim_mode')

    return LaunchDescription([
        sim_arg,
        Node(
            package='bridge_bringup',
            executable='hardware_discovery',
            name='hardware_discovery',
            parameters=[params_file, {'sim_mode': sim_mode}],
            output='screen',
        ),
        Node(
            package='bridge_bringup',
            executable='driver_manager',
            name='driver_manager',
            parameters=[params_file],
            output='screen',
        ),
        Node(
            package='bridge_bringup',
            executable='dynamic_interface',
            name='dynamic_interface',
            output='screen',
        ),
        Node(
            package='bridge_diagnostics',
            executable='imu_monitor',
            name='imu_monitor',
            parameters=[params_file],
            output='screen',
        ),
        Node(
            package='bridge_diagnostics',
            executable='gpio_commander',
            name='gpio_commander',
            parameters=[params_file],
            output='screen',
        ),
        Node(
            package='bridge_diagnostics',
            executable='bridge_health',
            name='bridge_health',
            output='screen',
        ),
    ])
