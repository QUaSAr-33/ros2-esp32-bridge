import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'bridge_bringup'

setup(
    name=package_name,
    version='0.2.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='admirer',
    maintainer_email='axlan.shah33@gmail.com',
    description='Plug-and-play ROS2-ESP32 hardware discovery, driver selection, pin configuration, and dynamic bidirectional bridge.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'hardware_discovery = bridge_bringup.hardware_discovery_node:main',
            'driver_manager = bridge_bringup.driver_manager_node:main',
            'dynamic_interface = bridge_bringup.dynamic_interface_node:main',
        ],
    },
)
