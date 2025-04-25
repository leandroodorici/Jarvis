# jarvis_app.py

import time
import tkinter as tk
from tkinter import ttk
import threading
import subprocess
#from PIL import Image, ImageTk
import numpy as np
#import queue

import re
from datetime import datetime, timedelta
import requests  # For weather queries

from speech.stt import STTManager 
from speech.tts import speak_espeak
from ultrasonic_monitor import proximity_monitor

# Import game frames
from windows.tic_tac_toe import TicTacToeFrame
from windows.hangman import HangmanFrame
from windows.chess_ai import ChessFrame
from ai_chat import AIJarvis


#import sys

class JarvisApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.is_speaking = False  # Flag to indicate if Jarvis is speaking
        self.title("Jarvis")
        self.attributes("-fullscreen", True)
        self.configure(bg="#061222")
        self.screen_width = self.winfo_screenwidth()
        self.screen_height = self.winfo_screenheight()
        self.geometry(f"{self.screen_width}x{self.screen_height}")

        # Attempt to load background image
        #try:
        #    bg_img = Image.open("/home/lodorici3/Jarvis/images/jarvis_bg.png")
        #    bg_img = bg_img.resize((self.screen_width, self.screen_height), Image.Resampling.LANCZOS)
        #    self.bg_image = ImageTk.PhotoImage(bg_img)
        #except Exception as e:
        #    print("Background image not found or failed to load:", e)
        #    self.bg_image = None

        # Main container for all frames
        self.container = tk.Frame(self, bg="#061222")
        self.container.pack(fill="both", expand=True)
        
        # Add the background image to the container
        #if self.bg_image:
        #    self.bg_label = tk.Label(self.container, image=self.bg_image)
        #    self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        # Initialize STT (Vosk) and load model
        self.stt = STTManager(model_path="/home/lodorici3/Jarvis/voskmodel")
        self.stt.load_model()

        # Calibrate baseline noise at startup
        try:
            self.stt.record_baseline_noise(duration=1.5)
        except Exception as e:
            print("Error during baseline noise calibration:", e)

        # Initialize AI using the local Llama model.
        self.ai = AIJarvis(
            model_path="/home/lodorici3/Jarvis/Llama-3.2-1B-Instruct-Q4_0.gguf",
            n_threads=4
        )

        # Mic lock to prevent concurrent mic usage
        self.mic_lock = threading.Lock()

        # Global flag to enable/disable background listening.
        self.listening_enabled = False  # Disable listening until onboarding is complete
        self.last_interaction_time = time.time()
        
        # Data structures for reminders and to-do list.
        self.reminders = []   # list of dicts: {"time": datetime, "message": str}
        self.todo_list = []   # list of strings
        
        # Create an empty dict to hold frames
        self.frames = {}
        self.current_frame = None

        # Start the proximity monitor thread
        threading.Thread(target=proximity_monitor, args=(self,), daemon=True).start()

        # Start the reminder alarm thread
        threading.Thread(target=self.reminder_alarm_loop, daemon=True).start()

        # Start with the Onboarding Frame
        self.show_frame(OnboardingFrame)
        
        # After a brief delay, Jarvis announces readiness & starts background listening
        self.after(500, lambda: speak_espeak("Jarvis system is online.", voice="en", pitch=30, speed=140))
        threading.Thread(target=self.background_listen, daemon=True).start()

    def reminder_alarm_loop(self):
        """Continuously check for reminders and trigger an alarm when the time is reached."""
        while True:
            now = datetime.now()
            for reminder in self.reminders[:]:  # Iterate over a copy of the list
                if now >= reminder["time"]:
                    # Trigger the alarm
                    speak_espeak(f"Reminder: {reminder['message']}", voice="en", pitch=30, speed=140)
                    self.reminders.remove(reminder)  # Remove the reminder after triggering
            time.sleep(1)  # Check every second
    
    def show_frame(self, frame_class):
        """Destroys the current frame and replaces it with the new one."""
        if self.current_frame is not None:
            self.current_frame.destroy()
        self.current_frame = frame_class(self.container, self)
        self.current_frame.pack(fill="both", expand=True)
        # Update interaction time.
        self.last_interaction_time = time.time()
    
    def background_listen(self):
        """
        Continuously listens in short bursts for the wake word 'jarvis'.
        Then awaits a command and handles it.
        """
        while True:
            if not self.listening_enabled:
                time.sleep(0.3)
                continue
            with self.mic_lock:
                print("Listening for wake word")
                self.stt.open_mic()
                heard = self.stt.listen_once(timeout=3)
                print(f"[Background Listen] Heard: {heard}")
                self.stt.close_mic()
            if "jarvis" in heard or "this" in heard or "janice" in heard or "driver" in heard or "drivers" in heard or "john" in heard:
                self.last_interaction_time = time.time()
                speak_espeak("Yes?", voice="en", pitch=30, speed=140)
                with self.mic_lock:
                    self.stt.open_mic()
                    cmd = self.stt.listen_once(timeout=5)
                    self.stt.close_mic()
                self._handle_command(cmd)
            else:
                time.sleep(0.3)

    def _handle_command(self, text):
        """
        Handles voice commands:
         - Volume up/down/mute
         - Navigation (menu, games, help)
         - Shutdown
         - etc.
        """
        if not text:
            return
        text = text.lower()
        print(f"[Voice Command] {text}")
        self.last_interaction_time = time.time()  # update last interaction time

        # Save the current frame before processing the command
        previous_frame = self.current_frame

        # Trigger clap listening
        if "listen" in text:
            self.listen_for_claps()
            return

        # Volume controls
        if "volume up" in text or "up" in text or "louder" in text or "increase volume" in text:
            subprocess.run(["amixer", "set", "Master", "5%+"])
            speak_espeak("Volume increased.", voice="en", pitch=30, speed=140)
            return
        elif "volume down" in text or "down" in text or "lower" in text or "decrease volume" in text:
            subprocess.run(["amixer", "set", "Master", "5%-"])
            speak_espeak("Volume decreased.", voice="en", pitch=30, speed=140)
            return
        elif "mute" in text:
            subprocess.run(["amixer", "set", "Master", "toggle"])
            speak_espeak("Volume toggled.", voice="en", pitch=30, speed=140)
            return

        # Time query.
        if "time" in text or "what time" in text or "current time" in text:
            now = datetime.now()
            time_str = now.strftime("%-I:%M %p")  # on Linux use %-I to avoid leading zero
            speak_espeak(f"It is {time_str} now, sir.", voice="en", pitch=30, speed=140)
            return
        # Weather query.
        if "weather" in text:
            weather_response = self.get_weather()
            speak_espeak(weather_response, voice="en", pitch=30, speed=140)
            return
        # Reminder command.
        if text.startswith("remind me to"):
            self.handle_reminder_command(text)
            return
        # To-do list commands.
        if "add to do" in text or "add todo" in text or "add" in text or "to do" in text:
            self.handle_todo_add(text)
            return
        if "remove from to do" in text or "remove todo" in text or "delete" in text or "remove" in text: 
            self.handle_todo_remove(text)
            return
        if "what is on my to do list" in text or "list my to do" in text or "to do list" in text or "todo list" in text:
            self.handle_todo_list()
            return
        
        # Handle "guess" command only in HangmanFrame
        if "guess" in text:
            if isinstance(self.current_frame, HangmanFrame):
                self.current_frame.process_voice_guess()
            else:
                print("[Voice Command] Ignoring 'guess' command outside of Hangman.")
            return

        # Voice chess move: e.g., "move e2 to e4"
#        move_match = re.search(r"move\s+([a-h][1-8])\s+to\s+([a-h][1-8])", text)
#        if move_match and isinstance(self.current_frame, ChessFrame):
#            from_sq, to_sq = move_match.groups()
#            import chess
#            move_uci = from_sq + to_sq
#            try:
#                move = chess.Move.from_uci(move_uci)
#                self.current_frame.user_move(move)
#                speak_espeak(f"Moving from {from_sq} to {to_sq}, sir.", voice="en", pitch=30, speed=140)
#            except Exception as e:
#                speak_espeak("That move is not valid, sir.", voice="en", pitch=30, speed=140)
#            return
        
        # Navigation commands.
        if "shutdown" in text or "good bye" in text:
            self.exit_jarvis()
        elif "menu" in text or "back to menu" in text:
            speak_espeak("Returning to the main menu.", voice="en", pitch=30, speed=140)
            self.show_frame(MainMenuFrame)
        elif "chess" in text:
            speak_espeak("Opening Chess.", voice="en", pitch=30, speed=140)
            self.show_frame(ChessFrame)
        elif "tic tac toe" in text or "tic-tac-toe" in text:
            speak_espeak("Opening Tic Tac Toe.", voice="en", pitch=30, speed=140)
            self.show_frame(TicTacToeFrame)
        elif "hangman" in text:
            speak_espeak("Opening Hangman.", voice="en", pitch=30, speed=140)
            self.show_frame(HangmanFrame)
        elif "help" in text:
            self.show_frame(HelpFrame)
        elif "chat" in text or "talk" in text:
            speak_espeak("Activating chat mode.", voice="en", pitch=30, speed=140)
            self.show_frame(ChatFrame)
        elif "games" in text:
            speak_espeak("Opening Games Menu.", voice="en", pitch=30, speed=140)
            self.show_frame(GamesMenuFrame)
        elif "productivity" in text:
            speak_espeak("Opening Productivity Menu.", voice="en", pitch=30, speed=140)
            self.show_frame(ProductivityMenuFrame)
        elif text.startswith("google "):
            query = text[7:]  # Extract the search query
            speak_espeak("Searching online, sir.", voice="en", pitch=30, speed=140)
            result = self.ai._search_web(query)  # Simulate a web search
            speak_espeak(result, voice="en", pitch=30, speed=140)
            # Return to the previous frame after displaying the result
            self.show_frame(type(previous_frame))
            return
        else:
            # Handle unrecognized commands 
            speak_espeak("I'm not sure how to help with that, sir.", voice="en", pitch=30, speed=140)
    
    def launch_chat_mode(self):
        # Launch the chat mode with the AI
        self.show_frame(ChatFrame)
    
    def exit_jarvis(self):
        speak_espeak("Shutting down. Goodbye.", voice="en", pitch=30, speed=140)
        import RPi.GPIO as GPIO
        GPIO.cleanup()
        self.stt.cleanup()
        self.destroy()

# ---------------- Weather, to do list, reminder ------------------        

    def get_weather(self):
        """Fetch the current weather from OpenWeatherMap."""
        API_KEY = "YOUR API KEY HERE"  # Replace with your OpenWeatherMap API key
        city = "Atlanta"  # Change as desired
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
        try:
            r = requests.get(url, timeout=5)
            if r.status_code == 200:
                data = r.json()
                description = data["weather"][0]["description"]
                temp = data["main"]["temp"]
                return f"In {city}, it's {description} with a temperature of {round(temp)} degrees Celsius."
            else:
                return "I'm unable to retrieve the weather information at this moment, sir."
        except Exception as e:
            return "I encountered an error retrieving the weather, sir."

    def handle_reminder_command(self, text):
        """
        Parse reminder command of the format:
        "remind me to <task> at <time>"
        and schedule a reminder.
        """
        # Simple regex to capture task and time.
        match = re.search(r"remind me to (.+) at (\d{1,2}(?::\d{2})?\s*(?:am|pm))", text)
        if match:
            task = match.group(1).strip()
            time_str = match.group(2).strip()
            try:
                reminder_time = datetime.strptime(time_str, "%I:%M %p")
            except ValueError:
                try:
                    reminder_time = datetime.strptime(time_str, "%I %p")
                except ValueError:
                    speak_espeak("I couldn't understand the time format.", voice="en", pitch=30, speed=140)
                    return
            now = datetime.now()
            reminder_datetime = now.replace(hour=reminder_time.hour, minute=reminder_time.minute, second=0, microsecond=0)
            # If the time has already passed today, schedule for the next day.
            if reminder_datetime < now:
                reminder_datetime += timedelta(days=1)
            #delay_ms = int((reminder_datetime - now).total_seconds() * 1000)
            self.reminders.append({"time": reminder_datetime, "message": task})
            speak_espeak(f"Reminder set for {time_str}: {task}.", voice="en", pitch=30, speed=140)
        else:
            speak_espeak("I couldn't understand the reminder command, sir.", voice="en", pitch=30, speed=140)

    def handle_todo_add(self, text):
        """Parse command to add an item to the to-do list."""
        import re
        match = re.search(r"add (.+) to (?:my )?to[-\s]?do list", text)
        if match:
            item = match.group(1).strip()
            self.todo_list.append(item)
            speak_espeak(f"Added {item} to your to-do list, sir.", voice="en", pitch=30, speed=140)
        else:
            speak_espeak("I couldn't add the item to your to-do list, sir.", voice="en", pitch=30, speed=140)

    def handle_todo_remove(self, text):
        """Parse command to remove an item from the to-do list."""
        import re
        match = re.search(r"(?:remove|delete) (.+) from (?:my )?to[-\s]?do list", text)
        if match:
            item = match.group(1).strip()
            if item in self.todo_list:
                self.todo_list.remove(item)
                speak_espeak(f"Removed {item} from your to-do list, sir.", voice="en", pitch=30, speed=140)
            else:
                speak_espeak(f"I couldn't find {item} on your to-do list, sir.", voice="en", pitch=30, speed=140)
        else:
            speak_espeak("I couldn't understand which item to remove, sir.", voice="en", pitch=30, speed=140)

    def handle_todo_list(self):
        """Speak out the current to-do list."""
        if self.todo_list:
            tasks = ", ".join(self.todo_list)
            speak_espeak("Your to-do list includes: " + tasks, voice="en", pitch=30, speed=140)
        else:
            speak_espeak("Your to-do list is empty, sir.", voice="en", pitch=30, speed=140)

# ---------------- Clap Detection ------------------        

    def listen_for_claps(self):
        """
        Listens for claps for 5 seconds after the "listen" command is triggered.
        Responds based on whether claps are detected or not.
        """
        threading.Thread(target=self._clap_detection_thread, daemon=True).start()

    def _clap_detection_thread(self):
        """
        Threaded method to detect claps based on noise levels.
        """
        CLAP_THRESHOLD = 6000  # Noise level threshold for detecting a clap
        CLAP_GAP = 2  # Maximum time (in seconds) between claps to count as a double clap
        clap_count = 0
        first_clap_time = None
        start_time = time.time()

        print("Listening for claps")
        with self.mic_lock:
            self.stt.open_mic()
            try:
                while time.time() - start_time < 5:  # Listen for 5 seconds
                    # Get audio data from the microphone
                    data = self.stt.stream.read(self.stt.frames_buffer, exception_on_overflow=False)
                    audio_data = np.frombuffer(data, dtype=np.int16)
                    amplitude = np.max(np.abs(audio_data))

                    # Debug: Log the amplitude values
                    print(f"[Clap Detection] Amplitude: {amplitude}")

                    # Detect claps based on amplitude threshold
                    if amplitude > CLAP_THRESHOLD:
                        now = time.time()
                        print(f"[Clap Detection] Clap detected with amplitude {amplitude} at {now}")

                        if clap_count == 0:
                            clap_count = 1
                            first_clap_time = now
                            print(f"[Clap Detection] First clap detected. Waiting for second clap...")
                        elif now - first_clap_time <= CLAP_GAP:
                            clap_count += 1
                            print(f"[Clap Detection] Second clap detected within {CLAP_GAP} seconds.")

                        # If two claps are detected, respond and exit
                        if clap_count >= 2:
                            print("Double clap detected. Triggering response")
                            speak_espeak("Well, someone is clapping.", voice="en", pitch=30, speed=140)
                            return
                    else:
                        # Reset clap count if time gap exceeds CLAP_GAP
                        if first_clap_time and time.time() - first_clap_time > CLAP_GAP:
                            print(f"[Clap Detection] Clap gap exceeded {CLAP_GAP} seconds. Resetting...")
                            clap_count = 0
                            first_clap_time = None
            finally:
                self.stt.close_mic()

        # If no claps are detected within 5 seconds
        speak_espeak("Listen to what?", voice="en", pitch=30, speed=140)

# ---------------- Onboarding and Help ------------------

import threading

class OnboardingFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#061222")
        self.controller = controller

        # Style configuration
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Onboard.Title.TLabel",
                        foreground="#00FDFD",
                        background="#061222",
                        font=("Orbitron", 48, "bold"))  # Large title font
        style.configure("Onboard.Content.TLabel",
                        foreground="#FFFFFF",
                        background="#061222",
                        font=("Arial", 14))  # Smaller content font
        style.configure("Onboard.TButton",
                        foreground="#00FFFF",
                        background="#0A0F1B",
                        font=("Orbitron", 14),
                        padding=10)

        # Create a container frame to centralize content
        container = tk.Frame(self, bg="#061222")
        container.place(relx=0.5, rely=0.5, anchor="center")  # Center the container

        # Title
        title_lbl = ttk.Label(container, text="Welcome to J.A.R.V.I.S", style="Onboard.Title.TLabel")
        title_lbl.pack(pady=(0, 20))

        # Onboarding content
        onboarding_text = (
            "I am J.A.R.V.I.S, your personal AI assistant.\n\n"
            "I can help you manage tasks, play games, provide weather updates, and more.\n\n"
            "To interact with me, simply say 'Jarvis' followed by your command.\n\n"
            "If you ever need assistance, just say 'help' or press the Help button."
        )
        content_lbl = ttk.Label(container, text=onboarding_text, style="Onboard.Content.TLabel", wraplength=800, justify="center")
        content_lbl.pack(pady=(0, 20))

        # Continue button
        continue_btn = ttk.Button(container, text="Continue", style="Onboard.TButton",
                                  command=self.complete_onboarding)
        continue_btn.pack(pady=(20, 0))

        # Start onboarding process
        self.after(1000, self.start_onboarding)

    def start_onboarding(self):
        """
        Jarvis speaks: "Is this your first time using me?"
        Then listens for "yes" or "no" and proceeds accordingly.
        """
        
        # Start listening in a short thread to not block UI
        threading.Thread(target=self._listen_for_first_time).start()

    def _listen_for_first_time(self):
        time.sleep(0.5)  # Small delay to avoid overlap
        speak_espeak("Is this your first time using me?", 
                     voice="en", pitch=30, speed=140)
        with self.controller.mic_lock:
            self.controller.stt.open_mic()
            response = self.controller.stt.listen_once(timeout=4)
            self.controller.stt.close_mic()
        
        response = response.lower().strip()
        print(f"[Onboarding] Heard: {response}")
        
        if "yes" in response or "less" in response or "yeah" in response or "affirmative" in response or "this" in response:
            # If user says yes => Provide onboarding instructions
            speak_espeak("Let's get you acquainted with my functions. I can process voice commands, manage tasks, and let you play games. Just ask for help if you ever need guidance.", 
                         voice="en", pitch=30, speed=140)
            
            # After a short pause, go to main menu
            self.after(7000, self.complete_onboarding)

        elif "no" in response:
            # If user says 'no' => "Welcome back"
            speak_espeak("Welcome back, sir.", voice="en", pitch=30, speed=140)
            # After a short pause, go to main menu
            self.after(1000, self.complete_onboarding)
        else:
            # Silence or anything else => "Welcome back"
            speak_espeak("Welcome back, sir.", voice="en", pitch=30, speed=140)
            # After a short pause, go to main menu
            self.after(1000, self.complete_onboarding)

    def complete_onboarding(self):
        """Complete onboarding and enable background listening."""
        self.controller.listening_enabled = True  # Enable background listening
        self.controller.show_frame(MainMenuFrame)

class HelpFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#061222")
        self.controller = controller

        # Create a canvas and a scrollable frame
        canvas = tk.Canvas(self, bg="#061222", highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#061222")

        # Configure the canvas
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Pack the canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Style configuration
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Help.Title.TLabel",
                        foreground="#00FDFD",
                        background="#061222",
                        font=("Orbitron", 24, "bold"))  # Larger title font
        style.configure("Help.Section.TLabel",
                        foreground="#00FFFF",
                        background="#061222",
                        font=("Orbitron", 14, "bold"))  # Section headers
        style.configure("Help.Content.TLabel",
                        foreground="#FFFFFF",
                        background="#061222",
                        font=("Arial", 12))  # Smaller content font

        # Title
        title_lbl = ttk.Label(scrollable_frame, text="J.A.R.V.I.S Help Menu", style="Help.Title.TLabel")
        title_lbl.pack(pady=(20, 10))

        # Help content
        help_content = [
            ("### General Commands ###", [
                "- Say 'Jarvis' followed by your command.",
                "- Example: 'Jarvis, what is the weather today?'"
            ]),
            ("### Navigation ###", [
                "- 'Menu' or 'Back to Menu': Return to the main menu.",
                "- 'Games': Open the Games menu.",
                "- 'Productivity': Open the Productivity menu."
            ]),
            ("### Games ###", [
                "- 'Chess': Play a game of chess.",
                "- 'Tic Tac Toe': Play Tic Tac Toe.",
                "- 'Hangman': Play Hangman."
            ]),
            ("### Productivity ###", [
                "- 'Add [task] to my to-do list': Add a task.",
                "- 'Remove [task] from my to-do list': Remove a task.",
                "- 'What is on my to-do list?': View your to-do list.",
                "- 'Remind me to [task] at [time]': Set a reminder."
            ]),
            ("### System Controls ###", [
                "- 'Volume up/down/mute': Adjust system volume.",
                "- 'Shutdown': Exit J.A.R.V.I.S."
            ]),
            ("### Chat ###", [
                "- 'Chat' or 'Talk': Enter chat mode.",
                "- 'Exit chat': Leave chat mode."
            ]),
            ("### Clap Detection ###", [
                "- Say 'Listen' to activate clap detection.",
                "- Clap twice to trigger a response."
            ]),
            ("If you need further assistance, say 'help' or return to this menu.", [])
        ]

        for section, items in help_content:
            # Section header
            section_lbl = ttk.Label(scrollable_frame, text=section, style="Help.Section.TLabel")
            section_lbl.pack(anchor="w", padx=20, pady=(10, 5))

            # Section content
            for item in items:
                content_lbl = ttk.Label(scrollable_frame, text=item, style="Help.Content.TLabel", wraplength=800, justify="left")
                content_lbl.pack(anchor="w", padx=40)

        # A "Main Menu" button
        menu_btn = tk.Button(self, text="Main Menu", font=("Arial", 12),
                             bg="#0A0F1B", fg="#00FFFF",
                             command=lambda: self.controller.show_frame(MainMenuFrame))
        menu_btn.place(x=10, y=10)

# ---------------- Menu Frame ------------------

class MainMenuFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#061222")
        self.controller = controller
        
        # Style configuration
        import tkinter.ttk as ttk
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Neon.TLabel",
                        foreground="#00FDFD",
                        background="#061222",
                        font=("Orbitron", 48))  # Increased font size for title
        style.configure("Clock.TLabel",
                        foreground="#00FDFD",
                        background="#061222",
                        font=("Orbitron", 20))  # Reduced font size for clock
        style.configure("Neon.TButton",
                        foreground="#00FFFF",
                        background="#0A0F1B",
                        font=("Orbitron", 14),
                        padding=10)
        
        # Create a container frame to centralize content
        container = tk.Frame(self, bg="#061222")
        container.place(relx=0.5, rely=0.5, anchor="center")  # Center the container
        
        # Title
        title_lbl = ttk.Label(container, text="J.A.R.V.I.S", style="Neon.TLabel")
        title_lbl.grid(row=0, column=0, columnspan=2, pady=(0, 15))  # Add spacing below the title

        # Clock
        self.clock_lbl = ttk.Label(container, text="", style="Clock.TLabel")
        self.clock_lbl.grid(row=1, column=0, columnspan=2, pady=(0, 35))  # Add spacing below the clock
        self.update_clock()

        # Games button
        btn_games = ttk.Button(container, text="Games",
                               command=lambda: controller.show_frame(GamesMenuFrame),
                               style="Neon.TButton")
        btn_games.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        # Productivity button
        btn_productivity = ttk.Button(container, text="Productivity",
                                      command=lambda: controller.show_frame(ProductivityMenuFrame),
                                      style="Neon.TButton")
        btn_productivity.grid(row=2, column=1, padx=20, pady=10, sticky="ew")

        # Chat button
        btn_chat = ttk.Button(container, text="Chat with Jarvis",
                              command=lambda: controller.show_frame(ChatFrame),
                              style="Neon.TButton")
        btn_chat.grid(row=3, column=0, padx=20, pady=10, sticky="ew")

        # Exit button
        btn_exit = ttk.Button(container, text="Exit",
                              command=controller.exit_jarvis, style="Neon.TButton")
        btn_exit.grid(row=3, column=1, padx=20, pady=10, sticky="ew")
        
        # Help button bottom left
        help_btn = tk.Button(self, text="Help", font=("Arial", 12),
                            bg="#0A0F1B", fg="#00FFFF",
                            command=lambda: controller.show_frame(HelpFrame))
        help_btn.place(relx=0.0, rely=1.0, x=10, y=-10, anchor="sw")

        # Volume button bottom right
        vol_btn = tk.Button(self, text="Volume", font=("Arial", 12),
                            bg="#0A0F1B", fg="#00FFFF",
                            command=lambda: controller.show_frame(VolumeFrame))
        vol_btn.place(relx=1.0, rely=1.0, x=-10, y=-10, anchor="se")

    def update_clock(self):
        """Update the clock every second."""
        current_time = time.strftime("%I:%M:%S %p")
        self.clock_lbl.config(text=current_time)
        self.after(1000, self.update_clock)


# ---------------- Games Menu Frame ------------------

class GamesMenuFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#061222")
        self.controller = controller

        # Style configuration
        import tkinter.ttk as ttk
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Neon.TLabel",
                        foreground="#00FDFD",
                        background="#061222",
                        font=("Orbitron", 30))  # Match title font size with main menu
        style.configure("Neon.TButton",
                        foreground="#00FFFF",
                        background="#0A0F1B",
                        font=("Orbitron", 14),
                        padding=10)

        # Create a container frame to centralize content
        container = tk.Frame(self, bg="#061222")
        container.place(relx=0.5, rely=0.5, anchor="center")  # Center the container

        # Title
        title_lbl = ttk.Label(container, text="Games Menu", style="Neon.TLabel")
        title_lbl.grid(row=0, column=0, columnspan=2, pady=(0, 15))  # Add spacing below the title

        # Chess button
        btn_chess = ttk.Button(container, text="Play Chess vs AI",
                               command=lambda: controller.show_frame(ChessFrame),
                               style="Neon.TButton")
        btn_chess.grid(row=1, column=0, padx=20, pady=10, sticky="ew")

        # Tic-Tac-Toe button
        btn_ttt = ttk.Button(container, text="Tic-Tac-Toe",
                             command=lambda: controller.show_frame(TicTacToeFrame),
                             style="Neon.TButton")
        btn_ttt.grid(row=1, column=1, padx=20, pady=10, sticky="ew")

        # Hangman button
        btn_hangman = ttk.Button(container, text="Hangman",
                                 command=lambda: controller.show_frame(HangmanFrame),
                                 style="Neon.TButton")
        btn_hangman.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        # Back to Main Menu button
        btn_back = ttk.Button(container, text="Back to Main Menu",
                              command=lambda: controller.show_frame(MainMenuFrame),
                              style="Neon.TButton")
        btn_back.grid(row=2, column=1, padx=20, pady=10, sticky="ew")


# ---------------- Productivity Menu Frame ------------------

class ProductivityMenuFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#061222")
        self.controller = controller

        # Style configuration
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Neon.TLabel",
                        foreground="#00FDFD",
                        background="#061222",
                        font=("Orbitron", 14))  # Match title font size with main menu
        style.configure("Neon.TButton",
                        foreground="#00FFFF",
                        background="#0A0F1B",
                        font=("Orbitron", 10),
                        padding=10)

        # Create a container frame to centralize content
        container = tk.Frame(self, bg="#061222", width=600, height=200)
        container.place(relx=0.5, rely=0.5, anchor="center")  # Center the container

        # Title
        title_lbl = ttk.Label(container, text="Productivity Menu", style="Neon.TLabel")
        title_lbl.grid(row=0, column=0, columnspan=2, pady=(0, 10))  # Add spacing below the title

        # To-Do List Section
        todo_frame = tk.Frame(container, bg="#061222")
        todo_frame.grid(row=1, column=0, padx=10, pady=5, sticky="n")

        todo_lbl = ttk.Label(todo_frame, text="To-Do List", style="Neon.TLabel")
        todo_lbl.pack(pady=(0, 5))

        self.todo_entry = ttk.Entry(todo_frame, width=25, font=("Arial", 12))
        self.todo_entry.pack(pady=5)
        add_todo_btn = ttk.Button(todo_frame, text="Add Task", style="Neon.TButton",
                                  command=self.add_todo)
        add_todo_btn.pack(pady=5)

        # Listbox to display tasks
        self.todo_listbox = tk.Listbox(todo_frame, width=20, height=5, font=("Arial", 12), bg="#061222", fg="#FFFFFF")
        self.todo_listbox.pack(pady=10)

        remove_todo_btn = ttk.Button(todo_frame, text="Remove Selected", style="Neon.TButton",
                                     command=self.remove_todo)
        remove_todo_btn.pack(pady=5)

        # Reminder Section
        reminder_frame = tk.Frame(container, bg="#061222")
        reminder_frame.grid(row=1, column=1, padx=10, pady=10, sticky="n")

        reminder_lbl = ttk.Label(reminder_frame, text="Set Reminder", style="Neon.TLabel")
        reminder_lbl.pack(pady=(0, 5))

        self.reminder_entry = ttk.Entry(reminder_frame, width=30, font=("Arial", 12))
        self.reminder_entry.pack(pady=5)
        self.reminder_time_entry = ttk.Entry(reminder_frame, width=15, font=("Arial", 12))
        self.reminder_time_entry.pack(pady=5)

        set_reminder_btn = ttk.Button(reminder_frame, text="Set Reminder", style="Neon.TButton",
                                      command=self.set_reminder)
        set_reminder_btn.pack(pady=5)

        # Back to Main Menu button
        if self.controller is not None:
            from jarvis_app import MainMenuFrame
            button_frame = tk.Frame(self, bg="#061222")  # Create a dedicated frame for the button
            button_frame.pack(side="bottom", fill="x")  # Place the frame at the bottom of the ChessFrame

            menu_btn = tk.Button(button_frame, text="Main Menu", font=("Arial", 12),
                                 bg="#0A0F1B", fg="#00FFFF",
                                 command=lambda: self.controller.show_frame(MainMenuFrame))
            menu_btn.pack(side="left", padx=10, pady=10)  # Pack the button inside the frame

        # Load the to-do list from the controller
        self.load_todo_list()

    def load_todo_list(self):
        """Load the to-do list from the controller."""
        self.todo_listbox.delete(0, tk.END)  # Clear the listbox
        for task in self.controller.todo_list:
            self.todo_listbox.insert(tk.END, task)

    def add_todo(self):
        """Add a task to the to-do list."""
        task = self.todo_entry.get().strip()
        if task:
            self.controller.todo_list.append(task)  # Add to the global list
            self.todo_listbox.insert(tk.END, task)  # Add to the listbox
            self.todo_entry.delete(0, tk.END)

    def remove_todo(self):
        """Remove the selected task from the to-do list."""
        selected = self.todo_listbox.curselection()
        if selected:
            index = selected[0]
            task = self.todo_listbox.get(index)
            self.controller.todo_list.remove(task)  # Remove from the global list
            self.todo_listbox.delete(index)  # Remove from the listbox

    def set_reminder(self):
        """Set a reminder."""
        task = self.reminder_entry.get().strip()
        time_str = self.reminder_time_entry.get().strip()
        if task and time_str:
            try:
                reminder_time = datetime.strptime(time_str, "%I:%M %p")
                now = datetime.now()
                reminder_datetime = now.replace(hour=reminder_time.hour, minute=reminder_time.minute, second=0, microsecond=0)
                if reminder_datetime < now:
                    reminder_datetime += timedelta(days=1)
                self.controller.reminders.append({"time": reminder_datetime, "message": task})
                self.reminder_entry.delete(0, tk.END)
                self.reminder_time_entry.delete(0, tk.END)
                speak_espeak(f"Reminder set for {time_str}: {task}.", voice="en", pitch=30, speed=140)
            except ValueError:
                speak_espeak("Invalid time format. Please use HH:MM AM/PM.", voice="en", pitch=30, speed=140)

# ---------------- Volume Frame ------------------

class VolumeFrame(tk.Frame):
    """A frame with buttons to adjust system volume up/down or mute."""
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#061222")
        self.controller = controller

        # Style configuration
        import tkinter.ttk as ttk
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Vol.TLabel",
                        foreground="#00FDFD",
                        background="#061222",
                        font=("Orbitron", 30))  # Match title font size with main menu
        style.configure("Vol.TButton",
                        foreground="#00FFFF",
                        background="#0A0F1B",
                        font=("Orbitron", 14),
                        padding=10)

        # Create a container frame to centralize content
        container = tk.Frame(self, bg="#061222")
        container.place(relx=0.5, rely=0.5, anchor="center")  # Center the container

        # Title
        title_lbl = ttk.Label(container, text="Volume Control", style="Vol.TLabel")
        title_lbl.grid(row=0, column=0, columnspan=2, pady=(0, 15))  # Add spacing below the title

        # Volume Up button
        up_btn = ttk.Button(container, text="Volume +", style="Vol.TButton",
                            command=self.volume_up)
        up_btn.grid(row=1, column=0, padx=20, pady=10, sticky="ew")

        # Volume Down button
        down_btn = ttk.Button(container, text="Volume -", style="Vol.TButton",
                              command=self.volume_down)
        down_btn.grid(row=1, column=1, padx=20, pady=10, sticky="ew")

        # Mute Toggle button
        mute_btn = ttk.Button(container, text="Mute Toggle", style="Vol.TButton",
                              command=self.volume_mute)
        mute_btn.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="ew")

        # Back to Main Menu button
        back_btn = ttk.Button(container, text="Back to Main Menu", style="Vol.TButton",
                              command=lambda: controller.show_frame(MainMenuFrame))
        back_btn.grid(row=3, column=0, columnspan=2, padx=20, pady=10, sticky="ew")

    def volume_up(self):
        import subprocess
        subprocess.run(["amixer", "set", "Master", "5%+"])
        speak_espeak("Volume increased.", voice="en", pitch=30, speed=140)

    def volume_down(self):
        import subprocess
        subprocess.run(["amixer", "set", "Master", "5%-"])
        speak_espeak("Volume decreased.", voice="en", pitch=30, speed=140)

    def volume_mute(self):
        import subprocess
        subprocess.run(["amixer", "set", "Master", "toggle"])
        speak_espeak("Volume toggled.", voice="en", pitch=30, speed=140)

# ---------------- Chat Frame ------------------

import threading

class ChatFrame(tk.Frame):
    """
    A ChatFrame that enables continuous audio conversation with Jarvis.
    After entering chat mode, Jarvis waits for you to say the trigger word "activate".
    Once activated, Jarvis starts the conversation by saying:
    "Conversation started. How are you, sir?"
    Then Jarvis continuously listens for your responses until you say "exit chat" or "back to menu."
    The on-screen transcript is updated accordingly.
    """
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#061222")
        self.controller = controller

        # Disable global background listening while in Chat mode.
        self.controller.listening_enabled = False

        # Chat transcript display
        self.transcript = tk.Text(self, bg="#061222", fg="#00FDFD", font=("Arial", 12), wrap="word", state="disabled")
        self.transcript.pack(fill="both", expand=True, padx=20, pady=20)

        # Place Main Menu button in the top-right corner
        if self.controller is not None:
            from jarvis_app import MainMenuFrame
            menu_btn = tk.Button(self, text="Main Menu", font=("Arial", 12),
                                bg="#0A0F1B", fg="#00FFFF",
                                command=lambda: self.controller.show_frame(MainMenuFrame))
            menu_btn.place(relx=1.0, rely=0.0, x=-10, y=10, anchor="ne")  # Place the button at the top-right corner

        # Announce chat mode activation
        speak_espeak("Chat mode activated. Please say 'activate' to begin your conversation.", voice="en", pitch=30, speed=140)
        threading.Thread(target=self.chat_loop, daemon=True).start()

    def chat_loop(self):
        """
        Handles the chat interaction in two phases:
        1. Wait for the trigger word "activate".
        2. Continuous conversation until "exit chat" or "back to menu" is detected.
        """
        # Phase 1: Wait for trigger word "activate"
        activated = False
        while not activated:
            with self.controller.mic_lock:
                self.controller.stt.open_mic()
                utterance = self.controller.stt.listen_once(timeout=5)
                self.controller.stt.close_mic()

            print(f"[ChatFrame] Heard during activation phase: {utterance}")
            if utterance and "activate" in utterance.lower():
                activated = True
                self.add_to_transcript("Jarvis: Conversation started. How are you, sir?")
                speak_espeak("Conversation started. How are you, sir?", voice="en", pitch=30, speed=140)
            else:
                speak_espeak("Please say 'activate' to start the chat, sir.", voice="en", pitch=30, speed=140)

        # Phase 2: Continuous conversation loop
        conversation_active = True
        while conversation_active:
            with self.controller.mic_lock:
                # Listen for user response
                self.controller.stt.open_mic()
                user_response = self.controller.stt.listen_once(timeout=8)
                self.controller.stt.close_mic()

            print(f"[ChatFrame] Heard user response: {user_response}")
            if not user_response:
                continue
            user_response = user_response.lower().strip()
            if "exit chat" in user_response or "back to menu" in user_response:
                speak_espeak("Exiting chat mode. Returning to main menu.", voice="en", pitch=30, speed=140)
                conversation_active = False
                self.exit_chat()
                break

            # Add user response to the transcript
            self.add_to_transcript(f"You: {user_response}")

            # Generate Jarvis's response
            response = self.controller.ai.generate_response(user_response)
            self.add_to_transcript(f"Jarvis: {response}")
            speak_espeak(response, voice="en", pitch=30, speed=140)

    def add_to_transcript(self, text):
        """
        Add a line of text to the chat transcript.
        """
        self.transcript.config(state="normal")
        self.transcript.insert(tk.END, text + "\n")
        self.transcript.see(tk.END)
        self.transcript.config(state="disabled")

    def exit_chat(self):
        """
        Ends chat mode and returns to Main Menu.
        """
        self.controller.listening_enabled = True
        self.controller.show_frame(MainMenuFrame)
