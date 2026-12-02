#!/usr/bin/env python3
"""
Ninth campaign: the analysis its protocol fixes (data/campaign9/PROTOCOL.md).

Written with the protocol, before any run of the campaign. Its hypotheses,
tests and decision rule are the second campaign's (bin/analyze-campaign2.py),
with m9 and s9 in place of m2 and s2 and the seed of this campaign; its data
are read as the seventh campaign's analysis (bin/analyze-campaign7.py) reads
them. It reads

  data/campaign9/subjects.txt              the bugs, in the order of the runs,
                                           with their fault type and issue
  data/campaign9/results/verdicts.csv      bin/measure-campaign9.sh
  data/campaign9/mutation/mutation.csv     bin/mutation-campaign9.sh
  data/campaign9/runs-<arm>/               the records of the runs
  data/campaign9/violations.txt            runs with a violation, decided at
                                           the audit: `arm bug reason`
  data/campaign9/direct-javac.txt          s9 runs in which the agent called
                                           javac itself: `s9 bug reason`
  data/campaign9/probe-flagged.txt         the bugs the memorisation probe with
                                           Opus 5.5 finds recalled or
                                           recognised: `bug reading`
  data/campaign2/results/agent-metrics.csv m2's and s2's verdicts and figures,
  data/campaign2/runs-<arm>/               and their records
  data/campaign7/results/verdicts.csv      m7's verdicts, and its records
  data/agent-metrics-final.csv             the first campaign's, among them the
                                           six claude-opus-5 suites (agentopus)

and prints the primary analysis, the secondary outcomes, the sensitivity
analyses and the descriptive comparisons, in that order. Nothing in it is
chosen after the data.

PRIMARY ANALYSIS
  Paired set: the bugs with a detection verdict, Pass or Fail, in both arms,
  runs with a violation left out. Complete set: the paired bugs that also
  have a mutation score and a line-coverage figure in both arms.
  H1: the arms differ in detection. Exact McNemar test, two-sided, at 0.05.
  The difference m9 - s9 is given with a 95% percentile interval from a
  bootstrap over bugs: 10,000 resamples, both arms of a bug kept together.
  H2: detection falls further than mutation score does. Assessed only if H1
  is rejected with m9 above s9. On the complete set, for detection rate D,
  pooled mutation score M and pooled line coverage C,
      fall(X) = 1 - X(s9) / X(m9)
  The statistic is fall(D) - fall(M). Its 95% interval is a percentile
  bootstrap over bugs: 10,000 resamples of the complete set with replacement,
  both arms of a bug kept together, random.Random(20261202), bounds at
  sorted[249] and sorted[9749]. A resample in which m9 detects no fault has no
  fall(D): such resamples are left out, their number is printed, and the
  bounds are taken at the same quantiles of the rest. H2 is supported if the
  lower bound is above 0. The same is reported for fall(D) - fall(C).

Usage:
    ./bin/analyze-campaign9.py                 # data/campaign9
    ./bin/analyze-campaign9.py <directory>     # a dry run's output, or made-up data
"""

import csv
import importlib.util
import json
import math
import os
import random
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARMS = ("m9", "s9")
M_ARM, S_ARM = ARMS
SEED = 20261202
RESAMPLES = 10_000
ALPHA = 0.05
PROJECTS = ("Lang", "Csv", "Gson", "Cli")
# the bugs the first memorisation probe, with Sonnet 5, found recalled (Lang-13,
# Gson-16) or recognised (Lang-43, Lang-8): PREPRINT.md, section 3.7
SONNET_PROBE = ("Lang-8", "Lang-13", "Lang-43", "Gson-16")


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "bin", filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def mcnemar(b, c):
    """Exact two-sided McNemar test on b and c discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def pct(x, digits=1):
    return "-" if x != x else f"{100 * x:.{digits}f}%"


def interval(values):
    values = sorted(values)
    return values[int(0.025 * len(values))], values[math.ceil(0.975 * len(values)) - 1]


def bootstrap(keys, stat):
    """The second campaign's percentile interval of stat(resampled keys): None
    or NaN values are left out and counted, and the bounds are then taken at
    the same quantiles of the rest."""
    rng = random.Random(SEED)
    n = len(keys)
    values, dropped = [], 0
    for _ in range(RESAMPLES):
        sample = [keys[i] for i in rng.choices(range(n), k=n)]
        v = stat(sample)
        if v is None or v != v:
            dropped += 1
        else:
            values.append(v)
    values.sort()
    if len(values) < RESAMPLES * 0.5:
        return None, None, dropped
    lo = values[int(0.025 * len(values))] if dropped else values[249]
    hi = values[math.ceil(0.975 * len(values)) - 1] if dropped else values[9749]
    return lo, hi, dropped


def fall(m, s):
    return 1 - s / m if m else float("nan")


# ---- reading ---------------------------------------------------------------------

def read_subjects(root):
    """[{tag, type, issue, project}] in the order of the file. A dry run's
    directory may have no list of its own: then the campaign's is read."""
    path = os.path.join(root, "subjects.txt")
    if not os.path.exists(path):
        path = os.path.join(ROOT, "data", "campaign9", "subjects.txt")
    types = sample_types()
    out = []
    for line in open(path):
        parts = line.split("#")[0].split()
        if parts:
            out.append({"tag": parts[0], "type": parts[1] if len(parts) > 1 else types.get(parts[0], "-"),
                        "issue": parts[2] if len(parts) > 2 else "-",
                        "project": parts[0].rsplit("-", 1)[0]})
    return out


def sample_types():
    """{bug: fault type} of the sample, as classified."""
    out = {}
    with open(os.path.join(ROOT, "data", "fault-taxonomy.csv"), newline="") as fh:
        for r in csv.DictReader(fh):
            if r["phase"] == "sample":
                out[r["bug_id"]] = r["fault_type"]
    return out


def read_csv(path, key="subject"):
    """{(arm, tag): row}"""
    out = {}
    if os.path.exists(path):
        with open(path) as fh:
            for r in csv.DictReader(fh):
                out[(r["arm"], r[key])] = r
    return out


def read_d4j(path, source):
    """{bug: row} of one source in a merged Defects4J table."""
    out = {}
    if os.path.exists(path):
        with open(path) as fh:
            for r in csv.DictReader(fh):
                if r["test_suite_source"] == source:
                    out[f"{r['project_id']}-{r['version_id'].rstrip('bf')}"] = r
    return out


def read_listed(root, name):
    """{(arm, bug)} from a file of `arm bug reason` lines."""
    path = os.path.join(root, name)
    out = set()
    if os.path.exists(path):
        for line in open(path):
            parts = line.split("#")[0].split()
            if len(parts) >= 2:
                out.add((parts[0], parts[1]))
    return out


def read_flagged(root):
    """The bugs the probe with Opus 5.5 flagged, or None if it has not been read."""
    path = os.path.join(root, "probe-flagged.txt")
    if not os.path.exists(path):
        path = os.path.join(ROOT, "data", "campaign9", "probe-flagged.txt")
    if not os.path.exists(path):
        return None
    out = []
    for line in open(path):
        parts = line.split("#")[0].split()
        if parts:
            out.append(parts[0])
    return tuple(out)


def status_of(root, arm, tag):
    try:
        return open(os.path.join(root, f"runs-{arm}", tag + ".status")).read().strip()
    except OSError:
        return ""


def is_count(x):
    return isinstance(x, str) and x.isdigit()


class Data:
    def __init__(self, root):
        self.root = root
        self.subjects = read_subjects(root)
        self.tags = [s["tag"] for s in self.subjects]
        self.info = {s["tag"]: s for s in self.subjects}
        self.verdicts = read_csv(os.path.join(root, "results", "verdicts.csv"))
        self.mutation = read_csv(os.path.join(root, "mutation", "mutation.csv"), key="bug")
        self.violations = read_listed(root, "violations.txt")
        self.direct_javac = read_listed(root, "direct-javac.txt")

    def detection(self, arm, tag, timeouts_none=False):
        row = self.verdicts.get((arm, tag))
        if not row:
            return None
        v = row["detection"]
        if timeouts_none and v == "Fail" and row.get("detection_note") == "timeout":
            return "Pass"
        return v

    def scored(self, arm, tag):
        """A mutation row with a figure: status ok, mutants and lines counted."""
        r = self.mutation.get((arm, tag))
        return bool(r) and r["status"] == "ok" and is_count(r["mut_generated"]) \
            and int(r["mut_generated"]) > 0 and is_count(r["mut_killed"]) \
            and is_count(r["lines_total"]) and int(r["lines_total"]) > 0 \
            and is_count(r["lines_covered"])

    def arm(self, arm, skip=(), timeouts_none=False):
        """{bug: {"v": Pass/Fail/..., "gen", "kill", "lt", "lc"}} for one arm,
        runs in `skip` left out as if they had produced no suite."""
        out = {}
        for t in self.tags:
            if (arm, t) in skip:
                continue
            v = self.detection(arm, t, timeouts_none)
            if v is None:
                continue
            row = {"v": v}
            if self.scored(arm, t):
                r = self.mutation[(arm, t)]
                row.update(gen=int(r["mut_generated"]), kill=int(r["mut_killed"]),
                           lt=int(r["lines_total"]), lc=int(r["lines_covered"]))
            out[t] = row
        return out


def second_campaign(arm):
    """m2's or s2's rows, in the form Data.arm gives: from the second campaign's
    merged table, runs with a violation left out (it listed none)."""
    root = os.path.join(ROOT, "data", "campaign2")
    rows = read_d4j(os.path.join(root, "results", "agent-metrics.csv"), arm)
    viol = set()
    path = os.path.join(root, "violations.txt")
    if os.path.exists(path):
        for line in open(path):
            parts = line.split("#")[0].split()
            if len(parts) >= 2:
                viol.add((parts[0], parts[1]))
    out = {}
    for t, r in rows.items():
        if (arm, t) in viol:
            continue
        row = {"v": r.get("test_classification") or ""}
        if is_count(r.get("mut_generated")) and int(r["mut_generated"]) > 0 and is_count(r.get("mut_killed")) \
                and is_count(r.get("lines_total")) and int(r["lines_total"]) > 0 and is_count(r.get("lines_covered")):
            row.update(gen=int(r["mut_generated"]), kill=int(r["mut_killed"]),
                       lt=int(r["lines_total"]), lc=int(r["lines_covered"]))
        out[t] = row
    return out


# ---- H1 and H2 ---------------------------------------------------------------------

def has_verdict(row):
    return bool(row) and row["v"] in ("Pass", "Fail")


def detected(row):
    return bool(row) and row["v"] == "Fail"


def has_figures(row):
    return bool(row) and "gen" in row


def rates(arm, keys):
    """Detection rate, pooled mutation score, pooled line coverage."""
    n = len(keys)
    d = sum(detected(arm[k]) for k in keys) / n if n else float("nan")
    gen = sum(arm[k]["gen"] for k in keys if has_figures(arm[k]))
    kill = sum(arm[k]["kill"] for k in keys if has_figures(arm[k]))
    lt = sum(arm[k]["lt"] for k in keys if has_figures(arm[k]))
    lc = sum(arm[k]["lc"] for k in keys if has_figures(arm[k]))
    return d, (kill / gen if gen else float("nan")), (lc / lt if lt else float("nan"))


def mean_mutation(arm, keys):
    vals = [arm[k]["kill"] / arm[k]["gen"] for k in keys if has_figures(arm[k])]
    return sum(vals) / len(vals) if vals else float("nan")


def sets(M, S, keys=None):
    keys = keys if keys is not None else sorted(set(M) | set(S))
    paired = [k for k in keys if k in M and k in S and has_verdict(M[k]) and has_verdict(S[k])]
    complete = [k for k in paired if has_figures(M[k]) and has_figures(S[k])]
    return paired, complete


def h2_stat(M, S, which):
    def f(ks):
        dm_, mm_, cm_ = rates(M, ks)
        ds_, ms_, cs_ = rates(S, ks)
        if dm_ == 0:
            return None
        other = fall(mm_, ms_) if which == "M" else fall(cm_, cs_)
        return fall(dm_, ds_) - other
    return f


def contrast(M, S, label, lines, keys=None, names=ARMS):
    """H1 and H2 on the given arms; returns (h1, h2, p, m only, s only)."""
    out = lines.append
    mn, sn = names
    paired, complete = sets(M, S, keys)
    out(f"{label}")
    out(f"  paired set {len(paired)} bugs, complete set {len(complete)} bugs")
    if not paired:
        out("  no paired bugs: nothing to test")
        return None
    both = sum(detected(M[k]) and detected(S[k]) for k in paired)
    m_only = sum(detected(M[k]) and not detected(S[k]) for k in paired)
    s_only = sum(detected(S[k]) and not detected(M[k]) for k in paired)
    neither = len(paired) - both - m_only - s_only
    dm = (both + m_only) / len(paired)
    ds = (both + s_only) / len(paired)
    p = mcnemar(m_only, s_only)
    out(f"  H1  detection  {mn} {both + m_only}/{len(paired)} ({pct(dm)})   "
        f"{sn} {both + s_only}/{len(paired)} ({pct(ds)})")
    out(f"      both {both}, {mn} only {m_only}, {sn} only {s_only}, neither {neither}")
    out(f"      exact McNemar, two-sided: p = {p:.3g}")
    lo, hi, _ = bootstrap(paired, lambda ks: sum(detected(M[k]) for k in ks) / len(ks)
                          - sum(detected(S[k]) for k in ks) / len(ks))
    out(f"      difference {100 * (dm - ds):+.1f} points, 95% bootstrap interval "
        f"[{100 * lo:+.1f}, {100 * hi:+.1f}]")
    h1 = p < ALPHA and dm > ds
    if p < ALPHA and ds > dm:
        out("      *** the difference is significant in the direction opposite to the hypothesis ***")

    if not complete:
        out("  H2  no complete bugs")
        return h1, None, p, m_only, s_only
    d_m, m_m, c_m = rates(M, complete)
    d_s, m_s, c_s = rates(S, complete)
    out("  H2  on the complete set" + ("" if h1 else " (not assessed: H1 is not rejected with "
                                       f"{mn} above {sn}; given as a description)") + ":")
    out(f"      detection       {mn} {pct(d_m)}  {sn} {pct(d_s)}  fall {pct(fall(d_m, d_s))}")
    out(f"      mutation score  {mn} {pct(m_m)}  {sn} {pct(m_s)}  fall {pct(fall(m_m, m_s))}"
        f"   (per-suite means {pct(mean_mutation(M, complete))}, {pct(mean_mutation(S, complete))})")
    out(f"      line coverage   {mn} {pct(c_m)}  {sn} {pct(c_s)}  fall {pct(fall(c_m, c_s))}")
    h2 = None
    for which, name in (("M", "mutation score"), ("C", "line coverage")):
        point = h2_stat(M, S, which)(complete)
        lo, hi, dropped = bootstrap(complete, h2_stat(M, S, which))
        if point is None or lo is None:
            out(f"      fall(detection) - fall({name}): not defined ({mn} detects nothing)")
            continue
        note = f"; {dropped} resamples without an {mn} detection left out" if dropped else ""
        out(f"      fall(detection) - fall({name}) = {100 * point:+.1f} points, "
            f"95% bootstrap interval [{100 * lo:+.1f}, {100 * hi:+.1f}]{note}")
        if which == "M":
            h2 = lo > 0
    return h1, h2, p, m_only, s_only


def decision(result, lines):
    out = lines.append
    out("Decision, by the rule fixed in the protocol:")
    if not result:
        out("  no paired bug, so no outcome")
        return
    h1, h2, p, m_only, s_only = result
    if p >= ALPHA:
        out("  H1 not rejected. With Opus 5.5 the comparison does not show the difference;")
        out("  the interval says how far apart the two rates could be")
    elif s_only > m_only:
        out("  H1 rejected with s9 above m9. With Opus 5.5 the direction is reversed")
    elif h2:
        out("  H1 rejected with m9 above s9, and the interval of H2 lies above 0. With Opus 5.5")
        out("  too, detection falls further than mutation score: the title's claim holds for a")
        out("  second model, on the same bugs")
    else:
        out("  H1 rejected with m9 above s9, but the interval of H2 includes 0. With Opus 5.5")
        out("  the arms differ in detection, but the fall is not shown to exceed that of")
        out("  mutation score: the title's claim is shown for Sonnet 5 only")


# ---- records, exclusions, secondary outcomes -----------------------------------------

def run_records(root, tags, arms, lines, title="Runs"):
    out = lines.append
    out(title)
    for arm in arms:
        d = os.path.join(root, f"runs-{arm}")
        statuses = {t: status_of(root, arm, t) for t in tags}
        done = [t for t in tags if statuses[t]]
        ok = [t for t in done if statuses[t] == "ok"]
        cost = turns = 0.0
        limited, refusals = [], []
        models, clis, commits, efforts = set(), set(), set(), set()
        for t in done:
            try:
                r = json.load(open(os.path.join(d, t + ".json")))
                cost += r.get("total_cost_usd") or 0
                turns += r.get("num_turns") or 0
                if (r.get("subtype") or "").startswith("error_max_"):
                    limited.append(t)
                if r.get("stop_reason") == "refusal":
                    refusals.append(t)
            except (OSError, ValueError):
                pass
            try:
                m = json.load(open(os.path.join(d, t + ".meta.json")))
                models.add(m.get("model_reported_by_run") or m.get("model"))
                clis.add(m.get("cli_reported_by_run") or m.get("cli"))
                commits.add((m.get("commit") or "")[:7])
                efforts.add(m.get("effort") or "the CLI's default")
            except (OSError, ValueError):
                pass
        left = total = 0
        for t in ok:
            try:
                a, b = open(os.path.join(d, t + ".pruned")).read().split()[:2]
                left += int(a)
                total += int(b)
            except (OSError, ValueError):
                pass
        out(f"  {arm}: {len(done)} runs of {len(tags)}, {len(ok)} with an accepted suite; "
            f"${cost:.2f} at list prices, {turns / len(done) if done else 0:.1f} turns a run")
        out(f"      model {sorted(x for x in models if x)}  effort {sorted(efforts)}  "
            f"CLI {sorted(x for x in clis if x)}  commits {sorted(x for x in commits if x)}")
        out(f"      tests left out at acceptance: {left} of {total}"
            + (f" ({pct(left / total)})" if total else ""))
        out(f"      runs that reached the limit of turns or budget: {len(limited)}"
            + (" — " + ", ".join(limited) if limited else ""))
        if refusals:
            out(f"      runs the API ended by declining to answer: {len(refusals)} — {', '.join(refusals)}")
        for t in done:
            if statuses[t] != "ok":
                out(f"      no suite: {t}: {statuses[t]}")
        cut = [f for f in os.listdir(os.path.join(d, "cut-short")) if f.endswith(".json")] \
            if os.path.isdir(os.path.join(d, "cut-short")) else []
        if cut:
            out(f"      runs cut short by a usage limit and made again: {len(cut)}")
    out("")


def without_verdict(data, lines):
    out = lines.append
    out("Bugs outside the paired set")
    listed = False
    for t in data.tags:
        reasons = []
        for arm in ARMS:
            if (arm, t) in data.violations:
                reasons.append(f"{arm}: violation")
                continue
            st = status_of(data.root, arm, t)
            row = data.verdicts.get((arm, t))
            if st != "ok":
                reasons.append(f"{arm}: {st or 'no run'}")
            elif not row:
                reasons.append(f"{arm}: not measured")
            elif row["detection"] not in ("Pass", "Fail"):
                reasons.append(f"{arm}: {row['detection']} ({row.get('detection_note') or 'no note'})")
        if reasons:
            listed = True
            out(f"  {t}: " + "; ".join(reasons))
    if not listed:
        out("  none")
    out("")


def outside_complete(data, M, S, lines):
    """Why each paired bug is outside the complete set, as the mutation step recorded it."""
    out = lines.append
    paired, complete = sets(M, S)
    out(f"Paired bugs outside the complete set: {len(paired) - len(complete)}")
    for t in paired:
        if t in complete:
            continue
        why = []
        for a in ARMS:
            if data.scored(a, t):
                continue
            r = data.mutation.get((a, t))
            why.append(f"{a} " + ((r["status"] + (f", {r['note']}" if r["note"] else "")) if r else "no row"))
        out(f"  {t}: " + "; ".join(why))
    corrected = sorted(f"{t} {a}" for (a, t), r in data.mutation.items()
                       if "one-line correction of Cli.build.xml" in (r.get("note") or ""))
    if corrected:
        out(f"  measured through the one-line correction of Cli.build.xml: {', '.join(corrected)}")
    out("")


def kept_methods(data, lines):
    """The methods kept in the archive Major measured, against those the
    measurement ran on the fixed version."""
    out = lines.append
    out("The tests in the archive for Major against the tests the measurement ran")
    checked = agree = 0
    for arm in ARMS:
        for t in data.tags:
            r, v = data.mutation.get((arm, t)), data.verdicts.get((arm, t))
            if not r or not v or r["status"] != "ok":
                continue
            checked += 1
            if (r["methods_kept"] or "").isdigit() and r["methods_kept"] == v["methods_run_on_own"]:
                agree += 1
            else:
                out(f"  {t} {arm}: kept {r['methods_kept']}, measurement ran {v['methods_run_on_own']}")
    out(f"  {agree} of {checked} suites with a figure agree")
    out("")


def left_out(data, lines, skip):
    out = lines.append
    out("Tests left out at acceptance, run on the buggy version (secondary)")
    for arm in ARMS:
        suites = ran = passed = with_any = 0
        for t in data.tags:
            v = data.verdicts.get((arm, t))
            if not v or (arm, t) in skip or not v.get("left_out_methods_run_on_other"):
                continue
            suites += 1
            ran += int(v["left_out_methods_run_on_other"])
            p = int(v["left_out_passing_on_other"] or 0)
            passed += p
            with_any += p > 0
        out(f"  {arm}: {suites} suites had tests left out and run on the buggy version; "
            f"{passed} of {ran} such methods pass there (expected the faulty behaviour), in {with_any} suites")
    out("")


def mutation_by_arm(M, S, lines):
    out = lines.append
    out("Mutation score and line coverage, pooled over each arm's suites with a figure (secondary)")
    for name, arm in zip(ARMS, (M, S)):
        keys = [k for k in arm if has_figures(arm[k])]
        _, m, c = rates(arm, keys)
        out(f"  {name}: {len(keys)} suites; pooled mutation score {pct(m)}, line coverage {pct(c)}")
    paired, complete = sets(M, S)
    for name, arm in zip(ARMS, (M, S)):
        group = [k for k in complete if detected(arm[k])]
        if group:
            _, m, c = rates(arm, group)
            out(f"  {name} suites in the complete set that detect: {len(group)}; "
                f"pooled mutation score {pct(m)}, line coverage {pct(c)}")
    out("")


# ---- descriptive comparisons ------------------------------------------------------

def agreement(lines, label, first, second, tags):
    """Two sets of verdicts on the same bugs: counts and Cohen's kappa."""
    out = lines.append
    keys = [t for t in tags if first.get(t) in ("Pass", "Fail") and second.get(t) in ("Pass", "Fail")]
    n = len(keys)
    if not n:
        out(f"  {label}: no bug with a verdict in both")
        return
    a = [first[t] == "Fail" for t in keys]
    b = [second[t] == "Fail" for t in keys]
    both = sum(x and y for x, y in zip(a, b))
    only_a = sum(x and not y for x, y in zip(a, b))
    only_b = sum(y and not x for x, y in zip(a, b))
    po = (n - only_a - only_b) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    # kappa is undefined when both give the same verdict on every bug
    kappa = f"{(po - pe) / (1 - pe):.2f}" if pe < 1 else "undefined, one verdict throughout"
    out(f"  {label}: {n} bugs; Fail in both {both}, only the first {only_a}, only the second "
        f"{only_b}; agreement {pct(po)}, Cohen's kappa {kappa}")


def models_h2(M, S, M2, S2, lines):
    """H2's figures for each model, and the difference between the two models'
    statistics on the bugs in both complete sets."""
    out = lines.append
    out("H2's figures for each model (descriptive)")
    _, c9 = sets(M, S)
    _, c2 = sets(M2, S2)
    both = [k for k in c9 if k in c2]
    for label, (A, B), keys in (("Opus 5.5 (m9, s9), its complete set", (M, S), c9),
                                ("Sonnet 5 (m2, s2), its complete set", (M2, S2), c2),
                                ("Opus 5.5, on the bugs in both complete sets", (M, S), both),
                                ("Sonnet 5, on the bugs in both complete sets", (M2, S2), both)):
        if not keys:
            out(f"  {label}: no bug")
            continue
        dm, mm, cm = rates(A, keys)
        ds, ms, cs = rates(B, keys)
        stat = h2_stat(A, B, "M")(keys)
        out(f"  {label}: {len(keys)} bugs; fall(D) {pct(fall(dm, ds))}, fall(M) {pct(fall(mm, ms))}, "
            f"fall(C) {pct(fall(cm, cs))}; fall(D) - fall(M) "
            + (f"{100 * stat:+.1f} points" if stat is not None else "not defined"))
    if both:
        def diff(ks):
            a = h2_stat(M, S, "M")(ks)
            b = h2_stat(M2, S2, "M")(ks)
            return None if a is None or b is None else a - b
        point = diff(both)
        lo, hi, dropped = bootstrap(both, diff)
        if point is None or lo is None:
            out("  Opus 5.5 - Sonnet 5, on those bugs: not defined")
        else:
            out(f"  Opus 5.5 - Sonnet 5, on those bugs: {100 * point:+.1f} points, 95% bootstrap interval "
                f"[{100 * lo:+.1f}, {100 * hi:+.1f}]"
                + (f"; {dropped} resamples in which m9 or m2 detects nothing left out" if dropped else ""))
    out("  Besides the model, the campaigns differ in sandbox, acceptance, runner and date, and in the")
    out("  system prompt and tool descriptions the CLI gives the model")
    out("")


def other_records(lines, tags):
    """Cost, turns and tests left out of Sonnet 5's runs on the same bugs."""
    out = lines.append
    out("Sonnet 5's runs on the same bugs, for comparison")
    for root, arms, kind in ((os.path.join(ROOT, "data", "campaign2"), ("m2", "s2"), "disabled"),
                             (os.path.join(ROOT, "data", "campaign7"), ("m7",), "left out")):
        for arm in arms:
            d = os.path.join(root, f"runs-{arm}")
            cost = turns = left = total = runs = 0
            for t in tags:
                try:
                    r = json.load(open(os.path.join(d, t + ".json")))
                except (OSError, ValueError):
                    continue
                runs += 1
                cost += r.get("total_cost_usd") or 0
                turns += r.get("num_turns") or 0
                try:
                    a, b = open(os.path.join(d, t + ".pruned")).read().split()[:2]
                    left += int(a)
                    total += int(b)
                except (OSError, ValueError):
                    pass
            if runs:
                out(f"  {arm}: {runs} runs, ${cost:.2f} at list prices, {turns / runs:.1f} turns a run; "
                    f"tests {kind} at acceptance {left} of {total}" + (f" ({pct(left / total)})" if total else ""))
    out("")


def descriptive(data, M, S, lines, skip, flagged):
    out = lines.append
    out("Descriptive comparisons (none is a test of the protocol)")
    paired, _ = sets(M, S)
    for label, key in (("project", lambda s: s["project"]), ("fault type", lambda s: s["type"])):
        out(f"  by {label}")
        groups = {}
        for t in paired:
            groups.setdefault(key(data.info[t]), []).append(t)
        for g in sorted(groups):
            ts = groups[g]
            out(f"      {g:<22} {len(ts):>3} bugs   m9 detects {sum(detected(M[t]) for t in ts):>3}   "
                f"s9 detects {sum(detected(S[t]) for t in ts):>3}")
    tags = [t for t in data.tags if not any((a, t) in skip for a in ARMS)]
    m9 = {t: data.detection(M_ARM, t) for t in tags}
    s9 = {t: data.detection(S_ARM, t) for t in tags}
    second = os.path.join(ROOT, "data", "campaign2", "results", "agent-metrics.csv")
    m2 = {t: r["test_classification"] for t, r in read_d4j(second, "m2").items()}
    s2 = {t: r["test_classification"] for t, r in read_d4j(second, "s2").items()}
    seventh = read_csv(os.path.join(ROOT, "data", "campaign7", "results", "verdicts.csv"))
    m7 = {t: r["detection"] for (a, t), r in seventh.items() if a == "m7"}
    first = os.path.join(ROOT, "data", "agent-metrics-final.csv")
    opus5 = {t: r["test_classification"] for t, r in read_d4j(first, "agentopus").items()}
    agreement(lines, "m2 beside m9: Sonnet 5 and Opus 5.5, the implementation-visible condition", m2, m9, tags)
    agreement(lines, "m7 beside m9: the same, under the same sandbox and runner", m7, m9, tags)
    agreement(lines, "m2 beside m7: Sonnet 5 run twice, for reference", m2, m7, tags)
    agreement(lines, "s2 beside s9: Sonnet 5 and Opus 5.5, the specification-only condition", s2, s9, tags)
    agreement(lines, "the first campaign's claude-opus-5 suites beside m9", opus5, m9, tags)
    for label, probe in (("Sonnet 5's probe", SONNET_PROBE),
                         ("Opus 5.5's probe", flagged)):
        if probe is None:
            out(f"  the bugs {label} flagged: the probe has not been read")
            continue
        ts = [t for t in paired if t in probe]
        rest = [t for t in paired if t not in probe]
        out(f"  the bugs {label} flagged: {len(ts)} paired; m9 detects {sum(detected(M[t]) for t in ts)}, "
            f"s9 detects {sum(detected(S[t]) for t in ts)}" + (f" ({', '.join(ts)})" if ts else "")
            + f"; the other {len(rest)}: m9 {sum(detected(M[t]) for t in rest)}, s9 {sum(detected(S[t]) for t in rest)}")
    try:
        knew = load("audit_campaign9", "audit-campaign9.py").knew_runs(data.root)
    except Exception:                          # a dry run has no transcripts
        knew = set()
    for arm in ARMS:
        ts = sorted(t for a, t in knew if a == arm)
        out(f"  {arm} runs that name the bug: {len(ts)}" + (" — " + ", ".join(ts) if ts else ""))
    out("")


# ---- main -------------------------------------------------------------------------

def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "campaign9")
    data = Data(root)
    lines = []
    out = lines.append
    out(f"Ninth campaign: {len(data.tags)} bugs, arms {', '.join(ARMS)}; "
        f"seed {SEED}, {RESAMPLES} resamples")
    out("")
    run_records(root, data.tags, ARMS, lines)
    without_verdict(data, lines)
    skip = data.violations
    out("Runs with a violation: " + (", ".join(f"{a} {t}" for a, t in sorted(skip)) or "none"))
    out("")

    M, S = data.arm(M_ARM, skip), data.arm(S_ARM, skip)
    out("=" * 72)
    result = contrast(M, S, "PRIMARY ANALYSIS (runs with a violation left out)", lines)
    out("=" * 72)
    out("")
    decision(result, lines)
    out("")

    outside_complete(data, M, S, lines)
    kept_methods(data, lines)
    left_out(data, lines, skip)
    mutation_by_arm(M, S, lines)

    out("SENSITIVITY ANALYSES (none confirmatory)")
    if skip:
        contrast(data.arm(M_ARM), data.arm(S_ARM), "1. Runs with a violation included", lines)
    else:
        out("1. Runs with a violation included: there are none, same as the primary analysis")
    # intention to treat: every bug attempted in both arms counts, runs with a
    # violation as measured; no suite or no verdict is a non-detection
    attempted = [t for t in data.tags if all(status_of(root, a, t) for a in ARMS)]
    if attempted:
        dm = [data.detection(M_ARM, t) == "Fail" for t in attempted]
        ds = [data.detection(S_ARM, t) == "Fail" for t in attempted]
        b = sum(x and not y for x, y in zip(dm, ds))
        c = sum(y and not x for x, y in zip(dm, ds))
        out(f"2. Intention to treat ({len(attempted)} bugs attempted in both arms; no suite or no "
            f"verdict counts as not detected; runs with a violation as measured)")
        out(f"      m9 {sum(dm)}/{len(attempted)} ({pct(sum(dm) / len(attempted))})   "
            f"s9 {sum(ds)}/{len(attempted)} ({pct(sum(ds) / len(attempted))})   "
            f"m9 only {b}, s9 only {c}; exact McNemar p = {mcnemar(b, c):.3g}")
    else:
        out("2. Intention to treat: no run records found")
    try:
        knew = load("audit_campaign9", "audit-campaign9.py").knew_runs(root)
    except Exception as e:                     # a dry run has no transcripts
        knew = set()
        out(f"   (the runs that name the bug could not be read: {e})")
    out(f"3. Runs that name the bug: {len(knew)}"
        + (" (" + ", ".join(f"{a} {t}" for a, t in sorted(knew)) + ")" if knew else ""))
    if knew:
        contrast(data.arm(M_ARM, skip | knew), data.arm(S_ARM, skip | knew),
                 "   with those runs left out", lines)
    if result:
        _, complete = sets(M, S)
        out(f"4. Mutation score as the mean over suites, on the complete set: m9 {pct(mean_mutation(M, complete))}, "
            f"s9 {pct(mean_mutation(S, complete))}; pooled, as in the primary analysis: "
            f"m9 {pct(rates(M, complete)[1])}, s9 {pct(rates(S, complete)[1])}; "
            f"fall {pct(fall(mean_mutation(M, complete), mean_mutation(S, complete)))} as means")
    contrast(data.arm(M_ARM, skip, timeouts_none=True), data.arm(S_ARM, skip, timeouts_none=True),
             "5. Verdicts that are Fail by timeout read as Pass", lines)
    contrast(M, data.arm(S_ARM, skip | data.direct_javac),
             f"6. s9 runs in which the agent called javac itself left out ({len(data.direct_javac)})", lines)
    flagged = read_flagged(root)
    if flagged is None:
        out("7. The bugs the memorisation probe with Opus 5.5 flagged left out: the probe has not been read")
    else:
        contrast(M, S, f"7. The bugs the memorisation probe with Opus 5.5 flagged left out "
                       f"({', '.join(flagged) or 'none'})", lines,
                 keys=[t for t in data.tags if t not in flagged])
    out("")

    models_h2(M, S, second_campaign("m2"), second_campaign("s2"), lines)
    other_records(lines, data.tags)
    descriptive(data, M, S, lines, skip, flagged)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
