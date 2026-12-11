# Graph Report - orion  (2026-12-11)

## Corpus Check
- 50 files · ~15,913 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 31 file(s) not represented in the graph (top: (none) 9, .xacro 7, .xml 5)

## Summary
- 365 nodes · 587 edges · 26 communities (16 shown, 10 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 39 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fc42b952`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Web Application Dependencies
- Voice Command and Speech
- ROS 2 Launch Configuration
- Camera Face Detection
- Humanoid Simulation Control
- TypeScript Configuration
- Python Test and Linting
- Voice Pipeline Overview
- audio_receiver_node.py
- Simulated Camera ROS Bridge
- Developer Tooling Context
- walking_controller.py
- rclpy
- upper_body_demo.py
- Next.js Build Configuration
- Orion project status
- Global Web Types and Styles
- CSS Build Configuration
- llm_node.py
- test_model.py
- AGENTS.md

## God Nodes (most connected - your core abstractions)
1. `WalkingController` - 27 edges
2. `gait_pose()` - 15 edges
3. `compilerOptions` - 15 edges
4. `parse_llm_response()` - 11 edges
5. `test_imu_pitch_sign_and_backward_lean_joint_corrections()` - 10 edges
6. `stand_pose()` - 9 edges
7. `pitch_balance_correction()` - 9 edges
8. `FastAudioWhisperReceiverNode` - 8 edges
9. `LLMProcessor` - 8 edges
10. `double_support_pose()` - 7 edges

## Surprising Connections (you probably didn't know these)
- `Orion Project` --conceptually_related_to--> `Graphify Knowledge Graph`  [INFERRED]
  .serena/project.yml → GEMINI.md
- `orion_gazebo Simulation Package` --conceptually_related_to--> `Controller Manager Configuration (Full-Body Profile)`  [INFERRED]
  README.md → src/orion_gazebo/config/controllers.yaml
- `Free-Body Full-Body Mode` --conceptually_related_to--> `Full-Body Controller Joint List`  [INFERRED]
  README.md → src/orion_gazebo/config/controllers.yaml
- `Full-Body 30-Joint Set` --conceptually_related_to--> `Full-Body Controller Joint List`  [INFERRED]
  README.md → src/orion_gazebo/config/controllers.yaml
- `Joint Group Position Controller` --conceptually_related_to--> `Joint Group Position Controller (30-Joint Configuration)`  [INFERRED]
  README.md → src/orion_gazebo/config/controllers.yaml

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Orion End-to-End Voice and Conversation Flow** — readme_browser_microphone, readme_dashboard_bridge_server, readme_audio_receiver, readme_speech_to_text_topic, readme_command_parser, readme_llm_prompt_topic, readme_llm_brain, readme_llm_response_topic, readme_tts_node [EXTRACTED 1.00]

## Communities (26 total, 10 thin omitted)

### Community 0 - "Web Application Dependencies"
Cohesion: 0.04
Nodes (36): next, react, react-dom, tailwindcss, @tailwindcss/postcss, @types/node, @types/react, @types/react-dom (+28 more)

### Community 1 - "Voice Command and Speech"
Cohesion: 0.09
Nodes (8): AudioSimulator, main(), CommandParserNode, main(), main(), MicPublisher, main(), WakeWordProcessor

### Community 2 - "ROS 2 Launch Configuration"
Cohesion: 0.11
Nodes (3): get_data_files(), generate_launch_description(), continue_on_success()

### Community 3 - "Camera Face Detection"
Cohesion: 0.18
Nodes (3): CameraNode, _estimate_face_geometry(), main()

### Community 4 - "Humanoid Simulation Control"
Cohesion: 0.13
Nodes (19): Free-Body Full-Body Mode, Full-Body 30-Joint Set, Gazebo Harmonic Humanoid Simulation, Joint Group Position Controller, Joint State Broadcaster, Joint Trajectory Controller, orion_description Robot Model Package, orion_gazebo Simulation Package (+11 more)

### Community 5 - "TypeScript Configuration"
Cohesion: 0.11
Nodes (17): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+9 more)

### Community 6 - "Python Test and Linting"
Cohesion: 0.12
Nodes (3): test_copyright(), test_flake8(), test_pep257()

### Community 7 - "Voice Pipeline Overview"
Cohesion: 0.13
Nodes (15): ROS 2 Audio Receiver, Browser Microphone Client, /cmd_vel Topic, ROS 2 Command Parser, Merged Dashboard and Audio Bridge Server, faster-whisper Speech Recognition, ROS 2 LLM Brain, /llm_prompt Topic (+7 more)

### Community 9 - "Simulated Camera ROS Bridge"
Cohesion: 0.18
Nodes (13): /head_camera/camera_info, /head_camera/image_raw, Simulated Head Camera, Gazebo-to-ROS Clock Bridge, /clock Topic, Gazebo-to-ROS Head Camera Calibration Bridge, /head_camera/camera_info Topic, Gazebo-to-ROS Head Camera Image Bridge (+5 more)

### Community 10 - "Developer Tooling Context"
Cohesion: 0.22
Nodes (9): LSP Workspace Folder, Orion Project, Python Language Server, Serena Project Configuration, Graphify AST-Only Update, Community Structure, Cross-File Relationships, God Nodes (+1 more)

### Community 11 - "walking_controller.py"
Cohesion: 0.16
Nodes (21): _clamp(), clamp_pose(), double_support_pose(), gait_pose(), inverse_kinematics(), pitch_balance_correction(), roll_balance_correction(), _smoothstep() (+13 more)

### Community 12 - "rclpy"
Cohesion: 0.21
Nodes (13): main(), WalkingController, CapturingPublisher, test_cmd_vel_during_recovery_does_not_restart_manual_motion(), test_goal_completion_enters_landing_not_standing(), test_imu_pitch_sign_and_backward_lean_joint_corrections(), test_negative_roll_lean_commands_opposite_ankle_compensation(), test_nonfinite_joint_state_does_not_refresh_measurements() (+5 more)

### Community 13 - "upper_body_demo.py"
Cohesion: 0.28
Nodes (3): main(), make_point(), UpperBodyDemo

### Community 16 - "Orion project status"
Cohesion: 0.22
Nodes (8): Orion project status, Reproduce the focused tests, Verification, Walking limitations, What is included, End-to-End Voice Pipeline, Orion Humanoid Software System, Voice Command Pipeline

### Community 22 - "llm_node.py"
Cohesion: 0.11
Nodes (14): CapturingPublisher, FakeResponse, test_llm_json_response_publishes_speech_and_locomotion(), test_intent_limits_reject_unbounded_commands(), test_invalid_or_malformed_model_output_never_becomes_motion(), test_parse_walk_intent(), test_prompt_preserves_json_examples_and_inserts_user_text(), LLMProcessor (+6 more)

### Community 24 - "test_model.py"
Cohesion: 0.24
Nodes (5): expand(), test_fixed_and_free_modes_and_head_camera(), test_model_has_exactly_30_commanded_joints_and_valid_inertias(), main(), TTSProcessor

## Knowledge Gaps
- **31 isolated node(s):** `@tailwindcss/postcss`, `react-dom`, `tailwindcss`, `@types/node`, `@types/react` (+26 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 157 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `WalkingController` connect `rclpy` to `walking_controller.py`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **What connects `@tailwindcss/postcss`, `react-dom`, `tailwindcss` to the rest of the system?**
  _31 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Web Application Dependencies` be split into smaller, more focused modules?**
  _Cohesion score 0.044444444444444446 - nodes in this community are weakly interconnected._
- **Should `Voice Command and Speech` be split into smaller, more focused modules?**
  _Cohesion score 0.08831908831908832 - nodes in this community are weakly interconnected._
- **Should `ROS 2 Launch Configuration` be split into smaller, more focused modules?**
  _Cohesion score 0.1053763440860215 - nodes in this community are weakly interconnected._
- **Should `Humanoid Simulation Control` be split into smaller, more focused modules?**
  _Cohesion score 0.13450292397660818 - nodes in this community are weakly interconnected._
- **Should `TypeScript Configuration` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._