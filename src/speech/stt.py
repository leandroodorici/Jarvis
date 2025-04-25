# speech\stt.py

import pyaudio
import time
import os
import numpy as np
from vosk import Model, KaldiRecognizer
import noisereduce as nr

class STTManager:
    def __init__(self, model_path, sample_rate=16000, frames_buffer=8192):
        self.model_path = model_path
        self.sample_rate = sample_rate
        self.frames_buffer = frames_buffer
        self.model = None
        self.recognizer = None
        self.p = None
        self.stream = None
        self.noise_clip = None  # Baseline noise clip for noise reduction

    # Load the Vosk model
    def load_model(self):
        if not os.path.exists(self.model_path):
            print("Vosk model missing:", self.model_path)
            raise FileNotFoundError
        print("Loading Vosk model from", self.model_path)
        self.model = Model(self.model_path)
        self.recognizer = KaldiRecognizer(self.model, self.sample_rate)

    # Open the microphone stream
    def open_mic(self):
        if not self.p:
            self.p = pyaudio.PyAudio()
        self.stream = self.p.open(format=pyaudio.paInt16,
                                  channels=1,
                                  rate=self.sample_rate,
                                  input=True,
                                  frames_per_buffer=self.frames_buffer)
        self.stream.start_stream()

    # Close the microphone stream
    def close_mic(self):
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None

    # Record baseline noise for noise reduction
    def record_baseline_noise(self, duration=1.5):
        """
        Record baseline noise for the specified duration and store it for noise reduction.
        """
        print(f"Recording baseline noise for {duration} seconds...")
        if not self.stream:
            self.open_mic()

        noise_data = []
        start_time = time.time()
        while time.time() - start_time < duration:
            data = self.stream.read(self.frames_buffer, exception_on_overflow=False)
            audio_data = np.frombuffer(data, dtype=np.int16)
            noise_data.append(audio_data)

        self.noise_clip = np.concatenate(noise_data)
        print("Baseline noise recorded.")

    def listen_once(self, timeout=5):
        """
        Listen for 'timeout' seconds or until we get recognized speech.
        Return recognized text or an empty string if none.
        """
        if not self.stream:
            self.open_mic()

        start_time = time.time()
        text = ""
        try:
            while time.time() - start_time < timeout:
                data = self.stream.read(self.frames_buffer, exception_on_overflow=False)
                audio_data = np.frombuffer(data, dtype=np.int16)

                # Apply noise reduction if baseline noise is available
                if self.noise_clip is not None:
                    audio_data = nr.reduce_noise(y=audio_data, y_noise=self.noise_clip, sr=self.sample_rate)

                # Process the audio data with the recognizer
                if self.recognizer.AcceptWaveform(audio_data.tobytes()):
                    result = self.recognizer.Result()
                    recognized = eval(result)["text"]
                    if recognized:
                        text = recognized
                        break
        except Exception as e:
            print(f"Error during listen_once: {e}")
        finally:
            self.close_mic()  # Ensure the microphone is closed
        return text.lower()

    def cleanup(self):
        self.close_mic()
        if self.p:
            self.p.terminate()
            self.p = None