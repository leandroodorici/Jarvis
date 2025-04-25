# test_stt_live.py
import sys
import os

# Add the parent directory of 'src' to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from speech.stt import STTManager
import time

def main():
    print("Initializing Jarvis STT (enhanced)...")
    stt = STTManager()
    stt.load_model()

    # Record baseline noise if needed
    print("Calibrating microphone for background noise... (Be silent)")
    stt.record_baseline_noise(duration=2)

    print("\n Microphone ready. Speak your command or say something.")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            result = stt.listen_once(timeout=8)
            if result:
                print(f"You said: \"{result}\"\n")
            else:
                print("Nothing recognized.\n")
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n Exiting STT test.")

if __name__ == "__main__":
    main()
