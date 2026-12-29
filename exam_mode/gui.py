"""
gui.py
------
All Tkinter (window/button/label) code lives here. This file talks to
database.py to get data, and to quiz_logic.py to run the quiz - but it
never writes SQL itself and never calculates scores itself. That's on
purpose: if you later want a nicer-looking GUI (e.g. using a different
library), you'd only need to rewrite THIS file.

HOW THE "SCREENS" WORK (important for a beginner):
Tkinter doesn't have built-in pages like a website does. The trick used
here is simple: we have ONE window, and one "container" area inside it.
Every time we move to a new screen, we destroy whatever widgets are
currently in the container and draw new ones. This is easier to follow
than trying to hide/show multiple pre-built frames.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import database
import quiz_logic

QUESTION_TIME_LIMIT = 15  # seconds allowed per question for the countdown timer


class QuizApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Quiz Application")
        self.geometry("600x450")
        self.resizable(False, False)

        # This single frame is where every screen gets drawn.
        self.container = tk.Frame(self)
        self.container.pack(fill="both", expand=True, padx=20, pady=20)

        # State that needs to survive between screens.
        self.student_name = None
        self.matric_no = None
        self.session = None          # will hold a quiz_logic.QuizSession
        self.selected_option = tk.StringVar(value="")
        self.time_left = 0           # Countdown timer for each question
        self.timer_job = None        # lets us cancel the countdown with after_cancel

        self.show_welcome_screen()

    # ---------- helper ----------
    def clear_container(self):
        """Removes every widget currently on screen before drawing a new screen."""
        for widget in self.container.winfo_children():
            widget.destroy()

    # ---------- SCREEN 1: Welcome / student details ----------
    def show_welcome_screen(self):
        self.clear_container()
        self.cancel_timer()

        tk.Label(self.container, text="Welcome to the Quiz App",
                 font=("Arial", 18, "bold")).pack(pady=(10, 30))

        tk.Label(self.container, text="Full Name:", font=("Arial", 12)).pack(anchor="w")
        name_entry = tk.Entry(self.container, font=("Arial", 12))
        name_entry.pack(fill="x", pady=(0, 15))

        tk.Label(self.container, text="Matriculation Number:", font=("Arial", 12)).pack(anchor="w")
        matric_entry = tk.Entry(self.container, font=("Arial", 12))
        matric_entry.pack(fill="x", pady=(0, 25))

        def on_continue():
            name = name_entry.get().strip()
            matric = matric_entry.get().strip()
            # WHY validate here: it's much better to catch an empty name
            # now than to crash later when saving results to the database.
            if not name or not matric:
                messagebox.showwarning("Missing Information",
                                        "Please enter both your name and matriculation number.")
                return
            self.student_name = name
            self.matric_no = matric
            self.show_selection_screen()

        tk.Button(self.container, text="Continue", font=("Arial", 12),
                  command=on_continue, bg="#4CAF50", fg="white").pack(fill="x", ipady=6)

    # ---------- SCREEN 2: Course + difficulty selection ----------
    def show_selection_screen(self):
        self.clear_container()

        tk.Label(self.container, text=f"Hi {self.student_name}, choose your quiz",
                 font=("Arial", 16, "bold")).pack(pady=(10, 30))

        courses = database.get_courses()
        if not courses:
            messagebox.showerror("No Courses", "No courses found in the database.")
            return
        course_names = [name for (_id, name) in courses]
        course_lookup = {name: cid for (cid, name) in courses}

        tk.Label(self.container, text="Course:", font=("Arial", 12)).pack(anchor="w")
        course_var = tk.StringVar(value=course_names[0])
        course_menu = ttk.Combobox(self.container, textvariable=course_var,
                                    values=course_names, state="readonly", font=("Arial", 12))
        course_menu.pack(fill="x", pady=(0, 20))

        tk.Label(self.container, text="Difficulty:", font=("Arial", 12)).pack(anchor="w")
        difficulty_var = tk.StringVar(value="Easy")
        difficulty_menu = ttk.Combobox(self.container, textvariable=difficulty_var,
                                        values=["Easy", "Medium", "Hard"],
                                        state="readonly", font=("Arial", 12))
        difficulty_menu.pack(fill="x", pady=(0, 30))

        def on_start():
            course_name = course_var.get()
            course_id = course_lookup[course_name]
            difficulty = difficulty_var.get()

            questions = database.get_questions(course_id, difficulty)
            if not questions:
                messagebox.showwarning(
                    "No Questions",
                    f"No {difficulty} questions found for {course_name}.\nPlease pick a different combination."
                )
                return

            self.session = quiz_logic.QuizSession(
                student_name=self.student_name,
                matric_no=self.matric_no,
                course_id=course_id,
                course_name=course_name,
                difficulty=difficulty,
                questions=questions,
            )
            self.session.start()
            self.show_quiz_screen()

        tk.Button(self.container, text="Start Quiz", font=("Arial", 12),
                  command=on_start, bg="#2196F3", fg="white").pack(fill="x", ipady=6)

    # ---------- SCREEN 3: The quiz itself, one question at a time ----------
    def show_quiz_screen(self):
        self.clear_container()
        self.cancel_timer()

        question = self.session.current_question()
        if question is None:
            self.finish_quiz()
            return

        # Top row: progress + timer
        top_row = tk.Frame(self.container)
        top_row.pack(fill="x", pady=(0, 10))
        tk.Label(top_row, text=self.session.progress_text(),
                 font=("Arial", 10)).pack(side="left")
        self.timer_label = tk.Label(top_row, text="", font=("Arial", 10, "bold"), fg="red")
        self.timer_label.pack(side="right")

        # Question text
        tk.Label(self.container, text=question["question_text"], font=("Arial", 14, "bold"),
                 wraplength=540, justify="left").pack(pady=(10, 20), anchor="w")

        # Multiple choice options as radio buttons
        self.selected_option.set("")  # reset selection for the new question
        options = [
            ("A", question["option_a"]),
            ("B", question["option_b"]),
            ("C", question["option_c"]),
            ("D", question["option_d"]),
        ]
        for letter, text in options:
            tk.Radiobutton(
                self.container, text=f"{letter}. {text}", variable=self.selected_option,
                value=letter, font=("Arial", 12), anchor="w", justify="left", wraplength=540
            ).pack(fill="x", pady=4)

        def on_next():
            choice = self.selected_option.get()
            if not choice:
                self.cancel_timer()
                self.session.submit_answer("")
                self.show_quiz_screen()
                return
            self.cancel_timer()
            self.session.submit_answer(choice)
            self.show_quiz_screen()  # redraw with the next question (or finish)

        def on_time_up():
            self.cancel_timer()
            self.session.submit_answer("")
            self.show_quiz_screen()

        tk.Button(self.container, text="Next", font=("Arial", 12),
                  command=on_next, bg="#2196F3", fg="white").pack(side="bottom", fill="x", ipady=6, pady=(20, 0))

        # Start the countdown for this question.
        self.time_left = QUESTION_TIME_LIMIT
        self.tick_timer(on_time_up)

    def tick_timer(self, on_next_callback):
        """
        Counts down once per second using Tkinter's built-in `after()`.

        WHY `after()` instead of a real loop with time.sleep(): Tkinter is
        single-threaded. A `while` loop with sleep() would freeze the whole
        window. `after()` schedules a function to run later WITHOUT blocking,
        which is the standard, correct way to build timers in Tkinter.
        """
        self.timer_label.config(text=f"Time left: {self.time_left}s")
        if self.time_left <= 0:
            on_next_callback()
            return
        self.time_left -= 1
        self.timer_job = self.after(1000, lambda: self.tick_timer(on_next_callback))

    def cancel_timer(self):
        """Stops any running countdown. Must be called before leaving the quiz screen,
        otherwise an old timer could keep firing in the background."""
        if self.timer_job is not None:
            self.after_cancel(self.timer_job)
            self.timer_job = None

    # ---------- Finishing up ----------
    def finish_quiz(self):
        self.cancel_timer()
        self.session.finish()
        result = database.save_attempt(
            student_name=self.session.student_name,
            matric_no=self.session.matric_no,
            course_name=self.session.course_name,
            difficulty=self.session.difficulty,
            score=self.session.score,
            total_questions=self.session.total_questions(),
            time_taken_seconds=self.session.time_taken_seconds(),
        )
        self.show_result_screen(result)

    # ---------- SCREEN 4: Results ----------
    def show_result_screen(self, result):
        self.clear_container()

        percentage = result["percentage"]
        status_color = "#4CAF50" if percentage >= 50 else "#F44336"
        if percentage == 100:
            message = "Perfect score! Excellent work."
        elif percentage >= 70:
            message = "Solid performance - keep it up."
        elif percentage >= 40:
            message = "Decent attempt - a bit more revision will help."
        else:
            message = "Worth reviewing this topic again before your exam."

        tk.Label(self.container, text="Quiz Completed!", font=("Arial", 18, "bold")).pack(pady=(10, 20))

        tk.Label(self.container, text=f"{self.session.course_name} ({self.session.difficulty})",
                 font=("Arial", 12)).pack(pady=(0, 20))

        stats = [
            ("Score", f"{self.session.score} / {self.session.total_questions()}"),
            ("Percentage", f"{percentage}%"),
            ("Time Taken", f"{self.session.time_taken_seconds()} seconds"),
        ]
        for label, value in stats:
            row = tk.Frame(self.container)
            row.pack(fill="x", pady=5)
            tk.Label(row, text=label, font=("Arial", 12)).pack(side="left")
            tk.Label(row, text=value, font=("Arial", 12, "bold")).pack(side="right")

        tk.Label(self.container, text=result["status"].upper(),
                 font=("Arial", 20, "bold"), fg=status_color).pack(pady=15)
        tk.Label(self.container, text=message, font=("Arial", 12, "italic"), fg="#4CAF50",
                 wraplength=540, justify="center").pack(pady=(0, 20))

        button_row = tk.Frame(self.container)
        button_row.pack(fill="x", side="bottom")

        tk.Button(button_row, text="Take Another Quiz", font=("Arial", 12),
                  command=self.show_selection_screen, bg="#2196F3", fg="white"
                  ).pack(side="left", expand=True, fill="x", ipady=6, padx=(0, 5))

        tk.Button(button_row, text="Exit", font=("Arial", 12),
                  command=self.destroy, bg="#9E9E9E", fg="white"
                  ).pack(side="left", expand=True, fill="x", ipady=6, padx=(5, 0))
