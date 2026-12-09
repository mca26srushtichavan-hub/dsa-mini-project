"""CustomTkinter windows for the offline Game Arcade."""
import tkinter as tk
import customtkinter as ctk

from backend.arcade_games import (ArtifactSortSession, ARTIFACT_ROUND_SECONDS,
                                  SnakeSession, WordPuzzleSession, PUZZLE_TIME_SECONDS)
from backend.maze_game import LostTempleMazeSession


class ArcadeWindow(ctk.CTkToplevel):
    """Small launcher for the arcade's games."""
    def __init__(self, parent, database):
        super().__init__(parent)
        self.database = database
        self.title("Smart To-Do | Game Arcade")
        self.geometry("1100x760")
        self.resizable(True, True)
        self.after(100, lambda: self.state("zoomed"))
        self.configure(fg_color="#10121a")
        self.transient(parent)
        ctk.CTkLabel(self, text="BRAIN BREAK ARCADE", text_color="#69b8ff",
                     font=ctk.CTkFont(size=25, weight="bold")).pack(anchor="w", padx=24, pady=(24, 3))
        ctk.CTkLabel(self, text="Pick a quick offline game and take a short brain break.",
                     text_color="#9da6bc").pack(anchor="w", padx=24, pady=(0, 17))
        self._game_card("LOST TEMPLE MAZE", "Explore a new maze, find the key, and escape. Use BFS hints when you need a route.", self.open_maze, "#493769")
        self._game_card("ARTIFACT SORT CHALLENGE", "Restore the collection: identify each relic, file it in the right category, and sort before the timer ends.", self.open_artifact_sort, "#82542c")
        self._game_card("SNAKE", "Guide the snake to collect food. Avoid the walls and your tail; undo a move if needed.", self.open_snake, "#203b36")
        self._game_card("🔤  Word Scramble", "Unscramble the word from its clue. Undo guesses and build your score.", self.open_word_puzzle, "#27334a")
        ctk.CTkButton(self, text="Back to To-Do List", fg_color="transparent", text_color="#aeb7cc",
                      hover_color="#242938", command=self.destroy).pack(anchor="e", padx=24, pady=(0, 18))

    def _game_card(self, title, description, command, color):
        card = ctk.CTkFrame(self, fg_color="#1a1e2b", corner_radius=16)
        card.pack(fill="x", padx=24, pady=7)
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=19, weight="bold"), text_color="#f1f4fb").pack(anchor="w", padx=16, pady=(13, 2))
        ctk.CTkLabel(card, text=description, text_color="#9da6bc", wraplength=490, justify="left").pack(anchor="w", padx=16, pady=(0, 10))
        ctk.CTkButton(card, text="Play", fg_color=color, hover_color="#414c62", command=command).pack(anchor="e", padx=14, pady=(0, 13))

    def open_word_puzzle(self): WordPuzzleWindow(self, self.database)
    def open_maze(self): MazeWindow(self, self.database)
    def open_artifact_sort(self): ArtifactSortWindow(self, self.database)
    def open_snake(self): SnakeWindow(self, self.database)


class WordPuzzleWindow(ctk.CTkToplevel):
    def __init__(self, parent, database):
        super().__init__(parent)
        self.database = database
        self.session = WordPuzzleSession(database)
        self.timer_seconds = PUZZLE_TIME_SECONDS
        self.time_remaining = self.timer_seconds
        self.countdown_after_id = None
        self.advance_after_id = None
        self.title("Word Scramble")
        self.geometry("900x700")
        self.minsize(600, 620)
        self.resizable(True, True)
        self.after(100, lambda: self.state("zoomed"))
        self.configure(fg_color="#10121a")
        self.transient(parent)
        self._build()
        self._refresh()
        self._schedule_countdown()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.grab_set()

    def _build(self):
        ctk.CTkLabel(self, text="WORD SCRAMBLE", text_color="#69b8ff",
                     font=ctk.CTkFont(size=25, weight="bold")).pack(anchor="w", padx=22, pady=(20, 2))
        instruction = "Solve the clue. Faster correct answers earn more points."
        ctk.CTkLabel(self, text=instruction,
                     text_color="#9da6bc").pack(anchor="w", padx=22, pady=(0, 14))
        self.header = ctk.CTkFrame(self, fg_color="#1a1e2b", corner_radius=12); self.header.pack(fill="x", padx=20, pady=5)
        self.round_label = ctk.CTkLabel(self.header, text="Puzzle 1", font=ctk.CTkFont(size=14, weight="bold")); self.round_label.pack(side="left", padx=14, pady=12)
        self.score_label = ctk.CTkLabel(self.header, text="Score 0", text_color="#a98bff", font=ctk.CTkFont(size=16, weight="bold")); self.score_label.pack(side="right", padx=14)
        timer_row = ctk.CTkFrame(self, fg_color="transparent"); timer_row.pack(fill="x", padx=22, pady=(8, 2))
        self.timer_label = ctk.CTkLabel(timer_row, text=f"{self.timer_seconds} seconds", text_color="#56d6ae", font=ctk.CTkFont(size=14, weight="bold"))
        self.timer_label.pack(side="left", padx=(0, 12))
        self.timer_bar = ctk.CTkProgressBar(timer_row, height=11, progress_color="#56d6ae", fg_color="#303448", corner_radius=6)
        self.timer_bar.pack(side="left", fill="x", expand=True); self.timer_bar.set(1)
        self.scrambled_label = ctk.CTkLabel(self, text="", text_color="#e5ddff", fg_color="#25203a",
                    corner_radius=14, font=ctk.CTkFont(size=30, weight="bold"))
        self.scrambled_label.pack(fill="x", padx=20, pady=(12, 8), ipady=16)
        self.clue_label = ctk.CTkLabel(self, text="", text_color="#bdc5d8", wraplength=540, font=ctk.CTkFont(size=14))
        self.clue_label.pack(anchor="w", padx=24, pady=(2, 12))
        row = ctk.CTkFrame(self, fg_color="transparent"); row.pack(fill="x", padx=20, pady=5); row.grid_columnconfigure(0, weight=1)
        self.guess_entry = ctk.CTkEntry(row, placeholder_text="Your answer…", height=42)
        self.guess_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8)); self.guess_entry.bind("<Return>", lambda _event: self.submit())
        self.submit_button = ctk.CTkButton(row, text="Check word", width=135, command=self.submit); self.submit_button.grid(row=0, column=1)
        self.message = ctk.CTkLabel(self, text="", text_color="#9da6bc"); self.message.pack(anchor="w", padx=24, pady=2)
        self.history = ctk.CTkScrollableFrame(self, fg_color="#151824", corner_radius=12, height=115); self.history.pack(fill="both", expand=True, padx=20, pady=8)
        actions = ctk.CTkFrame(self, fg_color="transparent"); actions.pack(fill="x", padx=20, pady=5)
        self.undo_button = ctk.CTkButton(actions, text="↶ Undo guess", fg_color="#34394c", command=self.undo); self.undo_button.pack(side="left")
        self.next_button = ctk.CTkButton(actions, text="Next word  →", fg_color="#246c9f",
                                         hover_color="#3288bd", command=self.next_puzzle)
        self.next_button.pack(side="left", padx=8)
        self.new_game_button = ctk.CTkButton(actions, text="New game", fg_color="#34394c", command=self.new_game); self.new_game_button.pack(side="left")

    def _refresh(self):
        session = self.session
        if session.current_answer:
            self.round_label.configure(text=f"Puzzle {session.puzzle_number}")
            self.scrambled_label.configure(text="   ".join(session.scrambled.upper()))
            self.clue_label.configure(text=f"Clue: {session.current_clue}")
        else:
            self.round_label.configure(text="Puzzle set complete")
            self.scrambled_label.configure(text="Great work!")
            self.clue_label.configure(text="You reached the end of the word puzzle set.")
        self.score_label.configure(text=f"Score {session.score}")
        self._refresh_timer_display()
        for child in self.history.winfo_children(): child.destroy()
        if not session.guess_history.display():
            ctk.CTkLabel(self.history, text="Your guesses will appear here.", text_color="#858ea3").pack(pady=18)
        for record in session.guess_history.display():
            color = "#56d6ae" if record["correct"] else "#ff858d"
            mark = "✓" if record["correct"] else "•"
            ctk.CTkLabel(self.history, text=f'{mark}  {record["guess"]}', text_color=color).pack(anchor="w", padx=10, pady=2)
        self.undo_button.configure(state="normal" if not session.undo_stack.is_empty() and not session.solved else "disabled")
        self.next_button.configure(state="normal" if session.solved and not session.puzzle_queue.is_empty() else "disabled")
        self.new_game_button.configure(state="normal" if session.puzzle_queue.is_empty() and session.solved else "disabled")
        self.submit_button.configure(state="normal" if not session.solved else "disabled")


    def submit(self):
        try:
            if not self.guess_entry.get().strip():
                self.message.configure(text="Type a guess first.", text_color="#edb957"); return
            correct = self.session.submit_guess(self.guess_entry.get())
            self.guess_entry.delete(0, "end")
            if correct:
                self._cancel_countdown()
                self.message.configure(text="Correct! Click Next word to continue.", text_color="#56d6ae")
            else:
                self.message.configure(text="Not quite — try again, or undo that guess.", text_color="#ff858d")
            self._refresh()
        except ValueError as error:
            self.message.configure(text=str(error), text_color="#ff858d")

    def undo(self):
        guess = self.session.undo_guess()
        if guess: self.message.configure(text=f"Removed guess: {guess}", text_color="#edb957")
        self._refresh()

    def next_puzzle(self):
        if not self.session.solved:
            self.message.configure(text="Solve the current word before moving on.", text_color="#edb957")
            return
        self._cancel_countdown()
        if self.advance_after_id is not None:
            self.after_cancel(self.advance_after_id)
            self.advance_after_id = None
        if self.session.start_next_puzzle() is None:
            self.time_remaining = 0
            self.message.configure(text="All puzzles completed! Start a new game to play again.", text_color="#56d6ae")
        else:
            self.message.configure(text="New puzzle — good luck!", text_color="#69b8ff")
            self.time_remaining = self.timer_seconds
            self.guess_entry.delete(0, "end")
        self._refresh()
        self._schedule_countdown()

    def new_game(self):
        self._cancel_countdown()
        if self.advance_after_id is not None:
            try: self.after_cancel(self.advance_after_id)
            except tk.TclError: pass
            self.advance_after_id = None
        self.session = WordPuzzleSession(self.database)
        self.time_remaining = self.timer_seconds
        self.guess_entry.delete(0, "end")
        self.message.configure(text="Fresh word set — good luck!", text_color="#69b8ff")
        self._refresh()
        self._schedule_countdown()

    def _refresh_timer_display(self):
        remaining = max(0, self.time_remaining)
        self.timer_label.configure(text=f"Time left: {remaining}s")
        ratio = remaining / self.timer_seconds
        self.timer_bar.set(ratio)
        color = "#ff737d" if remaining <= 7 else "#edb957" if remaining <= 15 else "#56d6ae"
        self.timer_label.configure(text_color=color)
        self.timer_bar.configure(progress_color=color)

    def _schedule_countdown(self):
        if self.session.current_answer and not self.session.solved and self.countdown_after_id is None:
            self.countdown_after_id = self.after(1000, self._countdown_tick)

    def _cancel_countdown(self):
        if self.countdown_after_id is not None:
            try: self.after_cancel(self.countdown_after_id)
            except tk.TclError: pass
            self.countdown_after_id = None

    def _countdown_tick(self):
        self.countdown_after_id = None
        if self.session.solved or not self.session.current_answer:
            return
        self.time_remaining -= 1
        self._refresh_timer_display()
        if self.time_remaining <= 0:
            answer = self.session.expire_current()
            answer_type = getattr(self.session, "timeout_label", "word")
            self.message.configure(text=f"Time's up! The {answer_type} was {answer.upper()}. Loading the next puzzle…", text_color="#ff858d")
            self._refresh()
            if not self.session.puzzle_queue.is_empty():
                self.advance_after_id = self.after(1500, self.next_puzzle)
            else:
                self.message.configure(text="Time's up! No unused puzzles remain. Start a new game to play again.", text_color="#ff858d")
        else:
            self._schedule_countdown()

    def close(self):
        self._cancel_countdown()
        if self.advance_after_id is not None:
            try: self.after_cancel(self.advance_after_id)
            except tk.TclError: pass
            self.advance_after_id = None
        self.destroy()


class SnakeWindow(ctk.CTkToplevel):
    """Responsive Snake game with pause, restart, keyboard, and undo controls."""
    def __init__(self, parent, database):
        super().__init__(parent)
        self.database = database
        self.session = SnakeSession(database)
        self.running = False
        self.after_id = None
        self.title("Snake")
        self.geometry("1000x760")
        self.minsize(720, 600)
        self.resizable(True, True)
        self.after(100, lambda: self.state("zoomed"))
        self.configure(fg_color="#10121a")
        self.transient(parent)
        self._build()
        self._draw()
        self.bind("<KeyPress>", self.on_key)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.focus_force()
        self.grab_set()

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(self, text="SNAKE", text_color="#72e0b8",
                     font=ctk.CTkFont(size=28, weight="bold")).grid(
                         row=0, column=0, sticky="w", padx=22, pady=(17, 1))
        ctk.CTkLabel(self, text="Collect food, grow longer, and avoid the walls and your own tail.",
                     text_color="#aab3c7").grid(row=1, column=0, sticky="w", padx=22, pady=(0, 8))
        self.canvas = tk.Canvas(self, bg="#0c1418", highlightthickness=1,
                                highlightbackground="#345247")
        self.canvas.grid(row=2, column=0, sticky="nsew", padx=20, pady=5)
        self.canvas.bind("<Configure>", lambda _event: self._draw())

        footer = ctk.CTkFrame(self, fg_color="#1a2526", corner_radius=13)
        footer.grid(row=3, column=0, sticky="ew", padx=20, pady=(6, 16))
        footer.grid_columnconfigure(0, weight=1)
        self.score_label = ctk.CTkLabel(footer, text="SCORE  0", text_color="#72e0b8",
                                        font=ctk.CTkFont(size=18, weight="bold"))
        self.score_label.grid(row=0, column=0, sticky="w", padx=14, pady=(9, 2))
        self.status_label = ctk.CTkLabel(footer, text="Ready — press Start, then use arrow keys or WASD.",
                                         text_color="#c3d1cb", anchor="w")
        self.status_label.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))

        controls = ctk.CTkFrame(footer, fg_color="transparent")
        controls.grid(row=0, column=1, rowspan=2, sticky="e", padx=10, pady=8)
        self.play_button = ctk.CTkButton(controls, text="Start", width=90,
                                         fg_color="#24795d", hover_color="#319875",
                                         command=self.toggle)
        self.play_button.grid(row=0, column=0, padx=3, pady=3)
        ctk.CTkButton(controls, text="Undo", width=80, fg_color="#34394c",
                      command=self.undo).grid(row=0, column=1, padx=3, pady=3)
        ctk.CTkButton(controls, text="Restart", width=90, fg_color="#34394c",
                      command=self.restart).grid(row=0, column=2, padx=3, pady=3)
        pad = ctk.CTkFrame(controls, fg_color="transparent")
        pad.grid(row=0, column=3, padx=(8, 2), rowspan=2)
        for text, name, row, column in (("↑", "Up", 0, 1), ("←", "Left", 1, 0),
                                        ("↓", "Down", 1, 1), ("→", "Right", 1, 2)):
            ctk.CTkButton(pad, text=text, width=38, height=30, fg_color="#263b36",
                          hover_color="#365b4e", command=lambda value=name: self.turn(value)
                          ).grid(row=row, column=column, padx=2, pady=2)

    def on_key(self, event):
        directions = {"Up": "Up", "Down": "Down", "Left": "Left", "Right": "Right",
                      "w": "Up", "s": "Down", "a": "Left", "d": "Right"}
        direction = directions.get(event.keysym)
        if direction:
            self.turn(direction)
            return "break"

    def turn(self, direction):
        if self.session.queue_direction(direction):
            self.status_label.configure(text=f"Turn queued: {direction}.", text_color="#a7d8bd")

    def toggle(self):
        if self.session.game_over:
            self.status_label.configure(text="Game over — Undo a move or press Restart.", text_color="#ff858d")
            return
        self.running = not self.running
        self.play_button.configure(text="Pause" if self.running else "Resume")
        self.status_label.configure(text="Playing" if self.running else "Paused",
                                     text_color="#72e0b8" if self.running else "#edb957")
        if self.running:
            self._schedule_tick()
        else:
            self._cancel_tick()

    def _schedule_tick(self):
        if self.running and self.after_id is None:
            self.after_id = self.after(135, self._tick)

    def _cancel_tick(self):
        if self.after_id is not None:
            try:
                self.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None

    def _tick(self):
        self.after_id = None
        if not self.running:
            return
        alive = self.session.tick()
        self._draw()
        if alive:
            self._schedule_tick()
        else:
            self.running = False
            self.play_button.configure(text="Start")
            self.status_label.configure(text="Game over — Undo a move or press Restart.", text_color="#ff858d")

    def undo(self):
        self.running = False
        self._cancel_tick()
        if self.session.undo_move():
            self.play_button.configure(text="Resume")
            self.status_label.configure(text="Last move undone — press Resume to continue.", text_color="#edb957")
        else:
            self.status_label.configure(text="No move to undo yet.", text_color="#edb957")
        self._draw()

    def restart(self):
        self.running = False
        self._cancel_tick()
        self.session = SnakeSession(self.database)
        self.play_button.configure(text="Start")
        self.status_label.configure(text="New game ready — press Start.", text_color="#c3d1cb")
        self._draw()

    def _draw(self):
        if not hasattr(self, "canvas"):
            return
        canvas = self.canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 480)
        height = max(canvas.winfo_height(), 336)
        cell = min(width / self.session.columns, height / self.session.rows)
        board_width = cell * self.session.columns
        board_height = cell * self.session.rows
        left = (width - board_width) / 2
        top = (height - board_height) / 2
        for column in range(self.session.columns + 1):
            x = left + column * cell
            canvas.create_line(x, top, x, top + board_height, fill="#1d302c")
        for row in range(self.session.rows + 1):
            y = top + row * cell
            canvas.create_line(left, y, left + board_width, y, fill="#1d302c")
        if self.session.food:
            x, y = self.session.food
            inset = max(3, cell * .16)
            canvas.create_oval(left + x*cell + inset, top + y*cell + inset,
                               left + (x+1)*cell - inset, top + (y+1)*cell - inset,
                               fill="#ff7185", outline="")
        for index, (x, y) in enumerate(self.session.body_positions()):
            inset = max(2, cell * .08)
            color = "#a8ff75" if index == 0 else "#56d6ae"
            canvas.create_rectangle(left + x*cell + inset, top + y*cell + inset,
                                    left + (x+1)*cell - inset, top + (y+1)*cell - inset,
                                    fill=color, outline="")
        self.score_label.configure(text=f"SCORE  {self.session.score}")

    def close(self):
        self.running = False
        self._cancel_tick()
        self.destroy()


class ArtifactSortWindow(ctk.CTkToplevel):
    """Temple-themed timed relic categorization challenge."""
    BIN_STYLE = {
        "Pottery": ("#7f5433", "#d9a76e"),
        "Jewels": ("#593d70", "#d7a8ff"),
        "Artifacts": ("#66512c", "#f1cf72"),
    }

    def __init__(self, parent, database):
        super().__init__(parent)
        self.database = database
        self.session = ArtifactSortSession(database)
        self.time_remaining = ARTIFACT_ROUND_SECONDS
        self.selected_id = None
        self.clock_after_id = None
        self.title("Artifact Sort Challenge")
        self.geometry("1100x780")
        self.minsize(760, 680)
        self.resizable(True, True)
        self.after(100, lambda: self.state("zoomed"))
        self.configure(fg_color="#1b100c")
        self.transient(parent)
        self._build()
        self._refresh()
        self._schedule_clock()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.grab_set()

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        header = ctk.CTkFrame(self, fg_color="#543019", corner_radius=16,
                              border_width=2, border_color="#c88a42")
        header.grid(row=0, column=0, sticky="ew", padx=22, pady=(18, 10))
        ctk.CTkLabel(header, text="ARTIFACT SORT CHALLENGE", text_color="#ffd37c",
                     font=ctk.CTkFont(size=27, weight="bold")).pack(pady=(12, 1))
        ctk.CTkLabel(header, text="TEMPLE COLLECTION  /  Identify each relic and restore it to its proper archive",
                     text_color="#f0d3a8", font=ctk.CTkFont(size=13)).pack(pady=(0, 11))

        hud = ctk.CTkFrame(self, fg_color="#2a1a10", corner_radius=13)
        hud.grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 9))
        hud.grid_columnconfigure(1, weight=1)
        self.timer_label = ctk.CTkLabel(hud, text="TIME  00:45", text_color="#ffd37c",
                                        font=ctk.CTkFont(size=20, weight="bold"))
        self.timer_label.grid(row=0, column=0, padx=18, pady=(10, 4), sticky="w")
        self.score_label = ctk.CTkLabel(hud, text="SCORE  0 / 100", text_color="#ffe7a6",
                                        font=ctk.CTkFont(size=20, weight="bold"))
        self.score_label.grid(row=0, column=2, padx=18, pady=(10, 4), sticky="e")
        self.timer_bar = ctk.CTkProgressBar(hud, height=9, progress_color="#e2a94c",
                                            fg_color="#533d2b", corner_radius=6)
        self.timer_bar.grid(row=1, column=0, columnspan=3, sticky="ew", padx=18, pady=(0, 10))
        self.timer_bar.set(1)

        self.instruction = ctk.CTkLabel(self, text="Choose a relic, then choose the category where it belongs.",
                                        text_color="#f0d3a8", fg_color="#49301e", corner_radius=10,
                                        font=ctk.CTkFont(size=15, weight="bold"))
        self.instruction.grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 9), ipady=9)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=3, column=0, sticky="nsew", padx=22, pady=0)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)
        inventory_card = ctk.CTkFrame(body, fg_color="#2c1b11", corner_radius=14,
                                      border_width=1, border_color="#694526")
        inventory_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(inventory_card, text="UNSORTED COLLECTION", text_color="#e6b96d",
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=14, pady=(9, 4))
        self.inventory_frame = ctk.CTkFrame(inventory_card, fg_color="transparent")
        self.inventory_frame.pack(fill="x", padx=8, pady=(0, 9))

        bins_frame = ctk.CTkFrame(body, fg_color="transparent")
        bins_frame.grid(row=1, column=0, sticky="nsew")
        for column in range(3):
            bins_frame.grid_columnconfigure(column, weight=1, uniform="artifact_bins")
        self.bin_contents = {}
        for column, category in enumerate(ArtifactSortSession.CATEGORIES):
            base, accent = self.BIN_STYLE[category]
            card = ctk.CTkFrame(bins_frame, fg_color="#382418", corner_radius=14,
                                 border_width=2, border_color=base)
            card.grid(row=0, column=column, sticky="nsew", padx=5)
            title = ctk.CTkLabel(card, text=category.upper(), text_color=accent,
                                 font=ctk.CTkFont(size=16, weight="bold"))
            title.pack(pady=(12, 2))
            count = ctk.CTkLabel(card, text="0 / 2 relics", text_color="#bdab99",
                                 font=ctk.CTkFont(size=12))
            count.pack(pady=(0, 7))
            ctk.CTkButton(card, text=f"Place selected in {category}", fg_color=base,
                          hover_color=accent, text_color="#fff5e5", height=38,
                          command=lambda value=category: self.place_selected(value)
                          ).pack(fill="x", padx=10, pady=(0, 8))
            contents = ctk.CTkFrame(card, fg_color="#261910", corner_radius=9)
            contents.pack(fill="both", expand=True, padx=9, pady=(0, 10))
            self.bin_contents[category] = (count, contents)

        footer = ctk.CTkFrame(self, fg_color="#2a1a10", corner_radius=13)
        footer.grid(row=4, column=0, sticky="ew", padx=22, pady=(10, 8))
        footer.grid_columnconfigure(0, weight=1)
        self.status_label = ctk.CTkLabel(footer, text="Select an item from the collection.",
                                         text_color="#f0d3a8", anchor="w")
        self.status_label.grid(row=0, column=0, sticky="ew", padx=13, pady=10)
        self.undo_button = ctk.CTkButton(footer, text="Undo", width=95, fg_color="#66508a",
                                         hover_color="#8063a8", command=self.undo)
        self.undo_button.grid(row=0, column=1, padx=4, pady=8)
        self.sort_button = ctk.CTkButton(footer, text="Sort collection", width=140,
                                         fg_color="#39834b", hover_color="#4da563",
                                         command=self.sort_collection)
        self.sort_button.grid(row=0, column=2, padx=4, pady=8)
        self.new_button = ctk.CTkButton(footer, text="New round", width=105,
                                        fg_color="#754729", hover_color="#95603c",
                                        command=self.new_round, state="disabled")
        self.new_button.grid(row=0, column=3, padx=4, pady=8)

    def _refresh(self):
        for child in self.inventory_frame.winfo_children():
            child.destroy()
        artifacts = self.session.available_artifacts()
        for index, item in enumerate(artifacts):
            selected = item["id"] == self.selected_id
            button = ctk.CTkButton(
                self.inventory_frame,
                text=f'{item["icon"]}\n{item["name"]}',
                width=145, height=70, corner_radius=10,
                fg_color="#a56b36" if selected else "#52341f",
                hover_color="#c28a4e", text_color="#fff1d8",
                font=ctk.CTkFont(size=14, weight="bold"),
                command=lambda artifact_id=item["id"]: self.select_artifact(artifact_id))
            button.grid(row=index // 6, column=index % 6, padx=4, pady=3, sticky="ew")
        for column in range(6):
            self.inventory_frame.grid_columnconfigure(column, weight=1, uniform="relic_cards")

        for category in ArtifactSortSession.CATEGORIES:
            count_label, contents = self.bin_contents[category]
            for child in contents.winfo_children():
                child.destroy()
            items = self.session.placed_artifacts(category)
            count_label.configure(text=f"{len(items)} / 2 relics")
            if not items:
                ctk.CTkLabel(contents, text="Empty archive", text_color="#9c8975").pack(pady=18)
            for item in items:
                correct_category = self.session.answer_table.search(item["id"])
                if self.session.checked and correct_category == category:
                    detail, text_color, background = "✓ Correct", "#b8f0bf", "#294633"
                elif self.session.checked:
                    detail = f"✗ Wrong — belongs in {correct_category}"
                    text_color, background = "#ffc0a9", "#63372d"
                else:
                    detail, text_color, background = "", "#f3dfc1", "#4b3523"
                label_text = f'{item["icon"]}  {item["name"]}'
                if detail:
                    label_text += f"\n{detail}"
                ctk.CTkLabel(contents, text=label_text,
                             text_color=text_color, fg_color=background,
                             corner_radius=7, font=ctk.CTkFont(size=13, weight="bold")
                             ).pack(fill="x", padx=7, pady=5, ipady=7)

        self.score_label.configure(text=f"SCORE  {self.session.score} / 100")
        seconds = max(0, self.time_remaining)
        self.timer_label.configure(text=f"TIME  00:{seconds:02}",
                                   text_color="#ff8069" if seconds <= 10 else "#ffd37c")
        self.timer_bar.set(seconds / ARTIFACT_ROUND_SECONDS)
        self.undo_button.configure(state="normal" if not self.session.undo_stack.is_empty() and not self.session.finished else "disabled")
        self.sort_button.configure(state="disabled" if self.session.finished else "normal")
        self.new_button.configure(state="normal" if self.session.finished else "disabled")
        if self.session.checked and not self.session.finished:
            mistakes = [row for row in self.session.assignment_history.display()
                        if self.session.answer_table.search(row["item"]["id"]) != row["placed_in"]]
            if mistakes:
                details = "; ".join(
                    f'{row["item"]["name"]} belongs in {self.session.answer_table.search(row["item"]["id"])}'
                    for row in mistakes)
                self.instruction.configure(text=f"{len(mistakes)} misplaced: {details}. Undo placements and try again.")
        elif not self.session.checked and not self.session.finished:
            self.instruction.configure(text="Choose a relic, then choose the category where it belongs.")

    def select_artifact(self, artifact_id):
        if self.session.finished:
            return
        self.selected_id = artifact_id
        self.status_label.configure(text="Relic selected. Choose one of the archive categories.", text_color="#ffd37c")
        self._refresh()

    def place_selected(self, category):
        if self.selected_id is None:
            self.status_label.configure(text="Select a relic from the collection first.", text_color="#ff9a78")
            return
        try:
            item = self.session.place_artifact(self.selected_id, category)
            self.selected_id = None
            self.status_label.configure(text=f'{item["name"]} filed in {category}.', text_color="#9ee0a5")
        except ValueError as error:
            self.status_label.configure(text=str(error), text_color="#ff9a78")
        self._refresh()

    def undo(self):
        item = self.session.undo_placement()
        self.selected_id = None
        if item:
            self.status_label.configure(text=f'{item["name"]} returned to the collection.', text_color="#ffd37c")
        else:
            self.status_label.configure(text="There is no filing to undo.", text_color="#bdab99")
        self._refresh()

    def sort_collection(self):
        if self.session.available_artifacts():
            self.status_label.configure(text="File all six relics before sorting the collection.", text_color="#ffbd74")
            return
        self._finish_round(timed_out=False)

    def _finish_round(self, timed_out):
        result = self.session.sort_artifacts(final=timed_out)
        self.selected_id = None
        if result["complete"]:
            self._cancel_clock()
            self.instruction.configure(text="Round complete. Start a new round to play again.")
            if timed_out:
                message = f'Time is up! You correctly filed {result["correct"]} of {result["total"]}; score {result["score"]}/100.'
                color = "#ff9a78"
            else:
                message = "Perfect sorting! All six relics are in the right archives. Score: 100/100."
                color = "#9ee0a5"
        else:
            mistakes = result["mistakes"]
            details = "; ".join(
                f'{row["item"]["name"]} belongs in {row["correct_category"]}'
                for row in mistakes)
            message = f'{len(mistakes)} relics misplaced. {details}. Undo placements and sort again.'
            color = "#ffbd74"
        self.status_label.configure(text=message, text_color=color)
        self._refresh()

    def new_round(self):
        self.session.start_round()
        self.time_remaining = ARTIFACT_ROUND_SECONDS
        self.selected_id = None
        self.status_label.configure(text="New collection ready. Identify and file each relic.", text_color="#f0d3a8")
        self._refresh()
        self._schedule_clock()

    def _schedule_clock(self):
        if not self.session.finished and self.clock_after_id is None:
            self.clock_after_id = self.after(1000, self._tick_clock)

    def _cancel_clock(self):
        if self.clock_after_id is not None:
            try:
                self.after_cancel(self.clock_after_id)
            except tk.TclError:
                pass
            self.clock_after_id = None

    def _tick_clock(self):
        self.clock_after_id = None
        if self.session.finished:
            return
        self.time_remaining -= 1
        if self.time_remaining <= 0:
            self.time_remaining = 0
            self._finish_round(timed_out=True)
            return
        self._refresh()
        self._schedule_clock()

    def close(self):
        self._cancel_clock()
        self.destroy()


class MazeWindow(ctk.CTkToplevel):
    """Full-screen responsive maze with keyboard and button controls."""
    def __init__(self, parent, database):
        super().__init__(parent)
        self.database = database
        self.session = LostTempleMazeSession(database)
        self.clock_after_id = None
        self.title("Lost Temple Maze")
        self.geometry("1100x800")
        self.minsize(720, 650)
        self.resizable(True, True)
        self.after(100, lambda: self.state("zoomed"))
        self.configure(fg_color="#10121a")
        self.transient(parent)
        self._build()
        self._draw()
        self.bind("<KeyPress>", self.on_key)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.focus_force()
        self._schedule_clock()
        self.grab_set()

    def _build(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(18, 8))
        ctk.CTkLabel(header, text="LOST TEMPLE", text_color="#efc779",
                     font=ctk.CTkFont(size=27, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(header, text="THE SUNKEN SANCTUARY   /   Find the relic. Unlock the gate. Escape.",
                     text_color="#aab3c7", font=ctk.CTkFont(size=13)).pack(anchor="w", pady=(1, 0))

        hud = ctk.CTkFrame(self, fg_color="#1a1e2b", corner_radius=14)
        hud.grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 10))
        for column in range(4):
            hud.grid_columnconfigure(column, weight=1)
        self.moves_value = self._hud_stat(hud, 0, "STEPS", "0", "#6ec7ff")
        self.time_value = self._hud_stat(hud, 1, "TIME IN TEMPLE", "00:00", "#f0c878")
        self.key_value = self._hud_stat(hud, 2, "RELIC", "NOT FOUND", "#eac15b")
        self.hints_value = self._hud_stat(hud, 3, "ROUTE HINTS", "0", "#c6a0ff")

        play_area = ctk.CTkFrame(self, fg_color="transparent")
        play_area.grid(row=2, column=0, sticky="nsew", padx=22, pady=(0, 8))
        play_area.grid_columnconfigure(0, weight=1)
        play_area.grid_rowconfigure(0, weight=1)
        board_frame = ctk.CTkFrame(play_area, fg_color="#171b24", corner_radius=17,
                                   border_width=1, border_color="#594a35")
        board_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        ctk.CTkLabel(board_frame, text="EXPLORATION MAP", text_color="#c5a56b",
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=15, pady=(10, 3))
        self.canvas = tk.Canvas(board_frame, bg="#0c1118", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=(2, 10))
        self.canvas.bind("<Configure>", lambda _event: self._draw())

        side = ctk.CTkFrame(play_area, width=250, fg_color="#1a1e2b", corner_radius=17)
        side.grid(row=0, column=1, sticky="ns")
        side.grid_propagate(False)
        ctk.CTkLabel(side, text="MOVEMENT", text_color="#c5a56b",
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=16, pady=(15, 6))
        ctk.CTkLabel(side, text="Use arrow keys or WASD", text_color="#929cb0",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=16, pady=(0, 8))
        pad = ctk.CTkFrame(side, fg_color="transparent")
        pad.pack(pady=(0, 11))
        directions = (("↑", "up", 0, 1), ("←", "left", 1, 0),
                      ("↓", "down", 1, 1), ("→", "right", 1, 2))
        for glyph, direction, row, column in directions:
            ctk.CTkButton(pad, text=glyph, width=48, height=40, fg_color="#343547",
                          hover_color="#65543a", command=lambda value=direction: self.move(value)
                          ).grid(row=row, column=column, padx=3, pady=3)
        ctk.CTkButton(side, text="⌁  Find route hint", fg_color="#493769",
                      hover_color="#634f87", command=self.show_hint).pack(fill="x", padx=14, pady=4)
        ctk.CTkButton(side, text="↶  Undo step", fg_color="#34394c",
                      hover_color="#494f64", command=self.undo).pack(fill="x", padx=14, pady=4)
        ctk.CTkButton(side, text="⟳  New maze", fg_color="#34394c",
                      hover_color="#494f64", command=self.restart).pack(fill="x", padx=14, pady=(4, 12))
        ctk.CTkFrame(side, height=1, fg_color="#34394c").pack(fill="x", padx=14, pady=4)
        ctk.CTkLabel(side, text="MAP KEY", text_color="#c5a56b",
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=16, pady=(8, 5))
        for label, color in (("You", "#a8ff75"), ("Temple relic", "#f2c94c"),
                             ("Sealed exit", "#ba91ff"), ("Your trail", "#28515a"),
                             ("Hint route", "#725496")):
            row = ctk.CTkFrame(side, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=2)
            ctk.CTkLabel(row, text="●", text_color=color, font=ctk.CTkFont(size=13)).pack(side="left")
            ctk.CTkLabel(row, text=label, text_color="#bbc3d2", font=ctk.CTkFont(size=12)).pack(side="left", padx=7)
        self.status_label = ctk.CTkLabel(side, text="Explore the ruins.", text_color="#56d6ae",
                                         wraplength=215, justify="left")
        self.status_label.pack(side="bottom", anchor="w", padx=16, pady=(8, 13))


    @staticmethod
    def _hud_stat(parent, column, title, value, accent):
        card = ctk.CTkFrame(parent, fg_color="transparent")
        card.grid(row=0, column=column, sticky="ew", padx=10, pady=9)
        ctk.CTkLabel(card, text=title, text_color="#929cb0",
                     font=ctk.CTkFont(size=10, weight="bold")).pack(anchor="w")
        value_label = ctk.CTkLabel(card, text=value, text_color=accent,
                                   font=ctk.CTkFont(size=17, weight="bold"))
        value_label.pack(anchor="w", pady=(2, 0))
        return value_label

    def on_key(self, event):
        directions = {"Up": "up", "Down": "down", "Left": "left", "Right": "right",
                      "w": "up", "s": "down", "a": "left", "d": "right"}
        direction = directions.get(event.keysym)
        if direction:
            self.move(direction)
            return "break"

    def move(self, direction):
        result = self.session.move(direction)
        if result == "wall":
            self.status_label.configure(text="A stone wall blocks that way.", text_color="#edb957")
        elif result == "need_key":
            self.status_label.configure(text="The exit is sealed. Find the golden key first.", text_color="#ff8585")
        elif result == "won":
            self.status_label.configure(text=f"You escaped in {self.session.moves} moves! Score {self.session.score}.", text_color="#56d6ae")
        elif result == "moved":
            self.status_label.configure(text="Key found! Reach the exit." if self.session.has_key else "Explore the maze.", text_color="#56d6ae")
        self._draw(); self._refresh_stats()

    def undo(self):
        if self.session.undo_move():
            self.status_label.configure(text="Last move undone.", text_color="#edb957")
        else:
            self.status_label.configure(text="There are no moves to undo.", text_color="#edb957")
        self._draw(); self._refresh_stats()

    def show_hint(self):
        route = self.session.find_hint()
        if route:
            target = "exit" if self.session.has_key else "key"
            self.status_label.configure(text=f"Highlighted route leads to the {target}. Hints reduce your score.", text_color="#c5a5ff")
        self._draw(); self._refresh_stats()

    def restart(self):
        self.session = LostTempleMazeSession(self.database)
        self.status_label.configure(text="New maze generated. Find the key, then the exit.", text_color="#56d6ae")
        self._draw(); self._refresh_stats()

    def _draw(self):
        if not hasattr(self, "canvas"):
            return
        canvas = self.canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 420)
        height = max(canvas.winfo_height(), 300)
        cell = min(width / self.session.COLUMNS, height / self.session.ROWS)
        left = (width - cell * self.session.COLUMNS) / 2
        top = (height - cell * self.session.ROWS) / 2
        for y in range(self.session.ROWS):
            for x in range(self.session.COLUMNS):
                position = (x, y)
                open_cell = self.session.maze_cells.search(position) is not None
                if not open_cell:
                    color = "#40372a" if (x // 2 + y // 2) % 2 else "#4c402f"
                elif self.session.hint_path.search(position) is not None:
                    color = "#725496"
                elif position == self.session.player:
                    color = "#243d36"
                elif position == self.session.exit:
                    color = "#3e3157"
                elif position == self.session.key and not self.session.has_key:
                    color = "#554821"
                elif self.session.visited_cells.search(position) is not None:
                    color = "#28515a"
                else:
                    color = "#172321" if (x + y) % 2 else "#1b2926"
                pad = max(1, cell * 0.055)
                x0, y0 = left + x * cell + pad, top + y * cell + pad
                canvas.create_rectangle(x0, y0, left + (x + 1) * cell - pad,
                                        top + (y + 1) * cell - pad, fill=color,
                                        outline="#706044" if not open_cell else "#273a32", width=1)
                if open_cell and position == self.session.key and not self.session.has_key:
                    canvas.create_text(left + (x + .5) * cell, top + (y + .5) * cell,
                                       text="✦", fill="#ffe28a", font=("Segoe UI Symbol", max(9, int(cell * .58)), "bold"))
                elif open_cell and position == self.session.exit:
                    canvas.create_text(left + (x + .5) * cell, top + (y + .5) * cell,
                                       text="▣", fill="#d1b4ff", font=("Segoe UI Symbol", max(9, int(cell * .58)), "bold"))
        px, py = self.session.player
        inset = cell * 0.17
        canvas.create_oval(left + px * cell + inset, top + py * cell + inset,
                           left + (px + 1) * cell - inset, top + (py + 1) * cell - inset,
                           fill="#c9ff99", outline="#ffffff", width=2)

    def _refresh_stats(self):
        key_status = "RELIC SECURED" if self.session.has_key else "NOT FOUND"
        seconds = self.session.elapsed_seconds
        self.moves_value.configure(text=str(self.session.moves))
        self.time_value.configure(text=f"{seconds // 60:02}:{seconds % 60:02}")
        self.key_value.configure(text=key_status)
        self.hints_value.configure(text=str(self.session.hints_used))

    def _schedule_clock(self):
        if not self.session.won:
            self.clock_after_id = self.after(1000, self._tick_clock)

    def _tick_clock(self):
        self.clock_after_id = None
        self._refresh_stats()
        self._schedule_clock()

    def close(self):
        if self.clock_after_id is not None:
            try: self.after_cancel(self.clock_after_id)
            except tk.TclError: pass
        self.destroy()


