import math

from orion_locomotion.gait import (
    DEFAULT_FORWARD_PITCH_BIAS_RAD,
    double_support_pose,
    gait_pose,
    inverse_kinematics,
    JOINT_LIMITS,
    JOINT_NAMES,
    MAX_STEP_LENGTH_M,
    pitch_balance_correction,
    roll_balance_correction,
    stand_pose,
    STEP_DURATION_S,
    SWING_HEIGHT_M,
)


def test_double_support_pose_is_symmetric_and_forward_leaned():
    positions = dict(zip(JOINT_NAMES, double_support_pose()))

    assert positions['waist_pitch_joint'] == DEFAULT_FORWARD_PITCH_BIAS_RAD
    for side in ('left', 'right'):
        assert positions[f'{side}_hip_roll_joint'] == 0.0
        assert positions[f'{side}_ankle_roll_joint'] == 0.0
        assert math.isfinite(positions[f'{side}_hip_pitch_joint'])
        assert math.isfinite(positions[f'{side}_knee_pitch_joint'])
        assert math.isfinite(positions[f'{side}_ankle_pitch_joint'])


def test_standing_pose_has_thirty_bounded_joint_targets():
    pose = stand_pose()
    positions = dict(zip(JOINT_NAMES, pose))

    assert len(JOINT_NAMES) == 30
    assert len(pose) == 30
    assert pose[JOINT_NAMES.index('left_knee_pitch_joint')] == 0.35
    assert pose[JOINT_NAMES.index('right_knee_pitch_joint')] == 0.35
    assert positions['waist_pitch_joint'] == DEFAULT_FORWARD_PITCH_BIAS_RAD
    assert positions['left_shoulder_pitch_joint'] == -0.25
    assert positions['right_shoulder_pitch_joint'] == -0.25
    assert positions['left_elbow_pitch_joint'] == 0.45
    assert positions['right_elbow_pitch_joint'] == 0.45
    assert all(
        JOINT_LIMITS[name][0] <= value <= JOINT_LIMITS[name][1]
        for name, value in zip(JOINT_NAMES, pose)
    )


def test_inverse_kinematics_reconstructs_requested_foot_pose():
    foot_x, ankle_z = 0.06, -0.79
    hip_pitch, knee_pitch = inverse_kinematics(foot_x, ankle_z)

    reconstructed_x = -0.42 * math.sin(hip_pitch) - 0.42 * math.sin(
        hip_pitch + knee_pitch
    )
    reconstructed_z = -0.42 * math.cos(hip_pitch) - 0.42 * math.cos(
        hip_pitch + knee_pitch
    )

    assert math.isclose(reconstructed_x, foot_x, abs_tol=1e-6)
    assert math.isclose(reconstructed_z, ankle_z, abs_tol=1e-6)


def test_gait_pose_lifts_swing_foot_and_stays_within_joint_limits():
    pose = gait_pose(
        step_index=0,
        phase=0.9,
        step_length=0.05,
        direction=1.0,
        first_step=True,
    )
    positions = dict(zip(JOINT_NAMES, pose))

    assert positions['right_knee_pitch_joint'] > 0.35
    assert positions['left_knee_pitch_joint'] < positions['right_knee_pitch_joint']
    assert all(
        JOINT_LIMITS[name][0] <= value <= JOINT_LIMITS[name][1]
        for name, value in positions.items()
    )


def test_weight_transfer_finishes_before_swing_foot_lifts():
    for step_index in (0, 1):
        support = 'left' if step_index % 2 == 0 else 'right'
        swing = 'right' if support == 'left' else 'left'
        support_sign = 1.0 if support == 'left' else -1.0
        positions = dict(zip(JOINT_NAMES, gait_pose(
            step_index=step_index,
            phase=0.75,
            step_length=0.05,
            direction=1.0,
            first_step=True,
        )))
        lifted_positions = dict(zip(JOINT_NAMES, gait_pose(
            step_index=step_index,
            phase=0.80,
            step_length=0.05,
            direction=1.0,
            first_step=True,
        )))

        assert math.isclose(
            positions[f'{swing}_knee_pitch_joint'],
            0.35,
            abs_tol=1e-6,
        )
        assert math.isclose(
            positions[f'{support}_hip_roll_joint'],
            -support_sign * 0.06,
            abs_tol=0.001,
        )
        assert math.isclose(
            positions[f'{support}_ankle_roll_joint'],
            support_sign * 0.06,
            abs_tol=0.001,
        )
        assert lifted_positions[f'{swing}_knee_pitch_joint'] > 0.35


def test_gait_uses_conservative_stride_lift_and_cycle_time():
    assert MAX_STEP_LENGTH_M <= 0.05
    assert SWING_HEIGHT_M <= 0.025
    assert math.isclose(STEP_DURATION_S * 2.0, 1.6, abs_tol=1e-9)


def test_forward_lean_and_hip_bias_complete_before_swing_lifts():
    standing = dict(zip(JOINT_NAMES, stand_pose()))
    walking = dict(zip(JOINT_NAMES, gait_pose(
        step_index=0,
        phase=0.75,
        step_length=0.05,
        direction=1.0,
        first_step=True,
    )))

    assert math.isclose(walking['waist_pitch_joint'], 0.14, abs_tol=0.001)
    for side in ('left', 'right'):
        assert math.isclose(
            walking[f'{side}_hip_pitch_joint'],
            standing[f'{side}_hip_pitch_joint'] + 0.06,
            abs_tol=0.001,
        )
        assert math.isclose(
            walking[f'{side}_ankle_pitch_joint'],
            standing[f'{side}_ankle_pitch_joint'] - 0.06,
            abs_tol=0.001,
        )
        assert math.isclose(walking[f'{side}_knee_pitch_joint'], 0.35, abs_tol=1e-6)


def test_pitch_feedback_joint_sign_recovers_backward_lean_and_damps_rate():
    assert pitch_balance_correction(-0.1, 0.0) > 0.0
    assert pitch_balance_correction(0.1, 0.0) < 0.0
    assert pitch_balance_correction(0.0, -0.5) > 0.0
    assert pitch_balance_correction(0.0, 0.5) < 0.0
    assert pitch_balance_correction(-10.0, 0.0) == 0.18


def test_roll_feedback_counteracts_lateral_lean_and_damps_rate():
    assert roll_balance_correction(-0.1, 0.0) > 0.0
    assert roll_balance_correction(0.1, 0.0) < 0.0
    assert roll_balance_correction(0.0, 0.5) < 0.0
    assert roll_balance_correction(0.0, -0.5) > 0.0
    assert roll_balance_correction(-10.0, 0.0) == 0.18
