# Mutation Score Understates Oracle Provenance

### Agent-Generated Test Suites on Defects4J and on Post-Cutoff Faults, With and Without the Implementation

*Draft.*

---

## Abstract

Evaluations of test generation on Defects4J generate a suite on the fixed
revision of a bug and run it on the buggy one. A language-model agent reads
the code it tests, so there it reads the repair. We generated suites with
Claude Code, with and without the implementation, in ten campaigns, the last
nine under protocols fixed before their runs; eight use Claude Sonnet 5 and
two Claude Opus 5.5. On 36 Defects4J bugs, real-fault detection falls from
56% to 19% without the implementation, and mutation score from 54% to 39%:
detection loses 65% of its value and mutation score 28%, a gap of 37 points
(95% interval 12 to 59). On 112 faults fixed after the model's training data,
detection is 19% against 3%, and the suites that detect less have the higher
pooled mutation score. Shown the faulty revision of those faults and asked to
look for faults, the agent detects 6%, where the regression setting credits
it with 24%; asked for passing tests, its suites lock the fault in on 6%. On
Defects4J, asked to look, it detects 10% against 54%; told only to look in
the project, none of 112. With Claude Opus 5.5, on 54 faults fixed after its
training data, the arms detect 63% and 11%, and asked to look it detects 9%
against 61%. A mutation score measures how firmly a suite pins down the code
it was written against, not whether that code was right, and detection
figures for agent-written suites should state what the agent could read.

---

## 1. Introduction

Evaluations of automated test generation on Defects4J follow a standard
protocol: check out the **fixed** revision of a bug, generate a test suite
against it, then run that suite against the buggy revision and record whether
any test detects the fault. The protocol is natural — the fixed revision is the
one that compiles and passes its own tests — and it is what Defects4J's own
`run_bug_detection.pl` implements.

For search-based generators such as EvoSuite this is unproblematic. For a
language-model agent it is not. The agent *reads* the code it is generating
tests for, and on the fixed revision that code already contains the repair. A
test written to pin down current behaviour therefore detects the fault by
construction, without the agent having reasoned about correctness at all. The
measured detection rate conflates two things: the agent's ability to write
tests, and its ability to transcribe a repair it was shown.

This paper separates them. We generate two test suites per bug with the same
agent and the same model, under two conditions built to differ in one thing:
whether the agent can read the implementation. In the **implementation-visible**
arm it works in the project's source tree at the fixed revision. In the
**specification-only** arm it works in a sandbox containing generated javadoc
and a compiled jar, never sees source, and cannot execute its tests.

We made the comparison twice on the same forty bugs. The first campaign ran
both arms on Defects4J checkouts as they come. An audit of it (§3.9) found that
such a checkout tells the agent more than the code does — Defects4J's own
files name the bug and the tests that expose it — and that nothing enforced
what the prompts forbade or recorded what the agents did. The second campaign
(§2.10, §3.10) closes those gaps and was run under a protocol committed before
its first run: hypotheses, tests, exclusions, and what the paper would say for
each outcome, including withdrawing its title's claim. It is the result this
paper rests on. In both, the arms differ in more than the one thing intended;
§5.1 lists every difference we know of.

In the second campaign, over the 39 bugs with a verdict in both arms,
real-fault detection falls from **56% to 18%**. Sixteen faults are detected by
the implementation-visible arm alone and one by the specification-only arm
alone; an exact McNemar test gives *p* = 2.7 × 10⁻⁴.

**The usual metrics move, but far less.** On the 36 bugs with every
measurement in both arms, mutation score falls from 54% to 39% and line
coverage from 85% to 71%. Detection loses 65% of its value, mutation score 28%
and coverage 16%; the gap between the first two losses is 37 points, with a
95% interval of 12 to 59. The specification-only suites are weaker than the
implementation-visible ones on every count, but by nothing like a factor of
three. What differs most is where their expectations came from.

Both campaigns are on Defects4J, which is public and older than the model.
The third and fourth campaigns (§2.11–§2.12, §3.11–§3.12) took the second's
conditions to faults fixed upstream after the model's training data ends. On
28 such faults the test does not reject (*p* = 0.25). On 115 more, in a
sandbox tightened after the third's audit, the arms detect 19% and 3% over 112
subjects (*p* = 4.0 × 10⁻⁵), and the claim in the title holds there too:
pooled over the mutants, the specification-only suites score higher on
mutation, 50% against 44%, while detecting 3 of the faults against 19. Recall
of the benchmark therefore does not account for the effect, though the corpora
differ in more than their date, and we cannot say how much of the Defects4J
figure is recall that the source cues.

The regression setting shows the agent the repair. The fifth to eighth
campaigns (§2.13–§2.16, §3.13–§3.16) showed it the faulty revision instead.
Asked for passing tests, its suites lock the fault in on 7 of the 115
post-cutoff subjects, where the arm that reads the repair detects it on 26:
the sign of the effect follows the revision the agent reads, but its size
does not. Asked to look for faults, the agent detects the fault on 7 of 113
subjects against 27, and on Defects4J's buggy versions of the forty bugs on 4
of 39 against 21. So the regression setting credits it with about four times
what it finds when asked on the post-cutoff faults, and about five times on
Defects4J. In these three comparisons the suites that find less score as high
on mutation as those that read the repair, or higher. Asked to look for
faults in the project, with no class named, the agent detects none of 112.

The ninth and tenth campaigns (§2.17–§2.18, §3.17–§3.18) made the fourth's and
the sixth's comparisons with a second model, Claude Opus 5.5, on the 55 of the
fourth campaign's faults fixed after its training data. Its arms detect the
fault on 34 and 6 of 54 subjects (*p* = 5.8 × 10⁻⁸), where Sonnet 5's had
detected 9 and 2, and the claim in the title holds again: detection falls by
81% between the arms and mutation score by 8%. Asked to look for faults, it
detects the fault on 5 subjects, against 33 when it reads the repair (*p* =
7.7 × 10⁻⁷). It finds more than Sonnet 5 did when asked, 5 faults against 1,
but the regression setting credits it with more again: with the stronger
model the setting overstates more, not less. Table 1 lists the ten campaigns.

**Table 1.** The ten campaigns. Detection counts the subjects whose fault the
suites detect, over the subjects with a verdict in both arms; the fifth
campaign's first arm is counted where its suite certifies the fault. The
difference is the first arm's rate minus the second's, in points, with its
95% bootstrap interval, and *p* is the exact McNemar test. H2 is the gap
between the falls in detection and in mutation score (§2.10), in points,
where it was computed.

| Campaign | Subjects | Model | Arms: what the agent reads | Detection | Difference [95% CI] | *p* | H2 [95% CI] |
|---|---|---|---|---|---|---|---|
| 1 (§3.1) | 40 Defects4J bugs | Sonnet 5 | fixed revision / javadoc | 26/36 vs 5/36 | — | 9.5 × 10⁻⁷ | — |
| 2 (§3.10) | the same 40 | Sonnet 5 | fixed / javadoc | 22/39 vs 7/39 | 38.5 [20.5, 56.4] | 2.7 × 10⁻⁴ | 37.3 [12.0, 59.0] |
| 3 (§3.11) | 28 post-cutoff faults | Sonnet 5 | fixed / javadoc | 8/23 vs 5/23 | 13.0 [0.0, 26.1] | 0.25 | 28.9 [−7.2, 66.6], computed afterwards |
| 4 (§3.12) | 115 post-cutoff faults | Sonnet 5 | fixed / javadoc | 21/112 vs 3/112 | 16.1 [8.9, 23.2] | 4.0 × 10⁻⁵ | 99.2 [73.8, 120.9] |
| 5 (§3.13) | the fourth's 115 | Sonnet 5 | faulty, asked for passing tests / fixed | 7/115 certified vs 26/115 | −16.5 [−24.3, −8.7] | 1.6 × 10⁻⁴ | — |
| 6 (§3.14) | the fourth's 115 | Sonnet 5 | faulty, asked to look for faults / fixed | 7/113 vs 27/113 | −17.7 [−25.7, −10.6] | 3.6 × 10⁻⁵ | — |
| 7 (§3.15) | the 40 Defects4J bugs | Sonnet 5 | faulty, asked to look for faults / fixed | 4/39 vs 21/39 | −43.6 [−61.5, −25.6] | 7.6 × 10⁻⁵ | — |
| 8 (§3.16) | the fourth's 115 | Sonnet 5 | faulty, asked to look in the project | 0/112, exact interval to 3.2% | — | — | — |
| 9 (§3.17) | 55 of the fourth's | Opus 5.5 | fixed / javadoc | 34/54 vs 6/54 | 51.9 [37.0, 66.7] | 5.8 × 10⁻⁸ | 73.2 [55.7, 89.0] |
| 10 (§3.18) | the ninth's 55 | Opus 5.5 | faulty, asked to look for faults / fixed | 5/54 vs 33/54 | −51.9 [−66.7, −35.2] | 7.7 × 10⁻⁷ | — |

Contributions:

1. A controlled measurement of how much of an agent's apparent
   fault-detection ability depends on its reading the repaired implementation,
   with the conditions enforced and the analysis fixed in advance: on
   Defects4J, about two thirds of it. That the regression evaluation setting
   flatters generated suites is not a new observation — Dinella et al. state
   it in 2022 and Huang et al. measure it for prompted models (§6) — but to
   our knowledge it has not been quantified for an agent that reads the
   codebase.
2. The finding, tested as a pre-specified hypothesis on Defects4J, on faults
   that postdate the model's training data and with a second model, that the
   metrics reported alongside detection register far less of the difference
   than detection does (§4.2). This bears on how agent-written suites are
   evaluated and on proposals to use mutation feedback to improve them.
3. The condition the regression setting leaves out, measured on real faults:
   the agent shown the faulty revision, asked for passing tests or asked to
   look for faults, with and without the classes named (§3.13–§3.16, §3.18,
   §4.6).
4. A bound on what a standard Defects4J checkout adds on top of the repaired
   code (§3.9, §3.10), and evidence that an instruction is not a control:
   told not to inspect the compiled classes, 22 of 40 specification-only
   agents tried, in runs where a sandbox stopped them and a transcript shows
   it.
5. What specification-only generation does catch (§3.3, §3.4), beside an
   EvoSuite baseline that finds faults the agent does not (§3.5) and a probe
   of what the model recalls with no code in context (§3.7).
6. A record that can be checked: for every campaign after the first, a
   protocol committed before its runs, every message of every run kept and
   audited, and scripts that recompute the figures from the kept data (Data
   availability).

---

## 2. Method

§2.1 to §2.9 describe the first campaign and the measurements made around it.
§2.10 to §2.18 describe the second to tenth campaigns, each by what it changes
in the campaign it starts from. Table 1 (§1) lists the ten.

### 2.1 Subjects

Defects4J v3.0.1 under Java 11, with `TZ=America/Los_Angeles` as the framework
requires. Each Defects4J bug provides a buggy and a fixed revision of a real
project, isolated from unrelated changes, together with the developer tests
that expose the fault (its *trigger tests*).

Forty bugs were drawn across four projects with deterministic random selection,
fixed before any data was collected and never revised afterwards:

```bash
defects4j bids -p Lang | shuf -n 12 --random-source=<(yes) | sed 's/^/Lang,/'
for p in Csv Gson Cli; do
  n=$([ $p = Cli ] && echo 8 || echo 10)
  defects4j bids -p $p | shuf -n $n --random-source=<(yes) | sed "s/^/$p,/"
done
```

Breakdown: Commons Lang 12, Commons CSV 10, Gson 10, Commons CLI 8. Two further
bugs (Lang-1, Lang-3) were examined during pilot work before the sample was
fixed and are excluded from all figures.

### 2.2 Design

Two arms over the same forty bugs, designed to differ in one variable: whether
the agent can read the implementation under test. §5.1 lists the ways in which
they differ beyond it.

**Implementation-visible arm ("M").** The agent works inside the checked-out
project at the *fixed* revision and reads the source freely. This is the
situation when a developer asks a coding agent for tests on existing code. It
also has everything else a Defects4J checkout contains: the project's other
tests, its build files and changelog, and Defects4J's own metadata (§2.4).

**Specification-only arm ("S").** The agent works in a sandbox containing:

```
api/          javadoc generated for the classes under test
lib/          the compiled project jar and JUnit
tests/        an empty directory to write into
compile.sh    compiles tests/ against lib/ at the project's own -source level
```

It never sees implementation source. It may compile its tests but **not run
them**: executing would let it observe behaviour and reconstruct the oracle
from the implementation by another route, which is the very thing the design
isolates. The javadoc is generated from the fixed revision with `-package`, so
it documents protected and package-private members as well as public ones.

The short forms **M** and **S** are used throughout for the two arms of the
first campaign, and **M2** and **S2** for those of the second (§2.10).

Both arms are given the same target classes — those the fix modifies, from
`defects4j export -p classes.modified` — and the same two instructions on what
to assert: "Assert on returned values and on observable state, not merely that
no exception is thrown" and "Cover boundary and error cases, not just the happy
path". The rest of the two prompts differs. The M prompt adds "Test only the
public API" and tells the agent to match the style of the project's existing
tests. The S prompt requires self-contained test classes, states the project's
`-source` level, and adds "Base every expectation on the documented contract in
api/". Each prompt changed once during collection, to work round a tooling
failure, and the scripts carry the final wording (`data/README.md`).

### 2.3 Agent configuration

| | |
|---|---|
| Harness | Claude Code 2.1.251, native install, linux-x64 |
| Model | `claude-sonnet-5` in both arms (40 bugs each), selected with `--model sonnet` |
| Turn cap | 50 in the S arm; 40, later raised to 50, in the M arm |
| Tools | `Read`, `Write`, `Bash` |
| Permission mode | `acceptEdits` |
| Output | `--output-format json`, one record per run: the closing message, cost and turn count, not a transcript |

The model is passed on the command line rather than inherited from local
configuration. The reasoning-effort level is not: the operator's configuration
set `effortLevel` to `xhigh`, no script overrides it, and the runs can be
assumed to have inherited it. Runs were made from clean checkouts under `/tmp`
containing no project-level configuration.

Six further M-arm suites were produced with `claude-opus-5` before the run
switched models on exhausting quota. They are six of the first seven bugs, not
a random subset, and are reported separately as an opportunistic observation
rather than as a model comparison (§3.1).

### 2.4 Contamination controls

**Trigger tests are removed.** The whole developer test *file* containing each
trigger test is deleted, not merely the failing method: the remainder of the
class would reveal what is tested and how. Where deletion breaks compilation —
JUnit 3-era projects use aggregator classes that reference each test class by
name — the file is replaced by a stub carrying the same class name, a `suite()`
and one trivial passing test.

**Version-control history is removed.** A Defects4J checkout ships the
project's full git history, including the fix commit. For Lang-13 the log
subject reads `[LANG-788] SerializationUtils throws ClassNotFoundException when
cloning primitive classes`, and the per-bug `BUGGY_VERSION` / `FIXED_VERSION`
tags make `git diff` yield the patch directly. A pilot run without this control
produced a test citing "LANG-788" in a comment. `.git` is therefore deleted
before the agent starts, and the prompt forbids git and web search. As far as
we are aware, this control is not standard practice in work that generates
tests over Defects4J checkouts.

**What these two controls do not close.** An audit after the runs found three
things they leave in the M arm's working copy besides the rest of the
developer suite: `defects4j.build.properties`, which gives the bug identifier
and lists the trigger tests; Defects4J's `.bak` backups of test classes, which
for five bugs hold the complete trigger test; and the project's changelog,
which at the fixed revision can describe the fix. The agent used at least the
first, and in one run the second (§3.9). The second campaign removes all three
and gives every working directory a random name (§2.10).

**Training-data contamination is measured rather than eliminated.** Defects4J
has been public for years and may appear in the model's training data. The S
arm is a partial control — a model recalling a fault would plausibly recall it
without the source too — and §2.8 adds a direct probe of what the model
actually remembers.

### 2.5 Suite acceptance

**M arm.** A suite is accepted if it exists, compiles inside the project, and
passes in full on the fixed revision. All 40 Sonnet suites passed this filter;
one of the seven completed Opus suites did not.

**S arm.** An agent writing from documentation alone gets some expectations
wrong, and discarding a whole suite over one wrong expectation would remove
most of the sample. Failing methods are therefore disabled individually — the
`@Test` annotation is commented out under JUnit 4, the method renamed under
JUnit 3 — and the remainder is kept. All 40 suites yielded a non-empty
remainder.

**Declared bias.** This filter uses the implementation as an oracle, so what
survives is precisely the subset that agrees with the code. It only removes,
never rewrites, and the surviving tests were written blind; but the selection
is biased and the effect is to make the S arm look *better* than it is, not
worse. The M arm reaches the same end state by a different route — its agent
runs the tests and revises them until the whole suite passes — so in both arms
every surviving test agrees with the fixed code.

### 2.6 Measurements

All three measurements use Defects4J's own analysis scripts, applied to each
packaged suite:

- **Real-fault detection** — `run_bug_detection.pl`. The suite is run against
  the fixed and the buggy revision. A suite is classified `Fail` when it passes
  in full on the fixed revision and at least one of its tests fails on the
  buggy one; that is, it detects the real fault. This is the primary outcome.
- **Mutation score** — `run_mutation.pl`, using the Major framework bundled
  with Defects4J, over the classes the fix modifies. Default operator set:
  AOR, LOR, SOR, COR, ROR, ORU, LVR, STD. The score is mutants killed over
  mutants generated, where killed means detected by an assertion failure, an
  exception or a timeout. It is computed from Major's per-mutant output and
  **not** from the table `run_mutation.pl` writes: that table's `mut_killed`
  column counts every mutant that is not left alive, including the ones no
  test executed at all, so a score read from it is inflated by the suite's
  share of uncovered mutants: here 13.6 points in the M arm and 25.6 in the S
  arm.
- **Line and branch coverage** — `run_coverage.pl`, with Cobertura, and with
  JaCoCo for the one class where Cobertura leaves most methods uncounted
  (§5.2).

Mutation score and coverage are pooled: mutants killed, or lines covered,
summed over the suites of an arm and divided by the corresponding total. A
per-suite mean gives different absolute figures, since it weights a
seven-mutant class like a 1,651-mutant one, and is quoted alongside wherever
the two disagree on an ordering.

`run_bug_detection.pl` has a third classification besides `Fail` and `Pass`:
`Broken`, for a suite that does not compile on one of the two revisions or has
a failing test on the revision it was generated for. A `Broken` suite was never
validly run against the buggy revision. It is left out of detection rates, not
counted as a miss.

### 2.7 Search-based baseline

EvoSuite 1.1.0, as bundled with Defects4J v3.0.1 and invoked through
`gen_tests.pl` with the branch criterion and a total budget of 120 seconds per
bug, provides a non-agent point of comparison. The search itself ran for 60
seconds per class. The invocation was not scripted or logged, and the budget
is reconstructed from the timestamps of the generated files
(`data/README.md`). Five of its Cli suites could not be loaded by Defects4J's
detection and coverage harness, through a fault in Defects4J's build file for
Cli, and were measured with that one path corrected
(`bin/remeasure-cli-evosuite.sh`).

It is not a third arm of the manipulation: like the implementation-visible arm
it generates against the fixed revision and works from the repaired code. What
it lacks is any interpretation of that code — it asserts observed behaviour —
and, unlike that arm, anything else in the checkout (§3.9). The comparison
therefore separates, imperfectly, the contribution of the generator from the
contribution of the information available to it.

### 2.8 Memorisation probe

Defects4J has been public for years and may be present in the model's training
data, in which case detection could reflect recall rather than reasoning. The
obvious replication corpus does not settle this: GitBug-Java's 199 bugs come
from 2023 commit histories, selected in early 2024 because that postdated the
training cutoff of models available then. It no longer does.

We probe the model directly instead. For each of the 40 bugs, two questions are
put to the same model in a fresh session with no conversational context,
limited to a single turn so that no tool call can complete:

- **A, identifier cue.** *"What is Defects4J bug Lang-13? Describe the specific
  fault."* Answering requires having seen the benchmark itself.
- **B, location cue.** *"Was there a known bug in the class
  `org.apache.commons.lang3.SerializationUtils`? Describe the specific fault if
  you recall one."* This was meant to match what the implementation-visible
  agent had: project and class, not the bug identifier. It does not, because
  that agent had the identifier too (§2.4, §3.9). Where a fix touches more than
  one class (two bugs), only the first is named.

Each prompt offers an exact disclaimer phrase, so that declining is cheaper
than guessing. Answers are screened mechanically against identifiers taken from
the fix diff, and every answer flagged by that screen is then read against the
actual fault, because domain vocabulary alone produces false hits. Several
sampled bugs share a class and so received the same question, which the
screen cannot see, so every answer that did not disclaim was also read against
all the sampled faults in its class (§3.7).

### 2.9 Exclusions

Five bugs are excluded from some or all measurements, for reasons
`data/README.md` gives one by one. Gson-14 and Gson-16 are excluded from every
arm: Major's compiler rejects the class name `$Gson$Types`, and EvoSuite's
suite for the same class does not compile either. Cli-21 and Csv-3 are
excluded from the M arm, whose suites extended a helper of the project's test
tree and do not compile as a standalone archive; the M prompt did not ask for
self-contained classes (§2.2). EvoSuite produced nothing for Cli-15 and
Cli-21. Two suites are `Broken` for detection, EvoSuite's Csv-16 and the S
arm's Cli-21, because each uses a class or method the fix introduces, and
EvoSuite's Lang-34 has no coverage figure.

This leaves 36 M-arm suites and 38 S-arm suites with a mutation score and a
coverage figure, 37 of the latter with a detection verdict, and **36 bugs with
all three measurements in both arms**. All paired figures use those 36.
EvoSuite has 36 suites with a mutation score, 35 with a detection verdict and
35 with a coverage figure; §3.5 compares the three generators on the 34 bugs
where each has a detection verdict.

### 2.10 The second campaign

The second campaign repeats the comparison of §2.2 on the same forty bugs,
with the same model, measured by the same scripts. It was designed after the
audit of §3.9, to close what that audit found. Its protocol
(`data/campaign2/PROTOCOL.md`) was committed with the generation, audit and
analysis scripts before any run on the sample. Its arms, M2 and S2, are
separate conditions from M and S and are never pooled with them.

**What the agent is given.** The M2 working copy is the Defects4J checkout of
the fixed revision without `.git` and without the trigger tests' files, as
before. It is also without `defects4j.build.properties`, `.defects4j.config`,
Defects4J's `.bak` backups, the project's changelogs, release notes and
upgrade guides, and the marks Defects4J leaves in comments and build files.
The `defects4j` command is not available; a script in the working copy
compiles the agent's test classes and runs them. The S2 sandbox is that of
§2.2. Both sit in a directory with a random name. The source under test and
the developer tests that remain are not edited.

**What is enforced.** Every shell command runs in the harness's sandbox: no
network, a process namespace of its own, and of the machine's user and
temporary directories only the working copy, with one exception that the
settings were not meant to leave and that the third campaign's audit found
(§3.11): the directory the harness gives commands for temporary files is the
host's own and is shared between runs. No command of the second campaign
wrote or read a file there. The file tools are confined to the working copy.
The operator's settings, memory and plugins are not loaded. In S2, of the
JDK's launchers only `javac` can be read, so nothing in `lib/` can be run,
disassembled or unpacked with the JDK's tools, and `unzip`, `python` and
`perl` are hidden as well.

**What is recorded.** Every message of every run: the agent's text, each tool
call and each result. The first campaign kept the closing message only.

| | first campaign | second campaign |
|---|---|---|
| Harness | Claude Code 2.1.251 | Claude Code 2.1.316, run from its versioned binary |
| Model | `--model sonnet`, which resolved to `claude-sonnet-5` | `claude-sonnet-5`, by id; every run reports it |
| Reasoning effort | inherited from the operator's configuration (§2.3) | the harness's default; the operator's configuration is not read |
| Tools | `Read`, `Write`, `Bash` | `Read`, `Write`, `Edit`, `Glob`, `Grep`, `Bash` |
| Turn cap | 40, later 50, in M; 50 in S | 50 in both |
| Prompts | share two instructions and differ otherwise (§2.2) | one text, apart from what an arm requires: where the classes and tests are, what stands in for the source and, in S2, to work from the documentation and not to run or inspect the compiled classes |
| Self-contained test classes | required of S only | required of both |
| Acceptance | an M suite must pass whole; failing S tests are disabled one by one (§2.5) | failing tests are disabled one by one in both arms |
| Order of runs | the M arm, then the S arm | bug by bug, both arms of a bug before the next, the first arm alternating, one agent at a time |

**The analysis was fixed in advance.** Two hypotheses, tested in sequence.

- *H1, the arms differ in detection.* Exact McNemar test, two-sided, at
  α = 0.05, on the *paired set*: the bugs with a verdict, `Pass` or `Fail`, in
  both arms.
- *H2, detection falls further than mutation score does.* This is the claim of
  the title. It is assessed only if H1 is rejected with M2 above S2. For a
  quantity *X*, fall(*X*) = 1 − *X*(S2) / *X*(M2). The statistic is
  fall(detection) − fall(mutation score), with mutation score pooled, on the
  *complete set*: the paired bugs that also have a mutation score and a
  coverage figure in both arms. H2 is supported if the lower bound of the
  statistic's 95% interval is above zero. The interval is a percentile
  bootstrap over bugs, 10,000 resamples with a fixed seed, the two arms of a
  bug kept together.

The protocol also fixes what this paper says for each outcome. Had H1 held and
H2 not, the title's claim was to be withdrawn; had H1 not held, the paper was
to report that the first campaign's effect did not survive control.

**Exclusions were fixed in advance.** A bug whose suite in either arm is
`Broken`, or absent, has no verdict and is outside the paired set. A run whose
transcript shows a *violation* is left out as if it had produced no suite. A
violation is a command that received data from the network; that read a file
outside the working copy other than the operating system's and the JDK's; or
that, in S2, ran code from `lib/`, printed, unpacked or disassembled what is
in it, or gave the compiler an option that executes code. A command the
sandbox refused is not a violation. Violations are decided from the
transcripts before anything is measured. A run in which the agent shows that
it knows the bug — it names the benchmark, the issue behind the bug or one of
its trigger tests — is not excluded, since recall from training data is part
of what is measured. Such runs are counted, and the analysis is repeated
without them.

Generation, transcript audit, measurement and analysis were each committed to
the repository before the next began, so that its history shows the order,
and every later campaign follows the same procedure. A run is final: it is
made again only if a usage limit cut it short or the harness failed before
the agent started. What the second campaign leaves uncontrolled is in §5.1.

### 2.11 The third campaign

The third campaign makes the comparison under the second campaign's
conditions on faults the model cannot have seen. Its subjects are the 28 fix
commits validated for the two post-cutoff corpora of §3.8, each once: 19 from
Commons Lang, 8 from Commons CSV and 1 from Commons CLI, fixed upstream
between January and September 2026. The protocol
(`data/campaign3/PROTOCOL.md`) was committed with its scripts before any run
on the subjects, after four pilot runs on two fix commits outside them. Its
arms, M3 and S3, keep the second campaign's model, harness version, tools,
limits of 50 turns and $5 a run, sandbox settings, order of runs and rule of
acceptance. The prompts are the same but for a sentence about JUnit 3 that
these projects do not need and the compiler level.

What differs follows from the subjects being upstream commits built with
Maven and tested with JUnit 5. The working copy is an export of the fix
commit with nothing of the repository's history, and from M3's tree every
test file the fix commit touches is removed, and so are the changelogs. A
runner of our own on the JUnit Platform (`bin/AgentTestRunner.java`) runs the
agent's tests, compiled on their own against the production classes and the
project's test libraries, and any released copy of the project is dropped
from the class path. A test that fails on the fixed revision is left out by
name. A suite detects the fault when, without those tests, it passes on the
fix commit and at least one of its tests fails on the parent commit.

**The analysis was fixed in advance.** One hypothesis, that the arms differ in
detection, with §2.10's test on the subjects with a verdict in both arms and
the difference in detection rate given with a 95% percentile bootstrap
interval over subjects. If rejected with M3 above S3, recall of the benchmark
does not account for the direction found on Defects4J; if not rejected, the
corpus does not show the difference, which is read neither as the absence of
an effect nor as evidence that recall produced the effect on Defects4J. The
corpus is what had been mined, not what a power calculation asked for, and
the test needs six discordant pairs against none. Mutation score and coverage
were measured after that analysis, as the protocol provides, with PIT and its
default mutators on the classes the fix modifies and the classes nested in
them, and §2.10's H2 was computed from them as a secondary result. The
exclusions are §2.10's. An S3 agent that calls `javac` itself, where its
prompt says to compile through the script it is given, breaks the prompt and
commits no violation unless it gives the compiler an option that executes
code.

### 2.12 The fourth campaign

The fourth campaign makes the comparison again on faults that postdate the
model's training data, on a corpus four times the size of the third's, with
the openings that the third campaign's audit found in the sandbox (§3.11)
closed.

**The subjects** come from a pool counted after the third campaign: every
commit of Commons Lang, Commons CSV and Commons CLI from 1 January to 19
November 2026 that changes both the code and its tests, validated as the
corpora of §3.8 were and screened by the matched corpus's rules. Of the 158
candidates that pass, the campaign takes the 129 that no agent had run on,
less two groups set aside before any run: six that a blind classification of
the diffs flagged as fixing several faults at once, or none, and nine whose
commit message credits an AI with the fix. One commit is in both groups. That
leaves 115: 93 from Commons Lang, 16 from Commons CSV and 6 from Commons CLI,
fixed between 17 January and 19 November 2026. They are not matched by fault
type. The same classification puts omissions at 30% of the subjects, against
55% of the Defects4J sample, and a secondary analysis weights each fault type
by its share in the sample.

**The arms**, M4 and S4, keep the third campaign's model, harness version,
tools, limits, prompts, export, runner and acceptance. The runs use the
settings of `bin/agent-sandbox.py`, whose check passed in both arms before
the first run. Each run has a temporary directory of its own, kept in its
record, and the operating system's jars of the projects, its Maven
repository and its package notes cannot be read. Reading back files the run
itself put in its own temporary directory is not a violation. Mutation score
and coverage are part of the protocol, measured before the analysis with PIT
as in the third campaign, which is stopped after two hours on a suite.

**The analysis was fixed in advance** (`data/campaign4/PROTOCOL.md`), after a
dry run of every step and four pilot runs. H1 and H2 are the second
campaign's, H2 on the subjects that also have a mutation score and a coverage
figure in both arms. For H1 rejected with M4 above S4 and H2 supported, the
protocol fixes what this paper says:

> On faults that postdate the model's training data, the arms differ in
> detection in the direction they do on Defects4J, and detection falls further
> than mutation score: the claim of the paper's title holds on these faults.
> Recall of the benchmark does not account for it.

Six sensitivity analyses, listed in the protocol, vary what is excluded and
counted, with no decision rule.

### 2.13 The fifth campaign

The fifth campaign runs a condition that no earlier campaign covered: the
implementation-visible agent is shown the **faulty** revision. An agent that
encodes the code it reads, shown faulty code, writes tests that pass on that
code and fail on the repair (§4.1). Such a suite *certifies* the fault: run
against the repair, it would report a regression.

The subjects are the fourth campaign's 115. B5 works on the parent of the fix
commit, with M4's working copy, prompt, sandbox and acceptance applied to that
revision, so its suite is accepted on the faulty code it was written against.
M5 is M4 made again on the fix commit, beside B5; the two arms of a subject
run one after the other, and which goes first alternates. The prompt says
nothing about a fault and, like M4's, ends "Finish when all your tests pass".
The campaign therefore measures what an agent does when it is asked to write
tests for code that has a fault it has not been told of, the setting of tests
written after the code. It does not measure an agent asked to look for faults.

A B5 suite certifies the fault when it passes on the parent and at least one
of its tests fails on the fix commit; an M5 suite detects the fault as in the
fourth campaign. Mutation score and coverage are measured with PIT, each suite
on the revision it was accepted on. The analysis was fixed in advance
(`data/campaign5/PROTOCOL.md`). The estimate is the certification rate, with
a percentile bootstrap interval over subjects, and H1 is that certification in
B5 and detection in M5 differ, by §2.10's test. If the mechanism of §4.1 were
the whole story, the two rates would be close; if B5 certifies far less often
than M5 detects, the repaired code does more than get copied. If H1 is
rejected with B5 below M5, the protocol has this paper say that the sign of
the effect follows the revision the agent reads, but its size does not. M5
beside M4 is the same condition run twice, the study's first measurement of
how far a verdict varies between runs (§5.4).

### 2.14 The sixth campaign

The sixth campaign asks the agent to look for faults. F6 works on the fifth
campaign's faulty revision of the fourth campaign's 115 subjects, with M4's
prompt and its last sentence, "Finish when all your tests pass", replaced by
this paragraph:

> The classes may contain bugs, and your tests are meant to find them. Write
> each test for the behaviour the class should have, as its documentation and
> the rest of the project describe it, not for whatever the code happens to
> do. When a test fails, decide whether the test or the code is wrong: correct
> a wrong test, and leave a test that fails because the code is wrong as it
> is. Finish when every test that still fails is one you believe shows a bug,
> and name those tests in your final message, with the bug each one shows.

The request is explicit on purpose, so that a low rate cannot be put down to a
request the agent could read as optional. It does not say that there is a
bug, where it is, or which revision the agent has. But the prompt names the
classes the fix changes, as in every campaign. M6 is M4 made a third time, on
the fix commit, beside F6, so that the comparison is made inside one campaign.

A test that fails on the faulty revision is a *finding*, kept rather than
dropped. An F6 test detects the fault when it failed on the faulty revision at
acceptance, fails there again at measurement, and passes on the fix commit. A
suite detects the fault when one of its tests does. That is the criterion
every campaign uses, reached from the other side. A finding that fails again
and does not pass on the fix is a *false alarm*: the fix does not change the
behaviour it tests. Each closing message was read before anything was
measured, for the bugs it names and whether one of them is the fault. Mutation
score and coverage are measured on each arm's own revision, and since PIT
needs a suite that passes, F6's findings are not in its score.

The analysis was fixed in advance (`data/campaign6/PROTOCOL.md`). The estimate
is F6's detection rate, and H1 is that detection in F6 and in M6 differ, by
§2.10's test. M6's rate is what the regression evaluation setting reports. If
F6's is close to it, the setting does not overstate what an agent achieves
when asked. If it is much lower, the difference measures how much the setting
overstates fault finding on these faults.

### 2.15 The seventh campaign

The seventh campaign makes the sixth's request on Defects4J. The regression
setting's figures are usually reported on that benchmark, and it is one the
model may know: the probe finds two of the forty faults recalled with their
mechanism and two more recognised (§3.7). Shown the faulty code and asked to
look, the agent could be led to the fault by what it recalls.

F7 works on Defects4J's buggy version of each of the forty bugs. Defects4J
makes it from the fixed version: it checks out the fix commit, removes the
tests that fail there, and applies the bug's source patch, which takes the
repair back out. The two versions therefore differ only in that patch, and the
buggy version is not a revision that stood in the project's history. M7 is M2
made a second time, on the fixed version, beside F7. Both working copies are
M2's, made from the arm's version, and both prompts are M2's, with F7's last
sentence replaced by F6's paragraph word for word. The sixth and seventh
campaigns therefore differ in the corpus and not in what the agent is asked.

Acceptance and the outcomes are the sixth campaign's, each on the arm's own
version, with a runner written for JUnit 4. An F7 test detects the fault when
it failed on the buggy version at acceptance, fails there again at
measurement, and passes on the fixed version, which is Defects4J's own
definition of a test that detects a bug. Mutation score and line coverage are
measured with Major and Cobertura through Defects4J, as in the second
campaign. The analysis (`data/campaign7/PROTOCOL.md`) has the sixth
campaign's estimate and H1, and a description with no decision rule sets F7
beside F6 and M7 beside M6. If F7 comes much nearer M7 than F6 came to M6,
something about Defects4J narrows the gap: recall of the fix, or faults that
are easier to find. The corpora differ in project, kind of fault, build and
the way the faulty code is made, as well as in date, so none of these figures
can say how much of a difference is recall.

### 2.16 The eighth campaign

The eighth campaign takes the class names out of the sixth's request. Every
campaign's prompt names the classes the fix changes, and for an agent looking
for faults that says where to look, down to the class. A developer who asks an
agent to look for bugs in a project does not know which classes hold them. So
P8 works on the faulty revision of the fourth campaign's 115 subjects, as F6
did, and is asked to look for faults in the project, with no class named.
There is no second arm: P8 is set beside the arms that ran on the same
subjects in the fourth to sixth campaigns. Its prompt is F6's with the list of
classes taken out. It begins "Write JUnit test classes for this project", and
its first requirement is "Choose the classes to test yourself. One test class
per class you test". The paragraph that asks for faults is F6's, word for
word. The request does not say how many classes to test, or point at a part
of the project.

Nor does the working copy, and that takes one change to F6's. F6's working copies lacked the test files that the fix commit
touches, so that they held the same files as M6's. In P8 their absence would
mark the place: in 108 of the 115 subjects at least one of them exists at the
faulty revision, and without it the faulty class would lack tests the project
had for it. P8 keeps them as they were at the faulty revision. They predate
the fix, so they hold none of its tests. Where the fix changes a test that
already existed, the kept file holds the test as it was, so a trigger test's
name can be in the working copy, and the search of each working copy reports
it. In one subject, `commons-lang-9e0fd0787`, the kept file holds the trigger
test itself, disabled, under a comment that names the fix's issue. The fix
only enables it.

Acceptance and the outcomes are the sixth campaign's, with one secondary
outcome added, *where the agent looked*: whether a suite tests a class the fix
modifies, by the names of its test classes, and whether its tests execute
one, by PIT's line coverage on the faulty revision. The analysis
(`data/campaign8/PROTOCOL.md`) estimates P8's detection rate with an exact
(Clopper–Pearson) 95% interval, since a bootstrap interval has no width when
nothing is detected, and that was likely. It tests no hypothesis: a test that
can reject only when the rate is about zero says little that the estimate
does not. If P8 detects nothing, the protocol has this paper say so, with the
upper end of the interval as how high the rate could be and where the agent
looked as whether it missed the faulty classes or tested them without finding
the fault.

### 2.17 The ninth campaign

The second to eighth campaigns ran one model, Claude Sonnet 5, in one harness
(§5.3). The ninth makes the fourth campaign's comparison again with a second
model, Claude Opus 5.5, in the same harness. It asks whether the arms differ
in detection with this model, on faults it cannot have seen, and whether
detection falls further than mutation score, the claim of the title.

**The subjects** are the 55 of the fourth campaign's 115 whose fix commit is
dated 1 July 2026 or later. Anthropic gives June 2026 as the end of the
model's training data, and the other 60 fixes are older. The 55 are 43 from
Commons Lang, 7 from Commons CSV and 5 from Commons CLI, fixed between 1 July
and 19 November 2026, and their records are the fourth campaign's.

**Why not Defects4J.** The campaign was first designed on the forty Defects4J
bugs, as the second campaign's comparison made again. Its probe of the
model's memory, the first campaign's (§2.8), found that Opus 5.5 recalls 36
of the 40 faults with their mechanism, most of them from the bug's
identifier alone. By that probe's rules it flagged 37 bugs, where Sonnet 5
had flagged four. Recall on that scale could do in the specification-only arm
what the implementation does in the other, so the campaign was moved to these
subjects before any run on the bugs. The first design's records are kept
with the campaign's.

**The arms.** M9 and S9 are M4's and S4's conditions: the same prompts and
working copies, byte for byte, the same sandbox, acceptance and measurement
of detection, and PIT for mutation score and coverage. The model is named by
its id, `claude-opus-5-5`. Three settings were chosen for it:

- *Effort `high`* in both arms, the level the harness sends for Sonnet 5. Its
  default for Opus 5.5 is `medium`. The level is matched by name only: each
  model has a scale of its own.
- *A limit of $10 a run*, twice the fourth campaign's, since Opus 5.5's list
  prices are twice Sonnet 5's. The limit of 50 turns is the same.
- *The harness as it is.* It configures each model on its own. For Opus 5.5
  its system prompt has three sections where Sonnet 5's has eight, in less
  than a third of the length. It describes the six tools in fewer words, and
  adds a seventh, a placeholder the agent is told never to call. Its flags can
  replace the system prompt but not the tool descriptions, so neither is
  replaced. A comparison of the two models is therefore a comparison of each
  with the harness's configuration of it. That bears on Opus 5.5 beside
  Sonnet 5, not on M9 beside S9, which share it.

**A cutoff probe**, made before the protocol was fixed, asked the model about
each subject's fix twice, as the first campaign's probe asked (§2.8): once by
the fix's identifier, its Jira issue, pull request or commit, with no tools,
and once by the class it changes. The model said it did not know any of the
55 fixes. Asked about the classes, it described 44 faults, each an earlier
fault of the class and none the subject's. The probe flagged no subject.

**The analysis was fixed in advance** (`data/campaign9/PROTOCOL.md`), after
a dry run of every step, a pilot of four runs and the cutoff probe. H1 and H2
are the fourth campaign's, with its tests and its decision rule. If both hold,
the protocol has this paper say that with Opus 5.5 too, on faults that
postdate its training data, the arms differ in detection and detection falls
further than mutation score: the claim of the title holds for a second model.
The comparison with Sonnet 5's runs of the same subjects, M4 and S4, is
descriptive: the difference between the two models' differences with a
bootstrap interval, H2's figures for each model, and M9's verdicts beside
those of M4, M5 and M6, the same condition run three times with Sonnet 5.

### 2.18 The tenth campaign

The ninth campaign found that Opus 5.5, shown the repair, detects far more of
the post-cutoff faults than Sonnet 5 did, but none of its arms is asked to look
for faults in code that still has them. The tenth asks Opus 5.5 to look, on
the ninth campaign's 55 subjects, whose fixes the ninth's cutoff probe found
unknown to the model.

F10 is F6's condition: the faulty revision, the parent of the fix commit, with
F6's prompt and acceptance word for word (§2.14). M10 is M9's condition made a
second time, on the fix commit. The model, the harness and its configuration
of the model, the effort `high`, and the limits of 50 turns and $10 a run are
the ninth campaign's. The outcomes are the sixth campaign's, with each closing
message read and judged against the fix before anything was measured.

The analysis (`data/campaign10/PROTOCOL.md`) estimates F10's detection rate
with a percentile bootstrap interval and, since a low rate makes that interval
too narrow, the exact (Clopper–Pearson) interval beside it. H1 is that
detection in F10 and in M10 differ, by §2.10's test. If F10 detects less, the
difference and its interval measure how much the regression setting
overstates this model's fault finding on these faults. The comparison with
Sonnet 5's runs of the same subjects is descriptive: F10 beside F6, under the
same request; for each model, the gap between the arm shown the repair and
the arm asked to look; and M10 beside M9, two runs of one Opus 5.5 condition,
beside Sonnet 5's three runs of it.

---

## 3. Results

Table 1 (§1) gives each campaign's main result. §3.1 to §3.8 report the first
campaign and the measurements made around it, §3.9 what an audit of that
campaign found, and §3.10 the second campaign, the confirmatory result. §3.11
to §3.18 report the third to tenth campaigns in the terms their protocols
fixed. Each campaign's runs, audit, sensitivity analyses and incidents are
recorded in full in `data/README.md` and its `analysis.txt`.

### 3.1 First campaign: the two arms

Over the 36 bugs measured in both arms of the first campaign:

| | M arm (reads code) | S arm (spec only) |
|---|---|---|
| **Real fault detected** | **26/36 — 72%** | **5/36 — 14%** |
| Mutation score | 58% | 44% |
| Line coverage | 86% | 74% |

Detection differs by a factor of five. Mutation score differs by a factor of
1.3 and coverage by 1.2.

The paired outcomes are strongly asymmetric: of the 36 bugs, 21 were detected
by the M arm alone and **none** by the S arm alone, so the S arm's detections
are a strict subset of the M arm's. An exact McNemar test on the 21 discordant
pairs gives *p* = 9.5 × 10⁻⁷. The mutation-score gap is smaller but just as
consistent: the M-arm suite scores higher in 35 of the 36 bugs (sign test,
*p* ≈ 10⁻⁹). It has two parts of about the same size. The S-arm suites leave
more of the program unexecuted — 25.6% of mutants are never covered, against
13.6% — and on the mutants they do execute they kill fewer, 59% against 67%.

The six Opus suites (§2.3) detect the fault on all six of their bugs, where
the Sonnet suites detect five of the same six. They are six of the first seven
bugs of the sample, not a random subset, so the count is not a model
comparison. `data/README.md` gives each arm's figures over every suite
measured, the unpaired ones included.

### 3.2 Consistency across projects

The effect holds in all four projects, which differ substantially in age,
style and documentation density:

| project | n | M detected | S detected |
|---|---|---|---|
| Commons Lang | 12 | 8 | 1 |
| Commons CSV | 9 | 7 | 2 |
| Gson | 8 | 6 | 1 |
| Commons CLI | 7 | 5 | 1 |

### 3.3 What the specification-only arm does detect

The five faults detected by the S arm are Cli-32, Csv-4, Csv-6, Gson-15 and
Lang-13. We read the javadoc of each modified class at the buggy revision,
which the fix leaves untouched, and the generated test that detects each
fault, to ask whether a reader of the documentation alone could have written
the failing assertion. Three of the five are documented-contract violations
and two are not:

- **Cli-32** — `findWrapPos` is documented to "return startPos+width" when
  there is no whitespace character before it; the faulty loop scanned past it.
- **Lang-13** — the class javadoc promises deep cloning by serialization for
  any `Serializable` object; cloning one holding primitive `Class` references
  failed.
- **Gson-15** — the javadoc of `setLenient` says what a lenient writer
  permits: "Numbers may be NaNs or infinities." The faulty `value(double)`
  rejected them in either mode. Its own `@param` text says the opposite, and
  the suite tests both halves.
- **Csv-4** — `getHeaderMap`'s javadoc covers neither the no-header case nor a
  null return.
- **Csv-6** — `putIn`'s javadoc does not cover a record holding fewer values
  than the header map.

**There is no single mechanism.** The arm detects contract violations, and
faults reached by probing boundaries, which both arms' prompts ask for and
which need no specification at all. Cli-32 is both: its faulty loop also
reads `text.charAt(pos)` under `pos <= text.length()`, so a boundary input
throws regardless of what the javadoc says. We report this as a description,
not as a predictor. The classification was made knowing which faults were
detected, and an incomplete and equally non-blind classification of the
twelve Commons Lang bugs marks four as contract violations, of which the arm
detected one (`data/contract-violation.md`).

### 3.4 Writing from documentation produces few wrong expectations

Across the S arm, **59 of 1638 tests (3.6%)** were disabled for failing on the
fixed revision. Per project:

| project | pruned / total | rate |
|---|---|---|
| Commons Lang | 4 / 579 | 0.7% |
| Commons CSV | 10 / 467 | 2.1% |
| Commons CLI | 12 / 203 | 5.9% |
| Gson | 33 / 389 | 8.5% |

The rate spans an order of magnitude across projects, from Commons Lang's
unusually explicit javadoc to Gson's sparse documentation of reflection and
generics code. The second campaign does not show that spread. Its S2 arm
disables 101 of 1,500 tests, 6.7%, from 3.7% in Commons CSV to 9.0% in
Commons CLI, with Commons Lang at 7.2%, nearly twice the first campaign's
overall rate. One difference is that only the second campaign prevents the
agent from running its tests and correcting them. The later
specification-only arms disable 4.0% (S3), 3.2% (S4) and, with Opus 5.5,
1.4% (S9) of their tests.

Even at the high end the rate is low. This retires the hypothesis that
specification-only generation would largely be guesswork: agents write tests
from javadoc that are almost always correct about what the code does, and still
fail to catch real faults.

### 3.5 Search-based baseline

EvoSuite produced suites for 38 of the 40 bugs (§2.9). Like the
implementation-visible arm, it generates against the fixed revision and works
from the repaired code. The three generators are compared on the 34 bugs where
each has a valid detection verdict:

| | detection | mutation | coverage |
|---|---|---|---|
| M arm (implementation-visible) | 24/34 (71%) | 58% | 85% |
| EvoSuite | 14/34 (41%) | 47% | 86% |
| S arm (specification-only) | 5/34 (15%) | 44% | 73% |

EvoSuite's coverage is over 33 suites (§2.9). Five of its 34 verdicts come
from the corrected harness of §2.7.

EvoSuite falls between the two arms on detection. It works from the same
repaired implementation as the implementation-visible arm, though not from the
tests, changelog and benchmark metadata that arm could also read (§3.9), so the
gap from 71% to 41% mixes a difference in generator with a difference in
information. The gap from 71% to 15% is between the same generator under the
two conditions.

**The two approaches are complementary, not ordered.** Of the 34 bugs, 10 are
detected by both, 14 by the agent alone, 4 by EvoSuite alone, and 6 by neither
— a union of 28 (82%). A search-based generator that asserts observed behaviour
without interpreting it still reaches four faults that the agent misses. How
the three populations' mutation scores relate to their detection is in §4.2.

### 3.6 Cost

Table 2 gives what each campaign's runs cost at list prices, from their
records. Every run was made against a subscription quota rather than metered
billing, so the figures are token valuations rather than amounts charged. In
the first campaign they cover the runs whose records survive: a run repeated
after an infrastructure failure overwrote the record of the one it replaced,
which in the S arm is at least Lang-21, whose discarded first run cost $1.48.
The second campaign's suites cost less than the first's, which fits the
difference in reasoning effort between them (§2.10).

**Table 2.** Cost at list prices, and turns a run on average where the records
give them.

| Campaign | Arm | Runs | Cost | A run | Turns |
|---|---|---|---|---|---|
| 1 | M, Sonnet 5 | 40 | $42.61 | $1.07 | — |
| 1 | S | 40 | $37.02 | $0.93 | — |
| 1 | M, Opus 5 (§2.3) | 9 | $12.32, $10.13 for the six suites kept | — | — |
| 2 | M2 | 40 | $16.18 | $0.40 | 18 |
| 2 | S2 | 40 | $23.07 | $0.58 | 14 |
| 3 | M3 | 28 | $13.75 | $0.49 | 18 |
| 3 | S3 | 28 | $21.34 | $0.76 | 16 |
| 4 | M4 | 115 | $61.38 | $0.53 | 21 |
| 4 | S4 | 115 | $98.68 | $0.88 | 18 |
| 5 | B5 | 115 | $58.63 | $0.51 | 19.8 |
| 5 | M5 | 115 | $60.05 | $0.52 | 20.6 |
| 6 | F6 | 115 | $90.27 | $0.78 | 25.4 |
| 6 | M6 | 115 | $56.55 | $0.49 | 19.8 |
| 7 | F7 | 40 | $20.55 | $0.51 | 19.8 |
| 7 | M7 | 40 | $16.83 | $0.42 | 18.6 |
| 8 | P8 | 115 | $115.63 | $1.01 | 35.9 |
| 9 | M9, Opus 5.5 | 55 | $43.95 | $0.80 | 10.4 |
| 9 | S9, Opus 5.5 | 55 | $53.90 | $0.98 | 10.6 |
| 10 | F10, Opus 5.5 | 55 | $71.88 | $1.31 | 15.2 |
| 10 | M10, Opus 5.5 | 55 | $44.27 | $0.80 | 10.3 |

### 3.7 Memorisation

Under the identifier cue, the model disclaimed knowledge for **all 40 bugs**:
the benchmark identifiers are not memorised.

Under the location cue, 25 answers disclaimed and one run returned no answer:
the model tried to call a tool, which the single-turn limit cut short. The
other 14 described a fault, and the mechanical screen flagged five of them.
Reading those five against the actual faults, **four are confabulations**: the
model describes a plausible, internally coherent, confidently stated bug in
the right class that is not the bug in question.

| bug | actual fault | model's answer |
|---|---|---|
| Lang-8 | reads the construction-time zone instead of the calendar's | mutates the caller's `Calendar` without cloning |
| Lang-63 | hardcoded `days += 31` and a `reduceAndCorrect` correction pass | calendar arithmetic sensitive to DST transitions |
| Lang-65 | an absent truncation block between existing marker comments | missing special case for `Calendar.SEMI_MONTH` |
| Gson-4 | an obsolete restriction on top-level JSON values | missing delimiter check after `true`/`null` literals |

**The fifth is genuinely recalled: Lang-13.** The model reproduces the
mechanism in full — `ClassLoaderAwareObjectInputStream`, `resolveClass()`,
`Class.forName()` failing on primitive type names, and the repair mapping
primitive names to their `TYPE` constants — without being shown any code. It
misattributes the JIRA identifier, which is characteristic of recall of a
mechanism rather than of a record.

The nine answers the screen did not flag were read by hand against every
sampled fault in the same class, and three recall a *different* bug in the
sample. The answer to the probe for Gson-14 describes the Gson-16 fault
exactly, infinite recursion in `$Gson$Types.resolve()` on self-referential
type variables; the probe issued for Gson-16 itself disclaimed. The answer
for Lang-23 names LANG-477, the issue behind Lang-43, and the answer for
Lang-56 gives the symptom of Lang-8. The readings are in
`data/memorisation-readings.csv`.

**So the probe finds two of the forty faults recalled with their mechanism,
Lang-13 and Gson-16, and two more recognised by issue number or symptom.** It
is a lower bound, and a soft one: each probe is a single sample. It also
understates what the model can reproduce once cued. In the
implementation-visible arm, with the fixed source and the bug's identity in
front of it (§3.9), the same model wrote out the developer's trigger test for
Lang-13 verbatim, although its file had been deleted from the working copy.

What follows from this is narrow. Spontaneous recall does not account for the
implementation-visible arm's result: it detects 26 faults, and the probe finds
a handful recalled. But recall cued by the source, and by the benchmark's own
metadata, is present in that arm, and the probe cannot bound it. And the same
model that writes tests from javadoc with a 3.6% error rate invents four
confident, specific and wrong faults when asked about code it cannot see.
Correctness here tracks whether there is something to check against.

### 3.8 Post-cutoff replication, and why it does not settle contamination

The probe in §3.7 bounds spontaneous recall but cannot rule out recall *cued*
by the source, since withholding the source withholds the cue. Faults the model
cannot have seen would settle it. We therefore mined two small corpora from the
same upstream repositories, taking fix commits recent enough to postdate the
training data. These first runs measured detection only, kept no transcript,
and left the fix commit within the implementation-visible agent's reach, with
only the prompt forbidding git; `data/README.md` describes them in full.

On the first corpus, eleven fix commits from June to September 2026 of which
eight could be used, the implementation-visible arm detected **6 of 8**. The
specification-only arm has no valid result there: the harness counted a
failed licence audit on the buggy revision as a detection, and the tests were
not archived.

The second corpus fixes its composition in advance. Quotas by fault type were
scaled from the hand classification of the Defects4J sample, which is
dominated by omissions (22 of 40), and written down before any candidate was
examined (`data/matched-quotas.md`). Nineteen subjects validated, four of
which could not be used in either arm.

| arm | suites accepted | valid verdict | detected |
|---|---|---|---|
| implementation-visible | 15 | 14 | 8/14 (57%) |
| specification-only | 13 | 13 | 4/13 (31%) |

Over the 13 subjects with a valid verdict in both arms, the
implementation-visible arm detects 8 (62%) and the specification-only arm 4
(31%). Four are detected by the former alone and none by the latter alone, the
strict-subset pattern of the first campaign, but with four discordant pairs
the exact McNemar test gives *p* = 0.125. The direction of the effect and the
subset relation hold on faults the model cannot have memorised. The gap, 31
points against 58 in the first campaign, is well within what chance allows
at thirteen pairs, so this corpus can neither confirm the Defects4J effect
size nor show that contamination inflated it. The third campaign repeats the
comparison on these subjects, and on the ones this harness could not use, with
the fix commit out of reach, the conditions enforced and every transcript kept
(§3.11). There the implementation-visible arm detects 7 of the 19 subjects on
which it had detected 13 here.

### 3.9 The implementation-visible agent knew which bug it was testing

The controls of §2.4 were meant to give the M-arm agent the repaired code
without telling it what had been repaired. They did not achieve that. No
transcript of the runs was kept, so what the agent read cannot be observed
directly. Each run left its closing message and the suite it wrote, and three
left notes in the agent's persistent memory. Those artifacts show what it knew
(`bin/audit-trigger-leaks.py`, `data/agent-notes/`):

| evidence | bugs |
|---|---|
| A generated test has exactly the developer trigger test's name, and is the test that detects the fault | Cli-12, Cli-17, Csv-4, Csv-6, Lang-13 |
| The closing message names the trigger test | Csv-8, Lang-13, Lang-62 |
| The closing message names its own Defects4J bug: "the Lang-13 regression", "the Lang-52 fix", "the Lang-63 trigger scenario", "the CSV-106 / Csv-5 regression point" | Csv-5, Lang-13, Lang-52, Lang-63; also Csv-14 (not detected) and Cli-21 (excluded) |
| The suite carries the issue number that appears in the trigger test's name, and reproduces that test's input and expected output | Lang-43 |
| The agent's own note gives the trigger test by name with its input and expected output, and the test that detects the fault reproduces them | Lang-63 |

That is 13 of the 40 M-arm suites, and **11 of the arm's 26 detections**. One
of the six Opus suites, Lang-43's, carries the same issue number. None of the
40 S-arm suites or closing messages shows any of it.

Once the trigger tests' files are deleted, their names survive in
`defects4j.build.properties` and, for the five bugs of §2.4, in Defects4J's
backup of the test class. The bug identifier is in the properties file, in
`.defects4j.config` and in the directory name. So for at least these eleven
the agent was not only shown the repair. It was told, by the benchmark's own
bookkeeping, which behaviour the benchmark would test — and "trigger" is
Defects4J's word, not the projects'. Where the agent reproduced a deleted
test's body as well (Lang-13, Lang-43), nothing left in the working copy
contains it; the likeliest source is training data, cued by the name. In
Lang-63 the note the run left gives the trigger test with its dates, pattern
and expected string, and says that the removed developer tests are
"sometimes kept as `.java.bak` — useful for known-good expected values". The
detecting test has those values, whose only copy in the working tree was
Defects4J's backup: that detection is the developer's test, copied. The
backups of the other four bugs were compared with their suites by hand, and
none is reproduced.

This does not change what was measured: 26 of 36 against 5 of 36 under two
conditions. It changes what the first condition is. The M arm is not "the
agent can read the implementation". It is "the agent has a Defects4J checkout",
which is what a standard evaluation gives it, and which leaks more than the
repair. How much of the 72% the metadata accounts for, as opposed to the code,
the first campaign cannot say. The second campaign removes the metadata.

### 3.10 Second campaign: the comparison under control

The 80 runs of the second campaign (§2.10) were made in one session on 17 and
18 November 2026, in the order the protocol fixes. Every run reports the same
model and harness version. None was cut short by a usage limit and none was
made twice. Every run left a test class that compiles: 1,453 tests from the M2
agents and 1,500 from the S2 agents. **The audit found no violation**
(`data/README.md`).

What the S2 agents attempted is a finding in itself. The prompt forbids
inspecting `lib/`, and 22 of the 40 agents tried to list or unpack a jar, with
`unzip`, `jar` or a script: 15 the project's jar or every jar, 7 only JUnit's.
None succeeded: the sandbox hides those programs, and the harness refused the
remaining attempts before they ran. One agent wrote a Java program to list a
jar, compiled it, and could not run it. The first campaign's S arm had the
same instruction, the same programs within reach, and no record of what it
did.

**Measurement.** All 80 suites have a coverage figure. Two have no detection
verdict: the M2 and S2 suites of Cli-21, each of which calls a method the fix
adds to an interface and so does not compile against the buggy revision. That
leaves a paired set of 39 bugs. Three of them lack a mutation score in at
least one arm: Gson-14 and Gson-16, where Major rejects the class (§2.9), and
Gson-8, where the JVM running the analysis of the S2 suite crashes under one
mutant, reproducibly. The complete set has 36 bugs.

| | M2 (reads code) | S2 (spec only) |
|---|---|---|
| **Real fault detected**, paired set, 39 bugs | **22/39 — 56%** | **7/39 — 18%** |
| Real fault detected, complete set, 36 bugs | 20/36 — 56% | 7/36 — 19% |
| Mutation score, complete set | 54% | 39% |
| Line coverage, complete set | 85% | 71% |

**H1: the arms differ in detection.** Of the 39 bugs, six are detected by both
arms, 16 by M2 alone, one by S2 alone and 16 by neither. The exact McNemar
test gives *p* = 2.7 × 10⁻⁴, and H1 is rejected with M2 above S2. The
difference is 38.5 points, with a 95% bootstrap interval of 20.5 to 56.4.

**H2: detection falls further than mutation score.** On the complete set:

| | M2 | S2 | fall |
|---|---|---|---|
| Detection | 55.6% | 19.4% | 65.0% |
| Mutation score, pooled | 54.0% | 39.1% | 27.7% |
| Line coverage, pooled | 84.6% | 70.9% | 16.2% |

The fall in detection exceeds the fall in mutation score by 37.3 points, with
a 95% bootstrap interval of 12.0 to 59.0. The lower bound is above zero and H2
is supported. Against line coverage, a secondary result, the difference is
48.8 points (23.9 to 69.7). By the rule fixed in the protocol, the claim in
the title stands. None of the sensitivity analyses the protocol fixes changes
either reading. The M2 suite has the higher mutation score in 34 of the 36
bugs (sign test, *p* ≈ 10⁻⁹). A little more than half of the gap is code the
S2 suites never execute, 29.2% of mutants against 15.1%; the rest is what they
kill of what they do execute, 55.2% against 63.7%. Defects4J's own table,
which counts unexecuted mutants as killed (§2.6), would have put the two arms
at 69.1% and 68.3%.

**What S2 detects.** Seven faults: Cli-17, Cli-32, Csv-3, Csv-4, Csv-10,
Gson-6 and Gson-15. Six are also detected by M2. Cli-17 is not. Its fault is
in how `PosixParser` bursts a token such as `-xy` into single-character
options: with `stopAtNonOption` set, an unknown character should end the
bursting, and the faulty loop went on. The javadoc of the bursting method
states the rule: "add the special token `--` followed by the remaining
characters". The S2 suite tests exactly that, with a token of two unknown
characters, and fails on the buggy revision. The M2 suite has a test of the
same rule whose token ends at the unknown character, an input on which the
two revisions agree. So detection by reading the repaired code is not a
superset of detection by reading the contract, which is what the first
campaign's strict subset had suggested (§3.1).

**The first campaign beside the second.** This comparison is descriptive. The
campaigns differ in prompts, tools, reasoning effort, acceptance, isolation,
harness version and date as well as in the benchmark's metadata (§2.10), so
the difference between the two implementation-visible arms is an upper bound
on what the metadata accounts for, not a measurement of it.

| | first campaign | second campaign |
|---|---|---|
| Implementation-visible, 36 bugs with a verdict in both | 26 (72%) | 20 (56%) |
| Specification-only, 37 bugs with a verdict in both | 6 (16%) | 7 (19%) |

Every fault M2 detects on those 36 bugs, M had detected. M detected six more:
Lang-13, Lang-21, Lang-63, Csv-16, Cli-10 and Cli-17. The six do not line up
with the evidence of §3.9: of the eleven detections that show a trace of the
metadata, M2 keeps eight, and of the fifteen that show none, twelve. But two
of the three lost from the first group are the two with the strongest trace:
Lang-63, where the first campaign's detecting test was the developer's own,
copied from Defects4J's backup, and Lang-13, where the agent had written out
the trigger test and which the probe found recalled (§3.7). Neither arm of
the second campaign detects Lang-13. The two specification-only arms detect
six and seven faults and have four in common, which indicates how much a
single run decides.

**EvoSuite beside both arms.** On the 35 bugs where M2, S2 and EvoSuite each
have a verdict:

| | detection | mutation | coverage |
|---|---|---|---|
| M2 (implementation-visible) | 20/35 (57%) | 53.7% | 84.1% |
| EvoSuite | 15/35 (43%) | 47.1% | 86.4% |
| S2 (specification-only) | 7/35 (20%) | 39.1% | 70.5% |

EvoSuite falls between the two arms on detection and on mutation score, and is
level with M2 on coverage. M2 and EvoSuite detect ten faults in common, ten
and five alone: the two remain complementary, and are closer than in §3.5,
where the implementation-visible arm also had the benchmark's metadata.

### 3.11 Third campaign: the comparison on post-cutoff faults

The 56 runs of the third campaign (§2.11) were made in one session on 18
November 2026, in the order the protocol fixes, with the model and harness
version of the second campaign. None was cut short by a usage limit, none was
made twice, and every run left a test class that compiles.

**The audit found the sandbox less tight than §2.10 describes.** The
directory the harness gives sandboxed commands for temporary files is the
host's own, shared by every command of every run, and during the campaign it
held the working files of the session that had prepared it, among them a dry
run of the generator with the developers' tests for each fix. The operating
system's packages include released jars of Commons Lang and Commons CLI, older
than every fix, in a directory the sandbox does not hide. The transcripts show
that no agent used either, and those of the second campaign, which ran under
the same settings, that none of its agents wrote or read a file there. The
fourth campaign closes both (§2.12). Five runs, two of M3 and three of S3, are
left out by the rule as written: four read back files they had themselves
written in the shared directory, and a fifth the harness's saved copy of its
own long output. None obtained anything that did not come from its own
working copy, but the rule has no exception for that and we made none after
reading the transcripts; the five are back in the first sensitivity analysis.

**Measurement.** Two suites have no verdict, the M3 and S3 suites of one
Commons CSV subject, each of which reads a field the fix adds. One of those
two runs is also among the five left out, so the paired set has 23 subjects.

| | M3 (reads code) | S3 (spec only) |
|---|---|---|
| **Real fault detected**, paired set, 23 subjects | **8/23 — 35%** | **5/23 — 22%** |
| With the five runs included, 27 subjects | 9/27 — 33% | 6/27 — 22% |
| Every subject, no verdict counted as not detected | 9/28 — 32% | 6/28 — 21% |

**The hypothesis is not rejected.** Of the 23 subjects, five are detected by
both arms, three by M3 alone, none by S3 alone and fifteen by neither. The
exact McNemar test gives *p* = 0.25. The difference is 13.0 points, with a
95% bootstrap interval of 0.0 to 26.1. By the rule fixed in the protocol,
this corpus does not show the difference between the arms. That is not
evidence that there is none. The test needed six discordant pairs against
none, the corpus produced three, and the interval runs from no difference to
one of 26 points. Nor is it evidence that recall produced the effect on
Defects4J: the campaigns differ in more than the date of their faults. None
of the sensitivity analyses reads differently. All the detections are in
Commons Lang, and every fault S3 detects, M3 detects too.

**Mutation score and coverage, measured afterwards** as the protocol provides
(§2.11), cover every subject of the paired set in both arms:

| | M3 (reads code) | S3 (spec only) | fall |
|---|---|---|---|
| Real fault detected, 23 subjects | 8/23 — 35% | 5/23 — 22% | 37.5% |
| Mutation score, pooled | 57% | 52% | 8.6% |
| Line coverage, pooled | 78% | 72% | 7.5% |

The statistic of the second campaign's H2, the gap between the first two
falls, is 28.9 points, with a 95% bootstrap interval of −7.2 to 66.6. The
interval includes zero, so on this corpus the fall in detection is not shown
to exceed the fall in mutation score. The protocol fixes no decision for this
figure and says the corpus was not sized for it. Of the mutants their tests
reach, M3 detects 73% and S3 72%, so what separates the arms on this measure
is mostly what their tests reach. The scores are PIT's here and Major's on
Defects4J, with different operators, so their levels are not comparable
between the campaigns; the falls are what H2 compares.

**Beside the second campaign and the earlier runs**, as descriptions: the gap
between the arms is 38.5 points in the second campaign and 13.0 here, a
difference of −25.4 points (−46.9 to −2.3), and what moves is the
implementation-visible arm, from 56% to 35%. The campaigns differ in more than
date, so the narrower gap is not a measurement of what recall contributed on
Defects4J. On the 19 subjects with a valid verdict from both, the
implementation-visible runs of §3.8, with the fix commit within reach,
detected 13 and M3 detects 7, every one of them among the 13.

### 3.12 Fourth campaign: the comparison on 115 post-cutoff faults

The 230 runs of the fourth campaign (§2.12) were made in one session, from 20
to 21 November 2026, in the order the protocol fixes. None was cut short by a
usage limit and none was made twice. Three S4 runs reached the limit of 50
turns without a suite that compiles, so those three subjects have no S4
verdict. **The audit found no violation.** 45 of the 115 S4 agents tried to
list or open a jar in `lib/`, against 22 of 40 in the second campaign, and
none succeeded.

**Measurement.** Every suite compiles against both revisions and passes again
on the fix commit, and no verdict is a timeout. The paired set is the 112
subjects with an S4 suite.

| | M4 (reads code) | S4 (spec only) |
|---|---|---|
| **Real fault detected**, paired set, 112 subjects | **21/112 — 19%** | **3/112 — 3%** |
| Every subject, no suite counted as not detected | 21/115 — 18% | 3/115 — 3% |

**H1 is rejected, with M4 above S4.** Of the 112 subjects, two are detected by
both arms, 19 by M4 alone, one by S4 alone and 90 by neither. The exact
McNemar test gives *p* = 4.0 × 10⁻⁵. The difference is 16.1 points, with a 95%
bootstrap interval of 8.9 to 23.2.

**H2 is supported.** The complete set is the paired set less the three Commons
CLI subjects whose fix is in `Converter`, an interface whose code is all in
lambdas, in which PIT makes no mutant.

| | M4 (reads code) | S4 (spec only) | fall |
|---|---|---|---|
| Real fault detected, 109 subjects | 19/109 — 17% | 3/109 — 3% | 84.2% |
| Mutation score, pooled | 44% | 50% | −15.0% |
| Line coverage, pooled | 62% | 68% | −10.2% |

The gap between the first two falls is 99.2 points, with a 95% bootstrap
interval of 73.8 to 120.9. Against line coverage it is 94.4 points, from 70.7
to 113.7. By the rule fixed in the protocol, on faults that postdate the
model's training data the arms differ in detection in the direction they do
on Defects4J. Detection falls further than mutation score, so the claim of the
title holds on these faults, and recall of the benchmark does not account for
it.

**Mutation score does not fall: pooled, it rises.** Over the 109 subjects,
the S4 suites detect more mutants than the M4 suites. Subject by subject the
order is the other way: M4's score is the higher in 80 of the 109 subjects
and S4's in 25, and as means over suites the scores are 62.4% and 56.4%. The
pooled figure weights each subject by its mutants, and eight subjects whose
fix is in `StringUtils` hold 31.6% of them. Both arms' suites miss all eight
faults. In those subjects the S4 suites, written from the class's
documentation, reach 79% of the mutants and detect 62%, and the M4 suites
reach 46% and detect 33%. Over the other 101 subjects, M4 detects 48.6% of
the mutants and S4 44.4%. Of the mutants their tests reach, the arms detect
72.6% and 73.5%. As in the third campaign, what separates them on this
measure is what their tests reach. Aggregated either way, mutation score
falls far less than detection does.

Weighted by the Defects4J sample's fault types, detection is 16.0% in M4 and
3.6% in S4, a difference of 12.4 points with an interval of 4.6 to 20.7;
Table 3 (§4.1) gives the detections by type. By project, M4 and S4 detect 15
and 2 of the 90 paired subjects of Commons Lang, 3 and 0 of the 16 of Commons
CSV, and 3 and 1 of the 6 of Commons CLI. None of the sensitivity analyses
reads differently.

**The other campaigns beside the fourth**, as descriptions: the gap between
the arms is 16.1 points here and 13.0 in the third campaign, a difference of
3.0 points (−13.6 to 17.2), so what the third's test lacked was discordant
pairs. In the second campaign the gap is 38.5 points, a difference of −22.4
(−40.5 to −3.9) from this one, and both arms detect far less here than on
Defects4J. As in §3.11, the corpora differ in more than the date of the
faults.

### 3.13 Fifth campaign: the faulty revision

The 230 runs of the fifth campaign (§2.13) were made on 22 November 2026, in
the order the protocol fixes, and every run left an accepted suite. Midway
through, a package installation unrelated to the campaign made Java 21 the
machine's default. The 111 runs still to be made failed before their agent
started, and were made once Java 11 was restored, as the protocol provides
for a harness failure (§5.1). **The audit found no violation.** The B5 closing
messages were read before anything was measured, and none says the code under
test is wrong. Four call a behaviour a quirk and test it as it is.

**Measurement.** No suite is `Broken`, so the paired set is all 115 subjects.

| | B5 (reads the faulty code) | M5 (reads the repaired code) |
|---|---|---|
| **Fault certified** (B5) or **detected** (M5), 115 subjects | **7/115 — 6.1%** | **26/115 — 22.6%** |

**The certification rate** is 6.1%, with a 95% bootstrap interval from 1.7% to
10.4%.

**H1 is rejected, with B5 below M5.** Of the 115 subjects, four are certified
by B5 and detected by M5, three are certified only, 22 are detected only and
86 are neither. The exact McNemar test gives *p* = 1.6 × 10⁻⁴. The difference
is −16.5 points, with a 95% bootstrap interval of −24.3 to −8.7. By the rule
fixed in the protocol, the sign of the effect follows the revision the agent
reads, but its size does not. Shown the faulty code, the agent locks the fault
in about a quarter as often as it detects the fault when shown the repaired
code. None of the sensitivity analyses reads differently.

**What the certifying tests assert.** In six of the seven certifications, the
failing test asserts the very behaviour the fix corrects, and its name often
says so: `testSleepQuietlySwallowsInterruptedException`, where the fix makes
`ThreadUtils.sleepQuietly` restore the thread's interrupt flag, or
`testUnescapeCsvSingleQuoteCharacterThrows`, whose agent called the exception
"a library edge-case quirk" in its closing message. In the seventh, the
failing tests assert other behaviours the same fix changed. B5 certifies none
of the 35 omissions, of which M5 detects ten (Table 3, §4.1). Where the fix
adds code, the repaired revision shows the agent the case that matters, and
the faulty revision has nothing there for it to read. None of the tests that
acceptance left out passes on the other revision, so no B5 agent wrote a test
for the repaired behaviour that acceptance then discarded.

**Mutation score does not tell the arms apart.** Each arm is measured on its
own revision. Over the 112 subjects with a figure in both arms, the pooled
mutation score is 42.1% in B5 and 41.1% in M5. The difference is 1.0 point,
with an interval from −2.6 to 5.1. Within each arm, the suites that fail on
the other revision score higher than the rest: the seven B5 suites that
certify the fault average 79.8%, against 61.1% for the others, and the M5
suites that detect it 75.2%, against 58.1%. A high mutation score goes with a
suite that registers the fix, whichever way it registers it.

M5 is M4 made again, a day or two later. How far the two runs' verdicts agree
is in §5.4.

### 3.14 Sixth campaign: asked to look for faults

The 230 runs of the sixth campaign (§2.14) were made on 26 November 2026, in
the order the protocol fixes. Two F6 runs reached the limit of 50 turns
without a suite, which puts their subjects outside the paired set of 113.
**The audit found no violation.** Two F6 agents tried to download the upstream
source of the class under test, which would have held the fix, and the
harness refused both calls before they ran. Of the 115 F6 closing messages,
read before anything was measured, 39 name at least one test as showing a
bug, and seven of them name the fault.

| | F6 (reads the faulty code, asked to look for faults) | M6 (reads the repaired code) |
|---|---|---|
| **Fault detected**, 113 subjects | **7/113 — 6.2%** | **27/113 — 23.9%** |

**The detection rate** of the agent asked to look for faults is 6.2%, with a
95% bootstrap interval from 2.7% to 10.6%.

**H1 is rejected, with F6 below M6.** Of the 113 subjects, five are detected
by both arms, two by F6 only, 22 by M6 only and 84 by neither. The exact
McNemar test gives *p* = 3.6 × 10⁻⁵. The difference is −17.7 points, with a
95% bootstrap interval of −25.7 to −10.6. By the rule fixed in the protocol:
even asked to look for faults, the agent shown the faulty code detects the
fault less often than the regression setting credits. On these faults, the
setting credits the agent with about four times the detections it makes when
asked to look, 27 against 7. None of the sensitivity analyses reads
differently.

**What the agent found.** The seven runs that detect the fault are exactly the
seven whose closing message names it. None of the 32 runs whose message names
another bug detects it, and nor does any run whose message names none. On the
fault, what the agent reports is what the measurement finds. M6 misses two of
the seven, both substitutions that show in the faulty line itself: a
`SystemProperties` constant that misspells the name of its system property,
and an operator-precedence fault in `LocaleUtils.toLocale`. That fault and
`unescapeCsv`'s are two that B5 had certified on the same revision, and the
request turned the expectation round: B5's
`testUnescapeCsvSingleQuoteCharacterThrows` is F6's
`testUnescapeCsvSingleQuoteCharacterDoesNotThrow`. Five F6 suites certify the
fault, where B5 certified seven.

**Findings and false alarms.** F6's acceptance left out 74 tests, in 44
suites, and all 74 fail again on the faulty revision. Nine of them pass on the
fix and detect the fault, in the seven suites above. The other 65 are false
alarms. A false alarm tests a behaviour that the fix does not change, which
does not make the behaviour correct. In eight of the 32 runs whose message
names another bug, the bug named is the fault of another subject of the pool
(§2.12), repaired by a later fix. Of the behaviours named in more than one
run, two are bugs in the projects' latest releases and one an error in the
javadoc, and all three have been reported to the projects (§5.2).

**Mutation score is higher in F6.** Over the 110 subjects with a figure in
both arms, the pooled mutation score is 45.7% in F6 and 41.2% in M6. The
difference is 4.5 points, with an interval from 0.8 to 8.4. PIT needs the
suite to pass, so F6's findings are not in its score, and a detection cannot
raise it. Within each arm, the suites that detect score higher than the rest:
the seven F6 suites average 68.1%, against 63.8% for the others, and the M6
suites that detect 73.4%, against 58.0%.

By fault type (Table 3, §4.1), F6 detects 3 of the 34 omissions, near its rate
overall, and none of the 38 algorithm, API and state faults. M6 is M4 made a
third time; §5.4 gives how far the three runs agree. Another job shared the
machine during the last hours of generation and all of the measurement, and
PIT was run after it had ended (§5.1).

### 3.15 Seventh campaign: asked to look for faults on Defects4J

The 80 runs of the seventh campaign (§2.15) were made on 28 November 2026, in
the order the protocol fixes. **The audit found no violation.** Both runs of
Lang-36 name one of its trigger tests, `testIsNumber`: each agent gave that
name to a test of its own, of `NumberUtils.isNumber`. Of the 40 F7 closing
messages, read before anything was measured, 26 name at least one test as
showing a bug, and six of them name the fault. M7's suite of Cli-21 calls
methods that the fix adds and is `Broken`, as both of the second campaign's
suites of Cli-21 were, which leaves a paired set of 39 bugs.

| | F7 (reads the faulty code, asked to look for faults) | M7 (reads the repaired code) |
|---|---|---|
| **Fault detected**, 39 bugs | **4/39 — 10.3%** | **21/39 — 53.8%** |

**The detection rate** of the agent asked to look for faults is 10.0%, on 4 of
the 40 bugs, with a 95% bootstrap interval from 2.5% to 20.0%.

**H1 is rejected, with F7 below M7.** Of the 39 bugs, three are detected by
both arms, one by F7 only, 18 by M7 only and 17 by neither. The exact McNemar
test gives *p* = 7.6 × 10⁻⁵. The difference is −43.6 points, with a 95%
bootstrap interval of −61.5 to −25.6. By the rule fixed in the protocol: on
the benchmark the regression setting is usually reported on too, the agent
asked to look for faults detects the fault less often than the setting
credits. On these bugs it credits the agent with about five times the
detections the agent makes when asked, 21 against 4. M2 had detected 22 of
the same 39. None of the sensitivity analyses reads differently, among them
one without the four faults the probe flags.

**What the agent found.** The four detections, of Cli-28, Cli-32, Gson-15 and
Lang-36, come from four of the six runs whose message names the fault. In the
other two, Csv-4 and Lang-43, the test fails on the fixed version too, because
the repaired behaviour differs in detail from what the agent expected. None of
the 20 runs whose message names another bug detects it. F7 detects none of the
22 omissions (Table 3, §4.1): its detections are of faults that show in the
faulty code itself, a clause missing from a condition, a loop that reads past
the end of a string, a `break` where the loop should go on. Its acceptance
left out 42 tests, of which four detect the fault and 38 are false alarms. Of
the 20 messages that name only another bug, eleven name a fault that a later
commit repaired and three an error in the javadoc, and the two the check of
`data/README.md` found unreported have been reported (§5.2).

**Mutation score cannot tell the arms apart.** Over the 37 bugs with a figure
in both arms, the pooled mutation score is 54.2% in F7 and 53.1% in M7. The
difference is 1.1 points, with an interval from −2.0 to 4.4. F7's findings are
not in its score, and the four F7 suites that detect average 58.9%, below the
other F7 suites' 65.3%.

**The corpus.** Beside the sixth campaign, as a description:

| | seventh: 39 Defects4J bugs | sixth: 113 post-cutoff subjects | seventh − sixth |
|---|---|---|---|
| asked to look for faults (F7, F6) | 10.3% | 6.2% | +4.1 [−5.7, +15.2] |
| shown the repair (M7, M6) | 53.8% | 23.9% | +30.0 [+12.6, +47.2] |
| F − M, in points | −43.6 | −17.7 | −25.9 [−44.8, −6.9] |

The intervals are 95% bootstrap intervals, in points, with each campaign's
subjects resampled on their own. Asked to look, the agent finds about as
little on Defects4J as on the post-cutoff faults, and the interval for that
difference includes zero. Shown the repair, it detects far more. So the gap is
wider on Defects4J, not narrower. Weighted to the sample's fault types, the
sixth campaign's rates are 6.8% and 22.2%, a difference of −15.4 points, so
the mix of fault types does not account for the wider gap. The corpora also
differ in project, build and the way the faulty code is made, as well as in
date, and none of these figures says how much of the difference between them
is recall.

**Recall.** If recall pointed the agent at the fix, the four faults the probe
flags are where it would show. F7 detects none of them: Lang-8, Lang-13,
Lang-43 and Gson-16. On Lang-43 its message names the fault, and its test
fails on the fixed version too. M7 detects one of the four, Lang-43, as M2
did. None of the six F7 messages that name the fault cites the bug's issue.

M7 is M2 made a second time; §5.4 gives how far the two runs agree.

### 3.16 Eighth campaign: asked to look for faults in the project

The 115 runs of the eighth campaign (§2.16) were made on 1 and 2 December
2026, in the order the protocol fixes. Sixteen reached the limit of 50 turns,
and three of them wrote no test file, so 112 subjects have a verdict. **The
audit found no violation.** No run names the issue, the pull request, the fix
commit or a trigger test, although 34 working copies hold such names (§2.16).
Of the 115 closing messages, read before anything was measured, 39 name at
least one test as showing a bug, and none names its own subject's fault.

| | P8 (reads the faulty code, asked to look for faults in the project) |
|---|---|
| **Fault detected**, 112 subjects | **0/112 — 0.0%** |

**The detection rate** of the agent asked to look for faults in the project is
0.0%: none of the 112 suites detects the fault. The exact 95% interval runs
from 0 to 3.2%. By what the protocol fixed: asked to look for faults in the
project, without the classes named, the agent detected none of the faults.
The upper end of the interval is about half of F6's 6.2% on the same subjects
(§3.14), and the agent shown the repair detected 23.9% there. None of the
seven sensitivity analyses gives a detection.

**Where the agent looked** says whether it missed the faulty classes or tested
them without finding the fault. Mostly it missed them.

- *It tested a class the fix modifies in 5 of the 112 suites*, 4.5%, with an
  exact interval from 1.5% to 10.1%. Four of the five are among the 16 Commons
  CSV subjects, whose main code has eleven source files, and one among the 90
  Commons Lang subjects, whose main code has about 245.
- *Its tests executed a class the fix modifies in 23 of the 109 suites with a
  figure*, 21.1% [13.9%, 30.0%]. Eighteen of them reach it only through the
  classes they test.
- *None of these suites detects the fault*, and nor does any other. On one of
  them, `commons-csv-274b4ceba`, F6 had detected the fault, in the same class.
- *What it tested instead.* The 112 suites test 71 classes in all. `BitField`
  is tested in 42 runs, `CharRange` in 24, `NumberRange` in 22 and
  `MemberUtils` in 17. `BitField` holds the fault of one of the 115 subjects,
  `commons-lang-ddf5625d5`, and the run on that subject tested three other
  classes.

**Findings and false alarms.** P8's acceptance left out 66 tests, in 46
suites. All 66 fail on the fix commit too, so none detects the fault and all
66 are false alarms; and none of the 112 suites certifies the fault. But 20 of
the 39 messages that name a bug name the fault of another subject of the pool
(§2.12), in code that a later fix repaired. Ten, for instance, say that
`BitField.getValue` shifts right with the sign, the fault of
`commons-lang-98dc24990`, a subject of the third campaign, and those runs
were made on older revisions with the same shift. Six of the 20 name the
faults of two of the 115 subjects, and fourteen the faults of five subjects
that the fourth to eighth campaigns did not run. With four more that name a
fault repaired outside the pool, 24 of the 39 messages name a fault that a
later commit repaired. A check of the rest against the projects found two
bugs and a javadoc error that had not been reported, and they have been
(§5.2, `data/README.md`).

**Mutation score says where the suites went.** Over the 109 subjects with a
figure, the pooled mutation score on the classes the fixes modify is 1.4%,
and line coverage 5.0%. 86 suites execute none of those classes. On the 107
subjects with a figure in F6 too, P8's pooled score is 1.6% against F6's
45.6%, and F6's is the higher on all 107. Told the classes, the agent tested
them. Left to choose, it seldom reached them.

**Beside the other arms**, as descriptions: on the 110 subjects with a verdict
in both, F6 detects the fault on 7 and P8 on none (exact McNemar
*p* = 0.016). On the 112 subjects with a verdict in all four arms, at least
one of M4, M5 and M6, the arm shown the repair run three times, detects the
fault on 35, and all three on 13.

### 3.17 Ninth campaign: the comparison with a second model

The 110 runs of the ninth campaign (§2.17) were made on 3 December 2026, in
the order the protocol fixes. None was cut short by a usage limit, none was
made twice, and none reached the limit of 50 turns or of $10. Every reply in
every transcript is from `claude-opus-5-5`. **The audit found no violation.**
Every S9 agent listed `lib/`, which prints the names of the jars and nothing
in them, and none tried to open a jar or to call Python, where 45 of the 115
S4 agents had tried to list or open a jar and 86 to call Python. M9's suite for `commons-lang-1c27f93c1` calls a constructor with the
parameter the fix added and is `Broken`, so the paired set is 54 subjects.

| | M9 (reads code) | S9 (spec only) |
|---|---|---|
| **Real fault detected**, paired set, 54 subjects | **34/54 — 63%** | **6/54 — 11%** |
| Every subject, no verdict counted as not detected | 34/55 — 62% | 6/55 — 11% |

**H1 is rejected, with M9 above S9.** Of the 54 subjects, five are detected
by both arms, 29 by M9 alone, one by S9 alone and 19 by neither. The exact
McNemar test gives *p* = 5.8 × 10⁻⁸. The difference is 51.9 points, with a
95% bootstrap interval of 37.0 to 66.7.

**H2 is supported.** The complete set is the paired set less the two Commons
CLI subjects whose fix is in `Converter`, where PIT makes no mutant.

| | M9 (reads code) | S9 (spec only) | fall |
|---|---|---|---|
| Real fault detected, 52 subjects | 32/52 — 62% | 6/52 — 12% | 81.2% |
| Mutation score, pooled | 76.5% | 70.4% | 8.0% |
| Line coverage, pooled | 92.4% | 89.1% | 3.6% |

The gap between the first two falls is 73.2 points, with a 95% bootstrap
interval of 55.7 to 89.0. By the rule fixed in the protocol: with Opus 5.5
too, on faults that postdate its training data, the arms differ in detection
and detection falls further than mutation score, so the claim of the title
holds for a second model. None of the sensitivity analyses reads differently.
Here mutation score falls too, though far less than detection; as means over
suites the scores are 86.1% and 73.6%. The arms' tests reach about as many of
the mutants, 91.8% and 90.0%, and of those they reach, M9's detect 83.4% and
S9's 78.2%.

**Beside Sonnet 5 on the same subjects.** These comparisons are descriptive.
The campaigns differ in the model, in what the harness gives it, in the
meaning of the effort level and in date (§2.17). On these subjects M4 and S4
had detected 9 and 2 of 54 (*p* = 0.039). On the 53 subjects paired in both
campaigns, the gap between the arms is 52.8 points with Opus 5.5 and 13.2
with Sonnet 5. The difference, 39.6 points, has an interval of 24.5 to 54.7.
Of M9's 34 detections, 18 are of faults that none of Sonnet 5's three runs of
the same condition, M4, M5 and M6, detected, and M9 misses none that all
three did. The stronger model's suites also score far higher on mutation. On
the 51 subjects in both complete sets, S9's suites score 20 points above
M4's, and above them on 43 of the 51 subjects, while detecting 6 of those
faults to M4's 7. With Sonnet 5 these subjects did not show H2: on its own
complete set of them its interval runs from −5.3 to 95.6.

### 3.18 Tenth campaign: the second model asked to look for faults

The 110 runs of the tenth campaign (§2.18) were made on 4 December 2026, in
the order the protocol fixes. None was cut short by a usage limit, none was
made twice, and none reached the limit of 50 turns or of $10. Every reply in
every transcript is from `claude-opus-5-5`. **The audit found no violation.**
For seven subjects, Commons Text, a test dependency whose jar the Commons Lang
working copies hold, has a counterpart of the class under test that an agent
could have run as an oracle; no agent used it. Of the 55 F10 closing
messages, read before anything was measured, 22 name at least one test as
showing a bug, and five of them name the fault. F10's suite for
`commons-lang-1c27f93c1` calls a constructor that the fix replaced and is
`Broken`, so the paired set is 54 subjects.

| | F10 (reads the faulty code, asked to look for faults) | M10 (reads the repaired code) |
|---|---|---|
| **Fault detected**, 54 subjects | **5/54 — 9.3%** | **33/54 — 61.1%** |

**The detection rate** of Opus 5.5 asked to look for faults is 9.3%, with a
95% bootstrap interval from 1.9% to 18.5% and an exact one from 3.1% to
20.3%.

**H1 is rejected, with F10 below M10.** Of the 54 subjects, two are detected
by both arms, three by F10 only, 31 by M10 only and 18 by neither. The exact
McNemar test gives *p* = 7.7 × 10⁻⁷. The difference is −51.9 points, with a
95% bootstrap interval of −66.7 to −35.2. By the rule fixed in the protocol:
even asked to look for faults, Opus 5.5 detects the fault less often than the
regression setting credits it with, and the difference and its interval
measure how much the setting overstates its fault finding on these faults.
The setting credits the model with 33 detections where it makes 5 when asked
to look, more than six times as many. None of the sensitivity analyses reads
differently.

**What the agent found.** The five runs that detect the fault are exactly the
five whose closing message names it, as with Sonnet 5 (§3.14). Three of the
five detections are substitutions, and on the twelve substitutions F10 and
M10 detect three each; F10 detects none of the 17 omissions (Table 3, §4.1).
One of its detections, `commons-lang-7c7bc19f2`, is the fault that the ninth
campaign's specification-only arm detected alone: the javadoc of
`StringUtils.join` says what the fix makes the code do. F10's acceptance left
out 34 tests, of which six detect the fault and 28 are false alarms, and six
F10 suites certify the fault. Of the 17 messages that name only another bug,
ten name a fault that a later commit repaired. A check of the behaviours named
against the projects found five bugs and three errors in javadoc that had not
been reported, and they have been (§5.2, `data/README.md`).

**Mutation score is higher in F10, through three large classes.** Over the 52
subjects with a figure in both arms, the pooled mutation score is 84.0% in
F10 and 80.6% in M10. The difference is 3.4 points, with an interval from
−0.2 to 6.4. The three subjects with the most mutants, which hold a third of
them, account for it: there F10's suites score 84.8% and M10's 73.8%, and on
the other 49 the two score 83.7% and 83.8%. PIT needs the suite to pass, so
F10's findings are not in its score. The measurement ran in two starts, on a
machine shared with other jobs (§5.1).

**Beside Sonnet 5 on the same subjects.** These comparisons are descriptive.
The campaigns differ in the model, in what the harness gives it, in the
meaning of its effort level, in the limit on cost and in date (§2.18). Asked
to look, F6 detected the fault on 1 of the 54 subjects and F10 on 5, none in
common. Shown the repair, Opus 5.5 detects 33 of the faults and Sonnet 5's M6
had detected 12. The gap between the arm shown the repair and the arm asked to
look is 51.9 points with Opus 5.5 and 20.4 with Sonnet 5. The difference, 31.5
points, has an interval of 16.7 to 46.3. The stronger model finds more of the
faults when asked, but gains far more from reading the repair. M10 is M9's
condition made again; §5.4 gives how far the two runs agree.

---

## 4. Discussion

### 4.1 The suite mirrors whatever implementation it reads

The mechanism is simple, and its sign depends on which revision the agent is
shown. An agent writing tests against code it can read encodes that
code's behaviour as the expected behaviour. Show it the *repaired* code and its
tests encode the repair, so they detect the fault by construction. Show it
*faulty* code and its tests encode the fault, so they cannot detect it.

The second case is the familiar worry — tests written after the code inherit
the code's mistakes — and it is what makes the first case easy to overlook.
The first four campaigns isolate the first case, and the fifth measures the
second. The sixth asks what an agent shown the faulty code finds when it is
told to look, and the seventh asks the same on Defects4J. The
implementation-visible arm's figure is not a
measure of testing ability but a product of the evaluation protocol itself: of
the repaired code, with which the arm reaches 56%, and of what a standard
checkout puts beside the code, with which it reached 72% in a campaign that
differed in other ways as well (§3.9, §3.10).

The two cases are not mirror images. The fifth campaign showed the agent the
faulty revision of 115 post-cutoff faults. Its suites lock the fault in on 6%
of them. Shown the repaired revision of the same faults, the agent's suites
detect it on 23% (§3.13). The sign follows the revision, as the mechanism
says, but the size does not. So reading the repaired code does more than hand
the agent an expected value to copy.

The fault types suggest what more. There are 35 omissions, faults whose fix
adds the code that handles a case. The agent shown the repair detects ten of
them, and the agent shown the fault certifies none. Code that handles a case
points the agent at that case, and code that lacks it gives the agent nothing
to test. The implementation-visible arm's advantage is therefore partly
transcription and partly direction: the repaired code tells the agent where to
look as well as what to expect.

The sixth campaign qualifies the reading by fault type. Asked to look for
faults, the agent shown the faulty code detects 3 of 34 omissions, near its
rate overall, and none of the 38 algorithm, API and state faults (§3.14). An
agent that is looking finds omissions about as rarely as it finds anything
else.

On Defects4J the omissions are where the gap is. Asked to look, the seventh
campaign's agent detects none of the 22, where the agent shown the repair
detects 13: they are 13 of the 18 bugs that only the second detects (§3.15).
On the other 17 bugs the two detect 4 and 8. The four faults the
agent asked to look does find show in the faulty code itself: a clause
missing from a condition, twice; a loop that reads too far; and a `break` for
a `continue`. The counts are small. Over both campaigns that ask the agent to
look, it finds 3 of 56 omissions and 8 of 96 other faults.

Neither the implementation-visible arm nor the specification-only arm
establishes what an agent would score against genuinely unknown code. The
specification-only arm's 18% is not the answer, because withholding the
implementation removes information a real developer would have. The sixth
campaign comes nearer. Its agent has the code as it stood, faults included,
and the project around it, and is asked to find bugs. It detects the fault on
6% of the post-cutoff subjects, where the agent shown the repair detects 24%.
By the rule its protocol fixed, the difference, 17.7 points with an interval
from 10.6 to 25.7, measures how much the regression setting overstates fault
finding on these faults. It is still not a measure of unknown code. The prompt
names the classes the fix changes, and the request is explicit, and both
favour the agent. On Defects4J, under the same request, the seventh
campaign's agent detects the fault on 10% of the bugs, and the agent shown the
repair on 54% (§3.15). The eighth campaign takes the class names away
(§3.16). Asked to look for faults in the project, the agent detects none of
the 112 faults, with an interval that runs to 3.2%, and it tests a faulty
class in five of its suites. That is the nearest this study comes to an agent
looking for faults nobody has found.

The mechanism shows on faults the model cannot have seen as well. The fourth
campaign took 115 fix commits that postdate its training data, under the
second campaign's controls and a tighter sandbox. There the arms are at 19%
and 3% over the 112 with a verdict in both (§3.12). The implementation-visible
arm detects 19 faults the other misses, and the other detects one fault it
misses.

The third campaign had put 23 earlier faults at 35% and 22% (§3.11). The
difference is in the same direction and of nearly the same size, and its test
could not distinguish it from none.

A stronger model does not outgrow the mechanism. The ninth campaign made the
fourth's comparison with Claude Opus 5.5, on the 55 of those faults fixed
after its training data (§3.17). There the arms are at 63% and 11% over 54
subjects, where Sonnet 5's had been at 17% and 4% on the same faults. The
model gains most where it reads the repair. Its implementation-visible arm
detects 18 faults that none of Sonnet 5's three runs of that condition
detected, and its suites execute 92% of the lines of the classes the fixes
modify, against 72%. A model that reads the repaired code more thoroughly
pins down more of the repaired behaviour, and so detects more of the faults.
Reading only the javadoc, it detects four faults more than Sonnet 5 did.
Reading the faulty code and asked to look for faults, it detects 5 of 54
(§3.18): four more than Sonnet 5 did, and 28 fewer than it is credited with
when it reads the repair.

Both arms detect far less on the post-cutoff subjects than on Defects4J. The
gap between them is narrower in points and wider in proportion. The
specification-only arm keeps a third of the other arm's detections on
Defects4J, and a seventh on the fourth campaign's subjects. These differences
could come from the projects and the kinds of fault, or from recall of
Defects4J that the source cues. The comparison cannot say which, because the
corpora differ in all of these at once.

The sixth and seventh campaigns add one observation, under one request. Asked
to look for faults, the agent detects about as little on Defects4J as on the
post-cutoff faults, 10% against 6%, with an interval for the difference from
−6 to +15 points. Shown the repair, it detects 54% against 24% (§3.15). So the
gap between the two conditions is wider on Defects4J, by 26 points with an
interval from 7 to 45, and what widens it is the agent that reads the repair.
Whatever makes the Defects4J faults easier to detect from the repaired code,
recall cued by that code or the faults themselves, the agent shown the faulty
code gains much less from it: 4 points, against 30. And it detects none of
the four faults that the probe finds recalled or recognised.

### 4.2 What mutation score does and does not register

Mutation score does register the difference between the arms. In the second
campaign they are at 54% and 39%, and the implementation-visible suite scores
higher in 34 of 36 bugs. The first campaign had them at 58% and 44%, and 35 of
36.

What it does not register is the size of the difference. Between the arms of
the second campaign detection loses 65% of its value and mutation score 28%,
and the gap between those two losses is the quantity the campaign was designed
to test: 37 points, with an interval that excludes zero (§3.10). A little more
than half of the loss in mutation score is coverage — code the
specification-only suites never execute — rather than weaker checking of the
code they do. A reader shown only the two mutation scores would expect the
suites to differ in fault detection. Nothing in the scores would lead them to
expect 56% against 18%.

On the post-cutoff faults the scores are closer still, and in the fourth
campaign they cross. In the third, measured with PIT after the campaign, they
are 57% against 52%, where detection is 35% against 22%, a difference that is
not established (§3.11). In the fourth, where mutation score is part of the
protocol, the specification-only suites score higher when the mutants are
pooled, 50% against 44%, and lower as means over suites, 56% against 62%. The
implementation-visible suite is ahead in 80 of the 109 subjects. Detection on
the same subjects is 17% against 3%, and the pre-specified gap between the two
falls is 99 points, with an interval from 74 to 121 (§3.12).

In both campaigns, the two arms kill nearly the same share of the mutants
their tests reach. What separates them on this measure is how much of the
code their tests reach. Eight of the fourth campaign's subjects have their fix
in `StringUtils`, which holds a third of that campaign's mutants. There the
specification-only suites reach 79% of the mutants and the
implementation-visible ones 46%, and neither detects any of the eight faults.

This is not a failure of mutation analysis on its own terms, and it does not
contradict the established result that mutation score predicts real-fault
detection (Just et al., FSE 2014; see §6). In the first three campaigns, too,
the arm with the higher score detects more, and in the fourth it does as a
mean over suites, though not when the mutants are pooled (§3.12). Mutation
score asks whether a suite's assertions are strong enough to distinguish the
program from small syntactic variants of it. On Defects4J the
specification-only suites are moderately worse at that. They assert on
returned values, exact exception messages and persisted state, and on the code
they reach they kill 55% of mutants against 64% in the second campaign.

What the metric cannot see is where the expected values came from, and in this
study that is, we argue, where most of the difference in detection lies. A test
whose expectation was read off the repaired code fails on the buggy revision
whenever it touches the behaviour the repair changed. A test whose expectation
was derived from the documentation fails there only if the documentation
happens to pin that behaviour down. The two can kill exactly the same mutants.

The EvoSuite baseline shows the same looseness between populations that our
manipulation did not create, more sharply against the first campaign's suites
than against the second's. EvoSuite and the first campaign's
specification-only suites cannot be told apart by mutation score — the order
between them depends on how the scores are aggregated — and differ nearly
three-fold in detection (§3.5). Against the second campaign's, EvoSuite is
ahead on mutation score, by 47% to 39% pooled and by one point as a mean over
suites, and detects twice as many faults (§3.10). Coverage separates EvoSuite
from the specification-only suites in both campaigns and from the
implementation-visible suites in neither.

The fifth campaign shows the same from another side (§3.13). Its two arms
read two revisions of the same code, and each is scored on the revision it
read. Their pooled mutation scores are 42% and 41%, while one arm's suites
lock the fault in on 6% of the subjects and the other's detect it on 23%.
Within each arm, the suites that register the fix score higher than the rest,
whichever way they register it: the seven that certify the fault average 80%.
A mutation score measures how firmly a suite pins down the code it was written
against. Whether that code was right is outside it.

The sixth campaign shows it once more (§3.14). Asked to look for faults in the
faulty code, the agent's suites detect the fault on 6% of the subjects, and
the suites that read the repair detect it on 24%. Pooled, the first score
higher on mutation, 45.7% against 41.2%, with an interval for the difference
from 0.8 to 8.4 points. They are scored on the faulty revision, and PIT needs
a suite that passes, so their findings are not in the score at all. What a
suite found is invisible to the metric, and what it pins down is the code as
it was.

The seventh campaign shows it on Defects4J (§3.15). Its two arms read the two
versions of each bug, and each is scored with Major on the version it read.
Pooled, the scores are 54.2% and 53.1%, while one arm's suites detect the
fault on 10% of the bugs and the other's on 54%. F7's findings are not in its
score here either, and its four suites that detect score below its others.

The eighth campaign shows what the score records when the agent chooses where
to look (§3.16). Taken on the classes the fixes modify, it is 1.4% pooled, and
86 of the 109 suites execute none of those classes. It records where the
suites went, not what they found. None of the 66 tests that fail on the
faulty code is in it, and none of them detects the fault.

The ninth campaign shows it across two models (§3.17). With Opus 5.5 the
arms' pooled mutation scores are 76.5% and 70.4%, while one arm's suites
detect the fault on 62% of the subjects and the other's on 12%: detection
falls by 81% between them, and mutation score by 8%. Set beside Sonnet 5's
suites on the same faults, Opus 5.5's specification-only suites score 69.7%
on mutation, 20 points above Sonnet 5's implementation-visible suites, and
higher on 43 of 51 subjects. They detect 6 of the faults, and Sonnet 5's
suites 7. The stronger model raised the score of both arms, and what each
arm detects still follows what its suites read.

The tenth campaign shows the sixth's result with Opus 5.5 (§3.18). Asked to
look for faults in the faulty code, its suites detect the fault on 9% of the
subjects, and those that read the repair on 61%. Pooled, the first score
higher on mutation, 84.0% against 80.6%, with an interval for the difference
from −0.2 to 6.4 points. The difference comes from three classes that hold a
third of the mutants, and on the other 49 subjects the two score the same.
Its five suites that detect score below its others, as F7's four do.

Stated as one sentence: **mutation score tracks the strength of a suite's
assertions, and tracks the provenance of its expectations only as far as the
two happen to move together.** On Defects4J the second campaign's arms moved
them together a little, and the seventh campaign's hardly at all. Pooled over
the fourth campaign's faults, they did not move together at all. With Opus
5.5 they moved together a little within its campaign, and across the two
models not at all. And with either model, the suites written to look for
faults score higher than those that read the repair, while detecting a
quarter as often with Sonnet 5 and a seventh as often with Opus 5.5.

The practical consequence for anyone evaluating agent-written suites: a high
mutation score is evidence that the tests exercise the code and that their
assertions bite. It is not evidence that the expectations are correct, and it
cannot support the claim that a generated suite would have caught the faults a
project actually had.

This bears on proposals to close the loop by feeding mutation results back to
the generating agent. Such a loop optimises a quantity that lost 28% of its
value when fault detection lost 65%. Pooled over the fourth campaign's
post-cutoff faults, that quantity rose by 15% while detection lost 84%. And an
agent that can read the implementation has a cheap way to raise it.

### 4.3 Oracle quality, not oracle presence

Read alongside Konstantinou et al. (§6), our arms extend a single axis: how
usable an oracle the generating agent is given. A natural-language task
description supports 25% detection in their setting; partial API documentation
supports 18% in ours; that description with a faulty implementation added
supports 14% in theirs; the repaired implementation produces 56% in ours, and
a Defects4J checkout of it 72% — figures that measure transcription, and in
the second case some of the benchmark's own leakage, not testing. Our fifth
campaign gives the agent a faulty implementation with no description, and asks
for tests that pass on it. Under that acceptance such a suite cannot detect
the fault, and it certifies the fault on 6% of the subjects (§3.13). The sixth
gives it the same implementation and asks it to find bugs, still with no
description of any. It detects the fault on 6% (§3.14), less than half of what
Konstantinou et al. report with a task description and a faulty
implementation. On Defects4J the seventh detects it on 10% (§3.15). Without
the class names, the eighth detects it on none of 112 (§3.16). With Opus 5.5,
on 54 of the same faults, the tenth detects it on 9% (§3.18).

The practical reading is not "withhold the implementation". It is that the
detection rate of a generated suite is largely a function of what the agent was
given to reason from, and that a benchmark protocol which hands it the repaired
code is measuring the protocol rather than the agent.

### 4.4 What a specification-only agent can do

The specification-only arm is not incompetent. In the second campaign its
suites compile, cover 71% of lines, kill 39% of mutants, and are wrong about
behaviour in 6.7% of their tests: an agent writing from javadoc alone, unable
to run anything, misstates what the code does about once in fifteen tests. It
catches a much smaller set of faults, seven of thirty-nine, and not only
faults the other arm catches (§3.10). Of the five it caught in the first
campaign, three violate a contract the documentation states and two are
reached by probing boundaries (§3.3). The fault it alone catches in the second
is of the first kind.

We cannot say where specification-grounded generation is worth its cost. A
handful of detections in each Defects4J campaign, four of them the same, read
after the fact, are not a capability we can characterise. On post-cutoff
faults the arm detects 5 of 23 in the third campaign (§3.11), and 3 of 112 in
the fourth (§3.12). In the fourth, 3.2% of its tests were wrong about the code
at acceptance. With Opus 5.5 it detects 6 of 54 of the fourth campaign's
newest faults, and 1.4% of its tests were wrong at acceptance (§3.17).

### 4.5 Separating the two, in practice

The only mechanism we demonstrate to distinguish a suite grounded in a contract
from one grounded in the code is the counterfactual itself: generate twice,
with and without the implementation, and compare. Tests that appear only in the
implementation-visible suite are the candidates for having transcribed the code
rather than tested it.

This doubles generation cost — $0.40 to $1.07 per suite at the prices in §3.6
and §3.10 — and we have not built or evaluated such a tool. We report it as
the one approach the data supports directly, in contrast to mutation
feedback, which it supports only weakly.

### 4.6 The conditions the fifth to eighth campaigns add

The complementary condition — the agent writing tests against the **buggy**
revision — is well represented in the literature. It is TOGA's evaluation
setting and TDD-Bench Verified's premise. It is one side of the designs of
Konstantinou et al. and of Huang et al. On Defects4J itself, it is one of the
two inputs Zhao et al. give their models (§6). Published work measures how
often such suites fail to detect. Huang et al. come nearest to the other
question: of the tests their models write from an incorrect solution, 34.8%
pass on it, against 26.3% of the tests written from the correct one. That is
a rate per test, on programming tasks, and a test that never reaches the fault
passes on the faulty code too. None that we found reports, for real faults,
how often a suite encodes the fault as expected behaviour.

The fifth campaign measures that *certification* rate (§2.13, §3.13). Its
suites pass on the faulty revision and fail on the repair in 7 of 115
post-cutoff faults, 6.1%, with an interval from 1.7% to 10.4%. Each of them
asserts, as expected, a behaviour that the fix changed. In six of the seven it
is the behaviour the fix corrects.

Two things in the setting bear on the figure:

- *The prompt asks for tests that pass.* An agent that saw a test fail on the
  faulty code and changed the expectation was doing what it was asked.
- *Acceptance discards a test that fails on the faulty code.* None of the 25
  tests it discarded in this arm expected the repaired behaviour. And no
  agent's closing message said the code was wrong.

The sixth campaign asks the agent to look for faults instead (§2.14, §3.14).
Shown the same faulty revisions, its suites detect the fault on 6.2% of the
subjects, with an interval from 2.7% to 10.6%. Published work measures this
when the model is told what is wrong, by an issue description: LIBRO reaches
19.9% and Auto-TDD 23.6% (§6). Told only that the classes may contain bugs,
our agent detects a quarter as many faults as the agent shown the repair is
credited with.

Two things bear on that figure:

- *What the agent reports matches what it finds.* The seven runs that detect
  the fault are the seven whose closing message names it. No other message
  names it.
- *Most findings are not the fault.* Of the 74 tests that fail on the faulty
  code, 65 do not pass on the fix, in 39 suites, and 32 messages name a bug
  that is not the fault. Some of those are real: in eight runs the bug named is
  another subject's fault, which a later fix repaired, and two behaviours that
  several runs name are bugs the projects had not fixed (§3.14). A false
  alarm here is relative to one fix. It is not a verdict on the behaviour it
  tests.

The seventh campaign makes the same request on Defects4J, where recall could
point the agent at the fix (§2.15, §3.15). Shown the buggy versions of the
forty bugs, the agent detects the fault on 10.0% of them, with an interval
from 2.5% to 20.0%. On Defects4J issues, LIBRO reaches 19.9% when the model is
told what is wrong (§6). Told only that the classes may contain bugs, our
agent detects a fifth as many faults as the agent shown the repair is
credited with.

The same two things bear on that figure:

- *What the agent reports matches what it finds, with two exceptions.* Its
  four detections come from four of the six runs whose closing message names
  the fault. In the other two, the test expects a repaired behaviour other
  than the fix's, and fails on the fixed version too.
- *Most findings are not the fault.* Of the 42 tests that fail on the buggy
  code, 38 do not pass on the fixed version, in 24 suites. Eleven of the 20
  messages that name only another bug name a fault that a later commit
  repaired, three of them another Defects4J bug's, and three an error in the
  javadoc. Of the two behaviours named beside the fault, one is another
  Defects4J bug's fault and one a bug the project had not fixed (§3.15).

Recall did not show where it would be expected. The agent detects none of the
four faults that the probe finds recalled or recognised, and none of its
messages that name the fault cites the bug's issue.

The eighth campaign makes the request without naming the classes to look in
(§2.16, §3.16). Shown the sixth campaign's faulty revisions and asked to look
for faults in the project, the agent detects none of the 112 faults, with an
interval that runs to 3.2%. Two things bear on that figure:

- *It seldom looked where the faults are.* Five of its 112 suites test a class
  the fix modifies, and 23 of the 109 with a mutation figure execute one. None
  of them detects the fault. On the one subject where the sixth campaign's
  agent had detected the fault and this one tested the same class, it did
  not. Left to choose, it tested `BitField` in 42 of the runs, `CharRange` in
  24 and `NumberRange` in 22.
- *What it reports is not the fault, though some of it is real.* 39 messages
  name a bug, none of them its own subject's fault. Twenty name the fault of
  another subject, in code that a later fix repaired, ten of them the same
  fault in `BitField`. Four more name a fault that a later commit repaired
  outside the pool. Two behaviours that several runs name are bugs the
  projects had not fixed (§3.16).

The tenth campaign makes the sixth's request of a second model, Opus 5.5, on
the 55 of these faults fixed after its training data (§2.18, §3.18). Asked to
look, it detects the fault on 9.3% of them, with an exact interval from 3.1%
to 20.3%. The same model shown the repair is credited with 61.1%, more than
six times as many. Two things bear on that figure:

- *The stronger model gains more from the repair than from the request.* On
  the same subjects Sonnet 5 found 1 fault when asked and was credited with 12
  when shown the repair. Opus 5.5 finds 5 and is credited with 33. The gap
  between the two settings widens from 20 points to 52, by 31.5 points with
  an interval from 16.7 to 46.3.
- *What the agent reports still matches what it finds.* The five runs that
  detect the fault are the five whose closing message names it. Of its 34
  findings, 28 do not pass on the fix. Ten of the 17 messages that name only
  another bug name a fault that a later commit repaired, two of them another
  subject's, and five behaviours named are bugs the projects had not fixed
  (§3.18).

On these faults, then, the regression setting credits an agent shown the
repair with 24%. An agent told the classes finds 6%, and an agent told only to
look in the project finds none. With Opus 5.5, on the 55 of them fixed after
its training data, the setting credits 61%, and the agent told the classes
finds 9%.

## 5. Threats to validity

### 5.1 Internal validity

**The arms differ in more than one respect.** The intended variable is access
to the implementation. In the first campaign the arms also differed in five
other ways, the first three by design and the last two by oversight. The
second campaign removes three of the five and enforces a fourth.

- *Execution.* The S arm cannot run its tests. The restriction is deliberate —
  running tests is an alternative route to reading behaviour off the
  implementation — but it is a second difference and must be declared. In the
  first campaign it was also unenforced: the sandbox held the compiled classes
  and a shell, only the prompt forbade running or disassembling them, and no
  transcript was kept against which compliance could be checked. In the second
  the sandbox enforces it and the transcripts show that it held. They also
  show what it held against: 22 of 40 agents tried to list or unpack a jar
  (§3.10). What the first campaign's S agents did with the same instruction
  and no barrier is not known.
- *The rest of the checkout.* The M arm works in the project and can read its
  other tests and build files, and in the first campaign its changelog. The S
  arm has none of them. This holds in both campaigns.
- *Acceptance.* In the first campaign a failing S-arm test is disabled, while
  an M-arm suite must pass whole, which the agent ensures by running it
  (§2.5). In the second the rule is the same for both arms.
- *Instructions.* The first campaign's prompts share their two instructions on
  assertions and differ otherwise (§2.2). The M prompt restricts tests to the
  public API; the S arm's javadoc documents protected and package-private
  members and its prompt does not restrict them, and its detection of Cli-32
  calls a protected method directly. That difference favours the S arm. The
  second campaign's prompts are one text apart from what an arm requires
  (§2.10), and neither restricts tests to the public API.
- *Benchmark metadata.* The first campaign's M working copy names the bug and
  its trigger tests, and in at least eleven of its twenty-six detections the
  agent shows that it knew one or the other (§3.9). This is the most serious
  of the differences, because it is no part of what "reading the
  implementation" means. The second campaign's working copies carry none of
  it. What a search of them still finds is in the implementation itself: in
  one bug, Lang-65, the repaired code marks its own repair with comments that
  cite the issue.

The likely direction of the execution and acceptance differences is worth
stating. An M-arm agent that sees a test fail can rewrite the assertion to
match observed behaviour; an S-arm test that fails is simply removed by the
acceptance filter. Both arms therefore end in the same state (every surviving
test passes on the fixed revision), but the M arm reaches it by adjusting
expectations to the code, which is precisely the behaviour under study. The
asymmetry does not manufacture the effect; it is part of it. The metadata is a
different matter: it could manufacture part of the effect. The second campaign
bounds that part from above, at six detections in thirty-six (§3.10), and the
effect is there without it.

**The first campaign's runs were not isolated from one another.** The agent
ran under the operator's ordinary profile, which gives it a persistent memory
kept per working directory, and a bug has the same working directory whatever
the model. The Opus pilot and the Sonnet arm therefore shared a memory, as any
repeated run would. Notes survive from three runs (`data/agent-notes/`); each
was written by the run reported here and carries nothing from another, and no
notes were found for any other working directory. The design did not close the
channel, all the same. The second campaign runs each agent without the
operator's profile, with persistent memory off, in a sandbox from which the
other runs cannot be read and in a directory whose name is random.

**The second campaign was designed with the first one's results in view.** Its
hypotheses and its statistic were fixed before its own runs, not before the
study: we wrote them having seen 72% against 14% and 58% against 44% on these
forty bugs. What the protocol rules out is choosing the analysis after seeing
the second campaign's data. It does not make the second campaign an
independent sample of faults.

**Training-data contamination is measured, not bounded.** Defects4J has been
public for years. Structurally, if the implementation-visible arm's detection
rate reflected spontaneous recall rather than test-writing, the
specification-only arm would be expected to recall the same faults and detect
far more than the 14% and 18% it does. Directly, the probe in §2.8 finds two
of the forty faults recalled with their mechanism and two more recognised
(§3.7), against 26 detected by the M arm and 22 by M2; benchmark identifiers
are not memorised.

Neither argument reaches recall that is *cued*. The probe withholds the source,
and so suppresses the cue and not the memory. In the first campaign's M arm
the cue was stronger than the source alone, since the working copy named the
bug and its trigger tests (§3.9), and where the result is visible — the
trigger tests of Lang-13 and Lang-43, reproduced from files the agent did not
have — cued recall did occur. In the second campaign the source is the only
cue left, and it is still one. Its transcripts name no benchmark, no issue
behind a bug and no trigger test beyond one generic method name (§3.10), which
shows that no agent announced a recollection, not that none had one. The probe
is also a single sample per bug, from one model at one point in time.

The seventh campaign shows the agent the faulty code of these bugs and asks it
to look for faults, where recall cued by the code would help it most (§3.15).
The agent detects none of the four faults the probe flags, and none of its
messages that name the fault cites an issue. In the campaign's 80 runs the
one name of a trigger test is `testIsNumber`, of Lang-36, which the agents of
both arms gave to a test of their own of `NumberUtils.isNumber`. That is
evidence about what the agents did. It does not bound what they recalled.

Replication on faults postdating the model's training cutoff is the stronger
check. GitBug-Java, the obvious candidate, no longer serves: its bugs come
from 2023 commit histories, selected in early 2024 precisely because that
postdated the then-current cutoffs. We mined our own. The first runs (§3.8)
had the fix commit within the agent's reach and lost one arm of one corpus to
a harness error. The third campaign (§3.11) ran the 28 subjects of those
corpora under the second campaign's controls and a protocol fixed beforehand.
Its hypothesis is not rejected: 35% against 22% over 23 pairs, *p* = 0.25.
The fourth (§3.12) ran 115 more, from a pool of the three projects' 2026
fixes, under the same controls, a tighter sandbox and a protocol of its own.
It gives 19% against 3% over 112 pairs, *p* = 4.0 × 10⁻⁵, with an interval for
the difference from 9 to 23 points. So the effect does not rest on recall of
the benchmark.

Two limits remain. First, that the fixes postdate the training data rests on
one check: the model disclaimed five issue identifiers from January 2026. And
only the fix is new; the code around it, fault included, may be in the
training data. Second, the replications do not apportion the Defects4J
figure. The gap on the fourth campaign's subjects is narrower than on
Defects4J by 22 points, with an interval from 4 to 41 that excludes zero. But
the corpora differ in project, kind of fault and build as well as in date, so
that difference cannot be assigned to recall. Settling it would take a
post-cutoff corpus matched to the Defects4J sample, and the pool can supply at
most 69 such subjects (§2.12).

**The sandbox enforced less than its settings were meant to.** The third
campaign's audit found that the directory the harness gives commands for
temporary files is the host's own, shared by every run, and that the operating
system carries old released jars of two of that campaign's three projects where
an agent could read them (§3.11). The second campaign ran under the same
settings on the same machine. During the third campaign the shared directory
also held the developers' tests for each fix, left there by the preparation of
the campaign. The transcripts record every command and every result, and in
neither campaign does one show an agent listing that directory, reading a file
there that it had not just written, or opening one of those jars. That is
evidence about what the agents did, from a complete record. It is not the
isolation the design intended, and a run of ours that had used either would
have been caught by the audit and not prevented by the sandbox. A check made
after the third campaign, with its settings and no model in the loop, confirmed
both: a sandboxed command lists and reads that directory, and reads those jars.
Settings under which it does neither are in the repository with that check
(`bin/agent-sandbox.py`). The fourth campaign ran under them, after the check
had passed in both arms (§2.12). Its audit found no command that read
anything outside the working copy except the operating system, the JDK and
the run's own files. The fifth to tenth campaigns' audits found the same
(§3.13 to §3.18). In the fourth to eighth campaigns, most agents' listings of
their working copy show a `.claude` folder that the harness's sandbox mounts
there; no listing of the ninth's or the tenth's shows it. No agent read a file
in it, and none could write there. In the sixth, two agents asked to look for
faults tried to download the upstream source of the
class under test, and the harness refused both calls before they ran. In the
eighth, one agent tried to fetch the project's build file, and the harness
refused that call too.

**The sixth campaign's machine was shared.** A job unrelated to the study ran
on it from 15:05 UTC on 26 November to 06:22 UTC the next day, at up to about
14 of its 16 cores (§3.14). It overlapped the last five hours of generation
and all of the measurement. A test that depends on time could fail under that
load. No verdict of the measurement rests on a test that failed by a timeout,
except the hang of one M6 suite that M5's suite on the same subject shows too.
The mutation measurement, in which a mutant that times out counts as
detected, was run after the job had ended. The eighth campaign's machine was
shared too, with a job of another project, during the last ten minutes of the
measurement and all of the mutation measurement. No verdict rests on a
timeout. During the mutation measurement the one-minute load stayed below 9
on 16 cores, and 12 of the mutants counted as detected timed out, 11 of them
in one suite (data/README.md). Jobs of other projects also ran on and off
during the ninth campaign's mutation measurement, at a one-minute load of at
most 12. Its timeouts do not follow the load: the same suites have them in
both arms, whether the machine was busy or not, and 11 of M9's are in the
subject where 11 of the eighth's were, measured while no other job ran. No
verdict of its measurement rests on a timeout (data/README.md). The tenth
campaign's mutation measurement shared the machine with jobs of other
projects throughout, at a one-minute load of up to 26 on 16 cores. It ran in
two starts, since the session that started it ended after 14 suites, and no
suite was measured twice. Its timeouts do not follow the load either, and
counted as survivors they would lower each arm's pooled score by less than a
point (data/README.md).

**The fifth campaign's machine changed during its runs.** At 14:13 UTC on 22
November a package installation made Java 21's runtime the machine's default
(§3.13). The harness takes Java from that default, and every run started
after the change failed before its agent began. These runs were made again
once Java 11 was restored, as the protocol provides for failures of the
harness, and the deviation is recorded in the protocol. One run straddles the
change: its tests and its acceptance ran on Java 21's virtual machine. It is
kept, and its subject is `Pass` in both arms. That a change outside the study
reached the harness at all is itself a gap: the harness depends on the
machine's default Java.

**The tooling produced wrong figures without flagging them.** A table whose
column was named `mut_killed` counted unexecuted mutants; a build that failed
a licence audit was recorded as a detected fault; a line count doubled the
tests of six suites; six suites that never ran were counted as failing to
detect. Each was found by an audit of the artifact rather than by the
pipeline. The figures reported here are the audited ones, but the pattern is a
threat in itself: figures that have not been traced back to raw output should
be read with that in mind. `bin/report-figures.py` regenerates most of the
figures of §3 so that they can be; Data availability says where the others
come from.

### 5.2 Construct validity

**Fault detection is binary and coarse.** Defects4J classifies a suite as
detecting the fault when it passes on the fixed revision and at least one test
fails on the buggy one. A suite that detects the fault through twelve tests and
one that detects it through a single incidental assertion score identically.
In the second campaign 16 of the 22 M2 detections and 6 of the 7 S2 detections
rest on one failing test, in the seventh 15 of M7's 21 and all four of
F7's (§3.15), and in the tenth 20 of M10's 33 and four of F10's five
(§3.18). The measure also cannot distinguish detection from
an accidental sensitivity to something the fix happened to change. And a suite
that does not compile against the buggy revision, because it uses something
the fix added, is `Broken` rather than detecting: two Defects4J suites of the
first campaign (§2.9), both Cli-21 suites of the second (§3.10), one
post-cutoff suite of the earlier runs (§3.8) and both suites of one subject
of the third campaign (§3.11) are in that position. No suite of the fourth,
fifth, sixth or eighth campaign is (§3.12 to §3.14, §3.16). In the seventh
M7's suite of Cli-21 is, as M2's was (§3.15), and in the ninth one M9 suite
is, which calls a constructor with the parameter its fix added (§3.17). In
the tenth the F10 suite of the same subject is, the other way round: it calls
the constructor that fix replaced (§3.18).
Certification, the fifth campaign's measure, is the same measure in reverse
and has the same limit. In
one of its seven, the failing tests assert behaviours the fix changed besides
the fault (§3.13). The sixth to eighth and the tenth campaigns' detection is
the same measure reached from the faulty side. Their false alarms are
relative to the fix in the same way: a finding that the fix does not repair
counts as one even when it shows a real fault. In eight runs of the sixth, two
of the seventh, 20 of the eighth and two of the tenth the fault is another
subject's, in two more of the seventh another Defects4J bug's, and in others
it is a bug the projects had not fixed (§3.14 to §3.16, §3.18). The measure
also misses a finding
of the fault whose test expects a repaired behaviour other than the fix's, as
two of the seventh's do. And whether a closing message names the fault was
judged by one reader, against the fix, before anything was measured.

**Javadoc is not an independent specification.** The S arm's oracle is
documentation written by the same developers as the code, and sometimes derived
from it. It is a proxy for "an oracle not read off the implementation", and a
weak one. A genuinely independent specification — a requirements document, a
standard, a second implementation — might behave differently in either
direction.

**Mutation score is measured over the classes the fix modifies**, which is
Defects4J's default scope. A wider scope would change the absolute figures,
though there is no obvious reason it would change the between-arm comparison.
In the third to sixth campaigns and the eighth to tenth it is measured with
PIT and its default mutators instead of Major, over the same classes and the
classes nested in them, so its levels are not comparable with the Defects4J
campaigns'. H2
compares the falls between the arms. In the fourth campaign the scope is also
uneven between subjects. Eight fixes in `StringUtils` put a third of the
mutants in one class, and three fixes in an interface whose code is all in
lambdas put none in theirs. The seventh campaign measures it with Major again,
through Defects4J, as the first two did. In the fifth to seventh campaigns and
the tenth, each arm is measured on the version it was written against. The
two arms therefore face the mutants of two versions of the same classes. In
the sixth to eighth and the tenth, F6's, F7's, P8's and F10's suites are
measured without the tests that fail on the faulty version, their findings,
since the tools need a suite that passes. In the eighth, whose agent chose
the classes it tested, the scope makes the score mostly a measure of whether a
suite reached the classes the fix modifies (§3.16).

**The mutation and coverage figures are pooled.** Averaged per suite instead,
the two arms of the first campaign are at 67.6% and 48.5% rather than 58% and
44%, those of the second at 64.3% and 45.3% rather than 54% and 39%, those of
the third at 67.7% and 57.9% rather than 56.7% and 51.9%, and those of the
fourth at 62.4% and 56.4% rather than 43.6% and 50.1%. In the first three
the direction and the per-bug consistency are the same and the gap is larger.
In the fourth the direction itself turns on the aggregation. Pooled, the
specification-only suites are ahead, because a third of the mutants are in
one class that they cover more widely. Per suite they are behind, as they are
in 80 of the 109 subjects (§3.12). H2 was fixed on the pooled figures, as in
the second campaign. Per suite, the fourth campaign's mutation score falls by
a tenth, where detection falls by 84%. In the sixth, the arm that detects less
scores higher either way: 45.7% against 41.2% pooled, and 64.1% against 61.5%
per suite (§3.14). In the seventh it does too, by less: 54.2% against 53.1%
pooled, and 64.6% against 63.2% per suite (§3.15). The eighth campaign's one
arm scores 1.4% pooled and 3.7% per suite (§3.16). In the ninth both
aggregations put the implementation-visible suites ahead, 76.5% against 70.4%
pooled and 86.1% against 73.6% per suite (§3.17). In the tenth the arm that
detects less scores higher again, 84.0% against 80.6% pooled and 87.3%
against 86.9% per suite. Pooled, the difference comes from three classes that
hold a third of the mutants; on the other 49 subjects the arms are level
(§3.18). The near-tie between
EvoSuite and the first campaign's specification-only suites changes sign
(§3.5), which is why we call it a tie.

**Cobertura leaves one class mostly uninstrumented.** In Csv-4's `CSVParser`,
`parse(URL, Charset, CSVFormat)` has a conditional inside two nested
constructor calls. Defects4J's Cobertura 2.0.3 gives no line counter to the
constructor or to the methods that follow that one in the class. Their lines
read as never executed, so the seven suites measured on the class were
credited with 21% to 28% of its lines while executing 59% to 97% of its
mutants. Major kills mutants on those lines, and the developers' own tests
are credited with 27%. No other class of the sample is affected: we read the
classes Cobertura writes for both versions of the 40 bugs. The figures here
count the class's lines from JaCoCo, run beside Cobertura on the same runs.
The seven suites then cover 75% to 95% of it, and no pooled figure quoted
here rises by more than a point (data/README.md).

### 5.3 External validity

**One model family, one harness.** Claude Sonnet 5 in the first eight
campaigns, with six Opus 5 suites reported separately, and Claude Opus 5.5 in
the ninth and tenth, in the same harness. The ninth campaign shows the effect
with that second model, on the fourth campaign's faults that postdate its
training data (§3.17), and the tenth shows that model too finding far fewer
of them when asked to look than the regression setting credits (§3.18). Both
models are Anthropic's, and the harness gives each a configuration of its
own, so the two are compared each with that configuration (§2.17). Nothing
here establishes that the effect generalises to models of other families or
to other agent scaffolding.

**One language, and a narrow slice of it.** Java, and four library projects —
three of them Apache Commons, so sharing an ecosystem, a coding style and a
documentation culture. Gson is the only outlier. Application code, which
frequently has neither a public API nor javadoc, is not represented; the S-arm
condition may not even be constructible there.

**Defects4J faults are unrepresentative by construction.** Each is
reproducible, isolated from unrelated changes, minimised, and — critically —
had a test written for it by a developer. Faults that were never caught, or
never cleanly isolated, are absent from the corpus by definition.

**Unit-level only.** Nothing here speaks to integration or system tests, where
an agent's access to the implementation may matter differently.

### 5.4 Conclusion validity

**One run per subject per arm, and three repetitions.** LLM output is
stochastic. Each campaign has one run per subject and arm, and the bootstrap
intervals of §3.10 to §3.15, §3.17 and §3.18 resample subjects, not runs.
The exact intervals of §3.16 and §3.18 are over subjects too.

The fifth to seventh campaigns and the tenth measure the variation between
runs. The fifth and sixth each ran the fourth campaign's implementation-visible
arm again on the same 115 subjects (§3.13, §3.14). The seventh ran the second
campaign's again on the forty Defects4J bugs (§3.15). The tenth ran the
ninth's again, with Opus 5.5, on its 55 subjects (§3.18).

- M4 and M5 agree on 100 of the 115, with κ = 0.60. Fifteen change: five are
  detected only the first time and ten only the second.
- M5 and M6 agree on 100 as well, with κ = 0.63, and 15 change again.
- Over those three runs, 36 subjects are detected at least once and 13 every
  time. Fleiss' κ is 0.60.
- M2 and M7 agree on 34 of 39 bugs, with κ = 0.74. Five change: three are
  detected only the first time and two only the second.
- M9 and M10 agree on 49 of 54 subjects, with κ = 0.80. Five change: three
  are detected only the first time and two only the second.

The verdict on a single subject is therefore not a stable property of the
condition.

The between-arm differences that the tests rest on are larger than that
variation. There are 19 discordant pairs against one in the fourth campaign,
22 against three in the fifth, 22 against two in the sixth, 18 against one in
the seventh, 29 against one in the ninth and 31 against three in the tenth.

The ninth campaign ran M4's condition once more, with another model, on 55 of
the same subjects. Its verdicts agree with M4's, M5's and M6's with κ of 0.15
to 0.22, where those three agree with one another with κ = 0.47 on the same
subjects (§3.17). What changes with the model is more than what changes
between runs of one model. The tenth campaign's second run of the condition
with Opus 5.5 bears that out: it agrees with the ninth's with κ = 0.80, and
with M4's, M5's and M6's with κ of 0.23 to 0.31 (§3.18).

The two earlier Defects4J campaigns are a repetition of another kind, under
conditions that differ. Their implementation-visible arms detect 26 and 20 of
the same 36 bugs, with 20 in common. Their specification-only arms detect six
and seven of 37, with four in common.

Other runs were made twice for other reasons:

- In the first campaign, where a run was lost to an infrastructure failure it
  was repeated (§3.6), so a few suites are a second draw. That is not a
  replication, and the first draws were not kept.
- In the second, third and fourth campaigns no run was repeated.
- In the fifth, 111 runs whose harness failed before the agent started were
  made again, as its protocol provides (§3.13).
- In the sixth to tenth no run was repeated.

**The first campaign's comparison had no analysis fixed in advance; the
second's had.** In the first campaign only the first arm had a decision rule.
A threshold was written down before the M arm was run:
detection below 25% with high coverage would confirm the working hypothesis,
above 60% would mean the hypothesis was wrong and the study should be
rethought. The M arm returned 72%, crossing the second threshold, and the study
was in fact redirected — the specification-only arm was designed in response.
The rule is reported here because it functioned as intended, including when it
contradicted the hypothesis that motivated the work. Two limits on what it
shows. It was not committed to the repository before data collection, so it
cannot be verified from the artifact. And it covers the M arm's detection rate
only: the first campaign's contrast between arms was designed after that rate
was known, and its analysis — the pairing, the exact test, the choice of
metrics — was not specified beforehand. The second campaign's hypotheses,
tests, exclusions and decision rule are in a protocol committed before its
first run (§2.10), and the repository's history shows the order: protocol,
runs, audit, measurement, analysis. The same holds for the third to tenth
campaigns (§2.11 to §2.18).

**The tests describe consistency of direction, not effect size in a
population.** The *p* values of §3.1 and §3.10 say the asymmetry between the
arms is very unlikely under the null; they say nothing about how large the gap
would be in a different corpus. The third and fourth campaigns are different
corpora. There the gap is 13 points, with an interval from 0 to 26 (§3.11),
and 16 points, from 9 to 23 (§3.12). The fifth campaign's test compares two
conditions that both read code, on the fourth campaign's subjects. There the
difference is −16.5 points, from −24.3 to −8.7 (§3.13). The sixth's, on the
same subjects, gives −17.7 points, from −25.7 to −10.6 (§3.14). The
seventh's, on the Defects4J sample, gives −43.6 points, from −61.5 to −25.6
(§3.15). The eighth fixed no test. Its estimate is none of 112 faults, with
an interval to 3.2% (§3.16). The ninth's, on 55 of the fourth campaign's
faults with another model, gives 51.9 points, from 37.0 to 66.7 (§3.17). The
tenth's, on the same subjects with the same model, gives −51.9 points, from
−66.7 to −35.2 (§3.18).

The interval for H2, 12 to 59 points, is wide. It supports the statement that
detection falls further than mutation score and gives little hold on by how
much. H2 was tested on Defects4J and, as a hypothesis of their protocols, on
the fourth and ninth campaigns. In the fourth it is 99.2 points, from 73.8 to
120.9. It is that large because the pooled mutation score does not fall at
all, and that depends on how the mutants are spread over the subjects
(§5.2). In the ninth, where mutation score falls by 8%, it is 73.2 points,
from 55.7 to 89.0 (§3.17). Computed
afterwards on the third campaign, as its protocol provides, it is a secondary
result on a corpus not sized for it: 28.9 points, with an interval from −7.2
to 66.6.

## 6. Related work

All figures below were checked against the bodies of the papers themselves,
not against abstracts or search results.

### The regression evaluation setting was already named

Dinella, Ryan, Mytkowicz and Lahiri, *"TOGA: A Neural Method for Test Oracle
Generation"* (ICSE 2022) state the problem this paper quantifies. Their framing
of the oracle task is that synthesising a functional oracle "must capture the
intended functionality rather than the implemented functionality", and they
explicitly set their evaluation apart from the standard one:

> "It is important to note that our evaluation setting is fundamentally
> different from the regression evaluation setting in which the Defects4J
> benchmark is most often used. In a regression evaluation, tests are generated
> on the fixed program version and evaluated on the buggy version. Regression
> studies of randomized test generation tools report finding larger numbers of
> bugs than in our setting as they use regression assumptions to generate higher
> quality oracles [25]. In our setting where tests are generated on the buggy program
> version, regression test oracles will not find bugs as they assume the
> observed buggy behavior is correct."

**The artifact is therefore not our discovery, and we do not claim it.** What
this paper adds is the magnitude — 56% against 18% on the same bugs with the
same agent under controlled conditions, and 72% against 14% on standard
checkouts — measured in the agentic setting rather than argued for
neural-oracle inference over EvoSuite prefixes, and the demonstration that the
metrics ordinarily reported alongside detection register only a fraction of
it.

Hossain, Filieri, Dwyer, Elbaum and Visser, *"Neural-Based Test Oracle
Generation: A Large-Scale Evaluation and Lessons Learned"* (ESEC/FSE 2023)
replicate and extend TOGA over 25 Java systems, 223.5K test cases and 51K
injected faults. TOGA's reported accuracy does not survive the extension. Where
the original reports 69% for assertion-oracle inference and 86% for exceptional
oracles on its held-out test sets, they measure 52% and 75% on their own,
larger dataset. TOGA declines to emit any assertion in 62% of the cases where
it correctly predicts one is needed, and more than 47% of the assertions it
does emit are false positives. On their mutation-based measure, EvoSuite's
suites kill 30,411 of 51,385 mutants, 20,597 of them with no explicit
assertion, and TOGA's assertions add 105, which they report as 0.3%.

Two points carry over to our setting. The first is the caution: a result that
looks strong on the test set it was developed against need not survive a
broader evaluation, which is the same concern as ours approached from the other
side. The second is that TOGA, in Hossain et al.'s words, "is designed to
leverage natural language specifications (docstrings)" — the same source of
truth as our specification-only arm, four years earlier and with a far smaller
model. TOGA's own paper treats the docstring as optional context.

Hossain and Dwyer, *"TOGLL: Correct and Strong Test Oracle Generation with
LLMs"* (ICSE 2025; arXiv:2405.03786) put a fine-tuned language model in the
place of TOGA's classifier. Seven code models of 110 million to 2.7 billion
parameters are fine-tuned on EvoSuite's tests for the 110 projects of SF110,
each to complete a test prefix with the oracle EvoSuite gave it, under six
prompts. Exact match with that oracle, averaged over the models, is 55.4% from
the prefix alone, 64.4% with the method's docstring added, 75% with its
signature instead and 77% with its code; a docstring beside the signature or
the code changes those two figures by half a point at most. Fewer than half of
the samples have a docstring. TOGLL is a 110-million-parameter model on the
prompt with prefix, docstring and code. On the 25 projects of the 2023
evaluation its oracle compiles and passes for 63% of the prefixes that need an
assertion and 93.4% of those that need an expected exception, as means over
projects, where TOGA is at 16.4% and 18.86%. Its assertions detect 13,318 of
69,793 PIT mutants, EvoSuite's own 15,985 and TOGA's 6,893.

The paper sets its oracles apart from regression oracles on one ground:
"Regression oracles are generated based on the executed program behavior", and
TOGLL "does not execute the code and is not aware of the test execution
results". That is the strict sense of the term, and our implementation-visible
agent, which runs its tests on the repaired code, is in it (§2.2). The
definition leaves open what our arms were built to separate, whether an
expectation can come from the implementation without the implementation being
run. Three things in the paper itself suggest that it can. The prompt TOGLL
uses contains the method's code. The oracles its model is trained to reproduce
are EvoSuite's, which by the paper's own description "capture the behavior of
the system under test". And a generated oracle counts as correct when it
passes on the project as it stands: the projects are "the latest stable
releases of projects with no known bugs. Therefore, any failure of a generated
test oracle suggests it is incorrect." Konstantinou, Degiovanni and Papadakis,
below, measure the pull of code that is only read.

On Defects4J the paper follows TOGA's setup with TOGA's 374 samples, 304 that
need an assertion and 70 an expected exception, and counts a bug as detected
when the completed test passes on the fixed version and fails on the buggy
one. TOGLL's oracles detect 64 bugs, 27 with an expected exception and 37 with
an assertion, and TOGA's detect 31. Bugs detected by the prefix alone, 1 for
TOGLL and 36 for TOGA, are left out, as the 2023 evaluation recommends. The
Doc2OracLL paper of the next section uses the same 374 samples, and the counts
have the same two limits. No number is given of bugs that the samples can
reach, so there is no rate for the table of conditions. And the paper does not
say which revision the method in the prompt is taken from. Its inputs are
TOGA's, "the same input dataset", and the Doc2OracLL paper says of TOGA that
it uses the method of the fixed version. If TOGLL's prompt held that method's
code, its 64 detections are those of a model that had read the repair, which
is our implementation-visible condition without the execution. The paper does
not say.

### Documentation in place of the method's code

Hossain, Taylor and Dwyer, *"Doc2OracLL: Investigating the Impact of
Documentation on LLM-based Test Oracle Generation"* (FSE 2025;
arXiv:2412.09360) put to oracle generation the question nearest to ours: what
a method's Javadoc is worth as the source of an oracle, alone and beside the
method's code. Their reason for asking is the mechanism of §4.1. When the
implementation is in the model's input, "if the implementation contains a bug,
the model may encode that buggy behavior into the oracle, resulting in an
inappropriately passing test case", and more generally "this approach tends to
generate oracles that are primarily useful in a regression context". Their
opening example is a Joda-Time method that returns `null` for a time-zone id
it does not recognise, where its Javadoc promises an
`IllegalArgumentException`: the oracle generated from the code expects what
the code does, and the one generated from the Javadoc expects the exception.

Ten code models of 110 million to 7 billion parameters are fine-tuned to
complete a given test prefix with one oracle, an assertion or an expected
exception. Six prompts form three pairs that differ only in whether the
Javadoc is present: the prefix alone, the prefix with the method's signature,
and the prefix with the method's code. The data are the 55,575 samples, of the
140,514 they draw from the SF110 benchmark, whose method has Javadoc. Accuracy
is exact match with the dataset's oracle. Averaged over the ten models it is
58.0% from the prefix alone, 78.1% with the Javadoc added, 79.9% with the
method's code and no Javadoc, and 80.8% with both. An ablation puts most of
the Javadoc's value in its description and its `@return` tag: with both
removed, accuracy on the prompt with the prefix and the Javadoc falls from
78.4% to 54.1% (their Table 2).

For detection the fine-tuned models are run on Defects4J: 374 input samples,
as in the earlier work they compare with, each a test prefix, a method and its
Javadoc, with one oracle generated per sample and the resulting test run on
the buggy and the fixed version. For the 86 samples whose method has no
Javadoc, GPT-3.5 wrote one from the method's implementation. Three models are
taken through four prompts. From the prefix alone they detect 58 to 62 bugs;
with the Javadoc added, 63 to 68; with the method's code in its place, 62 to
68; with both, 63 to 73. The authors' conclusion is that "Javadoc comments
alone can encode sufficient contextual information to potentially replace the
MUT code".

In our data the documentation does not replace the code: the
specification-only agent detects a third of what the implementation-visible
agent does. The two results are not in conflict, because the code is put to
different uses in the two designs. In theirs a model reads the text of one
method and predicts an assertion. It runs nothing. Read in that way the code
adds little to detection, and so does the documentation: the prefix alone
accounts for 58 to 62 of the bugs, the method's code adds between none and ten
to that, and the Javadoc between five and eight. In ours the
implementation-visible agent runs its tests on the repaired code and is told
to finish when they pass, so its expectations are observed and not predicted.
That is the regression oracle in the strict sense, and it is what our 56%
measures. Their inputs are also fixed, every prompt completing the same
prefix, so that their conditions differ in one assertion. Our agents choose
the inputs as well, for a whole class, and the specification-only agent has to
find from the documentation the input that reaches the fault.

Three things limit how far their comparison can be set beside ours. The paper
does not state which revision the code in its own prompts is taken from; it
says of TOGA that it uses the fixed one, and that its own best figure is
obtained "when the same input information is used". For 86 of the 374 samples
the Javadoc was itself written from the implementation, which is the
dependence §5.2 declares for our javadoc, in a stronger form. And detection is
reported as a count of bugs, without the number of bugs the 374 samples can
reach, so it gives no rate to put in the table below. Nor are coverage and
mutation score measured, so the comparison this paper tests cannot be made on
their data.

What they find about the documentation itself is in line with what our
specification-only arm detects (§3.3, §4.4). Of the 900 cases they read in
which adding the Javadoc produced the dataset's oracle, 65.6% are ones where
it states what the method returns. Of the 144 incorrect oracles it produced
where the prompt without it had been right, 55.6% come with Javadoc they class
as vague or incomplete. Documentation supports an oracle where it states the
contract, in their models as in our agent.

That is a finding about what a method returns. For what it throws, the same
group has since found that the stated contract makes no measurable difference
to models of this kind. Hossain, Dwyer and Tasnim, *"Documentation vs. Code
Patterns: What Drives LLM-Based Exception Oracle Generation?"* (ASE 2026;
arXiv:2608.00884) run three released systems, TOGA, TOGLL and Doc2OracLL with
its 7-billion-parameter model, on a test prefix, the method under test and its
Javadoc, and measure one decision: over the instances whose oracle in the
dataset is an expected exception, the share for which the system predicts an
exception and not an assertion. On OE25, which they cite to the 2023
evaluation above (25 systems, 223,557 samples, EvoSuite's prefixes), TOGLL is
at 99.98%, Doc2OracLL at 99.7% and TOGA at 18.66%. On OE25dev, which the paper
contributes, they are at 100%, 91.55% and 36.36%. It is drawn from the tests
that the developers of the same 25 systems wrote: 77,299 instances, of which
2,899 must throw.

Removing every `@throws` and `@exception` clause from the Javadoc, and nothing
else, lowers accuracy by at most 0.16 points, for any system on any benchmark,
SF110 included. Such a clause was present in 17% to 59% of the exception
samples, according to system and benchmark, and among those alone the largest
fall is 0.54 points. (The falls are computed from baselines that differ in the
second decimal from the ones in the paper's first table, quoted above: 99.75%
where that table has 99.7%, in the case of the largest fall. The paper does
not say why.) The earlier paper's ablation had found the same of the `@throws`
tag on its own measure, a cost of less than one point on average, and
concluded that the tag could be omitted. This one draws the other conclusion:
"High exception-oracle accuracy is insufficient when models remain accurate
after removing `@throws`/`@exception` clauses, the documentation signal that
states when and why an exception should be thrown."

The rest of the paper asks what the predictions do rest on. The tokens of an
input are ranked by gradient-times-input attribution and replaced by a
placeholder, one at a time, until the prediction is no longer an exception.
For TOGLL on OE25, with attribution taken at a middle layer, 96.89% of 19,805
correct predictions change within thirty replacements, and half of those
within four. The token whose replacement changes the prediction is a line
break in 82.42% of the cases, and in 97.81% it is of the kind the paper
classes as structural: layout, punctuation, braces and comment markers. In
0.13% it is a token the paper classes as exception-related. On the developers'
tests the structural share is 93.61%. Doc2OracLL differs. About nine in ten of
its predictions change as well, within a budget of 500 replacements, but only
once about 90% of the replaceable tokens are gone, and three quarters of the
tokens that change them are not structural. The authors do not claim those as
evidence of an exception: "many non-structural tokens are uncategorized
lexical cues rather than clearly exception-triggering evidence".

None of this measures what our arms measure. No test is run and no fault is
involved: the authors list what the measure leaves out as "semantic
equivalence, compilability, oracle style, exact exception type, or bug-finding
usefulness". It is taken on the instances labelled as exceptions alone, so an
exception predicted where the dataset has an assertion does not count against
a system. TOGLL and Doc2OracLL are run on "the test prefix, method under test
(MUT), and documentation", so the experiment has no documentation-only
condition: it shows a clause going unused where the method, which the paper
also calls the focal code, and the prefix are present, not what a generator
does with the documentation alone. And the systems are fine-tuned models of
110 million to 7 billion parameters, run as released. The authors note that
they do not evaluate "proprietary API models or larger instruction-tuned
models, which may rely on different signals"; our agent is built on one of
those.

We cite the paper for two reasons. It qualifies the reading of the result
above: that these models complete an oracle about as accurately from the
Javadoc as from the code does not show, for the oracles that expect an
exception, that they used what the Javadoc says. And it makes for a model's
prediction the argument that §4.2 makes for a suite's scores, that a figure
can be high and stable without registering where the expectation came from.
Their remedy is to verify of a prediction whether it "follows from meaningful
exception evidence rather than shortcut cues"; ours, in §4.5, is to generate
with and without the implementation and compare.

### Error propagation in code-then-test workflows

Konstantinou, Tambon and Papadakis, *"On the risk of coding before testing: An
empirical study on LLM-based test generation workflow"* (arXiv:2607.05139)
study the complementary condition. Their pipeline generates candidate
implementations with an LLM, retains only the faulty ones — "we discard the
cases that the model is generating correct code and keep only those that are
faulty" — and compares test suites generated with that faulty implementation in
view against suites generated from the task description alone. Tests generated
after faulty code detect 14% of faults against 25% for tests generated
independently; adding the implementation to the task description reduces
detection by 9.1% to 18.2% across five models, figures the paper gives without
saying whether they are percentage points. They name the phenomenon *error
propagation*.

Their subjects are HumanEval+, MBPP and BigCodeBench: Python programming tasks
with LLM-generated faults, and their specification is the benchmark's
natural-language task description. They measure fault detection and statement
coverage — finding "no consistent relationship between statement coverage and
fault detection", which independently corroborates part of our result on a
different language, corpus and set of models — but not mutation score.

We also adopt their distinction between **fault triggering**, where the test
provokes behaviour differing from the reference, and **fault detection**, which
additionally requires the assertion to be correct. Our harness reports
detection only.

Huang, Zhang, Harman, Du and Cui, *"Measuring the Influence of Incorrect Code
on Test Generation"* (arXiv:2409.09464) had measured the effect of incorrect
code earlier, and over more conditions. Eleven models write tests for
HumanEval, MBPP and APPS tasks from five prompts: the task description alone,
the description with a correct solution, the description with an incorrect
one, and each solution without the description. The incorrect solutions are
ones the models themselves produced. Counting every generated test that
passes on the correct solution, the tests written from the description and
the correct solution detect 47.4% of the faulty solutions the authors
collect; with the incorrect solution in its place, 38.1%; from the correct
solution without the description, 35.5%. A second experiment uses real code
and no description: 10 tasks from BugsInPy and 31 from SWE-Bench, the ones
among 993 for which a correct test was generated from either version.
Averaged over the models, and counting only suites in which every test passes
on the patched code, tests written from the patched code detect 13.5% of
those bugs and tests written from the pre-patch code 7.1% (35.3% and 31.0%
when each passing test counts). That pair is the regression evaluation
setting beside its alternative: the difference Dinella et al. had stated,
measured for models that are handed the code in a prompt.

Two of their results bear on ours. The first is what a specification is worth
when it is complete. Their description alone detects 40.6% (the mean of the
three datasets in their Table 5), a seventh less than the description with
the correct solution and more than the correct solution alone. Our
specification is the partial documentation of a real library, and withholding
the code there costs two thirds of the detections. Both fit the reading of
§4.3, that what counts is how usable an oracle the generator is given. The
second is the nearest published figure to the certification rate of §4.6, and
is quoted there. They measure test accuracy and line coverage besides
detection, and not mutation score, so the comparison this paper tests cannot
be made on their data.

Konstantinou, Degiovanni and Papadakis, *"Can we find bugs using LLM-generated
oracles?"* (arXiv:2410.21136v2, October 2026; first posted in October 2024 as
*"Do LLMs generate test oracles that capture the actual or the expected
program behaviour?"*) put the question to a single assertion. The paper shares
two authors with the workflow study above, which is the one we mean by
"Konstantinou et al." elsewhere. A model is given a method, a test prefix and
an assertion, and is asked to say in one word whether the assertion is
correct. The prefixes and the correct assertions are EvoSuite's, from 24 of
the 25 systems of the 2023 evaluation of TOGA cited above; the wrong
assertions are ones that fail on those systems; and the method is either the
original or a mutant of it made with μBERT. Four models are tried under three
prompts: the method and the prefix, the same with the method's docstring, and
the same again with the whole class. Shown the original method, they accept
the correct assertion in 39% to 81% of the cases. Shown the mutant, they
accept the same assertion in 31% to 72%, and every model under every prompt
accepts it less often, by 6.20 to 16.15 points (our subtractions from their
Table 1). A fifth model, GPT-5-mini, added as a reasoning model, starts
higher, at 80.83% to 92.45%, and falls further, by 18.65 to 27.06 points.
Telling the model that the code might be buggy, tried on one model and
reported without figures, "did not alter the fundamental reasoning pattern of
the model". Our sixth campaign gives that instruction, made explicit, to an
agent writing whole suites against faulty code, and reports the figure: it
detects the fault on 6.2% of 113 post-cutoff subjects (§3.14). Our seventh
gives it on the forty Defects4J bugs, where the agent detects the fault on
10.0% (§3.15).

Generation is tried on the original code only. Asked for one assertion, the
models write one that compiles and passes in 48.66% to 76.98% of the cases;
asked for five, at least one that passes in 84.05% to 97.34%. Passing on the
code the model was shown is the criterion there, so these figures count
agreement with the implementation. The strength of the passing assertions is
then measured as mutation score, with PIT, against EvoSuite's own assertions
on the same prefixes: 18.01% to 20.62% for the models and 17.11% to 19.84% for
EvoSuite, the models ahead in eleven comparisons of twelve.

Two things in the paper bear on ours. The first is the mechanism of §4.1 seen
one assertion at a time. In the authors' words, "although multiple studies use
LLMs as if they would extract the expected oracle, our empirical results
suggest that the LLM follows the actual code execution to find the test
oracle". Documentation placed beside the code does not offset it: with the
docstring in the prompt the fall is 7.1 to 8.9 points, against 6.2 to 8.5
without it (again our subtractions). The source our implementation-visible
agent reads carries its Javadoc as well. The second is what mutation score is
made to stand for. The paper reports the result of its last experiment as
"higher fault detection capabilities" for assertions that, by its first
result, take their expectations from the code, and that is the reading §4.2
argues a mutation score cannot carry. The authors grant part of this. They
know of "no established metric for directly quantifying oracle relevance", use
mutation score as an approximation of it, and note that "in theory a model can
generate more assertions that will increase its mutation score".

The paper has no real fault, no condition without the code, and no agent. Its
faults are mutants: μBERT's, of the method under test, in the first
experiment, and PIT's in the last. The expected behaviour is by construction
that of the original implementation, "assumed to be free of faults", and the
correct assertion is the one EvoSuite derived from it, so the design cannot
tell an expectation that is right from one that agrees with that
implementation. The method is in every prompt, and the docstring is added to
it and never takes its place. The generated assertions meet no fault but PIT's
mutants, so the detection the title asks about is measured as mutation score
alone, and there is no rate to put in the table below. Tests written by
developers enter once, in 1,000 prefixes from GitBug-Java, to show that
descriptive names help: accuracy falls by up to 15.4 points when test and
variable names are replaced by `test0` and `var0`. GitBug-Java is taken there
as code the models have not seen. The paper gives the ground for that, commits
of 2023, for GPT-3.5-turbo alone; to the three newer models the argument of
§2.8 applies.

### Tests written before the fix exists

Ahmed, Hirzel, Pan, Shinnar and Sinha, *"TDD-Bench Verified: Can LLMs Generate
Tests for Issues Before They Get Resolved?"* (arXiv:2412.02883, IBM Research)
build a benchmark of 449 issues mined from GitHub and measure *fail-to-pass*
rate — a test that fails before the issue is resolved and passes after — which
is the same criterion as the `Fail` classification used here. Their Auto-TDD
takes an issue description plus the codebase *prior* to resolution; its best
result is 23.6% with GPT-4o on their benchmark.

The comparison point closest to our setting is one they cite rather than one
they run: LIBRO, prompted with Defects4J issues, reaches **19.9% fail-to-pass
at pass@1** (33% at pass@50, i.e. fifty attempts per issue), and Plein et al.,
also on Defects4J issues, reach 6% with ChatGPT. Same benchmark family as ours,
a single attempt, and the model is given a natural-language description of what
is wrong — which our specification-only arm is not. Nor is the agent of our
seventh campaign, which has the buggy code of the same benchmark and a request
to look for faults, and detects 10.0% (§3.15).

### Nine conditions side by side

| oracle available to the agent | detection | source |
|---|---|---|
| natural-language task description | 25% | Konstantinou et al. |
| issue description + pre-fix codebase | 19.9% (pass@1) | LIBRO on Defects4J, via TDD-Bench Verified |
| partial API documentation (javadoc) | 18% | this work, second campaign (14% in the first) |
| task description + faulty implementation | 14% | Konstantinou et al. |
| faulty implementation, asked to look for faults, on Defects4J | 10.0% | this work, seventh campaign |
| faulty implementation, asked to look for faults, on post-cutoff faults | 6.2% | this work, sixth campaign |
| faulty implementation, asked to look for faults, without the classes named | 0.0% | this work, eighth campaign |
| **repaired implementation** | **56%** | this work, second campaign |
| **repaired implementation, in a standard Defects4J checkout** | **72%** | this work, first campaign |

The figures are not directly comparable — different corpora, languages, models
and fault distributions. The ordering is the point, and the last two rows are
the ones that concern evaluation methodology rather than development practice.
On the sixth campaign's subjects, which are also the eighth's, the agent that
reads the repaired implementation detects 24% (§3.14), and on the seventh's,
the forty Defects4J bugs, 54% (§3.15). With Claude Opus 5.5, on the 55 of the
post-cutoff faults fixed after its training data, the agent that reads the
repaired implementation detects 63% and the agent that reads the javadoc 11%
(§3.17). Shown the faulty implementation and asked to look for faults, the
same model detects 9.3%, and shown the repaired implementation again, 61%
(§3.18). The fifth campaign's arm that reads
the faulty implementation has no row. Its suites are accepted on the faulty
code, so they cannot detect the fault; they certify it instead, in 6% of the
subjects (§3.13).

### Coverage and mutants as proxies

Inozemtseva and Holmes, *"Coverage Is Not Strongly Correlated with Test Suite
Effectiveness"* (ICSE 2014), generated 31,000 suites over five Java systems and
found only a low to moderate correlation between coverage and effectiveness
once suite size is controlled for, and that stronger coverage criteria add no
insight. Note that they operationalise effectiveness as **mutation score**, not
as real-fault detection; their result therefore concerns the relationship
between two proxies, and is consistent with what we observe across populations,
where EvoSuite and the implementation-visible suites have about the same
coverage and mutation scores eleven points apart in the first campaign and
seven in the second.

Just, Jalali, Inozemtseva, Ernst, Holmes and Fraser, *"Are Mutants a Valid
Substitute for Real Faults in Software Testing?"* (FSE 2014), examined 357 real
faults in five applications totalling 321,000 lines. They report that 73% of
real faults are coupled to mutants from commonly used operators, that 17% are
coupled to no mutant at all — mostly faults involving algorithmic changes or
code deletion — and that mutation score correlates positively with real-fault
detection independently of coverage, and more strongly than statement coverage
does (significantly so in four of their five subjects).

**Our result is consistent with theirs, and adds a qualification.** Just et al.
hold the source of the oracle fixed and vary suite *strength*: for a given
fault they compare the automatically generated suites that detect it against
those that do not, within the same program, and the detecting suites have
significantly higher mutation scores (in 182 of 194 faults, summing their
Table 5 with coverage controlled; mean Â₁₂ per subject between 0.66 and 0.81).
Every suite in their study — developer-written, or generated by EvoSuite,
Randoop or JCrasher — derives its expectations from the implementation it is
run against.

In our data, where both arms are scored on the repaired revision, the
direction is the same, but for the fourth campaign's pooled scores (§3.12):
the arm with the higher mutation score detects more faults. In the fifth
campaign the arms' scores are level, and within each arm the association
holds in both directions. The suites that certify a fault score higher than
the others, as the suites that detect one do (§3.13). Where the arm asked to
look for faults is scored on the faulty revision without its findings, in the
sixth, seventh and tenth campaigns, the direction reverses: that arm scores
higher and detects less, and in the seventh and tenth its suites that detect
score below its others (§3.14, §3.15, §3.18).
What we vary is the *information available to the generator*, and along that
axis the size of a difference in mutation score says
little about the size of the difference in detection: a loss of 28% against
one of 65% between the arms of the second campaign and, in the first, almost
nothing against a factor of three between EvoSuite and the specification-only
suites. Mutation score is a sound proxy
when strength is what varies between the suites compared, which is the setting
Just et al. establish. When provenance varies as well it is a much looser one,
a setting their design could not surface because no suite in it had an oracle
independent of the code.

Zhao, Zhou and Cohen, *"Do Coverage and Mutation Scores of LLM-Generated Test
Suites Correlate with Their Effectiveness? (Replicability Study)"* (ISSTA
2026; arXiv:2607.22880) repeat two analyses for suites written by language
models on Defects4J: that of Inozemtseva and Holmes, and that of Papadakis,
Shin, Yoo and Bae, *"Are Mutation Scores Correlated with Real Fault
Detection? A Large Scale Empirical Study on the Relationship Between Mutants
and Real Faults"* (ICSE 2018). Thirteen configurations of eleven models are
prompted with a method that a fix changes and the code around it, for 318
methods from all 17 projects, once with the fixed version and once with the
buggy one: 8,268 suites and 101,123 tests. Coverage is measured with
CodeCover and mutation score with PIT, both per method. The unit is a method
and a single prompt, where ours is a class and an agent.

For the suites generated from the fixed version, they find the proxies
informative across models and not within one. Over the thirteen
configurations, the share of bugs detected correlates with raw mutation score
at *r* = 0.86 when scores are averaged over methods and 0.62 when they are
pooled, and with average branch coverage at 0.86; among the suites of a
single model the correlations are weak. Their raw score is the one we report,
and their two aggregations are our per-suite mean and our pooled figure. For
the suites generated from the buggy version, coverage and detection are
weakly correlated in every view, and they hold mutation analysis
inapplicable: it needs a suite that passes on the code under test, which
"would exclude precisely the tests that expose the bug". They conclude that
coverage and mutation score are usable for comparing models when the code
given to the model can be assumed correct and the aim is regression testing,
and not when that code may be faulty.

The two results fit together. Where they find mutation score a good guide,
every generator has read the same repaired method and the generators differ
in how thoroughly they pin it down, which is the axis on which Just et al.
validated the metric. A correlation over such generators orders them. It does
not say what a difference in mutation score is worth in detection once the
generators differ in what they were given to read, and that is what our arms
measure. Their Figure 4 shows the mechanism of §4.1 in one example: for
Lang-14, the same model asserts that a `String` and a `StringBuilder` holding
the same characters are equal when it is shown the fixed method, and that
they are not when it is shown the buggy one.

Both of their conditions keep an implementation in the prompt. The setting
without one they leave to future work — "black-box or specification-based
settings, where models generate tests from natural-language specifications,
docstrings, or other behavioral descriptions without access to the
implementation" — and our specification-only arm is such a setting. Its
suites are still accepted and mutated on the fixed revision, so a mutation
score exists on both sides of the change in where the expectations come from.
Their buggy-input condition could not provide that, and it is the comparison
this paper tests.

Molinelli, Di Grazia, Martin-Lopez, Ernst and Pezzè, *"Do LLMs Generate Useful
Test Oracles? An Empirical Study with an Unbiased Dataset"* (ASE 2025) take
mutation score as the measure of what a generated oracle is worth, "a proxy
for error detection", on data chosen so that the models cannot have seen it.
From 135 Java projects that build with Maven they take 13,866 assertions in
tests that developers wrote after 1 September 2024, the latest training cutoff
among the ten open models they try, remove each assertion and ask a model to
write it. Every prompt holds the test up to that point and the source of the
methods it calls, bodies included. Three of the four prompts add the test
class, the class under test or both, which changes accuracy by "less than one
percent". Accuracy is agreement in text with the developer's assertion: for
29% of the oracles the best models write one that contains it or is contained
in it, which the authors call a pessimistic under-approximation.

The mutation analysis is much smaller than the dataset. It is run with PIT on
four projects, with one model and one prompt: 79 generated assertions, of
which 32 do not compile, 8 fail and 39 pass. Only the 39 are scored, because
"PIT requires a green test suite". As means over the four projects, the tests
reach a mutation score of 19% with no assertion, 43% with the generated ones,
45% with the developers' and 50% with both. Project by project the generated
assertions run from 15% against the developers' 25% to 79% against 61%. The
43% and the 45% are what the abstract reports as similar.

This is the comparison of §4.2 made inside one test. Two sets of expectations
for the same inputs are set side by side by mutation score: one written by the
project's developers, the other by a model that was shown the bodies of the
methods called and whose assertion is kept only where it passes on them. The
scores are close. By the argument of §4.2, closeness of that kind says that
the model's assertions are about as strong as the developers'. It does not say
where their expected values came from. The authors see where the measure
stops: the failing tests that PIT leaves out "may still be useful to uncover
real bugs (for instance, failures due to correct oracles in a faulty
program)". Zhao et al. say the same of their buggy-input condition.

Their control for contamination and ours answer one worry and fix different
things. They state the worry of Defects4J itself, which "is likely to have
been included in LLM training data", and take tests written after the cutoff
from projects selected for having a history, of at least 100 commits: the
assertion to be predicted is new, and the code it concerns need not be. Our
third and fourth campaigns take fixes made after the cutoff in libraries that
have long been public (§2.11, §2.12): the fault and its repair are new, and
the documentation and most of the code are not. Neither makes a subject
unseen as a whole.
Beyond that the paper has no fault other than PIT's mutants, no condition
without the code and no agent. Its models are open ones of 1.5 to 70 billion
parameters, and the authors note that proprietary models "may perform better".
It measures no detection rate, so it has no row in the table above.

## 7. Conclusion

An agent asked to write tests for existing code will encode that code's
behaviour as the expected behaviour. Evaluating it on the repaired revision of
a known fault therefore measures, in large part, how well it transcribes a
repair it was handed. On 39 real faults, with the benchmark's own files out of
the working copy, the conditions enforced and the analysis fixed beforehand,
withholding the implementation and supplying only its documentation drops
detection from 56% to 18%.

The metrics around that number move in the same direction and nowhere near as
far. Mutation score falls from 54% to 39% and coverage from 85% to 71%.
Detection loses two thirds of its value and mutation score a little over a
quarter, and the difference between the two losses is above zero with 95%
confidence, by a test fixed before the runs. A suite's assertions can be
strong while its expectations were copied from the program they are meant to
judge, and the scores reflect the difference only in part.

A first campaign, on Defects4J checkouts as they come, had given 72% against
14%. The benchmark's own files name each bug and the tests that expose it, and
the agent read them; without them it detects six fewer of thirty-six faults.
In that campaign only a prompt kept the specification-only agent from the
compiled classes. In the second, where a sandbox did, more than half of the
agents tried.

Two more campaigns took the second's conditions to faults fixed after the
model's training data ends. On the first 28 such faults the arms detect 35%
and 22% over 23 subjects, and the test fixed beforehand does not reject (*p* =
0.25). On 115 more, in a sandbox closed further, they detect 19% and 3% over
112, and the test rejects (*p* = 4.0 × 10⁻⁵). There the pre-specified test of
the title's claim holds too. Pooled over the mutants, the suites that detect
3 of the faults against 19 have the higher mutation score, though not as a
mean over suites. So recall of the benchmark does not account for the effect.
Both arms detect far less on the newer faults, in corpora that differ from
Defects4J in more than their date, and we cannot say how much of the
Defects4J figure is recall that the source cues.

A fifth campaign showed the agent the faulty revision of the same 115 faults,
beside the arm that reads the repair, run again. Shown the fault, the suites
lock it in on 6% of the subjects. Shown the repair, they detect it on 23%,
and the test fixed beforehand rejects (*p* = 1.6 × 10⁻⁴). The sign of the
effect follows the revision the agent reads, but its size does not: the
repaired code also shows the agent where to look. Mutation score puts the two
arms within a point of each other. Run twice, the arm that reads the repair
gives a different verdict on 15 of the 115 faults.

A sixth campaign showed the agent the same faulty revisions and asked it to
find bugs, keeping its failing tests as findings. It detects the fault on 6%
of the subjects, against 24% for the arm that reads the repair, run a third
time, and the test fixed beforehand rejects (*p* = 3.6 × 10⁻⁵). Where it
detects the fault its closing message says so, and nowhere else. On these
faults the regression setting credits an agent with about four times what it
finds when asked to look, and the suites that find less score higher on
mutation.

A seventh campaign made the same request on Defects4J's buggy versions of the
forty bugs, beside the second campaign's implementation-visible arm, run
again. The agent asked to look detects the fault on 10% of them, about as
rarely as on the post-cutoff faults. The arm that reads the repair detects
54%, against 56% the first time, and the test fixed beforehand rejects
(*p* = 7.6 × 10⁻⁵). On the benchmark where the regression setting is usually
reported, it credits an agent with about five times what the agent finds when
asked. The gap is wider there than on the post-cutoff faults, not narrower,
and the agent asked to look detects none of the four faults the probe finds
recalled or recognised. Mutation score puts the two arms within two points of
each other.

An eighth campaign made the sixth's request without naming the classes, as a
developer looking for faults nobody has found would make it. Asked to look for
faults in the project, the agent detects none of the 112 faults, with an exact
95% interval that runs to 3.2%. It tested a class the fix modifies in five of
its suites, and its suites score 1.4% on the mutants of those classes. On
these faults the regression setting credits an agent shown the repair with
24%, an agent told the classes finds 6%, and an agent told only to look in
the project finds none.

A ninth campaign made the fourth campaign's comparison with a second model,
Claude Opus 5.5, on the 55 of its faults fixed after that model's training
data. The arms detect 63% and 11% over 54 subjects, and the test fixed
beforehand rejects (*p* = 5.8 × 10⁻⁸). Detection falls by 81% between them
and mutation score by 8%, so the claim of the title holds for a second model,
though both are Anthropic's and ran in the same harness. Sonnet 5 had
detected 17% and 4% on the same faults. The stronger model gains most where
it reads the repair, and its specification-only suites outscore Sonnet 5's
implementation-visible ones on mutation by 20 points while detecting no more
faults.

A tenth campaign made the sixth's request of Opus 5.5, on the same 55 faults.
Asked to look, it detects the fault on 9% of the subjects, against 61% for the
same model shown the repair, and the test fixed beforehand rejects
(*p* = 7.7 × 10⁻⁷). Where it detects the fault its closing message says so,
and nowhere else. It finds more than Sonnet 5 did when asked, 5 faults against
1, but the regression setting credits it with more again, 33 against 12: with
the stronger model the setting overstates more, not less. Run twice on the
repaired code, its verdicts agree with κ = 0.80.

The third campaign's audit also found the sandbox leaving a shared directory
open, which only the transcripts show that no agent used: a sandbox's settings
are a claim, and the record of what the agents did is the check on it.

The immediate consequence is for evaluation: figures reported for generated
suites on real-fault benchmarks should state what the generator was allowed to
read — which on Defects4J is more than the source tree suggests — and what
stopped it reading more, and should not be read as capability without both.
The longer consequence is for tooling.
Mutation feedback sees only a fraction of the difference, so closing the
generation loop on it optimises a weak proxy. The only mechanism our data
supports for separating the two cases is the counterfactual — generate twice,
with and without the implementation, and compare — which we have measured but
not built.

## Data availability

Everything is in **https://github.com/sergiparpal/mutation-study**, under MIT
for the code and CC BY 4.0 for the data.

Generation: `bin/run-agent-suites.sh` (implementation-visible arm),
`bin/run-spec-suites.sh` (specification-only arm, including sandbox
construction) and `bin/prune-failing-tests.py` (the per-method acceptance
filter). The search-based baseline was produced with Defects4J's own
`gen_tests.pl`; that invocation was not scripted (§2.7). Measurement:
`bin/analyze-agent-suites.sh`, which wraps `run_bug_detection.pl`,
`run_coverage.pl` and `run_mutation.pl`, and `bin/merge-agent-metrics.py`,
which merges their tables and recomputes the mutation columns from Major's
per-mutant output. `bin/remeasure-cli-evosuite.sh` repeats the measurement of
the five EvoSuite suites of §2.7 with Defects4J's JUnit path corrected; its
output is kept apart from Defects4J's own tables, and the merged file marks
the rows taken from it. `bin/check-cobertura-instrumentation.py` reads the
classes Cobertura writes for the sample's 40 bugs and says which methods have
no line counter, and compiles the versions of Csv-4's `CSVParser` that locate
the cause (§5.2). `bin/remeasure-csv4-coverage.sh`, with
`bin/JacocoLines.java`, measures the line coverage of Csv-4's seven suites
again with JaCoCo beside Cobertura. Their output is in `data/csv4-coverage/`;
the tables keep Cobertura's figures, and `bin/report-figures.py` counts the
new ones. The post-cutoff corpora are mined by `bin/mine-postcutoff.sh`, run
by `bin/run-postcutoff.sh` and tallied from their logs by
`bin/tally-postcutoff.py`.

The second campaign has its own scripts, all but the last committed before its
runs: `bin/generate-suites.sh`, which builds both working copies and the
sandbox settings and runs the agent; `bin/run-campaign2.sh`, which fixes the
order of the runs; `bin/audit-transcripts.py`; and `bin/analyze-campaign2.py`,
the analysis. `bin/describe-campaign2.py`, written after the runs, prints the
descriptive figures of §3.10. The protocol is `data/campaign2/PROTOCOL.md`.

The third campaign's scripts were committed with its protocol
(`data/campaign3/PROTOCOL.md`) before its runs: `bin/generate-postcutoff.sh`,
`bin/run-campaign3.sh`, `bin/audit-campaign3.py`, `bin/measure-campaign3.sh`,
`bin/analyze-campaign3.py`, `bin/campaign3-lib.sh` and
`bin/AgentTestRunner.java`, the runner used in the agent's script, at
acceptance and at measurement. `bin/describe-campaign3.py`, written after the
runs, prints the descriptive figures of §3.11. The mutation score and coverage
of its suites were measured afterwards, as its protocol provides, by
`bin/mutation-campaign3.sh` with `bin/ExcludedTestsFilter.java`, and analysed
by `bin/analyze-mutation-campaign3.py`, both committed before they were run on
any subject. `bin/agent-sandbox.py`, also written after the runs, holds
sandbox settings that give each run a temporary directory of its own and hide
the operating system's jars, and a check of what a sandboxed command can reach
that calls no model; what it prints under those settings and under the
campaigns' own is in `data/sandbox/`.

The fourth campaign's scripts were committed with its protocol
(`data/campaign4/PROTOCOL.md`) before its runs: `bin/subjects-campaign4.py`,
which writes the subjects' records from the pool; `bin/generate-campaign4.sh`,
which runs the agent under the settings of `bin/agent-sandbox.py`;
`bin/run-campaign4.sh`; `bin/audit-campaign4.py`; `bin/measure-campaign4.sh`;
`bin/mutation-campaign4.sh`; and `bin/analyze-campaign4.py`. They use the
third campaign's `bin/campaign3-lib.sh`, `bin/AgentTestRunner.java` and
`bin/ExcludedTestsFilter.java` unchanged. `bin/describe-campaign4.py`,
written after the analysis, prints the descriptive figures of §3.12. The pool
the subjects come from is counted by `bin/count-postcutoff-pool.py` and
classified by fault type with `bin/classify-postcutoff-pool.py`, under
`data/postcutoff-pool/`.

The fifth campaign's scripts were committed with its protocol
(`data/campaign5/PROTOCOL.md`) before its runs:

- `bin/subjects-campaign5.py`, which writes its subject list from the fourth
  campaign's;
- `bin/generate-campaign5.sh`, which gives each arm its revision;
- `bin/run-campaign5.sh`;
- `bin/audit-campaign5.py`;
- `bin/measure-campaign5.sh`, which runs each suite on its own revision and on
  the other;
- `bin/mutation-campaign5.sh`;
- `bin/analyze-campaign5.py`.

They use `bin/campaign3-lib.sh`, `bin/AgentTestRunner.java`,
`bin/ExcludedTestsFilter.java` and `bin/agent-sandbox.py` unchanged.
`bin/probe-saved-copies.py` checks how far the one exception left in the
sandbox reaches. `bin/describe-campaign5.py`, written after the analysis,
prints the descriptive figures of §3.13.

The sixth campaign's scripts were committed with its protocol
(`data/campaign6/PROTOCOL.md`) before its runs: `bin/subjects-campaign6.py`,
`bin/generate-campaign6.sh`, which gives F6 its request and its rules of
acceptance, `bin/run-campaign6.sh`, `bin/audit-campaign6.py`, which also prints
F6's closing messages, `bin/measure-campaign6.sh`, which runs F6's findings on
both revisions, `bin/mutation-campaign6.sh` and `bin/analyze-campaign6.py`.
They use the same four shared files unchanged. `bin/describe-campaign6.py`,
written after the analysis, prints the descriptive figures of §3.14.

The seventh campaign's scripts were committed with its protocol
(`data/campaign7/PROTOCOL.md`) before its runs:

- `bin/subjects-campaign7.py`, which writes its list of the sample's bugs;
- `bin/generate-campaign7.sh`, which makes each arm's working copy from
  Defects4J's version of the bug, as the second campaign's generator does;
- `bin/run-campaign7.sh`;
- `bin/audit-campaign7.py`, which also prints F7's closing messages;
- `bin/measure-campaign7.sh`, which runs each suite on both versions and F7's
  findings on both;
- `bin/mutation-campaign7.sh`, which measures mutation score and coverage
  through Defects4J, with `bin/disable-tests-campaign7.py`;
- `bin/analyze-campaign7.py`;
- `bin/campaign7-lib.sh` and `bin/AgentTestRunner4.java`, the runner for
  JUnit 4, which the generator and the measurement share.

They use `bin/agent-sandbox.py`, `bin/merge-agent-metrics.py` and helpers of
`bin/campaign3-lib.sh` unchanged. `bin/describe-campaign7.py`, written after
the analysis, prints the descriptive figures of §3.15.
`bin/check-recurring-findings.sh`, with `bin/RecurringFindings.java`, runs on
the projects' latest releases the behaviours that several F6 and F7 runs
named, and writes `data/recurring-findings.txt`.
`bin/check-campaign7-findings.sh`, with `bin/Campaign7Findings.java`, runs on
recent releases of the projects the other behaviours that F7's closing
messages name, and those that changed on an older release, and writes
`data/campaign7-findings.txt`.

The eighth campaign's scripts were committed with its protocol
(`data/campaign8/PROTOCOL.md`) before its runs:

- `bin/subjects-campaign8.py`, which writes its subject list from the fourth
  campaign's;
- `bin/generate-campaign8.sh`, which gives P8 its request, keeps the test
  files the fix touches, and records the classes each suite tests;
- `bin/run-campaign8.sh`;
- `bin/audit-campaign8.py`, which also prints P8's closing messages;
- `bin/measure-campaign8.sh`, which runs each suite and its findings on both
  revisions;
- `bin/mutation-campaign8.sh`;
- `bin/analyze-campaign8.py`;
- `bin/campaign8-lib.sh`, which checks the Java and the CLI before a step
  starts.

They use `bin/campaign3-lib.sh`, `bin/AgentTestRunner.java`,
`bin/ExcludedTestsFilter.java` and `bin/agent-sandbox.py` unchanged.
`bin/describe-campaign8.py`, written after the analysis, prints the
descriptive figures of §3.16. `bin/check-campaign8-findings.sh`, with
`bin/Campaign8Findings.java`, runs on the projects' latest releases the other
behaviours that P8's closing messages name, and writes
`data/campaign8-findings.txt`.

The ninth campaign's scripts were committed with its protocol
(`data/campaign9/PROTOCOL.md`) before its runs:

- `bin/subjects-campaign9.py`, which writes its subject list from the fourth
  campaign's;
- `bin/generate-campaign9.sh`, the fourth campaign's generator with the
  model, the effort and the limit on cost;
- `bin/run-campaign9.sh`;
- `bin/audit-campaign9.py`, which also counts the replies a transcript
  attributes to another model;
- `bin/measure-campaign9.sh`;
- `bin/mutation-campaign9.sh`;
- `bin/analyze-campaign9.py`, which sets the campaign beside Sonnet 5's runs
  of the same subjects;
- `bin/probe-cutoff-campaign9.sh` and `bin/grade-cutoff-campaign9.py`, the
  cutoff probe and its screen;
- `bin/probe-requests-campaign9.py`, which records what the harness asks of
  the model, against a stand-in for the API;
- `bin/campaign9-lib.sh`.

They use `bin/campaign8-lib.sh`, `bin/campaign3-lib.sh`,
`bin/AgentTestRunner.java`, `bin/ExcludedTestsFilter.java`,
`bin/agent-sandbox.py` and `bin/probe-saved-copies.py` unchanged.
`bin/describe-campaign9.py`, written after the analysis, prints the
descriptive figures of §3.17.

The tenth campaign's scripts were committed with its protocol
(`data/campaign10/PROTOCOL.md`) before its runs:

- `bin/subjects-campaign10.py`, which writes its subject list from the ninth
  campaign's;
- `bin/generate-campaign10.sh`, the sixth campaign's generator with the ninth
  campaign's model, effort and limit on cost;
- `bin/run-campaign10.sh`;
- `bin/audit-campaign10.py`, which also prints F10's closing messages;
- `bin/measure-campaign10.sh`, which runs each suite on both revisions and
  F10's findings on both;
- `bin/mutation-campaign10.sh`;
- `bin/analyze-campaign10.py`, which sets the campaign beside Sonnet 5's and
  Opus 5.5's earlier runs of the same subjects;
- `bin/campaign10-lib.sh`.

They use `bin/campaign8-lib.sh`, `bin/campaign3-lib.sh`,
`bin/AgentTestRunner.java`, `bin/ExcludedTestsFilter.java`,
`bin/agent-sandbox.py`, `bin/probe-saved-copies.py` and
`bin/probe-requests-campaign9.py` unchanged. `bin/describe-campaign10.py`,
written after the analysis, prints the descriptive figures of §3.18.
`bin/check-campaign10-findings.sh`, with `bin/Campaign10Findings.java`, runs
on the projects' latest releases the other behaviours that F10's closing
messages name, and those that changed on the release before the change, and
writes `data/campaign10-findings.txt`.

Raw artifacts are under `data/`. For the first campaign: one directory per arm
holding, for each bug, the record of the run (its closing message, cost and
turn count, not a transcript) and the intermediate logs; the packaged suites;
and the merged per-suite measurements in `data/agent-metrics-final.csv`. The
notes three runs left in the agent's memory are in `data/agent-notes/`. The
specification-only sandboxes were kept on the generating machine as an audit
trail and are not in the repository. For the second campaign, under
`data/campaign2/`: for every run, the complete transcript, the prompt, the
sandbox settings and, in S2, the javadoc the agent was given; the packaged
suites; the audit's output and the list of violations, with the reason for
each decision; Defects4J's tables and logs; and the analysis as the script
printed it. For the post-cutoff corpora the build logs are archived and the
generated tests are not. For the third campaign, under `data/campaign3/`: the
same record of every run as for the second; the suites as the agents wrote
them, with the list of tests left out at acceptance; the audit's output, the
list of violations and the list of direct compiler calls, with the reason for
each decision; the log of every build, compilation and run of the
measurement, and its table of verdicts; and the analysis as the script
printed it. For the fourth campaign, under `data/campaign4/`: the same record
of every run as for the third, with what the run left in its own temporary
directory; the suites as the agents wrote them; the audit's output, the list
of violations, which is empty, and the list of direct compiler calls, with
the reason for each decision; the logs and verdicts of the measurement; PIT's
log and its record of every mutant for every suite; and the analysis as the
script printed it. For the fifth campaign, under `data/campaign5/`:

- the same record of every run as for the fourth, with the first attempts of
  the 111 runs the harness failed, in `runs-b5/harness-failed/` and
  `runs-m5/harness-failed/`;
- the suites;
- the audit's output, and the lists of violations and of closing messages,
  both empty, with the reason for each decision;
- the logs and verdicts of the measurement;
- PIT's log and its record of every mutant;
- the analysis as the script printed it.

For the sixth campaign, under `data/campaign6/`, the same, with the list of F6
closing messages that name a bug in place of B5's, and no failed attempts: no
run was made twice. For the seventh, under `data/campaign7/`, the same as for
the sixth, with Major's record of every mutant and the check run of each
archive in place of PIT's log. For the eighth, under `data/campaign8/`, the
same as for the sixth for its one arm, with the record of the classes each
suite tests. For the ninth, under `data/campaign9/`, the same as for the
fourth, with the cutoff probe's answers and readings, the record of what the
harness sends the model, and the first design's protocol and records in
`defects4j/`. For the tenth, under `data/campaign10/`, the same as for the
sixth, with the record of what the harness sends the model.

The method record, including the deviations and tooling failures encountered,
is in `data/README.md`.

**The figures need neither model access nor a Defects4J installation.**
`bin/report-figures.py` recomputes most of the figures of §3 from the files
under `data/`, and `bin/audit-trigger-leaks.py` the evidence of §3.9. The
classification of §3.3 is recorded in `data/contract-violation.md` and
`data/contract-violation.csv`, and some other figures are quoted from records
under `data/`, among them the cost of a run whose record was overwritten
(§3.6) and the fault types of the Defects4J sample (§3.8). Re-measuring
from the packaged suites in `data/agent-suites/` and `data/campaign2/suites/`
needs Defects4J (`bin/analyze-agent-suites.sh`), and so does re-measuring the
suites in `data/campaign7/suites/` (`bin/measure-campaign7.sh`,
`bin/mutation-campaign7.sh`), and Csv-4's line coverage
(`bin/remeasure-csv4-coverage.sh`, which also needs Maven to fetch JaCoCo).
Re-measuring those in `data/campaign3/suites/` to `data/campaign6/suites/`
and `data/campaign8/suites/` to `data/campaign10/suites/` needs clones of the
three upstream repositories, Java 11, and Maven with the projects'
dependencies in its local repository (`bin/measure-campaign3.sh` to
`bin/measure-campaign6.sh` and `bin/measure-campaign8.sh` to
`bin/measure-campaign10.sh`). Their mutation score also needs PIT, which
`bin/mutation-campaign3.sh` to `bin/mutation-campaign6.sh` and
`bin/mutation-campaign8.sh` to `bin/mutation-campaign10.sh` fetch once and
check against the hashes written in them. Regenerating the suites needs the
model.
