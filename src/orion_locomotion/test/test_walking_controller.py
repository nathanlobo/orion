import math

from geometry_msgs.msg import Twist
from orion_locomotion.gait import (
    gait_pose,
    JOINT_NAMES,
    pitch_balance_correction,
)
from orion_locomotion.walking_controller import WalkingController
import rclpy
from sensor_msgs.msg import Imu, JointState
from std_msgs.msg import String


class CapturingPublisher:
    def __init__(self):
        self.message = None

    def publish(self, message):
        self.message = message


def test_imu_pitch_sign_and_backward_lean_joint_corrections():
    rclpy.init()
    controller = WalkingController()
    publisher = CapturingPublisher()
    controller.command_pub = publisher
    try:
        angle = 0.1
        forward = Imu()
        forward.orientation.y = math.sin(angle / 2.0)
        forward.orientation.w = math.cos(angle / 2.0)
        controller._imu_callback(forward)
        assert controller._pitch > 0.0

        backward = Imu()
        backward.orientation.y = -math.sin(angle / 2.0)
        backward.orientation.w = math.cos(angle / 2.0)
        controller._imu_callback(backward)
        assert controller._pitch < 0.0

        controller._joint_state_ready = True
        controller._state = 'walk'
        controller._pitch = -0.1
        controller._filtered_pitch_rate = 0.0
        controller._imu_stamp_ns = controller._now_ns()
        controller._goal_action = 'walk'
        controller._goal_distance_sign = 1.0
        controller._goal_magnitude = 0.25
        controller._step_distance = 0.05
        controller._step_elapsed = 0.6
        controller._control_tick()

        expected = dict(zip(JOINT_NAMES, gait_pose(
            step_index=0,
            phase=0.75,
            step_length=0.05,
            direction=1.0,
            first_step=True,
        )))
        command = dict(zip(JOINT_NAMES, publisher.message.data))
        correction = pitch_balance_correction(-0.1, 0.0)
        assert math.isclose(
            command['waist_pitch_joint'],
            expected['waist_pitch_joint'] + correction,
            abs_tol=1e-6,
        )
        for side in ('left', 'right'):
            assert math.isclose(
                command[f'{side}_hip_pitch_joint'],
                expected[f'{side}_hip_pitch_joint'] + correction * 0.5,
                abs_tol=1e-6,
            )
            assert math.isclose(
                command[f'{side}_ankle_pitch_joint'],
                expected[f'{side}_ankle_pitch_joint'] - correction * 0.5,
                abs_tol=1e-6,
            )
    finally:
        controller.destroy_node()
        rclpy.shutdown()


def test_negative_roll_lean_commands_opposite_ankle_compensation():
    rclpy.init()
    controller = WalkingController()
    publisher = CapturingPublisher()
    controller.command_pub = publisher
    try:
        controller._joint_state_ready = True
        controller._state = 'walk'
        controller._roll = -0.1
        controller._imu_stamp_ns = controller._now_ns()
        controller._step_distance = 0.05
        controller._control_tick()

        command = dict(zip(JOINT_NAMES, publisher.message.data))
        for side in ('left', 'right'):
            assert command[f'{side}_hip_roll_joint'] > 0.0
            assert command[f'{side}_ankle_roll_joint'] < 0.0
    finally:
        controller.destroy_node()
        rclpy.shutdown()


def test_small_manual_velocity_uses_stride_within_gait_limit():
    rclpy.init()
    controller = WalkingController()
    publisher = CapturingPublisher()
    controller.command_pub = publisher
    try:
        now_ns = controller._now_ns()
        controller._joint_state_ready = True
        controller._state = 'manual'
        controller._manual_linear = 0.01
        controller._manual_angular = 0.0
        controller._manual_stamp_ns = now_ns
        controller._imu_stamp_ns = now_ns
        controller._control_tick()

        assert len(publisher.message.data) == len(JOINT_NAMES)
    finally:
        controller.destroy_node()
        rclpy.shutdown()


def test_goal_completion_enters_landing_not_standing():
    rclpy.init()
    controller = WalkingController()
    try:
        controller._joint_state_ready = True
        controller._state = 'walk'
        controller._goal_action = 'walk'
        controller._goal_magnitude = 0.05
        controller._step_distance = 0.05
        controller._step_elapsed = 0.8
        controller._imu_stamp_ns = controller._now_ns()
        controller._pitch = 0.0
        controller._roll = 0.0

        controller._control_tick()

        assert controller._state == 'landing'
    finally:
        controller.destroy_node()
        rclpy.shutdown()


def test_recovery_requires_continuous_stability_dwell():
    rclpy.init()
    controller = WalkingController()
    try:
        controller._joint_state_ready = True
        controller._state = 'recovery'
        controller._double_support_pose = controller._standing_pose
        controller._recovery_elapsed = 1.0
        controller._recovery_stable_elapsed = 0.72
        controller._last_pose = list(controller._standing_pose)
        controller._imu_stamp_ns = controller._now_ns()
        controller._joint_state_stamp_ns = controller._now_ns()
        controller._measured_pose = list(controller._standing_pose)
        controller._pitch = 0.0
        controller._roll = 0.0
        controller._filtered_pitch_rate = 0.0
        controller._filtered_roll_rate = 0.0

        controller._control_tick()
        assert controller._state == 'recovery'

        controller._recovery_stable_elapsed = 0.74
        controller._control_tick()
        assert controller._state == 'standing'
    finally:
        controller.destroy_node()
        rclpy.shutdown()


def test_unstable_pitch_resets_recovery_dwell():
    rclpy.init()
    controller = WalkingController()
    try:
        controller._joint_state_ready = True
        controller._state = 'recovery'
        controller._double_support_pose = controller._standing_pose
        controller._recovery_elapsed = 1.0
        controller._recovery_stable_elapsed = 0.70
        controller._last_pose = list(controller._standing_pose)
        controller._imu_stamp_ns = controller._now_ns()
        controller._joint_state_stamp_ns = controller._now_ns()
        controller._measured_pose = list(controller._standing_pose)
        controller._pitch = 0.16
        controller._roll = 0.0

        controller._control_tick()

        assert controller._recovery_stable_elapsed == 0.0
        assert controller._state != 'standing'
    finally:
        controller.destroy_node()
        rclpy.shutdown()


def test_recovery_rejects_stale_data_and_poor_tracking():
    rclpy.init()
    controller = WalkingController()
    try:
        controller._joint_state_ready = True
        controller._state = 'recovery'
        controller._double_support_pose = controller._standing_pose
        controller._recovery_elapsed = 1.0
        controller._imu_stamp_ns = 0
        controller._last_pose = list(controller._standing_pose)
        controller._joint_state_stamp_ns = controller._now_ns()
        controller._measured_pose = list(controller._standing_pose)
        controller._recovery_stable_elapsed = 0.70

        controller._control_tick()
        assert controller._recovery_stable_elapsed == 0.0

        controller._imu_stamp_ns = controller._now_ns()
        controller._joint_state_stamp_ns = 0
        controller._control_tick()
        assert controller._recovery_stable_elapsed == 0.0

        controller._joint_state_stamp_ns = controller._now_ns()
        poor_tracking = list(controller._standing_pose)
        poor_tracking[JOINT_NAMES.index('left_hip_pitch_joint')] += 0.11
        controller._measured_pose = poor_tracking
        assert not controller._recovery_is_stable(controller._now_ns())
    finally:
        controller.destroy_node()
        rclpy.shutdown()


def test_recovery_timeout_holds_support_and_rejects_goals():
    rclpy.init()
    controller = WalkingController()
    try:
        controller._joint_state_ready = True
        controller._state = 'recovery'
        controller._double_support_pose = controller._standing_pose
        controller._recovery_elapsed = 4.99
        controller._recovery_stable_elapsed = 0.0
        controller._recovery_failed = False
        controller._last_pose = list(controller._standing_pose)
        controller._imu_stamp_ns = controller._now_ns()
        controller._joint_state_stamp_ns = controller._now_ns()
        controller._measured_pose = list(controller._standing_pose)
        controller._pitch = 0.0
        controller._roll = 0.0
        controller._filtered_pitch_rate = 0.0
        controller._filtered_roll_rate = 0.0

        controller._control_tick()
        assert controller._state == 'recovery_failed'
        assert controller._recovery_failed

        controller._goal_callback(String(
            data='{"action":"walk","distance_m":0.25,"angle_deg":0.0}'
        ))
        assert controller._goal_action is None
    finally:
        controller.destroy_node()
        rclpy.shutdown()


def test_cmd_vel_during_recovery_does_not_restart_manual_motion():
    rclpy.init()
    controller = WalkingController()
    try:
        controller._state = 'recovery'
        controller._goal_action = None
        command = Twist()
        command.linear.x = 0.10

        controller._cmd_vel_callback(command)

        assert controller._state == 'recovery'
        assert controller._manual_linear == 0.0
    finally:
        controller.destroy_node()
        rclpy.shutdown()


def test_nonfinite_joint_state_does_not_refresh_measurements():
    rclpy.init()
    controller = WalkingController()
    try:
        controller._joint_state_ready = False
        controller._joint_state_stamp_ns = 0
        message = JointState()
        message.name = list(JOINT_NAMES)
        message.position = [0.0] * len(JOINT_NAMES)
        message.position[JOINT_NAMES.index('left_hip_pitch_joint')] = float('nan')

        controller._joint_state_callback(message)

        assert controller._joint_state_stamp_ns == 0
        assert controller._measured_pose is None
    finally:
        controller.destroy_node()
        rclpy.shutdown()
