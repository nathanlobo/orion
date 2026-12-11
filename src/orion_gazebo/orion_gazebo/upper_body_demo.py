from builtin_interfaces.msg import Duration
import rclpy
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint


JOINTS = [
    'waist_yaw_joint', 'waist_pitch_joint', 'neck_yaw_joint', 'neck_pitch_joint',
    'left_shoulder_yaw_joint', 'left_shoulder_pitch_joint', 'left_shoulder_roll_joint',
    'left_elbow_pitch_joint', 'left_wrist_pitch_joint', 'left_wrist_roll_joint',
    'left_gripper_joint',
    'right_shoulder_yaw_joint', 'right_shoulder_pitch_joint', 'right_shoulder_roll_joint',
    'right_elbow_pitch_joint', 'right_wrist_pitch_joint', 'right_wrist_roll_joint',
    'right_gripper_joint',
    'left_hip_yaw_joint', 'left_hip_pitch_joint', 'left_hip_roll_joint',
    'left_knee_pitch_joint', 'left_ankle_pitch_joint', 'left_ankle_roll_joint',
    'right_hip_yaw_joint', 'right_hip_pitch_joint', 'right_hip_roll_joint',
    'right_knee_pitch_joint', 'right_ankle_pitch_joint', 'right_ankle_roll_joint',
]


def make_point(targets, time_seconds, joint_names):
    point = JointTrajectoryPoint()
    point.positions = [targets.get(name, 0.0) for name in joint_names]
    point.velocities = [0.0] * len(joint_names)
    point.time_from_start = Duration(sec=time_seconds)
    return point


class UpperBodyDemo(Node):
    def __init__(self):
        super().__init__('orion_upper_body_demo')
        self.declare_parameter('upper_body_fixed', True)
        self.joint_names = (
            JOINTS[:18] if self.get_parameter('upper_body_fixed').value else JOINTS
        )
        self.publisher = self.create_publisher(
            JointTrajectory, '/upper_body_controller/joint_trajectory', 10
        )
        self.timer = self.create_timer(2.0, self.send_trajectory)
        self.sent = False

    def send_trajectory(self):
        if self.sent:
            return
        trajectory = JointTrajectory()
        trajectory.joint_names = self.joint_names
        # A zero stamp starts immediately in the controller's ROS-time clock.
        trajectory.points = [
            make_point({}, 2, self.joint_names),
            make_point({
                'waist_yaw_joint': 0.12, 'waist_pitch_joint': 0.08,
                'neck_yaw_joint': 0.22, 'neck_pitch_joint': -0.12,
                'left_shoulder_yaw_joint': 0.15, 'left_shoulder_pitch_joint': 0.25,
                'left_shoulder_roll_joint': 0.12, 'left_elbow_pitch_joint': 0.45,
                'left_wrist_pitch_joint': 0.18, 'left_wrist_roll_joint': 0.20,
                'left_gripper_joint': -0.018,
                'right_shoulder_yaw_joint': -0.15, 'right_shoulder_pitch_joint': 0.25,
                'right_shoulder_roll_joint': -0.12, 'right_elbow_pitch_joint': 0.45,
                'right_wrist_pitch_joint': 0.18, 'right_wrist_roll_joint': -0.20,
                'right_gripper_joint': -0.018,
            }, 4, self.joint_names),
            make_point({
                'waist_yaw_joint': -0.12, 'waist_pitch_joint': -0.08,
                'neck_yaw_joint': -0.22, 'neck_pitch_joint': 0.12,
                'left_shoulder_yaw_joint': -0.12, 'left_shoulder_pitch_joint': 0.12,
                'left_shoulder_roll_joint': -0.10, 'left_elbow_pitch_joint': 0.25,
                'left_wrist_pitch_joint': -0.15, 'left_wrist_roll_joint': -0.15,
                'left_gripper_joint': -0.004,
                'right_shoulder_yaw_joint': 0.12, 'right_shoulder_pitch_joint': 0.12,
                'right_shoulder_roll_joint': 0.10, 'right_elbow_pitch_joint': 0.25,
                'right_wrist_pitch_joint': -0.15, 'right_wrist_roll_joint': 0.15,
                'right_gripper_joint': -0.004,
            }, 6, self.joint_names),
            make_point({}, 8, self.joint_names),
        ]
        self.publisher.publish(trajectory)
        self.get_logger().info('Published a smooth 8-second upper-body trajectory.')
        self.sent = True
        self.timer.cancel()
        rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    node = UpperBodyDemo()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
