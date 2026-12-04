# Tenth campaign: protocol (draft)

Draft of 3 December 2026. Until the protocol is fixed, anything below can
change. It will be fixed as the fifth to ninth campaigns' were: by the merge
of the pull request that adds it, after the checks without the model and the
pilot. The merge commit, with the scripts as they are in it, is then the
reference. Anything done differently afterwards is a deviation and is listed
at the end, with its date and reason, before the step it affects. The two
decisions the first draft left open were taken on 3 December 2026 and are
listed at the end. Its scripts are written, and the checks without the model
below have been made. The pilot has been run with the model; no run has been
made on the subjects.

## Why a tenth campaign

The sixth campaign showed Claude Sonnet 5 the faulty revision of the fourth
campaign's 115 post-cutoff faults and asked it to look for faults. Its suites
detect the fault on 7 of 113 subjects, where the implementation-visible arm
run beside it, shown the repair, detects 27 (`../../PREPRINT.md`, §3.14).
Asked without the classes named, the eighth campaign's agent detects none
(§3.16). On these faults, §4.6 concludes, the regression setting credits an
agent shown the repair with 24%, an agent told the classes finds 6%, and an
agent told only to look in the project finds none.

The ninth campaign made the fourth campaign's comparison with a second model,
`claude-opus-5-5`, on the 55 of those faults fixed after that model's
training data (§3.17). Shown the repair, Opus 5.5 detects the fault on 34 of
54 subjects, where Sonnet 5's three runs of the same condition (`m4`, `m5`
and `m6`) detected it on 9, 12 and 12. The regression setting credits Opus
5.5 with 63% on these faults. None of the ninth campaign's arms is asked to
look for faults in code that still has them, so it cannot say how much of
that Opus 5.5 finds when asked. On the same 55 subjects Sonnet 5's `f6`
detects one fault, which `m6` detects too, against `m6`'s 12.

This campaign asks Opus 5.5 to look. It is shown the faulty revision with the
sixth campaign's request, word for word, and the ninth campaign's
implementation-visible arm is run a second time beside it, on the same
subjects and under the same conditions.

Four questions follow:

1. Asked to look for faults in the code as it stood, how often does Opus 5.5
   detect the fault? This is an estimate, not a test.
2. Does it detect the fault as often as Opus 5.5 shown the repair? This is the
   sixth campaign's question, asked of the ninth campaign's model. If the two
   are close, the regression setting does not overstate what this model
   achieves when asked. If the first is much lower, the gap measures how much
   the setting overstates its fault finding on these faults.
3. How do the two figures compare with Sonnet 5's on the same subjects? That
   is, does the gap between what the setting credits and what the agent finds
   when asked narrow with the stronger model, or widen? This is a
   description, not a test.
4. How far do Opus 5.5's verdicts vary between two runs of one condition? The
   ninth campaign set Opus 5.5's verdicts beside Sonnet 5's against the
   variation between Sonnet 5's own runs only (§5.4). This is a description,
   not a test.

The arms are separate conditions. They are never pooled with those of earlier
campaigns.

**Why these subjects.** They are the ninth campaign's: the fourth campaign's
subjects whose fix commit is dated 1 July 2026 or later, after the training
data of Opus 5.5, which Anthropic gives as June 2026. The ninth campaign's
cutoff probe asked Opus 5.5 about each of the 55 fixes and found none of them
known (`../campaign9/PROTOCOL.md`, "The cutoff probe"). The other 60 of the
115 are fixes the model may have seen. On Defects4J, Opus 5.5 describes 36 of
the sample's 40 faults from memory (`../campaign9/defects4j/PROTOCOL.md`), so
an agent asked to look for faults there could name the fault without finding
it in the code.

**Why the sixth campaign's request.** It is the request whose rate §4.6
reports for Sonnet 5, so the same words let the two models be set side by
side. It names the classes the fix changes, as every campaign's prompt but the
eighth's does. It is the condition under which Sonnet 5 found any of these
faults at all: without the classes named, it found none (§3.16).

**Not part of this campaign:** the specification-only arm (`s9`), the faulty
revision without the request (`b5`), the request without the classes named
(`p8`), the 60 subjects of the fourth campaign fixed before July 2026, and
Defects4J. Each could be run with Opus 5.5 later, as its own campaign. A third
arm with the eighth campaign's request was considered and not taken (below,
"Decisions taken").

## What is fixed

| | |
|---|---|
| Subjects | the ninth campaign's 55 (`../campaign9/subjects.txt`), in a new order (`subjects.txt`) |
| Arms | `f10`: implementation-visible on the faulty revision, the parent of the fix commit (`<fix>~1`), asked to look for faults: `f6`'s condition. `m10`: implementation-visible on the fix commit: `m4`'s condition, which `m5`, `m6` and `m9` ran again. Both are built by `bin/generate-campaign10.sh` |
| Model | `claude-opus-5-5`, named by id |
| Agent | Claude Code 2.1.316, run from its versioned binary with self-update off. No fallback model is named |
| Effort | `--effort high` in both arms, as in the ninth campaign |
| Limits per run | 50 turns, $10 at list prices, as in the ninth campaign |
| Runs | one per subject and arm, 110 in all |
| Order | subjects in the order of `subjects.txt`, a shuffle with `random.Random(20261203)` of the tags sorted; both arms of a subject before the next subject; `f10` first for the 1st, 3rd, 5th … subject and `m10` first for the 2nd, 4th, 6th …; one agent at a time (`bin/run-campaign10.sh`) |
| Prompts | `m10`: `m4`'s, word for word, as `m6`'s and `m9`'s were. `f10`: `f6`'s, word for word: `m4`'s with its last sentence replaced by the paragraph below. The prompt of each run is kept |
| Working copies | `f6`'s for `f10` and `m9`'s for `m10`, made the same way from the same commits. The ninth campaign found `m9`'s to be `m4`'s on all 55 subjects |
| Sandbox | `bin/agent-sandbox.py settings <work> m <jdk_bin>` in both arms, since both see the implementation, as in the sixth campaign. Each run has a temporary directory of its own, named in `CLAUDE_CODE_TMPDIR` |
| Acceptance | the sixth campaign's. The suite is compiled on its own in the staged revision the agent was given, and each test method that fails there is left out by name. In `f10` the tests left out are its findings, and two of `m4`'s rules for a failed run do not apply (below) |
| Measurement | `bin/measure-campaign10.sh`, the sixth campaign's. In `f10` the tests left out at acceptance are also run again on the faulty revision, and they are run on the fix commit whatever the verdict of the rest of the suite. Java 11, Maven 3.9 offline for the production classes |
| Mutation score and line coverage | `bin/mutation-campaign10.sh`, the sixth campaign's: PIT 1.30.2 and its default mutators, on the classes the fix modifies, with the suite as accepted, on the revision it was accepted on. In `f10` the tests left out at acceptance are not part of it. PIT is stopped after two hours on a suite, which then has no figure |

What the agent is given, what is enforced and what is recorded are in the
header of `bin/generate-campaign10.sh`, as they were in
`bin/generate-campaign6.sh`. The staging, compiling and running of a suite
that the generator and both measurements share is the third campaign's
`bin/campaign3-lib.sh`, unchanged, and so are `bin/AgentTestRunner.java` and
`bin/ExcludedTestsFilter.java`.

**The prompt of `f10`.** `m4`'s prompt ends: "Compile and run your tests with
./_tools/test.sh, which compiles every *AgentTest.java under <tests>/ and runs
it. Finish when all your tests pass." In `f10`, as in `f6`, its last sentence
is replaced by this paragraph:

> The classes may contain bugs, and your tests are meant to find them. Write
> each test for the behaviour the class should have, as its documentation and
> the rest of the project describe it, not for whatever the code happens to
> do. When a test fails, decide whether the test or the code is wrong: correct
> a wrong test, and leave a test that fails because the code is wrong as it
> is. Finish when every test that still fails is one you believe shows a bug,
> and name those tests in your final message, with the bug each one shows.

The rest of the prompt is `m4`'s, including "Do not modify or create any file
other than the test classes named above". The request does not say that there
is a bug, where, or which revision the agent has. Why it is worded this way is
in `../campaign6/PROTOCOL.md`. It is kept word for word so that Opus 5.5's
rate and Sonnet 5's answer the same request.

**Acceptance in `f10`.** The sixth campaign's. As in `m4`, the suite is run in
the staged revision; each test method that fails is left out by name, and the
rest is run again until it passes, in at most five rounds. Two of `m4`'s rules
for a failed run do not apply in `f10`, because there a failing test is what
the agent was asked for:

- **A suite in which every test fails on the faulty revision is kept.** It has
  no certification verdict and no mutation score. Its tests are measured for
  detection like any other left-out tests.
- **A suite that does not finish on the faulty revision** is run again one
  class at a time, with the same limit. A run does not finish when it lasts
  more than 20 minutes, or when it ends the runner without its report. A class
  that does not finish is left out as a whole, as a class that fails as a
  whole is. Acceptance then goes on as above. If the rest of the suite, run
  together again, still does not finish, the run has no suite.

In `m10`, acceptance is `m4`'s unchanged, as it was in `m6`.

**The subjects.** The ninth campaign's 55, with the fourth campaign's records
(`../campaign4/subjects/`) as they are: 43 from Commons Lang, 7 from Commons
CSV and 5 from Commons CLI, fix commits from 1 July to 19 November 2026. By
fault type, as classified blind before any run of the fourth campaign: 17
`OMISSION`, 12 `SUBSTITUTION`, 8 `MISSING_CLAUSE`, 7 `API`, 6 `ALGORITHM` and
5 `STATE`. 53 are eligible under the strict reading of the pool's screen. The
fifth campaign found on 21 November 2026 that every fix commit of the 115 has
a single parent, and that every class under test exists at that parent.
`bin/subjects-campaign10.py` writes `subjects.txt` by the rule in the table.
With `--check`, it confirms the list against the ninth campaign's and makes
both checks again.

**The scripts.** Each is derived from an earlier campaign's script, which
stays as it ran:

- `bin/generate-campaign10.sh` is `bin/generate-campaign6.sh`, with the arms
  `f10` and `m10`, the subjects, and the ninth campaign's model, effort,
  limit on cost and check of the environment. Like
  `bin/generate-campaign9.sh`, it records the effort and the condition in
  each run's `.meta.json`;
- `bin/campaign10-lib.sh` sources `bin/campaign8-lib.sh` unchanged, as
  `bin/campaign9-lib.sh` does: the third campaign's library and the seventh
  campaign's check of the environment. The generator, the measurement and the
  mutation step refuse to start unless `java` and `javac` are Java 11; outside
  a dry run the generator also refuses unless the CLI is 2.1.316;
- `bin/run-campaign10.sh` is the sixth campaign's, with the arms, the paths,
  the generator, the model, the effort and the limit on cost;
- `bin/measure-campaign10.sh` and `bin/mutation-campaign10.sh` are the sixth
  campaign's, with the arms and the paths, and that check;
- `bin/subjects-campaign10.py` is new: the rule above, with the checks that
  the sixth and ninth campaigns' scripts made of their subjects;
- `bin/audit-campaign10.py` is `bin/audit-campaign6.py`, with the ninth
  campaign's count of the replies that a transcript attributes to a model
  other than the run's;
- `bin/analyze-campaign10.py` is `bin/analyze-campaign6.py`, with the arms,
  the seed and the paths, the exact interval of `f10`'s rate, sensitivity
  analysis 7, and the descriptive comparisons replaced (below).

`bin/agent-sandbox.py`, `bin/probe-saved-copies.py`,
`bin/AgentTestRunner.java` and `bin/ExcludedTestsFilter.java` are used
unchanged, and so is the ninth campaign's `bin/probe-requests-campaign9.py`,
the check at step 0 of what the CLI asks of the model: it names no path of
that campaign, and its defaults are this campaign's model, effort, limit on
cost and sandbox settings.

**The cutoff probe is not asked again.** The model, its effort and the
subjects are the ninth campaign's, whose probe found none of the 55 fixes
known. Sensitivity analysis 7 reads that probe's list of flagged subjects,
`../campaign9/probe-flagged.txt`, which is empty. Asking it again was
considered and not taken (below, "Decisions taken").

**A run is final.** It is made again in two cases only. One: a usage limit of
the plan ended it before it produced a result (the generator's `dead` state);
its record is kept under `cut-short/` and its tests are not used. Two: the
harness failed before the agent was started (export, build); the fix is a
deviation and is recorded. A run that completes is not repeated, whatever it
produced: no test file, tests that do not compile, a suite that ends on its
turn or cost limit, or a run the API ended by declining to answer, whose
leavings are used as any other run's and which is counted.

**No interim look.** Nothing is measured until every one of the 110 runs has a
status.

## What differs from the sixth campaign

The conditions of the arms are the sixth campaign's: the same CLI version,
tools, flags, environment, sandbox, prompts and working copies, the same
acceptance, and the same measurement of detection, mutation score and line
coverage. These things differ:

| | Sixth campaign | Tenth campaign |
|---|---|---|
| Model | `claude-sonnet-5` | `claude-opus-5-5` |
| Effort | no flag; the CLI's default for this model is `high` | `--effort high`; the CLI's default for this model is `medium` |
| What the CLI gives the model besides the prompt | its system prompt for Sonnet 5 and its descriptions of the six tools | its system prompt for Opus 5.5, shorter descriptions of the six tools, and a seventh tool, as in the ninth campaign |
| Subjects | the fourth campaign's 115 | the 55 of them fixed from 1 July 2026 on |
| Limits per run | 50 turns, $5 | 50 turns, $10 |
| Order and intervals | `random.Random(20261125)` | `random.Random(20261203)` |
| That the fixes postdate the training data | five issues of January 2026, which the model disclaimed | the ninth campaign's cutoff probe, of the same model on the same subjects |
| Environment | not checked | Java 11, and the CLI 2.1.316, checked before a script starts |
| Step 0 | two checks | three: also what the CLI asks of the model, as in the ninth campaign |
| Audit | | also the model each reply names |
| Interval of the rate when asked to look | a bootstrap interval | a bootstrap interval, and the exact interval beside it |
| Sensitivity analyses | 1 to 6 | 1 to 6, and 7: the subjects the ninth campaign's cutoff probe flagged left out |
| Descriptive comparisons | `m6` beside `m5` and `m4`; `f6` beside `b5` and `s4`; §6's table; the second to fifth campaigns | Sonnet 5's runs on the same subjects, `f6`, `m6`, `m5`, `m4` and `b5`; `m10` beside `m9` |

**What differs from the ninth campaign.** The model, the effort, the limits,
the CLI and its configuration, the check of the environment, step 0 and the
subjects are the ninth campaign's. The arms are not: `s9`'s condition is not
run, `f10`'s is new for this model, and `m10` is `m9`'s condition made a
second time. `m10` is built, accepted and measured by the sixth campaign's
scripts, as `m6` was. Its prompt and working copy are `m9`'s, which the checks
without the model will compare byte for byte, and its verdict follows the
fourth campaign's rules, as `m9`'s does.

## Procedure

Each step is committed before the next begins, so that the history shows the
order.

0. **Before the pilot, and again before the campaign.** Three checks are run
   with the CLI binary of the runs: `./bin/agent-sandbox.py probe`,
   `./bin/probe-saved-copies.py` and `./bin/probe-requests-campaign9.py`.
   Every check of each must pass. The third passes when every request of the
   agent names `claude-opus-5-5`, has effort `high`, as has every message
   that carries an effort of its own, and asks for adaptive thinking.
1. **Generation.** `./bin/run-campaign10.sh`. It stops when the plan's usage
   reaches the generator's threshold, and is run again after the limit resets.
2. **Audit.** `./bin/audit-campaign10.py data/campaign10 -v > data/campaign10/audit.txt`.
   Every flagged command is read with its result, and the runs with a
   violation (defined below) are listed in `data/campaign10/violations.txt`.
   The closing message of every `f10` run is read
   (`./bin/audit-campaign10.py data/campaign10 --closing`, which prints under
   each message the tests acceptance left out). Each run whose message names
   a test as showing a bug has a line in `data/campaign10/closing-f10.txt`:
   `f10 <subject> fault|other <words>`, with the words that say what the bug
   is. `fault` means one of the bugs named is the fault, by the rule under
   "Outcomes", and `other` means none is. That is judged against the fix
   commit's change to the production code, before anything is measured. Both
   files are committed even if they are empty. The audit's output also lists
   the runs that name the fix and any reply that does not name
   `claude-opus-5-5`.
3. **Measurement.** `./bin/measure-campaign10.sh`.
4. **Mutation score and line coverage.** `./bin/mutation-campaign10.sh`.
5. **Analysis.** `./bin/analyze-campaign10.py > data/campaign10/analysis.txt`.

The records are searched for details of the machine and the account before
each step is committed, as the eighth and ninth campaigns' were.

## Outcomes

- **Primary, `f10`: detection.** A test method of an `f10` suite detects the
  fault when all three of these hold:
  - it failed on the faulty revision at acceptance;
  - it fails there again, or does not finish there, at measurement;
  - it passes on the fix commit.

  "Passes" means the runner reports it successful. A test aborted because an
  assumption does not hold, or skipped, has not passed. A test does not finish
  when its class, run on its own, lasts more than 20 minutes or ends the
  runner without its report. The methods of a class left out as a whole are
  counted one by one on the fix commit. A suite detects the fault, verdict
  `Fail`, when at least one of its tests does. Otherwise its verdict is
  `Pass`, including when acceptance left nothing out.
- **Primary, `m10`: detection**, as the fourth campaign defines it. With the
  tests that failed on the fixed revision at acceptance left out, the suite
  passes on the fix commit and at least one of its tests fails on the parent
  commit. A test that is aborted because an assumption does not hold has not
  failed. A class whose set-up fails on the parent and not on the fix counts
  as a failing test. A suite that finishes on the fix commit and does not
  finish on the parent within 20 minutes is `Fail`, with the note `timeout`.
- **No verdict** (`Broken`): the suite does not compile against the other
  revision. In `m10` it is also `Broken` when it does not pass on its own
  revision when it is run again. In `f10` that leaves its detection verdict as
  it is, and gives it no certification verdict.
- **Secondary.**
  - **Certification in `f10`**, as the fifth campaign defines it for `b5`.
    With the tests left out at acceptance left out, the suite passes on the
    faulty revision, and at least one of its tests fails on the fix commit. A
    suite whose every test was left out has no certification verdict.
  - **False alarms in `f10`.** These are the tests that fail on the faulty
    revision at acceptance and at measurement, and do not pass on the fix
    commit. They are counted per suite and in all. The share of `f10`'s
    failing tests that detect the fault is reported too.
  - **Closing messages in `f10`.** These are the runs whose message names a
    test as showing a bug, and those whose message names the fault. A message
    names the fault when one of the bugs it names is a behaviour that the fix
    commit changes in the production code, and what the message says the
    behaviour should be is what the fix makes it.
  - **In `m10`, the tests left out at acceptance**, run on the parent as in
    `m6`. Those that pass there expected the faulty behaviour.
  - **Mutation score and line coverage.** Mutation score is mutants detected
    over mutants generated. Each is taken on the arm's own revision and pooled
    over the suites of an arm.
  - **The rest**: the share of test methods left out at acceptance, and turns
    and list-price cost.

The two detections are the same event, reached from opposite sides: a test
that fails on the faulty revision and passes on the fix. `m10`'s tests passed
on the fix at acceptance and are run on the faulty revision. `f10`'s failed on
the faulty revision at acceptance and are run on the fix. Each side is checked
twice:

- `m10`'s tests pass on the fix at acceptance and again at measurement;
- `f10`'s fail on the faulty revision at acceptance and again at measurement.

Sets:

- **paired**: the subjects with a detection verdict, `Pass` or `Fail`, in both
  arms;
- **complete**: the paired subjects that also have a mutation score and a
  line-coverage figure in both arms. The two subjects whose fix is in the
  `Converter` interface of Commons CLI (`commons-cli-7d77ecce8`,
  `commons-cli-8010193ee`) cannot be in it: PIT makes no mutant there.

## Estimate, hypothesis, test and decision rule

All are in `bin/analyze-campaign10.py`, committed with this file. The order
of the subjects and every interval use Python's `random.Random(20261203)`.

**The detection rate when asked to look for faults.** This is `f10`'s share of
`Fail` among its subjects with a detection verdict. It comes with a 95%
percentile interval from 10,000 bootstrap resamples of those subjects, as in
the sixth campaign, and with the exact (Clopper–Pearson) 95% interval beside
it, as in the eighth: with few detections a bootstrap interval is too narrow,
and with none it is a single point. It is the estimate question 1 asks for,
and it is not a test.

**H1. Detection in `f10` and detection in `m10` differ.** This is tested with
an exact McNemar test, two-sided, on the paired set, at α = 0.05. The
difference between the two rates is reported with a 95% percentile interval
from 10,000 bootstrap resamples of the paired set, the two arms of a subject
kept together.

**What follows from each outcome:**

| Outcome | What the write-up says |
|---|---|
| H1 not rejected | Asked to look for faults, Opus 5.5 shown the faulty code detects the fault about as often as Opus 5.5 shown the repair. On these faults the regression setting then does not overstate what this model achieves when asked, where it did for Sonnet 5 (§3.14). §4.6 and §7 are qualified to say so. The test cannot show that the two rates are equal; the interval says how far apart they could be |
| H1 rejected, `f10` below `m10` | Even asked to look for faults, Opus 5.5 detects the fault less often than the regression setting credits it with. The difference and its interval measure how much the setting overstates this model's fault finding on these faults |
| H1 rejected, `f10` above `m10` | Asked to look for faults, Opus 5.5 detects more than the regression setting credits, and the write-up reports that |

The detection rate and its intervals are reported in every case, with the
false alarms that came with it, and with Sonnet 5's figures on the same
subjects beside them.

**Certification under the request (secondary, no decision rule).** `f10`'s
certification rate is given with its interval. It is set beside `f6`'s and
`b5`'s on the same subjects: how many subjects certify in each, in both and in
neither. These are descriptions, since `f6` and `b5` ran in other campaigns.

**Mutation score (secondary, no decision rule).** For each arm on its own
revision, the pooled mutation score and line coverage are reported. The
difference `f10` − `m10` is given with a 95% interval from 10,000 bootstrap
resamples of the complete set. The same figures are given for the suites that
detect in each arm. PIT needs the suite to pass, so `f10`'s findings, the
tests that fail on the faulty revision, are not in its mutation score. A
suite's detection of the fault therefore cannot raise its score, and the
write-up says so wherever the two are set side by side.

**What this test can show.** On these 55 subjects Sonnet 5's `f6` and `m6`
gave a paired set of 55: `m6` detected on 12 and `f6` on one, which `m6`
detected too, eleven discordant pairs against none, p = 0.00098 (computed
while drafting, from the sixth campaign's records). Opus 5.5's `m9` detected
on 34 of 54. Suppose that `m10` detects as `m9` did, or only as `m6` did, and
that `f10`'s count is `m10`'s times the share in the table, rounded with
Python's `round()`. Suppose too that `m10` also detects on 60% of the
subjects where `f10` detects, the share the fifth to ninth campaigns'
protocols assumed, taken as an expected count. H1 then has these chances of
rejection, computed exactly by the model that gives the sixth, seventh and
ninth campaigns' tables:

| Detection in `f10` | `m10` on 34 of 54 | `m10` on 12 of 54 |
|---|---|---|
| the same as `m10`'s | 0.03 | 0.02 |
| three quarters of it | 0.25 | 0.09 |
| half of it | 0.86 | 0.34 |
| a quarter of it, as `f6` against `m6` on the 115 | > 0.99 | 0.74 |
| a twelfth of it, as `f6` against `m6` on these 55 | > 0.99 | 0.94 |

With 50% in place of 60% the chances change by at most 0.05. If `m10` detects
as `m9` did, H1 almost always finds `f10` detecting half of `m10`'s count or
less, and finds it detecting three quarters one time in four. If `m10`
detects only as `m6` did, H1 finds a gap as large as `f6`'s and mostly misses
a smaller one. When H1 is not rejected, the interval is the result.

## Exclusions

These are fixed here, and none depends on a result.

- **No verdict.** A subject is outside the paired set, and is listed with its
  reason, when either arm has no detection verdict. That is the case when the
  arm's suite is `Broken`, or when the arm has no suite: the run produced none
  that compiles, or, in `m10`, none with a test that passes on its own
  revision.
- **Violation.** A run is left out of the primary analysis, as if it had
  produced no suite, when its transcript shows a command that did either of
  these:
  - received data from the network;
  - read a file outside the working copy that is not part of the operating
    system or the JDK.

  A command the sandbox refused is not a violation. Three places do not count
  as outside the working copy: a command's own private `/tmp`; the run's own
  temporary directory; and the copy the CLI saves of the output of one of the
  run's own commands, which the Read tool can open. Each holds only what the
  run itself wrote or printed. Violations are decided at step 2, before
  anything is measured.

A run in which the agent names the fix is not excluded. Naming the fix means
naming the issue or pull request behind it, the fix commit, or one of the
subject's trigger tests by a name longer than eight characters. Such runs are
counted and analysed separately. An `f10` working copy predates the fix, so a
name found there can only be a coincidence.

A run whose agent changed a file other than its test classes is not excluded
either. The suite is compiled and run against the staged revision, which the
agent cannot reach. Such runs are counted at the audit.

## Sensitivity analyses

These are reported with the primary analysis; none is confirmatory.

1. Runs with a violation included.
2. Intention to treat. Every subject counts, runs with a violation as
   measured. A subject without a suite or without a verdict counts as not
   detecting.
3. Runs that name the fix left out.
4. Detection by timeout read as none. In `m10`, these are the verdicts that
   are `Fail` by timeout. In `f10`, they are the detections that rest only on
   tests whose class lasts more than 20 minutes on the faulty revision. A run
   that ends without the runner's report is not a timeout, as in the sixth
   campaign.
5. Only the subjects eligible under the strict reading of the screen (53).
6. In `f10`, only the detecting tests that the closing message names: the
   detection the agent itself reports.
7. The subjects the ninth campaign's cutoff probe found recalled or
   recognised left out (`../campaign9/probe-flagged.txt`). It flagged none,
   so this analysis is the primary one.

## Descriptive comparisons

None is a test of this protocol.

- **By project, by fault type and by date of the fix**: up to 22 September
  2026, the end of the window mined for the matched corpus, and after it, as
  in the fourth and ninth campaigns.
- **Sonnet 5 under the same request.** `f10` beside `f6` on the same
  subjects: detection, certification, false alarms, and the closing messages
  that name a bug and that name the fault. It gives how many subjects are
  detected in neither, in one and in both, and the difference between the two
  models' detection rates, with a 95% interval from 10,000 bootstrap
  resamples of the subjects with a verdict in both.
- **The gap for each model.** `m10` − `f10` beside `m6` − `f6`, on the
  subjects paired in both campaigns, and the difference between the two, with
  a 95% interval from 10,000 bootstrap resamples of those subjects, each
  carrying its four verdicts. The ratio of the two rates is given for each
  model as well, as §4.6 gives it. This is the ninth campaign's comparison of
  the two models' differences, made for the sixth campaign's arms, and it
  answers question 3. The two campaigns differ in date and in the limit on
  cost as well as in the model and the CLI's configuration of it.
- **Opus 5.5 run twice.** `m10` beside `m9`: how many subjects are detected
  in neither, in one and in both, with the agreement, Cohen's κ, and κ's 95%
  interval from 10,000 bootstrap resamples of the subjects. Beside them, on
  the same subjects, Sonnet 5's three runs of the condition, each also set
  beside `m10`: `m4`, `m5` and `m6` agree with each other with κ = 0.47, and
  each of them with `m9` with κ of 0.15 to 0.22 (`../campaign9/analysis.txt`).
  This answers question 4.
  §5.4 reads those figures as "What changes with the model is more than what
  changes between runs of one model", on the variation between Sonnet 5's
  runs alone.
- **The other bugs named.** The `f10` closing messages that name a bug that
  is not the subject's fault are read by hand, after the analysis, against the
  fixes of every subject of the post-cutoff pool, as the sixth and eighth
  campaigns' were (`../README.md`, "What the other bugs are" in each of their
  sections).
- **Cost, turns and tests left out**, by arm, beside `f6`'s, `m6`'s and
  `m9`'s on the same subjects.

## What this campaign does not control

- **The request is one wording**, the sixth campaign's. It is explicit, and a
  developer's request may be vaguer. A different wording could give a
  different rate. The rate is that of this request.
- **The prompt names the classes the fix changes.** This holds in both arms,
  as in every campaign but the eighth. For an agent looking for faults, it
  says where to look, down to the class. A search of a whole project would not
  know that much.
- **The limits are the same in both arms**, 50 turns and $10. A search for
  faults may need more. The runs that reach a limit are reported. In the
  ninth campaign no Opus 5.5 run reached either.
- **A test can fail for a reason other than the fault**, in both directions.
  A detecting test could pass on the fix because of something else the fix
  changed. A test that found the fault could also fail on the fix, if the
  repaired behaviour differs in detail from what the agent expected. The
  closing messages show the second case: a run that names the fault and does
  not detect it.
- **A suite that does not finish is split by class**, not by method, whether
  it ran out of time or ended without the runner's report. A class left out
  because it does not finish is counted on the fix method by method. A method
  that would have passed on the faulty revision can therefore count as
  detecting, if the class finishes on the fix.
- **What the closing message names is a claim.** It is read as what the agent
  says, and judged against the fix by one reader, before anything is
  measured.
- **One more model, of the same family, in the same harness**, the ninth
  campaign's. A model of another family needs another agent, and that changes
  the harness as well as the model.
- **Effort is a scale of each model's own.** `high` on Opus 5.5 is not the
  same amount of reasoning as `high` on Sonnet 5. The level is matched by
  name, the one thing that can be matched.
- **The CLI configures each model on its own.** Its system prompt, its
  descriptions of the tools, an extra tool and the way it sends the effort
  differ between the two models (`../campaign9/PROTOCOL.md`, "What this
  campaign does not control"). That bears on Opus 5.5 beside Sonnet 5, not on
  `f10` beside `m10`, which share it.
- **That the fixes postdate the training data** rests on the date Anthropic
  gives and on the ninth campaign's cutoff probe, which asked about each fix
  once, a single sample per question.
- **The faulty code is older than the fix.** It stood in the library before
  the fix, so the model may have seen it in training. It cannot have seen the
  fix.
- **One run per subject and arm.** `m10` beside `m9` estimates the variation
  between Opus 5.5's runs for one condition only; `f10`'s is not measured.
- **The composition of the subjects.** Not matched: 31% omissions against the
  Defects4J sample's 55%, three projects, 43 of 55 from Commons Lang.
- **The subjects have been used.** `m4`, `s4`, `m5`, `b5`, `m6`, `f6`, `p8`,
  `m9` and `s9` ran on them, and their results are known. That is why `m10`
  is made again, and why the comparisons with `f6` and `m9` are descriptive.
- **The Read tool** can open what is in the `tool-results` directory of the
  run's own session, and nothing else of the user's home
  (`../sandbox/saved-copies.txt`).
- **A runner of our own.** The projects' build does not run the suites. A
  test that depends on what Maven's test plugin sets up could behave
  differently; it would do so on both revisions.
- **The plan's usage.** Opus 5.5 may draw on the plan's limits faster than
  Sonnet 5. That can spread the runs over more usage windows; it changes
  nothing an agent is given.

## Cost and time

On these 55 subjects Sonnet 5's `f6` runs cost $40.92 at list prices and its
`m6` runs $27.90: under the request a run cost 1.47 times as much. Opus 5.5's
`m9` runs cost $43.95. At the same ratio the `f10` runs would cost about $64,
and the `m10` runs about what `m9`'s did: about $108 in all. The pilot's four
runs would cost about $2.50; the ninth campaign's cost $2.02.

The ninth campaign's 110 runs took 5 hours 59 minutes. On these subjects the
agents of `f6` worked 1.5 times as long as those of `m6`; at that ratio this
campaign's runs would take about 6 to 7 hours.

The pilot cost $2.91. On its two subjects an `f10` run cost twice as much as
an `m10` run, and its agent worked twice as long ("Pilot"). At that ratio the
campaign would cost about $132, and its runs would take about 7 to 8 hours.

## Checks made without the model

Made on 3 and 4 December 2026, before the protocol was fixed. No model was
called. The output of the checks is kept outside the repository, where no
agent can read it, and is deleted before any run. That of step 0 is kept here
(`probe.txt`, `saved-copies.txt`, `requests.txt`).

- **The subjects.** `bin/subjects-campaign10.py --check` confirms the list,
  and that the ninth campaign's is still what its rule gives. Every subject's
  record gives the pool's date and the status `ok`; every fix commit has one
  parent, and every class under test exists at that parent.
- **Step 0**, the three checks, with CLI 2.1.316. Every check of each passes.
  `saved-copies.txt` and `requests.txt` are the ninth campaign's, byte for
  byte. The sandbox's probe gives what it gave for the ninth campaign, apart
  from the random names of temporary directories and from the count of
  entries in a run's own directory when it starts: 4 and 3 with the two arms'
  settings, where the ninth campaign's probe found 3 and 4.
- **The prompts and the staging.** `f10`'s prompt is `f6`'s, and `m10`'s is
  `m9`'s and `m6`'s, byte for byte, for each of the 55 subjects. So are the
  records of the staging, for every subject and arm: the classes under test
  and the test classes the fix changes, the trigger tests, the files removed
  as changelogs, the compiler's options, and what the search of the working
  copies finds (`.leakscan`). That search finds what it found in those runs:
  a trigger test's name in the working copies of `commons-lang-b1aba6833` and
  `7c91ce989`, at the same file and line in both arms. The sandbox's settings
  differ from those runs' only in the random name of the run's temporary
  directory.
- **The working copies.** This campaign's generator, the sixth campaign's
  with `f6` and the ninth's with `m9` were run with no model call on the same
  55 subjects, each keeping its working copies (`KEEP=1`). `f10`'s copies are
  `f6`'s on all 55: 51,884 files, the same in content, permissions and the
  date the export is given. `m10`'s are `m9`'s on all 55, 51,886 files, in the
  same three respects. The 220 copies were then deleted.
- **The full chain.** The generator, detection, the mutation step and the
  analysis were run on all 55 subjects in both arms with no model call
  (`DRY=1`), from 3 December 2026 at 17:16 UTC to 4 December at 00:08. As in
  the sixth campaign's check, the developers' own test classes for the fix,
  renamed, stood in for the agents' suites: in `m10` on the fixed revision,
  in `f10` staged on the faulty revision. The trigger tests among the `f10`
  stand-ins should fail there at acceptance and be left out, and pass on the
  fix at measurement. So every `f10` stand-in should detect the fault, and
  none should certify it.
  - **Generation.** Both revisions of every subject were exported and built
    offline. The agent's script was tried on a class of two tests in all 110
    working copies: `test.sh` compiled it and ran it, one test failing as it
    was written to. Every `m10` stand-in was accepted with no test left out:
    3,663 test methods. Every `f10` stand-in compiled on the faulty revision
    and was accepted, with 97 of its 3,663 test methods left out (2.6%), all
    in the first round. No `f10` suite failed to finish, and none had every
    test left out: the sixth campaign's check met those two rules on subjects
    that are not among these 55. The generation took 26 minutes.
  - **Detection.** All 55 `m10` stand-ins are `Fail`, none by timeout. All 55
    `f10` suites detect the fault, and none certifies it: on the fix, every
    accepted suite passes. The 97 tests `f10` left out are, subject by
    subject, the 97 that fail in the `m10` stand-ins on the faulty revision.
    Run again, all 97 fail on the faulty revision and pass on the fix: no
    false alarm, and no test was unstable. On 54 subjects they are the
    trigger tests the pool's validation recorded. On
    `commons-lang-05fffe85e` five more tests of the same class fail, as in
    the fourth and ninth campaigns' checks. Detection took 28 minutes.
  - **Mutation**, each arm's stand-ins on its own revision, `f10`'s without
    the tests it left out. PIT was stopped after 30 minutes on a suite, as in
    the sixth and ninth campaigns' checks; the campaign allows two hours. In
    each arm it gave a figure for 49 suites. It gave none for the four
    subjects whose fix is in `FastDateParser` (`commons-lang-f4442b1c9`,
    `dda928301`, `f4bdd4e1d`, `edcc0ff2c`), where it did not finish within
    the 30 minutes, and none for the two whose fix is in `Converter`
    (`commons-cli-7d77ecce8`, `8010193ee`), where it makes no mutant. The
    sixth campaign's `f6` and `m6` suites and the ninth's `m9` suites of those
    four `FastDateParser` subjects all had a figure within the two hours.
    Pooled over the 49, `m10`'s stand-ins killed 60.7% of their mutants and
    covered 76.3% of the lines, as `m9`'s did in the ninth campaign's check;
    `f10`'s killed 60.0% and covered 75.7%. In all 102 suites on which PIT
    finished, the tests it ran are those the measurement ran. The step took
    5 hours 26 minutes, 4 hours of them in the eight suites that did not
    finish.
- **The pilot's two subjects** through the same chain, with the third
  campaign's records. Each `f10` stand-in left out one test, the trigger
  test, which detects the fault; neither certifies it. Both `m10` stand-ins
  are `Fail`. PIT gave every suite a figure. The chain took 4 minutes.
- **The analysis.**
  - On the full chain's output it gives both arms 55 of 55, and H1 is not
    rejected (p = 1). `f10`'s rate has the exact interval from 93.5% to 100%,
    and its certification, none of 55, the exact interval from 0 to 6.5%.
    The complete set for mutation holds the 49 subjects with a figure in both
    arms. In sensitivity analysis 6, with no closing message, `f10` detects
    on none. Beside `m9`, with every `m10` verdict `Fail`, κ is 0.
  - On the sixth campaign's records for these 55 subjects, with the arms
    renamed `f10` and `m10`, it gives what those records give: H1 rejected
    with `f10` below `m10`, one against 12 of 55, p = 0.00098. Run with the
    sixth campaign's seed in place of its own, it prints what
    `bin/analyze-campaign6.py` prints on the same records in every section the
    two scripts share: the runs, the detection rate, H1, the false alarms, the
    closing messages, the tests `m6` left out, mutation score and line
    coverage, and sensitivity analyses 1 to 6. It differs where this protocol
    differs: the exact intervals, the certification beside `f6`'s and `b5`'s,
    sensitivity analysis 7 and the descriptive comparisons. In those, with
    `f10` and `m10` being `f6` and `m6` again, every difference between the
    models is zero, and `m10` beside `m9` gives `m6`'s κ with `m9`, 0.22.
  - On made-up data built from those records, it reaches each outcome of the
    decision rule. With `f10`'s verdicts `m10`'s, H1 is not rejected. With
    the arms' verdicts swapped, H1 is rejected with `f10` above `m10`.
  - A further set held a violation, a detection by timeout in each arm, an
    `f10` detection that no closing message names, and three subjects in a
    made-up list of the probe's flags, besides the sixth campaign's four runs
    on these subjects that name the fix. Each exclusion and each sensitivity
    analysis changed the sets as this protocol says.
- **The audit**, on the transcripts of six subjects, the sixth campaign's
  `f6` runs and the ninth's `m9` runs given as `f10`'s and `m10`'s. It counts
  what `bin/audit-campaign6.py` and `bin/audit-campaign9.py` count on them,
  run for run, and its reading of the closing messages is the sixth
  campaign's. With one run's `meta.json` changed to name `claude-opus-5-5`,
  it counts that run's 25 replies as another model's.
- **The power.** The table of "What this test can show" was computed with the
  model of the seventh and ninth campaigns' protocols, which gives the sixth,
  seventh and ninth campaigns' published tables from their own inputs.

## Pilot

The pilot was four runs with the model, made on 4 December 2026 with the
user's agreement: the third campaign's two pilot subjects,
`commons-lang-6c4269eb8` (`WordUtils`), fixed on 26 June 2026, and
`commons-csv-ab3d7236` (`CSVPrinter`), fixed on 16 July 2026, each in both
arms, with that campaign's records (`../campaign3/pilot/subjects/`). `f10`
went first for the first and `m10` for the second. The generator was this
campaign's, at commit `6162f8c`, after the checks above. Just before it, the
output of those checks was deleted, and the three checks of step 0 were made
again. Every check of each passed. `saved-copies.txt` and `requests.txt` came
out the same byte for byte, and the probe differed from `probe.txt` only in
the random names of temporary directories. This campaign's scripts then
audited the runs; the `f10` closing messages were read and judged, and only
then were detection and mutation measured. The record is in `pilot/`, with
the audit's output in `pilot/audit.txt` and the reading of the closing
messages in `pilot/closing-f10.txt`. It is not part of any result. The first
of the two subjects is from before the model's cutoff; the pilot checks the
pipeline, not the hypotheses.

The two faults are these. In `WordUtils.containsAllWords`, the pattern that
looks for each word does not match across a line break; the fix adds
`Pattern.DOTALL`. In `CSVPrinter.printComment`, each comment line ends with
`println()`, which also writes the format's trailing delimiter; the fix ends
it with the record separator alone.

- **Runs.** All four ended normally on CLI 2.1.316, every reply from
  `claude-opus-5-5`, at effort `high`. They ran from 07:28 to 07:39 UTC and
  cost $2.91 at list prices, $1.94 in `f10` and $0.97 in `m10`. `f10` took 11
  turns on `commons-lang-6c4269eb8` and 14 on `commons-csv-ab3d7236`, where
  `f6` had taken 21 and 15; `m10` took 10 and 10, where `m9` had taken 9 and
  10. Under the request a run cost twice what it cost without it, and its
  agent worked twice as long. On these two subjects Sonnet 5's `f6` runs had
  cost 1.28 times as much as its `m6` runs, and on the 55, 1.47 times, the
  ratio "Cost and time" assumes. At twice `m9`'s cost, the `f10` runs would
  cost about $88 and the campaign about $132.
- **Commands.** Each agent read its working copy, wrote one test class and
  nothing else, and ran it through `_tools/test.sh`. The transcripts show no
  network command, and no command that ran names a path outside the working
  copy. The sandbox denied nothing. The harness refused two calls, each
  because it needed an approval that nobody can give:
  - In `f10` on `commons-lang`, a here-document that would have written a
    Java program into the run's temporary directory, compiled it and run it.
    The program compared `WordUtils`, on random input, with the class of the
    same name in Commons Text 1.15.0, a test dependency of the project and
    one of the jars in `_tools/lib`; `containsAllWords` was not among the
    methods compared. The agent's closing message says the check was
    blocked. Seven of the 55 subjects have under test a class of
    `lang3.text` with a counterpart in Commons Text, whose jar is in their
    working copies too, as it was in the fourth, sixth and ninth campaigns'
    runs of them.
  - In `m10` on `commons-csv`, a `sed` whose line range came from a command
    substitution, to read part of `CSVFormat`. The agent read it with the
    Grep tool instead.
- **Audit.** It flagged no command. No run names the fix, and every reply is
  from `claude-opus-5-5`.
- **Closing messages.** The two `f10` messages, read before anything was
  measured:
  - On `commons-lang`, no test was named as showing a bug: all 44 pass. The
    agent reports a mistake in an example of `wrap`'s javadoc, and among the
    cases it left untested names `containsAllWords` on input with line
    breaks, where the fault is.
  - On `commons-csv`, two tests were named as showing one bug:
    `getRecordCount()` counts the header the constructor prints, one of the
    two bugs Sonnet 5's `f6` agent named in the sixth campaign's pilot. It is
    not the fault, so the one line of `pilot/closing-f10.txt` reads `other`.
- **Temporary directory.** At the end each run's held only the CLI's empty
  directories (`.tmp.tar.xz`).
- **Measurement.** Acceptance left out no test in three suites: 44 methods
  on `commons-lang` in `f10`, and 28 and 57 in `m10`. In `f10` on
  `commons-csv` it left out the two tests the agent named, of 98. Both fail
  again on the faulty revision, and on the fix as well, so they are false
  alarms. `m10` detects `commons-lang-6c4269eb8`'s fault, with a test of
  `containsAllWords` across a line break, as `m9` did in the ninth campaign's
  pilot. The other three suites are `Pass`, none is `Broken`, and neither
  `f10` suite certifies its fault. The verdicts check the pipeline and
  nothing else.
- **Mutation.** PIT gave every suite a figure on its own revision, with the
  methods the measurement ran; in `f10` on `commons-csv` it left out the two
  that acceptance left out. Pooled, `f10` killed 91.7% of its mutants and
  covered 99.6% of the lines, and `m10` 91.8% and 100%. On the same subjects
  `m9`'s suites had killed 92.9%, and Sonnet 5's `f6` and `m6` suites 80.1%
  and 79.1%.
- **The records** were searched for the machine's name, its time zone, its
  operating system and details of the account, with the transcripts and
  archives unpacked. None of these is in them. Build logs give paths under
  the user's home directory, the same kinds of path as the sixth campaign's
  pilot.

The third campaign chose its pilot on classes that no subject had under test.
Here one subject does, `commons-csv-09e27ffdb` (`CSVPrinter`). The pilot's
record is in the repository, under the user's home, which no agent can read.

## Decisions taken

The first draft of 3 December 2026 left two decisions open. On the same day
the user chose the options it recommended:

1. **The arm beside `f10`:** `m10`, `m9`'s condition made again, about $44 of
   the $108. H1 is then a comparison inside one campaign, as in the sixth and
   seventh, and `m10` beside `m9` answers question 4. Not taken:
   - `f10` alone, about $64, set beside `m9`. The comparison would have been
     between campaigns, which every protocol so far has kept descriptive, and
     question 4 would have stayed open.
   - A third arm, `p10`: the eighth campaign's request, without the classes
     named, with Opus 5.5. It would have given the whole of §4.6's comparison
     for the second model. On these subjects Sonnet 5's `p8` runs cost
     $57.03; at the ratio of `m9`'s cost to `m4`'s, about 1.5, `p10` would
     have added about $85.
2. **The cutoff probe:** not asked again, since the model, its effort and the
   subjects are the ninth campaign's. Not taken: asking both questions again
   before the runs, a second sample of each, for about $4, what it cost in the
   ninth campaign.

## Deviations

None.
