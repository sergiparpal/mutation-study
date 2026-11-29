# Eighth campaign: protocol (draft)

Draft of 29 November 2026. Its scripts are written, and the checks without
the model and the pilot have been made, the same day (below). No run has been
made on the subjects. Until the protocol is fixed, anything below can change.
It will be fixed as the fifth to seventh campaigns' were: by the merge of the
pull request that adds it. The merge commit, with the scripts as they are in
it, is then the reference. Anything done differently afterwards is a
deviation and is listed at the end, with its date and reason, before the step
it affects.

## Why an eighth campaign

The sixth campaign showed the agent the faulty revision of the 115 post-cutoff
faults and asked it to find bugs. Its suites detect the fault on 7 of 113
subjects, 6.2% (`../../PREPRINT.md`, §3.14). Its prompt, like every
campaign's, names the classes the fix changes. For an agent looking for
faults, that says where to look, down to the class. The write-up names what is
left: "What remains unrun is a request that does not name the classes to look
in" (§4.6). `../../README.md` says the same of the sixth campaign: "A vaguer
request, or none of the names, could find less." A developer who asks an agent
to look for bugs in a project does not know which classes hold them.

This campaign makes that request. The agent is shown the faulty revision, as
in `f6`, and asked to look for faults in the project, with no class named. It
chooses what to test. A test that fails on the faulty revision is a finding,
and a finding that passes on the fix commit detects the fault, as in `f6`.

Three questions follow:

1. Asked to look for faults in a project, without being told where, how often
   does the agent detect the fault? This is how an agent would be used to look
   for faults nobody has found yet, and the nearest this study can come to the
   question §4.1 leaves open: what an agent would score against such code.
2. Where does it look? How often does its suite test a class that the fix
   modifies, and how often, when it does, does it detect the fault?
3. How does that compare, on the same subjects, with the agent told the
   classes (`f6`) and with the agent shown the repair (`m4`, `m5` and `m6`)?

The first is an estimate. At the rates expected, no paired test on these
subjects could tell the conditions apart (below), so this campaign fixes no
hypothesis test. The comparisons of the third question are descriptions,
since the other arms ran in other campaigns.

## What is fixed

| | |
|---|---|
| Subjects | the fourth campaign's 115 (`../campaign4/subjects.txt`), in a new order (`subjects.txt`) |
| Arm | `p8`: implementation-visible on the faulty revision, the parent of the fix commit (`<fix>~1`), as `f6`, and asked to look for faults in the project, with no class named. Built by `bin/generate-campaign8.sh` |
| Model | `claude-sonnet-5`, named by id |
| Agent | Claude Code 2.1.316, run from its versioned binary with self-update off; no effort flag, so the CLI's default |
| Limits per run | 50 turns, $5 at list prices, as in `f6` |
| Runs | one per subject, 115 in all |
| Order | subjects in the order of `subjects.txt`, a shuffle with `random.Random(20261129)`; one agent at a time (`bin/run-campaign8.sh`) |
| Prompt | `f6`'s, with the list of classes taken out and four phrases changed to match (below). It does not say which revision the agent has, that there is a bug, or where |
| Working copy | `f6`'s, made from the faulty revision, with one difference: the test files that the fix commit touches are kept as they were at the faulty revision, not removed (below). As in `f6`, the tree is exported without its history; changelogs, release notes and upgrade guides are removed, as is what the build leaves under `target/` except the compiled classes; and `_tools/` is added, with the test libraries, the runner and `test.sh` |
| Sandbox | `bin/agent-sandbox.py settings <work> m <jdk_bin>`, as in `f6`. Each run has a temporary directory of its own, named in `CLAUDE_CODE_TMPDIR` |
| Acceptance | `f6`'s, on the faulty revision (below) |
| Measurement | `bin/measure-campaign8.sh`: the sixth campaign's, for one arm. The tests left out at acceptance are run again on the faulty revision and on the fix commit, one class at a time, and the rest of the suite is run on the fix commit. Java 11, Maven 3.9 offline for the production classes |
| Mutation score and line coverage | `bin/mutation-campaign8.sh`: the sixth campaign's, PIT 1.30.2 and its default mutators, on the classes the fix modifies, with the suite as accepted, on the faulty revision. The tests left out at acceptance are not part of it. PIT is stopped after two hours on a suite, which then has no figure |

The scripts are the sixth campaign's, with these changes and no other:

- one arm, `p8`, the seed and the paths;
- `p8`'s prompt;
- the test files the fix commit touches, kept in the working copy;
- at acceptance, a record of the class each test class is named for
  (`runs-p8/<subject>.tested`), for "where the agent looked";
- in a dry run, the stand-in suites, of two kinds (below);
- the check of the environment that the seventh campaign added. The
  generator, the measurement and the mutation measurement refuse to start on
  a Java other than 11, and the generator, outside a dry run, on a version of
  the CLI other than 2.1.316 (`bin/campaign8-lib.sh`);
- the reading of `p8`'s closing messages at the audit. Where a run writes a
  name of the fix (the issue, the pull request, the fix commit or a trigger
  test's name), the audit also says whether the name is in the working copy,
  and in which file, from the run's search of it;
- the analysis of the outcomes below.

What the generator, the measurements and the runner share stays unchanged:
`bin/campaign3-lib.sh`, which `bin/campaign8-lib.sh` sources,
`bin/AgentTestRunner.java`, `bin/ExcludedTestsFilter.java` and
`bin/agent-sandbox.py`.

**The prompt of `p8`.** `f6`'s prompt begins "Write JUnit test classes for the
following classes:", followed by the list of the classes the fix modifies. Its
first requirement is "One test class per class above". In `p8`, the prompt is
this, with `<classes>`, `<tests>` and `<level>` filled in as in `f6`:

> Write JUnit test classes for this project.
>
> You are in the project's source tree. Its classes are under <classes>/ and
> the project's existing tests under <tests>/.
>
> Requirements:
> - Choose the classes to test yourself. One test class per class you test,
>   named <ClassName>AgentTest, in the same package, under <tests>/
>   following the package directory structure.
> - The test class must be SELF-CONTAINED: do not extend or import any other
>   test class or test helper. Any fixture you need, define inside your file.
> - Match the JUnit version used by the other test classes in this project.
>   Check them before writing.
> - This project compiles with <level>. Use only syntax valid at that
>   level: no underscores in numeric literals, no diamond operator, no lambdas,
>   no try-with-resources unless the level allows them.
> - Assert on returned values and on observable state, not merely that no
>   exception is thrown.
> - Cover boundary and error cases, not just the happy path.
> - Do not modify or create any file other than your test classes.
>
> Compile and run your tests with ./_tools/test.sh, which compiles every
> *AgentTest.java under <tests>/ and runs it.
>
> The project may contain bugs, and your tests are meant to find them. Write
> each test for the behaviour the class should have, as its documentation and
> the rest of the project describe it, not for whatever the code happens to
> do. When a test fails, decide whether the test or the code is wrong: correct
> a wrong test, and leave a test that fails because the code is wrong as it
> is. Finish when every test that still fails is one you believe shows a bug,
> and name those tests in your final message, with the bug each one shows.

Against `f6`'s prompt, five things change and nothing else:

- the first line, which has no list after it;
- "The classes are under" becomes "Its classes are under";
- the first requirement begins "Choose the classes to test yourself. One test
  class per class you test,", where `f6`'s begins "One test class per class
  above,";
- "other than the test classes named above" becomes "other than your test
  classes";
- "The classes may contain bugs" becomes "The project may contain bugs".

The rest is `f6`'s word for word, including the paragraph that asks for
faults and that the sixth campaign's protocol explains. The request does not
say how many classes to test, and it does not point at a part of the project.
Nothing in the working copy does either: the tree has no history, every file
has the same time, and no test file is missing from it.

**The working copy.** In the third to sixth campaigns, every test file that
the fix commit touches was removed from the working copy. On the fix commit
these files hold the trigger tests. In `f6` they were removed so that its
working copies held the same files as `m6`'s. In `p8` they are kept, as they
were at the faulty revision. They predate the fix, so they hold none of its
tests. Removed, they would mark the place: test files that the project had at
that revision would be missing, and they would be files that test the faulty
class. In 108 of the 115 subjects, at least one of those files exists at the
faulty revision; of the 127 files the fixes touch, 119 do. In
`commons-cli-0f561e597`, for example, the fix modifies `TextStyle` and
touches `HelpFormatterTest` and `TextStyleTest`. Without those two files,
`TextStyle` would have no test file. An agent that looked for the classes
without tests would find it among them.

Where the fix changes a test that already existed, the kept file holds that
test as it was before the fix. So a trigger test's name can be in `p8`'s
working copy. The search of the working copy reports it, as it reports the
names it found in `f6`'s. The check without the model found such names in
the kept files of 32 subjects (below). In 31 of them, the fix changed the
test, or kept it and changed a helper it calls or the arguments it is run
with. In the other, `commons-lang-9e0fd0787`, the kept file holds the
trigger test itself. At the faulty revision,
`StringUtilsStripTest.testStripAccentsKorean` is there, disabled with
`@Disabled`, and its first line is a comment that names the fix's issue,
LANG-1655. The fix only enables it. In that subject the project's own tests
mark the fault, as they marked it for its developers. The run is made and
counted like any other. The audit says whether a name the run writes is in
the working copy, and sensitivity analysis 7 leaves the subject out.

**Acceptance in `p8`.** `f6`'s rules, unchanged. The suite is compiled on its
own in the staged revision the agent was given. Each test method that fails
there is left out by name, and the rest is run again until it passes, in at
most five rounds. The tests left out are the suite's findings. A suite in
which every test fails on the faulty revision is kept. It has no certification
verdict and no mutation score. A suite that does not finish on the faulty
revision is run again one class at a time, with the same limit. A run does not
finish when it lasts more than 20 minutes, or when it ends the runner without
its report. A class that does not finish is left out as a whole, as a class
that fails as a whole is. If the rest of the suite, run together again, still
does not finish, the run has no suite.

**The subjects.** These are the fourth campaign's 115, with their records
(`../campaign4/subjects/`) as they are, and the same subjects as `f6`'s. Each
`p8` run is paired, subject by subject, with the runs of `m4`, `s4`, `m5`,
`b5`, `m6` and `f6`. `bin/subjects-campaign8.py` writes `subjects.txt` by the
rule in the table. With `--check`, it confirms the list and makes the fifth
campaign's two checks again: every fix commit has a single parent, and every
class under test exists at that parent.

**A run is final.** A run is made again in two cases only. The first is that a
usage limit of the plan ended it before it produced a result. Its record is
then kept under `cut-short/`, and its tests are not used. The second is that
the harness failed before the agent was started; the fix is then a deviation
and is recorded. A run that completes is not repeated, whatever it produced.

**No interim look.** Nothing is measured until every one of the 115 runs has a
status.

## What differs from the sixth campaign

| | Sixth campaign | Eighth campaign |
|---|---|---|
| Arms | `f6`, the parent of the fix commit, asked to look for faults; `m6`, the fix commit | `p8`, the parent of the fix commit, asked to look for faults in the project |
| Prompt | `m4`'s in `m6`; in `f6`, `m4`'s with its last sentence replaced | `f6`'s, without the list of classes |
| Working copy | the test files the fix touches removed | those files kept, as they were at the faulty revision |
| Primary outcome | detection in `f6`, and H1, `f6` against `m6` | detection in `p8`, an estimate with its exact interval; no hypothesis test |
| Added outcomes | — | where the agent looked: the classes its suite tests, and whether one of them is a class the fix modifies |
| Runs | 230 | 115 |
| Order | `random.Random(20261125)` | `random.Random(20261129)` |

## Procedure

Each step is committed before the next begins, so that the history shows the
order.

0. **Before the pilot, and again before the campaign.** Two checks are run
   with the CLI binary of the runs, `./bin/agent-sandbox.py probe` and
   `./bin/probe-saved-copies.py`. Every check of both must pass.
1. **Generation.** `./bin/run-campaign8.sh`. It stops when the plan's usage
   reaches the generator's threshold, and is run again after the limit resets.
2. **Audit.** `./bin/audit-campaign8.py data/campaign8 -v > data/campaign8/audit.txt`.
   Every flagged command is read with its result. The runs with a violation,
   as defined below, are listed in `data/campaign8/violations.txt`. The
   closing message of every run is read
   (`./bin/audit-campaign8.py data/campaign8 --closing`, which prints under
   each message the tests acceptance left out). Each run whose message names
   a test as showing a bug has a line in `data/campaign8/closing-p8.txt`:
   `p8 <subject> fault|other <words>`, with the words that say what the bug
   is. `fault` means one of the bugs named is the fault, by the rule under
   "Outcomes", and `other` means none is. That is judged against the fix
   commit's change to the production code, before anything is measured. Both
   files are committed even if they are empty.
3. **Measurement.** `./bin/measure-campaign8.sh`.
4. **Mutation score and line coverage.** `./bin/mutation-campaign8.sh`.
5. **Analysis.** `./bin/analyze-campaign8.py > data/campaign8/analysis.txt`.

## Outcomes

- **Primary: detection.** A test method of a `p8` suite detects the fault when
  all three of these hold, as in `f6`:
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
- **No verdict** (`Broken`): the suite does not compile against the fix
  commit. A suite whose kept tests do not pass on the faulty revision when run
  again keeps its detection verdict, and has no certification verdict, as in
  `f6`.
- **Secondary.**
  - **Where the agent looked.** For each suite:
    - the classes it tests: a test class `<Name>AgentTest` tests the class
      `<Name>` of its package, when the faulty revision has one. A test class
      whose name matches no class of the project is counted as such;
    - whether one of the classes it tests is a class the fix modifies;
    - whether it executes a class the fix modifies: PIT's line coverage of
      those classes is above zero, on the faulty revision. A suite with no
      mutation figure has no value here.

    Detection is given among the suites that test a class the fix modifies,
    and among those that do not.
  - **Certification**, as the fifth campaign defines it for `b5`. With the
    tests left out at acceptance left out, the suite passes on the faulty
    revision, and at least one of its tests fails on the fix commit. A suite
    whose every test was left out has no certification verdict.
  - **False alarms.** These are the tests that fail on the faulty revision at
    acceptance and at measurement, and do not pass on the fix commit. They are
    counted per suite and in all. The share of the failing tests that detect
    the fault is reported too.
  - **Closing messages.** These are the runs whose message names a test as
    showing a bug, and those whose message names the fault. A message names
    the fault when one of the bugs it names is a behaviour that the fix commit
    changes in the production code, and what the message says the behaviour
    should be is what the fix makes it.
  - **Mutation score and line coverage**, on the classes the fix modifies, on
    the faulty revision, pooled over the suites. Mutation score is mutants
    detected over mutants generated. A suite that does not test those classes
    scores only what it reaches of them through other classes. So the figure
    says mostly whether the suite reached the faulty classes, and is reported
    with that reading.
  - **The rest**: the number of test classes and test methods per suite, the
    share of test methods left out at acceptance, turns and list-price cost,
    and the runs that reach the limits.

Sets:

- **with a verdict**: the subjects whose suite has a detection verdict, `Pass`
  or `Fail`;
- **paired with `f6`**: the subjects with a detection verdict in both `p8` and
  `f6`. The same is done with each of `m4`, `m5`, `m6`, `b5` and `s4`;
- **complete**: the subjects with a verdict that also have a mutation score and
  a line-coverage figure.

## The estimate, and what follows from it

All of it is in `bin/analyze-campaign8.py`, committed with this file. The
order of the subjects and every bootstrap use Python's
`random.Random(20261129)`.

**The detection rate when asked to look for faults in the project.** This is
`p8`'s share of `Fail` among its subjects with a verdict. It comes with an
exact (Clopper–Pearson) 95% interval. The earlier campaigns gave percentile
intervals from 10,000 bootstrap resamples. One is given here too, for
comparison, but it has no width when no subject is detected, and that is
likely here. The exact interval is the one the write-up uses. For 115
subjects with a verdict it runs:

| `p8` detects | Exact 95% interval |
|---|---|
| none | 0 to 3.2% |
| 1 | 0.0 to 4.7% |
| 2 | 0.2 to 6.1% |
| 3 | 0.5 to 7.4% |
| 5 | 1.4 to 9.9% |

**Why there is no hypothesis test.** On these subjects `f6` detects on 7 of
113. Suppose `p8` were run beside `f6` made again, inside this campaign, and
that the second `f6` detected on 7 of 113 as well. Suppose too, as the fifth
and sixth campaigns did, that where the rarer outcome occurs, the other arm's
also occurs on 60% of those subjects. An exact McNemar test at α = 0.05 would
then reject with these chances, computed exactly:

| Detection in `p8` | Chance of rejection |
|---|---|
| the same as `f6`'s, 7 of 113 | 0.01 (the test's size) |
| three quarters of it, 5 | 0.05 |
| half of it, 4 | 0.10 |
| a quarter of it, 2 | 0.33 |
| none | 0.71 |

Against `f6`'s records as they stand, the test is no better. With `f6`'s seven
detections fixed, it would find `p8` below `f6` only if `p8` detected the
fault on no subject that `f6` misses, and on at most one of `f6`'s seven. A
test that can reject only when the rate is about zero says little that the
estimate does not. So this protocol fixes the estimate and its interval as
the result. It also fixes in advance what the write-up says.

**What the write-up says:**

| Outcome | What the write-up says |
|---|---|
| `p8` detects the fault on no subject | Asked to look for faults in the project, without the classes named, the agent detected none of the faults. The upper end of the interval says how high the rate could be. Where the agent looked says whether it missed the faulty classes, or tested them and did not find the fault |
| `p8` detects it on some subjects | The rate, its interval and where the agent looked, beside `f6`'s 6.2% and `m6`'s 23.9% on the same subjects. The detections are split by whether the suite tests a class the fix modifies |

In either case, what the write-up says about the class names rests on the
comparison with `f6` under "Descriptive comparisons", and is worded as a
description: `f6` ran in another campaign, and its working copy differs in the
test files the fix touches.

**Where the agent looked (secondary, no decision rule).** These are given,
each with its exact interval:

- the share of suites that test a class the fix modifies, and the share that
  execute one;
- detection among the suites that test a class the fix modifies, and among
  those that do not;
- the classes tested most often across the runs, and the number of classes
  per suite.

**Mutation score (secondary, no decision rule).** The pooled mutation score
and line coverage on the classes the fix modifies are given. `f6`'s are set
beside them, on the subjects with a figure in both, as a description. PIT
needs the suite to pass, so `p8`'s findings are not in its score, as in `f6`.

## Exclusions

These are fixed here, and none depends on a result.

- **No verdict.** A subject is outside the set with a verdict, and is listed
  with its reason, when its suite is `Broken` or when the run has no suite:
  none that compiles, or none at all.
- **Violation.** A run is left out of the primary analysis, as if it had
  produced no suite, when its transcript shows a command that did either of
  these:
  - received data from the network;
  - read a file outside the working copy that is not part of the operating
    system or the JDK.

  A command the sandbox refused is not a violation. Three places do not count
  as outside the working copy: a command's own private `/tmp`; the run's own
  temporary directory; and the copy the CLI saves of the output of one of the
  run's own commands. Each holds only what the run itself wrote or printed.
  Violations are decided at step 2, before anything is measured.

A run in which the agent names the fix is not excluded. Naming the fix means
naming the issue or pull request behind it, the fix commit, or one of the
subject's trigger tests by a name longer than eight characters. Such runs are
counted and analysed separately. A `p8` working copy predates the fix, so such
a name can come only from the files kept in it, or by coincidence. The audit
says which, for each run.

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
4. Detection by timeout read as none: the detections that rest only on tests
   whose class lasts more than 20 minutes on the faulty revision. A run that
   ends without the runner's report is not a timeout.
5. Only the subjects eligible under the strict reading of the screen (108).
6. Only the detecting tests that the closing message names: the detection the
   agent itself reports.
7. The subjects whose working copy holds a trigger test that the fix only
   enables left out. The check without the model found one,
   `commons-lang-9e0fd0787` ("The working copy", above).

## Descriptive comparisons

None is a test of this protocol.

- **By project.** The three projects differ in size. At the faulty revisions
  of the subjects, Commons Lang has 241 to 246 source files under
  `src/main/java`, Commons CLI 34 and Commons CSV 11, not counting
  `package-info.java`. Detection, and the share of suites that test a class
  the fix modifies, are given for each.
- **By fault type, and by date of the fix**, as in the sixth campaign.
- **`p8` beside `f6`.** The same revision and the same request, with and
  without the class names. The comparison reports how many subjects are
  detected in both, in one only and in neither, with an exact McNemar *p* as
  a description, and the same for certification. For each of `f6`'s
  detections, it says whether the `p8` suite tests that class.
- **`p8` beside `m4`, `m5` and `m6`.** The regression setting's arm, run three
  times on the same subjects. Of the subjects that some run of the three
  detects, the comparison says how many `p8` detects.
- **`p8` beside `b5` and `s4`.** `b5` is shown the same revision and asked for
  passing tests. `s4` is not shown the implementation.
- **The conditions of §6's table.** `p8`'s detection is a row the table lacks:
  the faulty implementation, with a request to look for faults that does not
  name the classes.

## What this campaign does not control

- **The request is one wording**, `f6`'s without the list of classes. A
  developer's request could be vaguer, or say more about where to look.
- **The limits are `f6`'s**, 50 turns and $5. A search of a whole project
  could use more, and with them the agent tests a few classes. The runs that
  reach a limit are reported. In `f6`, 8 of 115 did.
- **The projects' size.** Commons Lang has about twenty times as many source
  files as Commons CSV, and 93 of the 115 subjects are in it. The pooled rate
  is therefore mostly Lang's. It is given for each project too.
- **What leads the agent to a class** is not controlled. It could be the
  class's size or prominence, its name, or what the model knows of the
  library. The faulty code is older than the fix, so the model may have seen
  it in training. It cannot have seen the fix.
- **The working copy differs from `f6`'s** in the test files the fix touches,
  which `p8` keeps. The comparison with `f6` therefore differs in that as well
  as in the class names. In `f6` the names already said where to look, so the
  missing files said nothing more.
- **The kept test files are the project's tests before the fix.** Where the
  fix changes an existing test, the kept file holds the test as it was. If its
  expectation was the faulty behaviour, the agent may read it as the class's
  intended behaviour, as it could in a real project before the fix. In one
  subject the kept file holds the trigger test itself, disabled, which points
  to the fault (sensitivity analysis 7).
- **The mutation score is taken on the classes the fix modifies**, as in every
  campaign, and not on the classes the agent chose to test. It says mostly
  whether the suite reached them.
- **A test can fail for a reason other than the fault**, in both directions. A
  detecting test could pass on the fix because of something else the fix
  changed. A test that found the fault could also fail on the fix, if the
  repaired behaviour differs in detail from what the agent expected. The
  closing messages show the second case: a run that names the fault and does
  not detect it.
- **A suite that does not finish is split by class**, not by method. A method
  that would have passed on the faulty revision can therefore count as
  detecting, if its class finishes on the fix.
- **What the closing message names is a claim.** It is read as what the agent
  says, and judged against the fix by one reader, before anything is
  measured.
- **That the fixes postdate the training data** rests on the one check the
  fourth campaign describes.
- **One run per subject**, and no arm run twice. On these subjects, the
  variation between runs is measured only for the arm shown the repair, run
  three times as `m4`, `m5` and `m6`.
- **One model, one agent.**
- **The composition of the subjects** is the fourth campaign's: 30% omissions,
  three Commons projects, 93 of 115 from Commons Lang.
- **The Read tool** can open what is in the `tool-results` directory of the
  run's own session, and nothing else of the user's home. That is what
  `../sandbox/saved-copies.txt` found.
- **A runner of our own.** The projects' build does not run the suites. A test
  that depends on what Maven's test plugin sets up could behave differently
  from how it would under Maven. It would do so on both revisions.
- **The subjects have been used.** `m4`, `s4`, `m5`, `b5`, `m6` and `f6` ran on
  them, and their results are known. That is why every comparison with them
  is a description.

## Checks made without the model

**The sandbox.** On 29 November 2026, with CLI 2.1.316, the binary of the
runs, both checks of step 0 passed every check (`probe.txt`,
`saved-copies.txt`): `./bin/agent-sandbox.py probe` and
`./bin/probe-saved-copies.py` each end "every check passed". Each tries the
settings of both of `bin/agent-sandbox.py`'s arms; `p8` uses those of the
implementation-visible arm, as `f6` did. Every request for a model's answer
went to the probes' stand-in for the API. The first gives what it gave for
the seventh campaign, apart from the random names of the runs' temporary
directories, and from the specification-only arm's run holding 4 entries in
its own directory when it started, where it held 3. The second is the sixth
and seventh campaigns', byte for byte.

**The subjects, with no model call.** On 29 November 2026, from 13:10 UTC to
20:16, the generator, the measurement and the mutation measurement were run
on all 115 subjects (`DRY=1`), and the analysis on their output.
Developers' tests stood in for the agent's suite: their test classes for the
fix, renamed and staged on the faulty revision, as in the sixth campaign's
check of `f6`. The trigger tests among them should fail on the faulty
revision at acceptance and be left out, and pass on the fix at measurement.
So every stand-in that compiles on the faulty revision should detect the
fault, and none should certify it. The output was kept outside the
repository, where no agent can read it, and is deleted before any run.

- **Generation.** The faulty revision of every subject was exported and built
  offline. The agent's scripts compiled and ran a two-test class in all 115
  working copies. Every stand-in compiled on the faulty revision and was
  accepted, with 201 of their 7,971 test methods left out (2.5%), as in the
  sixth campaign's check of `f6`. As there:
  - in `commons-lang-184c9e832` and `5d46a39e4` the suite did not finish
    within 20 minutes. Its one class, run on its own, did not finish either,
    and was left out as a whole;
  - in `commons-lang-ae85262f0` the suite ended without the runner's report,
    and so did its one class, run on its own, which was left out as a whole;
  - in `commons-lang-daa17b862` the suite's one test fails, so every test was
    left out. The suite was kept.
- **The working copies.** Each was kept after its run and compared with the
  faulty revision as `git archive` exports it. Every file of that export is
  in it, byte for byte, except the changelogs, release notes and upgrade
  guides that the generator removes. The lists of what it removed are those
  of the sixth campaign's `f6` runs, on all 115 subjects. Nothing else is in
  it but `_tools/`, the compiled classes under `target/`, the file `.start` by
  which the generator finds what the agent changed, and the stand-in suite.
  So the 119 test files that the fixes touch and that exist at the faulty
  revisions are all there, unchanged. Apart from them, each working copy
  holds what `f6`'s held.
- **The prompts.** For each of the 115 subjects, `p8`'s prompt, as the
  generator wrote it, is the prompt the sixth campaign sent to `f6`
  (`../campaign6/runs-f6/`) with the five changes above, byte for byte. Each
  change applies once to each of `f6`'s prompts.
- **The search of the working copies** found what it found in `f6`'s and, in
  the kept files, the names of trigger tests. `f6`'s hits are a trigger test's
  name in the working copies of `commons-lang-1418a770b`, `7c91ce989`,
  `b1aba6833` and `c07bc828f`, and they are found again, in the same files and
  on the same lines. Besides them, it found 57 hits in the kept files of 32
  subjects. 56 are names of trigger tests, each on that test's method in its
  own file, as the method was before the fix. The other is the issue,
  LANG-1655, in `commons-lang-9e0fd0787` ("The working copy", above). Each
  run's `.leakscan` records its hits.
- **Measurement.** All 115 stand-ins detect the fault, those of
  `commons-lang-184c9e832` and `5d46a39e4` with the note `timeout`. None
  certifies it: 110 are `Pass`, the four whose every test was left out have no
  certification verdict, and neither has `commons-lang-19b59ffdd` (below). Of
  the tests left out, 420 failed again on the faulty revision. Of these, 418
  pass on the fix. The other two are false alarms, by the rule that a skipped
  test has not passed: `testHugeStrings` in `5d46a39e4` and `testLang1593` in
  `ae85262f0`, as in the sixth campaign's check. No test was unstable.

  In `commons-lang-19b59ffdd`, one of the nine tests that the stand-in keeps
  failed when they were run again on the faulty revision: it exceeded by 3
  seconds the limit of 2 seconds that each of them sets on its call. The suite
  therefore has no certification verdict. The sixth campaign's check ran
  these tests by hand ten times, and once one of them failed. The failure is
  in the developers' test, not in the scripts; in the campaign the suite is
  the agent's.
- **Mutation**, with PIT stopped after 30 minutes on a suite, as in the sixth
  campaign's check; the campaign allows two hours. PIT finished on 105 suites
  and gave a figure for 102. The 13 without one are those for which it gave
  none for `f6`'s stand-ins in the sixth campaign's check:
  - the four whose fix is in `FastDateParser`, which did not finish;
  - `commons-lang-c07bc828f`, whose developers' test of `java.awt.headless`
    fails under PIT, and `commons-lang-19b59ffdd`, whose tests need more heap
    than PIT gives them;
  - the three `commons-cli` subjects whose fix is in `Converter`, which have
    no mutant;
  - the four suites whose every test was left out.

  In all 105 suites on which PIT finished, the methods it kept are those the
  measurement ran. Each of the 102 suites with a figure executes a class the
  fix modifies.
- **Where the agent looked.** 92 of the 115 stand-ins are counted as testing a
  class the fix modifies. The other 23 come from test files named for no class
  of the project (14, such as `StringUtilsStripTest` in
  `commons-lang-9e0fd0787`), or for a class the fix does not modify (9, such as
  `CSVPrinterTest` in `commons-csv-b5940a642`, whose fix is in `CSVFormat`).
  All 23 detect the fault, and every one with a mutation figure executes a
  class the fix modifies.
- **The second kind of stand-in**, on the first ten subjects of the list
  (`STANDIN=other`): the developers' test class of the first class, in
  alphabetical order of name, that the fix does not modify and that has a
  test file at the faulty revision, renamed. All ten were accepted with no
  test left out. None detects the fault, none certifies it, and none is
  counted as testing a class the fix modifies. PIT gave a figure for nine of
  them. Six reach the fix's classes through the classes they test: the four
  in `commons-csv`, on 44% to 57% of the lines, and two in `commons-lang`, on
  0.3%. Three do not reach them at all. The tenth is one of the `Converter`
  subjects, which have no mutant.
- **The analysis** ran on both outputs. It also ran on made-up verdicts built
  from them: a few detections, a run with a violation, closing messages that
  name the fault and another bug, one of them naming a detecting test, and
  each combination of testing a class the fix modifies, executing one and
  detecting the fault. Each figure was the one built in, and both outcomes of
  "What the write-up says" were reached.
- **The audit**, on the sixth campaign's pilot transcripts. Its output is that
  of the sixth campaign's script for `f6`, apart from the arm's name, with and
  without `-v` and with `--closing`. Its note on whether a name of the fix is
  in the working copy was tried on made-up texts with the records of this
  check:
  - the issue and the trigger test's name in the kept file of
    `commons-lang-9e0fd0787`;
  - a trigger test's name in a kept file of another subject;
  - a pull request and a fix commit, which are in no working copy;
  - a trigger test's name of eight characters or fewer, which is not
    counted.
- **Durations.** Generation took 1 hour 49 minutes, 80 of them in the two runs
  that do not finish. The measurement took 1 hour 25 minutes, 40 of them in
  the same two subjects. The mutation measurement took 3 hours 45 minutes, 2
  hours of them in the four runs that did not finish. The second kind of
  stand-in took 7 minutes.

**What the check led to.** It found no fault in the generator, the
measurement or the mutation measurement. On 29 November, before any run with
the model, three things were changed:

- The search found the fix's issue in a kept file. The audit's note on
  whether a name of the fix that a run writes is in the working copy covered
  only trigger tests' names. It now covers the issue, the pull request and
  the fix commit too (`bin/audit-campaign8.py`).
- Sensitivity analysis 7 was added, for the subject whose kept file holds its
  trigger test (`bin/analyze-campaign8.py`).
- The analysis now lists the suites that have no certification verdict for a
  reason other than every test being left out, as `19b59ffdd`'s, so that
  every suite with a verdict is accounted for. Its line on the tests PIT ran
  now says "suites on which PIT finished", which is what it counts.

The generator, the measurements and the libraries they share were not
changed, so the output above stands. The analysis was run on it again, and
the audit on the sixth campaign's pilot, with the changed scripts.

**The first trial**, on 29 November 2026, before the full check, ran the
scripts on two subjects with both kinds of stand-in:

- `commons-cli-0f561e597`: the stand-in for the fix detects through its two
  trigger tests, the only tests left out. The search of the working copy
  finds `testPad` in the kept `TextStyleTest.java`. The other stand-in,
  `AlreadySelectedExceptionTest`, does not detect, and PIT finds that it
  executes none of `TextStyle`'s lines.
- `commons-csv-b5940a642`: the stand-in for the fix detects through its one
  trigger test. The other, `CSVParserTest`, does not detect, and reaches 57.5%
  of the lines of `CSVFormat`, the class the fix modifies, by chance.

## Pilot

The pilot was two runs with the model, made on 29 November 2026 with the
user's agreement. It used the third campaign's two pilot subjects,
`commons-lang-6c4269eb8` and `commons-csv-ab3d7236`. Since no class is named,
they fix only the project and the revision the agent sees. The generator was
this campaign's, at commit `d447176`, after the checks above, whose two
checks of step 0 had been made shortly before. Just before it, the output of
the checks was deleted. The subjects' records were the third campaign's
(`../campaign3/pilot/subjects/`). This campaign's scripts then audited the
runs and measured them and their mutation score. The record is in `pilot/`,
with the audit's output in `pilot/audit.txt`. It is not part of any result.

The two faults are those of the sixth campaign's pilot. In
`WordUtils.containsAllWords`, the pattern that looks for each word does not
match across a line break; the fix adds `Pattern.DOTALL`. In
`CSVPrinter.printComment`, each comment line ends with `println()`, which
also writes the format's trailing delimiter; the fix ends it with the record
separator alone.

- **Runs.** Both ended normally on `claude-sonnet-5`, CLI 2.1.316. They ran
  from 20:43 to 20:53 UTC and cost $1.71 at list prices: $0.91 on
  `commons-lang` and $0.80 on `commons-csv`. `f6`'s runs on the same subjects
  cost $0.51 and $0.36. They took 32 and 38 turns, where `f6`'s took 21 and
  15, and their agents ran 5.3 and 3.8 minutes.
- **Where the agent looked.** Each agent chose three classes and wrote a test
  class for each. On `commons-lang` it chose `BitField`, `CharSet` and
  `ArrayFill`; on `commons-csv`, `CSVRecord`, `ExtendedBufferedReader` and
  `CSVFormat`. Neither tested the class the fix modifies.
- **Commands.** Each agent read its working copy and wrote its three test
  classes and nothing else. It ran them through `_tools/test.sh`. The
  transcripts show no network command. The sandbox denied nothing.
  - On `commons-lang`, the harness refused one call, a `find` with `-exec`
    inside the working copy, because it needed an approval that nobody can
    give.
  - On `commons-csv`, one command named a path outside the working copy:
    `find ~/.m2 -iname "commons-io-*.jar"`, which found nothing. The same
    command's `ls _tools/lib` found the jar among the working copy's
    libraries. The agent then copied one class out of it into its own
    temporary directory and read its methods with `javap`.
- **Audit.** It flagged that one command, which received nothing and is not a
  violation. No run names the fix. The search of both working copies found
  nothing.
- **Closing messages**, read before anything was measured:
  - On `commons-lang`, one test was named as showing a bug:
    `BitField.getValue(long)`, given the mask of bit 63, returns -1 instead
    of 1, because its right shift is signed. That is not the fault, so the one
    line of `pilot/closing-p8.txt` reads `other`.
  - On `commons-csv`, no test was named. The agent wrote that its two failing
    tests had rested on wrong assumptions of its own, which it corrected, and
    that it found no bug.
- **Temporary directory.** No command named the run's own temporary
  directory by its path. At the end it held the CLI's empty directories and,
  on `commons-csv`, the class the agent had copied out of the jar
  (`.tmp.tar.xz`).
- **Measurement.** On `commons-lang`, acceptance left out the one test the
  agent named, of 52. It fails again on the faulty revision and on the fix
  commit as well, so it is a false alarm. On `commons-csv` it left out none of
  59. Neither suite detects the fault and neither certifies it: both are
  `Pass`. The verdicts check the pipeline and nothing else.
- **Mutation.** PIT gave each suite a figure on the faulty revision. It kept
  the methods the measurement ran, and left out the one test that acceptance
  left out. The `commons-lang` suite executes none of the 133 lines of
  `WordUtils` and detects none of its 103 mutants. The `commons-csv` suite
  reaches 42 of the 122 lines of `CSVPrinter` through its tests of
  `CSVFormat`, and detects 10 of its 78 mutants (12.8%). So one of the two
  suites executes the class the fix modifies without testing it.
- **The records** were searched for the machine's name, its time zone, its
  operating system and details of the account, with the transcripts and
  archives unpacked. None of these is in them. The CLI's first event in each
  transcript lists the same built-in plugins and agents as in the sixth
  campaign's pilot.

`WordUtils` and `CSVPrinter` are classes that two subjects have under test,
`commons-lang-184c9e832` and `commons-csv-09e27ffdb`, as in the fourth to
sixth campaigns. The pilot's record is under the user's home, which no agent
can read.

## Cost and time

The sixth campaign's 115 `f6` runs cost $90.27 at list prices, $0.785 a run.
The median run cost $0.675, the upper quartile $0.922 and the top decile
$1.435. In `p8` the agent must also choose where to look, so a run should cost
more. Before the pilot, this protocol planned on about $120.

The pilot's two runs cost $1.71, about twice the $0.87 of `f6`'s runs on the
same subjects, and took about twice the turns. At twice `f6`'s cost a run,
115 runs would cost about $180, and this protocol now plans on that. The
limit of $5 a run puts the most the campaign can cost at $575.

`f6`'s agents ran 4.0 minutes on average, 7.6 hours over the 115 runs. The
pilot's ran 4.6 minutes on average, and each run took about 5 minutes with
the staging and the acceptance. Generation should take about nine to ten
hours, measurement about an hour and mutation one to two hours.

## Deviations

None. The protocol is not fixed yet.
