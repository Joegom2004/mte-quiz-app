"""
main.py
-------
This is the file you actually RUN. It does only two things:
  1. Makes sure the database exists and has tables (init_db).
  2. Launches the GUI.

WHY it's this short: main.py should just be a "start button" that wires
the other modules together. If someone opens this file first to
understand your project, they should immediately see the big picture
without getting lost in details - the details live in the other files.
"""

from database import init_db
from gui import QuizApp


def main():
    init_db()
    app = QuizApp()
    app.mainloop()


if __name__ == "__main__":
    main()
