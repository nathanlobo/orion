from glob import glob
import os

from setuptools import find_packages, setup


package_name = 'orion_locomotion'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='nathanlobo',
    maintainer_email='nathanlobo@todo.todo',
    description='Simulation-only open-loop walking control for Orion',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'walking_controller = orion_locomotion.walking_controller:main',
        ],
    },
)
