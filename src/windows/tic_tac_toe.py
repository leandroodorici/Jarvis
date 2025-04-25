# windows/tic_tac_toe.py
import tkinter as tk
#import tkinter.messagebox as mb
import random
from speech.tts import speak_espeak

class TicTacToeFrame(tk.Frame):
    def __init__(self, parent, controller=None):
        super().__init__(parent, bg="#061222")
        self.controller = controller
        self.board = [""] * 9
        self.current_player = "X"  # User is X; Jarvis is O
        self.buttons = []
        self.recalibration_needed = False  # Track if recalibration message is needed

        # Place Main Menu button in top left.
        if self.controller is not None:
            from jarvis_app import MainMenuFrame
            menu_btn = tk.Button(self, text="Main Menu", font=("Arial", 12),
                                 bg="#0A0F1B", fg="#00FFFF",
                                 command=lambda: self.controller.show_frame(MainMenuFrame))
            menu_btn.place(x=10, y=10)

        # Create a container frame for the board with fixed dimensions.
        board_frame = tk.Frame(self, bg="#061222", width=800, height=800)
        board_frame.pack(pady=60)
        board_frame.pack_propagate(False)  # Prevents the frame from resizing based on its children

        # Create a 3x3 grid of buttons inside board_frame.
        for i in range(9):
            btn = tk.Button(board_frame, text="", font=("Arial", 24), width=4, height=2,
                            command=lambda i=i: self.click_square(i),
                            bg="#0A0F1B", fg="#00FFFF", bd=0, highlightthickness=0)
            btn.grid(row=i // 3, column=i % 3, padx=20, pady=20)
            self.buttons.append(btn)

        self.new_game()

    def new_game(self):
        self.board = ["" for _ in range(9)]
        self.current_player = "X"
        for btn in self.buttons:
            btn.config(text="")

    def click_square(self, index):
        if self.current_player != "X":
            return  # Ignore clicks if it's not user's turn.
        if self.board[index] == "":
            self.board[index] = "X"
            self.buttons[index].config(text="X")
            if self.check_win("X"):
                self._show_result("You win!")
                return
            elif "" not in self.board:
                self._show_result("It's a draw!")
                return
            self.current_player = "O"
            self.ai_move()

    def ai_move(self):
        # Introduce a 20% chance that Jarvis makes a suboptimal move.
        if random.random() < 0.2: # for purpose of presentation, adjust this value as needed
            # Randomly select an empty square for Jarvis to play.
            empty_indices = [i for i, value in enumerate(self.board) if value == ""]
            if empty_indices:
                move = random.choice(empty_indices)
            else:
                move = None
        else:
            # Use minimax to pick the best move for Jarvis.
            _, move = self.minimax(self.board.copy(), 0, True)
        if move is not None:
            self.board[move] = "O"
            self.buttons[move].config(text="O")
            if self.check_win("O"):
                self._show_result("Jarvis (O) wins!")
                return
            elif "" not in self.board:
                self._show_result("It's a draw!")
                return
            self.current_player = "X"

    def minimax(self, board, depth, is_maximizing):
        """Classic minimax algorithm for Tic Tac Toe."""
        if self.check_win_state(board, "O"):
            return 1, None
        elif self.check_win_state(board, "X"):
            return -1, None
        elif "" not in board:
            return 0, None

        if is_maximizing:
            best_score = -float('inf')
            best_move = None
            for i in range(9):
                if board[i] == "":
                    board[i] = "O"
                    score, _ = self.minimax(board, depth + 1, False)
                    board[i] = ""
                    if score > best_score:
                        best_score = score
                        best_move = i
            return best_score, best_move
        else:
            best_score = float('inf')
            best_move = None
            for i in range(9):
                if board[i] == "":
                    board[i] = "X"
                    score, _ = self.minimax(board, depth + 1, True)
                    board[i] = ""
                    if score < best_score:
                        best_score = score
                        best_move = i
            return best_score, best_move

    def check_win_state(self, board, player):
        """Checks if the given board is in a winning state for 'player'."""
        wins = [
            (0, 1, 2), (3, 4, 5), (6, 7, 8),
            (0, 3, 6), (1, 4, 7), (2, 5, 8),
            (0, 4, 8), (2, 4, 6)
        ]
        for a, b, c in wins:
            if board[a] == board[b] == board[c] == player:
                return True
        return False

    def check_win(self, player):
        """Wrapper to check if the current board is winning for 'player'."""
        return self.check_win_state(self.board, player)

    def _show_result(self, message):
        """Displays a pop-up message with recalibration logic."""
        popup = tk.Toplevel(self)
        popup.configure(bg="#061222")
        popup.overrideredirect(True)
        w = 800
        h = 800
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        popup.geometry(f"{w}x{h}+{x}+{y}")

        label = tk.Label(popup, text=message, font=("Arial", 24), fg="#00FDFD", bg="#061222")
        label.pack(expand=True)

        # Handle recalibration messages
        if message == "You win!":
            speak_espeak("This shouldn't have happened. Let me recalibrate my system.", voice="en", pitch=15, speed=100)
            self.recalibration_needed = True
        elif message in ["Jarvis (O) wins!", "It's a draw!"] and self.recalibration_needed:
            speak_espeak("System stabilized. Good luck sir.", voice="en", pitch=30, speed=140)
            self.recalibration_needed = False

        # Close after 3 seconds, then start a new game
        self.new_game()
        popup.after(1500, lambda: [popup.destroy()])
