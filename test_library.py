# test_library.py
"""Automated test cases of the UR-CST Library Portal rules (no window needed).

Run:  python test_library.py
Every test starts from fresh sample data and prints PASS or FAIL.
"""
import importlib
from datetime import timedelta

import books_data as bd
import students_data as sd
import librarians_data as ld
import library_logic as lg
import library_analysis as an

RESULTS = []   # (number, test name, expected, actual, passed)


def fresh():
    """Reload the data modules so every test starts from the sample data."""
    for module in (bd, sd, ld):
        importlib.reload(module)
    lg._day_offset = 0


def check(name, expected, actual):
    """Compare expected and actual results and remember the outcome."""
    RESULTS.append((len(RESULTS) + 1, name, str(expected), str(actual),
                    expected == actual))


def borrowed_by(reg_no, code):
    """Return the loan of this student for this book code (or None)."""
    for loan in lg.student_loans(reg_no):
        if loan["book"]["code"] == code:
            return loan
    return None


# ------------------------------------------------------------------ tests
def run_all():
    # 1-2 registration and PIN checks (regular expressions)
    fresh()
    check("Reg. No with letters is refused", False,
          bool(lg.REG_NO_PATTERN.match("22200A001")))
    check("Reg. No not in the school list", False, "222009999" in sd.students)
    check("Valid Reg. No is accepted", True,
          bool(lg.REG_NO_PATTERN.match("222001001")) and "222001001" in sd.students)

    # 4 due date = lending date + 14 days
    fresh()
    ok, _ = lg.borrow_book("222001001", "MTH-101")
    loan = borrowed_by("222001001", "MTH-101")
    check("Due date is exactly 14 days after lending", 14,
          (loan["due_date"] - loan["borrow_date"]).days)

    # 5 book moves from available to borrowed
    check("Borrowed book leaves the available list", None,
          lg.find_book("MTH-101", bd.available_books))

    # 6 limit of three books
    lg.borrow_book("222001001", "MTH-102")
    ok, text = lg.borrow_book("222001001", "PHY-101")   # holds ENG-104 + 2 = 3
    check("Fourth book is refused", False, ok)

    # 7 hidden books are not visible to students
    fresh()
    book = lg.find_book("FIC-101", bd.available_books)
    book["hidden"] = True
    check("Hidden book is not shown to students", 0,
          len(lg.catalogue_rows(False, "All", "last bus")))
    check("Hidden book is shown to the librarian", 1,
          len(lg.catalogue_rows(True, "All", "last bus")))

    # 9 search and sort
    fresh()
    check("Search 'iot' finds the IoT book", ["ENG-101"],
          [r["book"]["code"] for r in lg.catalogue_rows(keyword="iot")])
    years = [r["book"]["year"] for r in lg.catalogue_rows(sort_by="Newest first")]
    check("Sort 'Newest first' orders years downwards", True,
          years == sorted(years, reverse=True))
    titles = [r["book"]["title"].lower()
              for r in lg.catalogue_rows(sort_by="Title A-Z")]
    check("Sort 'Title A-Z' orders titles upwards", True, titles == sorted(titles))
    check("Status filter 'Lost' shows only lost books", ["ART-102"],
          [r["book"]["code"] for r in lg.catalogue_rows(status="Lost")])

    # 13-17 reminders on each of the three days before the due date
    fresh()
    lg.borrow_book("222001003", "MTH-101")
    loan = borrowed_by("222001003", "MTH-101")
    days_with_message = []
    for day in range(0, 17):
        lg.advance_days(0 if day == 0 else 1)
        before = len([m for m in sd.messages if "Engineering Mathematics" in m["text"]])
        lg.send_reminders()
        after = len([m for m in sd.messages if "Engineering Mathematics" in m["text"]])
        if after > before:
            days_with_message.append(lg.days_left(loan))
    check("Reminders are sent when 3, 2 and 1 day(s) are left, then late warnings",
          [3, 2, 1, -1, -2], days_with_message[:5])
    check("No reminder is sent earlier than 3 days before the due date", True,
          all(d <= 3 for d in days_with_message))
    n_before = len(sd.messages)
    lg.send_reminders()
    check("Running the job twice the same day sends no duplicates", n_before,
          len(sd.messages))

    # 18 fine = late days x 500
    fresh()
    loan = bd.borrowed_books[1]            # MTH-103, 3 days late
    check("3 late days = RWF 1,500", 1500, lg.fine_for(loan))
    fine = lg.return_book(loan)
    check("Returned late book adds the fine to the debts", 1500,
          sd.debts["222001002"])
    check("Returned book is available again", True,
          lg.find_book("MTH-103", bd.available_books) is not None)

    # 21 book not late -> no fine
    fresh()
    check("Book that is not late has no fine", 0, lg.fine_for(bd.borrowed_books[0]))

    # 22-24 lost book
    fresh()
    loan = bd.borrowed_books[0]            # ENG-104, cost 26,000, not late
    lg.report_lost(loan)
    check("Lost book cost goes to the student's debts", 26000, sd.debts["222001001"])
    check("Librarians receive a lost-book notification", True,
          any("Python Programming for Engineers" in n["text"] for n in ld.notifications))
    check("Lost book appears with status Lost", True,
          any(r["book"]["code"] == "ENG-104" for r in lg.catalogue_rows(status="Lost")))

    # 25-26 payment
    fresh()
    lg.pay_debts("222001003")
    check("Recording a payment clears the recorded debt", 0, lg.total_owed("222001003"))

    # 27 donation
    fresh()
    book, error = lg.validate_book_fields(dict(
        title="Test Donation", author="A. Donor", publisher="P", year="2020",
        edition="1", isbn="978-0", cost="5000", affiliation="Math"))
    bd.donated_books.append(book)
    lg.approve_donation(book)
    check("Approved donation joins the available books", True,
          lg.find_book(book["code"], bd.available_books) is not None)
    check("Donation with a letter in the year is refused", None,
          lg.validate_book_fields(dict(
              title="T", author="A", publisher="P", year="20x0", edition="1",
              isbn="1", cost="1", affiliation="Math"))[0])

    # 29-31 data checks with regular expressions
    check("Phone 0788123456 is valid", True, bool(lg.PHONE_PATTERN.match("0788123456")))
    check("Phone 12345 is invalid", False, bool(lg.PHONE_PATTERN.match("12345")))
    ok, _ = lg.register_student("222001010", "Test Student", "t@example.com",
                                "0788123456", "20", "Year 1", "ETE")
    check("Valid student is registered", True, ok and "222001010" in sd.students)

    # 32 NumPy statistics
    fresh()
    stats = dict(an.statistics())
    check("Analysis counts 15 titles (12 + 2 + 1)", 15, stats["Book titles in the library"])


def print_report():
    width = 74
    print("=" * width)
    print("UR-CST LIBRARY PORTAL - TEST REPORT".center(width))
    print("=" * width)
    for number, name, expected, actual, passed in RESULTS:
        mark = "PASS" if passed else "FAIL"
        print(f"{number:>2}. [{mark}] {name}")
        if not passed:
            print(f"      expected: {expected}   actual: {actual}")
    passed = sum(1 for r in RESULTS if r[4])
    print("-" * width)
    print(f"{passed} of {len(RESULTS)} tests passed")
    return passed == len(RESULTS)


if __name__ == "__main__":
    run_all()
    raise SystemExit(0 if print_report() else 1)
