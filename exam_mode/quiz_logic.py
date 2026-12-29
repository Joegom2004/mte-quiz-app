"""
quiz_logic.py
-------------
This file has NO Tkinter code and NO SQL in it. It only knows about
"a quiz session" as a concept: which question we're on, what the user
answered, and how to work out the final score.
"""

import time


class QuizSession:
    """
    Represents ONE quiz attempt from start to finish, for one student.

    WHY a class instead of separate variables floating around the GUI:
    a class bundles related data (questions, score, current index)
    together with the actions that use them (submit_answer, etc.),
    so it's much harder to accidentally mix up data from two different
    quizzes or lose track of where you are.
    """

    def __init__(self, student_name, matric_no, course_id, course_name,
                 difficulty, questions):
        self.student_name = student_name
        self.matric_no = matric_no
        self.course_id = course_id
        self.course_name = course_name
        self.difficulty = difficulty
        self.questions = questions          # list of dicts, from database.get_questions()
        self.current_index = 0
        self.score = 0
        self.answers_given = []             # keeps a record of what the user picked, for review
        self.start_time = None
        self.end_time = None

    def start(self):
        """Marks the quiz as started and begins the stopwatch."""
        self.start_time = time.time()

    def total_questions(self):
        return len(self.questions)

    def current_question(self):
        """
        Returns the question dict the student should currently see,
        or None if the quiz is already finished.
        """
        if self.current_index < len(self.questions):
            return self.questions[self.current_index]
        return None

    def is_finished(self):
        return self.current_index >= len(self.questions)

    def progress_text(self):
        """e.g. 'Question 3 of 10' - handy for a progress label in the GUI."""
        return f"Question {self.current_index + 1} of {self.total_questions()}"

    def submit_answer(self, selected_option):
        """
        Records the student's chosen option ('A', 'B', 'C', or 'D') for
        the CURRENT question, checks if it's correct, and moves to the
        next question.

        WHY return a boolean: the GUI can use this to briefly show
        "Correct!" or "Wrong" feedback if you want that feature later,
        without this function needing to know anything about labels or colors.
        """
        question = self.current_question()
        if question is None:
            return False

        is_correct = (selected_option == question["correct_option"])
        if is_correct:
            self.score += 1

        self.answers_given.append({
            "question_text": question["question_text"],
            "selected_option": selected_option,
            "correct_option": question["correct_option"],
            "is_correct": is_correct,
        })

        self.current_index += 1
        return is_correct

    def finish(self):
        """Stops the stopwatch. Call this once, when the quiz ends."""
        self.end_time = time.time()

    def time_taken_seconds(self):
        """
        Returns whole seconds elapsed. If finish() hasn't been called yet,
        it measures up to right now instead (useful for a live timer).
        """
        if self.start_time is None:
            return 0
        end = self.end_time if self.end_time else time.time()
        return int(end - self.start_time)

    def get_percentage(self):
        if self.total_questions() == 0:
            return 0
        return round((self.score / self.total_questions()) * 100, 2)