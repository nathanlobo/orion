import json
import math

from geometry_msgs.msg import Twist
from orion_locomotion.gait import (
    clamp_pose,
    DEFAULT_FORWARD_PITCH_BIAS_RAD,
    double_support_pose,
    gait_pose,
    JOINT_NAMES,
    MAX_STEP_LENGTH_M,
    pitch_balance_correction,
    roll_balance_correction,
    stand_pose,
    STEP_DURATION_S,
)
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu, JointState
from std_msgs.msg import Float64MultiArray, String


CONTROL_RATE_HZ = 50.0
CONTROL_DT_S = 1.0 / CONTROL_RATE_HZ
MAX_GOAL_DISTANCE_M = 1.0
MAX_GOAL_ANGLE_DEG = 180.0
MAX_TURN_STEP_RAD = 0.18
MAX_LINEAR_SPEED_MPS = 0.18
MAX_ANGULAR_SPEED_RADPS = 0.35
IMU_TIMEOUT_S = 0.25
MANUAL_TIMEOUT_S = 0.4
IMU_RATE_FILTER_ALPHA = 0.25
RETURN_DURATION_S = 1.0
LANDING_DURATION_S = 0.4
RECOVERY_BLEND_DURATION_S = 1.0
RECOVERY_DWELL_S = 0.75
RECOVERY_TIMEOUT_S = 5.0
RECOVERY_IMU_MAX_AGE_S = 0.25
RECOVERY_MAX_PITCH_RAD = 0.15
RECOVERY_MAX_ROLL_RAD = 0.15
RECOVERY_MAX_RATE_RAD_S = 0.20
RECOVERY_MAX_TRACKING_ERROR_RAD = 0.10


def _smoothstep(value):
    value = min(max(value, 0.0), 1.0)
    return value * value * (3.0 - 2.0 * value)


def _number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _quaternion_roll_pitch(x, y, z, w):
    if not all(math.isfinite(value) for value in (x, y, z, w)):
        raise ValueError('IMU orientation quaternion is invalid')
    norm = math.sqrt(x * x + y * y + z * z + w * w)
    if norm < 1e-9:
        raise ValueError('IMU orientation quaternion is invalid')
    x, y, z, w = x / norm, y / norm, z / norm, w / norm
    sin_roll = 2.0 * (w * x + y * z)
    cos_roll = 1.0 - 2.0 * (x * x + y * y)
    sin_pitch = 2.0 * (w * y - z * x)
    roll = math.atan2(sin_roll, cos_roll)
    pitch = (
        math.copysign(math.pi / 2.0, sin_pitch)
        if abs(sin_pitch) >= 1.0
        else math.asin(sin_pitch)
    )
    return roll, pitch


class WalkingController(Node):
    def __init__(self):
        super().__init__('walking_controller')
        self.declare_parameter('step_duration', STEP_DURATION_S)
        self.declare_parameter('max_step_length', MAX_STEP_LENGTH_M)
        self.declare_parameter(
            'forward_pitch_bias',
            DEFAULT_FORWARD_PITCH_BIAS_RAD,
        )

        self.command_pub = self.create_publisher(
            Float64MultiArray,
            '/joint_group_position_controller/commands',
            10,
        )
        self.create_subscription(Imu, '/imu', self._imu_callback, 10)
        self.create_subscription(JointState, '/joint_states', self._joint_state_callback, 10)
        self.create_subscription(
            String,
            '/orion/locomotion_goal',
            self._goal_callback,
            10,
        )
        self.create_subscription(Twist, '/cmd_vel', self._cmd_vel_callback, 10)

        self._forward_pitch_bias = float(
            self.get_parameter('forward_pitch_bias').value
        )
        self._standing_pose = stand_pose(self._forward_pitch_bias)
        self._double_support_pose = double_support_pose(self._forward_pitch_bias)
        self._last_pose = [0.0] * len(JOINT_NAMES)
        self._startup_pose = None
        self._joint_state_ready = False
        self._joint_state_stamp_ns = 0
        self._measured_pose = None
        self._startup_elapsed = 0.0
        self._state = 'starting'
        self._return_start_pose = None
        self._return_elapsed = 0.0
        self._landing_elapsed = 0.0
        self._recovery_elapsed = 0.0
        self._recovery_stable_elapsed = 0.0
        self._recovery_failed = False

        self._roll = 0.0
        self._pitch = 0.0
        self._filtered_pitch_rate = 0.0
        self._filtered_roll_rate = 0.0
        self._imu_stamp_ns = 0
        self._warned_imu = False
        self._warned_joint_state = False

        self._goal_action = None
        self._goal_magnitude = 0.0
        self._goal_distance_sign = 1.0
        self._goal_progress = 0.0
        self._step_count = 0
        self._step_index = 0
        self._step_elapsed = 0.0
        self._step_distance = 0.0
        self._step_angle = 0.0
        self._manual_linear = 0.0
        self._manual_angular = 0.0
        self._manual_stamp_ns = 0

        self.get_logger().info(
            'Pitch convention: +Y is forward; negative (backward) IMU pitch '
            'produces positive waist/hip corrections and negative ankle compensation.'
        )
        self._timer = self.create_timer(CONTROL_DT_S, self._control_tick)

    def _now_ns(self):
        return self.get_clock().now().nanoseconds

    def _joint_state_callback(self, msg):
        positions = dict(zip(msg.name, msg.position))
        if not all(name in positions for name in JOINT_NAMES):
            if not self._warned_joint_state:
                self.get_logger().warning(
                    'Waiting for joint_states containing all 30 commanded joints.'
                )
                self._warned_joint_state = True
            return
        measured = [float(positions[name]) for name in JOINT_NAMES]
        if not all(math.isfinite(value) for value in measured):
            self.get_logger().warning(
                'Ignoring joint_states containing non-finite positions.'
            )
            return
        if not self._joint_state_ready:
            self._startup_pose = measured
            self._last_pose = measured
        self._measured_pose = measured
        self._joint_state_stamp_ns = self._now_ns()
        self._joint_state_ready = True
        self._warned_joint_state = False

    def _imu_callback(self, msg):
        if len(msg.orientation_covariance) > 0 and msg.orientation_covariance[0] == -1.0:
            return
        try:
            self._roll, self._pitch = _quaternion_roll_pitch(
                msg.orientation.x,
                msg.orientation.y,
                msg.orientation.z,
                msg.orientation.w,
            )
        except ValueError:
            return
        if not math.isfinite(msg.angular_velocity.x) or not math.isfinite(
            msg.angular_velocity.y
        ):
            return
        self._filtered_roll_rate += IMU_RATE_FILTER_ALPHA * (
            msg.angular_velocity.x - self._filtered_roll_rate
        )
        self._filtered_pitch_rate += IMU_RATE_FILTER_ALPHA * (
            msg.angular_velocity.y - self._filtered_pitch_rate
        )
        self._imu_stamp_ns = self._now_ns()
        self._warned_imu = False

    def _goal_callback(self, msg):
        try:
            goal = json.loads(msg.data)
        except json.JSONDecodeError:
            self.get_logger().error('Ignoring malformed locomotion-goal JSON.')
            return
        if not isinstance(goal, dict):
            self.get_logger().error('Locomotion goal must be a JSON object.')
            return

        action = goal.get('action')
        if (
            action in ('walk', 'turn')
            and self._state in ('landing', 'recovery', 'recovery_failed')
        ):
            self.get_logger().error(
                'Rejecting locomotion goal while support recovery is active.'
            )
            return
        distance = goal.get('distance_m', 0.0)
        angle = goal.get('angle_deg', 0.0)
        if action not in ('walk', 'turn', 'stop'):
            self.get_logger().error(f'Unsupported locomotion action: {action!r}')
            return
        if not _number(distance) or not _number(angle):
            self.get_logger().error('Goal distance and angle must be finite numbers.')
            return
        if abs(distance) > MAX_GOAL_DISTANCE_M or abs(angle) > MAX_GOAL_ANGLE_DEG:
            self.get_logger().error('Goal exceeds the 1.0 m / 180 degree safety limit.')
            return

        if action == 'stop':
            self._begin_return('stop goal')
            return
        if action == 'walk' and (distance == 0.0 or angle != 0.0):
            self.get_logger().error('Walk goals need nonzero distance and zero angle.')
            return
        if action == 'turn' and (angle == 0.0 or distance != 0.0):
            self.get_logger().error('Turn goals need nonzero angle and zero distance.')
            return

        self._goal_action = action
        self._goal_magnitude = abs(distance if action == 'walk' else math.radians(angle))
        self._goal_distance_sign = -1.0 if distance < 0.0 else 1.0
        self._goal_progress = 0.0
        max_step = min(
            self.get_parameter('max_step_length').value,
            MAX_STEP_LENGTH_M,
        )
        max_per_step = max_step if action == 'walk' else MAX_TURN_STEP_RAD
        self._step_count = max(1, math.ceil(self._goal_magnitude / max_per_step))
        self._step_distance = (
            self._goal_magnitude / self._step_count if action == 'walk' else 0.08
        )
        self._step_angle = (
            math.radians(angle) / self._step_count if action == 'turn' else 0.0
        )
        self._step_index = 0
        self._step_elapsed = 0.0
        self._manual_linear = 0.0
        self._manual_angular = 0.0
        self._state = action
        self.get_logger().info(
            f'Starting {action} goal: distance={distance:.3f} m, angle={angle:.1f} deg.'
        )

    def _cmd_vel_callback(self, msg):
        linear = msg.linear.x
        angular = msg.angular.z
        if not math.isfinite(linear) or not math.isfinite(angular):
            self.get_logger().error('Ignoring non-finite /cmd_vel.')
            return
        if self._state in ('landing', 'recovery', 'recovery_failed'):
            self.get_logger().error(
                'Rejecting /cmd_vel while support recovery is active.'
            )
            return
        if abs(linear) < 1e-4 and abs(angular) < 1e-4:
            self._begin_return('zero cmd_vel')
            return
        if self._goal_action is not None:
            return

        self._manual_linear = min(max(linear, -MAX_LINEAR_SPEED_MPS), MAX_LINEAR_SPEED_MPS)
        self._manual_angular = min(
            max(angular, -MAX_ANGULAR_SPEED_RADPS),
            MAX_ANGULAR_SPEED_RADPS,
        )
        self._manual_stamp_ns = self._now_ns()
        self._step_elapsed = 0.0
        self._step_index = 0
        self._state = 'manual'

    def _begin_return(self, reason):
        if self._state in (
            'starting',
            'returning',
            'landing',
            'recovery',
            'recovery_failed',
            'standing',
        ):
            return
        self.get_logger().info(f'Halting gait and returning to double support: {reason}.')
        self._goal_action = None
        self._manual_linear = 0.0
        self._manual_angular = 0.0
        self._return_start_pose = list(self._last_pose)
        self._return_elapsed = 0.0
        self._landing_elapsed = 0.0
        self._recovery_elapsed = 0.0
        self._recovery_stable_elapsed = 0.0
        self._recovery_failed = False
        self._state = 'landing'

    def _imu_is_fresh(self, now_ns):
        return self._imu_stamp_ns > 0 and (
            now_ns - self._imu_stamp_ns <= IMU_TIMEOUT_S * 1e9
        )

    def _joint_state_is_fresh(self, now_ns):
        return self._joint_state_stamp_ns > 0 and (
            now_ns - self._joint_state_stamp_ns
            <= RECOVERY_IMU_MAX_AGE_S * 1e9
        )

    def _recovery_is_stable(self, now_ns):
        if not self._imu_is_fresh(now_ns):
            return False
        if not self._joint_state_is_fresh(now_ns):
            return False
        if self._measured_pose is None:
            return False
        if abs(self._pitch) > RECOVERY_MAX_PITCH_RAD:
            return False
        if abs(self._roll) > RECOVERY_MAX_ROLL_RAD:
            return False
        if abs(self._filtered_pitch_rate) > RECOVERY_MAX_RATE_RAD_S:
            return False
        if abs(self._filtered_roll_rate) > RECOVERY_MAX_RATE_RAD_S:
            return False

        tracking_names = ['waist_pitch_joint']
        for side in ('left', 'right'):
            tracking_names.extend([
                f'{side}_hip_pitch_joint',
                f'{side}_hip_roll_joint',
                f'{side}_knee_pitch_joint',
                f'{side}_ankle_pitch_joint',
                f'{side}_ankle_roll_joint',
            ])
        indexes = {name: index for index, name in enumerate(JOINT_NAMES)}
        for name in tracking_names:
            index = indexes[name]
            if abs(self._measured_pose[index] - self._last_pose[index]) > (
                RECOVERY_MAX_TRACKING_ERROR_RAD
            ):
                return False
        return True

    def _balance_corrections(self, imu_fresh):
        if not imu_fresh:
            return 0.0, 0.0
        pitch = pitch_balance_correction(
            self._pitch,
            self._filtered_pitch_rate,
        )
        roll = roll_balance_correction(self._roll, self._filtered_roll_rate)
        return pitch, roll

    def _active_pose(self, now_ns):
        if self._state == 'manual' and (
            now_ns - self._manual_stamp_ns > MANUAL_TIMEOUT_S * 1e9
        ):
            self._begin_return('manual cmd_vel timeout')
            return list(self._standing_pose)

        step_duration = max(
            float(self.get_parameter('step_duration').value),
            CONTROL_DT_S,
        )
        phase = min(self._step_elapsed / step_duration, 1.0)
        if self._state == 'walk':
            direction = 1.0 if self._goal_distance_sign > 0 else -1.0
            step_length = self._step_distance
            turn_step = 0.0
        elif self._state == 'turn':
            direction = 1.0
            step_length = self._step_distance
            turn_step = self._step_angle
        else:
            direction = -1.0 if self._manual_linear < 0 else 1.0
            step_length = min(
                abs(self._manual_linear) * step_duration,
                MAX_STEP_LENGTH_M,
            )
            if step_length < 0.02:
                step_length = MAX_STEP_LENGTH_M
            turn_step = min(
                max(self._manual_angular * step_duration, -MAX_TURN_STEP_RAD),
                MAX_TURN_STEP_RAD,
            )

        pose = gait_pose(
            step_index=self._step_index,
            phase=phase,
            step_length=step_length,
            direction=direction,
            first_step=self._step_index == 0,
            turn_step_rad=turn_step,
            forward_pitch_bias=self._forward_pitch_bias,
        )

        self._step_elapsed += CONTROL_DT_S
        if self._step_elapsed >= step_duration:
            self._step_elapsed = 0.0
            self._step_index += 1
            if self._state in ('walk', 'turn'):
                if self._state == 'walk':
                    self._goal_progress += self._step_distance
                else:
                    self._goal_progress += abs(self._step_angle)
                if self._goal_progress + 1e-6 >= self._goal_magnitude:
                    self.get_logger().info('Locomotion goal complete.')
                    self._begin_return('goal complete')
        return pose

    def _control_tick(self):
        if not self._joint_state_ready:
            if not self._warned_joint_state:
                self.get_logger().warning('Waiting for the 30-joint state broadcaster.')
                self._warned_joint_state = True
            return

        now_ns = self._now_ns()
        imu_fresh = self._imu_is_fresh(now_ns)
        if self._state in ('walk', 'turn', 'manual') and not imu_fresh:
            if not self._warned_imu:
                self.get_logger().error('IMU is missing or stale; stopping gait.')
                self._warned_imu = True
            self._begin_return('stale IMU')
        pitch_correction, roll_correction = self._balance_corrections(imu_fresh)

        if self._state == 'starting':
            self._startup_elapsed += CONTROL_DT_S
            progress = _smoothstep(self._startup_elapsed / 2.0)
            start = self._startup_pose or [0.0] * len(JOINT_NAMES)
            pose = [
                initial + (target - initial) * progress
                for initial, target in zip(start, self._standing_pose)
            ]
            if progress >= 1.0:
                self._state = 'standing'
        elif self._state in ('walk', 'turn', 'manual') and imu_fresh:
            pose = self._active_pose(now_ns)
        elif self._state == 'landing':
            self._landing_elapsed += CONTROL_DT_S
            pose = list(self._double_support_pose)
            if self._landing_elapsed >= LANDING_DURATION_S:
                self._recovery_elapsed = 0.0
                self._recovery_stable_elapsed = 0.0
                self._state = 'recovery'
        elif self._state == 'recovery':
            self._recovery_elapsed += CONTROL_DT_S
            progress = _smoothstep(
                self._recovery_elapsed / RECOVERY_BLEND_DURATION_S
            )
            pose = [
                support + (target - support) * progress
                for support, target in zip(
                    self._double_support_pose,
                    self._standing_pose,
                )
            ]
            if self._recovery_is_stable(now_ns):
                self._recovery_stable_elapsed += CONTROL_DT_S
            else:
                self._recovery_stable_elapsed = 0.0
            if self._recovery_stable_elapsed >= RECOVERY_DWELL_S:
                self._state = 'standing'
                self._goal_action = None
                self._recovery_failed = False
            if self._recovery_elapsed >= RECOVERY_TIMEOUT_S:
                self._recovery_failed = True
                self._state = 'recovery_failed'
                pose = list(self._double_support_pose)
        elif self._state == 'recovery_failed':
            self._recovery_failed = True
            pose = list(self._double_support_pose)
        else:
            pose = list(self._standing_pose)

        pose = list(pose)
        indexes = {name: index for index, name in enumerate(JOINT_NAMES)}
        pose[indexes['waist_pitch_joint']] += pitch_correction
        for side in ('left', 'right'):
            pose[indexes[f'{side}_hip_pitch_joint']] += pitch_correction * 0.5
            pose[indexes[f'{side}_ankle_pitch_joint']] -= pitch_correction * 0.5
            pose[indexes[f'{side}_hip_roll_joint']] += roll_correction * 0.5
            pose[indexes[f'{side}_ankle_roll_joint']] -= roll_correction * 0.5
        self._last_pose = clamp_pose(pose)

        command = Float64MultiArray()
        command.data = self._last_pose
        self.command_pub.publish(command)


def main(args=None):
    rclpy.init(args=args)
    node = WalkingController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
