"""Student Grade Manager - Week 1, Day 2.

Stores student marks, works out each student's grade and prints a neat
results table with the class average, highest and lowest mark.

Run:  python grade_manager.py
"""

# Storage: a list of dicts, one per student, in the order they were added.
# A dict keyed by name was rejected on purpose: two students called "Priya"
# would overwrite each other. A list keeps both, and the row number in the
# table tells them apart.
students = []

MIN_MARK = 0
MAX_MARK = 100
MAX_NAME_LENGTH = 30


def get_grade(mark):
    """Return the grade letter for a mark. Boundaries are inclusive."""
    if mark >= 90:
        return "A"
    if mark >= 80:
        return "B"
    if mark >= 70:
        return "C"
    if mark >= 60:
        return "D"
    return "E"


def format_mark(mark):
    """Show 92 as '92' and 88.5 as '88.5'."""
    return f"{mark:g}"


def ask(prompt):
    """input() that treats Ctrl+D / Ctrl+C as a request to quit."""
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")
        raise SystemExit(0)


def read_name():
    """Ask for a name until a usable one is given. Returns None to cancel."""
    while True:
        name = ask("Student name (blank to cancel): ")
        if not name:
            return None
        if len(name) > MAX_NAME_LENGTH:
            print(f"  Name is too long (max {MAX_NAME_LENGTH} characters).")
            continue
        if not any(ch.isalpha() for ch in name):
            print("  A name needs at least one letter.")
            continue
        return " ".join(name.split()).title()


def read_mark(name):
    """Ask for a mark until a number from 0 to 100 is given. None cancels."""
    while True:
        raw = ask(f"Mark for {name} ({MIN_MARK}-{MAX_MARK}, blank to cancel): ")
        if not raw:
            return None
        try:
            mark = float(raw)
        except ValueError:
            print(f"  '{raw}' is not a number. Please enter a mark like 75.")
            continue
        if mark != mark or mark in (float("inf"), float("-inf")):  # nan / inf
            print("  Please enter a real number.")
            continue
        if not MIN_MARK <= mark <= MAX_MARK:
            print(f"  {format_mark(mark)} is out of range. "
                  f"Marks must be between {MIN_MARK} and {MAX_MARK}.")
            continue
        return int(mark) if mark.is_integer() else round(mark, 2)


def add_student():
    """Ask for a name and mark, validate both, and store the student."""
    name = read_name()
    if name is None:
        print("  Cancelled.")
        return

    same_name = [s for s in students if s["name"].lower() == name.lower()]
    if same_name:
        answer = ask(f"  There is already a student called {name}. "
                     "Add another one with the same name? (y/n): ").lower()
        if answer not in ("y", "yes"):
            print("  Not added.")
            return

    mark = read_mark(name)
    if mark is None:
        print("  Cancelled.")
        return

    student = {"name": name, "mark": mark, "grade": get_grade(mark)}
    students.append(student)
    print(f"  Added {name}: {format_mark(mark)} ({student['grade']}).")


def show_results():
    """Print an aligned table plus the class average, highest and lowest."""
    if not students:
        print("  No students yet. Choose 1 to add one first.")
        return

    name_width = max(len("Name"), *(len(s["name"]) for s in students))
    print()
    print(f"{'#':>3}  {'Name':<{name_width}}  {'Mark':>6}  {'Grade':^5}")
    print("-" * (3 + 2 + name_width + 2 + 6 + 2 + 5))
    for number, s in enumerate(students, start=1):
        print(f"{number:>3}  {s['name']:<{name_width}}  "
              f"{format_mark(s['mark']):>6}  {s['grade']:^5}")

    marks = [s["mark"] for s in students]
    average = sum(marks) / len(marks)
    print()
    print(f"Average: {average:.1f}    "
          f"Highest: {format_mark(max(marks))}    "
          f"Lowest: {format_mark(min(marks))}")
    print()


def main():
    actions = {"1": add_student, "2": show_results}
    print("=== Student Grade Manager ===")
    while True:
        print("\n1. Add student\n2. Show results\n3. Quit")
        choice = ask("Choose 1, 2 or 3: ").lower()
        if choice in ("3", "q", "quit", "exit"):
            print("Goodbye!")
            break
        action = actions.get(choice)
        if action is None:
            if choice:
                print(f"  '{choice}' is not an option. Please type 1, 2 or 3.")
            else:
                print("  Nothing entered. Please type 1, 2 or 3.")
            continue
        action()


if __name__ == "__main__":
    main()
