# Orion Humanoid Software System

Orion is a ROS 2 software stack for a 30-DOF humanoid, with a browser-to-ROS voice pipeline, a modular robot description, Gazebo Harmonic simulation, and an experimental walking controller. The browser streams microphone audio through a Node.js bridge to ROS 2 for Faster-Whisper transcription. Transcripts are sent to Ollama for a spoken reply and, when enabled, a validated locomotion intent; Piper can speak the reply.

## Project status

- The **voice pipeline** (browser → WebSocket bridge → ROS 2 → Faster-Whisper → Ollama → Piper) and web dashboard work end to end. Natural-language transcripts are sent to Ollama, which returns a validated speech reply and optional locomotion intent.
- The **Gazebo Harmonic simulation** includes anchored upper-body and free-body 30-DOF modes, a simulated head camera and pelvis IMU, and the `orion_locomotion` walking controller. A 0.25 m walk goal has been exercised, but repeated trials have not established reliable upright completion; longer distances and real hardware are unverified. See [Gazebo simulation](#gazebo-simulation) and the [project status and verification notes](docs/PROJECT_STATUS.md).
- Everything else in this README is a complete setup guide for the project as it exists today. Follow [Setup overview](#setup-overview) to set up every component.

## Architecture

```text
Browser microphone
       |
       | WebSocket, same origin (/audio on the dashboard server)
       v
Merged dashboard + bridge server (:3000)
       |
       | TCP
       v
ROS 2 audio_receiver (:50005)
       |
       | /speech_to_text
       v
ROS 2 command_parser
       |
       | /llm_prompt (all non-empty transcripts)
       v
 ROS 2 llm_brain (Ollama)
       |                         |
       | /llm_response           | /orion/locomotion_goal + /cmd_vel
       v                         v
 ROS 2 tts_node (Piper)     orion_locomotion
                                  |
                                  | /joint_group_position_controller/commands
                                  v
                          Gazebo 30-DOF robot
```

## Requirements

### Operating system

- Ubuntu 24.04
- Windows WSL2 with Ubuntu is supported

### Software

- ROS 2 Jazzy
- Python 3.10 or newer
- `python3-pip` and `python3-venv`
- Node.js 20.9 or newer and npm (For web dashboard)
- Gazebo Harmonic with ROS 2 Jazzy integration (`ros-jazzy-ros-gz` and `ros-jazzy-gz-ros2-control`)

## Setup overview

Follow these steps in order to set up every part of the Orion project from a fresh clone:

1. [Clone the workspace](#clone-the-workspace)
2. [Install ROS 2 and Python dependencies](#install-ros-and-python-dependencies)
3. [Build the ROS 2 package](#build-the-ros-2-package)
4. [Download the TTS model](#download-the-tts-model)
5. [Install Node.js and the web application](#install-the-web-application)
6. [Run the primary voice pipeline](#run-the-primary-voice-pipeline) and [verify the pipeline](#verify-the-pipeline)
7. For simulation setup, follow [Gazebo simulation](#gazebo-simulation).

## Where everything runs

The project spans two operating systems. Placement matters more than the commands themselves.

| # | Component | Runs in | Started with |
| --- | --- | --- | --- |
| 1 | Ollama + `llama3.2:1b` | **Windows** (PowerShell) | `ollama pull llama3.2:1b`, then keep Ollama running |
| 2 | ROS 2, `colcon`, pip, Node | **WSL** (Ubuntu) | the install steps below |
| 3 | `audio_receiver` | **WSL** — Terminal 1 | `ros2 run orion_voice audio_receiver` |
| 4 | `command_parser` | **WSL** — Terminal 2 | `ros2 run orion_voice command_parser` |
| 5 | Dashboard + audio bridge (`server.js`) | **WSL** — Terminal 3 | `npm run dev` |
| 6 | Browser | Same machine (`http://localhost:3000`) or another device on the LAN (`http://<wsl-host-ip>:3000`) | allow mic, click **Start Live Microphone Stream** |
| 7 | Gazebo Harmonic | **WSL** — Terminal 5 | `ros2 launch orion_gazebo orion_gazebo.launch.py upper_body_fixed:=false` |
| 8 | Walking controller | **WSL** — Terminal 6 | `ros2 launch orion_locomotion locomotion.launch.py` |

Only step 1 is Windows. Every terminal numbered below is a **WSL** terminal, not PowerShell. The browser step is the only other thing that happens on Windows, and it behaves like any ordinary web page.

## Clone the workspace

The TTS node currently expects the workspace at `~/orion` because it uses `~/orion/models/...` as a model path.

```bash
git clone https://github.com/nathanlobo/orion.git
cd ~/orion
```

If the workspace is stored elsewhere, update the model path in `src/voice/voice/tts_node.py` before using TTS.

## Install ROS and Python dependencies

Source ROS 2 in every terminal that runs a ROS command. Replace `jazzy` with the installed distribution.

```bash
source /opt/ros/jazzy/setup.bash
```

Install the ROS dependencies used by the nodes:

```bash
sudo apt update
sudo apt install -y \
  python3-pip \
  python3-full \
  python3-venv \
  portaudio19-dev \
  pulseaudio-utils \
  ros-jazzy-rclpy \
  ros-jazzy-std-msgs \
  ros-jazzy-geometry-msgs
```

Install the Python packages used by the audio receiver, microphone node, LLM node, and TTS node:

```bash
python3 -m pip install --user --break-system-packages \
  faster-whisper \
  numpy \
  requests \
  sounddevice \
  piper-tts
```

Ubuntu 22.04+ marks its Python as [externally managed (PEP 668)](https://peps.python.org/pep-0668/), so plain `pip install` fails with `error: externally-managed-environment`. `--break-system-packages` is required here.

Do **not** use a virtual environment for these packages. The generated node scripts in `install/orion_voice/lib/orion_voice/` carry a fixed `#!/usr/bin/python3` shebang, so `ros2 run` always uses the system interpreter and would never see a venv's `site-packages`. Installing to the user site directory (`--user`, i.e. `~/.local/lib/python3.12/site-packages`) keeps them visible to that interpreter without touching system-owned files.

Verify the install:

```bash
python3 -c "import faster_whisper, sounddevice, numpy, requests; print('ok')"
python3 -m piper --help
```

The first start of `audio_receiver` downloads the faster-whisper `tiny.en` model. Internet access is required on that first run. To prove the model + inference work without ROS:

```bash
cd ~/orion
python3 src/voice/voice/test_whisper.py
# expect: "Inference successful! Whisper model is working properly."
```

## Build the ROS 2 package

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
colcon build --packages-select orion_voice
source install/setup.bash
```

After changing Python files, rebuild and source the workspace again:

```bash
colcon build --packages-select orion_voice
source install/setup.bash
```

## Launch the camera system

The `camera_system` package contains one ROS node, `camera_node`. It opens the
webcam at `/dev/video0`, publishes the raw image, runs MediaPipe face detection,
and publishes an annotated image and target telemetry. The launch file starts
that node together with `rqt_image_view`; it shuts down both processes if
either one exits.

### Install dependencies and the face model

Run these commands in Ubuntu/WSL. Install MediaPipe into the system Python used
by ROS 2; this workspace does not use a virtual environment:

```bash
source /opt/ros/jazzy/setup.bash
sudo apt update
sudo apt install -y \
  python3-pip \
  python3-numpy \
  python3-opencv \
  ros-jazzy-cv-bridge \
  ros-jazzy-rqt-image-view
python3 -m pip install --user --break-system-packages "numpy<2" mediapipe
```

The launch file defaults to MediaPipe's full-range face model, so download it
to the default path:

```bash
mkdir -p ~/.ros/models
curl -L \
  https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_full_range/float16/1/blaze_face_full_range.tflite \
  -o ~/.ros/models/blaze_face_full_range.tflite
```

Check that ROS's Python can import the dependencies and that the model exists:

```bash
python3 -c "import mediapipe, numpy, cv2, rclpy; print('Dependencies OK')"
test -s ~/.ros/models/blaze_face_full_range.tflite && echo "Face model OK"
```

### Build and launch

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
colcon build --packages-select camera_system --symlink-install
source install/setup.bash
ros2 launch camera_system camera_system.launch.py
```

The launch starts the camera node and an `rqt_image_view` window. In the
viewer's topic menu, select `/head_camera/image_detections` to see the green
face box and estimated distance, or `/head_camera/image_raw` to see the
unannotated image. Launch and node logs appear in the terminal. Press `Ctrl+C`
in that terminal to stop everything; closing the preview window also stops
the camera node.

The launch argument `face_model_path` selects a different `.tflite` model. For
close-range use, download the short-range model and pass its path:

```bash
curl -L \
  https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite \
  -o ~/.ros/models/blaze_face_short_range.tflite
ros2 launch camera_system camera_system.launch.py \
  face_model_path:=$HOME/.ros/models/blaze_face_short_range.tflite
```

The full-range model is intended for faces up to about 5 m away; the
short-range model is intended for closer faces (about 2 m).

### Topics and checking output

| Topic | ROS message type | Meaning |
|---|---|---|
| `/head_camera/image_raw` | `sensor_msgs/msg/Image` | Original BGR camera frame. |
| `/head_camera/image_detections` | `sensor_msgs/msg/Image` | Annotated frame; a green box and estimated range appear when a face is detected. |
| `/head_camera/target_bearing` | `geometry_msgs/msg/Vector3Stamped` | Published when a face is detected. `vector.x` is horizontal and `vector.y` vertical bearing, in radians; `vector.z` is zero. |
| `/head_camera/target_distance_m` | `std_msgs/msg/Float32` | Estimated distance in metres; zero means no face was detected in that frame. |

With the node running, use another terminal:

```bash
source /opt/ros/jazzy/setup.bash
source ~/orion/install/setup.bash
ros2 topic hz /head_camera/image_detections
ros2 topic echo --once /head_camera/target_bearing
ros2 topic echo --once /head_camera/target_distance_m
```

Move a face into view: the detection image should show a box, the distance
should be positive, and the bearing should approach zero when the face is
centered. The distance is approximate and depends on the assumed face width
(`known_face_width_m`, default `0.16`) and focal length (`focal_length_px`,
default `600.0`); calibrate these for the camera before relying on range values.
The minimum detection confidence defaults to `0.5`. These outputs are vision
telemetry only—the package does not subscribe to servo commands or control
pan/tilt hardware.

### Troubleshooting

- **Camera failed to open:** check `ls -l /dev/video0` and attach the webcam to
  WSL with `usbipd`; the launch will stop if the camera node exits.
- **Model not found:** confirm the selected `face_model_path` exists and is a
  readable `.tflite` file.
- **No face box:** ensure the face is visible and well lit. The launch uses the
  full-range model by default; try the short-range model for closer faces.
  Detection at the models' stated ranges is not guaranteed.
- **Preview window does not appear:** install `ros-jazzy-rqt-image-view` and
  confirm WSLg/Linux GUI support is available.

## Download the TTS model

The repository ignores `models/`, so a fresh clone does not contain the Piper voice model. `tts_node` loads `~/orion/models/en_US-lessac-low.onnx` and its JSON file, which is why the workspace must live at `~/orion` (see [Clone the workspace](#clone-the-workspace)).

```bash
mkdir -p ~/orion/models
wget -O ~/orion/models/en_US-lessac-low.onnx \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/low/en_US-lessac-low.onnx
wget -O ~/orion/models/en_US-lessac-low.onnx.json \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/low/en_US-lessac-low.onnx.json
ls -l ~/orion/models/en_US-lessac-low.onnx*
```

Skip this step if you do not plan to run `tts_node`.

## Install the web application

### Install Node.js

The dashboard requires Node.js 20.9 or newer because of Next.js 16. The Ubuntu 24.04 `nodejs` package only provides Node.js 18, and inside WSL `npm` may resolve to a Windows installation. Install Node.js inside Ubuntu/WSL from NodeSource:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt-get install -y nodejs
node --version   # must print v20.9 or newer
npm --version
```

Then install the dependencies:

```bash
cd ~/orion/web
npm install
```

The web application contains the merged dashboard + bridge server (`server.js`):

- `npm run dev`: start the dashboard and the `/audio` WebSocket bridge in one process (port `3000` by default, override with `PORT`)
- `npm run build`: create a production build
- `npm start`: serve a production build (also runs the bridge)

## Run the primary voice pipeline

Open the terminals needed for your chosen components, **all inside WSL**. You can open them with `wsl` from PowerShell, or with a VS Code window using the WSL extension — but every command below runs in Ubuntu, not PowerShell itself. In each ROS terminal, source both ROS 2 and the workspace:

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

The one Windows-side component is Ollama, covered in [Ollama setup](#ollama-setup). See [Where everything runs](#where-everything-runs) for the full placement table.

### Terminal 1 (WSL): audio receiver and speech-to-text

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
source install/setup.bash
PYTHONUNBUFFERED=1 ros2 run orion_voice audio_receiver
```

This node listens on TCP `0.0.0.0:50005`, transcribes English audio with faster-whisper (`tiny.en`, int8 on CPU), and publishes `/speech_to_text`. Speech is detected by an RMS threshold (`0.04`) with ~0.5 s of trailing silence ending an utterance; snippets shorter than 0.4 s are dropped and continuous speech is force-transcribed after 5 s.

### Terminal 2 (WSL): transcript router

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 run orion_voice command_parser
```

Every non-empty transcript is forwarded unchanged to `/llm_prompt`; this node does not classify or publish motion commands.

### Terminal 3 (WSL): dashboard + audio bridge (one process)

```bash
cd ~/orion/web
npm run dev
```

This starts a single Node process that serves the Next.js dashboard **and** the `/audio` WebSocket bridge on the same port (`3000` by default, `PORT` to change it). The browser streams mic PCM to `ws(s)://<same-host>/audio`; the server forwards each chunk over TCP to the ROS 2 receiver at `127.0.0.1:50005` (`ROS_HOST` / `ROS_PORT` to change it).

Expected behavior:

- Dashboard: `http://localhost:3000`
- Audio WebSocket: same origin, path `/audio`
- ROS TCP destination: `127.0.0.1:50005`

The bridge and `audio_receiver` are configured to run in the same WSL environment. If they run on different machines, set `ROS_HOST` and open TCP port `50005` between them.

Open the URL printed by the server, usually `http://localhost:3000`. From another device on the same LAN, use `http://<wsl-host-ip>:3000` (find it with `hostname -I` inside WSL). Grant microphone permission, then click **Start Live Microphone Stream**.

### Terminal 4 (WSL): LLM brain (Ollama)

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 run orion_voice llm_brain
```

This node calls Ollama's `/api/generate` endpoint with `llama3.2:1b` and JSON output mode. It publishes the validated `reply` on `/llm_response` and motion intents on `/orion/locomotion_goal` plus a corresponding `/cmd_vel`. The launch argument `enable_motion` defaults to `true`; set it to `false` to suppress walk/turn commands. Stop intents remain enabled. Ollama must be running on Windows with the model pulled (see [Ollama setup](#ollama-setup)).

### Terminal 5 (WSL): start full-body Gazebo

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 launch orion_gazebo orion_gazebo.launch.py upper_body_fixed:=false
```

### Terminal 6 (WSL): start the walking controller

In another sourced terminal, run:

```bash
ros2 launch orion_locomotion locomotion.launch.py
```

The controller waits for all 30 `/joint_states` and a fresh `/imu` before
publishing joint positions. It sends its 30-element array to
`/joint_group_position_controller/commands`. The voice goal interface accepts
JSON `{"action":"walk|turn|stop","distance_m":0.0,"angle_deg":0.0}` on
`/orion/locomotion_goal`. This is an experimental open-loop gait with a
sinusoidal center-of-mass shift and IMU PD corrections, not a validated ZMP
controller; use it in Gazebo only.

### Terminal 7 (WSL): watch LLM replies as text — optional

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 topic echo /llm_response
```

Works even without speakers — useful for confirming the LLM answered before wiring up TTS. Skip if you don't need to see text replies.

### Terminal 8 (WSL): speak replies out loud — optional

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 run orion_voice tts_node
```

Needs the Piper model from [Download the TTS model](#download-the-tts-model) and working WSL audio output for `paplay`. Skip this step if you only want text replies.

### Expected end-to-end flow

1. `audio_receiver` transcribes speech and publishes `/speech_to_text`.
2. `command_parser` forwards the transcript to `/llm_prompt`.
3. `llm_brain` calls Ollama, publishes the spoken reply on `/llm_response`, and publishes any structured locomotion intent.
4. `orion_locomotion` executes walk/turn goals in full-body Gazebo mode; `tts_node` speaks the reply if running.

Test by speaking into the mic, or skip the mic entirely by injecting a transcript:

```bash
ros2 topic pub --once /speech_to_text std_msgs/msg/String "{data: 'how are you?'}"
```

Expected: the transcript is forwarded to `/llm_prompt`; the LLM publishes a short spoken response and any valid locomotion intent. All natural-language transcripts, including motion requests, go through Ollama.

## Verify the pipeline

Inspect speech transcripts:

```bash
ros2 topic echo /speech_to_text
```

Useful checks:

```bash
ros2 topic list
ros2 node list
ss -ltn | grep -E '50005|3000'
```

### Test the full voice path (mic → transcript)

With all three terminals running, speak into the mic while streaming from the dashboard, then check the transcript in a fourth terminal:

```bash
ros2 topic echo /speech_to_text
```

Expected: your words appear as `data: '...'`. If nothing appears, check Terminal 1 (`audio_receiver`) for `>>> STT Output ... <<<` — silence below the RMS threshold (`0.04`) or snippets under 0.4 s are dropped by design.

### Test natural-language motion routing

With Ollama, Gazebo in `upper_body_fixed:=false` mode, and
`orion_locomotion` running, watch the intent and command topics:

```bash
# In separate terminals:
ros2 topic echo /orion/locomotion_goal
ros2 topic echo /joint_group_position_controller/commands

# Inject a transcript in place of speech:
ros2 topic pub --once /speech_to_text std_msgs/msg/String \
  "{data: 'walk forward twenty centimeters'}"
```

Expected: Ollama publishes a bounded JSON goal on `/orion/locomotion_goal`,
`orion_locomotion` publishes 30 joint targets, and Gazebo moves the robot.
Results depend on the experimental gait and simulation contacts.

### Test conversation end to end (speech → Ollama → spoken reply)

Motion commands stay local; everything else now flows to the LLM. With Terminals 1–3 running, start the conversation nodes in extra terminals (source ROS 2 + workspace in each):

```bash
# Terminal A — the LLM (needs Ollama on Windows, see Ollama setup Step 3)
ros2 run orion_voice llm_brain

# Terminal B — watch replies as text (works even without speakers)
ros2 topic echo /llm_response

# Terminal C (optional) — hear the reply spoken (needs TTS model + WSL audio)
ros2 run orion_voice tts_node
```

Then speak into the dashboard mic while streaming, or inject a transcript directly to skip the mic:

```bash
# Terminal D — fake what the STT would have heard
ros2 topic pub --once /speech_to_text std_msgs/msg/String "{data: 'how are you?'}"
```

Expected chain:

1. `/speech_to_text` text is forwarded to `/llm_prompt`.
2. `llm_brain` publishes the validated natural-language reply on `/llm_response`.
3. `/llm_response` echo prints the reply; `tts_node` speaks it if running.

Try `"walk forward a meter"`, `"turn left 90 degrees"`, `"stop"`, and
`"how are you?"`. Every phrase reaches the LLM; only validated walk/turn/stop
JSON is sent to locomotion. If Ollama is unreachable, the LLM node publishes
a spoken connection-error reply and does not issue a motion goal.

### Test the wake-word chain without speaking

In extra terminals (source ROS 2 + workspace in each):

```bash
# Terminal A — wake word listener
ros2 run orion_voice wake_word

# Terminal B — watch the prompt it emits
ros2 topic echo /llm_prompt

# Terminal C — fake a mic event (bypasses audio entirely)
ros2 topic pub --once /audio_in std_msgs/msg/String "{data: 'Hey Robot'}"
```

Expected: Terminal A logs `WAKE WORD DETECTED!`, Terminal B prints the greeting prompt. Anything without the exact case-sensitive `Hey Robot` logs `Ignoring background noise...` and publishes nothing. Chain it into the LLM test below by also running `llm_brain` (it subscribes to `/llm_prompt`).

The voice pipeline's `enable_motion` launch argument defaults to `true`.
This motion path is intended for Gazebo only; it is not connected to a
hardware safety layer.

## ROS topics

| Topic | Type | Publisher | Subscriber | Purpose |
| --- | --- | --- | --- | --- |
| `/speech_to_text` | `std_msgs/msg/String` | `audio_receiver` | `command_parser` | Whisper transcript |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | `llm_brain` | `orion_locomotion` | Manual velocity input / equivalent intent |
| `/orion/locomotion_goal` | `std_msgs/msg/String` | `llm_brain` | `orion_locomotion` | JSON walk, turn, or stop goal |
| `/joint_group_position_controller/commands` | `std_msgs/msg/Float64MultiArray` | `orion_locomotion` | Gazebo position controller | 30 ordered joint targets |
| `/imu` | `sensor_msgs/msg/Imu` | Gazebo bridge | `orion_locomotion` | Simulated pelvis orientation and angular velocity |
| `/audio_in` | `std_msgs/msg/String` | `audio_simulator`, `mic_publisher` | `wake_word` | Simulated audio/wake-word input |
| `/llm_prompt` | `std_msgs/msg/String` | `wake_word`, `command_parser` | `llm_brain` | Transcript/prompt for Ollama |
| `/llm_response` | `std_msgs/msg/String` | `llm_brain` | `tts_node` | Text for speech synthesis |

The browser sends raw PCM through the TCP receiver path; it does not publish raw audio to `/audio_in`.

## Development notes

The main implementation files are:

```text
web/app/page.tsx                              Browser microphone client
web/server.js                                 Merged dashboard + WebSocket-to-TCP bridge
src/voice/voice/
  audio_receiver_node.py                      PCM receiver and faster-whisper STT
  command_parser.py                           Transcript-to-LLM router
  audio_publisher.py                          Mock /audio_in publisher
  mic_publisher.py                            Local microphone simulator
  wake_word_node.py                           Wake-word bridge
  llm_node.py                                 Ollama client
  tts_node.py                                 Piper TTS client
  test_whisper.py                             Standalone faster-whisper smoke test (no ROS)
src/orion_locomotion/orion_locomotion/
  gait.py                                     Two-link IK and experimental gait poses
  walking_controller.py                       50 Hz IMU-aware Gazebo controller
```

## Ollama setup

`llm_brain` is the only ROS node that reaches out of WSL. It discovers the Windows gateway from `ip route show default` and POSTs to `http://<windows-host-ip>:11434/api/generate`. The Ollama instance must live on Windows for this to work — WSL's `ip route` default gateway is the Windows side of the network.

**Step 1 — Windows, in PowerShell (NOT WSL):** install Ollama from [ollama.com](https://ollama.com) if it is not already installed, then pull the model this node is built for:

```powershell
ollama pull llama3.2:1b
```

This must run in Windows. Running `ollama pull` inside WSL installs a separate Linux copy that `llm_brain` can never reach.

**Step 2 — Windows:** make sure Ollama is actually running. The pull command does not keep a server alive after a reboot; you need the Ollama tray app / `ollama.exe` process up. If it is not running, restart it from the Start menu before the WSL nodes.

**Step 3 — WSL, verify the link:**

```bash
# Windows host IP as seen from WSL (used by the node automatically):
ip route show default | awk '{print $3}'

# Prove WSL can reach Windows on 11434, and that the model is listed:
curl -s http://$(ip route show default | awk '{print $3}'):11434/api/tags
```

Expected output contains `"name":"llama3.2:1b"`. If it returns `curl: (7) Failed to connect` or empty, Ollama is either not running or bound to `127.0.0.1` only. Start it from the Windows Start menu, and if it still fails, set `OLLAMA_HOST=0.0.0.0` in the Windows environment before launching Ollama.

**Step 4 — WSL:** run the nodes that use Ollama. These are the same commands as in [Run the primary voice pipeline](#run-the-primary-voice-pipeline):

- Terminal 4: `ros2 run orion_voice llm_brain`
- Terminal 5: `ros2 topic echo /llm_response` (optional — watch replies as text)
- Terminal 6: `ros2 run orion_voice tts_node` (optional — speak replies out loud)

Start Ollama on Windows first (Steps 1–2 above), then start the nodes in WSL with ROS 2 and the workspace sourced:

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

Skip Step 4 entirely if you do not plan to use the LLM/conversation path at all.

## Gazebo simulation

The `orion_description` package contains a modular Xacro robot model, and
`orion_gazebo` provides a Gazebo Harmonic world, controllers, camera/IMU
bridges, and launch files. The full-body model has 30 commanded
joints: waist (2), neck (2), arms (7 each), and legs (6 each). Upper-body test
mode keeps the legs rendered but fixes their joints, exposing only the 18
upper-body joints. Each gripper has one actuated prismatic joint and a URDF
mimic joint for the second finger.

> **Gripper limitation:** Gazebo currently warns that the selected physics
> backend does not create the URDF mimic constraint. Symmetric physical movement
> of the second finger is therefore not verified; do not rely on the gripper
> geometry for contact testing yet.

### Install dependencies

On ROS 2 Jazzy, install the simulator and control dependencies if needed:

```bash
sudo apt update
sudo apt install -y \
  ros-jazzy-ros-gz \
  ros-jazzy-gz-ros2-control \
  ros-jazzy-ros2-controllers \
  ros-jazzy-joint-state-publisher-gui \
  ros-jazzy-rqt-image-view \
  ros-jazzy-xacro
```

### Build

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install
source install/setup.bash
```

### Launch modes

Upper-body test mode is the default. It fixes `base_link` to Gazebo's `world`
at 0.95 m, keeps the legs rendered with their joints fixed, and activates the
18-joint upper-body controller:

```bash
ros2 launch orion_gazebo orion_gazebo.launch.py upper_body_fixed:=true
```

For free-body, full 30-DOF simulation, with all leg joints actuated:

```bash
ros2 launch orion_gazebo orion_gazebo.launch.py upper_body_fixed:=false
```


Upper-body mode starts `joint_state_broadcaster` and the 18-joint
`upper_body_controller`. Free-body mode starts the broadcaster and the
30-joint `joint_group_position_controller`, which is the command interface
used by `orion_locomotion`.

The pelvis IMU is bridged to `/imu` at 100 Hz. The tested locomotion goal is
limited to 0.25 m; do not assume longer goals are safe or verified. Start the
experimental gait controller in a separate sourced terminal:

```bash
ros2 launch orion_locomotion locomotion.launch.py
```

It eases into a crouched stance, then waits for fresh IMU data. A goal can be
sent directly for a simulation smoke test:

```bash
ros2 topic pub --once /orion/locomotion_goal std_msgs/msg/String \
  "{data: '{\"action\":\"walk\",\"distance_m\":0.2,\"angle_deg\":0.0}'}"
```

The controller uses analytical two-link IK, a sinusoidal CoM-shift heuristic,
and bounded IMU PD corrections. It is not a validated ZMP/balance controller;
falling, foot slip, and trajectory tracking errors remain possible. Run this
controller in Gazebo only, not on physical hardware.

After a goal completes or the IMU becomes stale, the controller commands a
landing/double-support pose. It returns to `standing` only after fresh IMU and
joint-state feedback meets tilt, angular-rate, and joint-tracking checks for a
stability dwell; if recovery times out, it holds the support pose and rejects
new movement. This is not contact-confirmed: the model has no foot-contact
sensors, so the controller cannot verify that both feet are actually bearing
weight. These safeguards do not make the gait reliably stable. See
[project status and verification notes](docs/PROJECT_STATUS.md) before
interpreting a completed command as a successful walk.

Run only one simulation at a time: press `Ctrl+C` in any previous Gazebo launch
terminal and wait for it to shut down before starting another. The controller
manager uses global ROS names, so overlapping simulations can produce duplicate
managers and spawner failures. Confirm both controllers are active before
running the demo:

```bash
ros2 control list_controllers
```

Expected: `joint_state_broadcaster` and the mode-specific controller show
`active`. The launch shuts down and reports an error if robot spawning or
either controller spawner fails.

### Try the motion demo and camera

With the simulation running, use another terminal:

```bash
cd ~/orion
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 run orion_gazebo upper_body_demo
```

The demo publishes a smooth eight-second trajectory to the neck, waist,
shoulders, elbows, wrists, and grippers; the lower-body joints remain at zero.
It exits after publishing the one-shot trajectory; Gazebo continues running.
This command targets the default 18-joint upper-body controller. In full-body
mode, pass the matching parameter so the demo includes all 30 joint names:

```bash
ros2 run orion_gazebo upper_body_demo --ros-args -p upper_body_fixed:=false
```

The simulated camera is bridged on `/head_camera/image_raw` and camera
calibration on `/head_camera/camera_info`:

```bash
rqt_image_view /head_camera/image_raw
ros2 topic echo --once /head_camera/camera_info
ros2 topic echo --once /imu
ros2 control list_controllers
```

Do not run the physical `camera_system` camera at the same time on the same ROS
graph unless you remap one camera's topics, because both publish the same
`/head_camera/*` contract.
