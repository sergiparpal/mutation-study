#!/usr/bin/env python3
"""
Print most of the figures quoted in §3 of the write-up, recomputed from data/.

Needs no Defects4J installation and no model access: it reads the merged
per-suite measurements, the run records and the probe grades already in the
repository. Rebuilding those from the packaged suites is a separate, slower
step (bin/analyze-agent-suites.sh).

§3.1, §3.2 and §3.4 to §3.7 are the first campaign and are computed here, and
§3.8, the post-cutoff corpora, is printed by bin/tally-postcutoff.py. §3.10 is
the second campaign: this script runs bin/analyze-campaign2.py and
bin/describe-campaign2.py and prints what they print. §3.11 is the third: it
runs bin/analyze-campaign3.py, bin/analyze-mutation-campaign3.py (mutation
score and coverage, measured after the campaign) and bin/describe-campaign3.py.
§3.12 is the fourth: it runs bin/analyze-campaign4.py, whose analysis includes
mutation score and coverage, and bin/describe-campaign4.py. §3.13 is the fifth:
it runs bin/analyze-campaign5.py and bin/describe-campaign5.py. §3.14 is the
sixth: it runs bin/analyze-campaign6.py and bin/describe-campaign6.py. §3.15
is the seventh: it runs bin/analyze-campaign7.py and bin/describe-campaign7.py.
§3.16 is the eighth: it runs bin/analyze-campaign8.py and
bin/describe-campaign8.py. §3.17 is the ninth: it runs bin/analyze-campaign9.py
and bin/describe-campaign9.py. §3.18 is the tenth: it runs
bin/analyze-campaign10.py and bin/describe-campaign10.py. If a script it runs
fails, the report stops there, with a line naming the script, and exits with
status 1.

Not printed here: §3.3, a reading of the javadoc recorded in
data/contract-violation.md and data/contract-violation.csv, and the evidence
of §3.9, which bin/audit-trigger-leaks.py prints. Some figures elsewhere in §3
are quoted from records under data/ rather than recomputed. Among them are the
number of bugs EvoSuite produced a suite for (§3.5) and the cost of a run whose
record was overwritten (§3.6), both in data/README.md; the fault types of the
Defects4J sample (§3.8, data/fault-taxonomy.csv); and the second campaign's
analysis without the S2 run of Csv-10 (§3.10,
data/campaign2/analysis-without-s2-Csv-10.txt). Also not printed: the reading
of what the fifth campaign's certifying tests encode (§3.13), which is in
data/README.md beside the tests that describe-campaign5.py lists, and the
reading of the detecting tests of the sixth and seventh campaigns and of the
other bugs their closing messages name (§3.14, §3.15), also in data/README.md.
So are the dates of the fix commits that §3.15 compares, read in Defects4J's
repositories, and, for §3.16 and §3.18, which of the eighth and tenth
campaigns' closing messages name another subject's fault, read in the pool's
clones.

Conventions, all of them stated in the write-up:

- Mutation score and coverage are POOLED: mutants killed over mutants
  generated, summed across the suites of a population. The per-suite mean is
  printed next to it, because the two differ by several points.
- Mutation score counts FAIL + TIME + EXC as killed. It is not the mut_killed
  of Defects4J's table, which also counts uncovered mutants; see
  bin/merge-agent-metrics.py.
- A detection rate is over suites classified Pass or Fail. A suite classified
  Broken was never validly run against the buggy revision and is left out of
  the denominator, not counted as a miss.
- Line coverage of Csv-4 comes from data/csv4-coverage/corrected.tsv for the
  seven suites whose coverage Defects4J measured with Cobertura: the first
  campaign's three, m2 and s2, m7 and f7. Cobertura gives no line counter to
  most of CSVParser's methods, and those lines read as never executed
  (data/README.md, "Csv-4's line coverage, measured again"). The tables keep
  Cobertura's figures as recorded. The report runs on a copy of the
  repository's tree made of symbolic links, in which the three tables are
  copies with those seven rows' lines_covered replaced, and every script it
  runs reads the copy. With --as-recorded it runs on the tree as it is, and
  the second and seventh campaigns' analyses print what their analysis.txt
  records.

Usage: ./bin/report-figures.py [--as-recorded]        (from the repository root)
"""

import csv
import glob
import json
import math
import os
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORRECTIONS = "data/csv4-coverage/corrected.tsv"
METRICS = "data/agent-metrics-final.csv"
PROJECTS = [("Lang", "Commons Lang"), ("Csv", "Commons CSV"),
            ("Gson", "Gson"), ("Cli", "Commons CLI")]


def num(x):
    return isinstance(x, str) and x.isdigit()


def pct(a, b, digits=1):
    return f"{100 * a / b:.{digits}f}%" if b else "-"


def binom_two_sided(b, c):
    """Exact two-sided sign / McNemar test on b vs c discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def load():
    arms = defaultdict(dict)
    with open(METRICS) as fh:
        for r in csv.DictReader(fh):
            arms[r["test_suite_source"]][(r["project_id"],
                                          r["version_id"].rstrip("f"))] = r
    return arms


def valid(r):
    return r["test_classification"] in ("Pass", "Fail")


def detected(r):
    return r["test_classification"] == "Fail"


def summary(rows):
    """Pooled and per-suite figures for one population of suites."""
    v = [r for r in rows if valid(r)]
    mut = [r for r in rows if num(r["mut_killed"]) and int(r["mut_generated"])]
    cov = [r for r in rows if num(r["lines_total"]) and int(r["lines_total"])]
    gen = sum(int(r["mut_generated"]) for r in mut)
    killed = sum(int(r["mut_killed"]) for r in mut)
    covered = sum(int(r["mut_covered"]) for r in mut)
    d4j = sum(int(r["mut_killed_d4j"]) for r in mut)
    lt = sum(int(r["lines_total"]) for r in cov)
    lc = sum(int(r["lines_covered"]) for r in cov)
    return {
        "n": len(rows), "n_valid": len(v), "det": sum(map(detected, v)),
        "broken": sum(r["test_classification"] == "Broken" for r in rows),
        "mut": pct(killed, gen), "mut_mean": pct(
            sum(int(r["mut_killed"]) / int(r["mut_generated"]) for r in mut),
            len(mut)),
        "uncov": pct(gen - covered, gen), "kill_cov": pct(killed, covered),
        "d4j": pct(d4j, gen), "n_cov": len(cov), "cov": pct(lc, lt),
        "cov_mean": pct(sum(int(r["lines_covered"]) / int(r["lines_total"])
                            for r in cov), len(cov)),
    }


def line(label, s):
    det = f"{s['det']}/{s['n_valid']} ({pct(s['det'], s['n_valid'], 0)})"
    print(f"  {label:<26} suites {s['n']:>2}  detected {det:<12} "
          f"mutation {s['mut']:>6} (mean {s['mut_mean']:>6})  "
          f"coverage {s['cov']:>6} (mean {s['cov_mean']:>6}, n={s['n_cov']})")


def section(title):
    print()
    print(title)
    print("-" * len(title))


def run(*args):
    """Run a script under bin/ with this interpreter; it prints its own part.

    A script that fails stops the report, as a failure in the sections
    computed here does: a report with a section missing must not exit 0.
    """
    sys.stdout.flush()
    status = subprocess.run([sys.executable, *args]).returncode
    if status:
        sys.exit(f"report-figures.py: {args[-1]} failed with return code "
                 f"{status}; the report stops here")


def corrected_tree(tmp):
    """A tree of symbolic links to the repository's, in which each table that
    CORRECTIONS names is a copy with lines_covered replaced in the rows it names.

    Directories on the way to a corrected table are real directories of links;
    everything else is a link to the repository's own file or directory. A row
    whose recorded lines_total or lines_covered is not what CORRECTIONS says
    stops the report. Returns the tree's root.
    """
    with open(os.path.join(ROOT, CORRECTIONS), newline="") as fh:
        fixes = list(csv.DictReader(fh, delimiter="\t"))
    tables = defaultdict(list)
    for f in fixes:
        tables[f["table"]].append(f)
    real = {""}
    for t in tables:
        parts = t.split("/")
        real.update("/".join(parts[:i]) for i in range(1, len(parts)))
    tree = os.path.join(tmp, "tree")
    for d in sorted(real, key=lambda x: x.count("/") if x else -1):
        os.makedirs(os.path.join(tree, d), exist_ok=True)
        for name in os.listdir(os.path.join(ROOT, d)):
            rel = f"{d}/{name}" if d else name
            if rel not in real and rel not in tables:
                os.symlink(os.path.join(ROOT, rel), os.path.join(tree, rel))
    for t, rows in tables.items():
        with open(os.path.join(ROOT, t), newline="") as fh:
            lines = fh.readlines()
        head = next(csv.reader([lines[0]]))
        for f in rows:
            cols, key = f["key_columns"].split(","), f["key"].split(",")
            idx = [head.index(c) for c in cols]
            parsed = [next(csv.reader([l]), []) for l in lines]
            hits = [i for i in range(1, len(lines))
                    if len(parsed[i]) > max(idx) and [parsed[i][j] for j in idx] == key]
            if len(hits) != 1:
                sys.exit(f"report-figures.py: {t} has {len(hits)} rows for {key}")
            i = hits[0]
            body = lines[i].rstrip("\r\n")
            fields = next(csv.reader([body]))
            if ",".join(fields) != body:
                sys.exit(f"report-figures.py: row {key} of {t} is quoted; not replaced")
            lt, lc = head.index("lines_total"), head.index("lines_covered")
            if (fields[lt], fields[lc]) != (f["lines_total"], f["recorded"]):
                sys.exit(f"report-figures.py: {t} records {fields[lt]}/{fields[lc]} lines for "
                         f"{key}, {CORRECTIONS} says {f['lines_total']}/{f['recorded']}")
            fields[lc] = f["corrected"]
            lines[i] = ",".join(fields) + lines[i][len(body):]
        with open(os.path.join(tree, t), "w", newline="") as fh:
            fh.writelines(lines)
    return tree


def main():
    as_recorded = "--as-recorded" in sys.argv[1:]
    if [a for a in sys.argv[1:] if a != "--as-recorded"]:
        sys.exit("usage: ./bin/report-figures.py [--as-recorded]")
    if as_recorded:
        os.chdir(ROOT)
        report()
        return
    with tempfile.TemporaryDirectory(prefix="report-figures-") as tmp:
        os.chdir(corrected_tree(tmp))
        print(f"Csv-4's line coverage is counted from {CORRECTIONS} in the seven suites "
              "Cobertura measured; --as-recorded prints the tables as recorded.")
        report()
        os.chdir(ROOT)


def report():
    arms = load()
    A, S, E, O = (arms[k] for k in ("agent", "spec", "evosuite", "agentopus"))

    # ---- §3.1 ------------------------------------------------------------
    both = sorted(set(A) & set(S))
    section(f"§3.1  Paired, {len(both)} bugs measured in both agent arms")
    sa, ss = summary([A[k] for k in both]), summary([S[k] for k in both])
    line("M (implementation-visible)", sa)
    line("S (specification-only)", ss)
    for name, s in (("M", sa), ("S", ss)):
        print(f"    {name}: mutants uncovered {s['uncov']}, kill rate on "
              f"covered mutants {s['kill_cov']}; Defects4J's table would "
              f"report {s['d4j']}")
    m_only = [k for k in both if detected(A[k]) and not detected(S[k])]
    s_only = [k for k in both if detected(S[k]) and not detected(A[k])]
    both_det = [k for k in both if detected(A[k]) and detected(S[k])]
    print(f"  detected by M only {len(m_only)}, by S only {len(s_only)}, by "
          f"both {len(both_det)} "
          f"({', '.join('-'.join(k) for k in both_det)}), by neither "
          f"{len(both) - len(m_only) - len(s_only) - len(both_det)}")
    print(f"  exact McNemar, two-sided: p = "
          f"{binom_two_sided(len(m_only), len(s_only)):.2e}")

    def ms(r):
        return int(r["mut_killed"]) / int(r["mut_generated"])
    diffs = [ms(A[k]) - ms(S[k]) for k in both]
    up, down = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    print(f"  mutation score per bug: M higher in {up}, S higher in {down}; "
          f"mean difference {100 * sum(diffs) / len(diffs):+.1f} points; "
          f"sign test p = {binom_two_sided(up, down):.1e}")

    print()
    print("  Every suite measured, per population:")
    line("M, Sonnet", summary(list(A.values())))
    line("S, Sonnet", summary(list(S.values())))
    line("EvoSuite", summary(list(E.values())))
    line("M, Opus", summary(list(O.values())))
    line("  M, Sonnet, same 6 bugs", summary([A[k] for k in O if k in A]))
    for name, arm in (("S", S), ("EvoSuite", E)):
        broken = sorted("-".join(k) for k, r in arm.items()
                        if r["test_classification"] == "Broken")
        print(f"  {name} suites classified Broken: {', '.join(broken)}")
        again = sorted("-".join(k) for k, r in arm.items()
                       if r.get("harness", "stock") not in ("", "stock"))
        if again:
            print(f"  {name} suites measured a second time under a corrected "
                  f"harness: {', '.join(again)}")

    # ---- §3.2 ------------------------------------------------------------
    section("§3.2  Per project (paired bugs)")
    for pid, name in PROJECTS:
        ks = [k for k in both if k[0] == pid]
        print(f"  {name:<13} n={len(ks):>2}  M detected "
              f"{sum(detected(A[k]) for k in ks)}  S detected "
              f"{sum(detected(S[k]) for k in ks)}")

    # ---- §3.4 ------------------------------------------------------------
    section("§3.4  Tests disabled in the specification-only arm")
    per = defaultdict(lambda: [0, 0])
    for f in glob.glob("data/spec-runs/*.pruned"):
        p, t = map(int, open(f).read().split())
        pid = os.path.basename(f).split("-")[0]
        per[pid][0] += p
        per[pid][1] += t
    P, T = (sum(v[i] for v in per.values()) for i in (0, 1))
    print(f"  all 40 suites: {P} of {T} ({pct(P, T)})")
    for pid, name in sorted(PROJECTS, key=lambda x: per[x[0]][0] / per[x[0]][1]):
        p, t = per[pid]
        print(f"  {name:<13} {p:>2} / {t:<4} {pct(p, t)}")

    # ---- §3.5 ------------------------------------------------------------
    three_all = sorted(set(A) & set(S) & set(E))
    three = [k for k in three_all if valid(A[k]) and valid(S[k]) and valid(E[k])]
    section(f"§3.5  Three generators: {len(three)} bugs with a valid "
            f"detection verdict for all three (of {len(three_all)} with a "
            f"suite from each)")
    line("M (implementation-visible)", summary([A[k] for k in three]))
    line("EvoSuite", summary([E[k] for k in three]))
    line("S (specification-only)", summary([S[k] for k in three]))
    pairs = [(detected(A[k]), detected(E[k])) for k in three]
    b2 = sum(a and e for a, e in pairs)
    a1 = sum(a and not e for a, e in pairs)
    e1 = sum(e and not a for a, e in pairs)
    print(f"  M and EvoSuite: both {b2}, M only {a1}, EvoSuite only {e1}, "
          f"neither {len(three) - b2 - a1 - e1}; union {b2 + a1 + e1} "
          f"({pct(b2 + a1 + e1, len(three), 0)})")
    print("  left out: " + ", ".join(
        "-".join(k) for k in three_all if k not in three))
    print(f"  for reference, all {len(three_all)} bugs (mutation and coverage "
          f"do not need a detection verdict):")
    line("  M", summary([A[k] for k in three_all]))
    line("  EvoSuite", summary([E[k] for k in three_all]))
    line("  S", summary([S[k] for k in three_all]))

    # ---- §3.6 ------------------------------------------------------------
    section("§3.6  Cost at list prices (from the run records)")
    for label, pattern, statuses in (
            ("M, Sonnet", "data/agent-runs/*.json", "data/agent-runs"),
            ("M, Opus", "data/agent-runs-opus/*.json", "data/agent-runs-opus"),
            ("S, Sonnet", "data/spec-runs/*.json", "data/spec-runs")):
        total = accepted = 0.0
        runs = ok = 0
        for f in glob.glob(pattern):
            try:
                cost = json.load(open(f)).get("total_cost_usd") or 0
            except Exception:
                continue
            if cost:
                runs += 1
            total += cost
            st = f[:-5] + ".status"
            if os.path.exists(st) and open(st).read().strip() == "ok":
                ok += 1
                accepted += cost
        print(f"  {label:<10} ${total:6.2f} over {runs} billed runs; "
              f"{ok} accepted suites cost ${accepted:.2f} "
              f"(${accepted / ok:.2f} each)")

    # ---- §3.7 ------------------------------------------------------------
    section("§3.7  Memorisation probe")
    grades = list(csv.DictReader(open("data/memorisation-grades.csv")))
    for probe in "AB":
        c = Counter(r[f"{probe}_verdict"] for r in grades)
        print(f"  probe {probe}: " + ", ".join(
            f"{k} {v}" for k, v in sorted(c.items())))
    readings = list(csv.DictReader(open("data/memorisation-readings.csv")))
    c = Counter(r["reading"] for r in readings)
    print("  hand readings of the answers that did not disclaim: " + ", ".join(
        f"{k} {v}" for k, v in sorted(c.items())))
    for r in readings:
        if "recall" in r["reading"]:
            print(f"    {r['bug_id']:<8} {r['reading']:<38} -> {r['refers_to']}")

    # ---- §3.8 ------------------------------------------------------------
    section("§3.8  Post-cutoff corpora")
    run("bin/tally-postcutoff.py")

    # ---- §3.10 -----------------------------------------------------------
    # The second campaign has its own two scripts: the analysis its protocol
    # fixed before the runs, and the descriptive figures written after them.
    section("§3.10  Second campaign: the analysis fixed by its protocol")
    run("-B", "bin/analyze-campaign2.py")
    section("§3.10  Second campaign: descriptive figures")
    run("-B", "bin/describe-campaign2.py")

    # ---- §3.11 -----------------------------------------------------------
    section("§3.11  Third campaign: the analysis fixed by its protocol")
    run("-B", "bin/analyze-campaign3.py")
    section("§3.11  Third campaign: mutation score and coverage, measured afterwards with PIT")
    run("-B", "bin/analyze-mutation-campaign3.py")
    section("§3.11  Third campaign: descriptive figures")
    run("-B", "bin/describe-campaign3.py")

    # ---- §3.12 -----------------------------------------------------------
    section("§3.12  Fourth campaign: the analysis fixed by its protocol")
    run("-B", "bin/analyze-campaign4.py")
    section("§3.12  Fourth campaign: descriptive figures")
    run("-B", "bin/describe-campaign4.py")

    # ---- §3.13 -----------------------------------------------------------
    section("§3.13  Fifth campaign: the analysis fixed by its protocol")
    run("-B", "bin/analyze-campaign5.py")
    section("§3.13  Fifth campaign: descriptive figures")
    run("-B", "bin/describe-campaign5.py")

    # ---- §3.14 -----------------------------------------------------------
    section("§3.14  Sixth campaign: the analysis fixed by its protocol")
    run("-B", "bin/analyze-campaign6.py")
    section("§3.14  Sixth campaign: descriptive figures")
    run("-B", "bin/describe-campaign6.py")

    # ---- §3.15 -----------------------------------------------------------
    section("§3.15  Seventh campaign: the analysis fixed by its protocol")
    run("-B", "bin/analyze-campaign7.py")
    section("§3.15  Seventh campaign: descriptive figures")
    run("-B", "bin/describe-campaign7.py")

    # ---- §3.16 -----------------------------------------------------------
    section("§3.16  Eighth campaign: the analysis fixed by its protocol")
    run("-B", "bin/analyze-campaign8.py")
    section("§3.16  Eighth campaign: descriptive figures")
    run("-B", "bin/describe-campaign8.py")

    # ---- §3.17 -----------------------------------------------------------
    section("§3.17  Ninth campaign: the analysis fixed by its protocol")
    run("-B", "bin/analyze-campaign9.py")
    section("§3.17  Ninth campaign: descriptive figures")
    run("-B", "bin/describe-campaign9.py")

    # ---- §3.18 -----------------------------------------------------------
    section("§3.18  Tenth campaign: the analysis fixed by its protocol")
    run("-B", "bin/analyze-campaign10.py")
    section("§3.18  Tenth campaign: descriptive figures")
    run("-B", "bin/describe-campaign10.py")


if __name__ == "__main__":
    main()
