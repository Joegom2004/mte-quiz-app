"""
database.py
------------
This is the ONLY file that talks directly to SQLite.

WHY: Keeping all database code in one place means that if you ever change
HOW data is stored (e.g. switch to a different database, or change a table
structure), you only edit this one file. The GUI and quiz logic never
write raw SQL themselves - they just call functions like get_courses().
This is called the "single responsibility principle."
"""

import os
import random
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

# The database file will be created in the same folder as this script.
DB_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quiz_app.db")

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from practice_mode.questions_data import COURSES, QUESTIONS

# Percentage needed to pass a quiz.
PASS_MARK_PERCENT = 50


def get_connection():
    """
    Opens a connection to the database file.

    WHY a function for this: every other function needs a connection,
    so instead of repeating the same line everywhere, we write it once.
    """
    return sqlite3.connect(DB_NAME)


def init_db():
    """
    Creates the tables if they don't exist yet, and populates them with the
    MTE course bank from the companion quiz project.
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            difficulty TEXT NOT NULL,          -- 'Easy', 'Medium', or 'Hard'
            question_text TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL,      -- 'A', 'B', 'C', or 'D'
            FOREIGN KEY (course_id) REFERENCES courses(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            matric_no TEXT NOT NULL,
            course_name TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            percentage REAL NOT NULL,
            status TEXT NOT NULL,              -- 'Pass' or 'Fail'
            time_taken_seconds INTEGER NOT NULL,
            date_taken TEXT NOT NULL
        )
    """)

    conn.commit()

    cursor.execute("DELETE FROM questions")
    cursor.execute("DELETE FROM courses")
    _seed_sample_data(cursor)
    conn.commit()

    conn.close()


def _seed_sample_data(cursor):
    """Populate the database with the MTE course list and question bank."""
    for course_code, course_title, _level in COURSES:
        course_name = f"{course_code} - {course_title}"
        cursor.execute("INSERT INTO courses (name) VALUES (?)", (course_name,))

    cursor.execute("SELECT id, name FROM courses")
    course_ids = {}
    for course_id, name in cursor.fetchall():
        course_code = name.split(" - ", 1)[0]
        course_ids[course_code] = course_id

    for course_code, _course_title, _level in COURSES:
        for difficulty in ("Easy", "Medium", "Hard"):
            for question_data in QUESTIONS[course_code][difficulty]:
                q, a, b, c, d, correct = question_data
                cursor.execute("""
                    INSERT INTO questions
                    (course_id, difficulty, question_text, option_a, option_b, option_c, option_d, correct_option)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (course_ids[course_code], difficulty, q, a, b, c, d, correct))


def get_courses():
    """Returns a list of (id, name) tuples for every course."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM courses ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_questions(course_id, difficulty):
    """
    Returns all questions for a given course + difficulty.
    Each question comes back as a dictionary, which is easier to work
    with in the GUI code than a raw tuple (question[3] is confusing;
    question["question_text"] is clear).
    """
    conn = get_connection()
    conn.row_factory = sqlite3.Row  # lets us access columns by name
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM questions WHERE course_id = ? AND difficulty = ?
    """, (course_id, difficulty))
    rows = cursor.fetchall()
    conn.close()
    return [_shuffle_options(dict(row)) for row in rows]


def _shuffle_options(question):
    """
    Mixes up the four options of one question and updates correct_option
    to match. The stored question is not changed.

    WHY: most correct answers in the question bank are stored as B, so
    without this a student could score well by always picking B.
    """
    letters = "ABCD"
    texts = [question[f"option_{letter.lower()}"] for letter in letters]
    order = [0, 1, 2, 3]
    random.shuffle(order)
    for letter, i in zip(letters, order):
        question[f"option_{letter.lower()}"] = texts[i]
    question["correct_option"] = letters[order.index(letters.index(question["correct_option"]))]
    return question


def save_attempt(student_name, matric_no, course_name, difficulty,
                  score, total_questions, time_taken_seconds):
    """
    Saves a completed quiz attempt to the database.

    WHY calculate percentage/status HERE instead of passing them in:
    it guarantees they're always calculated the same, consistent way,
    no matter which screen in the GUI calls this function.
    """
    percentage = round((score / total_questions) * 100, 2) if total_questions > 0 else 0
    status = "Pass" if percentage >= PASS_MARK_PERCENT else "Fail"
    date_taken = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO attempts
        (student_name, matric_no, course_name, difficulty, score,
         total_questions, percentage, status, time_taken_seconds, date_taken)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (student_name, matric_no, course_name, difficulty, score,
          total_questions, percentage, status, time_taken_seconds, date_taken))
    conn.commit()
    conn.close()

    return {"percentage": percentage, "status": status, "date_taken": date_taken}


def get_all_attempts():
    """
    Returns every quiz attempt ever recorded, most recent first.
    Useful if you want to add an 'admin/records view' screen later.
    """
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM attempts ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]
