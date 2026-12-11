import os

from setuptools import find_packages, setup

package_name = 'orion_description'
source_root = os.path.dirname(os.path.abspath(__file__))


def get_data_files():
    data_files = [
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ]
    for directory in ['launch', 'urdf', 'config']:
        source_directory = os.path.join(source_root, directory)
        if os.path.isdir(source_directory):
            for root, _, files in os.walk(source_directory):
                valid_files = [
                    os.path.relpath(os.path.join(root, name), os.getcwd())
                    for name in files if not name.startswith('.')
                ]
                if valid_files:
                    dest = os.path.join('share', package_name, os.path.relpath(root, source_root))
                    data_files.append((dest, valid_files))
    return data_files


setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=get_data_files(),
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='nathanlobo',
    maintainer_email='nathanlobo@todo.todo',
    description='Modular 30-DOF Orion humanoid robot description',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
        ],
    },
)
