import os

from ament_index_python.packages import get_package_share_directory, PackageNotFoundError
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_share = get_package_share_directory('orion_description')
    default_urdf_path = os.path.join(pkg_share, 'urdf', 'orion.urdf.xacro')
    default_rviz_config = os.path.join(pkg_share, 'config', 'orion.rviz')

    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    gui = LaunchConfiguration('gui', default='true')
    rviz_config = LaunchConfiguration('rvizconfig', default=default_rviz_config)

    robot_description_content = ParameterValue(
        Command([
            'xacro ', LaunchConfiguration('model', default=default_urdf_path),
            ' upper_body_fixed:=false'
        ]),
        value_type=str
    )

    # Check available joint state publishers
    try:
        get_package_share_directory('joint_state_publisher_gui')
        has_jsp_gui = True
    except PackageNotFoundError:
        has_jsp_gui = False

    try:
        get_package_share_directory('joint_state_publisher')
        has_jsp = True
    except PackageNotFoundError:
        has_jsp = False

    nodes = [
        DeclareLaunchArgument(
            name='model',
            default_value=default_urdf_path,
            description='Absolute path to robot xacro/urdf file'
        ),
        DeclareLaunchArgument(
            name='use_sim_time',
            default_value='false',
            description='Use simulation (Gazebo) clock if true'
        ),
        DeclareLaunchArgument(
            name='gui',
            default_value='true',
            description='Flag to enable joint_state_publisher_gui if available'
        ),
        DeclareLaunchArgument(
            name='rvizconfig',
            default_value=default_rviz_config,
            description='Absolute path to rviz config file'
        ),
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{
                'robot_description': robot_description_content,
                'use_sim_time': use_sim_time
            }]
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_config]
        )
    ]

    if has_jsp_gui:
        nodes.append(
            Node(
                package='joint_state_publisher_gui',
                executable='joint_state_publisher_gui',
                name='joint_state_publisher_gui',
                output='screen',
                condition=IfCondition(gui)
            )
        )
    if has_jsp:
        nodes.append(
            Node(
                package='joint_state_publisher',
                executable='joint_state_publisher',
                name='joint_state_publisher',
                output='screen',
                condition=UnlessCondition(gui) if has_jsp_gui else None
            )
        )
    if not has_jsp_gui and not has_jsp:
        nodes.append(
            LogInfo(
                msg=(
                    'Neither joint_state_publisher_gui nor joint_state_publisher '
                    'is installed. Install with: sudo apt install '
                    'ros-jazzy-joint-state-publisher-gui'
                )
            )
        )

    return LaunchDescription(nodes)
