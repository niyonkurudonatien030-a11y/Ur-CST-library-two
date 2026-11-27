# UR-CST Library Portal (desktop GUI)

Run:  `pip install -r requirements.txt`  then  `python library_gui.py`
(tkinter comes with Python; on Linux install `python3-tk`.)

Logins: student = registration number (222001001 / 222001002 / 222001003),
librarian = PIN 2026, guest = no login.

Tests: `python test_library.py` runs 29 automated test cases (all pass).

## Rules built in
* A book is kept at most **14 days**; then **RWF 500 per late day**.
* A reminder SMS (simulated, stored in the message log) is sent on **each of
  the 3 days before the due date** (3, 2, 1 days left), then a late warning
  every day. Runs at program start, every hour, and after "Next day (demo)".
* A lost book: cost (+ late fine) is added to the student's debts and a report
  is sent to the librarians. Max 3 books per student.
* Students see: all books with status (Available / Borrowed / Lost), the books
  they hold, books they lost, what they must pay (itemised), their messages.

## Files
| File | Job |
|---|---|
| library_gui.py | Window, tabs, buttons (tkinter) - **run this** |
| library_logic.py | All rules: borrow, return, fines, reminders, validation |
| test_library.py | 29 automated test cases of the rules |
| library_analysis.py | NumPy statistics + Matplotlib charts (`python library_analysis.py` saves a PNG) |
| books_data.py, students_data.py, librarians_data.py | Data modules |

## Demo of the 3-day reminders
Sign in as librarian, tab "Books"... or as a student borrow a book (due in 14
days). Sign in as librarian and press **Next day (demo)** 11, 12 and 13 times:
messages for 3, 2 and 1 day(s) left appear in the Messages tab.

## Unit 5 topics used
functions & docstrings, modules (`import`), `global`, lambda (sorting),
classes (every tab), `datetime`/`timedelta`, `re` (reg. no., phone, e-mail,
year checks), NumPy arrays, Matplotlib.
