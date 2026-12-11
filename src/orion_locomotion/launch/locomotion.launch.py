from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='orion_locomotion',
            executable='walking_controller',
            name='walking_controller',
            parameters=[{'use_sim_time': True}],
            output='screen',
        ),
    ])
