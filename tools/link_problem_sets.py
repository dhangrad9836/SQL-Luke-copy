"""Add the problem sets to the site nav, the week pages and the overview.

Run after tools/build_problems.py, from the repo root:
    python3 tools/link_problem_sets.py

Idempotent: it checks for the link before it inserts it.
"""

import glob
import re

PAGES = sorted(glob.glob("*.html"))
LINK = '<a href="problems.html">Problems</a>'


def add_nav(text):
    if LINK in text:
        return text
    # Insert before every Projects link in nav and footer, keeping indentation.
    return re.sub(
        r'([ \t]*)(<a href="projects\.html">Projects</a>)',
        r'\1' + LINK + r'\n\1\2',
        text,
    )


POINTER = re.compile(
    r'\n *<p class="small muted">(?:Want more\?|Practice set:) <a href="problems\.html#week-\d">'
    r'[^<]*</a>[:.][^<]*</p>'
)


def add_week_pointer(text, week):
    """Put one pointer under the first Problems heading on the page."""
    text = POINTER.sub("", text)
    heading = "<h3>Problems</h3>"
    if heading not in text:
        return text
    note = (
        heading
        + f'\n      <p class="small muted">Practice set: '
        f'<a href="problems.html#week-{week}">Week {week} SQL tasks</a>: '
        f'4 easy, 4 medium, 2 hard. Write each query, then check the hint or the solution.</p>'
    )
    return text.replace(heading, note, 1)


for page in PAGES:
    with open(page, encoding="utf-8") as fh:
        text = fh.read()
    new = add_nav(text)
    m = re.match(r"week-(\d)\.html$", page)
    if m:
        new = add_week_pointer(new, m.group(1))
    if page == "problems.html":
        # The page already carries its own nav; add_nav is a no-op there.
        new = add_nav(text)
    if new != text:
        with open(page, "w", encoding="utf-8") as fh:
            fh.write(new)
        print("updated", page)
print("done")
