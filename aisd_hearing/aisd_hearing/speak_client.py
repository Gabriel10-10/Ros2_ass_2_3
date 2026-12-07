"""Ask the speaking service to repeat the transcript."""

import rclpy
from aisd_msgs.srv import Speak
from rclpy.node import Node
from std_msgs.msg import String


class SpeakClient(Node):
    def __init__(self):
        super().__init__('speak_client')
        self.client = self.create_client(Speak, 'speak')
        self.subscription = self.create_subscription(String, 'words', self.request_echo, 10)

    def request_echo(self, message):
        if not self.client.service_is_ready():
            self.get_logger().warning('Start the speak service before sending words.')
            return
        request = Speak.Request()
        request.words = f'I heard: "{message.data}"'
        # Return control to the executor so it can process the service reply.
        future = self.client.call_async(request)
        future.add_done_callback(self.report_response)

    def report_response(self, future):
        try:
            response = future.result()
        except Exception as exc:
            self.get_logger().error(f'Speak request failed: {exc}')
            return
        self.get_logger().info(f'Speak response: {response.response}')


def main(args=None):
    rclpy.init(args=args)
    node = SpeakClient()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
