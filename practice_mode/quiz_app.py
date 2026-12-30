# -*- coding: utf-8 -*-
"""
MTE Quiz App
============
A tkinter + SQLite quiz application covering the Mechatronics Engineering
(MTE-coded) departmental courses, each with Easy / Medium / Hard question sets.

Run:
    python3 quiz_app.py

Requires:
    - mte_quiz.db in the same folder (generate/regenerate with build_db.py)
    - Python 3 with tkinter (usually included by default; on some Linux
      distros install with: sudo apt-get install python3-tk)
"""
import os
import random
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mte_quiz.db")

QUESTIONS_PER_ROUND = 5  # matches the number of questions stored per difficulty


def shuffle_options(texts, correct):
    """Mix up the four option texts and return them with the new correct letter."""
    order = [0, 1, 2, 3]
    random.shuffle(order)
    options = {letter: texts[i] for letter, i in zip("ABCD", order)}
    return options, "ABCD"[order.index("ABCD".index(correct))]


def get_connection():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Run build_db.py first to create it."
        )
    return sqlite3.connect(DB_PATH)


class QuizApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MTE Quiz App - Mechatronics Engineering")
        self.geometry("720x520")
        self.minsize(640, 480)
        self.configure(bg="#0f1b2d")

        self.selected_course_code = None
        self.selected_difficulty = None
        self.questions = []          # list of dicts for the current round
        self.current_index = 0
        self.score = 0
        self.selected_answer_var = tk.StringVar(value="")

        self._build_style()

        # Container that holds whichever frame ("screen") is active
        self.container = tk.Frame(self, bg="#0f1b2d")
        self.container.pack(fill="both", expand=True)

        self.frames = {}
        for F in (HomeScreen, DifficultyScreen, QuizScreen, ResultScreen):
            frame = F(self.container, self)
            self.frames[F.__name__] = frame
            frame.place(relwidth=1, relheight=1)

        self.show_frame("HomeScreen")

    def _build_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TButton", font=("Segoe UI", 11), padding=6)
        style.configure("Course.TButton", font=("Segoe UI", 10), padding=8)
        style.configure("Diff.TButton", font=("Segoe UI", 12, "bold"), padding=10)

    def show_frame(self, name):
        frame = self.frames[name]
        frame.on_show()
        frame.tkraise()

    # ---- Data helpers -------------------------------------------------
    def fetch_courses(self):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT course_code, course_title, level FROM courses ORDER BY level, course_code"
        )
        rows = cur.fetchall()
        conn.close()
        return rows

    def fetch_questions(self, course_code, difficulty):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """SELECT question, option_a, option_b, option_c, option_d, correct_option
               FROM questions WHERE course_code = ? AND difficulty = ?""",
            (course_code, difficulty),
        )
        rows = cur.fetchall()
        conn.close()
        questions = []
        for q, a, b, c, d, correct in rows:
            options, new_correct = shuffle_options([a, b, c, d], correct)
            questions.append({"question": q, "options": options, "correct": new_correct})
        random.shuffle(questions)
        return questions

    def save_attempt(self, course_code, difficulty, score, total):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO quiz_attempts (course_code, difficulty, score, total_questions)
               VALUES (?, ?, ?, ?)""",
            (course_code, difficulty, score, total),
        )
        conn.commit()
        conn.close()

    # ---- Flow control ---------------------------------------------------
    def start_difficulty_selection(self, course_code, course_title):
        self.selected_course_code = course_code
        self.selected_course_title = course_title
        self.show_frame("DifficultyScreen")

    def start_quiz(self, difficulty):
        self.selected_difficulty = difficulty
        self.questions = self.fetch_questions(self.selected_course_code, difficulty)
        if not self.questions:
            messagebox.showerror("No questions", "No questions found for this selection.")
            return
        self.current_index = 0
        self.score = 0
        self.show_frame("QuizScreen")

    def go_home(self):
        self.show_frame("HomeScreen")


class HomeScreen(tk.Frame):
    def __init__(self, parent, app: QuizApp):
        super().__init__(parent, bg="#0f1b2d")
        self.app = app

        tk.Label(
            self, text="Mechatronics Engineering Quiz",
            font=("Segoe UI", 20, "bold"), fg="#ffffff", bg="#0f1b2d"
        ).pack(pady=(24, 4))
        tk.Label(
            self, text="Choose a course to begin",
            font=("Segoe UI", 12), fg="#9fb3c8", bg="#0f1b2d"
        ).pack(pady=(0, 16))

        # Scrollable list of course buttons
        outer = tk.Frame(self, bg="#0f1b2d")
        outer.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        canvas = tk.Canvas(outer, bg="#0f1b2d", highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        self.course_list_frame = tk.Frame(canvas, bg="#0f1b2d")

        self.course_list_frame.bind(
            "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self.course_list_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._mousewheel_canvas = canvas
        canvas.bind_all("<MouseWheel>", self._on_mousewheel)      # Windows/macOS
        canvas.bind_all("<Button-4>", self._on_mousewheel)        # Linux scroll up
        canvas.bind_all("<Button-5>", self._on_mousewheel)        # Linux scroll down

        self._populated = False

    def _on_mousewheel(self, event):
        if event.num == 4:
            self._mousewheel_canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self._mousewheel_canvas.yview_scroll(1, "units")
        else:
            self._mousewheel_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def on_show(self):
        if self._populated:
            return
        try:
            courses = self.app.fetch_courses()
        except FileNotFoundError as e:
            tk.Label(
                self.course_list_frame, text=str(e), fg="#ff6b6b", bg="#0f1b2d",
                font=("Segoe UI", 10), wraplength=600, justify="left"
            ).pack(pady=20, padx=10)
            return

        current_level = None
        for code, title, level in courses:
            if level != current_level:
                current_level = level
                tk.Label(
                    self.course_list_frame, text=f"{level}",
                    font=("Segoe UI", 12, "bold"), fg="#4fd1c5", bg="#0f1b2d"
                ).pack(anchor="w", pady=(12, 2), padx=4)

            btn_text = f"{code}  -  {title}"
            btn = tk.Button(
                self.course_list_frame, text=btn_text, anchor="w",
                font=("Segoe UI", 10), bg="#16263f", fg="#ffffff",
                activebackground="#20395e", activeforeground="#ffffff",
                relief="flat", padx=12, pady=8, width=60,
                command=lambda c=code, t=title: self.app.start_difficulty_selection(c, t),
            )
            btn.pack(fill="x", pady=2, padx=4)

        self._populated = True


class DifficultyScreen(tk.Frame):
    def __init__(self, parent, app: QuizApp):
        super().__init__(parent, bg="#0f1b2d")
        self.app = app

        self.title_label = tk.Label(
            self, text="", font=("Segoe UI", 16, "bold"), fg="#ffffff",
            bg="#0f1b2d", wraplength=640, justify="center"
        )
        self.title_label.pack(pady=(40, 8))

        tk.Label(
            self, text="Select a difficulty level", font=("Segoe UI", 12),
            fg="#9fb3c8", bg="#0f1b2d"
        ).pack(pady=(0, 24))

        btn_frame = tk.Frame(self, bg="#0f1b2d")
        btn_frame.pack(pady=10)

        colors = {"Easy": "#2f9e44", "Medium": "#e8a33d", "Hard": "#e03131"}
        for diff in ("Easy", "Medium", "Hard"):
            tk.Button(
                btn_frame, text=diff, font=("Segoe UI", 13, "bold"),
                bg=colors[diff], fg="white", activebackground=colors[diff],
                relief="flat", width=14, height=2,
                command=lambda d=diff: self.app.start_quiz(d),
            ).pack(side="left", padx=12)

        tk.Button(
            self, text="< Back to courses", font=("Segoe UI", 10),
            bg="#0f1b2d", fg="#9fb3c8", relief="flat",
            command=self.app.go_home,
        ).pack(pady=30)

    def on_show(self):
        self.title_label.config(
            text=f"{self.app.selected_course_code} - {self.app.selected_course_title}"
        )


class QuizScreen(tk.Frame):
    def __init__(self, parent, app: QuizApp):
        super().__init__(parent, bg="#0f1b2d")
        self.app = app

        top = tk.Frame(self, bg="#0f1b2d")
        top.pack(fill="x", padx=24, pady=(20, 4))
        self.progress_label = tk.Label(
            top, text="", font=("Segoe UI", 11), fg="#9fb3c8", bg="#0f1b2d"
        )
        self.progress_label.pack(side="left")
        self.diff_label = tk.Label(
            top, text="", font=("Segoe UI", 11, "bold"), fg="#4fd1c5", bg="#0f1b2d"
        )
        self.diff_label.pack(side="right")

        self.question_label = tk.Label(
            self, text="", font=("Segoe UI", 14), fg="#ffffff", bg="#0f1b2d",
            wraplength=640, justify="left"
        )
        self.question_label.pack(pady=(16, 20), padx=24, anchor="w")

        self.options_frame = tk.Frame(self, bg="#0f1b2d")
        self.options_frame.pack(fill="x", padx=24)

        self.option_buttons = {}
        for letter in ("A", "B", "C", "D"):
            rb = tk.Radiobutton(
                self.options_frame, text="", variable=self.app.selected_answer_var,
                value=letter, font=("Segoe UI", 11), fg="#ffffff", bg="#0f1b2d",
                selectcolor="#16263f", activebackground="#0f1b2d",
                activeforeground="#ffffff", anchor="w", justify="left",
                wraplength=600, padx=8, pady=6,
            )
            rb.pack(fill="x", pady=4)
            self.option_buttons[letter] = rb

        bottom = tk.Frame(self, bg="#0f1b2d")
        bottom.pack(fill="x", padx=24, pady=24, side="bottom")
        self.next_btn = tk.Button(
            bottom, text="Submit Answer", font=("Segoe UI", 11, "bold"),
            bg="#4263eb", fg="white", relief="flat", padx=16, pady=8,
            command=self.submit_answer,
        )
        self.next_btn.pack(side="right")

    def on_show(self):
        self.app.selected_answer_var.set("")
        self.load_question()

    def load_question(self):
        self.app.selected_answer_var.set("")
        q = self.app.questions[self.app.current_index]
        total = len(self.app.questions)
        self.progress_label.config(
            text=f"Question {self.app.current_index + 1} of {total}"
        )
        self.diff_label.config(text=self.app.selected_difficulty)
        self.question_label.config(text=q["question"])
        for letter in ("A", "B", "C", "D"):
            self.option_buttons[letter].config(text=f"{letter}.  {q['options'][letter]}")
        self.next_btn.config(text="Submit Answer", command=self.submit_answer)

    def submit_answer(self):
        answer = self.app.selected_answer_var.get()
        if not answer:
            messagebox.showwarning("No answer selected", "Please select an answer before continuing.")
            return

        q = self.app.questions[self.app.current_index]
        correct = q["correct"]
        if answer == correct:
            self.score_feedback = True
            self.app.score += 1
        else:
            self.score_feedback = False

        # Show correctness briefly by disabling and recoloring, then require "Next"
        for letter, rb in self.option_buttons.items():
            rb.config(state="disabled")
            if letter == correct:
                rb.config(fg="#51cf66")
            elif letter == answer and answer != correct:
                rb.config(fg="#ff6b6b")

        self.next_btn.config(text="Next Question ->", command=self.next_question)

    def next_question(self):
        for rb in self.option_buttons.values():
            rb.config(state="normal", fg="#ffffff")

        self.app.current_index += 1
        if self.app.current_index >= len(self.app.questions):
            self.app.save_attempt(
                self.app.selected_course_code,
                self.app.selected_difficulty,
                self.app.score,
                len(self.app.questions),
            )
            self.app.show_frame("ResultScreen")
        else:
            self.load_question()


class ResultScreen(tk.Frame):
    def __init__(self, parent, app: QuizApp):
        super().__init__(parent, bg="#0f1b2d")
        self.app = app

        self.heading = tk.Label(
            self, text="", font=("Segoe UI", 20, "bold"), fg="#ffffff", bg="#0f1b2d"
        )
        self.heading.pack(pady=(60, 12))

        self.score_label = tk.Label(
            self, text="", font=("Segoe UI", 32, "bold"), fg="#4fd1c5", bg="#0f1b2d"
        )
        self.score_label.pack(pady=8)

        self.message_label = tk.Label(
            self, text="", font=("Segoe UI", 12), fg="#9fb3c8", bg="#0f1b2d"
        )
        self.message_label.pack(pady=(0, 30))

        btn_frame = tk.Frame(self, bg="#0f1b2d")
        btn_frame.pack()

        tk.Button(
            btn_frame, text="Retry this difficulty", font=("Segoe UI", 11, "bold"),
            bg="#4263eb", fg="white", relief="flat", padx=14, pady=8,
            command=self.retry,
        ).pack(side="left", padx=8)

        tk.Button(
            btn_frame, text="Choose another course", font=("Segoe UI", 11),
            bg="#16263f", fg="white", relief="flat", padx=14, pady=8,
            command=self.app.go_home,
        ).pack(side="left", padx=8)

    def on_show(self):
        total = len(self.app.questions)
        score = self.app.score
        pct = (score / total * 100) if total else 0

        self.heading.config(
            text=f"{self.app.selected_course_code} - {self.app.selected_difficulty}"
        )
        self.score_label.config(text=f"{score} / {total}  ({pct:.0f}%)")

        if pct == 100:
            msg = "Perfect score! Excellent work."
        elif pct >= 70:
            msg = "Solid performance - keep it up."
        elif pct >= 40:
            msg = "Decent attempt - a bit more revision will help."
        else:
            msg = "Worth reviewing this topic again before your exam."
        self.message_label.config(text=msg)

    def retry(self):
        self.app.start_quiz(self.app.selected_difficulty)


if __name__ == "__main__":
    app = QuizApp()
    app.mainloop()
