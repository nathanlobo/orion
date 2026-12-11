import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    EmitEvent,
    IncludeLaunchDescription,
    LogInfo,
    RegisterEventHandler,
)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PythonExpression
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    description_share = get_package_share_directory('orion_description')
    gazebo_share = get_package_share_directory('orion_gazebo')
    gz_sim_share = get_package_share_directory('ros_gz_sim')

    xacro_file = os.path.join(description_share, 'urdf', 'orion.urdf.xacro')
    full_controllers = os.path.join(gazebo_share, 'config', 'controllers.yaml')
    upper_controllers = os.path.join(gazebo_share, 'config', 'upper_body_controllers.yaml')
    upper_body_fixed = LaunchConfiguration('upper_body_fixed')
    controller_config = PythonExpression([
        "'", upper_controllers, "' if '", upper_body_fixed,
        "' == 'true' else '", full_controllers, "'",
    ])
    controller_name = PythonExpression([
        "'upper_body_controller' if '", upper_body_fixed,
        "' == 'true' else 'joint_group_position_controller'",
    ])
    bridge_config = os.path.join(gazebo_share, 'config', 'ros_gz_bridge.yaml')
    world = os.path.join(gazebo_share, 'worlds', 'orion_world.sdf')

    robot_description = ParameterValue(
        Command([
            'xacro ', xacro_file,
            ' upper_body_fixed:=', upper_body_fixed,
            ' controller_parameters:=', controller_config,
        ]),
        value_type=str,
    )

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gz_sim_share, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': '-r -v 3 ' + world,
            'on_exit_shutdown': 'true',
        }.items(),
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
        output='screen',
    )
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['--ros-args', '-p', 'config_file:=' + bridge_config],
        output='screen',
    )
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-name', 'orion', '-topic', '/robot_description',
            '-x', '0', '-y', '0', '-z',
            PythonExpression(["'0' if '", upper_body_fixed, "' == 'true' else '0.95'"]),
        ],
        output='screen',
    )
    joint_state_broadcaster = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'joint_state_broadcaster',
            '--controller-manager', '/controller_manager',
            '--controller-manager-timeout', '60',
            '--switch-timeout', '30',
        ],
        output='screen',
    )
    motion_controller = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            controller_name,
            '--controller-manager', '/controller_manager',
            '--controller-manager-timeout', '60',
            '--switch-timeout', '30',
        ],
        output='screen',
    )

    def continue_on_success(next_action, action_name):
        def on_exit(event, _context):
            if event.returncode == 0:
                return [next_action] if next_action is not None else []
            reason = f'{action_name} failed with exit code {event.returncode}'
            return [
                LogInfo(msg='ERROR: ' + reason + '; shutting down simulation.'),
                EmitEvent(event=Shutdown(reason=reason)),
            ]

        return on_exit

    return LaunchDescription([
        DeclareLaunchArgument(
            'upper_body_fixed',
            default_value='true',
            description=(
                'Anchor the base at 0.95 m for upper-body testing; '
                'false enables free-body mode.'
            ),
        ),
        gazebo,
        robot_state_publisher,
        bridge,
        spawn_robot,
        RegisterEventHandler(OnProcessExit(
            target_action=spawn_robot,
            on_exit=continue_on_success(joint_state_broadcaster, 'Robot spawn'),
        )),
        RegisterEventHandler(OnProcessExit(
            target_action=joint_state_broadcaster,
            on_exit=continue_on_success(motion_controller, 'Joint-state broadcaster spawner'),
        )),
        RegisterEventHandler(OnProcessExit(
            target_action=motion_controller,
            on_exit=continue_on_success(None, 'Motion-controller spawner'),
        )),
    ])
