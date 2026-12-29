# -*- coding: utf-8 -*-
"""
Builds (or rebuilds) mte_quiz.db from questions_data.py.

Run this any time you edit questions_data.py to regenerate the database
the quiz app reads from:

    python3 build_db.py
"""
import sqlite3
import os
from questions_data import COURSES, QUESTIONS

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mte_quiz.db")


def build_database(db_path=DB_PATH):
    # Start fresh every time this is run, so edits to questions_data.py
    # are always reflected in the .db file.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE courses (
            course_code TEXT PRIMARY KEY,
            course_title TEXT NOT NULL,
            level TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code TEXT NOT NULL,
            difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Medium', 'Hard')),
            question TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL CHECK(correct_option IN ('A', 'B', 'C', 'D')),
            FOREIGN KEY (course_code) REFERENCES courses(course_code)
        )
    """)

    cur.execute("""
        CREATE TABLE quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            taken_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    for code, title, level in COURSES:
        cur.execute(
            "INSERT INTO courses (course_code, course_title, level) VALUES (?, ?, ?)",
            (code, title, level),
        )

    total_inserted = 0
    for code in QUESTIONS:
        for difficulty, qlist in QUESTIONS[code].items():
            for q in qlist:
                question, a, b, c, d, correct = q
                cur.execute(
                    """INSERT INTO questions
                       (course_code, difficulty, question, option_a, option_b, option_c, option_d, correct_option)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (code, difficulty, question, a, b, c, d, correct),
                )
                total_inserted += 1

    conn.commit()
    conn.close()
    print(f"Built {db_path}")
    print(f"  Courses inserted:  {len(COURSES)}")
    print(f"  Questions inserted: {total_inserted}")


if __name__ == "__main__":
    build_database()
