import json

import rclpy
from std_msgs.msg import String

from voice import llm_node


class CapturingPublisher:
    def __init__(self):
        self.messages = []

    def publish(self, message):
        self.messages.append(message)


class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {
            'response': (
                '{"reply":"Sure, heading forward a meter.","action":"walk",'
                '"distance_m":1.0,"angle_deg":0.0}'
            )
        }


def test_llm_json_response_publishes_speech_and_locomotion(monkeypatch):
    rclpy.init()
    node = llm_node.LLMProcessor()
    response_publisher = CapturingPublisher()
    goal_publisher = CapturingPublisher()
    cmd_vel_publisher = CapturingPublisher()
    node.publisher_ = response_publisher
    node.goal_publisher = goal_publisher
    node.cmd_vel_publisher = cmd_vel_publisher
    requests = []
    monkeypatch.setattr(
        llm_node.requests,
        'post',
        lambda url, json, timeout: requests.append((url, json, timeout)) or FakeResponse(),
    )

    try:
        node.prompt_callback(String(data='walk forward a meter'))
    finally:
        node.destroy_node()
        rclpy.shutdown()

    assert response_publisher.messages[0].data == 'Sure, heading forward a meter.'
    goal = json.loads(goal_publisher.messages[0].data)
    assert goal == {
        'action': 'walk',
        'distance_m': 1.0,
        'angle_deg': 0.0,
    }
    assert cmd_vel_publisher.messages[0].linear.x == llm_node.WALK_SPEED_MPS
    assert requests[0][0].endswith(':11434/api/generate')
    assert requests[0][1]['format'] == 'json'
    assert requests[0][1]['stream'] is False
    assert requests[0][1]['model'] == llm_node.MODEL_NAME
    assert 'User: walk forward a meter' in requests[0][1]['prompt']
