import math
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET


MODEL = Path(__file__).parents[1] / 'urdf' / 'orion.urdf.xacro'
ACTUATED_JOINTS = {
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
}
LEG_JOINTS = {
    'left_hip_yaw_joint', 'left_hip_pitch_joint', 'left_hip_roll_joint',
    'left_knee_pitch_joint', 'left_ankle_pitch_joint', 'left_ankle_roll_joint',
    'right_hip_yaw_joint', 'right_hip_pitch_joint', 'right_hip_roll_joint',
    'right_knee_pitch_joint', 'right_ankle_pitch_joint', 'right_ankle_roll_joint',
}
UPPER_BODY_JOINTS = ACTUATED_JOINTS - LEG_JOINTS


def expand(fixed):
    result = subprocess.run(
        ['xacro', str(MODEL), 'upper_body_fixed:=' + str(fixed).lower()],
        check=True, capture_output=True, text=True,
    )
    return ET.fromstring(result.stdout)


def test_model_has_exactly_30_commanded_joints_and_valid_inertias():
    robot = expand(False)
    control_joints = robot.findall('./ros2_control/joint')
    commanded = {
        joint.attrib['name'] for joint in control_joints
        if joint.find('command_interface') is not None
    }
    assert commanded == ACTUATED_JOINTS
    assert len(commanded) == 30

    for link in robot.findall('link'):
        if link.attrib['name'] == 'world':
            continue
        inertial = link.find('inertial')
        assert inertial is not None, link.attrib['name']
        assert float(inertial.find('mass').attrib['value']) > 0
        inertia = inertial.find('inertia')
        diagonal = [float(inertia.attrib[key]) for key in ('ixx', 'iyy', 'izz')]
        assert all(math.isfinite(value) and value > 0 for value in diagonal)

    for name in ('left_gripper_mimic_joint', 'right_gripper_mimic_joint'):
        joint = next(j for j in control_joints if j.attrib['name'] == name)
        assert joint.find('command_interface') is None


def test_fixed_and_free_modes_and_head_camera():
    fixed = expand(True)
    free = expand(False)
    assert fixed.find("./joint[@name='world_to_base_link_joint']") is not None
    assert free.find("./joint[@name='world_to_base_link_joint']") is None
    camera_sensor = "./gazebo[@reference='head_camera_link']/sensor[@name='head_camera']"
    assert fixed.find(camera_sensor) is not None

    fixed_joints = {joint.attrib['name']: joint for joint in fixed.findall('joint')}
    free_controlled = {
        joint.attrib['name']
        for joint in free.findall('./ros2_control/joint')
        if joint.find('command_interface') is not None
    }
    fixed_controlled = {
        joint.attrib['name']
        for joint in fixed.findall('./ros2_control/joint')
        if joint.find('command_interface') is not None
    }
    leg_names = {
        name for name in fixed_joints
        if name.endswith((
            '_hip_yaw_joint', '_hip_pitch_joint', '_hip_roll_joint',
            '_knee_pitch_joint', '_ankle_pitch_joint', '_ankle_roll_joint',
        ))
    }
    assert len(leg_names) == 12
    assert all(fixed_joints[name].attrib['type'] == 'fixed' for name in leg_names)
    assert fixed_controlled == UPPER_BODY_JOINTS
    assert free_controlled == ACTUATED_JOINTS
