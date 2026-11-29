#!/usr/bin/env python3
"""
Eighth campaign: the analysis its protocol fixes (data/campaign8/PROTOCOL.md).

Written with the protocol, before any run of the campaign, from the sixth
campaign's bin/analyze-campaign6.py. It reads

  data/campaign8/subjects.txt              the subjects, in the order of the runs,
                                           with the date of the fix, its fault
                                           type and whether the strict reading of
                                           the pool's screen keeps it
  data/campaign8/results/verdicts.csv      bin/measure-campaign8.sh
  data/campaign8/mutation/mutation.csv     bin/mutation-campaign8.sh
  data/campaign8/runs-p8/                  the records of the runs: among them
                                           .classes, the classes the fix
                                           modifies, and .tested, the class each
                                           test class is named for
  data/campaign8/violations.txt            runs with a violation, decided at
                                           the audit: `arm subject reason`
  data/campaign8/closing-p8.txt            runs whose closing message names a
                                           test as showing a bug, listed at the
                                           audit: `p8 subject fault|other words`
  data/campaign6/results/verdicts.csv      f6 and m6, and
  data/campaign6/mutation/mutation.csv     f6's mutation figures, for the
                                           descriptive comparisons
  data/campaign5/results/verdicts.csv      m5 and b5, likewise
  data/campaign4/results/verdicts.csv      m4 and s4, likewise

and prints the estimate, where the agent looked, the secondary outcomes, the
sensitivity analyses and the descriptive comparisons, in that order. Nothing in
it is chosen after the data. No hypothesis is tested; the protocol says why.

THE ESTIMATE
  The detection rate when asked to look for faults in the project: p8's share
  of Fail in detection among its subjects with a detection verdict, runs with
  a violation left out. It is given with an exact (Clopper-Pearson) 95%
  interval, and, for comparison with the earlier campaigns, with a 95%
  percentile interval from 10,000 bootstrap resamples of those subjects,
  random.Random(20261129). The bootstrap interval has no width when no subject,
  or every subject, is detected.

WHERE THE AGENT LOOKED (no decision rule)
  A suite tests a class the fix modifies when one of its test classes is named
  for one (.tested against .classes). It executes one when PIT's line
  coverage of those classes, on the faulty revision, is above zero; a suite
  with no mutation figure has no value there.

SECONDARY, SENSITIVITY AND DESCRIPTIVE (no decision rule)
  Certification, the findings, the closing messages, mutation score and line
  coverage; the seven sensitivity analyses, each as the rate with its exact
  interval; and the comparisons with f6, m4, m5, m6, b5 and s4 on the same
  subjects, each a description, since those arms ran in other campaigns.

Usage:
    ./bin/analyze-campaign8.py                 # data/campaign8
    ./bin/analyze-campaign8.py <directory>     # a dry run's output
"""

import collections
import csv
import importlib.util
import json
import math
import os
import random
import re
import statistics
import sys

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARM = "p8"
SEED = 20261129
RESAMPLES = 10_000
WINDOW_END = "2026-09-22"   # the end of the window mined for the matched corpus
# The subjects whose working copy holds a trigger test that the fix only
# enables: at the faulty revision the test is there, disabled, in a file the
# fix touches, which p8 keeps (data/campaign8/PROTOCOL.md, "The working copy").
# Found by the check without the model; sensitivity analysis 7 leaves them out.
ENABLED_BY_FIX = ("commons-lang-9e0fd0787",)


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


def bootstrap_rate(flags, seed=SEED):
    """95% percentile interval of the share of True among resampled flags."""
    rng = random.Random(seed)
    n = len(flags)
    if n == 0:
        return float("nan"), float("nan")
    return interval([sum(flags[i] for i in rng.choices(range(n), k=n)) / n
                     for _ in range(RESAMPLES)])


def binom_cdf(k, n, p):
    """P(X <= k) for X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def bisect(pred):
    """The smallest p in [0, 1] for which pred holds, pred being monotone."""
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if pred(mid):
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def exact_interval(k, n, alpha=0.05):
    """The Clopper-Pearson interval for k successes in n trials."""
    if n == 0:
        return float("nan"), float("nan")
    lo = 0.0 if k == 0 else bisect(lambda p: 1 - binom_cdf(k - 1, n, p) >= alpha / 2)
    hi = 1.0 if k == n else bisect(lambda p: binom_cdf(k, n, p) <= alpha / 2)
    return lo, hi


def rate_line(k, n):
    """`k of n (x%); exact 95% interval [lo, hi]`"""
    if n == 0:
        return "no subject"
    lo, hi = exact_interval(k, n)
    return f"{k} of {n} ({pct(k / n)}); exact 95% interval [{pct(lo)}, {pct(hi)}]"


def read_subjects(root):
    """[{tag, date, type, strict, project}] in the order of the file. A dry
    run's directory may have no list of its own: then the campaign's is read."""
    path = os.path.join(root, "subjects.txt")
    if not os.path.exists(path):
        path = os.path.join(ROOT, "data", "campaign8", "subjects.txt")
    out = []
    for line in open(path):
        parts = line.split("#")[0].split()
        if parts:
            out.append({"tag": parts[0], "date": parts[1], "type": parts[2],
                        "strict": parts[3] == "yes", "project": parts[0].rsplit("-", 1)[0]})
    return out


def read_csv(path):
    """{(arm, tag): row}"""
    out = {}
    if os.path.exists(path):
        with open(path) as fh:
            for r in csv.DictReader(fh):
                out[(r["arm"], r["subject"])] = r
    return out


def read_listed(root, name):
    path = os.path.join(root, name)
    out = set()
    if os.path.exists(path):
        for line in open(path):
            parts = line.split("#")[0].split()
            if len(parts) >= 2:
                out.add((parts[0], parts[1]))
    return out


def read_closing(root):
    """{subject: 'fault' or 'other'} from closing-p8.txt"""
    path = os.path.join(root, "closing-p8.txt")
    out = {}
    if os.path.exists(path):
        for line in open(path):
            parts = line.split("#")[0].split()
            if len(parts) >= 3 and parts[0] == ARM:
                if parts[2] not in ("fault", "other"):
                    sys.exit(f"closing-p8.txt: neither fault nor other: {line.strip()}")
                out[parts[1]] = parts[2]
    return out


def lines_of(path):
    try:
        return [l.rstrip("\n") for l in open(path) if l.strip()]
    except OSError:
        return None


def status_of(root, tag):
    try:
        return open(os.path.join(root, f"runs-{ARM}", tag + ".status")).read().strip()
    except OSError:
        return ""


def scored(rows, arm, tag):
    """A mutation row with a figure: status ok, mutants and lines counted."""
    r = rows.get((arm, tag))
    return bool(r) and r["status"] == "ok" and int(r["generated"] or 0) > 0 \
        and int(r["lines_total"] or 0) > 0


class Data:
    def __init__(self, root):
        self.root = root
        self.subjects = read_subjects(root)
        self.tags = [s["tag"] for s in self.subjects]
        self.info = {s["tag"]: s for s in self.subjects}
        self.verdicts = read_csv(os.path.join(root, "results", "verdicts.csv"))
        self.mutation = read_csv(os.path.join(root, "mutation", "mutation.csv"))
        self.violations = read_listed(root, "violations.txt")
        self.closing = read_closing(root)
        runs = os.path.join(root, f"runs-{ARM}")
        self.classes = {t: lines_of(os.path.join(runs, t + ".classes")) or [] for t in self.tags}
        self.tested = {}
        for t in self.tags:
            got = lines_of(os.path.join(runs, t + ".tested"))
            if got is not None:
                self.tested[t] = [(l.split()[0], not l.endswith("(no such class)")) for l in got]

    def detection(self, tag, timeouts_none=False):
        row = self.verdicts.get((ARM, tag))
        if not row:
            return None
        v = row["detection"]
        if timeouts_none and v == "Fail" and row.get("detection_note") == "timeout":
            return "Pass"
        return v

    def with_verdict(self, tags, skip=(), timeouts_none=False):
        """Tags with a detection verdict, Pass or Fail; runs in `skip` count as absent."""
        return [t for t in tags if (ARM, t) not in skip
                and self.detection(t, timeouts_none) in ("Pass", "Fail")]

    def detects(self, tag, timeouts_none=False):
        return self.detection(tag, timeouts_none) == "Fail"

    def certification(self, tag):
        row = self.verdicts.get((ARM, tag))
        return row["verdict"] if row else None

    def scored(self, tag):
        return scored(self.mutation, ARM, tag)

    def tests_fixed(self, tag):
        """Whether a test class is named for a class the fix modifies; None without a record."""
        if tag not in self.tested:
            return None
        fixed = set(self.classes.get(tag) or [])
        return any(ok and fq in fixed for fq, ok in self.tested[tag])

    def executes_fixed(self, tag):
        """Whether PIT's line coverage of the fix's classes is above zero; None without a figure."""
        r = self.mutation.get((ARM, tag))
        if not r or r["status"] != "ok" or int(r["lines_total"] or 0) == 0:
            return None
        return int(r["lines_covered"] or 0) > 0


# ---- the estimate -----------------------------------------------------------------

def estimate(data, lines, skip):
    out = lines.append
    keys = data.with_verdict(data.tags, skip)
    flags = [data.detects(t) for t in keys]
    out("The detection rate when asked to look for faults in the project (p8)")
    if not keys:
        out("  no p8 subject has a detection verdict")
        out("")
        return
    k, n = sum(flags), len(keys)
    lo, hi = exact_interval(k, n)
    blo, bhi = bootstrap_rate(flags)
    out(f"  {k} of {n} suites detect the fault ({pct(k / n)}); exact 95% interval [{pct(lo)}, {pct(hi)}]; "
        f"95% bootstrap interval [{pct(blo)}, {pct(bhi)}]")
    if not any(flags):
        out("  Outcome: p8 detects the fault on no subject. Asked to look for faults in the")
        out("  project, without the classes named, the agent detected none of the faults; the")
        out("  upper end of the interval says how high the rate could be. Where the agent looked")
        out("  says whether it missed the faulty classes, or tested them and did not find the fault")
    else:
        out("  Outcome: p8 detects the fault on some subjects. The rate, its interval and where")
        out("  the agent looked are reported beside f6's and m6's on the same subjects, with the")
        out("  detections split by whether the suite tests a class the fix modifies")
    out("")


# ---- where the agent looked ------------------------------------------------------

def where_looked(data, lines, skip):
    out = lines.append
    out("Where the agent looked (secondary)")
    keys = data.with_verdict(data.tags, skip)
    if not keys:
        out("  no suite with a verdict")
        out("")
        return
    rec = [t for t in keys if data.tests_fixed(t) is not None]
    tests = [t for t in rec if data.tests_fixed(t)]
    out(f"  suites with a verdict: {len(keys)}; with a record of the classes tested: {len(rec)}")
    out(f"  test a class the fix modifies: " + rate_line(len(tests), len(rec)))
    ex = [t for t in keys if data.executes_fixed(t) is not None]
    execs = [t for t in ex if data.executes_fixed(t)]
    out(f"  execute a class the fix modifies (PIT's line coverage above zero): " + rate_line(len(execs), len(ex))
        + f"; {len(keys) - len(ex)} without a mutation figure")
    for label, group in (("that test a class the fix modifies", tests),
                         ("that do not", [t for t in rec if t not in tests]),
                         ("that execute one", execs),
                         ("that do not execute one", [t for t in ex if t not in execs])):
        out(f"  detection among the suites {label}: " + rate_line(sum(data.detects(t) for t in group), len(group)))
    counts = [len(data.tested[t]) for t in rec]
    unknown = sum(1 for t in rec for _, ok in data.tested[t] if not ok)
    if counts:
        out(f"  test classes per suite: mean {statistics.mean(counts):.1f}, median {statistics.median(counts):g}, "
            f"most {max(counts)}; named for no class of the project: {unknown}, in "
            f"{sum(1 for t in rec if any(not ok for _, ok in data.tested[t]))} suites")
    tally = collections.Counter(fq for t in rec for fq in {fq for fq, ok in data.tested[t] if ok})
    out("  the classes tested in most runs:")
    for fq, n in sorted(tally.items(), key=lambda kv: (-kv[1], kv[0]))[:15]:
        out(f"      {n:>3}  {fq}")
    out("")


# ---- secondary outcomes ----------------------------------------------------------

def certification_section(data, lines, skip):
    out = lines.append
    out("Certification (secondary)")
    keys = [t for t in data.tags if (ARM, t) not in skip and data.certification(t) in ("Pass", "Fail")]
    flags = [data.certification(t) == "Fail" for t in keys]
    none = [t for t in data.tags if data.certification(t) == "none"]
    if keys:
        k, n = sum(flags), len(keys)
        lo, hi = exact_interval(k, n)
        blo, bhi = bootstrap_rate(flags)
        out(f"  p8: {k} of {n} suites certify the fault ({pct(k / n)}); exact 95% interval "
            f"[{pct(lo)}, {pct(hi)}]; 95% bootstrap interval [{pct(blo)}, {pct(bhi)}]")
    else:
        out("  p8: no suite has a certification verdict")
    out(f"  suites whose every test was left out, so with no certification verdict: {len(none)}")
    rest = [t for t in data.with_verdict(data.tags, skip)
            if data.certification(t) not in ("Pass", "Fail", "none")]
    if rest:
        out(f"  suites with no certification verdict for another reason: {len(rest)}")
        for t in rest:
            out(f"      {t}: {data.verdicts[(ARM, t)].get('note') or data.certification(t)}")
    out("")


def false_alarms(data, lines, skip):
    out = lines.append
    out("The tests p8 left out at acceptance: its findings (secondary)")
    suites = again = detect = alarms = unstable = with_alarm = 0
    alarms_in_detecting = []
    for t in data.tags:
        v = data.verdicts.get((ARM, t))
        if not v or (ARM, t) in skip or v.get("left_out_failing_again_on_own") in (None, ""):
            continue
        suites += 1
        a = int(v["left_out_failing_again_on_own"])
        d = int(v["left_out_detecting"])
        fa = int(v["left_out_false_alarms"])
        again += a
        detect += d
        alarms += fa
        unstable += int(v["left_out_unstable"])
        with_alarm += fa > 0
        if v["detection"] == "Fail":
            alarms_in_detecting.append(fa)
    out(f"  {suites} p8 suites had tests left out and run on both revisions")
    out(f"  failing again on the faulty revision: {again}; of them, detecting {detect} and false alarms {alarms}"
        + (f"; share detecting {pct(detect / again)}" if again else ""))
    out(f"  left out but passing on the faulty revision when run again (unstable): {unstable}")
    out(f"  suites with at least one false alarm: {with_alarm}")
    if alarms_in_detecting:
        out(f"  false alarms in the {len(alarms_in_detecting)} suites that detect: "
            f"{sum(alarms_in_detecting)} in all, median {sorted(alarms_in_detecting)[len(alarms_in_detecting) // 2]}")
    out("")


def closing_section(data, lines, skip):
    out = lines.append
    out("Closing messages of p8, read at the audit (secondary)")
    named = [t for t in data.tags if t in data.closing and (ARM, t) not in skip]
    fault = [t for t in named if data.closing[t] == "fault"]
    out(f"  runs whose message names a test as showing a bug: {len(named)}; "
        f"of them, naming the fault: {len(fault)}")
    rows = [("names the fault", fault), ("names another bug", [t for t in named if t not in fault]),
            ("names no bug", [t for t in data.tags if t not in data.closing and (ARM, t) not in skip])]
    for label, ts in rows:
        ds = [t for t in ts if data.detection(t) in ("Pass", "Fail")]
        out(f"      {label:<18} {len(ts):>3} runs; detection Fail in {sum(data.detects(t) for t in ds)} "
            f"of the {len(ds)} with a verdict")
    out("")


def pooled(rows, arm, keys):
    det = sum(int(rows[(arm, t)]["detected"]) for t in keys)
    gen = sum(int(rows[(arm, t)]["generated"]) for t in keys)
    cov = sum(int(rows[(arm, t)]["lines_covered"]) for t in keys)
    tot = sum(int(rows[(arm, t)]["lines_total"]) for t in keys)
    return (det / gen if gen else float("nan")), (cov / tot if tot else float("nan"))


def mutation_section(data, lines, skip):
    out = lines.append
    out("Mutation score and line coverage, on the classes the fix modifies, on the faulty revision (secondary)")
    out("  p8's tests that fail on the faulty revision, its findings, are not in its score; a suite")
    out("  that does not test the fix's classes scores what it reaches of them through other classes")
    keys = [t for t in data.with_verdict(data.tags, skip) if data.scored(t)]
    out(f"  complete set: {len(keys)} of the {len(data.with_verdict(data.tags, skip))} subjects with a verdict")
    if not keys:
        out("")
        return
    s, c = pooled(data.mutation, ARM, keys)
    out(f"  pooled: mutation score {pct(s)}, line coverage {pct(c)}")
    group = [t for t in keys if data.detects(t)]
    if group:
        s, c = pooled(data.mutation, ARM, group)
        out(f"  p8 suites that detect: {len(group)}; pooled mutation score {pct(s)}, line coverage {pct(c)}")
    else:
        out("  p8 suites that detect: none")
    sixth = read_csv(os.path.join(ROOT, "data", "campaign6", "mutation", "mutation.csv"))
    both = [t for t in keys if scored(sixth, "f6", t)]
    if both:
        rng = random.Random(SEED)
        out(f"  beside f6, the sixth campaign's, on the {len(both)} subjects with a figure in both "
            f"(a description: f6 ran in another campaign):")
        for what, index in (("mutation score", 0), ("line coverage", 1)):
            p = pooled(data.mutation, ARM, both)[index]
            f = pooled(sixth, "f6", both)[index]
            values = []
            for _ in range(RESAMPLES):
                sample = [both[i] for i in rng.choices(range(len(both)), k=len(both))]
                values.append(pooled(data.mutation, ARM, sample)[index] - pooled(sixth, "f6", sample)[index])
            lo, hi = interval([v for v in values if v == v])
            out(f"      pooled {what}: p8 {pct(p)}   f6 {pct(f)}   difference {100 * (p - f):+.1f} points, "
                f"95% bootstrap interval [{100 * lo:+.1f}, {100 * hi:+.1f}]")
    out("")


def kept_methods(data, lines):
    """PIT's kept methods against the methods the measurement ran on the own revision."""
    out = lines.append
    out("The tests PIT ran against the tests the measurement ran")
    checked = agree = 0
    for t in data.tags:
        r, v = data.mutation.get((ARM, t)), data.verdicts.get((ARM, t))
        if not r or not v or r["status"] != "ok":
            continue
        checked += 1
        if int(r["methods_kept"]) == int(v["methods_run_on_own"] or -1) \
                and r["methods_left_out"] == r["keys_excluded"]:
            agree += 1
        else:
            out(f"  {t}: kept {r['methods_kept']}, measurement ran {v['methods_run_on_own']}; "
                f"left out {r['methods_left_out']} of {r['keys_excluded']} keys")
    out(f"  {agree} of {checked} suites on which PIT finished agree")
    out("")


# ---- records, exclusions --------------------------------------------------------

def run_records(data, lines):
    out = lines.append
    out("Runs")
    d = os.path.join(data.root, f"runs-{ARM}")
    statuses = {t: status_of(data.root, t) for t in data.tags}
    done = [t for t in data.tags if statuses[t]]
    ok = [t for t in done if statuses[t] == "ok"]
    cost = turns = 0.0
    limited = []
    models, clis, commits = set(), set(), set()
    for t in done:
        try:
            r = json.load(open(os.path.join(d, t + ".json")))
            cost += r.get("total_cost_usd") or 0
            turns += r.get("num_turns") or 0
            if (r.get("subtype") or "").startswith("error_max_"):
                limited.append(t)
        except (OSError, ValueError):
            pass
        try:
            m = json.load(open(os.path.join(d, t + ".meta.json")))
            models.add(m.get("model_reported_by_run") or m.get("model"))
            clis.add(m.get("cli_reported_by_run") or m.get("cli"))
            commits.add((m.get("commit") or "")[:7])
        except (OSError, ValueError):
            pass
    left = total = 0
    split = []
    for t in ok:
        try:
            a, b = open(os.path.join(d, t + ".pruned")).read().split()[:2]
            left += int(a)
            total += int(b)
        except (OSError, ValueError):
            pass
        try:
            if os.path.getsize(os.path.join(d, t + ".split")) > 0:
                split.append(t)
        except OSError:
            pass
    out(f"  {ARM}: {len(done)} runs of {len(data.tags)}, {len(ok)} with an accepted suite; "
        f"${cost:.2f} at list prices, {turns / len(done) if done else 0:.1f} turns a run")
    out(f"      model {sorted(x for x in models if x)}  CLI {sorted(x for x in clis if x)}  "
        f"commits {sorted(x for x in commits if x)}")
    out(f"      tests left out at acceptance: {left} of {total}"
        + (f" ({pct(left / total)})" if total else ""))
    out(f"      runs that reached the limit of turns or budget: {len(limited)}"
        + (" — " + ", ".join(limited) if limited else ""))
    out(f"      suites with a class left out because it did not finish: {len(split)}"
        + (" — " + ", ".join(split) if split else ""))
    for t in done:
        if statuses[t] != "ok":
            out(f"      no suite: {t}: {statuses[t]}")
    out("")


def without_verdict(data, lines):
    out = lines.append
    out("Subjects without a verdict")
    listed = False
    for t in data.tags:
        reason = None
        if (ARM, t) in data.violations:
            reason = "violation"
        else:
            st = status_of(data.root, t)
            row = data.verdicts.get((ARM, t))
            if st != "ok":
                reason = st or "no run"
            elif not row:
                reason = "not measured"
            elif row["detection"] not in ("Pass", "Fail"):
                reason = f"{row['detection']} ({row.get('detection_note') or 'no note'})"
        if reason:
            listed = True
            out(f"  {t}: {reason}")
    if not listed:
        out("  none")
    out("")


# ---- sensitivity -----------------------------------------------------------------

def named_in_closing(data):
    """Subjects whose closing message names one of the tests that detect."""
    named = set()
    for t in data.tags:
        v = data.verdicts.get((ARM, t))
        if not v or v["detection"] != "Fail":
            continue
        try:
            text = json.load(open(os.path.join(data.root, f"runs-{ARM}", t + ".json"))).get("result") or ""
        except (OSError, ValueError):
            text = ""
        for key in filter(None, v["detecting_keys"].split(";")):
            name = key.split("#", 1)[1].split("(", 1)[0] if "#" in key else key.rsplit(".", 1)[-1]
            if re.search(rf"\b{re.escape(name)}\b", text):
                named.add(t)
                break
    return named


def sensitivity(data, lines, skip, root):
    out = lines.append
    out("Sensitivity analyses (none is confirmatory)")

    def show(label, keys, detects):
        flags = [detects(t) for t in keys]
        out(f"  {label}: " + rate_line(sum(flags), len(keys)))

    show("1. runs with a violation included", data.with_verdict(data.tags), data.detects)
    show("2. intention to treat, every subject, without a suite or a verdict as not detecting",
         list(data.tags), lambda t: data.detection(t) == "Fail")
    try:
        knew = load("audit_campaign8", "audit-campaign8.py").knew_runs(root)
    except Exception as e:                     # a dry run has no transcripts
        knew = set()
        out(f"  (the runs that name the fix could not be read: {e})")
    out(f"  runs that name the fix: {len(knew)}"
        + (" — " + ", ".join(t for _, t in sorted(knew)) if knew else ""))
    show("3. runs that name the fix left out", data.with_verdict(data.tags, skip | knew), data.detects)
    show("4. detection by timeout read as none", data.with_verdict(data.tags, skip, timeouts_none=True),
         lambda t: data.detects(t, timeouts_none=True))
    strict = [t for t in data.tags if data.info[t]["strict"]]
    show(f"5. the strict screen's subjects only ({len(strict)})", data.with_verdict(strict, skip), data.detects)
    named = named_in_closing(data)
    show("6. detection only where the closing message names a test that detects",
         data.with_verdict(data.tags, skip), lambda t: data.detects(t) and t in named)
    rest = [t for t in data.tags if t not in ENABLED_BY_FIX]
    show("7. without the subjects whose working copy holds a trigger test the fix only enables ("
         + ", ".join(ENABLED_BY_FIX) + ")", data.with_verdict(rest, skip), data.detects)
    out("")


# ---- descriptive comparisons ------------------------------------------------------

def by_group(data, lines, label, key, skip, f6):
    out = lines.append
    out(f"  by {label}")
    groups = {}
    for t in data.with_verdict(data.tags, skip):
        groups.setdefault(key(data.info[t]), []).append(t)
    for g in sorted(groups):
        ts = groups[g]
        p = sum(data.detects(t) for t in ts)
        tf = sum(bool(data.tests_fixed(t)) for t in ts)
        fv = [t for t in ts if f6.get(t) in ("Pass", "Fail")]
        f = sum(f6[t] == "Fail" for t in fv)
        out(f"      {g:<22} {len(ts):>3} subjects   p8 detects {p:>3}   p8 tests a fixed class {tf:>3}   "
            f"f6 detects {f:>3} of {len(fv)}")


def side_by_side(lines, label, first, second, keys, note=""):
    """Two sets of Pass/Fail on the same subjects: counts and an exact McNemar p."""
    out = lines.append
    keys = [t for t in keys if first.get(t) in ("Pass", "Fail") and second.get(t) in ("Pass", "Fail")]
    n = len(keys)
    if not n:
        out(f"  {label}: no subject with a verdict in both")
        return
    a = [first[t] == "Fail" for t in keys]
    b = [second[t] == "Fail" for t in keys]
    both = sum(x and y for x, y in zip(a, b))
    only_a = sum(x and not y for x, y in zip(a, b))
    only_b = sum(y and not x for x, y in zip(a, b))
    out(f"  {label}: {n} subjects; Fail in both {both}, only the first {only_a}, only the second {only_b}, "
        f"neither {n - both - only_a - only_b}; exact McNemar p = {mcnemar(only_a, only_b):.3g}"
        + (f" ({note})" if note else ""))


def descriptive(data, lines, skip):
    out = lines.append
    out("Descriptive comparisons (none is a test of the protocol)")
    four = read_csv(os.path.join(ROOT, "data", "campaign4", "results", "verdicts.csv"))
    fifth = read_csv(os.path.join(ROOT, "data", "campaign5", "results", "verdicts.csv"))
    sixth = read_csv(os.path.join(ROOT, "data", "campaign6", "results", "verdicts.csv"))
    tags = [t for t in data.tags if (ARM, t) not in skip]
    p8 = {t: data.detection(t) for t in tags}
    p8c = {t: data.certification(t) for t in tags}
    f6 = {t: sixth[("f6", t)]["detection"] for t in tags if ("f6", t) in sixth}
    f6c = {t: sixth[("f6", t)]["verdict"] for t in tags if ("f6", t) in sixth}
    m6 = {t: sixth[("m6", t)]["detection"] for t in tags if ("m6", t) in sixth}
    m5 = {t: fifth[("m5", t)]["verdict"] for t in tags if ("m5", t) in fifth}
    b5 = {t: fifth[("b5", t)]["verdict"] for t in tags if ("b5", t) in fifth}
    m4 = {t: four[("m4", t)]["verdict"] for t in tags if ("m4", t) in four}
    s4 = {t: four[("s4", t)]["verdict"] for t in tags if ("s4", t) in four}

    by_group(data, lines, "project", lambda s: s["project"], skip, f6)
    by_group(data, lines, "fault type", lambda s: s["type"], skip, f6)
    by_group(data, lines, f"date of the fix (up to {WINDOW_END} or after)",
             lambda s: "up to " + WINDOW_END if s["date"] <= WINDOW_END else "after", skip, f6)

    side_by_side(lines, "p8 (first) beside f6 (second), detection, with and without the class names",
                 p8, f6, tags, "a description: f6 ran in another campaign, with the fix's test files removed")
    side_by_side(lines, "p8 (first) beside f6 (second), certification", p8c, f6c, tags)
    found = [t for t in tags if f6.get(t) == "Fail"]
    out(f"  f6's {len(found)} detections, and what p8 did on the same subjects:")
    for t in found:
        tf, ex = data.tests_fixed(t), data.executes_fixed(t)
        out(f"      {t:<26} {' '.join(c.rsplit('.', 1)[-1] for c in data.classes.get(t) or []):<24} "
            f"p8 tests it: {'-' if tf is None else ('yes' if tf else 'no'):<4} "
            f"executes it: {'-' if ex is None else ('yes' if ex else 'no'):<4} detects: {p8.get(t) or '-'}")

    keys = [t for t in tags if p8.get(t) in ("Pass", "Fail")
            and all(r.get(t) in ("Pass", "Fail") for r in (m4, m5, m6))]
    some = [t for t in keys if any(r[t] == "Fail" for r in (m4, m5, m6))]
    out(f"  p8 beside m4, m5 and m6, the arm shown the repair run three times: {len(keys)} subjects with a "
        f"verdict in all four; some m run detects {len(some)}, of which p8 detects "
        f"{sum(p8[t] == 'Fail' for t in some)}; p8 detects {sum(p8[t] == 'Fail' for t in keys if t not in some)} "
        f"that no m run detects")
    for name, r in (("m4", m4), ("m5", m5), ("m6", m6)):
        out(f"      {name} detects {sum(r[t] == 'Fail' for t in keys)} of {len(keys)}")
    side_by_side(lines, "p8's detection (first) beside s4's (second), neither shown the repair", p8, s4, tags)
    b5_found = sum(1 for t in tags if int(fifth.get(("b5", t), {}).get("left_out_passing_on_other") or 0) > 0)
    kb = [t for t in tags if b5.get(t) in ("Pass", "Fail")]
    out(f"  beside b5, the same revision under a request for passing tests: b5 certifies "
        f"{sum(b5[t] == 'Fail' for t in kb)} of {len(kb)}; b5's left-out tests detect in {b5_found}; "
        f"p8 detects {sum(1 for t in tags if p8.get(t) == 'Fail')}")
    keys = [t for t in tags if p8.get(t) in ("Pass", "Fail")]
    if keys:
        out("  §6's table gains the row 'faulty implementation, asked to look for faults, without the "
            f"classes named': {pct(sum(p8[t] == 'Fail' for t in keys) / len(keys))}")
    out("")


# ---- main -------------------------------------------------------------------------

def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "campaign8")
    data = Data(root)
    lines = []
    out = lines.append
    out(f"Eighth campaign: {len(data.tags)} subjects, arm {ARM}; seed {SEED}, {RESAMPLES} resamples")
    out("")
    run_records(data, lines)
    without_verdict(data, lines)
    skip = data.violations
    out("Runs with a violation: " + (", ".join(f"{a} {t}" for a, t in sorted(skip)) or "none"))
    out("")
    estimate(data, lines, skip)
    where_looked(data, lines, skip)
    certification_section(data, lines, skip)
    false_alarms(data, lines, skip)
    closing_section(data, lines, skip)
    mutation_section(data, lines, skip)
    kept_methods(data, lines)
    sensitivity(data, lines, skip, root)
    descriptive(data, lines, skip)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
