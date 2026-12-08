# Week 1 · Day 2: Student Grade Manager

A terminal program in plain Python (no installs) that stores student marks,
works out each grade and prints an aligned results table with the class
average, highest and lowest mark.

```bash
python grade_manager.py
```

## Grading scale

| Mark | Grade |
|---|---|
| 90–100 | A |
| 80–89 | B |
| 70–79 | C |
| 60–69 | D |
| below 60 | E |

## Design choices

- **Storage:** a list of dicts (`name`, `mark`, `grade`). A dict keyed by name
  would silently overwrite a second "Priya", so a list keeps both; the program
  warns about the duplicate, asks to confirm, and the `#` column tells them apart.
- **Invalid input:** marks above 100 or below 0, words like `abc`, `nan`/`inf`
  and empty input are rejected with a message and the question is asked again.
  Blank input cancels adding a student. Asking for results before anyone is added
  prints a friendly note. Unknown menu choices are re-prompted, and Ctrl+C / Ctrl+D
  exit cleanly instead of showing a traceback.

## Sample run

```
  #  Name       Mark  Grade
---------------------------
  1  Priya        92    A
  2  Arun         78    C
  3  Divya        59    E

Average: 76.3    Highest: 92    Lowest: 59
```
