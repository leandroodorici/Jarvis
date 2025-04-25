# J.A.R.V.I.S - Just A Rather Very Intelligent System  
Georgia Tech | ECE 4180 Final Project

---

## 📖 Project Overview

This project is a **local embedded personal AI assistant** inspired by Marvel's J.A.R.V.I.S. It runs fully offline (unless querying for weather or Google searches) and operates through **voice command**, **touchscreen interface**, and **ultrasonic human detection**.

Upon startup, Jarvis welcomes the user and interactively onboards them if it’s their first time. Throughout use, the assistant can:

- Play games (Chess, Tic-Tac-Toe, Hangman) using **touchscreen** or **voice control**
- Set **reminders** and manage a **to-do list** through voice
- **Recognize user presence** through the ultrasonic sensor
- Tell **current time**
- Tell **current weather** using OpenWeatherMap API
- **Search Google** if commanded (saying "Google [your question]")
- Interact in **Jarvis-style conversation** using a fine-tuned local **Llama 3.2 1B** model
- Speak in a **Robotic voice** using real-time TTS

Jarvis runs on a **Raspberry Pi 4 Model B** connected to peripherals like microphone, speaker, ultrasonic sensor, and touchscreen display.

---

## 🛠️ Hardware Components

| Component             | Purpose                                                        |
|-----------------------|-----------------------------------------------------------------|
| Raspberry Pi 4 (4GB)   | Core computer running the JARVIS system                        |
| Microphone             | Captures user’s voice for real-time Speech-to-Text (STT)        |
| Speaker                | Jarvis responds vocally through TTS                            |
| Touchscreen Display    | User Interface for menus, games, onboarding, and feedback      |
| HC-SR04 Ultrasonic Sensor | Detects user presence through distance measurement            |
| 128GB MicroSD Card     | Storage for OS, models, voice libraries, and project files      |

---

## 🧩 Software Components

| Module                  | Purpose                                                          |
|-------------------------|------------------------------------------------------------------|
| `jarvis_app.py`         | Manages UI transitions, onboarding flow, main app control        |
| `ai_chat.py`            | Controls local Llama 3.2 1B Chat Model for conversation + Google |
| `stt.py`                | Real-time, noise-reduced Speech-to-Text using Vosk               |
| `tts.py`                | Text-to-Speech output with Jarvis-style voice (espeak-ng)        |
| `chess_ai.py`           | Chess game vs Stockfish with move history and voice input        |
| `tic_tac_toe.py`        | Competitive Tic-Tac-Toe game against an AI using minimax         |
| `hangman.py`            | Voice-driven Hangman game with ASCII drawing updates             |
| `ultrasonic_monitor.py` | Detects user proximity and greets user when nearby               |
| `main.py`               | Launches the full J.A.R.V.I.S system                             |

---

## 🔥 Problems Encountered

- **Speech-to-Text Quality**: Needed heavy calibration and noise reduction tuning
- **Real-time Mic Noise Handling**: Developed a separate calibrator tool for best live noise suppression
- **STT/Chat Conditions**: Careful locking was needed to prevent overlapping voice and mic captures
- **Model Optimization**: Chose **Llama 3.2 1B quantized** for best Pi4 performance
- **Sensor Noise**: Fine-tuned ultrasonic sensor thresholds to avoid false positives
- **Chess Integration**: Synchronizing move history, captured pieces, and UI updates with voice moves was complex

---

## 🌎 Real World Similarities

J.A.R.V.I.S in this project is **conceptually similar** to real-world embedded assistants like:

- **Amazon Alexa**
- **Google Assistant**
- **Apple Siri**

**Differences**:
- Fully **local** (except explicit online queries)
- No mandatory cloud/server dependencies
- Fully customizable open-source control (e.g., claps, games, greetings)
- Embedded on a **single Raspberry Pi** with integrated touchscreen instead of using multiple devices or cloud services
- Inspired by fictional character from the Marvel Universe, adding fun experience for fans

---

## 🚀 Future Improvements

- Upgrade STT engine (switch from Vosk to Whisper.cpp for more natural speech understanding)
- Upgrade to a higher quality microphone to improve speech recognition
- Integrate camera-based facial recognition alongside ultrasonic sensing
- Add wake word engine for low-power voice trigger
- Improve Google Search integration using a real API
- Upgrade speaker hardware for higher quality voice output
- Swap TTS to achieve an output voice that resembles JARVIS voice
- Fine-tune Llama model more deeply on Jarvis dialogue dataset (currently limited)
- Enable web browsing using a local lightweight browser interface

---

## 🛠️ Circuit Diagram

![ECE4180_Final_Project drawio](https://github.gatech.edu/lodorici3/Jarvis/assets/70086/ce9cb71d-3663-48a7-a9dc-def80fbbc182)

---

## 🖨️ 3D Print

### Base
![Base](https://github.gatech.edu/lodorici3/Jarvis/assets/70086/26633d62-9710-499f-9cfd-c54fa0bd2b9b)

### Stands
![Stands](https://github.gatech.edu/lodorici3/Jarvis/assets/70086/ad907026-63cb-4b02-ba27-717a41a68a4f)

### Full
![Full](https://github.gatech.edu/lodorici3/Jarvis/assets/70086/e95288a0-9d69-4f3b-846a-690dd400e695)

- The files can be downloaded from this link: https://www.printables.com/model/628991-stand-for-raspberry-pi-7-inch-touch-screen-display/files
- I also added the stl files I used to this repository

---

## 📂 Repository Structure

```
/Jarvis
    /3D Print/
        Base.png
        Full.png
        Stands.png
        angle_2x.stl
        base_1x.stl
    /Test_Calibrate/
        enhance_audio.py
        mic_calibration_tool.py
        real_time_enhanced_stt.py
        test_stt_live.py
        test_ultrasonic.py
    /images/
        /pieces/
            bb.png
            bk.png
            bn.png
            bp.png
            bq.png
            br.png
            wb.png
            wk.png
            wn.png
            wp.png
            wq.png
            wr.png
        jarvis_bg.png
    /src
        /speech/
            stt.py
            tts.py
        /windows/
            chess_ai.py
            hangman.py
            tic_tac_toe.py
        ai_chat.py
        jarvis_app.py
        main.py
        ultrasonic_monitor.py
    /voskmodel
        /am/
            final.mdl
        /conf/
            mfcc.conf
            model.conf
        /graph/
            /phones/
                word_boundary.int
            Gr.fst
            HCLr.fst
            disambig_tid.int
        /ivector/
            final.dubm
            final.ie
            final.mat
            global_cmvn.stats
            online_cmvn.conf
            splice.conf
        README
ECE4180_Final_Project.drawio.png
README
requirements.txt
```

---

✅ **All code was self-written except for open-source libraries used:**
- `vosk` (speech recognition)
- `llama-cpp-python` (local LLM inference)
- `sounddevice`, `numpy`, `noisereduce` (audio calibration)
- `requests`, `beautifulsoup4` (web scraping)
- `python-chess` (chess engine)

---

## 🔬 Observations

- Llama model was too big to be included here. It can be downloaded from this link: https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/blob/main/Llama-3.2-1B-Instruct-Q4_0.gguf
- Run `pip install -r requirements.txt` to install required libraries.
- OpenWeather API needs to be added in order to use the Weather feature (Weather method in jarvis_app.py)
