#!/usr/bin/env python3
"""
Ninth campaign: the subjects (data/campaign9/PROTOCOL.md, "The subjects").
No model is run.

    ./bin/subjects-campaign9.py
        Write data/campaign9/subjects.txt: the fourth campaign's subjects
        (data/campaign4/subjects.txt) whose fix commit is dated 1 July 2026
        or later, after the training data of claude-opus-5-5, in a new order.
    ./bin/subjects-campaign9.py --check
        Exit 1 if subjects.txt is not what the rule gives, or if a subject's
        record does not say what the rule read.

The rule: of the fourth campaign's 115 subjects, those whose date in
data/postcutoff-pool/eligible.tsv is 2026-07-01 or later. Their tags, dates,
fault types and strict flags are the fourth campaign's. The order is
random.Random(20261202).shuffle of the tags sorted.

The records are the fourth campaign's (data/campaign4/subjects/<tag>/), which
bin/generate-campaign9.sh and the measurements read, unchanged: the fix
commit, the production and test classes it changes, and its trigger tests.
The check confirms that each record's date is the pool's and that its status
is ok.
"""

import os
import random
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POOL = os.path.join(ROOT, "data", "postcutoff-pool", "eligible.tsv")
FOURTH = os.path.join(ROOT, "data", "campaign4", "subjects.txt")
RECORDS = os.path.join(ROOT, "data", "campaign4", "subjects")
OUT = os.path.join(ROOT, "data", "campaign9", "subjects.txt")
SEED = 20261202
FIRST_DAY = "2026-07-01"

HEADER = """\
# Ninth campaign: the subjects, in the order of the runs.
#
# The fourth campaign's subjects (data/campaign4/subjects.txt) whose fix commit is
# dated 1 July 2026 or later, as data/postcutoff-pool/eligible.tsv dates it: after
# the training data of claude-opus-5-5, which Anthropic gives as June 2026. Tags,
# dates, fault types and the strict flag are the fourth campaign's, and so are the
# records (data/campaign4/subjects/<tag>/). The order is
# random.Random(20261202).shuffle of the tags sorted.
#
# fault type: the final type in fault-types.tsv, classified blind before any run.
# strict: whether the subject is eligible under the strict reading of the screen.
#
# subject                  date        fault type       strict
"""


def fourth():
    """The fourth campaign's subjects: [(tag, date, fault type, strict)]."""
    rows = []
    for line in open(FOURTH, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        tag, date, ftype, strict = line.split()
        rows.append((tag, date, ftype, strict))
    return rows


def pool_dates():
    with open(POOL, encoding="utf-8") as f:
        lines = f.read().split("\n")
    head = lines[0].split("\t")
    out = {}
    for line in lines[1:]:
        if line:
            r = dict(zip(head, line.split("\t")))
            out[f"{r['repo']}-{r['sha'][:9]}"] = r["date"]
    return out


def subjects():
    dates = pool_dates()
    rows = [r for r in fourth() if dates[r[0]] >= FIRST_DAY]
    rows.sort(key=lambda r: r[0])
    random.Random(SEED).shuffle(rows)
    return rows


def text(rows):
    return HEADER + "".join(f"{t:<25}{d:<12}{f:<17}{s}\n" for t, d, f, s in rows)


def record_problems(rows):
    dates = pool_dates()
    problems = []
    for tag, date, _f, _s in rows:
        d = os.path.join(RECORDS, tag)
        try:
            meta = dict(l.rstrip("\n").split("=", 1) for l in open(os.path.join(d, "meta.txt")) if "=" in l)
            status = open(os.path.join(d, "status")).read().strip()
        except OSError:
            problems.append(f"{tag}: no record under data/campaign4/subjects")
            continue
        if status != "ok":
            problems.append(f"{tag}: status {status}")
        if meta.get("date") != dates[tag] or date != dates[tag]:
            problems.append(f"{tag}: dates differ: record {meta.get('date')}, list {date}, pool {dates[tag]}")
    return problems


def summary(rows):
    by = lambda i: sorted({r[i] for r in rows})
    projects = {p: sum(1 for r in rows if r[0].startswith(p + "-")) for p in ("commons-lang", "commons-csv", "commons-cli")}
    types = {t: sum(1 for r in rows if r[2] == t) for t in by(2)}
    no_trigger = [r[0] for r in rows if not open(os.path.join(RECORDS, r[0], "triggers.txt")).read().strip()]
    return (f"{len(rows)} subjects, fixed from {min(r[1] for r in rows)} to {max(r[1] for r in rows)}; "
            + ", ".join(f"{n} {p}" for p, n in projects.items()) + "; "
            + ", ".join(f"{n} {t}" for t, n in sorted(types.items(), key=lambda x: -x[1])) + "; "
            + f"{sum(1 for r in rows if r[3] == 'yes')} strict; without a named trigger test: {' '.join(no_trigger) or 'none'}")


def main():
    args = sys.argv[1:]
    rows = subjects()
    if args == ["--check"]:
        problems = []
        try:
            if open(OUT, encoding="utf-8").read() != text(rows):
                problems.append("subjects.txt: not what the rule gives")
        except OSError:
            problems.append("subjects.txt: missing")
        problems += record_problems(rows)
        print("\n".join(problems) if problems else
              f"subjects.txt is what the rule gives, and every record agrees; {summary(rows)}")
        sys.exit(1 if problems else 0)
    if args:
        sys.exit(__doc__)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text(rows))
    print(f"wrote {os.path.relpath(OUT, ROOT)}: {summary(rows)}")


if __name__ == "__main__":
    main()
