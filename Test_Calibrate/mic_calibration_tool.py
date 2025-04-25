import sounddevice as sd
import numpy as np
import argparse
import time
#import os
from scipy.io.wavfile import write

# Optional GUI
try:
    import matplotlib.pyplot as plt
    USE_GUI_AVAILABLE = True
except ImportError:
    USE_GUI_AVAILABLE = False

DEFAULT_DURATION = 10  # seconds

def list_devices():
    print("Available Audio Input Devices:\n")
    for i, dev in enumerate(sd.query_devices()):
        if dev['max_input_channels'] > 0:
            print(f"[{i}] {dev['name']} - Max channels: {dev['max_input_channels']} - Default SR: {dev['default_samplerate']}")

def get_valid_samplerate(device_id):
    info = sd.query_devices(device_id)
    return int(info['default_samplerate'])

def run_continuous_monitor(device_id=0, duration=None, use_gui=False):
    sr = get_valid_samplerate(device_id)
    print("Starting continuous monitoring. Speak or make noise to test, Ctrl+C to stop.")

    try:
        with sd.InputStream(device=device_id, channels=1, samplerate=sr, dtype='int16') as stream:
            if use_gui and USE_GUI_AVAILABLE:
                fig, ax = plt.subplots()
                bars = ax.bar(["Volume"], [0])
                plt.ylim(0, 1000)
                plt.title("Live Mic Volume")
                plt.ion()
                plt.show()

            start_time = time.time()
            while duration is None or (time.time() - start_time) < duration:
                audio, _ = stream.read(1024)
                audio = np.squeeze(audio)
                volume = np.linalg.norm(audio) / len(audio)
                if use_gui and USE_GUI_AVAILABLE:
                    bars[0].set_height(volume)
                    plt.pause(0.01)
                else:
                    print(f"Volume level: {volume:.4f}", end="\r")
    except KeyboardInterrupt:
        print("\n Stopped monitoring.")
    except Exception as e:
        print("Error:", e)

def run_test_phrase(device_id=0):
    sr = get_valid_samplerate(device_id)
    duration = 5
    print("Prepare to speak. (Noise calibration in progress... please be silent)")
    time.sleep(2)
    print("Recording... Speak clearly.")
    try:
        with sd.InputStream(device=device_id, channels=1, samplerate=sr, dtype='int16') as stream:
            frames = []
            for _ in range(0, int(sr / 1024 * duration)):
                audio, _ = stream.read(1024)
                frames.append(np.copy(audio))
        data = np.concatenate(frames)
        data = np.squeeze(data)
        output_path = "test_phrase.wav"
        write(output_path, sr, data)
        print(f"Recording saved to {output_path}")
    except Exception as e:
        print("Recording failed:", e)

def main():
    parser = argparse.ArgumentParser(description="Microphone Calibration Tool")
    parser.add_argument("-d", "--device", type=int, default=0, help="Input device index (default 0)")
    parser.add_argument("--gui", action="store_true", help="Enable GUI visualization (requires matplotlib)")
    parser.add_argument("--list", action="store_true", help="List available input devices and exit")
    parser.add_argument("--duration", type=int, default=None, help="Duration for monitoring in seconds")

    args = parser.parse_args()

    if args.list:
        list_devices()
        return

    print("Select mode: [1] Continuous noise monitoring  [2] Test phrase recording")
    mode = input("Enter 1 or 2 (or anything else to quit): ").strip()
    
    if mode == "1":
        run_continuous_monitor(device_id=args.device, duration=args.duration, use_gui=args.gui)
    elif mode == "2":
        run_test_phrase(device_id=args.device)
    else:
        print("Exiting.")

if __name__ == "__main__":
    main()
