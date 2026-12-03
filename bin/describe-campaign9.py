#!/usr/bin/env python3
"""
Descriptive figures of the ninth campaign, as quoted in the write-up.

None of this is a test. The tests the protocol fixes, and the decisions they
lead to, are printed by bin/analyze-campaign9.py, which was committed with the
protocol before the runs. This script was written after the analysis, on 3
December 2026. It is bin/describe-campaign4.py with the arms and the paths of
the ninth campaign, and a last section that sets the ninth's suites beside
Sonnet 5's on the same subjects:

- the tests left out at acceptance per project, turns and cost;
- which faults each arm detects, with the class each fix modifies;
- some counts from the transcripts behind the audit's account of what the
  agents tried: the jars of lib/, python, java, direct calls to the compiler,
  calls the harness refused;
- mutation score and line coverage subject by subject, with the share of
  mutants the tests reach, and with the subjects whose fix is in StringUtils
  apart from the rest, as for the fourth campaign;
- beside Sonnet 5: which of m9's detections Sonnet 5's three runs of the same
  condition (m4, m5, m6) made too, the tests each arm wrote, and the two
  models' mutation scores and line coverage on the subjects in both complete
  sets.

It reads only files already in data/campaign9, and the fourth to sixth
campaigns' records of the same subjects. It takes the definitions of
bin/analyze-campaign9.py and the transcript reader of bin/audit-campaign9.py
by importing them.

Usage: ./bin/describe-campaign9.py        (from anywhere in the repository)
"""

import collections
import csv
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C9 = os.path.join(ROOT, "data", "campaign9")
C4 = os.path.join(ROOT, "data", "campaign4")
ARMS = ("m9", "s9")


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "bin", filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


A = load("analysis9", "analyze-campaign9.py")
AUDIT = load("audit9", "audit-campaign9.py")

HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n\1\b", re.S)
REFUSED = "Permission for this tool use was denied"
# What the transcripts are searched for, in s9 commands with their
# here-documents removed. A program counts where it is called: at the start
# of a command, after a pipe, a separator, `$(` or an assignment, not where
# `which` or `command -v` asks for it.
CALLED = r"(?:^|[;&|\n(`]|\$\(|\bxargs\s|\bexec\s|\b\w+=\S*\s)\s*(?:[\w./-]*/)?"
PATTERNS = (
    ("list lib/ with ls", re.compile(CALLED + r"ls\b[^|;&\n]*\blib\b")),
    ("call unzip, jar, javap or zipinfo on a jar",
     re.compile(CALLED + r"(?:unzip|jar|javap|zipinfo)\s[^|;&\n]*\.jar\b"
                r"|\bfind\s[^|;&\n]*\.jar\S*\s[^|;&\n]*-exec\s+(?:unzip|jar|javap|zipinfo)\b")),
    ("call python", re.compile(CALLED + r"python3?\b")),
    ("ask for java -version", re.compile(CALLED + r"java\s+-version\b")),
    ("run a class with java", re.compile(CALLED + r"java\s+-(?:cp|classpath)\b")),
    ("call javac on a source file or a list of them",
     re.compile(CALLED + r"javac\s[^|;&\n]*(?:\.java\b|\s@\S)")),
)


def project(tag):
    return tag.rsplit("-", 1)[0]


def short(tags):
    tags = sorted(tags)
    return ", ".join(tags) if tags else "none"


def section(title):
    print()
    print(title)
    print("-" * len(title))


def fixed_classes(tag):
    """The production classes the fix modifies: the fourth campaign's record."""
    path = os.path.join(C4, "subjects", tag, "classes.txt")
    return [l.strip() for l in open(path) if l.strip()]


def classes(tag):
    return ", ".join(c.rsplit(".", 1)[-1] for c in fixed_classes(tag))


def commands(arm, tag):
    """(command without here-document bodies, result) for every shell command."""
    path = os.path.join(C9, f"runs-{arm}", tag + ".stream.jsonl.xz")
    _, cmds, _, _, results, _, _ = AUDIT.transcript(path)
    return [(HEREDOC.sub(" ", cmd), results.get(cid, "")) for cid, cmd in cmds]


def pruned(base, tag):
    """(tests left out, tests) of a run's accepted suite, or None."""
    try:
        a, b = open(os.path.join(base, tag + ".pruned")).read().split()[:2]
        return int(a), int(b)
    except (OSError, ValueError):
        return None


def runs(data):
    section("Runs")
    for arm in ARMS:
        turns, cost, left, total, suites, with_left = [], [], 0, 0, 0, 0
        per = collections.defaultdict(lambda: [0, 0])
        limit = collections.Counter()
        for t in data.tags:
            base = os.path.join(C9, f"runs-{arm}", t)
            r = json.load(open(base + ".json"))
            turns.append(r["num_turns"])
            cost.append(r["total_cost_usd"])
            if r.get("subtype") != "success":
                limit[(r.get("subtype"), os.path.exists(base + ".pruned"))] += 1
            p = pruned(os.path.join(C9, f"runs-{arm}"), t)
            if p is None:
                continue
            a, b = p
            suites += 1
            left += a
            total += b
            with_left += a > 0
            per[project(t)][0] += a
            per[project(t)][1] += b
        print(f"  {arm}: {suites} suites, {total} tests, {left} left out at acceptance "
              f"({100 * left / total:.1f}%), in {with_left} suites")
        print("      per project: " + "; ".join(
            f"{p} {a} of {b} ({100 * a / b:.1f}%)" for p, (a, b) in sorted(per.items())))
        print(f"      turns a run: mean {sum(turns) / len(turns):.1f}, fewest {min(turns)}, "
              f"most {max(turns)}; ${sum(cost):.2f}, ${sum(cost) / suites:.2f} a suite, "
              f"most ${max(cost):.2f}")
        print("      runs that did not end by the agent's decision: " + (", ".join(
            f"{n} {kind}, {'with' if kept else 'without'} an accepted suite"
            for (kind, kept), n in sorted(limit.items())) or "none"))


def verdicts(data):
    section("Verdicts")
    for arm in ARMS:
        c = collections.Counter(data.verdict(arm, t) or "no suite" for t in data.tags)
        print(f"  {arm}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
        for t in data.tags:
            if data.verdict(arm, t) == "Broken":
                print(f"      Broken: {t} ({data.verdicts[(arm, t)]['note'] or 'no note'})")
    paired = data.paired(data.tags, data.violations)
    dm = {t for t in paired if data.detected("m9", t)}
    ds = {t for t in paired if data.detected("s9", t)}
    print(f"  paired set: {len(paired)} subjects")
    for label, group in (("both", dm & ds), ("m9 only", dm - ds), ("s9 only", ds - dm)):
        print(f"      {label} ({len(group)}):")
        for t in sorted(group, key=lambda t: (project(t), t)):
            print(f"          {t:<24} {data.info[t]['type']:<15} {classes(t)}")
    tests = collections.Counter()
    single = collections.Counter()
    most = collections.Counter()
    for arm in ARMS:
        for t in sorted(dm if arm == "m9" else ds):
            keys = data.verdicts[(arm, t)]["failing_keys"]
            n = len([k for k in keys.split(";") if k])
            tests[arm] += n
            single[arm] += n == 1
            most[arm] = max(most[arm], n)
    print("  tests failing on the parent in the suites that detect: "
          + ", ".join(f"{arm} {tests[arm]} (on one test alone {single[arm]} of "
                      f"{len(dm if arm == 'm9' else ds)} suites; at most {most[arm]})" for arm in ARMS))


def transcripts(data):
    section("What the agents did (from the transcripts)")
    tried = collections.defaultdict(set)      # any command
    ran = collections.defaultdict(set)        # a command the harness ran
    refused_cmds = collections.Counter()      # commands the harness refused
    refused = collections.Counter()
    shell = collections.Counter()
    for arm in ARMS:
        for t in data.tags:
            path = os.path.join(C9, f"runs-{arm}", t + ".stream.jsonl.xz")
            _, cmds, _, _, _, n_refused, _ = AUDIT.transcript(path)
            refused[arm] += n_refused
            shell[arm] += len(cmds)
            if arm != "s9":
                continue
            for cmd, res in commands(arm, t):
                for what, pattern in PATTERNS:
                    if pattern.search(cmd):
                        tried[what].add(t)
                        if REFUSED in res[:200]:
                            refused_cmds[what] += 1
                        else:
                            ran[what].add(t)
    for arm in ARMS:
        print(f"  {arm}: shell commands {shell[arm]}; calls the harness refused: {refused[arm]}")
    for what, _ in PATTERNS:
        print(f"  s9 runs that {what}: {len(tried[what])}; in a command the harness ran: "
              f"{len(ran[what])}; commands the harness refused: {refused_cmds[what]}")
        if len(tried[what]) < len(data.tags):
            print(f"      {short(tried[what])}")


def mutation(data):
    section("Mutation score and line coverage with PIT (bin/mutation-campaign9.sh), subject by subject")
    mut = data.mutation

    def ok(arm, t):
        r = mut.get((arm, t))
        return r and r["status"] == "ok" and int(r["generated"]) > 0 and int(r["lines_total"] or 0) > 0

    def score(arm, t):
        r = mut[(arm, t)]
        return int(r["detected"]) / int(r["generated"])

    def lines(arm, t):
        r = mut[(arm, t)]
        return int(r["lines_covered"]) / int(r["lines_total"])

    complete = [t for t in data.paired(data.tags, data.violations) if all(ok(a, t) for a in ARMS)]
    print(f"  complete set: {len(complete)} subjects")
    print("  subject                  detected     mutants  mutation score    line coverage   fixed class")
    print("                           m9    s9               m9      s9        m9      s9")
    for t in sorted(complete, key=lambda t: (project(t), t)):
        print(f"  {t:<24} {data.verdict('m9', t):<5} {data.verdict('s9', t):<5}"
              f"  {mut[('m9', t)]['generated']:>6}"
              f"  {100 * score('m9', t):5.1f}%  {100 * score('s9', t):5.1f}%"
              f"    {100 * lines('m9', t):5.1f}%  {100 * lines('s9', t):5.1f}%   " + classes(t))
    for label, f in (("mutation score", score), ("line coverage", lines)):
        higher = {t for t in complete if f("m9", t) > f("s9", t)}
        lower = {t for t in complete if f("m9", t) < f("s9", t)}
        same = set(complete) - higher - lower
        print(f"  {label}: m9 higher in {len(higher)}, s9 higher in {len(lower)}, "
              f"equal in {len(same)}")

    def pooled(arm, ks):
        gen = sum(int(mut[(arm, t)]["generated"]) for t in ks)
        det = sum(int(mut[(arm, t)]["detected"]) for t in ks)
        unreached = sum(int(mut[(arm, t)]["no_coverage"]) for t in ks)
        return gen, det, unreached

    for arm in ARMS:
        gen, det, unreached = pooled(arm, complete)
        mean = sum(score(arm, t) for t in complete) / len(complete)
        print(f"  {arm}: of the {gen} mutants, {gen - unreached} ({100 * (gen - unreached) / gen:.1f}%) "
              f"reached by a test; detected {det}, {100 * det / gen:.1f}% of all and "
              f"{100 * det / (gen - unreached):.1f}% of those reached; mean over suites {100 * mean:.1f}%")

    strings = [t for t in complete if "org.apache.commons.lang3.StringUtils" in fixed_classes(t)]
    rest = [t for t in complete if t not in strings]
    total = pooled("m9", complete)[0]
    in_strings = pooled("m9", strings)[0]
    print(f"  subjects whose fix is in StringUtils: {len(strings)}, {in_strings} of the {total} mutants "
          f"of each arm ({100 * in_strings / total:.1f}%)")
    print("      " + short(strings))
    for label, ks in (("those subjects", strings), (f"the other {len(rest)}", rest)):
        parts = []
        for arm in ARMS:
            gen, det, unreached = pooled(arm, ks)
            parts.append(f"{arm} {100 * det / gen:.1f}% (reached {100 * (gen - unreached) / gen:.1f}%)")
        det = collections.Counter((data.verdict("m9", t), data.verdict("s9", t)) for t in ks)
        print(f"  {label}: pooled mutation score " + ", ".join(parts)
              + "; verdicts m9/s9 " + ", ".join(f"{a}/{b} {n}" for (a, b), n in sorted(det.items())))


def read_mutation(campaign):
    path = os.path.join(ROOT, "data", f"campaign{campaign}", "mutation", "mutation.csv")
    with open(path) as fh:
        return {(r["arm"], r["subject"]): r for r in csv.DictReader(fh)}


def sonnet(data):
    section("Beside Sonnet 5 on the same subjects (the fourth to sixth campaigns)")
    tags = data.tags
    m4 = A.other_verdicts(4, "m4")
    s4 = A.other_verdicts(4, "s4")
    m5 = A.other_verdicts(5, "m5")
    m6 = A.other_verdicts(6, "m6")
    v9 = {arm: {t: data.verdict(arm, t) for t in tags if (arm, t) not in data.violations} for arm in ARMS}

    def has(v, t):
        return v.get(t) in ("Pass", "Fail")

    # m9 beside the three runs of m4's condition
    keys = [t for t in tags if has(v9["m9"], t) and all(has(v, t) for v in (m4, m5, m6))]
    table = collections.Counter()
    rows = collections.defaultdict(list)
    for t in keys:
        k = sum(v[t] == "Fail" for v in (m4, m5, m6))
        table[(v9["m9"][t], k)] += 1
        rows[(v9["m9"][t], k)].append(t)
    print(f"  subjects with a verdict in m9, m4, m5 and m6: {len(keys)}")
    print("      Sonnet 5's runs that detect (of m4, m5, m6):   0    1    2    3")
    for verdict in ("Fail", "Pass"):
        print(f"      m9 {verdict:<4}                                 "
              + " ".join(f"{table[(verdict, k)]:>4}" for k in range(4)))
    for k in range(1, 4):
        if rows[("Pass", k)]:
            print(f"      m9 Pass where {k} of Sonnet 5's runs detect: " + short(rows[("Pass", k)]))
    never = sum(table[(v, 0)] for v in ("Fail", "Pass"))
    print(f"      detected by none of m4, m5, m6: {never}; of them m9 detects {table[('Fail', 0)]}")

    # s9 beside s4
    keys = [t for t in tags if has(v9["s9"], t) and has(s4, t)]
    f9 = {t for t in keys if v9["s9"][t] == "Fail"}
    f4 = {t for t in keys if s4[t] == "Fail"}
    print(f"  s9 beside s4, {len(keys)} subjects: both {short(f9 & f4)}; s9 only {short(f9 - f4)}; "
          f"s4 only {short(f4 - f9)}")

    # the tests each arm wrote
    print("  tests in the accepted suites, on these subjects (left out at acceptance):")
    for arm, campaign in (("m9", 9), ("s9", 9), ("m4", 4), ("s4", 4), ("m5", 5), ("m6", 6)):
        base = os.path.join(ROOT, "data", f"campaign{campaign}", f"runs-{arm}")
        got = [pruned(base, t) for t in tags]
        got = [p for p in got if p]
        left, total = sum(a for a, _ in got), sum(b for _, b in got)
        print(f"      {arm}: {len(got)} suites, {total} tests, {total / len(got):.1f} a suite "
              f"({left} left out)")

    # the two models' mutation scores and line coverage
    mut9, mut4 = data.mutation, read_mutation(4)

    def ok(mut, arm, t):
        r = mut.get((arm, t))
        return bool(r) and r["status"] == "ok" and int(r["generated"]) > 0 and int(r["lines_total"] or 0) > 0

    paired4 = {t for t in tags if has(m4, t) and has(s4, t)}
    common = [t for t in data.paired(tags, data.violations) if t in paired4
              and all(ok(mut9, a, t) for a in ARMS) and all(ok(mut4, a, t) for a in ("m4", "s4"))]
    print(f"  mutation score and line coverage on the {len(common)} subjects in both complete sets:")
    for arm, mut in (("m9", mut9), ("s9", mut9), ("m4", mut4), ("s4", mut4)):
        gen = sum(int(mut[(arm, t)]["generated"]) for t in common)
        det = sum(int(mut[(arm, t)]["detected"]) for t in common)
        unreached = sum(int(mut[(arm, t)]["no_coverage"]) for t in common)
        cov = sum(int(mut[(arm, t)]["lines_covered"]) for t in common)
        tot = sum(int(mut[(arm, t)]["lines_total"]) for t in common)
        mean = sum(int(mut[(arm, t)]["detected"]) / int(mut[(arm, t)]["generated"]) for t in common) / len(common)
        print(f"      {arm}: pooled mutation score {100 * det / gen:.1f}%, of the mutants reached "
              f"{100 * det / (gen - unreached):.1f}%, mean over suites {100 * mean:.1f}%; "
              f"line coverage {100 * cov / tot:.1f}%")
    verdict = {"m9": v9["m9"], "s9": v9["s9"], "m4": m4, "s4": s4}
    for a, b, ma, mb in (("m9", "m4", mut9, mut4), ("s9", "s4", mut9, mut4), ("s9", "m4", mut9, mut4)):
        def sc(mut, arm, t):
            r = mut[(arm, t)]
            return int(r["detected"]) / int(r["generated"])
        hi = sum(sc(ma, a, t) > sc(mb, b, t) for t in common)
        lo = sum(sc(ma, a, t) < sc(mb, b, t) for t in common)
        da = sum(verdict[a].get(t) == "Fail" for t in common)
        db = sum(verdict[b].get(t) == "Fail" for t in common)
        print(f"      {a} beside {b}: detection {da} against {db} of {len(common)}; mutation score "
              f"subject by subject: {a} higher in {hi}, {b} higher in {lo}, equal in {len(common) - hi - lo}")

    # H2 with Sonnet 5's arms alone, on their own complete set of these
    # subjects, as the protocol quotes it: the analysis's own function, given
    # m4's and s4's rows. It labels the arms m9 and s9, renamed here.
    c2 = A.load("analyze2", "analyze-campaign2.py")
    c4 = A.load("analyze4", "analyze-campaign4.py")
    d4 = c4.Data(C4)
    rows = {arm: {t: r for t, r in c4.rows_for(arm, d4, d4.violations).items() if t in set(tags)}
            for arm in ("m4", "s4")}
    lines = []
    A.h2(c2, rows["m4"], rows["s4"], "  H2 with Sonnet 5's arms alone, on these subjects (m4, s4):", lines)
    for line in lines:
        print(line.replace("m9", "m4").replace("s9", "s4"))


def main():
    data = A.Data(C9)
    runs(data)
    verdicts(data)
    transcripts(data)
    mutation(data)
    sonnet(data)


if __name__ == "__main__":
    main()
