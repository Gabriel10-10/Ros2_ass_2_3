"""Capture a microphone utterance and publish the path of its WAV file."""

from array import array
from pathlib import Path
import sys
from uuid import uuid4
import wave

import pyaudio
import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node
from std_msgs.msg import String

RATE = 16000
CHUNK_SIZE = 1024
THRESHOLD = 500
END_SILENT_CHUNKS = 16
MAX_CHUNKS = 235


# Audio helpers adapted from the supplied unr_deepspeech_client.py.
# See unr_deepspeech_LICENSE in this package.
def is_silent(samples):
    return max(abs(sample) for sample in samples) <= THRESHOLD


def normalize(samples):
    peak = max(abs(sample) for sample in samples)
    return array('h', (int(sample * 16384 / peak) for sample in samples))


def trim(samples):
    start = next(i for i, sample in enumerate(samples) if abs(sample) > THRESHOLD)
    tail = next(i for i, sample in enumerate(reversed(samples)) if abs(sample) > THRESHOLD)
    return samples[start:len(samples) - tail]


def add_silence(samples):
    padding = array('h', [0]) * (RATE // 2)
    return padding + samples + padding


def record(stream):
    """Read one chunk so the ROS executor can return between reads."""
    samples = array('h', stream.read(CHUNK_SIZE, exception_on_overflow=False))
    if sys.byteorder == 'big':
        samples.byteswap()
    return samples


def record_to_file(path, samples):
    samples = add_silence(normalize(trim(samples)))
    if sys.byteorder == 'big':
        samples.byteswap()
    with wave.open(str(path), 'wb') as wav:
        wav.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        wav.writeframes(samples.tobytes())


class RecordingPublisher(Node):
    def __init__(self):
        super().__init__('recording_publisher')
        self.publisher = self.create_publisher(String, 'recording', 10)
        self.declare_parameter('audio_device_index', -1)
        device = self.get_parameter('audio_device_index').value
        self.directory = Path(get_package_share_directory('aisd_hearing')) / 'recordings'
        self.directory.mkdir(parents=True, exist_ok=True)
        self.samples = array('h')
        self.quiet_chunks = 0
        self.audio = pyaudio.PyAudio()
        try:
            self.stream = self.audio.open(
                format=pyaudio.paInt16, channels=1, rate=RATE,
                input=True, frames_per_buffer=CHUNK_SIZE,
                input_device_index=None if device == -1 else device,
            )
        except Exception:
            self.audio.terminate()
            raise
        self.create_timer(CHUNK_SIZE / RATE, self.listen)
        self.get_logger().info('Microphone ready. Speak a short sentence, then pause.')

    def listen(self):
        chunk = record(self.stream)
        quiet = is_silent(chunk)
        if not self.samples and quiet:
            return
        self.samples.extend(chunk)
        self.quiet_chunks = self.quiet_chunks + 1 if quiet else 0
        # One second of continuous quiet or roughly 15 seconds of audio ends a clip.
        if self.quiet_chunks < END_SILENT_CHUNKS and len(self.samples) < MAX_CHUNKS * CHUNK_SIZE:
            return
        path = self.directory / f'{uuid4().hex}.wav'
        samples, self.samples = self.samples, array('h')
        self.quiet_chunks = 0
        record_to_file(path, samples)
        self.publisher.publish(String(data=str(path)))
        self.get_logger().info(f'Published WAV path: {path}')

    def destroy_node(self):
        try:
            self.stream.close()
        finally:
            self.audio.terminate()
            super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = RecordingPublisher()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()
