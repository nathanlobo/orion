import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class CommandParserNode(Node):
    def __init__(self):
        super().__init__('command_parser')
        self.subscription = self.create_subscription(
            String,
            '/speech_to_text',
            self.stt_callback,
            10,
        )
        self.llm_pub = self.create_publisher(String, '/llm_prompt', 10)
        self.get_logger().info('Forwarding speech transcripts to /llm_prompt.')

    def stt_callback(self, msg):
        transcript = msg.data.strip()
        if not transcript:
            self.get_logger().warning('Ignoring an empty speech transcript.')
            return
        prompt = String()
        prompt.data = transcript
        self.llm_pub.publish(prompt)


def main(args=None):
    rclpy.init(args=args)
    node = CommandParserNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
