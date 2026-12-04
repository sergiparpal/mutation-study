#!/usr/bin/env python3
"""
Tenth campaign: the subjects (data/campaign10/PROTOCOL.md, "The subjects").
No model is run.

    ./bin/subjects-campaign10.py
        Write data/campaign10/subjects.txt: the ninth campaign's 55 subjects
        (data/campaign9/subjects.txt), with the same columns, in a new order.
        Their records stay where they are (data/campaign4/subjects/).
    ./bin/subjects-campaign10.py --check
        Exit 1 if subjects.txt is not what the rule gives, or if a subject
        fails one of the checks below.

The rule: the rows of the ninth campaign's list, sorted by tag, then
random.Random(20261203).shuffle.

The checks:
  - the ninth campaign's list is still what its rule gives: the fourth
    campaign's subjects whose date in data/postcutoff-pool/eligible.tsv is
    2026-07-01 or later, after the training data of claude-opus-5-5;
  - each subject has a record under data/campaign4/subjects/<tag>/, with the
    status ok and the pool's date, as bin/subjects-campaign9.py checks;
  - in the clones under MINING (default ~/code/mining-pool), one per
    repository, its fix commit has exactly one parent, so <fix>~1, the
    revision f10 is given, is the parent the measurement uses; and every class
    under test (classes.txt) exists at that parent, so the prompt names the
    same classes in both arms, as bin/subjects-campaign6.py checks.
"""

import os
import random
import subprocess
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POOL = os.path.join(ROOT, "data", "postcutoff-pool", "eligible.tsv")
FOURTH = os.path.join(ROOT, "data", "campaign4", "subjects.txt")
NINTH = os.path.join(ROOT, "data", "campaign9", "subjects.txt")
RECORDS = os.path.join(ROOT, "data", "campaign4", "subjects")
OUT = os.path.join(ROOT, "data", "campaign10", "subjects.txt")
MINING = os.environ.get("MINING", os.path.expanduser("~/code/mining-pool"))
SEED = 20261203
FIRST_DAY = "2026-07-01"
SRC = "src/main/java/"

HEADER = """\
# Tenth campaign: the subjects, in the order of the runs.
#
# The ninth campaign's 55 subjects (data/campaign9/subjects.txt): the fourth
# campaign's subjects whose fix commit is dated 1 July 2026 or later, after the
# training data of claude-opus-5-5. Tags, dates, fault types and the strict flag
# are the fourth campaign's, and so are the records (data/campaign4/subjects/).
# The order is random.Random(20261203).shuffle of the rows sorted by tag. Both
# arms of a subject are run before the next: f10 first for the 1st, 3rd, 5th ...
# subject and m10 first for the 2nd, 4th, 6th ... (bin/run-campaign10.sh).
#
# fault type: the final type in data/postcutoff-pool/fault-types.tsv.
# strict: whether the subject is eligible under the strict reading of the screen.
#
# subject                  date        fault type       strict
"""


def rows(path):
    """The rows of a list: [(tag, date, fault type, strict)]."""
    out = []
    for line in open(path, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        tag, date, ftype, strict = line.split()
        out.append((tag, date, ftype, strict))
    return out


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
    ordered = sorted(rows(NINTH), key=lambda r: r[0])
    random.Random(SEED).shuffle(ordered)
    return ordered


def text(rs):
    return HEADER + "".join(f"{t:<25}{d:<12}{f:<17}{s}\n" for t, d, f, s in rs)


def git(repo, *args):
    return subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)


def problems(rs):
    dates = pool_dates()
    found = []
    ninth_rule = sorted(r for r in rows(FOURTH) if dates[r[0]] >= FIRST_DAY)
    if sorted(rows(NINTH)) != ninth_rule:
        found.append("data/campaign9/subjects.txt: not the fourth campaign's subjects fixed from 2026-07-01")
    for tag, date, _f, _s in rs:
        d = os.path.join(RECORDS, tag)
        try:
            meta = dict(l.rstrip("\n").split("=", 1) for l in open(os.path.join(d, "meta.txt")) if "=" in l)
            status = open(os.path.join(d, "status")).read().strip()
        except OSError:
            found.append(f"{tag}: no record under data/campaign4/subjects/")
            continue
        if status != "ok":
            found.append(f"{tag}: status {status}")
        if meta.get("date") != dates[tag] or date != dates[tag]:
            found.append(f"{tag}: dates differ: record {meta.get('date')}, list {date}, pool {dates[tag]}")
        repo = os.path.join(MINING, meta["project"])
        listed = git(repo, "rev-list", "--parents", "-n1", meta["sha"])
        if listed.returncode != 0:
            found.append(f"{tag}: the fix commit is not in {repo}")
            continue
        parents = listed.stdout.split()[1:]
        if len(parents) != 1:
            found.append(f"{tag}: the fix commit has {len(parents)} parents")
            continue
        for cls in open(os.path.join(d, "classes.txt")).read().split():
            path = SRC + cls.replace(".", "/") + ".java"
            if git(repo, "cat-file", "-e", f"{meta['sha']}~1:{path}").returncode != 0:
                found.append(f"{tag}: {cls} does not exist at the parent")
    return found


def summary(rs):
    projects = {p: sum(1 for r in rs if r[0].startswith(p + "-")) for p in ("commons-lang", "commons-csv", "commons-cli")}
    types = {}
    for r in rs:
        types[r[2]] = types.get(r[2], 0) + 1
    return (f"{len(rs)} subjects, fixed from {min(r[1] for r in rs)} to {max(r[1] for r in rs)}; "
            + ", ".join(f"{n} {p}" for p, n in projects.items()) + "; "
            + ", ".join(f"{n} {t}" for t, n in sorted(types.items(), key=lambda x: (-x[1], x[0]))) + "; "
            + f"{sum(1 for r in rs if r[3] == 'yes')} strict; first {rs[0][0]}")


def main():
    args = sys.argv[1:]
    rs = subjects()
    if args == ["--check"]:
        bad = []
        try:
            if open(OUT, encoding="utf-8").read() != text(rs):
                bad.append("data/campaign10/subjects.txt: not what the rule gives")
        except OSError:
            bad.append("data/campaign10/subjects.txt: missing")
        bad += problems(rs)
        for b in bad:
            print(b)
        print(f"{summary(rs)}; " + ("every check passed" if not bad else f"{len(bad)} problem(s)"))
        sys.exit(1 if bad else 0)
    if args:
        sys.exit(__doc__)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text(rs))
    print(f"wrote {os.path.relpath(OUT, ROOT)}: {summary(rs)}")


if __name__ == "__main__":
    main()
