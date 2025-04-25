# windows/hangman.py
import tkinter as tk
#import tkinter.messagebox as mb
import random
#import threading
#import time
from speech.tts import speak_espeak
#from speech.stt import STTManager
import re


class HangmanFrame(tk.Frame):
    def __init__(self, parent, controller=None):
        super().__init__(parent, bg="#061222")
        self.controller = controller
        self.words = ["python", "jarvis", "raspberry", "hangman", "embedded"] # List of words for the game, example words
        self.secret = ""
        self.guesses = set()
        self.lives = 6  # Total lives at the start

        # Place Main Menu button in a dedicated frame at the bottom
        if self.controller is not None:
            from jarvis_app import MainMenuFrame
            button_frame = tk.Frame(self, bg="#061222")  # Create a dedicated frame for the button
            button_frame.pack(side="bottom", fill="x")  # Place the frame at the bottom of the ChessFrame

            menu_btn = tk.Button(button_frame, text="Main Menu", font=("Arial", 12),
                                 bg="#0A0F1B", fg="#00FFFF",
                                 command=lambda: self.controller.show_frame(MainMenuFrame))
            menu_btn.pack(side="left", padx=10, pady=10)  # Pack the button inside the frame

        # Frame for guessed letters
        self.guessed_letters_frame = tk.Frame(self, bg="#061222")
        self.guessed_letters_frame.pack(side="left", fill="y", padx=10)
        tk.Label(self.guessed_letters_frame, text="Guessed Letters:", font=("Arial", 12), fg="#00FDFD", bg="#061222").pack()
        self.guessed_letters_label = tk.Label(self.guessed_letters_frame, text="", font=("Arial", 14), fg="#FFFFFF", bg="#061222", justify="left")
        self.guessed_letters_label.pack(pady=10)

        # Central container for word, lives, and drawing
        central_frame = tk.Frame(self, bg="#061222")
        central_frame.place(relx=0.5, rely=0.3, anchor="center")  # Center the container

        # Word display
        self.label_word = tk.Label(central_frame, font=("Arial", 24), fg="#00FFFD", bg="#061222")
        self.label_word.pack(pady=20)

        # Lives display
        self.label_lives = tk.Label(central_frame, text=f"Lives: {self.lives}", font=("Arial", 14), fg="#00FFFD", bg="#061222")
        self.label_lives.pack(pady=10)

        # Hangman drawing label
        self.label_drawing = tk.Label(central_frame, font=("Courier", 16), fg="#00FFFD", bg="#061222", justify="center")
        self.label_drawing.pack(pady=10)

        # Letter buttons
        self.letter_buttons_frame = tk.Frame(self, bg="#061222")
        self.letter_buttons_frame.place(relx=0.15, rely=0.7)  # Adjusted position of letter buttons
        self.create_letter_buttons()

        self.new_game()

        self.update_display()

        # Start interaction with Jarvis
        self.start_interaction()
    
    def create_letter_buttons(self):
        """
        Create clickable buttons for each letter of the alphabet.
        """
        for i, letter in enumerate("abcdefghijklmnopqrstuvwxyz"):
            btn = tk.Button(self.letter_buttons_frame, text=letter.upper(), font=("Arial", 10),
                            width=2, height=1, bg="#0A0F1B", fg="#00FFFF",
                            command=lambda l=letter: self.guess_letter(l))
            btn.grid(row=i // 13, column=i % 13, padx=2, pady=2)

    def start_interaction(self):
        """
        Start the interaction with Jarvis by prompting the user for a guess.
        """
        speak_espeak("Welcome to Hangman, sir. Let's begin. I have chosen a word. You can guess letters manually or by voice.", voice="en", pitch=30, speed=140)
        self.process_voice_guess()  # Start the voice guessing process

    # List of hangman stages
    # Stage 0: no wrong guesses; Stage 6: full drawing.
    stages = [
        """
         +---+
         |   |
             |
             |
             |
             |
        =========
        """,
        """
         +---+
         |   |
         O   |
             |
             |
             |
        =========
        """,
        """
         +---+
         |   |
         O   |
         |   |
             |
             |
        =========
        """,
        """
         +---+
         |   |
         O   |
        /|   |
             |
             |
        =========
        """,
        """
         +---+
         |   |
         O   |
        /|\  |
             |
             |
        =========
        """,
        """
         +---+
         |   |
         O   |
        /|\  |
        /    |
             |
        =========
        """,
        """
         +---+
         |   |
         O   |
        /|\  |
        / \  |
             |
        =========
        """
    ]
    
    def new_game(self):
        """
        Start a new game by resetting the secret word, guesses, and lives.
        """
        self.secret = random.choice(self.words)
        self.guesses = set()
        self.lives = 6
        self.update_display()
        self.update_guessed_letters()  # Clear the guessed letters display

    def guess_letter(self, letter):
        """
        Process a guessed letter from the user.
        """
        if letter in self.guesses:
            speak_espeak(f"You already guessed the letter {letter}, sir.", voice="en", pitch=30, speed=140)
            return

        self.guesses.add(letter)
        self.update_guessed_letters()

        if letter not in self.secret:
            self.lives -= 1

        self.update_display()

        if all(ch in self.guesses for ch in self.secret):
            self._show_result("You guessed it!")
        elif self.lives <= 0:
            self._show_result(f"You lost! The word was {self.secret}")

    def update_guessed_letters(self):
        """
        Update the display of guessed letters in the left frame.
        """
        self.guessed_letters_label.config(text=" ".join(sorted(self.guesses)))

    def process_voice_guess(self):
        """
        Process the user's voice input for guessing a letter.
        """
        try:
            # Prompt the user for the guess using TTS
            speak_espeak("What letter is your guess, sir?", voice="en-gb", pitch=30, speed=140)
            
            # Use the controller's STT manager to capture the letter
            with self.controller.mic_lock:
                self.controller.stt.open_mic()
                letter_text = self.controller.stt.listen_once(timeout=6)
                self.controller.stt.close_mic()
            
            # Extract the first alphabetical character from the recognized text
            letter = ""
            if letter_text:
                letter_text = letter_text.lower().strip()
                if len(letter_text) == 1 and letter_text.isalpha():
                    # User said just the letter
                    letter = letter_text
                elif "letter" in letter_text or "guess" in letter_text:
                    # User said "letter X" or "guess X"
                    parts = re.split(r"letter|guess", letter_text)
                    if len(parts) > 1:
                        letter = parts[1].strip()[0]  # Get the first character after "letter" or "guess"

            # Validate and process the guessed letter
            if letter and letter.isalpha():
                speak_espeak(f"You guessed the letter {letter}. Let me check.", voice="en", pitch=30, speed=140)
                self.guess_letter(letter)

                # Provide feedback on the guess
                if letter in self.secret:
                    speak_espeak(f"Good guess, sir! The letter {letter} is in the word.", voice="en", pitch=30, speed=140)
                else:
                    speak_espeak(f"Unfortunately, the letter {letter} is not in the word, sir.", voice="en", pitch=30, speed=140)
            else:
                # Handle cases where no valid letter was detected
                speak_espeak("I did not catch any valid letter, sir. Please try again.", voice="en", pitch=30, speed=140)
        except Exception as e:
            print(f"Error during voice guess: {e}")
            speak_espeak("I encountered an error while processing your guess, sir.", voice="en", pitch=30, speed=140)

    def _process_guess(self, letter):
        if not letter or len(letter) != 1 or not letter.isalpha():
            return
        if letter in self.guesses:
            return
        self.guesses.add(letter)
        if letter not in self.secret:
            self.lives -= 1
        self.update_display()

        if all(ch in self.guesses for ch in self.secret):
            self._show_result("You guessed it!")
        elif self.lives <= 0:
            self._show_result(f"You lost! The word was {self.secret}")

    def update_display(self):
        """
        Update the displayed word, lives, and hangman drawing.
        """
        display_word = "".join(ch if ch in self.guesses else "_" for ch in self.secret)
        self.label_word.config(text=display_word)
        self.label_lives.config(text=f"Lives: {self.lives}")
        # Update the hangman drawing based on wrong guesses
        if self.lives > 0:
            wrong_guesses = 6 - self.lives
            self.label_drawing.config(text=self.stages[wrong_guesses])
        else:
            self.label_drawing.config(text=self.stages[6])
        # Update the guessed letters display
        self.guessed_letters_label.config(text=" ".join(sorted(self.guesses)))
        
    def _show_result(self, message):
        """
        Displays a pop-up message with options to restart or go back to the main menu.
        """
        popup = tk.Toplevel(self)
        popup.configure(bg="#061222")
        popup.overrideredirect(True)
        w, h = 400, 200
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        popup.geometry(f"{w}x{h}+{x}+{y}")

        label = tk.Label(popup, text=message, font=("Arial", 16), fg="#00FDFD", bg="#061222")
        label.pack(pady=20)

        # Restart button
        restart_btn = tk.Button(popup, text="Restart", font=("Arial", 12),
                                bg="#0A0F1B", fg="#00FFFF",
                                command=lambda: [popup.destroy(), self.new_game()])
        restart_btn.pack(side="left", padx=20, pady=20)

        # Main Menu button
        if self.controller is not None:
            from jarvis_app import MainMenuFrame
            menu_btn = tk.Button(popup, text="Main Menu", font=("Arial", 12),
                                 bg="#0A0F1B", fg="#00FFFF",
                                 command=lambda: [popup.destroy(), self.controller.show_frame(MainMenuFrame)])
            menu_btn.pack(side="right", padx=20, pady=20)
