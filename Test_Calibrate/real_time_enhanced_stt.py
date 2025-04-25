import noisereduce as nr
import numpy as np
import sounddevice as sd
import queue
import threading
import vosk
import sys
import json
import os

# Constants
DEFAULT_SAMPLE_RATE = 16000
DEVICE_INDEX = None  # Set to None to use default input
NOISE_PROFILE_SECONDS = 1  # Seconds to record for baseline noise
CHUNK_DURATION = 1.0  # Seconds of audio per chunk
MODEL_PATH = "/home/lodorici3/Jarvis/voskmodel"

# Queues for streaming
audio_queue = queue.Queue()
result_queue = queue.Queue()


def record_baseline_noise(duration=NOISE_PROFILE_SECONDS, samplerate=DEFAULT_SAMPLE_RATE):
    print("Capturing baseline noise. Please be quiet...")
    noise = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype="float32", device=DEVICE_INDEX)
    sd.wait()
    return noise.flatten()


def audio_callback(indata, frames, time_info, status):
    if status:
        print("Stream status:", status, file=sys.stderr)
    audio_queue.put(indata.copy())


def process_audio(model, noise_clip):
    recognizer = vosk.KaldiRecognizer(model, DEFAULT_SAMPLE_RATE)
    recognizer.SetWords(True)
    recognizer.SetPartialWords(True)

    while True:
        try:
            audio_chunk = audio_queue.get(timeout=2)
            audio_np = audio_chunk.flatten()

            # Apply noise reduction
            reduced_audio = nr.reduce_noise(y=audio_np, sr=DEFAULT_SAMPLE_RATE, y_noise=noise_clip)

            # Normalize volume
            max_val = np.max(np.abs(reduced_audio))
            if max_val > 0:
                reduced_audio = reduced_audio * (0.8 / max_val)
                reduced_audio = np.clip(reduced_audio, -1.0, 1.0)

            # Feed to Vosk
            int16_audio = (reduced_audio * 32767).astype(np.int16).tobytes()
            if recognizer.AcceptWaveform(int16_audio):
                result = json.loads(recognizer.Result())
                result_queue.put(result.get("text", ""))
            else:
                partial = json.loads(recognizer.PartialResult())
                if "partial" in partial and partial["partial"]:
                    result_queue.put(partial["partial"])

        except queue.Empty:
            continue


def run_real_time_stt():
    if not os.path.exists(MODEL_PATH):
        print(f"Model not found at {MODEL_PATH}")
        sys.exit(1)

    model = vosk.Model(MODEL_PATH)

    noise_clip = record_baseline_noise()

    # Start audio stream
    with sd.InputStream(samplerate=DEFAULT_SAMPLE_RATE, channels=1, dtype="float32",
                        callback=audio_callback, blocksize=int(DEFAULT_SAMPLE_RATE * CHUNK_DURATION),
                        device=DEVICE_INDEX):
        print("Real-time STT with enhanced audio. Speak now!")
        processor = threading.Thread(target=process_audio, args=(model, noise_clip), daemon=True)
        processor.start()

        try:
            while True:
                try:
                    result = result_queue.get(timeout=2)
                    if result:
                        print("Recognized:", result)
                except queue.Empty:
                    pass
        except KeyboardInterrupt:
            print("\n Exiting...")


if __name__ == "__main__":
    run_real_time_stt()
