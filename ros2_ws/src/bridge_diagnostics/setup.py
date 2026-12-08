from setuptools import find_packages, setup

package_name = 'bridge_diagnostics'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='admirer',
    maintainer_email='axlan.shah33@gmail.com',
    description='ROS2 ESP32 Bridge verification and diagnostics nodes.',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'imu_monitor = bridge_diagnostics.imu_monitor_node:main',
            'gpio_commander = bridge_diagnostics.gpio_commander_node:main',
            'bridge_health = bridge_diagnostics.bridge_health_node:main',
        ],
    },
)
