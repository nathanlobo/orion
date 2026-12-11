import json
import subprocess

from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node
import requests
from std_msgs.msg import String

from voice.locomotion_intent import (
    build_prompt,
    FALLBACK_REPLY,
    parse_llm_response,
)


MODEL_NAME = 'llama3.2:1b'
OLLAMA_TIMEOUT_S = 30.0
WALK_SPEED_MPS = 0.18
TURN_SPEED_RADPS = 0.35


class LLMProcessor(Node):
    def __init__(self):
        super().__init__('llm_processor')
        self.declare_parameter('enable_motion', True)
        self.enable_motion = bool(self.get_parameter('enable_motion').value)

        self.subscription = self.create_subscription(
            String,
            '/llm_prompt',
            self.prompt_callback,
            10,
        )
        self.publisher_ = self.create_publisher(String, '/llm_response', 10)
        self.goal_publisher = self.create_publisher(
            String,
            '/orion/locomotion_goal',
            10,
        )
        self.cmd_vel_publisher = self.create_publisher(Twist, '/cmd_vel', 10)

        self.windows_ip = self.get_wsl_host_ip()
        self.get_logger().info(
            f'LLM node connecting to Windows Ollama at {self.windows_ip}; '
            f'motion enabled={self.enable_motion}.'
        )

    def get_wsl_host_ip(self):
        try:
            result = subprocess.run(
                ['ip', 'route', 'show', 'default'],
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout.split()[2]
        except (OSError, subprocess.CalledProcessError, IndexError):
            self.get_logger().error('Could not determine the Windows gateway IP.')
            return '127.0.0.1'

    def prompt_callback(self, msg):
        url = f'http://{self.windows_ip}:11434/api/generate'
        payload = {
            'model': MODEL_NAME,
            'prompt': build_prompt(msg.data),
            'stream': False,
            'format': 'json',
        }
        try:
            response = requests.post(url, json=payload, timeout=OLLAMA_TIMEOUT_S)
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            self.get_logger().error(f'Ollama request failed: {exc}')
            self._publish_reply("I can't reach my language model right now.")
            return

        if isinstance(data, dict) and 'error' in data:
            self.get_logger().error(f'Ollama API error: {data["error"]}')
            self._publish_reply("I can't complete that request right now.")
            return
        if not isinstance(data, dict) or 'response' not in data:
            self.get_logger().error('Ollama returned an invalid response envelope.')
            self._publish_reply("I couldn't understand that response. Please try again.")
            return

        intent = parse_llm_response(data['response'])
        if intent.action == 'none' and intent.reply == FALLBACK_REPLY:
            self.get_logger().warning('Ollama output did not match the locomotion JSON schema.')
        self._publish_reply(intent.reply)

        if intent.action == 'none':
            return
        if not self.enable_motion and intent.action != 'stop':
            self.get_logger().warning(
                f'Motion disabled; ignoring {intent.action!r} intent.'
            )
            return

        goal = String()
        goal.data = json.dumps({
            'action': intent.action,
            'distance_m': intent.distance_m,
            'angle_deg': intent.angle_deg,
        })
        self.goal_publisher.publish(goal)

        twist = Twist()
        if intent.action == 'walk':
            twist.linear.x = WALK_SPEED_MPS if intent.distance_m > 0 else -WALK_SPEED_MPS
        elif intent.action == 'turn':
            twist.angular.z = (
                TURN_SPEED_RADPS if intent.angle_deg > 0 else -TURN_SPEED_RADPS
            )
        self.cmd_vel_publisher.publish(twist)

    def _publish_reply(self, text):
        message = String()
        message.data = text
        self.publisher_.publish(message)


def main(args=None):
    rclpy.init(args=args)
    node = LLMProcessor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
