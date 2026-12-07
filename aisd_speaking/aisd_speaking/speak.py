"""Turn a Speak request into audible speech."""

import io

import rclpy
from aisd_msgs.srv import Speak
from gtts import gTTS
from pydub import AudioSegment
from pydub.playback import play
from rclpy.node import Node


class SpeakService(Node):
    def __init__(self):
        super().__init__('speak')
        self.service = self.create_service(Speak, 'speak', self.speak_callback)

    def speak_callback(self, request, response):
        if not request.words.strip():
            response.response = 'ERROR: empty text'
            return response
        try:
            # Keep the synthesized MP3 in memory.
            with io.BytesIO() as audio:
                gTTS(text=request.words, lang='en', timeout=10).write_to_fp(audio)
                # Rewind so the decoder starts at the first MP3 byte.
                audio.seek(0)
                segment = AudioSegment.from_file(audio, format='mp3')
                # Play on the machine that hosts this service.
                play(segment)
        except Exception as exc:
            self.get_logger().error(f'Speech playback failed: {exc}')
            response.response = 'ERROR: speech playback failed'
        else:
            response.response = 'OK'
        return response


def main(args=None):
    rclpy.init(args=args)
    node = SpeakService()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
