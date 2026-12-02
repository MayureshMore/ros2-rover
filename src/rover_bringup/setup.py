from glob import glob

from setuptools import find_packages, setup

package_name = 'rover_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/rviz', glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Mayuresh More',
    maintainer_email='m_more1@u.pacific.edu',
    description='Launch files and configuration that bring up the rover stack.',
    license='TODO',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'sim_cmd_vel = rover_bringup.sim_cmd_vel:main',
        ],
    },
)
