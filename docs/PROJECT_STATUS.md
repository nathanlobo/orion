# Orion project status

Last verified in WSL Ubuntu 24.04: 2026-12-11.

## What is included

- `orion_description` provides the modular Xacro robot model, with 30 commanded
  joints in free-body mode and an upper-body-fixed simulation mode.
- `orion_gazebo` provides the Gazebo Harmonic world, controllers, and camera/IMU
  bridges.
- `orion_locomotion` provides an experimental open-loop gait, IMU corrections,
  and a support-aware return/recovery state machine.
- The voice path sends transcripts to Ollama for a validated speech reply and
  optional walk/turn/stop intent. The intent parser and ROS publishing path have
  focused tests; a full speech-to-Gazebo walking run is not established by
  those unit tests.

## Verification

The following build completed successfully in WSL:

```bash
colcon build --packages-select \
  camera_system orion_description orion_gazebo orion_locomotion orion_voice \
  --symlink-install
```

The full workspace test suite passed: **28 passed, 1 skipped**. It emitted 12
non-failing multiprocessing/fork warnings from the Flake8 test.

## Walking limitations

A 0.25 m walk goal has been exercised in live Gazebo, but repeated trials have
not established reliable upright completion; at least one trial ended in a
fall. Do not describe the robot as reliably walking 0.25 m. Longer goals and
physical-hardware operation have not been verified.

The controller attempts to land in double support and gates its return to
`standing` on fresh IMU/joint-state data, tilt and angular-rate limits, joint
tracking, and a stability dwell. On timeout it remains in a support-hold failure
state and rejects further movement. The simulation has no foot-contact sensors,
so double support is commanded rather than confirmed. The gait is not a
validated ZMP/balance controller and may still fall or slip.

## Reproduce tests

From the repository root in WSL:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
pytest -q
```

For just the robot description, gait, walking controller, and voice-intent
tests:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
pytest -q \
  src/orion_description/test/test_model.py \
  src/orion_locomotion/test/test_gait.py \
  src/orion_locomotion/test/test_walking_controller.py \
  src/voice/test/test_llm_node.py \
  src/voice/test/test_locomotion_intent.py
```

See the [README Gazebo instructions](../README.md#gazebo-simulation) for launch
commands and simulation modes.
