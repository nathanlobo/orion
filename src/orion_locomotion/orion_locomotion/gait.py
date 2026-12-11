import math


JOINT_NAMES = (
    'waist_yaw_joint',
    'waist_pitch_joint',
    'neck_yaw_joint',
    'neck_pitch_joint',
    'left_shoulder_yaw_joint',
    'left_shoulder_pitch_joint',
    'left_shoulder_roll_joint',
    'left_elbow_pitch_joint',
    'left_wrist_pitch_joint',
    'left_wrist_roll_joint',
    'left_gripper_joint',
    'right_shoulder_yaw_joint',
    'right_shoulder_pitch_joint',
    'right_shoulder_roll_joint',
    'right_elbow_pitch_joint',
    'right_wrist_pitch_joint',
    'right_wrist_roll_joint',
    'right_gripper_joint',
    'left_hip_yaw_joint',
    'left_hip_pitch_joint',
    'left_hip_roll_joint',
    'left_knee_pitch_joint',
    'left_ankle_pitch_joint',
    'left_ankle_roll_joint',
    'right_hip_yaw_joint',
    'right_hip_pitch_joint',
    'right_hip_roll_joint',
    'right_knee_pitch_joint',
    'right_ankle_pitch_joint',
    'right_ankle_roll_joint',
)

JOINT_LIMITS = {
    'waist_yaw_joint': (-0.7, 0.7),
    'waist_pitch_joint': (-0.55, 0.55),
    'neck_yaw_joint': (-1.2, 1.2),
    'neck_pitch_joint': (-0.65, 0.65),
    'left_shoulder_yaw_joint': (-2.6, 2.6),
    'left_shoulder_pitch_joint': (-2.2, 2.2),
    'left_shoulder_roll_joint': (-2.0, 2.0),
    'left_elbow_pitch_joint': (-0.15, 2.45),
    'left_wrist_pitch_joint': (-1.7, 1.7),
    'left_wrist_roll_joint': (-2.8, 2.8),
    'left_gripper_joint': (-0.025, 0.0),
    'right_shoulder_yaw_joint': (-2.6, 2.6),
    'right_shoulder_pitch_joint': (-2.2, 2.2),
    'right_shoulder_roll_joint': (-2.0, 2.0),
    'right_elbow_pitch_joint': (-0.15, 2.45),
    'right_wrist_pitch_joint': (-1.7, 1.7),
    'right_wrist_roll_joint': (-2.8, 2.8),
    'right_gripper_joint': (-0.025, 0.0),
    'left_hip_yaw_joint': (-0.75, 0.75),
    'left_hip_pitch_joint': (-1.15, 1.15),
    'left_hip_roll_joint': (-0.55, 0.55),
    'left_knee_pitch_joint': (-0.05, 2.25),
    'left_ankle_pitch_joint': (-0.65, 0.65),
    'left_ankle_roll_joint': (-0.45, 0.45),
    'right_hip_yaw_joint': (-0.75, 0.75),
    'right_hip_pitch_joint': (-1.15, 1.15),
    'right_hip_roll_joint': (-0.55, 0.55),
    'right_knee_pitch_joint': (-0.05, 2.25),
    'right_ankle_pitch_joint': (-0.65, 0.65),
    'right_ankle_roll_joint': (-0.45, 0.45),
}

THIGH_LENGTH_M = 0.42
SHIN_LENGTH_M = 0.42
SOLE_OFFSET_M = 0.04
STANDING_KNEE_BEND_RAD = 0.35
DEFAULT_FORWARD_PITCH_BIAS_RAD = 0.12
WALKING_FORWARD_PITCH_BIAS_RAD = 0.14
WALKING_HIP_PITCH_BIAS_RAD = 0.06
ANKLE_REACH_M = math.sqrt(
    THIGH_LENGTH_M ** 2 + SHIN_LENGTH_M ** 2
    + 2.0 * THIGH_LENGTH_M * SHIN_LENGTH_M
    * math.cos(STANDING_KNEE_BEND_RAD)
)
MAX_STEP_LENGTH_M = 0.05
SWING_HEIGHT_M = 0.025
STEP_DURATION_S = 0.8
WEIGHT_TRANSFER_PHASE = 0.78
SUPPORT_ROLL_RAD = 0.06
PITCH_KP = 0.30
KD_PITCH = 0.10
ROLL_KP = 0.30
KD_ROLL = 0.15
MAX_BALANCE_CORRECTION_RAD = 0.18


def _clamp(value, bounds):
    return min(max(value, bounds[0]), bounds[1])


def stand_pose(forward_pitch_bias=DEFAULT_FORWARD_PITCH_BIAS_RAD):
    waist_pitch_limits = JOINT_LIMITS['waist_pitch_joint']
    if (
        not math.isfinite(forward_pitch_bias)
        or not waist_pitch_limits[0] <= forward_pitch_bias <= waist_pitch_limits[1]
    ):
        raise ValueError('forward_pitch_bias is outside the waist pitch joint limits')

    pose = {name: 0.0 for name in JOINT_NAMES}
    pose.update({
        'waist_pitch_joint': forward_pitch_bias,
        'left_shoulder_pitch_joint': -0.25,
        'left_shoulder_roll_joint': 0.16,
        'left_elbow_pitch_joint': 0.45,
        'right_shoulder_pitch_joint': -0.25,
        'right_shoulder_roll_joint': -0.16,
        'right_elbow_pitch_joint': 0.45,
    })
    for side in ('left', 'right'):
        pose[f'{side}_hip_pitch_joint'] = -STANDING_KNEE_BEND_RAD / 2.0
        pose[f'{side}_knee_pitch_joint'] = STANDING_KNEE_BEND_RAD
        pose[f'{side}_ankle_pitch_joint'] = -STANDING_KNEE_BEND_RAD / 2.0
    return [pose[name] for name in JOINT_NAMES]


def double_support_pose(forward_pitch_bias=DEFAULT_FORWARD_PITCH_BIAS_RAD):
    pose = dict(zip(JOINT_NAMES, stand_pose(forward_pitch_bias)))
    for side in ('left', 'right'):
        pose[f'{side}_hip_roll_joint'] = 0.0
        pose[f'{side}_ankle_roll_joint'] = 0.0
    return clamp_pose([pose[name] for name in JOINT_NAMES])


def pitch_balance_correction(pitch_rad, pitch_rate_rad_s):
    """Return a counter-correction for the measured torso pitch and rate."""
    correction = -PITCH_KP * pitch_rad - KD_PITCH * pitch_rate_rad_s
    return _clamp(correction, (-MAX_BALANCE_CORRECTION_RAD, MAX_BALANCE_CORRECTION_RAD))


def roll_balance_correction(roll_rad, roll_rate_rad_s):
    """Return a counter-correction for measured lateral lean and rate."""
    correction = -ROLL_KP * roll_rad - KD_ROLL * roll_rate_rad_s
    return _clamp(correction, (-MAX_BALANCE_CORRECTION_RAD, MAX_BALANCE_CORRECTION_RAD))


def clamp_pose(pose):
    if len(pose) != len(JOINT_NAMES):
        raise ValueError(f'Expected {len(JOINT_NAMES)} joint positions, got {len(pose)}')
    return [
        _clamp(float(value), JOINT_LIMITS[name])
        for name, value in zip(JOINT_NAMES, pose)
    ]


def inverse_kinematics(foot_x_m, ankle_z_m):
    """Solve sagittal 2-link IK for an ankle target relative to the hip."""
    l1 = THIGH_LENGTH_M
    l2 = SHIN_LENGTH_M
    distance = math.hypot(foot_x_m, ankle_z_m)
    minimum = abs(l1 - l2) + 1e-9
    maximum = l1 + l2 - 1e-9
    if distance < minimum or distance > maximum:
        raise ValueError('Ankle target is outside the two-link leg workspace')

    cosine_knee = (
        distance * distance - l1 * l1 - l2 * l2
    ) / (2.0 * l1 * l2)
    knee_pitch = math.acos(_clamp(cosine_knee, (-1.0, 1.0)))
    hip_pitch = (
        math.atan2(-foot_x_m, -ankle_z_m)
        - math.atan2(
            l2 * math.sin(knee_pitch),
            l1 + l2 * math.cos(knee_pitch),
        )
    )
    return hip_pitch, knee_pitch


def _smoothstep(phase):
    phase = _clamp(phase, (0.0, 1.0))
    return phase * phase * (3.0 - 2.0 * phase)


def gait_pose(
    step_index,
    phase,
    step_length,
    direction,
    first_step=False,
    turn_step_rad=0.0,
    forward_pitch_bias=DEFAULT_FORWARD_PITCH_BIAS_RAD,
):
    """Generate bounded joint targets for one alternating half-step."""
    if step_index < 0:
        raise ValueError('step_index must be non-negative')
    if not 0.0 <= phase <= 1.0:
        raise ValueError('phase must be between zero and one')
    if not 0.0 <= step_length <= MAX_STEP_LENGTH_M:
        raise ValueError('step_length exceeds the configured safe stride')
    if direction not in (-1.0, 1.0):
        raise ValueError('direction must be -1.0 or 1.0')

    transfer = _smoothstep(phase / WEIGHT_TRANSFER_PHASE)
    pose = dict(zip(JOINT_NAMES, stand_pose(forward_pitch_bias)))
    pose['waist_pitch_joint'] += (
        WALKING_FORWARD_PITCH_BIAS_RAD - forward_pitch_bias
    ) * transfer
    swing_phase = (
        _smoothstep((phase - WEIGHT_TRANSFER_PHASE) / (1.0 - WEIGHT_TRANSFER_PHASE))
        if phase > WEIGHT_TRANSFER_PHASE else 0.0
    )
    half_step = step_length / 2.0
    support_left = step_index % 2 == 0
    support = 'left' if support_left else 'right'
    swing = 'right' if support_left else 'left'

    if first_step:
        support_start = 0.0
        swing_start = 0.0
    else:
        support_start = direction * half_step
        swing_start = -direction * half_step
    support_x = support_start + (-direction * half_step - support_start) * swing_phase
    swing_x = swing_start + (direction * half_step - swing_start) * swing_phase

    support_sign = 1.0 if support_left else -1.0
    previous_support_sign = -support_sign
    if first_step:
        previous_transfer = 0.0
    else:
        previous_transfer = 1.0 - transfer
    pose[f'{support}_hip_roll_joint'] = -support_sign * SUPPORT_ROLL_RAD * transfer
    pose[f'{support}_ankle_roll_joint'] = support_sign * SUPPORT_ROLL_RAD * transfer
    pose[f'{swing}_hip_roll_joint'] = (
        -previous_support_sign * SUPPORT_ROLL_RAD * previous_transfer
    )
    pose[f'{swing}_ankle_roll_joint'] = (
        previous_support_sign * SUPPORT_ROLL_RAD * previous_transfer
    )

    foot_lift = SWING_HEIGHT_M * math.sin(math.pi * swing_phase) ** 2
    for side, foot_x in ((support, support_x), (swing, swing_x)):
        ankle_z = -ANKLE_REACH_M + (foot_lift if side == swing else 0.0)
        hip_pitch, knee_pitch = inverse_kinematics(foot_x, ankle_z)
        pose[f'{side}_hip_pitch_joint'] = hip_pitch
        pose[f'{side}_knee_pitch_joint'] = knee_pitch
        pose[f'{side}_ankle_pitch_joint'] = -hip_pitch - knee_pitch

    for side in ('left', 'right'):
        pitch_bias = WALKING_HIP_PITCH_BIAS_RAD * transfer
        pose[f'{side}_hip_pitch_joint'] += pitch_bias
        pose[f'{side}_ankle_pitch_joint'] -= pitch_bias

    pose[f'{swing}_hip_yaw_joint'] = turn_step_rad * swing_phase

    return clamp_pose([pose[name] for name in JOINT_NAMES])
