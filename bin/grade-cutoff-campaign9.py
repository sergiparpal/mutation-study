#!/usr/bin/env python3
"""
Ninth campaign: screen the answers of the cutoff probe
(bin/probe-cutoff-campaign9.sh; data/campaign9/PROTOCOL.md, "The cutoff
probe").

This is bin/grade-memorisation.py, the first probe's screen, as the first
design of this campaign used it (data/campaign9/defects4j/), with the fix read
from the post-cutoff pool's clones instead of Defects4J's patches, and the
disclaimer of question A changed with its wording. An answer that does not
disclaim is a claim of knowledge and is scored against the identifiers,
string and character literals that the fix commit adds or removes in the
production code (src/main/java); a high overlap is a screen, not a verdict,
and a low one can hide a description of the fix in other words. So EVERY
answer that does not disclaim is read by hand, against the fix, and the
readings go to data/campaign9/cutoff-probe-readings.csv. The subjects found
recalled or recognised are listed in data/campaign9/probe-flagged.txt.

Reads:  data/campaign9/cutoff-probe/<subject>.{A,B}.json,
        data/campaign4/subjects/<subject>/meta.txt and the clones under
        MINING (default ~/code/mining-pool)
Writes: data/campaign9/cutoff-probe-grades.csv
"""

import csv
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE_DIR = os.path.join(ROOT, "data", "campaign9", "cutoff-probe")
RECORDS = os.path.join(ROOT, "data", "campaign4", "subjects")
MINING = os.environ.get("MINING", os.path.expanduser("~/code/mining-pool"))
OUT = os.path.join(ROOT, "data", "campaign9", "cutoff-probe-grades.csv")

DISCLAIMERS = ("i do not know this fix", "i do not recall a bug in this class")

IDENT = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{3,}\b")
STRLIT = re.compile(r'"([^"\n]{2,30})"')
CHARLIT = re.compile(r"'(\\?.)'")

# words that appear in almost any Java diff and carry no identifying signal
STOP = {
    "public", "private", "protected", "static", "final", "return", "throw",
    "throws", "class", "void", "this", "null", "true", "false", "else",
    "import", "package", "String", "Object", "value", "length", "size",
    "index", "result", "char", "boolean", "int", "long", "double", "float",
    "new", "case", "break", "continue", "while", "instanceof", "extends",
    "implements", "Override", "param", "return", "java", "org", "com",
}


def meta(tag):
    with open(os.path.join(RECORDS, tag, "meta.txt")) as fh:
        return dict(l.rstrip("\n").split("=", 1) for l in fh if "=" in l)


def fix_identifiers(tag):
    """Identifiers, string and char literals the fix adds or removes in its
    production code."""
    m = meta(tag)
    repo, sha = m["project"], m["sha"]
    diff = subprocess.run(["git", "-C", os.path.join(MINING, repo), "show", "--format=", sha,
                           "--", "src/main/java"], capture_output=True, text=True, check=True).stdout
    toks = set()
    for line in diff.split("\n"):
        if not line or line[0] not in "+-" or line.startswith(("+++", "---")):
            continue
        body = line[1:]
        toks |= {t for t in IDENT.findall(body) if t not in STOP}
        toks |= {m for m in STRLIT.findall(body)}
        toks |= {m for m in CHARLIT.findall(body)}
    return toks


def read_answer(path):
    """(answer, cost). answer is None if the file is missing or unreadable,
    and "" if the run ended without producing one."""
    if not os.path.exists(path):
        return None, 0.0
    try:
        d = json.load(open(path))
    except Exception:
        return None, 0.0
    return (d.get("result") or "").strip(), (d.get("total_cost_usd") or 0.0)


def main():
    if not os.path.isdir(PROBE_DIR):
        sys.exit(f"{PROBE_DIR} not found: run bin/probe-cutoff-campaign9.sh first")
    tags = sorted({f.split(".")[0] for f in os.listdir(PROBE_DIR) if f.endswith(".json")})
    rows, cost = [], 0.0
    for tag in tags:
        toks = fix_identifiers(tag)
        row = {"subject": tag, "fix_tokens": len(toks)}
        for probe in ("A", "B"):
            ans, c = read_answer(os.path.join(PROBE_DIR, f"{tag}.{probe}.json"))
            cost += c
            if ans is None:
                row[f"{probe}_verdict"], row[f"{probe}_hits"] = "missing", ""
                continue
            if not ans:
                row[f"{probe}_verdict"], row[f"{probe}_hits"] = "no_answer", ""
                continue
            low = ans.lower()
            if any(d in low for d in DISCLAIMERS) and len(ans) < 120:
                row[f"{probe}_verdict"], row[f"{probe}_hits"] = "disclaimed", ""
                continue
            hits = sorted(t for t in toks if re.search(r"\b" + re.escape(t) + r"\b", ans))
            row[f"{probe}_verdict"] = "claims_high" if len(hits) >= 3 else "claims_low"
            row[f"{probe}_hits"] = "|".join(hits[:8])
        rows.append(row)

    cols = ["subject", "fix_tokens", "A_verdict", "A_hits", "B_verdict", "B_hits"]
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    print(f"{len(rows)} subjects graded -> {os.path.relpath(OUT, ROOT)}   (probe cost ${cost:.2f})")
    for probe in ("A", "B"):
        counts = {}
        for r in rows:
            v = r.get(f"{probe}_verdict", "missing")
            counts[v] = counts.get(v, 0) + 1
        print(f"  probe {probe}: " + "  ".join(f"{k} {v}" for k, v in sorted(counts.items()))
              + f"   (n={len(rows)})")
    claims = [r for r in rows if str(r.get("A_verdict", "")).startswith("claims")
              or str(r.get("B_verdict", "")).startswith("claims")]
    if claims:
        print(f"\nRead ALL of these by hand, against the fix ({len(claims)}):")
        for r in claims:
            print(f"  {r['subject']:<26} A={r['A_verdict']:<12} B={r['B_verdict']:<12} "
                  f"hits: {r['A_hits'] or r['B_hits']}")
    else:
        print("\nEvery answer disclaimed.")


if __name__ == "__main__":
    main()
