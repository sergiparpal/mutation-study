#!/usr/bin/env python3
"""
Descriptive figures of the eighth campaign, as quoted in the write-up.

None of this is a test, and the eighth campaign fixed none. The estimate that
its protocol fixes, and what it says, are printed by bin/analyze-campaign8.py,
which was committed with the protocol before the runs. This script was
written after the analysis, on 2 December 2026. It adds what a reader needs to
follow the result subject by subject:

- when the runs were made; their turns and cost; the runs that reached the
  limit of turns; the tests left out at acceptance;
- where the agent looked: the suites that test a class the fix modifies, and
  those whose tests execute one, with their figures;
- the bugs the closing messages name, by the class they name (closing-p8.txt);
- the p8 findings, by the class of the test, and the suites with findings
  whose run ended with no message;
- p8 beside f6 on f6's seven detections, and beside m4, m5 and m6, the arm
  shown the repair run three times;
- some counts from the transcripts: calls the harness refused, commands that
  call curl or wget, runs that see the folder the CLI's sandbox mounts in the
  working copy;
- mutation score as means over suites, beside f6's.

It reads only files already in data/campaign8, the fourth to sixth
campaigns' verdicts and mutation tables, and the fourth campaign's subject
records. It takes the definitions of bin/analyze-campaign8.py and the
transcript reader of bin/audit-campaign8.py by importing them.

Usage: ./bin/describe-campaign8.py        (from anywhere in the repository)
"""

import collections
import importlib.util
import json
import lzma
import os
import re
import statistics
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C8 = os.path.join(ROOT, "data", "campaign8")
RECORDS = os.path.join(ROOT, "data", "campaign4", "subjects")
ARM = "p8"
NETWORK = re.compile(r"(?<![\w.-])(?:curl|wget)\b")


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "bin", filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


A = load("analysis8", "analyze-campaign8.py")
AUDIT = load("audit8", "audit-campaign8.py")


def section(title):
    print()
    print(title)
    print("-" * len(title))


def simple(fq):
    return fq.rsplit(".", 1)[-1]


def base(tag):
    return os.path.join(C8, f"runs-{ARM}", tag)


def closing_words():
    """{subject: the words of its closing-p8.txt line}. A data line is read whole."""
    out = {}
    for line in open(os.path.join(C8, "closing-p8.txt")):
        if line.lstrip().startswith("#"):
            continue
        parts = line.split(None, 3)
        if len(parts) == 4 and parts[0] == ARM:
            out[parts[1]] = parts[3].strip()
    return out


def turns_of(path):
    """The run's turns, summed over the result events of its transcript."""
    return sum(obj.get("num_turns") or 0 for obj in AUDIT.read_stream(path) if obj.get("type") == "result")


def runs(data):
    section("Runs")
    turns, cost, started, finished, limit, over = [], [], [], [], [], []
    left = total = with_left = 0
    for t in data.tags:
        r = json.load(open(base(t) + ".json"))
        m = json.load(open(base(t) + ".meta.json"))
        n = turns_of(base(t) + ".stream.jsonl.xz")
        turns.append(n)
        cost.append(r["total_cost_usd"])
        started.append(m["started"])
        finished.append(m["finished"])
        status = A.status_of(C8, t)
        if r.get("subtype") != "success":
            limit.append((t, r.get("subtype"), status, bool((r.get("result") or "").strip())))
        elif n > m["max_turns"]:
            over.append((t, n))
        if os.path.exists(base(t) + ".pruned"):
            a, b = (int(x) for x in open(base(t) + ".pruned").read().split()[:2])
            left += a
            total += b
            with_left += a > 0
    suites = sum(1 for t in data.tags if A.status_of(C8, t) == "ok")
    print(f"  {ARM}: {suites} suites, {total} tests, {left} left out at acceptance "
          f"({100 * left / total:.1f}%), in {with_left} suites")
    print(f"      turns a run: mean {statistics.mean(turns):.1f}, median {statistics.median(turns)}, "
          f"fewest {min(turns)}, most {max(turns)}")
    print(f"      cost: ${sum(cost):.2f}, ${statistics.mean(cost):.2f} a run, median ${statistics.median(cost):.2f}, "
          f"most ${max(cost):.2f}")
    print(f"      runs that did not end by the agent's decision: {len(limit)}")
    for t, subtype, status, said in limit:
        print(f"          {t:<24} {subtype}; {'a suite' if status == 'ok' else status}; "
              f"closing message {'written' if said else 'empty'}")
    print(f"      runs that ended by the agent's decision after more than 50 turns: {len(over)} — "
          + ", ".join(f"{t} ({n})" for t, n in over))
    print(f"      first start {min(started)}, last finish {max(finished)}")


def looked(data):
    section("Where the agent looked")
    keys = data.with_verdict(data.tags)
    tests = [t for t in keys if data.tests_fixed(t)]
    print(f"  suites that test a class the fix modifies: {len(tests)} of {len(keys)}")
    for t in tests:
        fixed = set(data.classes.get(t) or [])
        named = [simple(fq) for fq, ok in data.tested[t] if ok and fq in fixed]
        r = data.verdicts[(ARM, t)]
        mu = data.mutation.get((ARM, t)) or {}
        print(f"      {t:<24} {', '.join(named):<24} detection {r['detection']}; findings {r['keys_left_out'] or 0}; "
              f"closing message {data.closing.get(t, 'names no bug')}; "
              f"mutants {mu.get('detected')}/{mu.get('generated')}, lines {mu.get('lines_covered')}/{mu.get('lines_total')}")
    reach = [t for t in keys if data.executes_fixed(t)]
    print(f"  suites whose tests execute a class the fix modifies: {len(reach)} of "
          f"{sum(1 for t in keys if data.executes_fixed(t) is not None)} with a figure; "
          f"{sum(1 for t in reach if data.tests_fixed(t))} of them test it")
    for t in sorted(reach, key=lambda t: -int(data.mutation[(ARM, t)]["lines_covered"])):
        mu = data.mutation[(ARM, t)]
        print(f"      {t:<24} {' '.join(simple(c) for c in data.classes.get(t) or []):<28} "
              f"lines {mu['lines_covered']:>4}/{mu['lines_total']:<5} mutants {mu['detected']:>4}/{mu['generated']:<5} "
              f"{'tests it' if data.tests_fixed(t) else 'through other classes'}")
    every = collections.Counter(simple(fq) for t in data.tested for fq, ok in data.tested[t] if ok)
    print(f"  distinct classes tested across the runs: {len(every)}; tested in one run only: "
          f"{sum(1 for n in every.values() if n == 1)}")
    by_project = collections.Counter()
    for t in keys:
        by_project[(data.info[t]["project"], bool(data.tests_fixed(t)))] += 1
    for p in sorted({p for p, _ in by_project}):
        print(f"      {p:<13} suites {by_project[(p, True)] + by_project[(p, False)]:>3}; "
              f"testing a class the fix modifies {by_project[(p, True)]}")


def named(data, words):
    section("The bugs the closing messages name, by the class named")
    print(f"  runs whose message names a test as showing a bug: {len(words)}; "
          + ", ".join(f"{k} {v}" for k, v in sorted(collections.Counter(data.closing.values()).items())))
    runs_of = collections.defaultdict(list)
    for t, w in words.items():
        classes = sorted({simple(fq) for fq, ok in data.tested.get(t, []) if ok
                          and re.search(r"\b" + re.escape(simple(fq)) + r"\b", w)})
        for c in classes or ["(a class it does not test)"]:
            runs_of[c].append(t)
    for c, ts in sorted(runs_of.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        print(f"      {c:<26} {len(ts):>2} runs: " + ", ".join(ts))


def findings(data):
    section("The p8 findings")
    rows = {t: data.verdicts[(ARM, t)] for t in data.tags if (ARM, t) in data.verdicts}
    pruned = collections.Counter()
    for t in rows:
        path = base(t) + ".excluded"
        for line in open(path) if os.path.exists(path) else []:
            if line.strip():
                pruned[simple(line.strip().split("#")[0])] += 1
    print(f"  findings: {sum(pruned.values())}, by the test class they are in:")
    for c, n in pruned.most_common():
        print(f"      {c:<34} {n}")
    silent = [t for t, r in rows.items() if int(r["keys_left_out"] or 0) > 0 and t not in data.closing]
    print(f"  suites with findings whose message names no test: {len(silent)} — " + ", ".join(silent))


def beside(data):
    section("p8 beside f6 and beside the arm shown the repair")
    four = A.read_csv(os.path.join(ROOT, "data", "campaign4", "results", "verdicts.csv"))
    fifth = A.read_csv(os.path.join(ROOT, "data", "campaign5", "results", "verdicts.csv"))
    sixth = A.read_csv(os.path.join(ROOT, "data", "campaign6", "results", "verdicts.csv"))
    for t in [t for t in data.tags if (sixth.get(("f6", t)) or {}).get("detection") == "Fail"]:
        tested = ", ".join(simple(fq) for fq, ok in data.tested.get(t, []) if ok)
        print(f"  f6 detects {t:<24} fix {', '.join(simple(c) for c in data.classes.get(t) or [])}; "
              f"p8 tested {tested}")
    keys = [t for t in data.with_verdict(data.tags)
            if all((d.get((a, t)) or {}).get(f) in ("Pass", "Fail")
                   for d, a, f in ((four, "m4", "verdict"), (fifth, "m5", "verdict"), (sixth, "m6", "detection")))]
    k = collections.Counter(sum((d[(a, t)][f] == "Fail")
                                for d, a, f in ((four, "m4", "verdict"), (fifth, "m5", "verdict"), (sixth, "m6", "detection")))
                            for t in keys)
    print(f"  subjects with a verdict in p8, m4, m5 and m6: {len(keys)}; detected by "
          + ", ".join(f"{n} of the m runs: {k[n]}" for n in range(4)))


def transcripts(data):
    section("From the transcripts")
    refused = with_refusal = folder = files = 0
    network = []
    for t in data.tags:
        path = base(t) + ".stream.jsonl.xz"
        _, commands, _, _, results, n = AUDIT.transcript(path)
        refused += n
        with_refusal += n > 0
        for tool_id, command in commands:
            if NETWORK.search(command):
                network.append((t, " ".join(command.split())[:90], " ".join((results.get(tool_id) or "").split())[:90]))
        text = lzma.open(path, "rt", errors="replace").read()
        has_files = ".claude/loop.md" in text or ".claude/skills" in text
        files += has_files
        folder += has_files or ".claude/.cc-writes" in text
    print(f"  calls the harness refused {refused}, in {with_refusal} runs")
    print(f"  commands that call curl or wget: {len(network)}")
    for t, command, result in network:
        print(f"      {t}: {command}")
        print(f"          result: {result}")
    print(f"  runs in which the transcript shows the .claude folder the sandbox mounts in the working copy: "
          f"{folder}, {files} of them with the files in it")


def mutation(data):
    section("Mutation score (bin/mutation-campaign8.sh) as means over suites, beside f6")
    six = A.read_csv(os.path.join(ROOT, "data", "campaign6", "mutation", "mutation.csv"))
    keys = [t for t in data.with_verdict(data.tags) if data.scored(t)]

    def score(r):
        return int(r["detected"]) / int(r["generated"])
    print(f"  p8: mean over {len(keys)} suites {100 * statistics.mean(score(data.mutation[(ARM, t)]) for t in keys):.1f}%; "
          f"suites that detect no mutant {sum(1 for t in keys if int(data.mutation[(ARM, t)]['detected']) == 0)}")
    both = [t for t in keys if A.scored(six, "f6", t)]
    p = [score(data.mutation[(ARM, t)]) for t in both]
    f = [score(six[("f6", t)]) for t in both]
    print(f"  on the {len(both)} subjects with a figure in f6 too: p8 mean {100 * statistics.mean(p):.1f}%, "
          f"f6 mean {100 * statistics.mean(f):.1f}%; f6 higher on {sum(b > a for a, b in zip(p, f))}, "
          f"p8 higher on {sum(a > b for a, b in zip(p, f))}, equal on {sum(a == b for a, b in zip(p, f))}")


def main():
    data = A.Data(C8)
    words = closing_words()
    print(f"Eighth campaign, descriptive figures: {len(data.tags)} subjects, arm {ARM}")
    runs(data)
    looked(data)
    named(data, words)
    findings(data)
    beside(data)
    transcripts(data)
    mutation(data)


if __name__ == "__main__":
    main()
