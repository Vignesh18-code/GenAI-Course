"""Student Grade Manager - Week 1, Day 4 (Streamlit).

The Day 2 terminal grade manager, now in the browser.

Run:  streamlit run grade_app.py      (not: python grade_app.py)

Key idea: Streamlit reruns this whole file, top to bottom, every time the user
clicks or types something. A plain `students = []` would be recreated empty on
every rerun, so the list lives in st.session_state, which survives reruns.
"""

import pandas as pd
import streamlit as st

MIN_MARK = 0
MAX_MARK = 100
MAX_NAME_LENGTH = 30
GRADES = ["A", "B", "C", "D", "E"]
GRADE_COLORS = {"A": "#16a34a", "B": "#2563eb", "C": "#7c3aed", "D": "#d97706", "E": "#dc2626"}


# ---------- Logic from Day 2, unchanged ----------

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


# ---------- Input checks (the interface's version of Day 2's read_name/read_mark) ----------

def clean_name(raw):
    """Return (name, error). Exactly one of them is None."""
    name = " ".join((raw or "").split())
    if not name:
        return None, "Enter a student name."
    if len(name) > MAX_NAME_LENGTH:
        return None, f"Name is too long (max {MAX_NAME_LENGTH} characters)."
    if not any(ch.isalpha() for ch in name):
        return None, "A name needs at least one letter."
    return name.title(), None


def clean_mark(mark):
    """Return (mark, error). number_input already blocks 0-100, this double-checks."""
    if mark is None:
        return None, "Enter a mark."
    if not MIN_MARK <= mark <= MAX_MARK:
        return None, f"Marks must be between {MIN_MARK} and {MAX_MARK}."
    return (int(mark) if float(mark).is_integer() else round(mark, 2)), None



# ---------- Page setup and styling ----------

st.set_page_config(page_title="Student Grade Manager", page_icon="🎓", layout="wide")

st.markdown(
    """
    <style>
      .block-container { padding-top: 2rem; max-width: 1150px; }
      .hero {
        padding: 1.6rem 1.8rem; border-radius: 18px; margin-bottom: 1.2rem;
        background: linear-gradient(120deg, #4f46e5 0%, #7c3aed 55%, #db2777 100%);
        color: #fff;
      }
      .hero h1 { color: #fff; font-size: 2rem; margin: 0 0 .25rem 0; padding: 0; }
      .hero p  { margin: 0; opacity: .9; font-size: 1rem; }
      div[data-testid="stMetric"] { border-radius: 14px; }
      div[data-testid="stMetricValue"] { font-size: 1.9rem; }
      div[data-testid="stForm"] { border-radius: 16px; }
      [data-testid^="stBaseButton-primary"] {
        background: #6d28d9; border-color: #6d28d9; color: #fff;
      }
      [data-testid^="stBaseButton-primary"]:hover { background: #5b21b6; border-color: #5b21b6; color: #fff; }
      .pill {
        display: inline-block; min-width: 26px; text-align: center; padding: 2px 8px;
        border-radius: 999px; margin: 0 8px 6px 0; font-size: .82rem; font-weight: 700; color: #fff;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- State: created once, kept across reruns ----------

if "students" not in st.session_state:
    st.session_state.students = []

students = st.session_state.students

# ---------- Header ----------

st.markdown(
    """
    <div class="hero">
      <h1>🎓 Student Grade Manager</h1>
      <p>Add students, see their grades instantly, and track the class at a glance.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# The metric cards sit at the top of the page, but they must show the list *after*
# this run's form submission. So reserve their spot now and fill it in later.
metrics_row = st.container()

left, right = st.columns([1, 1.9], gap="large")

# ---------- Left: the form (runs before anything that displays the list) ----------

with left:
    st.subheader("Add a student")
    with st.form("add", clear_on_submit=True):
        name_raw = st.text_input("Name", placeholder="e.g. Priya", max_chars=MAX_NAME_LENGTH)
        mark_raw = st.number_input(
            "Mark",
            min_value=float(MIN_MARK),  # all numbers must be the same type (float allows 88.5)
            max_value=float(MAX_MARK),
            value=None,
            step=1.0,
            format="%g",
            placeholder="0 – 100",
        )
        submitted = st.form_submit_button("Add student", type="primary", width="stretch")

    if submitted:
        name, name_error = clean_name(name_raw)
        mark, mark_error = clean_mark(mark_raw)
        if name_error or mark_error:
            for error in (name_error, mark_error):
                if error:
                    st.error(error, icon="⚠️")
        else:
            if any(s["name"].lower() == name.lower() for s in students):
                st.info(f"There is already a student called {name}. Both are kept.", icon="ℹ️")
            student = {"name": name, "mark": mark, "grade": get_grade(mark)}
            students.append(student)
            st.success(f"Added {name}: {format_mark(mark)} → grade {student['grade']}", icon="✅")

# ---------- Top: class figures ----------

with metrics_row:
    m1, m2, m3, m4 = st.columns(4)
    if students:
        marks = [s["mark"] for s in students]
        top = max(students, key=lambda s: s["mark"])
        bottom = min(students, key=lambda s: s["mark"])
        m1.metric("Students", len(students), border=True)
        m2.metric("Class average", f"{sum(marks) / len(marks):.1f}", border=True)
        m3.metric("Highest", format_mark(top["mark"]), top["name"],
                  delta_color="off", delta_arrow="off", border=True)
        m4.metric("Lowest", format_mark(bottom["mark"]), bottom["name"],
                  delta_color="off", delta_arrow="off", border=True)
    else:
        for col, label in zip((m1, m2, m3, m4), ("Students", "Class average", "Highest", "Lowest")):
            col.metric(label, "–", border=True)

# ---------- Right: results table and chart ----------

with right:
    st.subheader("Class results")

    if not students:
        st.info("No students yet. Add one with the form to see the results here.", icon="📋")
    else:
        table = pd.DataFrame(
            {
                "#": range(1, len(students) + 1),
                "Name": [s["name"] for s in students],
                "Mark": [float(s["mark"]) for s in students],
                "Grade": [s["grade"] for s in students],
            }
        )
        styled = table.style.map(
            lambda g: f"color: {GRADE_COLORS[g]}; font-weight: 700;", subset=["Grade"]
        )
        st.dataframe(
            styled,
            hide_index=True,
            width="stretch",
            column_config={
                "#": st.column_config.NumberColumn(width="small"),
                "Name": st.column_config.TextColumn(width="medium"),
                "Mark": st.column_config.ProgressColumn(
                    min_value=MIN_MARK, max_value=MAX_MARK, format="%g", width="medium"
                ),
                "Grade": st.column_config.TextColumn(width="small"),
            },
        )

        st.markdown("**Grade distribution**")
        counts = pd.DataFrame(
            {"Students": [sum(s["grade"] == g for s in students) for g in GRADES]}, index=GRADES
        )
        st.bar_chart(counts, color="#7c3aed", height=220)

# ---------- Sidebar (drawn last, so it already sees this run's new student) ----------

with st.sidebar:
    st.subheader("Grading scale")
    scale = [("A", "90 – 100"), ("B", "80 – 89"), ("C", "70 – 79"), ("D", "60 – 69"), ("E", "below 60")]
    for grade, band in scale:
        st.markdown(
            f'<span class="pill" style="background:{GRADE_COLORS[grade]}">{grade}</span> {band}',
            unsafe_allow_html=True,
        )

    st.divider()
    st.subheader("Manage list")
    if students:
        labels = [f"{i}. {s['name']} ({format_mark(s['mark'])})" for i, s in enumerate(students, start=1)]
        to_remove = st.selectbox("Student", labels, index=None, placeholder="Choose a student")
        col_a, col_b = st.columns(2)
        if col_a.button("Remove", width="stretch", disabled=to_remove is None):
            removed = students.pop(labels.index(to_remove))
            st.toast(f"Removed {removed['name']}", icon="🗑️")
            st.rerun()
        if col_b.button("Clear all", width="stretch"):
            students.clear()
            st.toast("All students cleared", icon="🧹")
            st.rerun()
    else:
        st.caption("No students yet.")
