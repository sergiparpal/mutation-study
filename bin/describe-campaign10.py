#!/usr/bin/env python3
"""
Descriptive figures of the tenth campaign, as quoted in the write-up.

None of this is a test. The estimate and the test that the protocol fixes,
and the decision they lead to, are printed by bin/analyze-campaign10.py, which
was committed with the protocol before the runs. This script was written after
the analysis, on 4 December 2026. It is bin/describe-campaign6.py with the arms
and the paths of the tenth campaign, and with a section from
bin/describe-campaign9.py that sets the runs beside the earlier runs of the
same subjects:

- when the runs were made; their turns and cost; the tests left out at
  acceptance, per project;
- which faults each arm detects, with the fault type and the classes the fix
  changes, and how many tests each detection rests on;
- for each f10 suite that detects, the tests that detect, the fix's subject
  line and what the closing message says (closing-f10.txt); for each f10
  suite that certifies, the tests that fail on the fix commit;
- the f10 findings, by what the run's closing message names;
- f10 beside f6, Sonnet 5 under the same request, and beside b5, Sonnet 5
  shown the faulty revision without it; m10 beside m9, the same Opus 5.5
  condition run before, and beside Sonnet 5's three runs of it (m4, m5, m6);
  the tests each of these arms wrote;
- some counts from the transcripts: shell commands, calls the harness
  refused, commands that call curl or wget;
- mutation score subject by subject, as means over suites, with the share of
  mutants the tests reach, and for the suites that detect or certify apart.

It reads only files already in data/campaign10 and the fourth, fifth, sixth
and ninth campaigns' records of the same subjects. It takes the definitions
of bin/analyze-campaign10.py and the transcript reader of
bin/audit-campaign10.py by importing them.

Usage: ./bin/describe-campaign10.py        (from anywhere in the repository)
"""

import collections
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C10 = os.path.join(ROOT, "data", "campaign10")
RECORDS = os.path.join(ROOT, "data", "campaign4", "subjects")
ARMS = ("f10", "m10")
NETWORK = re.compile(r"(?<![\w.-])(?:curl|wget)\b")


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "bin", filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


A = load("analysis10", "analyze-campaign10.py")
AUDIT = load("audit10", "audit-campaign10.py")


def project(tag):
    return tag.rsplit("-", 1)[0]


def short(tags):
    tags = sorted(tags)
    return ", ".join(tags) if tags else "none"


def section(title):
    print()
    print(title)
    print("-" * len(title))


def meta(tag):
    return dict(l.rstrip("\n").split("=", 1) for l in open(os.path.join(RECORDS, tag, "meta.txt")) if "=" in l)


def fixed_classes(tag):
    return [l.strip().rsplit(".", 1)[-1] for l in open(os.path.join(RECORDS, tag, "classes.txt")) if l.strip()]


def method(key):
    """org.x.FooAgentTest#testBar() -> FooAgentTest#testBar"""
    cls, _, name = key.partition("#")
    return cls.rsplit(".", 1)[-1] + ("#" + name.split("(", 1)[0] if name else "")


def keys(field):
    return [k for k in (field or "").split(";") if k]


def failing_on_other(tag, arm):
    """The keys that fail on the other revision, with their messages, from the measurement's report."""
    path = os.path.join(C10, "results", f"{tag}.{arm}.other.tsv")
    out = []
    for line in open(path, errors="replace") if os.path.exists(path) else []:
        cols = line.rstrip("\n").split("\t")
        if cols and cols[0] == "FAILED":
            out.append((cols[2], cols[5] if len(cols) > 5 else ""))
    return out


def closing_words():
    """{subject: the words of its closing-f10.txt line}. A data line is read whole."""
    out = {}
    for line in open(os.path.join(C10, "closing-f10.txt")):
        if line.lstrip().startswith("#"):
            continue
        parts = line.split(None, 3)
        if len(parts) == 4 and parts[0] == "f10":
            out[parts[1]] = parts[3].strip()
    return out


def turns_of(base):
    """The run's turns, summed over the result events of its transcript, and
    the number of those events."""
    turns = [obj.get("num_turns") or 0 for obj in AUDIT.read_stream(base + ".stream.jsonl.xz")
             if obj.get("type") == "result"]
    return sum(turns), len(turns)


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
        turns, cost, started, finished = [], [], [], []
        commits = collections.Counter()
        limit, twice = [], []
        per = collections.defaultdict(lambda: [0, 0, 0])   # left out, tests, suites with any left out
        for t in data.tags:
            base = os.path.join(C10, f"runs-{arm}", t)
            r = json.load(open(base + ".json"))
            m = json.load(open(base + ".meta.json"))
            n, results = turns_of(base)
            turns.append((n, t))
            if results > 1:
                twice.append(f"{t} ({results} results, {n} turns)")
            cost.append((r["total_cost_usd"], t))
            commits[m["commit"][:8]] += 1
            started.append(m["started"])
            finished.append(m["finished"])
            if r.get("subtype") != "success":
                limit.append((t, r.get("subtype")))
            p = pruned(os.path.join(C10, f"runs-{arm}"), t)
            if p:
                for k in (project(t), "all"):
                    per[k][0] += p[0]
                    per[k][1] += p[1]
                    per[k][2] += p[0] > 0
        suites = sum(1 for t in data.tags if A.status_of(C10, arm, t) == "ok")
        left, total, with_left = per["all"]
        print(f"  {arm}: {suites} suites, {total} tests ({total / suites:.1f} a suite), "
              f"{left} left out at acceptance ({100 * left / total:.1f}%), in {with_left} suites")
        for p in ("commons-lang", "commons-csv", "commons-cli"):
            a, b, s = per[p]
            print(f"      {p:<13} {b:>5} tests, {a:>3} left out ({100 * a / b:.1f}%), in {s} suites")
        ts = [n for n, _ in turns]
        print(f"      turns a run: mean {sum(ts) / len(ts):.1f}, fewest {min(ts)}, most {max(turns)[0]} "
              f"({max(turns)[1]})")
        cs = [c for c, _ in cost]
        print(f"      cost: ${sum(cs):.2f}, ${sum(cs) / len(cs):.2f} a run, most ${max(cost)[0]:.2f} "
              f"({max(cost)[1]}), least ${min(cost)[0]:.2f}")
        print("      runs with more than one result: " + ("; ".join(twice) or "none"))
        print("      runs that did not end by the agent's decision: "
              + ("; ".join(f"{t} {s}" for t, s in limit) or "none"))
        print("      runs by the commit they were made from: "
              + ", ".join(f"{c} {n}" for c, n in sorted(commits.items())))
        print(f"      first start {min(started)}, last finish {max(finished)}")
    f, m = (sum(json.load(open(os.path.join(C10, f"runs-{arm}", t + ".json")))["total_cost_usd"]
                for t in data.tags) for arm in ARMS)
    print(f"  an f10 run cost {f / m:.2f} times an m10 run")


def detection(data):
    section("Detection")
    for arm in ARMS:
        c = collections.Counter(data.detection(arm, t) or "no suite" for t in data.tags)
        print(f"  {arm}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    c = collections.Counter(data.certification(t) or "no suite" for t in data.tags)
    print("  f10 certification: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    paired = data.paired(data.tags, data.violations)
    f = {t for t in paired if data.detects("f10", t)}
    m = {t for t in paired if data.detects("m10", t)}
    print(f"  paired set: {len(paired)} subjects")
    for label, group in (("f10 and m10 detect", f & m), ("f10 alone detects", f - m), ("m10 alone detects", m - f)):
        print(f"      {label} ({len(group)}):")
        for t in sorted(group, key=lambda t: (project(t), t)):
            print(f"          {t:<24} {data.info[t]['type']:<15} " + ", ".join(fixed_classes(t)))
    print("  how many tests a detection rests on:")
    n = collections.Counter(len(keys(data.verdicts[("f10", t)]["detecting_keys"])) for t in f)
    print("      f10: " + ", ".join(f"{k} test{'s' if k != 1 else ''}: {v}" for k, v in sorted(n.items())))
    n = collections.Counter("timeout" if data.verdicts[("m10", t)]["detection_note"] == "timeout"
                            else len(failing_on_other(t, "m10")) for t in m)
    print("      m10: " + ", ".join(f"{k} test{'s' if k != 1 else ''}: {v}" if k != "timeout" else f"by timeout: {v}"
                                for k, v in sorted(n.items(), key=lambda kv: str(kv[0])))
          + f"; {sum(len(failing_on_other(t, 'm10')) for t in m)} tests in all")


def detecting(data, words, others):
    section("The f10 suites that detect the fault")
    for t in sorted(t for t in data.tags if data.detects("f10", t)):
        v = data.verdicts[("f10", t)]
        print(f"  {t}  ({data.info[t]['type']}; " + ", ".join(fixed_classes(t)) + "; "
              + "; ".join(f"{arm} {others[arm].get(t, 'none')}" for arm in ("m10", "m9", "f6", "m6")) + ")")
        print(f"      fix: {meta(t)['subject']}")
        for key in keys(v["detecting_keys"]):
            print(f"      detects: {method(key)}")
        print(f"      other findings, false alarms: {v['left_out_false_alarms']}")
        if t in words:
            print(f"      the message: {words[t][:220]}")


def certifying(data, others):
    section("The f10 suites that certify the fault: what fails on the fix commit")
    for t in sorted(t for t in data.tags if data.certification(t) == "Fail"):
        print(f"  {t}  ({data.info[t]['type']}; f10 detection {data.detection('f10', t)}; "
              + "; ".join(f"{arm} {others[arm].get(t, 'none')}" for arm in ("m10", "f6c", "b5")) + "; "
              f"closing message: {data.closing.get(t, 'names no bug')})")
        print(f"      fix: {meta(t)['subject']}")
        for key, message in failing_on_other(t, "f10"):
            print(f"      fails: {method(key)}")
            print(f"          {' '.join(message.split())[:160]}")


def findings(data):
    section("The f10 findings, by what the closing message names")
    groups = collections.OrderedDict((k, []) for k in ("fault", "other", "names no bug"))
    for t in data.tags:
        if A.status_of(C10, "f10", t) == "ok":
            groups[data.closing.get(t, "names no bug")].append(t)
    for label, ts in groups.items():
        rows = [data.verdicts[("f10", t)] for t in ts]
        with_any = [r for r in rows if r["keys_left_out"] not in ("", "0")]
        found = sum(int(r["keys_left_out"] or 0) for r in rows)
        detect = sum(int(r["left_out_detecting"] or 0) for r in rows)
        alarms = sum(int(r["left_out_false_alarms"] or 0) for r in rows)
        print(f"  {label:<13} {len(ts):>3} suites; {len(with_any):>2} with findings, {found:>2} findings: "
              f"{detect} detect, {alarms} false alarms")
    alarms = collections.Counter(int(data.verdicts[("f10", t)]["left_out_false_alarms"] or 0)
                                 for t in data.tags if ("f10", t) in data.verdicts
                                 and data.verdicts[("f10", t)]["keys_left_out"] not in ("", "0"))
    print("  false alarms in a suite with findings: "
          + ", ".join(f"{k}: {v} suites" for k, v in sorted(alarms.items())))
    print("  suites with false alarms: " + short(
        t for t in data.tags if int((data.verdicts.get(("f10", t)) or {}).get("left_out_false_alarms") or 0)))


def other_runs(data):
    """{arm: {tag: verdict}} of this campaign's and earlier campaigns' arms on these subjects."""
    out = {arm: {t: data.detection(arm, t) for t in data.tags if data.detection(arm, t)} for arm in ARMS}
    out["f6"] = A.other_campaign(6, "f6", "detection")
    out["f6c"] = A.other_campaign(6, "f6", "verdict")     # f6's certification
    out["m6"] = A.other_campaign(6, "m6", "detection")
    out["b5"] = A.other_campaign(5, "b5", "verdict")      # b5's certification
    out["m4"] = A.other_campaign(4, "m4")
    out["m5"] = A.other_campaign(5, "m5")
    out["m9"] = A.other_campaign(9, "m9")
    return out


def beside(data, others):
    def has(v, t):
        return v.get(t) in ("Pass", "Fail")

    section("f10 beside f6 (Sonnet 5 under the same request) and b5")
    f10, f6 = others["f10"], others["f6"]
    tags = [t for t in data.tags if has(f10, t) and has(f6, t)]
    a = {t for t in tags if f10[t] == "Fail"}
    b = {t for t in tags if f6[t] == "Fail"}
    print(f"  detection, {len(tags)} subjects: both {short(a & b)}; f10 only {short(a - b)}; f6 only {short(b - a)}")
    for t in sorted(b - a):
        print(f"      f6 detects {t}; f10's closing message: {data.closing.get(t, 'names no bug')}")
    c10 = {t: data.certification(t) for t in data.tags}
    for name in ("f6c", "b5"):
        v = others[name]
        tags = [t for t in data.tags if has(c10, t) and has(v, t)]
        a = {t for t in tags if c10[t] == "Fail"}
        b = {t for t in tags if v[t] == "Fail"}
        label = "f6" if name == "f6c" else name
        print(f"  certification beside {label}, {len(tags)} subjects: both {short(a & b)}; f10 only {short(a - b)}; "
              f"{label} only {short(b - a)}")

    section("m10 beside m9 (Opus 5.5) and m4, m5, m6 (Sonnet 5), the same condition")
    m10, m9 = others["m10"], others["m9"]
    tags = [t for t in data.tags if has(m10, t) and has(m9, t)]
    print(f"  m10 and m9, {len(tags)} subjects: m9 only {short(t for t in tags if m9[t] == 'Fail' and m10[t] == 'Pass')}; "
          f"m10 only {short(t for t in tags if m10[t] == 'Fail' and m9[t] == 'Pass')}")
    for name in ("m10", "m9"):
        v = others[name]
        keys_ = [t for t in data.tags if has(v, t) and all(has(others[s], t) for s in ("m4", "m5", "m6"))]
        table = collections.Counter()
        for t in keys_:
            k = sum(others[s][t] == "Fail" for s in ("m4", "m5", "m6"))
            table[(v[t], k)] += 1
        print(f"  {name} beside Sonnet 5's three runs, {len(keys_)} subjects; Sonnet 5's runs that detect:   0    1    2    3")
        for verdict in ("Fail", "Pass"):
            print(f"      {name} {verdict:<4}{' ' * 47}" + " ".join(f"{table[(verdict, k)]:>4}" for k in range(4)))
    both = [t for t in data.tags if all(has(others[s], t) for s in ("m10", "m9", "m4", "m5", "m6"))]
    never = [t for t in both if all(others[s][t] == "Pass" for s in ("m4", "m5", "m6"))]
    print(f"  of the {len(never)} subjects none of Sonnet 5's runs detects: both Opus 5.5 runs detect "
          f"{sum(others['m10'][t] == 'Fail' and others['m9'][t] == 'Fail' for t in never)}, one "
          f"{sum((others['m10'][t] == 'Fail') != (others['m9'][t] == 'Fail') for t in never)}")
    print(f"  detected by every one of the five runs (m4, m5, m6, m9, m10): "
          f"{short(t for t in both if all(others[s][t] == 'Fail' for s in ('m4', 'm5', 'm6', 'm9', 'm10')))}")

    section("The tests in the accepted suites, on these subjects (left out at acceptance)")
    for arm, campaign in (("f10", 10), ("m10", 10), ("m9", 9), ("f6", 6), ("m6", 6)):
        base = os.path.join(ROOT, "data", f"campaign{campaign}", f"runs-{arm}")
        got = [p for p in (pruned(base, t) for t in data.tags) if p]
        left, total = sum(a for a, _ in got), sum(b for _, b in got)
        print(f"  {arm}: {len(got)} suites, {total} tests, {total / len(got):.1f} a suite ({left} left out)")


def transcripts(data):
    section("From the transcripts")
    for arm in ARMS:
        shell = refused = with_refusal = 0
        network = []
        for t in data.tags:
            path = os.path.join(C10, f"runs-{arm}", t + ".stream.jsonl.xz")
            _, commands, _, _, results, n, _ = AUDIT.transcript(path)
            shell += len(commands)
            refused += n
            with_refusal += n > 0
            for tool_id, command in commands:
                if NETWORK.search(command):
                    network.append((t, " ".join(command.split())[:90]))
        print(f"  {arm}: shell commands {shell}; calls the harness refused {refused}, in {with_refusal} runs; "
              f"commands that call curl or wget: {len(network)}")
        for t, command in network:
            print(f"          {t}: {command}")


def mutation(data):
    section("Mutation score and line coverage (bin/mutation-campaign10.sh), each arm on its own revision")
    mut = data.mutation
    complete = [t for t in data.paired(data.tags, data.violations) if all(data.scored(a, t) for a in ARMS)]

    def score(arm, t):
        r = mut[(arm, t)]
        return int(r["detected"]) / int(r["generated"])

    def lines(arm, t):
        r = mut[(arm, t)]
        return int(r["lines_covered"]) / int(r["lines_total"])

    def mean(xs):
        return 100 * sum(xs) / len(xs)

    print(f"  complete set: {len(complete)} subjects")
    print("  subject                  detection    mutants        mutation score    line coverage   fixed class")
    print("                           f10   m10    f10    m10     f10      m10      f10      m10")
    for t in sorted(complete, key=lambda t: (project(t), t)):
        print(f"  {t:<24} {data.detection('f10', t):<5} {data.detection('m10', t):<5}"
              f" {mut[('f10', t)]['generated']:>6} {mut[('m10', t)]['generated']:>6}"
              f"  {100 * score('f10', t):5.1f}%  {100 * score('m10', t):5.1f}%"
              f"   {100 * lines('f10', t):5.1f}%  {100 * lines('m10', t):5.1f}%   " + ", ".join(fixed_classes(t)))
    for label, f in (("mutation score", score), ("line coverage", lines)):
        hi_f = sum(f("f10", t) > f("m10", t) for t in complete)
        hi_m = sum(f("m10", t) > f("f10", t) for t in complete)
        print(f"  {label} subject by subject: f10 higher in {hi_f}, m10 higher in {hi_m}, "
              f"equal in {len(complete) - hi_f - hi_m}")
    for arm in ARMS:
        gen = sum(int(mut[(arm, t)]["generated"]) for t in complete)
        det = sum(int(mut[(arm, t)]["detected"]) for t in complete)
        unreached = sum(int(mut[(arm, t)]["no_coverage"]) for t in complete)
        timed = sum(int(mut[(arm, t)]["timed_out"]) for t in complete)
        print(f"  {arm}: of the {gen} mutants, {gen - unreached} ({100 * (gen - unreached) / gen:.1f}%) reached "
              f"by a test; detected {det}, {100 * det / gen:.1f}% of all and {100 * det / (gen - unreached):.1f}% "
              f"of those reached; {timed} timed out; mean over suites {mean([score(arm, t) for t in complete]):.1f}%")
    for arm in ARMS:
        group = [t for t in complete if data.detects(arm, t)]
        rest = [t for t in complete if not data.detects(arm, t)]
        for name, g in (("suites that detect", group), ("the others", rest)):
            if g:
                print(f"  {arm} {name}: {len(g)}, mean {mean([score(arm, t) for t in g]):.1f}%")
    group = [t for t in complete if data.certification(t) == "Fail"]
    if group:
        print(f"  f10 suites that certify: {len(group)}, mean {mean([score('f10', t) for t in group]):.1f}%")
    big = sorted(complete, key=lambda t: -int(mut[("m10", t)]["generated"]))[:3]
    gen = sum(int(mut[("m10", t)]["generated"]) for t in complete)
    print("  the three subjects with the most mutants: " + ", ".join(
        f"{t} ({', '.join(fixed_classes(t))}, {mut[('m10', t)]['generated']})" for t in big)
        + f"; {100 * sum(int(mut[('m10', t)]['generated']) for t in big) / gen:.1f}% of m10's mutants")
    rest = [t for t in complete if t not in big]
    for label, ks in (("those three", big), (f"the other {len(rest)}", rest)):
        parts = []
        for arm in ARMS:
            g = sum(int(mut[(arm, t)]["generated"]) for t in ks)
            d = sum(int(mut[(arm, t)]["detected"]) for t in ks)
            c = sum(int(mut[(arm, t)]["lines_covered"]) for t in ks)
            n = sum(int(mut[(arm, t)]["lines_total"]) for t in ks)
            parts.append(f"{arm} {100 * d / g:.1f}% (line coverage {100 * c / n:.1f}%)")
        print(f"  {label}: pooled mutation score " + ", ".join(parts))


def main():
    data = A.Data(C10)
    others = other_runs(data)
    words = closing_words()
    print(f"Tenth campaign, descriptive figures: {len(data.tags)} subjects, arms {', '.join(ARMS)}")
    runs(data)
    detection(data)
    detecting(data, words, others)
    certifying(data, others)
    findings(data)
    beside(data, others)
    transcripts(data)
    mutation(data)


if __name__ == "__main__":
    main()
