# windows/chess_ai.py
import tkinter as tk
import tkinter.messagebox as mb
import chess
import chess.engine
import os
from PIL import Image, ImageTk
#from speech.stt import STTManager
from speech.tts import speak_espeak

class ChessFrame(tk.Frame):
    def __init__(self, parent, controller=None):
        super().__init__(parent, bg="#061222")
        self.controller = controller
        self.board = chess.Board()
        self.engine = chess.engine.SimpleEngine.popen_uci("/usr/games/stockfish") # Path to Stockfish engine
        self.square_size = 45
        self.margin = 27

        self.turn = "user"  # "user" for white moves, "ai" for black moves

        # Lists to hold move history and captured pieces.
        self.user_moves = []
        self.ai_moves = []
        self.user_captures = []
        self.ai_captures = []

        self.load_piece_images()

        # Place Main Menu button in a dedicated frame at the bottom
        if self.controller is not None:
            from jarvis_app import MainMenuFrame
            button_frame = tk.Frame(self, bg="#061222")  # Create a dedicated frame for the button
            button_frame.pack(side="bottom", fill="x")  # Place the frame at the bottom of the ChessFrame

            menu_btn = tk.Button(button_frame, text="Main Menu", font=("Arial", 12),
                                 bg="#0A0F1B", fg="#00FFFF",
                                 command=lambda: self.controller.show_frame(MainMenuFrame))
            menu_btn.pack(side="left", padx=10, pady=10)  # Pack the button inside the frame

        # Create panels for move history.
        self.left_panel = tk.Frame(self, bg="#061222")  # Transparent background
        self.left_panel.pack(side="left", fill="y", padx=10)
        tk.Label(self.left_panel, text="Your Moves & Captures", font=("Arial", 12), fg="#00FDFD", bg="#061222").pack()
        self.user_history = tk.Text(self.left_panel, width=20, height=25, bg="#061222", fg="white", font=("Arial", 10))
        self.user_history.pack(pady=10)

        self.right_panel = tk.Frame(self, bg="#061222")  # Transparent background
        self.right_panel.pack(side="right", fill="y", padx=10)
        tk.Label(self.right_panel, text="Jarvis's Moves & Captures", font=("Arial", 12), fg="#00FDFD", bg="#061222").pack()
        self.ai_history = tk.Text(self.right_panel, width=20, height=25, bg="#061222", fg="white", font=("Arial", 10))
        self.ai_history.pack(pady=10)

        # Create a canvas that includes extra margin for coordinates.
        board_pixels = self.square_size * 8
        canvas_width = self.margin * 2 + board_pixels
        canvas_height = self.margin * 2 + board_pixels
        self.canvas = tk.Canvas(self, width=canvas_width, height=canvas_height, bg="#061222")
        self.canvas.pack(pady=15)
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.selected_square = None

        self.draw_board()

    def load_piece_images(self):
        """Loads images for each chess piece into a dictionary."""
        self.piece_images = {}
        self.history_piece_images = {}  # For smaller images in history
        mapping = {
            "P": "wp.png", "R": "wr.png", "N": "wn.png", "B": "wb.png", "Q": "wq.png", "K": "wk.png",
            "p": "bp.png", "r": "br.png", "n": "bn.png", "b": "bb.png", "q": "bq.png", "k": "bk.png"
        }
        pieces_dir = "/home/lodorici3/Jarvis/images/pieces"
        for sym, filename in mapping.items():
            try:
                path = os.path.join(pieces_dir, filename)
                img = Image.open(path).convert("RGBA")  # Preserve transparency
                # Resize for board display
                img_board = img.resize((self.square_size, self.square_size), Image.Resampling.LANCZOS)
                self.piece_images[sym] = ImageTk.PhotoImage(img_board)
                # Resize for history display
                img_history = img.resize((20, 20), Image.Resampling.LANCZOS)
                self.history_piece_images[sym] = ImageTk.PhotoImage(img_history)
            except Exception as e:
                print(f"Failed to load image for {sym} from {filename}: {e}")

    def on_canvas_click(self, event):
        """
        Handle user clicks on the chessboard.
        """
        col = (event.x - self.margin) // self.square_size
        row = 7 - ((event.y - self.margin) // self.square_size)
        if col < 0 or col > 7 or row < 0 or row > 7:
            return  # Click outside the board
        if self.turn != "user":
            return  # It's not user's turn; ignore clicks.
        sq = chess.square(col, row)

        # Check if the clicked square is already selected
        if self.selected_square == sq:
            self.selected_square = None  # Unselect the square
        else:
            if self.selected_square is None:
                self.selected_square = sq
            else:
                move = chess.Move(self.selected_square, sq)
                self.selected_square = None
                self.user_move(move)

        self.draw_board()  # Redraw the board to show the updated highlight

    def user_move(self, move):
        """Process the user move, update history and capture list if applicable."""
        if move in self.board.legal_moves:
            # Check for capture.
            if self.board.is_capture(move):
                captured = self.board.piece_at(move.to_square)
                if captured:
                    self.user_captures.append(captured.symbol())
            self.board.push(move)
            move_str = chess.square_name(move.from_square) + " -> " + chess.square_name(move.to_square)
            self.user_moves.append(move_str)
            self.update_history()
            self.draw_board()
            if not self.check_win():
                self.turn = "ai"
                self.after(100, self.ai_move)
        else:
            speak_espeak("That move is illegal, sir.", voice="en", pitch=30, speed=140)


    def ai_move(self):
        """
        Handle the AI's move and announce it verbally.
        """
        result = self.engine.play(self.board, chess.engine.Limit(depth=15))
        if self.board.is_capture(result.move):
            captured = self.board.piece_at(result.move.to_square)
            if captured:
                self.ai_captures.append(captured.symbol())
        self.board.push(result.move)
        move_str = chess.square_name(result.move.from_square) + " to " + chess.square_name(result.move.to_square)
        self.ai_moves.append(move_str)
        self.update_history()
        self.draw_board()
        speak_espeak(f"{move_str}.", voice="en", pitch=30, speed=140)  # Announce the move
        self.check_win()
        self.turn = "user"

    def update_history(self):
        """Update the left and right panels with move history and captures."""
        # Clear the user history panel
        self.user_history.delete("1.0", tk.END)
        self.user_history.insert(tk.END, "Moves:\n" + "\n".join(self.user_moves) + "\n\nCaptures:\n")
        for piece in self.user_captures:
            if piece in self.history_piece_images:
                self.user_history.image_create(tk.END, image=self.history_piece_images[piece])
                self.user_history.insert(tk.END, " ")  # Add space between images

        # Clear the AI history panel
        self.ai_history.delete("1.0", tk.END)
        self.ai_history.insert(tk.END, "Moves:\n" + "\n".join(self.ai_moves) + "\n\nCaptures:\n")
        for piece in self.ai_captures:
            if piece in self.history_piece_images:
                self.ai_history.image_create(tk.END, image=self.history_piece_images[piece])
                self.ai_history.insert(tk.END, " ")  # Add space between images

    def check_win(self):
        if self.board.is_game_over():
            outcome = self.board.outcome()
            if outcome.winner is True:
                msg = "Checkmate! You win!"
            elif outcome.winner is False:
                msg = "Checkmate. The AI wins!"
            else:
                msg = "It's a draw!"
            # Ask interactive question
            answer = mb.askquestion("Chess", f"{msg}\nWould you like to play again?")
            if answer == "yes":
                self.new_game()
            else:
                from jarvis_app import MainMenuFrame
                self.controller.show_frame(MainMenuFrame)
            return True
        else:
            if self.board.is_check():
                # Show a temporary "Check!" popup that auto-closes after 2 seconds.
                popup = tk.Toplevel(self)
                popup.configure(bg="#061222")
                popup.overrideredirect(True)
                popup.lift()
                popup.wm_attributes("-topmost", True)
                w, h = 120, 60  # Popup size
                # Position at bottom center of the board
                x = (self.winfo_screenwidth() - w) // 2
                y = self.margin + (self.square_size * 8) + 20
                popup.geometry(f"{w}x{h}+{x}+{y}")
                label = tk.Label(popup, text="Check!", font=("Arial", 14, "bold"), fg="#00FDFD", bg="#061222")
                label.pack(expand=True, fill="both")
                popup.after(2000, popup.destroy)
            return False

    def draw_board(self):
        """
        Draw the chessboard and pieces, including highlighting the selected square.
        """
        self.canvas.delete("all")
        margin = 17
        board_pixels = self.square_size * 8

        # Draw board squares
        for row in range(8):
            for col in range(8):
                x1 = margin + col * self.square_size
                y1 = margin + (7 - row) * self.square_size
                x2 = x1 + self.square_size
                y2 = y1 + self.square_size
                color = "#F0D9B5" if (row + col) % 2 == 0 else "#B58863"

                # Highlight the selected square
                if self.selected_square == chess.square(col, row):
                    color = "#FFD700"  # Gold color for highlighting

                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color)

        # Draw pieces using images
        for sq in chess.SQUARES:
            piece = self.board.piece_at(sq)
            if piece:
                file_index = chess.square_file(sq)
                rank_index = chess.square_rank(sq)
                xC = margin + file_index * self.square_size + self.square_size / 2
                yC = margin + (7 - rank_index) * self.square_size + self.square_size / 2
                symbol = piece.symbol()
                if symbol in self.piece_images:
                    self.canvas.create_image(xC, yC, image=self.piece_images[symbol])
                else:
                    self.canvas.create_text(xC, yC, text=symbol, font=("Arial", 36), fill="black")

        # Draw coordinate labels with smaller font
        files = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
        for col in range(8):
            x = margin + col * self.square_size + self.square_size / 2
            y = margin + board_pixels + 10  # Below the board
            self.canvas.create_text(x, y, text=files[col], font=("Arial", 11), fill="white")
        for row in range(8):
            rank_label = str(8 - row)
            x = margin - 10  # To the left of the board
            y = margin + row * self.square_size + self.square_size / 2
            self.canvas.create_text(x, y, text=rank_label, font=("Arial", 11), fill="white")

    def voice_move_command(self, command):
        """
        Parse a voice command for a chess move.
        Expected formats include:
         - "move e2 to e4"
         - "e2 e4"
        Returns True if the move was executed, False otherwise.
        """
        command = command.lower().replace("move", "").strip()
        # Try to extract two square coordinates.
        parts = command.split()
        if len(parts) < 2:
            # Try splitting by "to"
            if "to" in command:
                parts = command.split("to")
            else:
                speak_espeak("Sorry, I did not understand the move, sir.", voice="en", pitch=30, speed=140)
                return False
        try:
            from_sq = parts[0].strip()
            to_sq = parts[1].strip()
            # Validate that they are 2-character alphanumeric squares
            if len(from_sq) != 2 or len(to_sq) != 2:
                speak_espeak("The move format is incorrect, sir.", voice="en", pitch=30, speed=140)
                return False
            move = chess.Move.from_uci(from_sq + to_sq)
            if move in self.board.legal_moves:
                self.user_move(move)
                return True
            else:
                speak_espeak("That is an illegal move, sir.", voice="en", pitch=30, speed=140)
                return False
        except Exception as e:
            speak_espeak("I encountered an error parsing your move, sir.", voice="en", pitch=30, speed=140)
            print(e)
            return False

    def new_game(self):
        self.board.reset()  # Reset board to initial position.
        self.turn = "user"
        self.user_moves.clear()
        self.ai_moves.clear()
        self.user_captures.clear()
        self.ai_captures.clear()
        self.update_history()
        self.draw_board()

    def destroy(self):
        self.engine.quit()
        super().destroy()
