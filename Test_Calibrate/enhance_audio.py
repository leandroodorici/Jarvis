import numpy as np
import noisereduce as nr
import librosa
import soundfile as sf
from scipy.signal import butter, lfilter

def bandpass_filter(data, sr, lowcut=300.0, highcut=3400.0):
    """Apply a bandpass filter to isolate speech frequencies."""
    nyq = 0.5 * sr
    low = lowcut / nyq
    high = highcut / nyq
    b, a = butter(1, [low, high], btype='band')
    return lfilter(b, a, data)

def normalize_volume(data):
    """Normalize the volume to a target RMS."""
    rms = np.sqrt(np.mean(data**2))
    target_rms = 0.05  # Experiment to avoid clipping
    gain = target_rms / (rms + 1e-6)
    return data * gain

def enhance_audio(input_path, output_path):
    # Load audio file
    y, sr = librosa.load(input_path, sr=None)

    # Step 1: Noise Reduction
    reduced_noise = nr.reduce_noise(y=y, sr=sr)

    # Step 2: Bandpass Filter
    filtered = bandpass_filter(reduced_noise, sr)

    # Step 3: Normalize Volume
    normalized = normalize_volume(filtered)

    # Save enhanced audio
    sf.write(output_path, normalized, sr)
    print(f"Cleaned audio saved to: {output_path}")

if __name__ == "__main__":
    input_file = "test_phrase.wav"  # Or any WAV you want to clean
    output_file = "cleaned_test_phrase.wav"
    enhance_audio(input_file, output_file)
