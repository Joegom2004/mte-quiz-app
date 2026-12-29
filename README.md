# MTE Quiz App

A desktop quiz app for revising Mechatronics Engineering courses, built with Python, Tkinter and SQLite. It holds 555 multiple-choice questions across 26 courses from 200 to 500 level, each split into Easy, Medium and Hard.

There are two versions, and both use the same question bank.

| | Practice mode | Exam mode |
| --- | --- | --- |
| Feedback | Shows the right answer after each question | Shows the score at the end |
| Time limit | None | 15 seconds per question |
| Student details | Not asked | Name and matriculation number |
| Saved result | Course, difficulty and score | Score, percentage, pass or fail, and time taken |

## Run it

You need Python 3 with Tkinter. There is nothing else to install.

**Practice mode:** build the database once, then start the app.

```bash
python practice_mode/build_db.py
python practice_mode/quiz_app.py
```

**Exam mode:** the database is created on first run.

```bash
python exam_mode/main.py
```

Results stay in a database file on your own computer. The `.gitignore` keeps those files out of the repository, because exam mode stores student names.

## Code

| File | Purpose |
| --- | --- |
| `practice_mode/questions_data.py` | Course list and question bank |
| `practice_mode/build_db.py` | Builds the practice database |
| `practice_mode/quiz_app.py` | Practice mode screens |
| `exam_mode/database.py` | All SQL for exam mode |
| `exam_mode/quiz_logic.py` | Scoring and timing, with no interface code |
| `exam_mode/gui.py` | Exam mode screens |
| `exam_mode/main.py` | Starts exam mode |

To add questions, edit `questions_data.py`. Run `build_db.py` again for practice mode; exam mode reloads the questions each time it starts.

## Known limits

- The correct answer is B in 395 of the 555 questions, and the options are not shuffled yet.
- The questions have not been reviewed by a lecturer.
