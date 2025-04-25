# speech/tts.py

import subprocess
import time

def speak_espeak(text, voice="en", pitch=30, speed=140):
    """
    Speaks text using eSpeak adjusting pitch & speed for a Jarvis-like voice.
    """
    subprocess.run([
        "espeak-ng",
        "-v", voice,
        "-p", str(pitch),
        "-s", str(speed),
        text
    ])
    time.sleep(0.2)