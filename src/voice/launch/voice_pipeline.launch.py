from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'enable_motion',
            default_value='true',
            description='Enable LLM locomotion goals and /cmd_vel output',
        ),
        Node(
            package='orion_voice',
            executable='audio_receiver',
            name='audio_receiver_node',
            output='screen'
        ),
        Node(
            package='orion_voice',
            executable='command_parser',
            name='command_parser_node',
            output='screen'
        ),
        Node(
            package='orion_voice',
            executable='llm_brain',
            name='llm_brain_node',
            parameters=[{
                'enable_motion': ParameterValue(
                    LaunchConfiguration('enable_motion'),
                    value_type=bool,
                ),
            }],
            output='screen'
        ),
        Node(
            package='orion_voice',
            executable='tts_node',
            name='tts_node',
            output='screen'
        ),
    ])
