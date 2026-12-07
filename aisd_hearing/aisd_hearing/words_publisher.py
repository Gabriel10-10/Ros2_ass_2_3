"""Transcribe each WAV file announced on the recording topic."""

import rclpy
import whisper
from rclpy.node import Node
from std_msgs.msg import String


class WordsPublisher(Node):
    def __init__(self):
        super().__init__('words_publisher')
        self.publisher = self.create_publisher(String, 'words', 10)
        # Load once and reuse for subsequent recordings.
        self.model = whisper.load_model('base')
        self.subscription = self.create_subscription(String, 'recording', self.transcribe, 10)
        self.get_logger().info('Whisper ready.')

    def transcribe(self, message):
        try:
            result = self.model.transcribe(message.data, fp16=False, language='en')
        except Exception as exc:
            self.get_logger().error(f'Transcription failed for {message.data}: {exc}')
            return
        text = result['text'].strip()
        if text:
            self.publisher.publish(String(data=text))
            self.get_logger().info(f'Transcript: {text}')


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = WordsPublisher()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()
