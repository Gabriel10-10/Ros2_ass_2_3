# CST8504 Assignment 3 — ROS 2 Hearing

The core assignment implements the four-node speech echo. The course handout
calls the second package both `aisd_speak` and `aisd_speaking`. This project uses
`aisd_speaking`, which matches the handout's setup and run commands. The optional
Ollama bonus is outside this implementation.

## 1. Put the packages into your Assignment 2 repository

On the Ubuntu loaner, extract the ZIP and copy both package directories into
your existing Assignment 2 repository under `~/ros2_ws/src`. Keep the existing
`aisd_msgs` package in the workspace. The handout and supplied client specify
`aisd_msgs/srv/Speak` with a string request field named `words` and a string
response field named `response`. Check that interface after building. Update the
placeholder maintainer email in both manifests before submission.

## 2. Install and build on the loaner

Run from the workspace root. If the loaner already has the Python dependencies,
check that the system Python can import them before reinstalling.

```bash
source /opt/ros/humble/setup.bash
cd ~/ros2_ws
sudo apt install alsa-utils ffmpeg python3-pip
rosdep install -i --from-path src --rosdistro humble -y
python3 -m pip install --user openai-whisper pydub 'gTTS>=2.5'
colcon build
source install/local_setup.bash
ros2 interface show aisd_msgs/srv/Speak
ros2 pkg executables aisd_hearing
ros2 pkg executables aisd_speaking
```

Use the same system Python as ROS 2. The first start of Whisper may download the
base model. gTTS needs internet access during playback. The recording node
creates the installed package's `recordings` directory automatically.

## 3. Rebuild it together, one checkpoint at a time

| Checkpoint | Code to explain | What to verify |
|---|---|---|
| Package setup | `package.xml` declares dependencies. `setup.py` registers executables. | The package executable commands list all four nodes. |
| Record | `listen()` collects 16 kHz mono chunks. Roughly one second of continuous quiet ends an utterance. | The recorder writes a WAV and publishes its path on `/recording`. |
| Transcribe | `transcribe()` passes the WAV path to Whisper and publishes usable text. | `ros2 topic echo /words` shows the sentence. |
| Speak | `speak_callback()` generates MP3 bytes, rewinds the buffer, decodes it and plays it. | A direct call returns `OK` and produces audio. |
| Connect | `request_echo()` prefixes the text and uses `call_async`. | The client logs the status after the service replies. |

The source implements the six audio operations requested by the recorder
template using Python 3. It also avoids the template's infinite loop inside
the timer callback and replaces the client's nested spin with a future callback.
The WAV is stored locally, so the recorder and Whisper need to share filesystem
access. The recording code keeps the WAV clips for inspection.

## 4. Live demo

Open separate terminals on the same loaner. In each one, run:

```bash
source /opt/ros/humble/setup.bash
source ~/ros2_ws/install/local_setup.bash
```

Start the service first, then the client, then Whisper. Wait until Whisper logs
“Whisper ready.” Start the microphone node last.

| Terminal | Command |
|---|---|
| 1 | `ros2 run aisd_speaking speak` |
| 2 | `ros2 run aisd_hearing speak_client` |
| 3 | `ros2 run aisd_hearing words_publisher` |
| 4 | `ros2 run aisd_hearing recording_publisher` |
| Optional monitor | `ros2 topic echo /words` |

Say **“The robot can hear me.”** Pause and show the WAV path in terminal 4,
the transcript in terminal 3, and the service response in terminal 2. Expected
audio is “I heard: The robot can hear me.” Exact punctuation and wording
depend on the transcription. Use headphones if the microphone picks up the echo.
Stop each foreground node with Ctrl+C.

### Test one stage at a time

If the microphone is unavailable, test the speaking service directly:

```bash
ros2 service call /speak aisd_msgs/srv/Speak "{words: 'The speaking service is ready.'}"
```

With the client and service running, test both using a synthetic transcript:

```bash
ros2 topic pub --once /words std_msgs/msg/String "{data: 'This is a text-only test.'}"
```

With Whisper running, provide an existing WAV file on the loaner to test
recognition independently of the recorder. Replace the path with a real file.

```bash
ros2 topic pub --once /recording std_msgs/msg/String "{data: '/absolute/path/test.wav'}"
```

For a missing input device, use `arecord -l` to check ALSA input availability
and list the actual PyAudio indices with:

```bash
python3 - <<'PY'
import pyaudio
audio = pyaudio.PyAudio()
try:
    for index in range(audio.get_device_count()):
        info = audio.get_device_info_by_index(index)
        if info['maxInputChannels']:
            print(index, info['name'])
finally:
    audio.terminate()
PY
ros2 run aisd_hearing recording_publisher --ros-args -p audio_device_index:=0
```

Replace `0` with the device index you found. If the direct service call fails,
check the speak terminal for the gTTS or playback error and confirm that the
loaner has network access, FFmpeg and a working audio output.

## 5. Questions to practice

- **What goes on `/recording`?** A string containing the path to a WAV file.
- **What goes on `/words`?** The recognized text as a ROS string message.
- **Why does `/speak` use a service?** A client requests a particular utterance
  and receives a status for that request.
- **Why rewind the MP3 buffer?** The write leaves the cursor at the end.
  Decoding starts from the first byte.
- **What does the number 10 mean?** It is the ROS message history queue depth
  supplied to the publisher or subscription.
- **How do you isolate a failure?** Check the recording path, then the text
  topic, then call the speaking service directly.

## 6. Submit from the existing repository

Follow the handout's commit milestones if you are recreating the code in
order. Before pushing, inspect `git status` and stage the source package
directories only. After verifying the build and demo on the loaner, commit
any final fixes and push to your existing Assignment 2 repository.

## Sources and verification

- Course handout, *CST8504 Assignment 3 ROS 2 Hearing*, and supplied
  `assn3_files.zip`.
- OpenAI, [Whisper repository](https://github.com/openai/whisper).
- [gTTS module documentation](https://gtts.readthedocs.io/en/latest/module.html).
- Local verification uses synthetic audio chunks and mocked boundaries for
  ROS transport, Whisper, and gTTS playback. The loaner build and live audio
  demonstration require the loaner and its existing ROS 2 workspace.
