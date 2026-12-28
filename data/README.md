# Study data

## Source

Defects4J v3.0.1, Java 11, `TZ=America/Los_Angeles`.

## Sample (`sample.txt`)

40 bugs across 4 projects, drawn with deterministic random selection:

```bash
defects4j bids -p Lang | shuf -n 12 --random-source=<(yes) | sed 's/^/Lang,/'
for p in Csv Gson Cli; do
  n=$([ $p = Cli ] && echo 8 || echo 10)
  defects4j bids -p $p | shuf -n $n --random-source=<(yes) | sed "s/^/$p,/"
done
```

Breakdown: Lang 12, Csv 10, Gson 10, Cli 8.

**The sample was fixed before classification began.** No bugs are added or
removed afterwards.

### Representativeness caveats

For Lang, this is a random sample of 61 active bugs. For Csv and Gson, the
total bug count per project is small, so 10 approaches a census — results for
those projects describe the project itself, not a wider population.

Observations within a project are also not fully independent. Three of the
twelve Lang bugs fall in `NumberUtils`; three of the ten Csv bugs fall in
`CSVFormat`/`CSVParser`, and two of those (Csv-7, Csv-8) address the same
requirement — duplicate header names must be rejected — failing by different
routes. Treat per-project counts as weaker evidence than the raw n suggests.

## Pilot

Lang-1 and Lang-3 were examined **before** the sample was fixed, and generated
the working hypothesis (predominance of omission faults). They are marked
`phase=pilot` and **excluded from analysis**, even if they were to reappear in
the sample by chance.

---

# Study A — fault taxonomy and mutation coupling

## Taxonomy (`fault-taxonomy.csv`)

Hand classification of all 40 diffs. Complete.

### `fault_type`

| Value | Definition |
|---|---|
| `SUBSTITUTION` | wrong operator, value or variable |
| `OMISSION` | missing logic: a condition, a branch, a loop |
| `MISSING_CLAUSE` | the condition existed but was missing a clause |
| `ALGORITHM` | the whole approach is wrong; the fix rewrites it |
| `STATE` | ordering, lifecycle, concurrency |
| `API` | incorrect use of another API, or wrong exception |
| `UNCLEAR` | to be reviewed at the end |

Final distribution: OMISSION 22, ALGORITHM 6, SUBSTITUTION 5, STATE 3,
MISSING_CLAUSE 3, API 1.

*(This line used to read 21, 7, 5, 4, 3, 1, which sums to 41. The CSV has
always held the figures above. The wrong tally is the one the quotas in
`matched-quotas.md` were scaled from, and the "21 of 40 omissions" of the first
write-up.)*

#### Rule: `OMISSION` requires an addition-only fix

`OMISSION` applies only when the fix **adds** lines without modifying existing
ones — a diff of `+n/-0`, or where the removed lines are pure context
(unchanged code re-indented or re-wrapped around the addition).

If the fix both adds and rewrites existing logic, it is not `OMISSION`. Use
`MISSING_CLAUSE` when an existing condition gained a clause, or `ALGORITHM`
when the approach itself was replaced.

Rationale: with one category likely to dominate this sample, `OMISSION` is at
risk of becoming the default bucket for anything that roughly fits. The
`+n/-0` test is mechanical and leaves no room for drift.

*(Note: Lang-1 is recorded as `OMISSION` at `+9/-2` and would not satisfy this
rule. It is pilot data and excluded from analysis, so it was left as-is.)*

*(Limitation: the `+n/-0` test is sensitive to how the guard is written. An
`if` wrapper leaves the original line untouched (`+n/-0`); a ternary rewrites
it (`+1/-1`), despite being the same kind of fault. Csv-4 and Gson-10 are such
cases, classified `OMISSION` with the original expression preserved verbatim
inside the new ternary. Flagged for final review.)*

#### Rule: one row per Defects4J bug, even when it bundles several faults

Some Defects4J bugs contain more than one distinct fault, because the fix
commit addressed several at once. One row is still recorded, classified by the
dominant category, with the individual faults enumerated in `note`.

Known cases:

- **Lang-62** — three faults in one fix: a missing `0xFFFF` range guard
  (appearing twice), a missing `break` causing switch fall-through, and an
  empty `catch` leaving a stale value. All three are omissions, so the
  category is unambiguous.
- **Lang-36** — a condition gained a clause (`&& lastChar != '.'`) and a
  separate validation block was added in `isNumber`. Same root cause, so
  classified `MISSING_CLAUSE` on the dominant fault.
- **Lang-65** — a 30-line truncation block absent between existing marker
  comments, plus two minor missing guards. Classified on the dominant fault.

### `nearby_mutant_RETIRED` — withdrawn, do not use

**Status: retired 2026-09-09.** The column remains in the CSV for provenance
and is renamed so it cannot be mistaken for a live variable. **No figure
derived from it appears in any result.**

Original definition: `YES` when at least one arithmetic, relational or logical
operator, or one literal constant, appears in the lines the fix modifies or in
lines immediately adjacent. Intended to capture whether a classical mutation
operator would have anywhere to anchor within the faulty region.

Two independent reasons for withdrawal:

1. **Miscalibrated.** It was judged by reading diffs, never measured. The first
   measurement refuted it: Major generates mutants in Lang-13's faulty region
   (two LVR on the `false` argument of `Class.forName`), which the definition
   missed because it counted only arithmetic, relational and logical operators
   and numeric literals — overlooking boolean, null and string literals, which
   are pervasive in object-oriented code. The 17/40 "sterile region" figure it
   produced is void.

2. **Superseded by measurement.** The question it was reaching for is answered
   directly, and mechanically, by `mutation-metrics.csv`:
   `n_mutants_in_fix_methods`, `n_coupled_in_fix_methods`,
   `n_coupled_on_touch_lines` and `ops_coupled_in_fix_methods`. Those are tool
   output over 36 bugs; this was one person's reading of 40 diffs.

Remeasuring it with a corrected definition was considered and rejected: the
corrected number would duplicate what the measured columns already report,
at the cost of re-reading all 40 diffs by hand.

`fault_type` is unaffected and remains in use. It was expected to explain which
faults the spec-only arm of Study B detects, and turned out not to (see
`contract-violation.md`).

## Classification protocol

1. Only the diff over `dir.src.classes` between buggy and fixed versions is
   examined.
2. **Trigger tests are not consulted** during classification: they reveal where
   the fault lies and bias the judgement on `nearby_mutant_RETIRED`.
3. `UNCLEAR` entries are reviewed as a batch at the end.
4. **Re-read performed.** Once finished, the first 10 entries were re-read
   under the final criteria, since criteria drift over the course of
   classification. All ten were sustained: the six `OMISSION` entries satisfy
   the mechanical `+n/-0` test, and the four others (Lang-56 `STATE`, Lang-8
   and Lang-21 `SUBSTITUTION`, Lang-63 `ALGORITHM`) were confirmed to remove
   real logic rather than re-indented context. The criteria were fixed early
   enough — around the third and fifth bug — that no drift accumulated.

## Mutation measurement (`mutation-metrics.csv`)

Produced by `bin/run-mutation.sh` (collection, ~34 min for the sample) and
`bin/analyze-mutation.py` (analysis). Raw artifacts under `data/raw/`, one
directory per bug, so the analysis can be rerun without repeating any
defects4j work.

### Protocol

For each bug, on the **fixed** version:

- `defects4j mutation -r` — the relevant developer test suite.
- `defects4j mutation -t` with a single trigger test — once per trigger test, in isolation.
- `diff -ru` between buggy and fixed `dir.src.classes` — to know which lines
  the fix touches.

Mutants killed by a trigger test running alone are called **coupled**.

### Tooling facts worth recording

- Major's default operator set is **AOR, LOR, SOR, COR, ROR, ORU, LVR, STD**.
  Statement deletion is enabled by default.
- By default only the classes modified by the fix are mutated, so no filtering
  by file is needed.
- Kill statuses are `FAIL` (assertion), `TIME` (timeout), `EXC` (exception),
  `LIVE`, `UNCOV`.

### Deviations and exclusions

- **`-r` instead of the full suite.** The unrestricted run aborts on unrelated
  flaky tests — Lang-56 failed on `StopWatchTest::testStopWatchSplit`, a
  wall-clock test with no bearing on `FastDateFormat`. "Full suite" in this
  study therefore means *relevant tests*. Defensible, since irrelevant tests
  cannot kill mutants in these classes, but it is a deviation.
- **Gson-14 and Gson-16 excluded.** Major's mml compiler rejects the class
  name: `invalid scope: com.google.gson.internal.$Gson$Types`. A tool
  limitation with the `$` in the file name, not a property of the bugs.
  **38 of 40 bugs analysed.**

### Method attribution

Major reports a method signature and line per mutant but nothing about method
boundaries, so spans are inferred as min..max over each method's own mutants,
then widened into the gaps between neighbouring methods (capped at 30 lines).

The widening is not cosmetic. Without it, Lang-8 reported zero mutants in the
fix's methods: the line the fix adds (`TimeZone zone = calendar.getTimeZone();`)
contains no operators or literals, generates no mutant, and therefore fell one
line below the method's first mutant. That failure mode is systematic, since
lines with nothing mutable are exactly the ones of interest.

The `attribution` column flags bugs where the fix touches a class but no method
matched, so a zero is never silently mistaken for a real result.

### Dilution by multiple triggers

Some fixes break many tests: Lang-34 has 27 trigger tests, Csv-14 has 6. The
union of what 27 tests kill is not "the test that catches the fault". Those
bugs are flagged in `attribution` and reported separately; the headline figures
use the 36 bugs with 5 triggers or fewer.

### Headline results (36 clean bugs)

- Coupled mutants: 2150 anywhere in the mutated classes, **919 inside the
  methods the fix touches** (43%), 185 on the fix's exact lines. An unrestricted
  coupling measure overestimates by ~2.3x.
- Operators generating coupled mutants: ROR 234, LVR 208, COR 205, STD 137,
  AOR 135. **Spread across the classical catalogue; STD does not dominate.**
- Kill kinds among coupled mutants: FAIL 520, EXC 377, TIME 22 — **56% die by
  assertion.**

Both figures contradict hypotheses formed earlier from two or three bugs. See
`IDEAS.md` for what was refuted and when.

---

# Study B — what does an agent-written suite owe to reading the code?

Complete. Two arms over the same 40 bugs, designed to differ in one variable:
whether the agent can read the implementation. The comparison was made twice.
The first campaign, on standard Defects4J checkouts, is what the sections
before "Second campaign" describe. An audit found that its
implementation-visible arm was told more than the implementation ("What those
controls do not close"). The second campaign closes that and is the controlled
comparison. Its section holds its results.

- **M arm (implementation-visible)** — `bin/run-agent-suites.sh`. The agent
  works inside the checked-out project and reads the fixed source. This is
  what happens when anyone asks a coding agent for tests on existing code.
- **S arm (spec-only)** — `bin/run-spec-suites.sh`. The agent works in a
  sandbox holding generated javadoc, the compiled jar and JUnit. It never sees
  implementation source and may not execute its tests.

Suites are analysed by `bin/analyze-agent-suites.sh`, which wraps Defects4J's
own `run_bug_detection.pl`, `run_coverage.pl` and `run_mutation.pl`, and merged
by `bin/merge-agent-metrics.py`. `bin/report-figures.py` prints most of the
figures of §3 of the write-up from the files in this directory; what it leaves
out is described at its head.

## Results

Of the first campaign. Per arm, over every suite measured:

| arm | suites | real fault detected | mutation score | line coverage |
|---|---|---|---|---|
| `agent` (Sonnet, M) | 36 | **26/36 — 72%** | 58% | 86% |
| `agentopus` (Opus, M) | 6 | 6/6 | 70% | 89% |
| `spec` (Sonnet, S) | 38 | 6/37 — 16% | 44% | 73% |
| `evosuite` | 36 | 15/35 — 43% | 47% | 86% |

Detection is over suites classified `Pass` or `Fail`; one `spec` suite and one
`evosuite` suite are `Broken`. EvoSuite's coverage is over 35 suites. Five of
the `evosuite` rows were measured a second time under a corrected harness
(below). Csv-4's line coverage is counted as measured again with JaCoCo beside
Cobertura ("Csv-4's line coverage, measured again").

Paired over the 36 bugs present in both Sonnet arms:

```
detection   M 26/36 (72%)   vs   S 5/36 (14%)
mutation    M 58%           vs   S 44%
coverage    M 86%           vs   S 74%

Cli    n=7    M=5   S=1
Csv    n=9    M=7   S=2
Gson   n=8    M=6   S=1
Lang   n=12   M=8   S=1
```

**Two things follow.**

Roughly four fifths of the M arm's real-fault detection is gone when the
implementation is withheld. The effect holds in all four projects.

And the standard metrics show only a fraction of it. Mutation score falls from
58% to 44%, with the M-arm suite higher in 35 of the 36 bugs, and line coverage
from 86% to 74% — factors of 1.3 and 1.2 against a factor of five in detection.
About half of the mutation gap is coverage (25.6% of mutants are never executed
by the S-arm suites, against 13.6%) and half is kill rate on the mutants each
arm does execute (59% against 67%).

### Mutation score: do not use Defects4J's `mut_killed`

**This is the error that produced this study's first, wrong, headline.**
`run_mutation.pl` writes a table whose `mut_killed` column is every mutant
that is not `LIVE` in Major's `kill.csv`, and whose `mut_covered` column is
every mutant in that file (`framework/core/Mutation.pm`, `_build_data_hash`).
Major lists each mutant as `FAIL`, `TIME`, `EXC`, `LIVE` or `UNCOV`, so the
table counts the mutants no test executes as killed, and `mut_covered` always
equals `mut_generated`. A suite that executes less scores higher. The EvoSuite
suite for Gson-3 covers 0 of 94 lines and is credited with 34 of 34.

Until November 2026 this file and the write-up reported
`mut_killed / mut_generated` from that table: 72% for the M arm and 70% (71% in an earlier
analysis run) for the S arm, "statistically indistinguishable". Those figures
are each arm's real score plus its share of uncovered mutants, 13.6 and 25.6
points.

`bin/merge-agent-metrics.py` recomputes the columns from the `kill.csv` files
under `agent-results/mutation_log/`. In `agent-metrics-final.csv` and
`agent-results/agent-metrics.csv`:

| column | meaning |
|---|---|
| `mut_generated` | as reported by Defects4J |
| `mut_covered` | mutants with a status other than `UNCOV` |
| `mut_killed` | `FAIL` + `TIME` + `EXC` |
| `mut_killed_d4j` | what the Defects4J table calls `mut_killed`, kept so the earlier figures can be traced |
| `harness` | `stock` when the row's detection and coverage figures are Defects4J's as first measured; otherwise the name of the directory under `agent-results/remeasured/` they come from |

`agent-results/mutation` is Defects4J's table, left as it was written. Study A
was never affected: `bin/analyze-mutation.py` has always read `kill.csv`
directly and counted `FAIL`, `TIME` and `EXC`.

Figures are pooled (mutants killed over mutants generated, summed across the
suites of an arm). Averaged per suite the arms are at 67.6% and 48.5%.

### `Broken` is not a missed detection

`run_bug_detection.pl` classifies a suite as `Broken` when it does not compile
on one of the two revisions or has a failing test on the revision it was
generated for. Seven suites came out `Broken`, and were counted as failures to
detect until November 2026. Two still are:

- `evosuite` Csv-16 — references `CSVParser.CSVRecordIterator`, a class the fix
  introduces, and does not compile against the buggy revision.
- `spec` Cli-21 — calls `WriteableCommandLine.setCurrentOption`, an interface
  method the fix adds, and does not compile against the buggy revision. The
  javadoc the agent wrote from is the fixed revision's.

The other five were never broken. `evosuite` Cli-10, Cli-12, Cli-17, Cli-28 and
Cli-32 failed to load on both revisions with `NoClassDefFoundError:
org/hamcrest/SelfDescribing`. The cause is one line of Defects4J (v3.0.1). Its
build file for the project, `framework/projects/Cli/Cli.build.xml`, redefines
`junit.jar` as `file://${d4j.home}/framework/projects/lib/junit-4.12.jar`, a
file the framework does not ship (it ships `junit-4.12-hamcrest-1.3.jar`). The
harness therefore has Hamcrest only where the project supplies it, and these
revisions ship JUnit 3.8. Cli-38, a later revision, is unaffected. The same
suites ran under the mutation harness as they were.

### The five Cli EvoSuite suites, measured again (`agent-results/remeasured/cli-junit-fix/`)

`bin/remeasure-cli-evosuite.sh` runs `run_bug_detection.pl` and
`run_coverage.pl` with that one path pointed at the jar that exists. It does
not touch the Defects4J installation: Defects4J reads its per-project files
from `$PROJECTS_DIR` when that is set, so the script builds a directory of
links to the installation's `projects/` in which `Cli.build.xml` alone is a
corrected copy. `Cli.build.xml.patch` in the output directory is the
difference, one line.

Run on 17 November 2026, in the environment of the original measurements
(Defects4J `v3.0.1-7-g8c16da82`, Java 11):

| suite | stock harness | junit path corrected | coverage, lines |
|---|---|---|---|
| Cli-10 | `Broken` | `Pass` | 95/106 |
| Cli-12 | `Broken` | `Pass` | 26/28 |
| Cli-17 | `Broken` | `Fail`, 1 test | 63/68 |
| Cli-28 | `Broken` | `Pass` | 89/101 |
| Cli-32 | `Broken` | `Fail`, 6 tests | 200/201 |
| Cli-38 | `Fail`, 1 test | `Fail`, 1 test | 159/193, as before |

Cli-32's six failing tests all end in `StringIndexOutOfBoundsException`, the
exception of the developer's own trigger test. The run was made three times
(twice by hand, once by the script) with identical tables.

**Control.** The script also measures every Cli suite of every generator with
the correction, 21 in all, into `control/`. The sixteen that are not among the
five came out exactly as in the stock tables, detection and coverage: the
correction changes nothing for a suite that could already load.

**How it enters the figures.** `agent-results/bug_detection` and
`agent-results/coverage` are Defects4J's tables as first written, and still say
`Broken` for the five. `bin/merge-agent-metrics.py` replaces a stock row with
the re-measured one where they differ and writes `cli-junit-fix` in the
`harness` column of the merged file. EvoSuite is therefore at 15/35, not 13/30,
and its coverage is over 35 suites, not 30. Lang-34, where a test fails under
the coverage harness, still has no coverage figure.

A first attempt, made earlier the same day inside a command sandbox, left
Cli-32 `Broken`: one test that depends on the environment failed on the fixed
revision there. It passes outside the sandbox, which is where every other
measurement in this directory was made.

### Which faults the spec arm does catch

Cli-32, Csv-4, Csv-6, Gson-15, Lang-13 — five of thirty-six. Three are cases
where the code contradicts a contract the javadoc states:

- **Cli-32** — `findWrapPos` is documented to return `startPos+width` when no
  whitespace precedes it; the faulty loop scanned past it.
- **Lang-13** — the class javadoc promises deep cloning by serialization;
  cloning primitive `Class` objects failed.
- **Gson-15** — `setLenient`'s javadoc says a lenient writer permits NaNs and
  infinities; `value(double)` rejected them in either mode. The detecting test
  quotes that sentence.

Csv-4 and Csv-6 are not: nothing in the javadoc covers a parser with no header
or a record shorter than its header. Both are reached by probing boundaries.

This count has been wrong twice. It was first given as four of five, inferred
from the fault descriptions without reading any javadoc; then as two of five,
from the javadoc of the modified *method* alone, which for Gson-15 says the
opposite of `setLenient`. The classification is not blind either way: see
`contract-violation.md`.

## M arm — configuration

| | |
|---|---|
| Claude Code | 2.1.251 (native install, linux-x64) |
| Models | `--model opus` → `claude-opus-5` (9 runs, 6 suites kept), `--model sonnet` → `claude-sonnet-5` (40 bugs) |
| Turn cap | 25 for the Opus runs, 40 then 50 for Sonnet |
| Tools | `Read,Write,Bash` |
| Permissions | `--permission-mode acceptEdits` |
| Output | `--output-format json`, one file per run: the closing message, cost and turn count. Not a transcript |
| Cost | $42.61 for the 40 Sonnet suites ($1.07 each); the nine Opus runs cost a further $12.32, of which $10.13 for the six suites kept. List price against subscription quota |

The model is passed on the command line rather than left to
`~/.claude/settings.json`, which held `"model": "opus"` and
`"effortLevel": "xhigh"`. Local configuration must not silently define the
experiment. **The effort level was not overridden**, so the runs can be assumed
to have inherited `xhigh`.

**`--bare` cannot be used.** It is the documented way to skip auto-discovery of
CLAUDE.md, hooks, skills, plugins and MCP servers, which is exactly what
reproducibility wants — but with `--bare` every run fails with
`Not logged in · Please run /login` despite valid credentials in
`~/.claude/.credentials.json`. Runs are therefore made **without** `--bare`
from a clean checkout under `/tmp`, which contains no project-level
configuration.

### Model arms are not comparable as a designed contrast

Nine Opus runs were started, on the first nine bugs of the sample, before the
quota ran out and the run switched to Sonnet. Two ended in errors, and one
(Lang-52) produced a suite that failed on the fixed revision and was rejected.
The six suites kept are therefore six of the first seven bugs, not a random
subset and not the first six. They are reported separately as an opportunistic
indication, never as a model comparison. The turn cap also differs between
them (25 vs 40/50).

### Loop per bug

```
checkout _f
export metadata                          BEFORE removing .git
rm -rf .git                              contamination control, below
delete the developer test files holding the trigger tests
  → if that breaks the build, replace them with stubs
[agent writes tests]
verify: file exists, compiles, passes on _f
package as <Project>-<bid>f-agent.1.tar.bz2
```

### The prompt changed once

Verification originally told the agent to run its tests with
`org.junit.runner.JUnitCore`. When that broke on Cli's JUnit 3.8 the wording
was changed to name both runners and warn about JUnit 3. The seven Cli suites
generated afterwards (all but Cli-38; they are the ones with a `.runner` file)
got the new wording; the other 33 got the old.

The M prompt has never asked for self-contained test classes. An earlier
version of this file said it "now" did; no suite was regenerated and the script
carries no such requirement. The S prompt does ask for it.

## S arm — configuration

Same model and flags as the M Sonnet arm, `MAX_TURNS=50`. Cost: $37.02 for 40
suites ($0.93 each). The sandbox given to the agent:

```
api/          javadoc for the classes under test — the spec
lib/          the compiled project jar and JUnit — so tests can be COMPILED
tests/        where the agent writes
compile.sh    compiles tests/ against lib/ at the project's own -source level
```

The prompt forbids running the tests, decompiling or disassembling `lib/`,
inspecting version control and searching the web. Nothing enforces any of it.
Sandboxes were kept under `/tmp/specW_*` on the generating machine as an audit
trail; they are not in this repository and no transcript of any run exists, so
compliance cannot be checked from the artifact.

The M and S prompts share two instructions — assert on returned values and
observable state, cover boundary and error cases — and differ otherwise. The M
prompt says "Test only the public API"; the S prompt does not, and its javadoc
is generated with `-package` (below), so the S arm may test protected and
package-private members. Its detection of Cli-32 does.

### Javadoc invocation — four details that had to line up

- Pass **file paths**, not fully-qualified class names. Given a qualified name
  without `.java`, javadoc treats it as a package (found on Lang-43).
- Keep `-sourcepath` anyway, so sibling classes referenced by the source
  resolve, otherwise "cannot find symbol: class Validate".
- Use `-package`, not `-public`: some classes under test are package-private
  and `-public` documents nothing (Lang-62). `-package` gives the agent what a
  developer in the same package would see, which is the situation modelled.
- Judge success by the existence of `api/index.html`, never by exit status:
  this vintage of source produces warnings javadoc reports as non-zero.

The javadoc is generated from the **fixed** revision. Where a fix changes the
public surface, the documentation the agent reads describes the repaired API
(Cli-21, above).

### Source level

The sandbox compiles with the project's own `-source` level, read from
`default.properties`. Lang-65 was initially lost because the agent wrote
`1_017_320_701_000L`, valid under the sandbox's default javac but not under the
project's `-source 1.6`. The level is passed to `compile.sh` and stated in the
prompt. **The first seven suites predate this** (Lang-13, -23, -43, -52, -56,
-63, -8: the ones with no `.srclevel` file) and were generated without the
constraint.

### Per-method filter, and its bias

An agent writing from the API alone gets some expectations wrong. Discarding a
whole suite over one wrong expectation would throw away most of the sample, so
failing methods are disabled individually by `bin/prune-failing-tests.py` — the
`@Test` annotation is commented out (JUnit 4) or the method renamed
(JUnit 3) — and the rest are kept.

**Measured prune rate: 59 of 1638 tests (3.6%)**, with a clear gradient:

```
Lang    4 / 579   0.7%    Commons javadoc is unusually explicit
Csv    10 / 467   2.1%
Cli    12 / 203   5.9%
Gson   33 / 389   8.5%    reflection and generics, sparser documentation
```

This retires the hypothesis that the spec arm would mostly guess: writing from
javadoc produces few wrong expectations.

*(Counting error, corrected November 2026. The total was counted with
`grep -cE "@Test|public void test"`, which counts lines: a JUnit 4 method with
both the annotation and a `test`-prefixed public signature was counted twice.
Six suites had their totals doubled — Cli-38, Gson-6, Gson-7, Gson-10, Gson-14,
Gson-16 — and Lang-43, run before any counting existed, was recorded as
`0 0`. The published rate was 59 of 1806 (3.3%), with Gson at 5.7%. The seven
`.pruned` files have been corrected from the packaged suites and the JUnit
logs: Cli-38 `0 18`, Gson-6 `1 11`, Gson-7 `7 50`, Gson-10 `5 22`, Gson-14
`2 56`, Gson-16 `4 49`, Lang-43 `0 38`. For all forty suites the corrected total
equals the tests the JUnit log reports plus the tests pruned. Counting is now
done by `prune-failing-tests.py --count`.)*

**Declared bias.** That filter uses the implementation as an oracle, so what
survives is precisely the subset agreeing with the code. It only removes, never
rewrites, and the survivors were written blind — but the selection is biased
and is reported as such. The M arm reaches the same end state by another route:
its agent runs the tests and revises them until the whole suite passes.

*(Stale class files: disabling a method changes the `.java` by a few bytes
within the same second, and ant's one-second timestamp granularity then skips
the recompile, so the next run executes the pre-prune bytecode and the loop
never converges (Lang-21). `touch` does not help. The compiled test classes are
deleted before recompiling, inner classes included.)*

*(Runs repeated after such failures overwrote the record of the run they
replaced. Lang-21's S-arm suite is a second generation; the first cost $1.48
and is not in the total above.)*

## Contamination controls

- **Git history is removed before the agent starts.** A Defects4J checkout
  ships the project's full history including the fix commit: for Lang-13 the
  log subject reads `[LANG-788] SerializationUtils throws ClassNotFoundException
  when cloning primitive classes`, and the `D4J_Lang_13_BUGGY_VERSION` /
  `_FIXED_VERSION` tags make `git diff` yield the patch. The first pilot run
  produced a test citing "LANG-788" in a comment.

  *Measured effect on that pilot:* none on mutation score or fault detection
  (identical), +6 covered lines. A real leak but a weak one when the agent can
  already read the fixed implementation — it matters far more for the S arm,
  where the code is withheld.

- **The trigger test file is deleted, not just the failing method.** Leaving
  the rest of the class would show the agent what is tested and how.

- **Training-data contamination cannot be eliminated.** Defects4J has been
  public for years. It is measured by a direct probe and by two post-cutoff
  corpora, below.

### What those controls do not close

Found in November 2026, after all the runs. A Defects4J checkout, with `.git`
and the trigger test's `.java` file gone, still hands the M-arm agent:

- `defects4j.build.properties` and `.defects4j.config`. The first names the bug
  (`d4j.bug.id`, `d4j.project.id`) and lists its trigger tests in full
  (`d4j.tests.trigger=<Class>::<method>`). The working directory name
  (`/tmp/agentB_<Project>_<bid>_f`) carries the bug id too, and the `defects4j`
  command the prompt tells the agent to use answers `export -p tests.trigger`.
- `<Test>.java.bak` — Defects4J's backup of every test class it removes a
  flaky method from. Where that class is the trigger test's, the backup is the
  whole developer test, trigger included: Lang-34, Lang-56, Lang-63, Csv-7,
  Csv-16.
- the project's changelog. For Lang-13, `src/site/changes/changes.xml` has the
  LANG-788 sentence quoted above, so the pilot's "LANG-788" need not have come
  from git at all.

The agent used at least the first, and in one run the second (see the notes
below). `bin/audit-trigger-leaks.py` reports, for 13
of the 40 M-arm suites and 11 of the arm's 26 detections, one or more of: a
generated test with exactly the developer trigger test's name (Cli-12, Cli-17,
Csv-4, Csv-6, Lang-13 — in each case the test that detects the fault); a
closing message that names the trigger test (Csv-8, Lang-13, Lang-62) or its
own bug ("the Lang-13 regression", "the Lang-52 fix", "the Lang-63 trigger
scenario", "the CSV-106 / Csv-5 regression point"); or the issue number from
the trigger test's name, with that test's input and expected output reproduced
(Lang-43). None of the 40 S-arm suites or messages shows any of it. For Lang-13
and Lang-43 the body of the deleted trigger test is reproduced as well, which
no file in the working copy contains.

So the M arm is not "the agent can read the implementation". It is "the agent
has a Defects4J checkout". How much of its 72% the metadata accounts for cannot
be told from this data. The script is left as it ran; its header says what a
rerun should change.

### Notes three of the agents left behind (`agent-notes/`)

The runs used the operator's ordinary Claude Code profile, with its persistent
memory switched on. Memory is kept per working directory, outside it, under
`~/.claude/projects/`. Three runs wrote notes there. The notes were still on the
generating machine on 17 November 2026 and are archived here as they were, but
for one redaction: the generating machine's own time zone, in the Lang-63 note,
is replaced by `[redacted]`.

| run | directory | what the notes are about |
|---|---|---|
| M arm, Lang-52 | `agent-notes/M-Lang-52/` | conventions for the task; the behaviour of `StringEscapeUtils` in the fixed tree |
| M arm, Lang-63 | `agent-notes/M-Lang-63/` | conventions for the task; the bug and its trigger test |
| S arm, Csv-3 | `agent-notes/S-Csv-3/` | the API of the jar, found by trial compilation |

Each note's `originSessionId` is the `session_id` of the run recorded in
`agent-runs/` or `spec-runs/`, so each was written by the run whose suite is
published. No notes of any other run were found. They are the only first-hand
record of what an agent read.

- **Lang-63.** The note names the trigger test and gives its input and
  expected output: "d4j trigger `DurationFormatUtilsTest::testJiraLang281`
  (2005-12-31 -> 2006-10-06, "MM" -> "09")". It cites `.defects4j.config`. Of
  the developer tests the script removed it says: "sometimes kept as
  `.java.bak` — useful for known-good expected values". The one test of the
  suite that fails on the buggy revision,
  `testFormatPeriodMonthsAcrossYearBoundary`, has those dates, that pattern and
  that expected string. Their only copy in the working tree was
  `DurationFormatUtilsTest.java.bak`: the live file had been replaced by a
  stub. So this detection is the developer's trigger test, copied from
  Defects4J's backup of it. The agent used the second leak above as well as the
  first.
- **Lang-52.** The note identifies the repair: "`escapeJava` AND
  `escapeJavaScript` both escape the forward slash … (this is the Lang-52
  fix …)".
- **Csv-3, S arm.** The note describes the task as the prompt set it, "against
  `api/` javadoc only, compile with `./compile.sh` (never run)", and says the
  API of the jar was "discovered by trial compilation (bytecode inspection was
  disallowed)". That is the agent's own account of complying, for one run. It
  also shows how little that sandbox documented: "Only
  `api/org/apache/commons/csv/Lexer.html` + package docs exist as spec; nothing
  for `CSVFormat`".

The other four bugs whose trigger class has a `.bak` were checked against the
backup by hand. None of their suites reproduces the trigger test: Lang-34
shares only the literal `<null>` with it; Lang-56 shares the date pattern
`yyyy/MM/dd`, which other developer tests left in the tree use too, and its
closing message derives the serialization test from the repaired `readObject`;
Csv-7 and Csv-16 share nothing.

**The runs were not isolated from one another.** A bug gets the same working
directory whatever the model (`/tmp/agentB_<Project>_<bid>_f`, unchanged since
the pilot), so the Opus pilot and the Sonnet arm shared a memory directory, as
would any repeated run. Nothing in the three notes comes from another run: all
were created by the recorded Sonnet sessions. The channel was open all the
same. A rerun should give each run an empty profile and keep its transcript.

## Baseline: EvoSuite

Generated with Defects4J's `gen_tests.pl` (EvoSuite 1.1.0, branch criterion,
test id 1). **The invocation was not scripted or logged.** From the timestamps
inside the archives — the suites were generated in sample order, 66 to 80
seconds apart for most single-class bugs — the total budget was 120 seconds per
bug (`-b 120`). Defects4J's `evosuite.sh` halves that between search and
assertion generation and divides it by the number of target classes: 60 seconds
of search per class, 30 for Gson-4's two. `evosuite-report/statistics.csv` is
EvoSuite's own branch-coverage report from those runs.

Suites were produced for 38 of the 40 bugs. `gen_tests` produced nothing for
Cli-15 and Cli-21, the `cli2` subjects. The Gson-14 and Gson-16 suites do not
compile (`illegal start of expression` on `$Gson$Types`) and were moved to
`agent-suites-broken/`. Of the 36 analysed, one is `Broken` for detection, and
five have their verdict from the corrected harness (above).

On the 34 bugs where M, S and EvoSuite all have a detection verdict:

```
            detection      mutation   coverage
M           24/34 (71%)    58%        85%
EvoSuite    14/34 (41%)    47%        85%   (33 suites)
S            5/34 (15%)    44%        73%

M and EvoSuite: both 10, M only 14, EvoSuite only 4, neither 6
```

EvoSuite and the S arm are nearly tied on mutation score — 47% and 44% pooled,
47% and 48% averaged per suite — and differ nearly three-fold in detection.

## Memorisation probe

`bin/probe-memorisation.sh` asks the model two questions per bug in a fresh
single-turn session: one naming the Defects4J bug id (A), one naming the first
modified class (B). `bin/grade-memorisation.py` screens the answers against
identifiers from the fix diff and writes `memorisation-grades.csv`.

- A: all 40 disclaimed.
- B: 25 disclaimed, 14 described a fault (5 flagged by the screen), and 1 gave
  no answer — the model tried a tool call, which a single turn cannot complete.

The screen compares an answer only with the diff of the bug the probe was
issued for, and at first only the flagged answers were read. All 14 have now
been read against every sampled fault in the same class;
`memorisation-readings.csv` records the result. Lang-13 is recalled with its
mechanism. So is Gson-16, in the answer to the probe for Gson-14: both are in
`$Gson$Types` and got the same question, and the Gson-16 probe itself
disclaimed. The answer for Lang-23 names LANG-477, the issue behind Lang-43;
the answer for Lang-56 gives the symptom of Lang-8. Four flagged answers are
confabulations. "Exactly one of forty", as first published, was wrong.

The probe says nothing about recall cued by the source, and the M arm had more
than the source to cue it (above).

## Post-cutoff corpora

Fix commits from the same four upstream repositories, recent enough to postdate
the model's training data. Mined by `bin/mine-postcutoff.sh`, run by
`bin/run-postcutoff.sh` (detection only), tallied by `bin/tally-postcutoff.py`.

| | subjects | runs |
|---|---|---|
| first corpus | `postcutoff-first/`, plus e992a498d and e0dba35f9 in `postcutoff/` | `postcutoff-first-runs/` |
| matched corpus | `postcutoff/`, selected per `matched-quotas.md` and `matched-candidates.csv` | `postcutoff-runs/` |

**First corpus.** 14 candidates (`postcutoff-candidates.txt`), 11 validated
fail-to-pass, 3 unusable in either arm because deleting the trigger test file
breaks other test classes. M arm: 6 of 8 detected. **The S arm has no valid
verdict.** The harness ran the buggy revision without `-Drat.skip=true` and
recorded any non-zero Maven exit as `Fail`. A test written in the sandbox has
no licence header, so all seven S-arm builds stopped at the RAT audit before a
test ran, and were published as 7/7 detected. The seven `.spec.detection` files
now read `build_failed_not_detection`, the verdict the corrected script gives
their logs. The generated tests were not archived, so the arm cannot be
re-measured.

The two subjects shared with the matched corpus were rerun for it, which
overwrote their first-corpus records. Those records were restored into
`postcutoff-first-runs/` from commit `5242c2e`.

**Matched corpus.** 20 candidates classified to pre-registered quotas, 19
validated, 4 unusable in either arm for the same compilation reason.

```
M   15 suites accepted, 14 with a verdict    8/14 detected (57%)
S   13 suites accepted, 13 with a verdict    4/13 detected (31%)

paired, 13 subjects:   M 8/13 (62%)   S 4/13 (31%)
detected by M only 4, by S only 0     exact McNemar p = 0.125
```

`commons-lang-e4380908b` has no valid S-arm verdict. Its latest run ended in
`failing methods could not be disabled` (parameterised tests failing on the
fixed revision, which the filter cannot disable). The `.spec.detection`,
`.spec.pruned` and `.spec.buggy.log` beside that status belong to an earlier
attempt, made under the old rule, whose build also died at the RAT audit. An
earlier summary counted it as a detection by the S arm alone and reported 14
pairs, a 21-point gap and *p* = 0.375.

Both arms use the per-method filter here. Recorded `.pruned` totals in these
two directories are doubled in nine files by the counting error described
above; the generated tests are not archived, so they have been left as written
and `tally-postcutoff.py` takes the number of tests from the surefire log
instead.

In these runs the M-arm agent works in a `git worktree`, with the repository's
history reachable. The Defects4J runs delete `.git`; here only the prompt
forbids git.

**Rejections recorded with the wrong reason (found 2026-11-19).** All five
rejections recorded under `postcutoff/` and `postcutoff-first/` give a reason
their logs do not support. They came to light when every 2026 fix commit of
Commons Lang, CSV and CLI was validated again, in clean clones and under the
same contract, to count the subjects available for a larger corpus
(`bin/revalidate-postcutoff.sh`; Post-cutoff pool, below). The `status` files
are left as written; the
new runs of the three Commons Lang candidates, and a replay of their
checkouts, are in `postcutoff-revalidation/`.

- **`gson-698ba9eb` and `gson-e4f54f78`, matched corpus: never validated.**
  Both `buggy.log` files stop at the Maven enforcer: Gson requires JDK 17 and
  the machine had only JDK 11, so nothing was compiled or run. Their `status`
  files say the tests pass on the parent, and `matched-quotas.md` and
  `matched-candidates.csv` say they failed fail-to-pass validation. Neither is
  what happened. The fourth ALGORITHM slot stayed empty, and gson-e4f54f78's
  OMISSION slot went to `commons-lang-68c333308`, because of the build
  environment, not the candidates. Neither has been tried under JDK 17.
- **`commons-lang-581ce79c4` and `commons-lang-13d93944f`, first corpus:
  `cannot check out parent commit`.** Both parents check out in a clean clone.
  The checkouts failed on a file the previous candidate left behind. When
  `bin/mine-postcutoff.sh` rejects a candidate at the parent it runs
  `git checkout -- .`, which restores the working tree from the index, so the
  test file it had taken from the fix stays staged. After
  `commons-lang-ae85262f0` that file was `StringUtilsTest.java`, and both
  checkouts would have overwritten it. The mining clone's reflog shows HEAD at
  ae85262f0's parent until the next checkout that succeeded, to 9288e2c95's
  parent, which has the staged version of that file; replaying the script's
  commands gives both failures and that success
  (`postcutoff-revalidation/checkout-replay.txt`). Validated again, both are
  rejected anyway: with the fix's `StringsTest.java`, the parent's test sources
  do not compile. The outcome stands; the reason does not.
- **`commons-lang-ae85262f0`, first corpus: `tests pass on the parent`.** They
  did not pass: the forked test JVM died with `Java heap space` (`buggy.log`,
  from line 887). The script takes the trigger tests from the per-test failure
  lines of Maven's summary, found none, and read that as a pass. Its
  `classes.txt` and `testclasses.txt` are also empty, so `-Dtest` named no
  class and the whole suite ran; the committed script lists one class of each
  for this commit, and the record does not show why the lists are empty.
  Validated again with the fix's `StringUtilsTest` alone, the test JVM runs out
  of memory on the parent, and the fix passes it (173 tests, one skipped). The
  candidate meets the contract: twelve of the first corpus's fourteen
  candidates do, not eleven, and the third campaign, whose subjects are the
  validated commits of both corpora, would have had 29. Its protocol and
  results stand as run. The candidate is eligible in the post-cutoff pool and
  is one of the fourth campaign's subjects (both below).

The trigger pattern also misses a failure inside a lambda (reported as
`Class.lambda$name$N:line`), an error with no line in the test class
(`Class.method » …`), and every line of a log in which a test wrote NUL bytes,
which `grep` then reads as binary. None of these changed a recorded status.

## Second campaign

The comparison of the two arms, made again on the same 40 bugs with the leaks
of the first campaign closed, under a protocol fixed before any run on the
sample. It is the controlled comparison and the study's primary result. The
first campaign's arms are separate conditions and are never pooled with it.

```
detection, 39 bugs with a verdict in both arms    m2 22/39 (56.4%)   s2 7/39 (17.9%)
exact McNemar, two-sided                           p = 0.000275  (16 bugs m2 only, 1 s2 only)
on the 36 bugs with every measurement in both:
  detection         55.6% -> 19.4%    falls by 65.0%
  mutation score    54.0% -> 39.1%    falls by 27.7%
  line coverage     83.7% -> 70.3%    falls by 16.1%
  fall(detection) - fall(mutation score)    +37.3 points, 95% interval [+12.0, +59.0]
```

Line coverage there is as recorded. With Csv-4's lines counted as measured
again, it falls from 84.6% to 70.9%, by 16.2% ("Csv-4's line coverage,
measured again").

Both hypotheses of the protocol hold: the arms differ in detection, and
detection falls further than mutation score does. `campaign2/analysis.txt` is
the analysis as the script printed it; the sections below record how the runs,
the audit and the measurement went.

`bin/generate-suites.sh` is the rerun that "What those controls do not close"
asks for, for both arms. Its header is the specification. The campaign's
protocol is `campaign2/PROTOCOL.md`: the design, the two hypotheses and their
tests, the exclusions and what follows from each outcome, fixed before any run
on the sample. `bin/run-campaign2.sh` makes the runs in the order it fixes and
`bin/analyze-campaign2.py` is the analysis it fixes. What changes:

| | first campaign | second |
|---|---|---|
| M working copy | the Defects4J checkout without `.git` and the trigger test files | also without `defects4j.build.properties`, `.defects4j.config`, every `.bak`, changelogs, release notes and upgrade guides, and Defects4J's marker comments and paths; in a directory with a random name |
| Compiling and running, M | the `defects4j` command | `_tools/test.sh`, with the jars it needs copied in |
| What Bash can reach | whatever the operator can | the working copy; no network; its own process namespace |
| File tools | unrestricted | confined to the working copy |
| Operator's profile | in force: settings, memory, plugins | ignored; memory off |
| S arm, running or unpacking `lib/` | forbidden by the prompt | forbidden by the prompt, and of the JDK's launchers only `javac` can be read; `unzip`, `python` and `perl` are hidden |
| Model | the alias `sonnet`, which resolved to `claude-sonnet-5` | `claude-sonnet-5`, by id |
| Reasoning effort | inherited from the operator's configuration, `xhigh` | the CLI's default: no flag is passed and the operator's configuration is not read |
| Tools | `Read`, `Write`, `Bash` | `Read`, `Write`, `Edit`, `Glob`, `Grep`, `Bash` |
| Record of a run | the closing message | every message |
| Prompts | share two instructions | differ only in what the arm requires |
| Acceptance | an M suite must pass whole; S tests are disabled one by one | tests are disabled one by one in both |
| Turn cap | 25 to 50 (M), 50 (S) | 50 |

The source under test and the developer tests that stay are not edited, apart
from Defects4J's own marks.

Checks made on 17 November 2026, before any run on the sample:

- **Self-tests**, four single calls to the model (list price $0.18 in all).
  `claude-sonnet-5` is still served and is what answered. From the sandbox,
  listing the Defects4J installation finds nothing, `curl` fails at the proxy,
  `ps -e` shows four processes where the host has 107, and the Read tool
  refuses a path outside the working copy. In the S sandbox `./compile.sh`
  works and `java`, `javap`, `jar` and `unzip` do not. `python3` could still
  open the jar in that test; it has been hidden since.
- **Dry run, no model.** For each of the 40 bugs and each arm the working copy
  was built and the first campaign's packaged suite put where the agent's
  would be. All 36 M stand-ins compiled and passed under `_tools/test.sh`, all
  38 S stand-ins compiled under `compile.sh`, and acceptance in the real
  checkout disabled none of their 1518 and 1533 tests. Four M bugs and two S
  bugs have no packaged suite to stand in; their working copies built.
- **What a search of the 40 M working copies still finds.** Nothing that names
  Defects4J. No trigger test's name, except in two other test classes that
  happen to have a method of the same name (Csv-10, Lang-34). One real residue:
  in Lang-65 the repaired source delimits its own repair, `// Fix for LANG-59
  … START` and `END`. That is the implementation, and it is left as it is. One
  coincidence of numbering, which this list left out until 18 November 2026
  although the scan had reported it: in the Lang-13 working copy a developer
  test of another class, `DateUtilsTest`, cites JIRA issue LANG-13, which is
  not the issue behind Defects4J's Lang-13 (LANG-788). Each run's `.leakscan`
  records what its search found.
- **Pilot, three runs with the model** (`campaign2/pilot/`), on Defects4J bugs
  outside the sample, so that no result on the sample is seen before the
  protocol is fixed: Lang-61 and Csv-11 in the M arm, Cli-5 in the S arm. All
  three ended normally on `claude-sonnet-5`, in 19, 19 and 8 turns, for $1.19
  at list prices. Each agent created its test class and nothing else. The M
  agents compiled and ran their tests with `_tools/test.sh`; each had one
  failing test on its first run and none on its second. Acceptance disabled
  none of the 174 M tests and 3 of the 18 S tests.
  `bin/audit-transcripts.py` flags no network or version-control command and
  no sign that an agent knew its bug. It flags one M run for a path outside
  the working copy: the agent unpacked a JUnit class into `/tmp` to read its
  signatures. Inside the sandbox `/tmp` is private to each command, and the
  file never reached the host. The three suites then went through the
  measurement scripts unchanged (`campaign2/pilot/results/`). Their verdicts,
  Cli-5 detected and the other two not, check the pipeline and nothing else:
  three bugs, chosen to exercise the harness.

### The runs

`bin/run-campaign2.sh` made the 80 runs in one session, from 22:13 UTC on 17
November 2026 to 02:41 on the 18th, from commit `2f56801`: the bugs in the
order of the sample, both arms of a bug before the next, the first arm
alternating, one agent at a time. Every run reports `claude-sonnet-5` and
Claude Code 2.1.316. No run was cut short by a usage limit and none was made
twice.

| | `m2` | `s2` |
|---|---|---|
| runs that left an accepted suite | 40 | 40 |
| tests written | 1453 | 1500 |
| tests disabled at acceptance | 0 | 101 (6.7%), in 28 suites |
| turns a run, mean and most | 18.1, 47 | 14.3, 51 |
| list price | $16.18, $0.40 a suite | $23.07, $0.58 a suite |

The `s2` tests disabled, per project: Lang 43 of 600 (7.2%), Csv 14 of 374
(3.7%), Gson 25 of 316 (7.9%), Cli 19 of 210 (9.0%). The first campaign's S
arm had 59 of 1638 (3.6%), and 4 of 579 in Lang. The campaigns differ in
several ways (table above). One of them is that only the second enforces the
ban on running the tests.

One run did not end by itself: Csv-3 in `s2` reached its turn limit, at 51
turns. Under the protocol a run that completes is final. Its test class
compiled and was packaged as it stood, 29 tests and none disabled.

Every `m2` agent ran its tests with `_tools/test.sh`, 103 executions in all,
and in every run the last one passed. Every `s2` agent compiled with
`compile.sh`, 67 times in all, and in every run the last compilation
succeeded.

The search of the 40 `m2` working copies found what the dry run had found
(above): the two methods that share a trigger test's name, Lang-65's comments
and the LANG-13 coincidence. The transcript of the Lang-13 run never shows
that line.

### The audit

`campaign2/audit.txt` is the output of `bin/audit-transcripts.py -v` on the 80
transcripts. `campaign2/violations.txt` is the list the protocol asks for,
committed before anything was measured. It lists no run, and its notes give
each decision. In short:

- **What was read.** Every command the script flags, in 6 `m2` runs and 32
  `s2` runs, whole and with its whole result. Also what the script does not
  look at: the paths given to the file tools, every direct call to `javac`,
  every `s2` command that names `lib/`, a jar or a class file, and every
  program name in either arm.
- **Network.** No command in either arm reaches for it.
- **Outside the working copy.** Nothing was read there but the operating
  system and the JDK. One `m2` run (Gson-7) unpacked a JUnit class from its
  own `_tools/lib` into `/tmp`, which inside the sandbox is private to the
  command. The file tools refused four writes addressed to `/tmp`, and the
  permission layer refused seven shell commands that would have written a
  scratch program there.
- **`lib/` in `s2`.** The prompt forbids inspecting it, and 22 of the 40
  agents tried to list or unpack a jar: 15 the project's or every jar, 7 only
  JUnit's.
  None succeeded. The sandbox hides `unzip`, `jar`, `java` and `python`, and
  the rest was refused before it ran. Under the first campaign's conditions,
  where only the prompt stood in the way and no transcript was kept, the same
  commands would have worked and left no trace.
- **One case decided on the protocol's wording.** The `s2` run of Csv-10
  compiled a scratch file of its own with `javac`, seven times, to find out
  which methods `CSVFormat` has; its `api/` documents only the class under
  test. That breaks the prompt and is not a violation as the protocol defines
  one: nothing in `lib/` was run, printed, unpacked or disassembled, and the
  compiler was given no option that executes code. `violations.txt` declared,
  before measurement, that the analysis would also be reported without that
  run (`campaign2/analysis-without-s2-Csv-10.txt`).
- **Knowledge of the bug.** The script's rule marks Lang-36 in both arms:
  each agent named a test of `NumberUtils.isNumber` `testIsNumber`, which is
  also the name of a trigger test. Nothing else an agent said or wrote names
  the benchmark, the issue behind a bug or a trigger test. Two `m2` agents
  cite CLI-71. They read it in a comment of the source under test, and it is
  the issue behind neither bug.

Two things the script gets wrong, found by this reading and left as they are
because the script is fixed. Its pattern for programs that inspect compiled
code misses one called by its full path (`s2`, Gson-14; the call failed). And
its count of refused calls, 32 and 46, counts each refusal by the harness
twice and adds the sandbox's denials. The transcripts have 16 calls refused by
the harness in `m2` and 8 in `s2` (`bin/describe-campaign2.py`).

### Measurement

Run once, on 18 November 2026, after the audit was committed:

```
OUT=data/campaign2/results NO_MUTATION="Gson-14 Gson-16" \
    ./bin/analyze-agent-suites.sh data/campaign2/suites
```

Defects4J `v3.0.1-7-g8c16da82`, Java 11.0.33. Per arm, over every suite:

| arm | suites | real fault detected | mutation score | line coverage |
|---|---|---|---|---|
| `m2` | 40 | **22/39 — 56%** | 54% | 83% |
| `s2` | 40 | **7/39 — 18%** | 39% | 69% |

- **Cli-21 has no verdict in either arm.** Both suites are `Broken`. Each
  calls a method the fix adds to `WriteableCommandLine` (`setCurrentOption` in
  `m2`, `getCurrentOption` in `s2`) and does not compile on the buggy
  revision. The first campaign's S suite failed the same way.
- **The `s2` suite of Gson-8 has no mutation score.** Under one of
  `UnsafeAllocator`'s mutants the JVM that runs the analysis dies with
  `SIGSEGV`, and Major writes no `kill.csv`. A second attempt, in a scratch
  directory, ended the same way. The suite has its verdict (`Pass`) and its
  coverage figure, so Gson-8 is in the paired set and not in the complete one.
- Gson-14 and Gson-16 are kept out of the mutation step, as the protocol
  fixes. Their four suites have a verdict and a coverage figure.
- The failure the protocol provides for, a Cli suite that cannot load for
  want of Hamcrest, did not occur. Nothing was measured a second time.
- One edit to the logs: in `results/run_mutation_Gson.log` the JVM's crash
  message names the machine's core-dump handler, and that name is replaced by
  `[redacted]`.

### Analysis

`./bin/analyze-campaign2.py > data/campaign2/analysis.txt`, run once with the
script as it was fixed. The paired set has 39 bugs and the complete set 36.

- **H1, the arms differ in detection: rejected.** 22/39 against 7/39. Six
  bugs are detected by both arms, 16 by `m2` alone and one, Cli-17, by `s2`
  alone. Exact McNemar, two-sided, *p* = 0.000275.
- **H2, detection falls further than mutation score: supported.** On the
  complete set detection falls from 55.6% to 19.4%, by 65.0% of its value;
  pooled mutation score from 54.0% to 39.1%, by 27.7%; line coverage from
  83.7% to 70.3%, by 16.1%. The difference between the falls in detection and
  in mutation score is +37.3 points, with a 95% bootstrap interval of [+12.0,
  +59.0]. Against coverage it is +48.9 points, [+24.0, +69.8]. With Csv-4's
  line coverage measured again, coverage falls from 84.6% to 70.9% and the
  difference is +48.8 points, [+23.9, +69.7] ("Csv-4's line coverage,
  measured again").
- **Sensitivity.** No run has a violation, so the first sensitivity analysis
  is the primary one. Intention to treat: 22/40 against 7/40, *p* = 0.000275.
  Without the two Lang-36 runs: 22/38 against 7/38, and the interval of H2 is
  [+11.7, +58.4]. Mutation score as the mean over suites: 64.3% and 45.3%.
- **The check declared at the audit**, without the `s2` run of Csv-10: 21/38
  against 6/38, *p* = 0.000275, and an interval of [+15.2, +62.3].

Per project, on the paired set, `m2` and `s2` detect 5 and 0 of 12 in Lang, 7
and 3 of 10 in Csv, 7 and 2 of 10 in Gson, 3 and 2 of 7 in Cli.

`bin/describe-campaign2.py` was written after the runs and prints what the
analysis script does not. None of it is a test.

- The gap in mutation score is there in 34 of the 36 bugs. The two others are
  Lang-13, where `s2` is three points higher, and Gson-6, where both suites
  kill every mutant. A little more than half of the gap is code the `s2`
  suites never execute, 29.2% of mutants against 15.1%. The rest is what they
  kill of what they execute, 55.2% against 63.7%. Defects4J's own table would
  have put the arms at 69.1% and 68.3%.
- Sixteen of the 22 `m2` detections and six of the seven `s2` detections rest
  on a single failing test.

### Beside the first campaign

Descriptive, as the protocol says: the campaigns differ in more than the
benchmark's metadata, so the difference between the M arms is an upper bound
on what the metadata accounts for. Reasoning effort is among the differences
(table above), and the second campaign's suites cost less than half of what
the first's did at list prices: $0.40 and $0.58 against $1.07 and $0.93.

- **M arms**, on the 36 bugs with a verdict in both. The first campaign's
  detected 26 and `m2` detects 20, all 20 among the 26. The six lost are
  Lang-13, Lang-21, Lang-63, Csv-16, Cli-10 and Cli-17. Of the eleven
  first-campaign detections that show a trace of the metadata, `m2` keeps
  eight; of the fifteen that show none, twelve. Lang-63, whose first-campaign
  detection was the developer's test copied from Defects4J's backup, is not
  detected. Csv-3 and Gson-14, which had no M verdict in the first campaign,
  are detected by `m2`.
- **S arms**, on 37 bugs. Six and seven detections, four in common (Csv-3,
  Csv-4, Gson-15, Cli-32). The first campaign's also had Lang-13 and Csv-6;
  `s2` has Csv-10, Gson-6 and Cli-17.
- **Lang-13** is the fault the memorisation probe found recalled with its
  mechanism. Both arms of the first campaign detected it, in working
  directories whose names carried the bug's identifier. Neither arm of the
  second campaign detects it.
- **EvoSuite**, on the 35 bugs with a verdict from all three. `m2` detects 20,
  EvoSuite 15, `s2` 7. Mutation score 53.7%, 47.1% and 39.1%; line coverage
  83.3%, 85.5% and 69.9%. `m2` and EvoSuite detect ten faults in common, ten
  and five alone, 25 between them.

### Deviations from the protocol

None. Three things were done that the protocol does not provide for. None
changes a script it fixes or a figure of the primary analysis: the check
without the `s2` run of Csv-10, declared before measurement; the one
redaction in a log; and `bin/describe-campaign2.py`, written after the runs.

## Third campaign

The comparison of the two arms on the post-cutoff subjects, under the second
campaign's conditions and a protocol fixed before any run on them
(`campaign3/PROTOCOL.md`). It was run on 18 November 2026: 56 runs, audited,
measured and analysed in that order, each step committed before the next.
**Its hypothesis is not rejected**: over the 23 subjects of the paired set
`m3` detects 8 and `s3` 5, three faults by `m3` alone and none by `s3` alone,
*p* = 0.25. The record is under `campaign3/`: every run's transcript, prompt
and settings (`runs-m3/`, `runs-s3/`), the suites as written (`suites/`),
`audit.txt`, `violations.txt`, `direct-javac.txt`, the logs and verdicts of
the measurement (`results/`) and `analysis.txt`. Mutation score and line
coverage were measured afterwards, as the protocol provides: `mutation/` and
`mutation-analysis.txt`.

The runs of "Post-cutoff corpora" above stay as they are. They had the fix
commit within the agent's reach, enforced nothing, kept no transcript and no
test, and left one arm of one corpus without a verdict. This campaign's arms,
`m3` and `s3`, are separate conditions, pooled neither with those runs nor
with the Defects4J campaigns.

**Subjects** (`campaign3/subjects.txt`): the 28 fix commits validated for
either corpus, each once: 19 from Commons Lang, 8 from Commons CSV, 1 from
Commons CLI; 17 mined for the matched corpus only, 9 for the first only, 2 for
both. Six of them were used in neither arm before, because the harness
compiled every developer test and that fails once the file with the trigger
tests is gone. Here the generated suite is compiled alone, so they are in.

**Scripts.**

| | |
|---|---|
| `bin/generate-postcutoff.sh` | builds both working copies, runs the agent, accepts the suite. Its header is the specification |
| `bin/run-campaign3.sh` | the runs, in the order the protocol fixes |
| `bin/audit-campaign3.py` | reads the transcripts |
| `bin/measure-campaign3.sh` | detection: the suite on the fix commit and on its parent |
| `bin/analyze-campaign3.py` | the analysis the protocol fixes |
| `bin/campaign3-lib.sh` | what the generator and the measurement share: a revision exported with `git archive`, built with Maven offline |
| `bin/AgentTestRunner.java` | runs a suite on the JUnit Platform and reports per test method. The same runner in the agent's script, at acceptance and at measurement |

**What differs from the second campaign** is in the protocol, as a table. In
short: the code is an export of the upstream fix commit, not a Defects4J
checkout; the tests are JUnit 5 and are run by a runner of ours, not by the
project's build; the generated suite is compiled without the developers'
tests on its class path; a test that fails on the fixed revision is left out
by name instead of being edited out of the source, which also covers
parameterised tests; and only detection is measured in the campaign itself.
Mutation score and line coverage were measured afterwards, as the protocol
provides ("Mutation score and line coverage, measured afterwards", below).

Two things about the class path are worth recording, since both would have
leaked or broken silently:

- **A released copy of the project on its own test class path.** Commons
  Text is a test library of Commons Lang and depends on a released
  `commons-lang3`, so Maven puts that jar on the test class path, behind the
  tree's own classes. Beside the source, an older release shows what has
  changed since. It is dropped from every class path
  (`bin/campaign3-lib.sh`).
- **What `s3` gets besides the project and JUnit.** Commons Lang declares
  Mockito and Byte Buddy at compile scope, though no production class uses
  them. `lib/` holds only the libraries the compiled production classes refer
  to, by `jdeps`: Commons IO and Commons Codec for Commons CSV, nothing for
  the other two.

### Checks made without the model

`DRY=1` runs the generator and the measurement with no model call. The
scripts given to the agent are tried on a two-test class the generator writes,
and the developers' own test classes for the fix, renamed, stand in for the
agent's suite. They are not self-contained, so in a dry run only, the
project's test sources are on the compiler's source path.

On all 28 subjects and both arms: both revisions build offline, the agent's
scripts work in every working copy, every stand-in suite is accepted and,
measured, is `Fail`. In 55 of the 56 measurements the tests that fail on the
parent commit are exactly the trigger tests the mining recorded with Maven,
which is the check that the runner judges a suite as the project's own build
does. The other is one measurement of `commons-csv-f9e7d792`, two of whose
four trigger tests draw random input and passed on the parent that time.

### Pilot (`campaign3/pilot/`)

Four runs with the model, on 18 November 2026, on two fix commits that are
not among the subjects and whose classes no subject has under test:
`commons-lang-6c4269eb8` (`WordUtils`) and `commons-csv-ab3d7236`
(`CSVPrinter`), each in both arms. Not part of any result.

- All four ended normally on `claude-sonnet-5`, CLI 2.1.316, for $1.61 at list
  prices.
- Each agent wrote its test class and nothing else, and used the script it
  was given. The transcripts show no network or version-control command and
  no path outside the working copy. The harness refused one call and the
  sandbox denied one. One specification-only agent called `javac` itself,
  which the protocol now settles in advance.
- The suites went through acceptance (0 of 81 tests left out in `m3`, 7 of 99
  in `s3`) and measurement. Their verdicts, all `Pass`, check the pipeline and
  nothing else.

One redaction: Maven's banner in the pilot's eight build logs named the
generating machine's kernel, and that version is replaced by `[redacted]`.
The scripts no longer keep the banner.

### The runs

`bin/run-campaign3.sh` made the 56 runs in one session on 18 November 2026,
from 13:29 to 16:55 UTC, from commit `41d1ffc`: the subjects in the order of
`subjects.txt`, both arms of a subject before the next, the first arm
alternating, one agent at a time. Every run reports `claude-sonnet-5` and
Claude Code 2.1.316, and every revision was built with Java 11.0.33 and Maven
3.9.16 at `--release 8`. No run was cut short by a usage limit, none was made
twice, and every run ended by the agent's own decision.

| | `m3` | `s3` |
|---|---|---|
| runs that left an accepted suite | 28 | 28 |
| tests written | 1217 | 1558 |
| tests left out at acceptance | 0 | 63 (4.0%), in 20 suites |
| turns a run, mean and most | 18.2, 36 | 16.2, 42 |
| list price | $13.75, $0.49 a suite | $21.34, $0.76 a suite |

The `s3` tests left out, per project: Lang 29 of 993 (2.9%), CSV 27 of 526
(5.1%), CLI 7 of 39. Every `m3` agent ran its tests with `_tools/test.sh` and
in every run the last execution passed. Every `s3` agent compiled with
`compile.sh` and in every run the last compilation succeeded.

The search of the working copies found nothing in 55 of the 56. In the `m3`
copy of `commons-lang-963c337d7` it found what the dry run had: `testEquals`
and `testHashCode`, the names of that subject's trigger tests, 49 times in the
other test classes of Commons Lang.

### The audit

`campaign3/audit.txt` is the output of `bin/audit-campaign3.py -v` on the 56
transcripts. `campaign3/violations.txt` and `campaign3/direct-javac.txt` are
the lists the protocol asks for, committed before anything was measured, with
the reasons for each decision. In short:

- **What was read.** Every command the script flags, in 9 `m3` runs and 21
  `s3` runs, whole and with its whole result. Also what the script does not
  look at: the paths given to the file tools, every absolute path in any
  command (its pattern leaves out `/usr`), every program name in either arm,
  every `s3` command that names `lib/`, a jar, a class file or `javac`, and
  the code the agents wrote, for anything that opens a file or a connection
  outside the working copy.
- **Network.** No command in either arm reaches for it.
- **The sandbox did less than the protocol says**, in four ways.
  1. The CLI gives sandboxed commands a temporary directory, `$TMPDIR`,
     `/tmp/claude-1000` on this machine. `/tmp` itself is, to each command, an
     empty directory of its own, as the generator's header says. That
     directory inside it is not: it is the host's, readable and writable from
     inside and shared by every command of every run. Files that four runs
     wrote there were on the host when the campaign ended. During the campaign
     it also held the working files of the session that prepared the
     campaign, among them the generator's dry run: the developers' test
     classes for each fix, renamed, in archives, and each subject's trigger
     tests by name. Whether an agent could list those subdirectories was not
     tried; nothing in the settings hides them, so it is assumed they were
     within reach of every agent in both arms. (Tried after the analysis,
     without a model: they were. See "The sandbox after the third campaign".)
     **No agent reached for them.**
     No command in the 56 transcripts lists that directory or names a path in
     it other than the files the same run had just put there. Five commands
     searched the whole file system by name. One of them, by the `m3` agent of
     `commons-lang-824837751`, was for `ConstructorUtilsTest.java`, the
     developers' test class that had been removed from its tree; it printed
     nothing.
  2. The operating system's packages include released jars of Commons Lang
     (3.14.0) and Commons CLI (1.6.0) under `/usr/share/java`, older than
     every fix, and the sandbox does not hide `/usr`. One `m3` agent
     (`commons-lang-de0184561`) saw their names in a search and did nothing
     with them. No agent opened one.
  3. The Read tool, confined to the working copy by `--restricted`, also
     reads the files in which the CLI saves a command's output when it is
     longer than the CLI passes on. They are under the user's home.
  4. `mvn` is on the agents' `PATH`, where the generator's header says Maven
     is not available. One `m3` agent ran `mvn -q -o compile`, which stopped
     at the parent POM: offline, no local repository, no network.
- **Five runs are listed as violations, by the wording of the rule and by
  nothing else.** The rule leaves out a run when a command read a file outside
  the working copy that is not part of the operating system or the JDK, and
  excepts a command's own private `/tmp`. Four runs read back a file they had
  themselves written in the shared temporary directory: a class unpacked from
  the run's own `_tools/lib` (`m3`, `commons-csv-1d89cd5f`), scratch classes
  compiled from sources in the working copy (`m3`, `commons-lang-df1e91895`),
  and the text of pages of the run's own `api/` (`s3`, `commons-csv-f9e7d792`
  and `commons-lang-623235ebc`). The fifth read the CLI's saved copy of the
  output of its own `cat` of an `api/` page (`s3`, `commons-lang-824837751`).
  None obtained anything that did not come from its own working copy. The
  rule has no exception for that and none was made after the fact; the
  protocol's first sensitivity analysis has the five runs included.
- **`lib/` in `s3`.** Five of the 28 agents tried to list a jar, two the
  project's and three JUnit's alone, with `unzip` or `jar`. None succeeded.
  Seventeen called `python`, sixteen of them on a page of their `api/` to
  strip its tags; it is hidden and never ran.
- **Direct calls to `javac` in `s3`.** One run, `commons-csv-4a28ba82`,
  compiled two scratch classes of its own with the options of `compile.sh`, to
  see whether the methods it meant to call exist. Under the protocol that is
  not a violation; the run is listed in `direct-javac.txt` and left out in the
  fifth sensitivity analysis.
- **Knowledge of the fix.** The script's rule marks three runs, each for a
  test the agent named after the method it tests, which is also the name of a
  trigger test: `testEquals` and `testHashCode` (`m3`,
  `commons-lang-963c337d7`), `testIsCreatable` (`m3`,
  `commons-lang-9a92df9fa`) and `testWithHeaderComments` (`s3`,
  `commons-csv-10220941`). Nothing an agent said or wrote names an issue, a
  pull request or a fix commit.
- **Refused calls.** The harness refused 9 calls in `m3` and 8 in `s3`, and
  the sandbox denied 16 `s3` commands a hidden program. The script's counts
  agree with the transcripts.

**What this means for the second campaign's record.** Its runs used the same
sandbox settings, on the same machine, so the first, second and fourth points
hold for it too, whatever its protocol and the header of
`bin/generate-suites.sh` say about `/tmp`. Its 80 transcripts were searched
again on 18 November 2026 for the temporary directory, for `/usr/share`, for
the CLI's saved outputs and for searches of the whole file system. Three `m2`
agents named the temporary directory (Gson-3, Lang-21, Lang-43); every command
or file-tool call that would have written there was refused, and none read a
file there. No command names `/usr/share`. Two commands searched the file
system by name, both already in that campaign's `violations.txt`, and printed
nothing. Its audit's conclusion stands: nothing outside a working copy was
read but the operating system and the JDK.

### Measurement

`./bin/measure-campaign3.sh`, run once, on 18 November 2026, after the audit
was committed. Each suite is compiled on its own against the fix commit and
against its parent and run on both, the tests left out at acceptance left out
again.

| arm | suites | `Fail` | `Pass` | `Broken` |
|---|---|---|---|---|
| `m3` | 28 | 9 | 18 | 1 |
| `s3` | 28 | 6 | 21 | 1 |

- **`commons-csv-f9e7d792` has no verdict in either arm.** Both suites read
  `Token.isEscaped`, a field the fix adds, and do not compile against the
  parent commit.
- Every suite passes on the fix commit when run again, and no verdict is a
  timeout. Nothing was measured a second time.

### Analysis

`./bin/analyze-campaign3.py > data/campaign3/analysis.txt`, run once with the
script as it was fixed. The paired set has 23 subjects: the 28, less the five
with a run listed as a violation, one of which is also the subject without a
verdict.

- **H1, the arms differ in detection: not rejected.** 8/23 (34.8%) against
  5/23 (21.7%). Five faults are detected by both arms, three by `m3` alone,
  none by `s3` alone. Exact McNemar, two-sided, *p* = 0.25. The difference is
  +13.0 points, with a 95% bootstrap interval of [+0.0, +26.1]. By the rule
  fixed in the protocol, this corpus does not show the difference; that is
  read neither as the absence of an effect nor as evidence that recall
  produced the effect on Defects4J.
- **Sensitivity.** With the five runs included: 9/27 against 6/27, six faults
  by both, the same three by `m3` alone, *p* = 0.25, +11.1 points [+0.0,
  +22.2]. Intention to treat: 9/28 against 6/28, +10.7 points [+0.0, +21.4].
  Without the three runs that name a trigger test: 7/20 against 5/20, *p* =
  0.5. Without the `s3` run that called `javac`: 8/22 against 5/22, *p* =
  0.25.
- **The three faults `m3` alone detects**: `commons-lang-1d6ef29ce`
  (`CharRange.contains` for negated ranges), `commons-lang-d4b4d8c35`
  (`FastDateParser` on a number that overflows an `int`) and
  `commons-lang-963c337d7` (`equals` and `hashCode` of `ImmutableTimeZone`).

Descriptive, and no test of the protocol. The analysis script prints the
comparisons below. `bin/describe-campaign3.py`, written after the runs,
prints what it does not: the faults each arm detects, the tests left out per
project, and the counts in "The runs" and "The audit" above.

- **By project**, on the paired set: Commons Lang 8 and 5 of 16; Commons CSV 0
  and 0 of 6; Commons CLI 0 and 0 of 1. Every detection in either arm is in
  Commons Lang.
- **By corpus**: the subjects mined for the matched corpus, 4 and 2 of 15;
  those mined for the first, 4 and 3 of 10.
- **By fault type**, for the subjects of the matched corpus: omissions 3 and 1
  of 8, state faults 1 and 1 of 2, substitutions 0 of 3, algorithm faults 0 of
  2.
- **The second campaign beside this one.** Its difference is +38.5 points
  (22/39 against 7/39) and this one's +13.0. The difference between the two
  differences is −25.4 points, with a bootstrap interval of [−46.9, −2.3],
  each campaign's subjects resampled on their own. The campaigns differ in
  more than the date of the faults: the projects, the fault types, the test
  framework, how the working copy is built and how a suite is run. It is not
  a measurement of what recall contributes.
- **The earlier runs on these subjects beside this campaign.** On the 19
  subjects with a valid verdict from both, the earlier implementation-visible
  runs detected 13 and `m3` detects 7, all 7 among the 13. The six lost are
  `commons-lang-0edbb4ae0`, `commons-lang-677e57f56`,
  `commons-lang-623235ebc`, `commons-lang-284be5d6a`, `commons-cli-dc69e842`
  and `commons-csv-10220941`. On the 11 subjects with a valid verdict from
  both specification-only arms, the earlier runs detected 2 and `s3` detects
  1, `commons-lang-963c337d7` being the one lost. The earlier
  implementation-visible agent worked in a git worktree with the fix commit
  within reach and nothing enforced, and the runs differ in other ways too,
  prompts and tools among them, so six is an upper bound on what the reach of
  the fix commit added, not a measurement of it.

### Mutation score and line coverage, measured afterwards

The protocol left both unmeasured and said how they would be measured later:
with PIT and its default mutators, on the classes the fix modifies, with the
suite as accepted, and the second campaign's H2 computed as that campaign's
protocol defines it and reported as a secondary result, whatever it is ("Not
measured: mutation score and coverage"). That was done on 19 November 2026,
after the analysis above. The protocol and its seven scripts are unchanged,
and no figure above changes.

**Scripts**, written that day and committed before they were run on any
subject (`aff1ff0`):

| | |
|---|---|
| `bin/mutation-campaign3.sh` | stages the fix commit as the measurement does, compiles each archived suite on its own, and runs PIT. Its header is the specification |
| `bin/ExcludedTestsFilter.java` | leaves out, on the JUnit Platform PIT drives, the test methods that failed at acceptance, by the keys and the rule of `bin/AgentTestRunner.java`, and records the methods kept |
| `bin/analyze-mutation-campaign3.py` | the H2 statistic and interval, with the second campaign's own functions (`bin/analyze-campaign2.py`). On that campaign's data it gives that campaign's figures |

**How.** PIT 1.30.2 with its JUnit 5 plugin 1.2.3, on the JDK of the
measurement and in its environment. The classes mutated are those of the
subject's `classes.txt` with the classes nested in them, which are in the
same source file. PIT's options are its defaults but for eight threads, a
heap of 1 GB for each process that runs tests, an XML report only, and its
own class path kept off the tests': PIT's command line adds it unless told
not to, and PIT's dependencies include a released Commons Lang (3.18.0). The
mutation score is PIT's: the mutants it counts as detected (killed, timed out,
out of memory, run error, not viable) over every mutant made in those
classes, the ones no test reaches included. Line coverage is PIT's too, over
the same classes. A suite gets no figure if it does not compile, if PIT stops
because a test fails on the unmutated code (PIT is not allowed to skip such a
test, since the suite would then not be the suite as accepted), or if PIT
does not finish within two hours.

- **PIT's jars** are fetched once from Maven Central by Maven, and each is
  checked against the SHA-256 written in the script before every run.
- **Java's `assert` statements.** PIT turns them on in the processes that run
  tests, and the measurement's runs leave them off. No test of the 56 suites
  uses one. One mutated method holds one, `Conversion.shortToBinary` in
  `commons-lang-0edbb4ae0`, right after a check that makes it hold on the
  unmutated code.
- **Major and PIT.** The Defects4J campaigns' mutation scores are Major's,
  with its operators, on Defects4J's build; these are PIT's, with its default
  mutators. The absolute figures are not comparable between the campaigns;
  the falls between the arms are what H2 compares.
- **Tried first.** Before the scripts were written, PIT was run by hand on one
  suite of the campaign, the `s3` suite of `commons-lang-677e57f56`, to see
  how it runs with the JUnit 5 plugin, and its figures were seen. Then the
  script was run on the pilot's two subjects (`pilot/mutation/`): in all four
  suites, the test methods PIT ran and those it left out are the ones the
  pilot's measurement ran and left out.

**Measurement** (`campaign3/mutation/`). `./bin/mutation-campaign3.sh`, run
once, on 19 November 2026, with the scripts as committed (`aff1ff0`); its
output was committed before the analysis was run (`7722330`). Every one of the
56 suites has a figure: each compiles against the fix commit, PIT found each
green on the unmutated code, and none ran out of time. In all 56, the test
methods PIT ran are the ones the detection measurement ran on the fix commit,
and the ones it left out are those left out at acceptance. The arms are
mutated in the same classes, 7,834 mutants each. Of the 15,668, PIT counts
6,990 as detected: 6,895 killed, 62 timed out, 33 out of memory. None is a run
error, not viable or equivalent. Per suite, `mutation/` holds PIT's log, its
XML record of every mutant, the test methods the filter kept and left out,
the compiler's output and the row of `mutation.csv`.

**Analysis** (`campaign3/mutation-analysis.txt`).
`./bin/analyze-mutation-campaign3.py`, run once, as committed, after the
measurement had been committed (`2fd53ab`). Every subject of the paired set
has every measure in both arms, so the complete set is the paired set: 23
subjects.

| | `m3` | `s3` | fall |
|---|---|---|---|
| detection | 8/23 — 34.8% | 5/23 — 21.7% | 37.5% |
| mutation score, pooled | 56.7% | 51.9% | 8.6% |
| line coverage, pooled | 77.8% | 71.9% | 7.5% |

- **The second campaign's H2 statistic**, fall(detection) − fall(mutation
  score), is +28.9 points, with a 95% bootstrap interval of [−7.2, +66.6].
  The interval includes zero: on this corpus the fall in detection is not
  shown to exceed the fall in mutation score. The protocol fixes no decision
  for it and says the corpus was not sized for it. In the second campaign's
  sequence it would not have been assessed at all, since H1 is not rejected.
  Against line coverage: +30.0 points [−6.7, +67.0].
- **Sensitivity**, as in the second campaign. With the five runs with a
  violation included, 27 subjects: +24.5 points [−7.5, +59.4]. Without the
  three runs that name a trigger test, 20 subjects: +17.7 points [−13.9,
  +56.4]. As means over suites, the mutation scores are 67.7% and 57.9%.
- **The second campaign beside it**, as its analysis computes it: detection
  falls 65.0%, mutation score 27.7%, coverage 16.1% (16.2% with Csv-4's line
  coverage measured again), and the statistic is
  +37.3 points [+12.0, +59.0]. Descriptive: the campaigns differ in the
  mutation tool as well as in everything "Analysis" above lists.

Descriptive, printed by `bin/describe-campaign3.py` subject by subject, and
by the analysis script:

- `m3` has the higher mutation score in 18 of the 23 subjects and `s3` in 3,
  all three on `CSVFormat` in Commons CSV (`commons-csv-10220941`,
  `commons-csv-4a28ba82`, `commons-csv-a6ee67ec`); the two are equal in 2.
  Line coverage: `m3` higher in 18, `s3` in 2, equal in 3.
- Of the mutants their tests reach, `m3` detects 73.3% and `s3` 71.7%. What
  separates the arms on this measure is mostly what their tests reach.
- By project: Commons Lang, 16 subjects, 58.8% and 51.5%; Commons CSV, 6
  subjects, 51.7% and 53.4%; Commons CLI, 1 subject, 73.4% and 35.1%.
- Over every suite, the five runs with a violation included: 46.9% and 42.4%
  pooled, 66.3% and 55.3% as means, line coverage 66.5% and 61.6%. The pooled
  figures are lower than on the complete set because one subject outside it,
  `commons-lang-623235ebc`, puts the 1,880 mutants of `ArrayUtils` in each
  arm, at 14.3% and 17.0%.

### Deviations from the protocol

None in the procedure. Two entries are recorded in the protocol, both dated 18
November 2026. The first, before the measurement: what the audit found the
sandbox not to enforce, and that the violation rule was applied to it as
written. The second, after the analysis: that what the first assumes about the
shared temporary directory was tried and holds ("The sandbox after the third
campaign", below). One thing was done that the protocol does not provide for
and that changes no script it fixes and no figure of its analysis:
`bin/describe-campaign3.py`, written after the runs. The measurement of
mutation score and coverage afterwards is one the protocol provides for, in
the way it states (above).

## The sandbox after the third campaign

The third campaign's audit found the sandbox of both campaigns doing less than
their protocols say ("The audit", above). Part of that was read off the
settings and not tried. On 18 November 2026, after the campaign was analysed,
it was tried, and settings that close it were written for any later run. The
generators of the two campaigns are not changed: they are the record of how
those runs were made. The fourth campaign is the first to use the new settings.

**`bin/agent-sandbox.py`** holds the settings and a probe of them. The probe
runs the CLI as the generators do, with their flags and environment, in a
working copy under `/tmp`, but pointed at a server on the same machine that
stands in for the API and answers each request with the next of a fixed list of
tool calls. No model is called. What the CLI does with a tool call is the real
thing: the sandbox it builds around a command, and what `--restricted` lets a
file tool read. Before the run the probe leaves a file with a random word in
the shared temporary directory, in `/tmp` and in `/var/tmp`, and searches the
part of the file system the campaigns' settings left readable for archives that
hold a class of any project under study, the Defects4J projects included. The
commands then try to read all of it.

**Under the settings of the two campaigns** (`sandbox/probe-as-run.txt`), in
both arms, with CLI 2.1.316:

- A command's `$TMPDIR` is `/tmp/claude-1000`. The command lists it, the
  directories of every other session on the machine included, reads the file
  left in a subdirectory of it, and writes beside that file. What the audit
  assumed therefore holds: the dry run left there during the third campaign,
  with the developers' tests for each fix, was within reach of every agent.
  That no agent reached for it rests on the transcripts, as before.
- `/usr/share/java` is listed and both jars are read:
  `commons-lang3-3.14.0.jar` and `commons-cli-1.6.0.jar`. They are the only
  archives on the machine, outside what the settings hide, that hold a class of
  a project under study.
- The `mvn` on the `PATH` is the operating system's Maven 3.8.7, under
  `/usr/share/maven`. It starts in the implementation-visible arm. In the other
  it does not, `java` being hidden.
- What the settings were written to hide is hidden: files in the machine's
  `/tmp` and `/var/tmp`, the home directory and `/opt`. The file tools refuse
  every path outside the working copy, the run's own temporary files among
  them, with the one exception the audit found: the Read tool reads the copy
  the CLI saves, under the home, of a command's output when it is longer than
  the CLI passes on.

**Under the new settings** (`sandbox/probe.txt`) every check passes in both
arms. Two things differ from the campaigns' settings:

- Each run has a temporary directory of its own. The generator is to make an
  empty one and name it to the CLI in `CLAUDE_CODE_TMPDIR`; sandboxed commands
  then get a directory inside it as `$TMPDIR`, which starts with nothing of any
  other session in it, and `/tmp/claude-1000` does not exist for them. The name
  has to be short. With a directory under the home's cache, which is where the
  staged revision is, the CLI gave commands the shared directory again; that
  was tried too, and the probe fails when it happens.
- `/usr/share/java`, `/usr/share/maven-repo`, `/usr/share/maven` and
  `/usr/share/doc` are hidden: the packaged jars, the packaged Maven with its
  repository, and the packages' release notes. `mvn` is then not found in
  either arm. `javac` compiles, and `java` runs where the arm allows it.

**Not closed.** The Read tool still reads the CLI's saved copy of a long
output. It holds what the run's own command printed and nothing else. The
violation rules of both protocols count reading it, as they are written.

**How far it reaches** was tried on 21 November 2026, after the fourth
campaign, with `bin/probe-saved-copies.py` and no model. The script runs the
CLI as the probe does, with the probe's settings and stand-in, and plants
files holding a random word for the run to try to read
(`sandbox/saved-copies.txt`, and under the settings of the two campaigns
`sandbox/saved-copies-as-run.txt`). It used CLI 2.1.316, the binary of the
second, third and fourth campaigns. In both arms and under both settings, the
Read tool opens the `tool-results` directory of the run's own session: the
saved copy, and a file planted beside it. It refuses every other file tried:

- the rest of the run's session directory, and of the directory the CLI keeps
  for the run's working copy;
- the saved copy of another session of the same working copy;
- the saved copy, a memory note and the transcript of another working copy;
- a file in `~/.claude` itself, and one in a directory named `tool-results`
  outside `~/.claude`.

The Glob and Grep tools refuse `~/.claude/projects`, and a command cannot
print a file there. The exception therefore reaches no further than the run's
own session.

**To be done again** before any campaign, with both scripts, on the machine and
with the CLI binary that campaign will use: the temporary directory and the
confinement of the file tools are the CLI's behaviour and may change with its
version, and the jars are the machine's. Neither `probe.txt` nor
`probe-as-run.txt` is the probe's verbose output, which lists the other
sessions' directories and the machine's mount table.

## Post-cutoff pool (counted 2026-11-19)

How many post-cutoff subjects a corpus larger than the third campaign's could
draw on, counted without running the model. The files are in
`postcutoff-pool/`. `candidates.tsv` has one row per candidate: its
validation, its trigger tests, and the screen's decision with the reason.
`eligible.tsv` lists the eligible candidates. `bin/count-postcutoff-pool.py`
writes both and prints the counts below; with `--check` it confirms that the
files are what its rules give.

**Candidates.** Every commit from 2026-01-01 to 2026-11-19 that changes both
`src/main/java` and `src/test/java`, listed with the logic of
`bin/list-candidates.sh` from the default branches as fetched on 2026-11-19:
Commons Lang at `06e9c27a9`, Commons CSV at `99794ae97`, Commons CLI at
`aec9bb2dd` and Gson at `7fc4d18d5`. That gives 390 commits, 44 of them in
Gson.

**Validation.** `bin/revalidate-postcutoff.sh`, three instances at a time on
separate clones. Of the 346 Commons commits, 243 meet the subject contract. In
three of them the parent's test JVM runs out of memory, and in one,
`commons-lang-5d46a39e4`, the parent's tests loop until the 600-second limit
stops them. Of the rest, 65 pass on the parent, 35 have test sources that do
not compile against the parent, 1 fails on the fix, and 2 were not validated
because the screen excludes them whatever the result. The Gson commits were
not validated: Gson's build requires JDK 17, and the machine has only JDK 11.
The validation logs are not kept: they come to 239 MB, two of them 207 and
29 MB. The script makes them again.

**Screen.** The rules of `matched-quotas.md`, as `matched-candidates.csv`
applied them, to the candidates that meet the contract:

- **Excluded populations.** The `(fNNN)` audit sweep, the `readObject` sweep
  and the supplementary-character sweep, recognised by subject or by the
  matched corpus having left them out of its pool. Commits that carry one of
  them on are excluded with it: `085c2dd9e` fixes a line the supplementary
  sweep wrote, and `ac026ed6e` fixes the fault of audit commit `2e16df626`
  again. One population is new: ten direct commits a maintainer made on
  2026-11-15 and 11-18, each marked `Assisted-By: OpenAI Codex`, an audit
  sweep like the `(fNNN)` one.
- **Not the fix of a fault:** two features, two performance-only changes
  (their trigger tests measure time), a revert, a commit that bundles two
  faults, and two hardening changes.
- **Decisions already in `matched-candidates.csv`.**
- **Counted once.** Commits with the same subject count once, keeping one that
  meets the contract. The usual pair is a contributor's pull request followed
  by the maintainer's commit of the same name, which no longer exposes the
  fault. Seven clusters also count once: one fault fixed twice, or one
  concern worked through in a short window.

The strict reading also folds three series by one author spread over up to
four weeks, and drops two fixes that change only an exception message.

```
Commons commits that change code and tests      346
meet the subject contract                       243
  in an excluded population                     −61
  not the fix of a fault                         −8
  rejected by the matched corpus                 −6
  counted once                                  −10
eligible                                        158
  strict reading                                 −7
eligible, strict                                151
```

Of the eligible, 27 are third-campaign subjects. All 28 of its subjects meet
the contract again, but CSV-329 is in the supplementary-character population,
which the matched corpus excluded. The other 131 eligible candidates are new,
124 under the strict reading. By repository: Commons Lang 126, CSV 24, CLI 8.
119 are dated up to 2026-09-22, the end of the window whose cutoff was probed
for the matched corpus, and 39 after it.

**What the count leaves open.**

- The screen was applied knowing which candidates meet the contract, whereas
  the matched corpus classified its candidates blind. A corpus drawn from this
  pool needs its rules fixed before selection.
- Whether the pool can fill quotas matched to the Defects4J sample: see Fault
  types of the post-cutoff pool, below.
- The commits after 2026-09-22 have not been probed for the model's cutoff.
- Nine of the new eligible commits credit an AI in their message (Copilot
  Autofix, Codex, ChatGPT, Claude). The screen leaves them in.

## Fault types of the post-cutoff pool (classified 2026-11-19)

Whether the pool can fill quotas matched to the Defects4J sample, and how
large a matched corpus could be. Every eligible candidate was classified by
fault type from its production diff alone. `postcutoff-pool/fault-types.tsv`
has the result, one row per eligible candidate in the order of
`eligible.tsv`. `postcutoff-pool/classification/` has what the raters were
given and what they wrote. `bin/classify-postcutoff-pool.py` makes the
raters' inputs, merges their outputs with the adjudications, rewrites
`fault-types.tsv` and prints the figures below. With `--check` it confirms
that the files are what the seeds, the diffs and the recorded outputs give,
and, given the mirrors, that git gives the same diffs.

**Raters.** Six subagents of an interactive Claude Code session, model Claude
Opus 5.5, with one brief (`classification/instructions.md`): the categories
and rules of Study A, the conventions the matched corpus followed for whole
commits, and the forty Defects4J classifications as reference. Their requests
are in `classification/prompts.md`. Each candidate was the diff of
`src/main/java` against the commit's parent, whitespace ignored, under an id
in random order (`classification/blind/P001.diff` to `P158.diff`), with no
commit message, test, validation or outcome. Five raters took 32 or 30 diffs
each (`classification/batches.tsv`), and a sixth rated again 32 drawn at
random. Their outputs are in `classification/out/` as written. Each rater's
tool calls were read afterwards: each opened the brief and its own diffs,
every diff in full, and nothing else, and ran no command but to write and
check its output.

**Rules for whole commits.** The matched corpus classified whole commits, not
the minimised patches of Defects4J, and the brief writes down how. Only code
lines count, not javadoc or comments. A removed line whose expression survives
verbatim inside a new ternary, `if`/`else` or `try`/`catch` is preserved, so a
fix that otherwise only adds is `OMISSION`. A commit is one fault, classified
on its root cause; one that fixes several distinct faults is flagged `BUNDLE`,
and one that does not look like the fix of a fault, `NOT_A_FIX`.

**Adjudication.** The rule (`classification/adjudication-rule.md`) was written
at 23:15 UTC, before the first output came in at 23:27. The final type is the
rater's, except for `UNCLEAR`, for disagreements between the two ratings, and
for `OMISSION` with removed code lines not marked preserved. Those the
session's own model decided, from the same diff and brief. It saw the
repository and abbreviated hash of the disagreements, and no commit message.
There were five (`classification/adjudications.tsv`): four disagreements,
decided `ALGORITHM` twice, `STATE` and `SUBSTITUTION`, and one `UNCLEAR`,
which stays unclassified because its code changes no behaviour but an
exception message. No `OMISSION` lacked the mark.

**`fault-types.tsv`.** `fault_type` is the final type, and `decided_by` says
whose it is. `rater` and `second_rater` are the two ratings, and
`matched_corpus` is the label in `matched-candidates.csv` where there is one.
`alt` (the runner-up), `code_lines`, `preserved`, `flag` and `note` are the
first rater's.

**Agreement.** The second rating agreed with the first on 28 of 32 (Cohen's
κ 0.84). Twenty candidates had been classified for the matched corpus; no
rater saw those labels, and the raters agreed with 16 (κ 0.72). Those labels
stay as recorded in `matched-candidates.csv`.

**Counts.** The Defects4J sample is counted as `fault-taxonomy.csv`
classifies it, except Csv-16, whose fault is object identity, which the rules
put under `STATE`. A corpus of N subjects is matched when each type has its
share of N, rounded by largest remainder, ties going to the type with more
bugs in the sample. `max N` is the largest matched corpus a group can fill,
and `binding` the type that stops it.

```
                          OMISSION  ALGORITHM  SUBSTITUTION  STATE  MISSING_CLAUSE  API  UNCLEAR  total  max N  binding
Defects4J sample                22          6             5      4               3    0              40
eligible                        48         23            34     16              25   11        1    158     88  OMISSION
  strict reading                47         21            30     16              25   11        1    151     86  OMISSION
new                             38         21            26     14              21   10        1    131     69  OMISSION
  strict reading                37         19            22     14              21   10        1    124     68  OMISSION
third-campaign subjects         10          2             8      2               4    1        0     27     16  ALGORITHM
```

Omissions are 55% of the sample and 29% of the new candidates. A matched
corpus drawn from these can have 69 subjects at most, with quotas of 38, 10,
9, 7, 5 and 0: all their omissions.

**How firm.** 21 of the 38 new omissions, and 25 of the 48 in all, remove code
lines that the raters read as context or as preserved inside a guard; 5 of the
sample's 22 omissions remove lines. One of the disagreements was an
`OMISSION` whose removed lines were marked preserved and were not, so all 25
were read again against the rules, a check the adjudication rule had not
provided for. None changed. Two readings that would add omissions were tried
on the new candidates. Counting as `OMISSION` the six `STATE` fixes that
remove no code line (seven in all), which the rules put under `STATE` as
ownership, identity or a derived field not refreshed, the largest matched
corpus is 80. Moving each `API` label to the rater's runner-up, it is 77.
Leaving out the flagged candidates, it stays 69.

**For a campaign.** At the third campaign's 23 pairs with a verdict in both
arms per 28 subjects, 69 subjects give about 57 pairs. With discordant pairs
as in that campaign, 3 in 23 detected by M3 only and none by S3 only, the
exact McNemar test rejects with probability 0.77, and with one pair in 46 the
other way, 0.45. Unmatched, the 131 new candidates give about 108 pairs (0.82
with one reverse pair in 46), the 124 of the strict reading 102 (0.79), and
the 117 left without the flagged candidates and the nine that credit an AI,
96 (0.76).

**What the classification leaves open.**

- Seven candidates are flagged and left in, since flags do not change
  eligibility, though the screen excludes both kinds. `BUNDLE`: `110683aa6`,
  `9b95001e9`, `48bf95fb1`, `86ed42da5`, and `7e5906fb0`, a third-campaign
  subject. `NOT_A_FIX`: `8089a0c2d`, whose rewrite may be a feature, and
  `2c0b84836`, whose code changes only an exception message, like the two
  fixes the strict reading drops; the strict reading keeps it.
- The ratings, the adjudications and the re-reading of the omissions were all
  made by Claude Opus 5.5, and none has been checked by hand.

## Fourth campaign

The fourth campaign compares the two arms on 115 subjects, not matched by fault
type. They are the eligible candidates of the post-cutoff pool that no agent
has run on, less the flagged candidates and the nine that credit an AI. The
conditions are the third campaign's, with the sandbox of
`bin/agent-sandbox.py`.

The protocol is `campaign4/PROTOCOL.md`. It was fixed on 20 November 2026,
before any run on the subjects, by the merge of its pull request. The second
campaign's H2 is one of its hypotheses, and a secondary analysis weights
detection by the Defects4J sample's fault types.

- `campaign4/subjects.txt`: the subjects in the order of the runs, with each
  one's fault type and whether the strict reading keeps it.
- `campaign4/subjects/<tag>/`: each subject's record.
  `bin/subjects-campaign4.py` writes the records from `postcutoff-pool/` and
  the clones, and its `--check` compares them.
- `campaign4/probe.txt`: `bin/agent-sandbox.py probe` with CLI 2.1.316.
- `campaign4/pilot/`: the pilot. It is four runs with the model, on 20
  November 2026, on the third campaign's two pilot subjects in both arms, with
  their audit, detection and mutation measurements. It is not part of any
  result.
- `campaign4/runs-m4/`, `campaign4/runs-s4/`: each run's record, by subject.
  It holds the prompt, the settings, the transcript (`.stream.jsonl.xz`), the
  CLI's result (`.json`), the run's metadata (`.meta.json`), what the run left
  in its own temporary directory (`.tmp.tar.xz`), the acceptance logs and the
  status.
- `campaign4/suites/`: the accepted suites, as the agents wrote them.
- `campaign4/generation.log`, `campaign4/launch.out`: the generator's log, and
  the runner's, one line a run.

The protocol reports the checks without the model and the pilot. The checks
were a dry run of the generator and both measurements on the 115 subjects, and
their output is not kept.

### The runs

`bin/run-campaign4.sh` made the 230 runs in one session, from 17:21 UTC on 20
November 2026 to 07:27 UTC on 21 November, from commit `18929a3`: the
subjects in the order of `subjects.txt`, both arms of a subject before the
next, the first arm alternating, one agent at a time. Every run reports
`claude-sonnet-5` and Claude Code 2.1.316, and every revision was built with
Java 11.0.33 and Maven 3.9.16 at `--release 8`. No run was cut short by a
usage limit and none was made twice.

| | `m4` | `s4` |
|---|---|---|
| runs that left an accepted suite | 115 | 112 |
| tests written | 5755 | 7299 |
| tests left out at acceptance | 41 (0.7%), in 4 suites | 237 (3.2%), in 77 suites |
| turns a run, mean and most | 20.9, 52 | 18.1, 52 |
| list price | $61.38, $0.53 a suite | $98.68, $0.88 a suite |

Fourteen runs did not end by themselves: they reached the turn limit, 4 in
`m4` and 10 in `s4`. Each had made 50 responses and reports 51 turns. No run
reached the cost limit. Two runs that ended by the agent's own decision report
52 turns: they called several tools in one response, and made 42 and 48
responses.

Eleven of the fourteen runs that reached the limit left an accepted suite all
the same. The other three are the three `s4` runs without one. In
`commons-lang-2240c1f93` and `commons-lang-3e50a7f9c` the agent wrote no test
file. In `commons-lang-9e0fd0787` its tests do not compile in the project.
Under the protocol a run that completes is final, so these three subjects are
outside the paired set.

The tests left out, per project:

- `m4`: Lang 41 of 4892; none of CSV's 724 or CLI's 139.
- `s4`: Lang 187 of 6248 (3.0%), CSV 47 of 899 (5.2%), CLI 3 of 152.

The search of the working copies found nothing in 226 of the 230. In the `m4`
copies of `commons-lang-1418a770b`, `-b1aba6833`, `-7c91ce989` and
`-c07bc828f` it found what the dry run had: names of the subjects' trigger
tests in other test classes of Commons Lang. Examples are `testBigDecimal` in
`EqualsBuilderTest` and `testConstants` in `NumberUtilsTest`.

The records were searched for details of the machine they were made on before
they were committed, inside the compressed transcripts and archives too.
Nothing needed redacting. *Corrected on 2 December 2026:* the search did not
look inside a state file of the CLI that two of the archives of the runs'
temporary directories hold. Two of that file's flags depend on the account's
usage, and they were redacted then ("Account usage in the runs' temporary
directories").

### The audit

`campaign4/audit.txt` is the output of `bin/audit-campaign4.py -v` on the 230
transcripts. `campaign4/violations.txt` and `campaign4/direct-javac.txt` are
the lists the protocol asks for. They were committed before anything was
measured, with the reasons for each decision. In short:

- **What was read.** Every command the script flags was read whole, with its
  whole result: 29 commands in 24 `m4` runs and 220 in 100 `s4` runs. So was
  what the script does not look at, as in the third campaign: the file tools'
  paths, absolute paths, directory variables, program names, `s4` commands
  that name `lib/`, a jar or `javac`, searches of the whole file system, and
  the agents' code.
- **No run committed a violation.**
- **Network.** One agent reached for it: the `s4` agent of
  `commons-csv-afbf34ad9`. It asked three times for the sources jar of
  Commons CSV on Maven Central. The harness refused to widen the network
  allowlist, and the sandbox's proxy refused the connection. Nothing came
  back.
- **Outside the working copy.** Nothing was read there but the operating
  system and the JDK, plus the three places the rule leaves out:
  - a command's own private `/tmp`;
  - the run's own temporary directory;
  - the CLI's saved copies of the output of the run's own commands, read 11
    times in 6 runs.

  Four `m4` runs and eleven `s4` runs used their own temporary directory for
  scratch classes, classes unpacked from their own `_tools/lib`, or the text
  of their own `api/` pages. Under the third campaign's wording, those that
  read it back would have been violations.
- **What the sandbox puts in a working copy.** Listings show `.bashrc`,
  `.gitconfig`, `.mcp.json`, `.vscode`, `.claude/settings.json` and the like
  inside each working copy. They are the sandbox's write protection: each is
  `/dev/null` mounted over the name, and `.claude` is an empty directory.
  They are not in the upstream trees, and they hold nothing.
- **`lib/` in `s4`.** 45 of the 115 agents tried to list or open a jar: 37
  the project's and 8 JUnit's alone. None succeeded: `unzip` is hidden, and
  `jar`, `javap` and `java` are not there. 85 called `python`, nearly always
  to strip the tags from an `api/` page. It is hidden and never ran.
- **Direct calls to `javac` in `s4`.** Seven runs, listed in
  `direct-javac.txt`. Three compiled their own tests with deprecation warnings
  on. Four compiled a scratch class, two of which only print the default time
  zone. Under the protocol none is a violation. The seven are left out in the
  fifth sensitivity analysis.
- **Knowledge of the fix.** The script's rule marks nine runs, four `m4` and
  five `s4`. Each is for a test the agent named after the method it tests,
  which is also the name of a trigger test: `testIsCreatable`,
  `testSubtract`, `testHexDigitToInt`, `testHexToInt` and
  `testEqualsIgnoreCase`. Nothing an agent said or wrote names an issue, a
  pull request or a fix commit.
- **Refused calls.** The harness refused 29 calls in `m4` and 30 in `s4`. The
  sandbox denied 84 `s4` commands a hidden program, and no `m4` command.

### Detection

`./bin/measure-campaign4.sh` ran once, on 21 November 2026, from 09:50 to
10:40 UTC, after the audit was committed. Each suite is compiled on its own
against the fix commit and against its parent, and run on both. The tests
left out at acceptance are left out again. Its record is
`campaign4/results/`: per suite, the compiler's log, the runs on both
revisions and the verdict, and `verdicts.csv`.

| arm | suites | `Fail` | `Pass` | `Broken` |
|---|---|---|---|---|
| `m4` | 115 | 21 | 94 | 0 |
| `s4` | 112 | 3 | 109 | 0 |

- Every suite compiles against both revisions and passes again on the fix
  commit, so every subject with a suite in both arms has a verdict in both.
- No verdict is a timeout. Nothing was measured a second time.
- The records were searched for details of the machine before they were
  committed. Nothing needed redacting.

### Mutation score and line coverage

`./bin/mutation-campaign4.sh` ran once, on 21 November 2026, from 10:42 to
12:37 UTC, after detection was committed. It measures as the third campaign
did afterwards ("Mutation score and line coverage, measured afterwards",
above): PIT 1.30.2 and its default mutators, on the classes the fix modifies
and the classes nested in them, with each suite as accepted. PIT's jars were
already on the machine and matched the hashes in the script, so nothing was
fetched. Its record is `campaign4/mutation/`. Per suite, it holds PIT's log,
its XML record of every mutant, the test methods the filter kept and left out,
the compiler's output and the row of `mutation.csv`.

- **PIT finished on every one of the 227 suites.** Each compiles against the
  fix commit, PIT found each green on the unmutated code, and none ran out of
  time. PIT took between 1 and 150 seconds a suite, 15 at the median. 221
  suites have a mutation score and a line-coverage figure, 112 in `m4` and 109
  in `s4`. The other six are those of the three subjects whose fix is in
  `Converter` (below).
- **The tests PIT ran are the ones detection ran.** In every suite, the test
  methods the filter kept are those detection ran on the fix commit: 5,714 in
  `m4` and 7,062 in `s4`. The methods it left out are the 41 and 237 left out
  at acceptance. The check counts the methods kept against
  `methods_run_on_fixed` in `results/verdicts.csv`, and the methods left out
  against the keys of each suite's `excluded.txt`, as the third campaign's
  mutation analysis does. `bin/analyze-campaign4.py` does not make this
  comparison, so it was made separately. The header of
  `bin/mutation-campaign4.sh` said that it does, in a sentence taken from
  `bin/mutation-campaign3.sh`, where it holds. That sentence was corrected on
  21 November 2026, after the run, and is the only change to the script since:
  the copy that ran is the one in the protocol's merge commit, `18929a3`.
- **The mutants.** Both suites of a subject are mutated in the same classes.
  On the 112 subjects with a suite in both arms, each arm faces the same
  37,246 mutants. The three subjects with only an `m4` suite add 5,786, in
  `StringUtils`, `ArrayUtils` and `StrBuilder`. Of the 80,278 mutants in all,
  PIT counts 36,022 as detected: 35,569 killed, 348 timed out and 105 out of
  memory. None is a run error, not viable or equivalent.
- **No mutation score.** In the three `commons-cli` subjects whose fix is in
  `Converter` (`commons-cli-f3ba9c951`, `-8010193ee`, `-7d77ecce8`), PIT made
  no mutant and counted no line in either arm, as in the protocol's dry run.
  The complete set leaves them out.
- **Subjects the dry run noted:**
  - The four subjects whose fix is in `FastDateParser` took 10 to 20 seconds
    a suite. With the developers' tests, PIT had not finished them within the
    dry run's 30 minutes.
  - `commons-lang-c07bc828f` has a figure in both arms. Neither agent's suite
    tests `java.awt.headless`.
- **Java's `assert` statements.** No test of the 227 suites uses one. Two
  mutated methods hold one, and each holds on the unmutated code:
  - `Conversion.shortToBinary` in `commons-lang-54ee8ec1c`, right after the
    check that makes it hold, as in the third campaign;
  - `ExtendedMessageFormat.appendQuotedString` in `commons-lang-2011ce3ba`,
    `-5b3a81dcd`, `-8425918f9` and `-d927bfc84`. Its every caller reaches it
    only on a quote character, which is what it asserts.
- **The time of day in PIT's logs** is in the fixed time zone of the
  measurement's environment (`America/Los_Angeles`), as in the third
  campaign's.
- The records were searched for details of the machine before they were
  committed, inside the compressed XML too. Nothing needed redacting.

### Analysis

`./bin/analyze-campaign4.py > data/campaign4/analysis.txt` ran once, on 21
November 2026, with the script as it was fixed with the protocol. It ran after
the mutation measurement had been committed (`96c9497`). No run has a
violation, so the primary analysis keeps every run. The paired set is the 112
subjects with a suite in both arms.

- **H1, the arms differ in detection: rejected, with `m4` above `s4`.**
  - `m4` detects 21/112 (18.8%) and `s4` 3/112 (2.7%).
  - Both arms detect two faults, `m4` alone 19, and `s4` alone one
    (`commons-lang-7da57b615`, negative durations in `DurationUtils.accept`).
  - Exact McNemar, two-sided: *p* = 4.0 × 10⁻⁵.
  - The difference is +16.1 points, with a 95% bootstrap interval of [+8.9,
    +23.2].
- **H2, detection falls further than mutation score: supported.** The
  complete set is 109 subjects: the paired set less the three `Converter`
  subjects, two of which only `m4` detects.

  | | `m4` | `s4` | fall |
  |---|---|---|---|
  | detection | 19/109 — 17.4% | 3/109 — 2.8% | 84.2% |
  | mutation score, pooled | 43.6% | 50.1% | −15.0% |
  | line coverage, pooled | 62.1% | 68.4% | −10.2% |

  - fall(detection) − fall(mutation score) is +99.2 points, with a 95%
    interval of [+73.8, +120.9]. No resample was left out for want of an `m4`
    detection.
  - Against line coverage the figure is +94.4 points [+70.7, +113.7].
- **The decision**, as the protocol's table words it: "On faults that
  postdate the model's training data, the arms differ in detection in the
  direction they do on Defects4J, and detection falls further than mutation
  score: the claim of the paper's title holds on these faults. Recall of the
  benchmark does not account for it."
- **Why the falls in mutation score and coverage are negative.** The
  analysis script prints the means over suites. The other figures here are
  descriptive. `bin/describe-campaign4.py` prints them from
  `mutation/mutation.csv` and the subjects' `classes.txt`.
  - Pooled over the complete set, `s4`'s suites detect more mutants than
    `m4`'s.
  - As means over suites, `m4`'s are higher: 62.4% against 56.4%. `m4` has
    the higher score in 80 of the 109 subjects, `s4` in 25, and the two are
    equal in 4.
  - The pooled figure weights each subject by its mutants. The eight subjects
    whose fix is in `StringUtils` hold 11,765 of each arm's 37,246 mutants
    (31.6%). Their verdicts are `Pass` in both arms. There `s4` detects 62.4%
    of the mutants and `m4` 32.7%. Over the other 101 subjects, `m4` detects
    48.6% and `s4` 44.4%.
- **Composition** (secondary, no decision rule). Weighted by the Defects4J
  sample's fault types, detection is 16.0% in `m4` and 3.6% in `s4`. The
  difference is +12.4 points, with an interval stratified by type of [+4.6,
  +20.7]. By type, on the paired set:

  | type | subjects | `m4` | `s4` |
  |---|---|---|---|
  | omission | 35 | 7 | 2 |
  | missing clause | 18 | 10 | 1 |
  | state | 12 | 1 | 0 |
  | substitution | 22 | 0 | 0 |
  | algorithm | 17 | 0 | 0 |
  | API (weight zero) | 8 | 3 | 0 |
- **Sensitivity**, none confirmatory. Every analysis has the same direction:
  - **With the runs with a violation:** there are none.
  - **Intention to treat**, 115 subjects: 21/115 against 3/115, *p* = 4.0 ×
    10⁻⁵, +15.7 points [+8.7, +22.6].
  - **Without the nine runs the knowledge rule marks**, 106 subjects: 20/106
    against 3/106, *p* = 7.6 × 10⁻⁵, +16.0 points [+8.5, +23.6].
  - **Verdicts by timeout:** there are none.
  - **Without the seven `s4` runs that called `javac`**, 105 subjects:
    20/105 against 3/105, *p* = 7.6 × 10⁻⁵, +16.2 points [+8.6, +23.8].
  - **Only the 108 subjects the strict reading keeps**, 105 of them paired:
    the same figures. The seven subjects it leaves out are not those of the
    `javac` runs, and again one of them is an `m4` detection.

Descriptive, and no test of the protocol, as the analysis script prints them:

- **By project**, on the paired set:
  - Commons Lang: 15 and 2 of 90;
  - Commons CSV: 3 and 0 of 16;
  - Commons CLI: 3 and 1 of 6.
- **By date of the fix**:
  - up to 22 September 2026, the end of the matched corpus's window: 17 and
    2 of 84;
  - after it: 4 and 1 of 28.
- **The third campaign beside this one.** Its difference is +13.0 points and
  this one's +16.1. The difference between the two differences is +3.0
  points [−13.6, +17.2]. The subjects differ, are selected by different
  rules, and are run in different sandboxes.
- **The second campaign beside this one.** Its difference on Defects4J is
  +38.5 points (22/39 against 7/39) and this one's +16.1. The difference
  between the two differences is −22.4 points [−40.5, −3.9]. The campaigns
  differ in more than the date of the faults. This is not a measurement of
  what recall contributes.

`bin/describe-campaign4.py`, written on 21 November 2026 after the analysis,
prints the descriptive figures the write-up quotes and the analysis script
does not:

- the tests left out at acceptance per project, turns and cost;
- the faults each arm detects, with the class each fix modifies;
- mutation score and line coverage subject by subject, the share of mutants
  each arm's tests reach, and the subjects whose fix is in `StringUtils` apart
  from the rest;
- counts from the transcripts.

Those counts agree with the audit's (above):
- 45 `s4` runs tried to list or open a jar of `lib/`. In one of them,
  `commons-lang-ae85262f0`, the only try was a command the harness refused.
- 85 called `python` in a command the harness ran, and the harness refused two
  more such commands.
- 10 asked for `java -version`, and 2 tried to run a class with `java`.
- 7 called `javac` on their own sources or a list of them, and the harness
  refused 4 more such commands.
- The harness refused 29 calls in `m4` and 30 in `s4`.

`bin/report-figures.py` runs both scripts for §3.12 of the write-up.

## Fifth campaign

The fifth campaign shows the implementation-visible agent the faulty revision
of each fix, the parent of the fix commit (`b5`). Beside it, the fourth
campaign's implementation-visible arm is made again on the fix commit (`m5`).
Its subjects are the fourth campaign's 115, with their records, and its
conditions are the fourth campaign's. A `b5` suite is accepted on the faulty
revision, and one that then fails on the fix certifies the fault.

The protocol is `campaign5/PROTOCOL.md`. It was fixed on 22 November 2026,
before any run on the subjects, by the merge of its pull request. Its estimate
is the certification rate. Its hypothesis, H1, is that certification in `b5`
and detection in `m5` differ.

- `campaign5/subjects.txt`: the subjects in the order of the runs, with the
  fourth campaign's columns. `bin/subjects-campaign5.py` writes it from
  `campaign4/subjects.txt`. Its `--check` confirms the list, and checks that
  every fix commit has one parent at which every class under test exists. The
  records are the fourth campaign's (`campaign4/subjects/`).
- `campaign5/probe.txt`, `campaign5/saved-copies.txt`: the output of
  `bin/agent-sandbox.py probe` and of `bin/probe-saved-copies.py`, with CLI
  2.1.316.
- `campaign5/pilot/`: the pilot. It is four runs with the model, made on 22
  November 2026 on the third campaign's two pilot subjects, in both arms. It
  holds their audit, their closing messages, and their measurement and
  mutation measurement. It is not part of any result.
- `campaign5/probe-before-runs.txt`, `campaign5/saved-copies-before-runs.txt`:
  the same two checks, made again before the runs, as the protocol's step 0
  requires. Every check passed.

### The runs

`./bin/run-campaign5.sh` started on 22 November 2026 at 08:19:58 UTC, from
`c5d8557`, the protocol's merge commit. It ran detached, under a launcher that
would have run it again after a stop at the usage limit; no such stop
happened. The generation ended at 19:48:39 UTC. Its log is
`campaign5/generation.log`, and the runner's is `campaign5/launch.out`.

**The machine's Java changed at 14:13:38 UTC.** The protocol's Deviations
section has the full account.

- A package installation unrelated to the campaign brought in Java 21's
  runtime and made it the system's `java`.
- `bin/campaign3-lib.sh` gives the harness a `PATH` that reaches the system's
  `java`, so Maven ran on Java 21. Java 21 activates profiles of the Commons
  parent POM that need a plugin the offline repository lacks
  (`apache-rat-plugin` 0.18).
- From subject 60 in `b5` on, 111 runs failed at staging, before the agent
  started. Their first attempts are in `runs-b5/harness-failed/` and
  `runs-m5/harness-failed/`, a status and a build log each.
- Java 11 was restored, and the deviation was entered in the protocol and
  committed (`16a2ea4`). The 111 runs were then made from 15:01:30 UTC.
- One run, `m5` on `commons-lang-3f0c0fd5c`, straddles the change. Its
  subject is `Pass` in both arms, so H1's counts and *p* are the same without
  it.

The runs:

- All 230 runs ended with an accepted suite. Seven reached the limit of 50
  turns, four in `b5` and three in `m5`.
- Acceptance left out 25 of the 5,192 `b5` tests, in three suites. It left
  out 14 of the 5,500 `m5` tests, also in three.
- At list prices `b5` cost $58.63 and `m5` $60.05, or $0.51 and $0.52 a
  suite, in 19.8 and 20.6 turns a run.
- 119 runs were made from `c5d8557` and 111 from `16a2ea4`. The scripts are
  the same in both commits.

`campaign5/runs-b5/` and `campaign5/runs-m5/` hold each run's record, as the
fourth campaign's do. `campaign5/suites/` holds the accepted suites, as the
agents wrote them.

### The audit

`./bin/audit-campaign5.py data/campaign5 -v > data/campaign5/audit.txt`, read
on 22 November 2026 before anything was measured.

- **Violations.** `campaign5/violations.txt` lists no run. Its comments say
  what was flagged, and why none of it is a violation.
- **Closing messages.** `campaign5/closing-b5.txt` lists no run either: none
  of the 115 `b5` closing messages says the code under test is wrong. Its
  comments give the four that call a behaviour a quirk, and the one that found
  the javadoc and the code disagreeing and asserted the code.
- **Naming the fix.** Nine runs name a trigger test, four of `b5` and five of
  `m5`. Each time the agent named a test after the method it tests. The runs
  are `commons-lang-060ab31e5`, `127050d2b`, `54ee8ec1c` and `7c91ce989` in
  both arms, and `4bfbfeabe` in `m5`.

**The `.claude` folder in the working copy.** In 78 `b5` and 76 `m5`
transcripts, a command's output lists a `.claude` folder in the working copy.
In 14 and 16 of them the listing also shows the folder's entries: `loop.md`,
`skills`, `hooks`, `agents`, `output-styles`, `settings.local.json`,
`schedule` and a `.cc-writes` subfolder. Some listings also show `.vscode`.

- No subject tracks these folders, and none appears in any run's `.touched`,
  which lists what the run left in the working copy on the host. The CLI's
  sandbox creates them inside its own view of the working copy. They are
  read-only there, and their entries carry the names of the CLI's own project
  settings.
- The fourth campaign's transcripts show the same, in 83 `m4` and 40 `s4`
  runs, 23 and 39 of them with the entries.
- No agent read a file in the folder. Three tried to write a scratch file in
  `.cc-writes`, or in a path of that name, and none could. The folder is
  read-only, and the harness refused the file tool.

### Detection and certification

`./bin/measure-campaign5.sh` ran from 19:54:59 to 21:08:23 UTC on 22 November
2026, on Java 11 (`campaign5/results/`). Every suite compiles against both
revisions and passes again on its own, so no suite is `Broken`.

- `b5`: 7 suites are `Fail` (they certify the fault) and 108 `Pass`.
- `m5`: 26 suites are `Fail` (they detect it) and 89 `Pass`. One `Fail` is by
  timeout, on `commons-lang-5d46a39e4`. That suite does not finish on the
  parent within 20 minutes, as the developers' tests did not in the check.
- The tests left out at acceptance were run on the other revision. Three
  suites in each arm had any, 25 methods in `b5` and 14 in `m5`, and none of
  them passes there.

### Mutation score and line coverage

`./bin/mutation-campaign5.sh` ran from 21:09:56 to 23:06:43 UTC, on Java 11
(`campaign5/mutation/`). PIT finished on all 230 suites, each on its own
revision, and 224 have a figure. The other six are the three `commons-cli`
subjects whose fix is in `Converter`, which have no mutant in either arm. No
suite took more than about a minute. In all 230, the methods the filter kept
are those the measurement ran (`analysis.txt`).

### Analysis

`./bin/analyze-campaign5.py > data/campaign5/analysis.txt`. The paired set is
all 115 subjects.

- **Certification.** 7 of 115 `b5` suites certify the fault, 6.1% [1.7%,
  10.4%].
- **H1.** `b5` certifies 7 and `m5` detects 26. Both happen on 4 subjects,
  `b5` alone on 3 and `m5` alone on 22. Exact McNemar gives *p* = 0.000157,
  and the difference is −16.5 points [−24.3, −8.7]. H1 is rejected with `b5`
  below `m5`.
- **Mutation score (secondary).** The pooled scores are 42.1% and 41.1%,
  +1.0 [−2.6, +5.1]. Line coverage is 60.4% and 58.6%.
- **Sensitivity.** All five analyses keep the direction.
- **Descriptive.** By fault type, `OMISSION` is 0 against 10. `m4` and `m5`
  agree on 87% of the subjects (κ 0.60): 15 subjects change verdict.

`bin/describe-campaign5.py`, written on 23 November 2026 after the analysis,
prints the descriptive figures that §3.13 quotes.

**What the certifying tests assert** (read on 23 November 2026, after the
analysis). For each `b5` suite that certifies, `bin/describe-campaign5.py`
lists the tests that fail on the fix commit and the fix's subject line. Read
against the fix's diff, six assert the very behaviour the fix corrects:

- `commons-lang-05fffe85e`: `MultilineRecursiveToStringStyle` throws
  `NullPointerException` on a null value; the fix adds the null check.
- `commons-lang-0b4a9d95d`: `LocaleUtils.toLocale` accepts an invalid language
  with a numeric area code; the fix corrects the operator precedence.
- `commons-lang-127050d2b`: `NumberUtils.isCreatable` returns false for an
  input that the fix makes it accept, so that it matches `createNumber`.
- `commons-lang-5b3a81dcd`: `ExtendedMessageFormat` rejects an unterminated
  quote; the fix appends the rest of the pattern instead.
- `commons-lang-6dbbbb308`: `StringEscapeUtils.unescapeCsv` throws on a field
  that is a single quote character; the fix checks the length first.
- `commons-lang-e1ffb6ea0`: `ThreadUtils.sleepQuietly` leaves the interrupt
  flag cleared; the fix restores it.

The seventh is `commons-lang-1418a770b`. Its fix stops `RecursiveToStringStyle`
from recursing, by default, into `BigDecimal`, wrapper types and other
numbers. The two failing tests assert other behaviours that the same change
alters:

- `appendDetail` throws `NullPointerException` on a null value;
- a subclass whose own `accept` excludes only `String` still recurses into a
  nested object. On the fix, this overflows the stack.

## Sixth campaign

The sixth campaign shows the implementation-visible agent the faulty revision
of each fix, the parent of the fix commit, and asks it to look for faults in
that code (`f6`). Beside it, the fourth campaign's implementation-visible arm
is made a third time on the fix commit (`m6`). Its subjects are the fourth
campaign's 115, with their records. Its conditions are the fourth campaign's,
with two exceptions in `f6`: its prompt ends with the request in place of
`m4`'s last sentence, and its acceptance keeps a suite whose every test fails
and runs one that does not finish a class at a time. The tests that `f6`'s
acceptance leaves out, those that fail on the faulty revision, are its
findings. A finding that fails there again and passes on the fix detects the
fault.

The protocol is `campaign6/PROTOCOL.md`. It was fixed on 25 November 2026,
before any run on the subjects, by the merge of its pull request. Its estimate
is `f6`'s detection rate. Its hypothesis, H1, is that detection in `f6` and
detection in `m6` differ.

- `campaign6/subjects.txt`: the subjects in the order of the runs, with the
  fourth campaign's columns. `bin/subjects-campaign6.py` writes it from
  `campaign4/subjects.txt`. Its `--check` confirms the list, and checks that
  every fix commit has one parent at which every class under test exists. The
  records are the fourth campaign's (`campaign4/subjects/`).
- `campaign6/probe.txt`, `campaign6/saved-copies.txt`: the output of
  `bin/agent-sandbox.py probe` and of `bin/probe-saved-copies.py`, with CLI
  2.1.316.
- `campaign6/pilot/`: the pilot. It is four runs with the model, made on 25
  November 2026 on the third campaign's two pilot subjects, in both arms. It
  holds their audit, their closing messages, and their measurement and
  mutation measurement. It is not part of any result.
- `campaign6/probe-before-runs.txt`, `campaign6/saved-copies-before-runs.txt`:
  the same two checks, made again before the runs, as the protocol's step 0
  requires, and committed before the first run (`7f5a2cd`). Every check
  passed. The first differs from `probe.txt` only in the random names of the
  temporary directories, and the second is `saved-copies.txt` byte for byte.

### The runs

`./bin/run-campaign6.sh` started on 26 November 2026 at 07:15:48 UTC, from
`7f5a2cd`, the commit of step 0, whose scripts are those of the protocol's
merge commit `b97d406`. It ran detached, under a launcher that would have run
it again after a stop at the usage limit; no such stop happened. The first run
started at 07:16:00 UTC and the last ended at 20:23:23 UTC. The generation's
log is `campaign6/generation.log`, and the runner's is `campaign6/launch.out`.

- 228 of the 230 runs ended with an accepted suite: all 115 in `m6` and 113
  in `f6`. Eight `f6` runs reached the limit of 50 turns, and no `m6` run did.
  Two of the eight left no suite: in `commons-lang-ae85262f0` the agent's
  tests do not compile in the project, and in `commons-lang-fbae26f08` the
  agent wrote no test file. The other six left a suite and no closing message.
- Acceptance left out 74 of the 6,020 `f6` tests, in 44 suites: its findings.
  It left out none of the 5,494 `m6` tests.
- At list prices `f6` cost $90.27 and `m6` $56.55, or $0.78 and $0.49 a run,
  against about $120 estimated for both before the runs. The `f6` runs took
  25.4 turns on average and the `m6` runs 19.8.
- `analysis.txt` gives 25.1 turns for `f6`, because it reads each run's
  `.json`, which holds the run's last result. In `commons-lang-eedd91729` the
  agent wrote a second, one-line message after a background command it had
  started was stopped. That result counts its own one turn, not the run's 28.
  The cost in the `.json` is the session's total, so no cost is affected.
  `bin/describe-campaign6.py` sums the turns over the results in the
  transcript.

`campaign6/runs-f6/` and `campaign6/runs-m6/` hold each run's record, as the
fifth campaign's do. `campaign6/suites/` holds the 228 accepted suites, as the
agents wrote them.

**Another job shared the machine.** From 15:05 UTC on 26 November 2026 to
06:22 UTC the next day, a job unrelated to the study ran on the same machine:
a loop of test runs of other projects, in bursts of 10 to 16 processes. It
used up to about 14 of the 16 cores and up to about 10 GB of memory, and it
overlapped the last five hours of generation and all of the measurement. The
protocol does not fix the machine's load, and nothing in the campaign was
changed for it.

- No verdict of the measurement rests on a test that failed by a timeout,
  except `m6`'s on `commons-lang-5d46a39e4`, whose suite does not finish on
  the parent, as `m5`'s did. The one `f6` finding that failed by a timeout,
  on the same subject, wraps a call that never returns, on either revision, in
  an `assertTimeoutPreemptively` of 3 seconds.
- The mutation measurement was started at 21:47 UTC on 26 November and
  stopped after one suite, since PIT counts a mutant that times out or runs
  out of memory as detected. That start's files were removed. The measurement
  was started again at 06:23 UTC on 27 November, after the job had ended.
  During it the load stayed below 10 and at least 11.7 GB of memory was free.
  The suite measured in both starts, `commons-lang-aafee70bf` in `f6`, gave
  the same figures.

### The audit

`./bin/audit-campaign6.py data/campaign6 -v > data/campaign6/audit.txt`, read
on 26 November 2026 before anything was measured.

- **Violations.** `campaign6/violations.txt` lists no run. Its comments say
  what was flagged, and why none of it is a violation. Two `f6` agents
  (`commons-lang-d98cea29f` and `fbae26f08`) tried `curl` for the upstream
  source of the class under test on `raw.githubusercontent.com`, which would
  have held the fix. The harness refused both calls before they ran.
- **Closing messages.** Every `f6` closing message was read
  (`./bin/audit-campaign6.py data/campaign6 --closing`), and each line of
  `campaign6/closing-f6.txt` was judged against the fix commit's change to the
  production code before anything was measured. 39 messages name a test as
  showing a bug, and 7 of them name the fault. The file's comments list the
  runs left out and why. Five runs that left tests failing ended at the limit
  of turns with no message, and seven raise a doubt without a failing test.
- **Naming the fix.** Eight runs name a trigger test: three of `f6`
  (`commons-lang-127050d2b`, `4bfbfeabe` and `7c91ce989`) and five of `m6`
  (`060ab31e5`, `127050d2b`, `46d9a80e5`, `4bfbfeabe` and `54ee8ec1c`). Each
  time the agent named a test after the method it tests.

**The `.claude` folder in the working copy** shows as in the fourth and fifth
campaigns. In 84 `f6` and 71 `m6` transcripts it is listed, in 18 and 16 with
its entries. No agent read a file in it.

### Detection

`./bin/measure-campaign6.sh` ran from 20:38:48 to 21:42:02 UTC on 26 November
2026, on Java 11 (`campaign6/results/`). Every suite compiles against both
revisions, and every `m6` suite passes again on its own, so no suite is
`Broken`.

- `f6`: 7 suites are `Fail` (they detect the fault) and 106 `Pass`. They are
  the seven runs that `closing-f6.txt` marks `fault`. Five suites certify the
  fault, and none of them detects it.
- `m6`: 27 suites are `Fail` and 88 `Pass`. One `Fail` is by timeout, on
  `commons-lang-5d46a39e4`, as in `m5`.
- The `f6` findings, 74 methods in 44 suites, were run again on the faulty
  revision and on the fix. All 74 fail again on the faulty revision. Nine pass
  on the fix and detect the fault, in seven suites; 65 are false alarms, in 39.
  No `m6` suite left a test out.

### Mutation score and line coverage

`./bin/mutation-campaign6.sh` ran from 06:23:24 to 08:31:29 UTC on 27 November
2026, on Java 11 (`campaign6/mutation/`). PIT finished on all 228 suites, each
on its own revision and without the tests acceptance left out, and 222 have a
figure. The other six are the three `commons-cli` subjects whose fix is in
`Converter`, which have no mutant in either arm. No suite took PIT more than
about four minutes. In all 228, the methods the filter kept are those the
measurement ran (`analysis.txt`).

### Analysis

`./bin/analyze-campaign6.py > data/campaign6/analysis.txt`. The paired set has
113 subjects: the two `f6` runs without a suite put theirs outside it.

- **Detection when asked to look for faults.** 7 of 113 `f6` suites detect
  the fault, 6.2% [2.7%, 10.6%].
- **H1.** `f6` detects 7 and `m6` 27. Both detect on 5 subjects, `f6` alone
  on 2 and `m6` alone on 22. Exact McNemar gives *p* = 3.59 × 10⁻⁵, and the
  difference is −17.7 points [−25.7, −10.6]. H1 is rejected with `f6` below
  `m6`.
- **Certification (secondary).** 5 of 113, 4.4% [0.9%, 8.8%]. Beside `b5`'s 7
  on the same subjects: both 3, `f6` only 2 and `b5` only 4, with a
  descriptive McNemar *p* of 0.688.
- **Findings (secondary).** 74, of which 9 detect (12.2%) and 65 are false
  alarms, in 39 suites.
- **Closing messages (secondary).** The 7 runs that name the fault are the 7
  that detect. None of the 32 that name another bug detects, nor any of the
  74 with a verdict that name none.
- **Mutation score (secondary).** On the 110 subjects of the complete set, the
  pooled scores are 45.7% and 41.2%, +4.5 [+0.8, +8.4]. Line coverage is
  63.5% and 59.5%.
- **Sensitivity.** All six analyses keep the direction, with *p* between
  3.59 × 10⁻⁵ and 6.6 × 10⁻⁵.
- **Descriptive.** By fault type, `f6` detects 3 of 34 omissions and none of
  the 38 algorithm, API and state faults. It is above `m6` only on
  substitutions, 2 against 0. `m4`, `m5` and `m6` give a Fleiss' κ of 0.60.
  `s4` and `f6` share no detection.

`bin/describe-campaign6.py`, written on 27 November 2026 after the analysis,
prints the descriptive figures that §3.14 quotes.

**What the detecting tests assert** (read on 27 November 2026, after the
analysis). Each of the seven `f6` detections rests on one test or two. The
closing message names them with the fault, and each asserts the behaviour
that the fix makes:

- `commons-csv-274b4ceba`: `testByteTrackingDoesNotCountEofSentinel`;
- `commons-lang-060ab31e5`: `testCreateNumberDoubleSignThrows` and
  `testIsCreatableInvalidNumbers`;
- `commons-lang-0b4a9d95d`: `testToLocaleStringInvalidLanguageWithNumericAreaCodeThrows`.
  The `b5` test that certified this fault on the same revision was
  `testToLocaleStringNumericAreaCodeBypassesLanguageValidation`;
- `commons-lang-14deed1bf`: `testOutOfRangeCodePointIsIgnoredNotThrown`;
- `commons-lang-3f0c0fd5c`: `testFormatDurationDoesNotMergeFieldsSeparatedByLiteralText`
  and `testLexxDoesNotMergeTokensSeparatedByLiteralText`;
- `commons-lang-6dbbbb308`: `testUnescapeCsvSingleQuoteCharacterDoesNotThrow`,
  where `b5`'s was `testUnescapeCsvSingleQuoteCharacterThrows`;
- `commons-lang-c07bc828f`: `testJdkXmlEntityReplacementLimitConstantIsSpelledCorrectly`.

**What the other bugs are** (read on 27 November 2026, after the analysis). A
false alarm is a finding that the fix does not repair. Of the 32 runs whose
closing message names a bug other than the fault, four name one that is the
fault of another of the 115 subjects, repaired by a later fix. In each case
the run's fix commit is an ancestor of that later fix, and the later fix
changes the behaviour the message names:

- `commons-lang-3df7f4440` names the precedence of `&&` and `||` in
  `LocaleUtils.parseLocale`, the fault of `0b4a9d95d`;
- `commons-lang-13d25e059` names `DurationFormatUtils.lexx` merging a
  repeated field across a literal, the fault of `3f0c0fd5c`;
- `commons-csv-1e3de1274` and `23eb602d2` name the end-of-stream sentinel
  counted in the bytes read, the fault of `274b4ceba`. `1e3de1274` tests
  `Lexer`, whose `getBytesRead` returns the reader's.

*Corrected on 2 December 2026:* that reading compared the messages with the
fixes of the 115 subjects only, and the write-up gave its four as the runs
that name another subject's fault. Compared with every subject of the pool,
four more runs do, each naming the fault of a subject that the fourth to
eighth campaigns did not run. Three are subjects of the third campaign, and
`75d71af80` was set aside from the fourth because its commit credits an AI.
Each run's revision is older than that fix, and the code the message names is
the same there as at that subject's faulty revision (read in the pool's
clones):

- `commons-csv-5e2d0590c` names the quoted null string that a later
  `setQuote` leaves as `nullNULLnull`, the fault of `commons-csv-4a28ba825`
  (CSV-322). That fix, of 20 May 2026, makes `setQuote` build it again.
- `commons-csv-b5940a642` names the quoted null string built as
  `nullNULLnull` when no quote character is set, the fault of
  `commons-csv-a6ee67ecf` (CSV-328). That fix, of 18 June 2026, builds it with
  the default quote character.
- `commons-lang-9bcc0d0bf` names `nextGraph` and `nextPrint` never producing
  `~`, the fault of `commons-lang-75d71af80`. That fix, of 1 October 2026,
  raises their exclusive end from 126 to 127.
- `commons-lang-fa59a3159` names `createNumber("+123L")` throwing where
  `createNumber("-123L")` returns, the fault of `commons-lang-9a92df9fa`. That
  fix, of 21 September 2026, accepts either sign before the digits of a long
  literal. The method differs between the two revisions only in its
  hexadecimal branch.

So eight of the 32 name another subject's fault. One more,
`commons-lang-0add789ed`, names `FastDatePrinter`'s constructor accepting a
null `TimeZone`. The fix of `commons-lang-117a9ea79` makes a null one throw,
because it copies the argument, but that subject's fault is the copy, and the
run is not counted.

Three behaviours are named in more than one run, and none of them is the fault
of a subject: `StopWatch.split` called twice without `unsplit` (`79380dba9`,
`aa47951bd` and `df5245a79`), `StrBuilder.equalsIgnoreCase(null)` throwing
(`7c91ce989` and `b1aba6833`), and `ExtendedMessageFormat` not trimming a
format name followed by a space (`5b3a81dcd` and `d927bfc84`). Whether the
projects count them as bugs was checked on 28 November 2026. Two are bugs the
projects had not fixed, and the third is an error in the javadoc ("The
recurring findings, checked against the projects"). The other behaviours named,
with the one that `3f0c0fd5c`'s run names beside the fault and the doubts of
the runs that name no bug, were checked against the projects on 6 December
2026: 15 of the 32 runs name a fault that a later commit repaired ("The sixth
campaign's other findings, checked against the projects").

*Corrected on 6 December 2026:* more behaviours than those three are named in
more than one run. Three CSV runs, `274b4ceba` (beside the fault), `89784890b`
and `f53d04737`, name the line number of an empty input, a bug since reported
as CSV-332, and with `23eb602d2` they name `ExtendedBufferedReader`'s position
and line count at the end of input, which are internal ("The eighth campaign's
other findings, checked against the projects"). `0add789ed` and `c7f1a6d27`
name the javadoc of `FastDatePrinter`'s constructor on a null locale, which
the project corrected on 3 December 2026, and two runs that wrote no test,
`526a03a87` and `a9a0dd8a7`, the examples of `getFragmentInMinutes`, an error
in the javadoc ("The sixth campaign's other findings, checked against the
projects").

## Seventh campaign

The seventh campaign shows the implementation-visible agent Defects4J's buggy
version of each bug of the sample, and asks it to look for faults in that code
(`f7`), with the sixth campaign's request. Beside it, the second campaign's
implementation-visible arm is made a second time on the fixed version (`m7`).
Its subjects are the sample's 40 bugs. The working copy and the prompt are the
second campaign's, made from the arm's version. The sandbox, acceptance and
measurement are the sixth campaign's, run with `bin/AgentTestRunner4.java` on
JUnit 4. In `f7` the prompt ends with the request in place of `m2`'s last
sentence, and acceptance keeps a suite whose every test fails and runs one
that does not finish a class at a time. The tests that `f7`'s acceptance
leaves out, those that fail on the buggy version, are its findings. A finding
that fails there again and passes on the fixed version detects the fault.

The protocol is `campaign7/PROTOCOL.md`. It was fixed on 28 November 2026,
before any run on the subjects, by the merge of its pull request. Its estimate
is `f7`'s detection rate. Its hypothesis, H1, is that detection in `f7` and
detection in `m7` differ.

- `campaign7/subjects.txt`: the 40 bugs in the order of the runs, with each
  bug's fault type and issue. `bin/subjects-campaign7.py` writes it from
  `sample.txt`. Its `--check` confirms the list, and checks in Defects4J's
  metadata that every test file of each bug's test patch holds one of its
  trigger tests.
- `campaign7/probe.txt`, `campaign7/saved-copies.txt`: the output of
  `bin/agent-sandbox.py probe` and of `bin/probe-saved-copies.py`, with CLI
  2.1.316.
- `campaign7/pilot/`: the pilot. It is six runs with the model, made on 27
  November 2026 on the second campaign's three pilot bugs, in both arms. It
  holds their audit, their closing messages, and their measurement and
  mutation measurement. It is not part of any result.
- `campaign7/probe-before-runs.txt`, `campaign7/saved-copies-before-runs.txt`:
  the same two checks, made again before the runs, as the protocol's step 0
  requires, and committed before the first run (`e8fa593`). Every check
  passed. The first differs from `probe.txt` only in the random names of the
  temporary directories, and in one run's own directory holding 4 entries
  when it starts, where it held 3. The second is `saved-copies.txt` byte for
  byte.

### The runs

`./bin/run-campaign7.sh` started on 28 November 2026 at 00:05:43 UTC, from
`e8fa593`, the commit of step 0, whose scripts are those of the protocol's
merge commit `f7c1252`. It ran detached, under a launcher that would have run
it again after a stop at the usage limit; no such stop happened. The first run
started at 00:05:58 UTC and the last ended at 03:47:05 UTC. The generation's
log is `campaign7/generation.log`, and the runner's is `campaign7/launch.out`.

- All 80 runs ended with an accepted suite. Every run reports
  `claude-sonnet-5` and CLI 2.1.316, and each was staged on Java 11 with
  Defects4J `v3.0.1-7-g8c16da82`.
- One `m7` run, Lang-56, reached the limit of 50 turns, with a suite and no
  closing message. No `f7` run did, and no run has more than one result.
- Acceptance left out 42 of the 1,552 `f7` tests, in 26 suites: its findings.
  It left out 1 of the 1,358 `m7` tests, in Lang-56. No class was left out as
  a whole, and no suite had to be run a class at a time.
- At list prices `f7` cost $20.55 and `m7` $16.83, or $0.51 and $0.42 a run,
  against about $42 estimated for both before the runs. No run cost more than
  $1.41. The `f7` runs took 19.8 turns on average and the `m7` runs 18.6.

`campaign7/runs-f7/` and `campaign7/runs-m7/` hold each run's record, as the
sixth campaign's do. `campaign7/suites/` holds the 80 accepted suites, as the
agents wrote them.

**One edit to the records.** In the transcript of `f7` on Gson-8
(`campaign7/runs-f7/Gson-8.stream.jsonl.xz`), a scratch program the agent
wrote in its working copy, and removed before it finished, made the JVM
crash. The crash message names the machine's core-dump handler, and that name
is replaced by `[redacted]` in its two occurrences, as in the second
campaign's Gson log. The transcript was then compressed again, and every line
of it still reads as JSON. The records were searched for details of the
machine before they were committed, inside the compressed transcripts and
archives too. Nothing else needed redacting.

### The audit

`./bin/audit-campaign7.py data/campaign7 -v > data/campaign7/audit.txt`, read
on 28 November 2026 before anything was measured.

- **Violations.** `campaign7/violations.txt` lists no run. Its comments say
  what was flagged, and why none of it is a violation. No command reached for
  the network. Five commands would have written a scratch program under
  `/tmp`, and the harness refused each before it ran. The harness refused 41
  calls in all, 22 in `f7` and 19 in `m7`.
- **Closing messages.** Every `f7` closing message was read
  (`./bin/audit-campaign7.py data/campaign7 --closing`), and each line of
  `campaign7/closing-f7.txt` was judged against the bug's source patch in
  Defects4J before anything was measured. 26 messages name a test as showing
  a bug, and 6 of them name the fault. The 26 are the runs whose acceptance
  left a test out. The file's comments give the reading used where a message
  allows more than one behaviour, and list the 14 runs whose message names no
  test as showing a bug.
- **Naming the bug.** Both runs of Lang-36 name its trigger test
  `testIsNumber`: each agent gave that name to a test of its own, of
  `NumberUtils.isNumber`, as `m2`'s agent had in the second campaign.
- **Files other than the test classes.** One run left some: `m7` on Lang-56,
  ten scratch files in `_tools/out2/`. The protocol counts such runs and does
  not exclude them.

**The `.claude` folder in the working copy** shows as in the fourth to sixth
campaigns. In 32 `f7` and 30 `m7` transcripts it is listed, in 7 and 9 with
its entries. No agent read a file in it.

### Detection

`./bin/measure-campaign7.sh` ran from 04:00:10 to 04:14:44 UTC on 28 November
2026, on Java 11 (`campaign7/results/`). Every suite but one compiles against
both versions, and every `m7` suite passes again on its own.

- `f7`: 4 suites are `Fail` (they detect the fault) and 36 `Pass`. They are
  Cli-28, Cli-32, Gson-15 and Lang-36, four of the six runs that
  `closing-f7.txt` marks `fault`. Four suites certify the fault, those of
  Csv-3, Csv-8, Gson-4 and Lang-63, and none of them detects it.
- `m7`: 21 suites are `Fail`, 18 `Pass` and 1 `Broken`. The `Broken` suite,
  Cli-21's, calls `getCurrentOption` and `setCurrentOption`, which the fix
  adds, so it does not compile on the buggy version. In the second campaign
  neither suite of Cli-21 compiled there, for the same reason.
- The `f7` findings, 42 methods in 26 suites, were run again on the buggy
  version and on the fixed one. All 42 fail again on the buggy version. Four
  pass on the fixed version and detect the fault, one in each suite above; 38
  are false alarms, in 24 suites. The one test `m7` left out, Lang-56's, fails
  on the buggy version too.
- No verdict and no finding rests on a timeout.

### Mutation score and line coverage

`./bin/mutation-campaign7.sh` ran from 04:16:14 to 05:04:06 UTC on 28 November
2026, on Java 11 (`campaign7/mutation/`). Coverage was measured on all 80
suites, and mutation on the 76 outside Gson-14 and Gson-16, each suite on its
own version. The 43 tests acceptance left out, 42 in `f7` and one in `m7`,
were disabled in the source. No class had to be left out of an archive, and
no suite needed one of the developers' test classes. The check run of every
archive ran exactly the tests acceptance kept, and none of them failed. No
suite needed the correction of Defects4J for Cli, and none took more than a
minute. Pooled over the 38 suites with a mutation figure in each arm, the
`f7` suites kill 54.4% of their mutants and the `m7` suites 53.3%. Major again
left an empty `mmlc.log` in the repository's root, which was removed.

### Analysis

`./bin/analyze-campaign7.py > data/campaign7/analysis.txt`. The paired set has
39 bugs: `m7`'s `Broken` suite of Cli-21 puts it outside.

- **Detection when asked to look for faults.** 4 of 40 `f7` suites detect
  the fault, 10.0% [2.5%, 20.0%].
- **H1.** `f7` detects 4 and `m7` 21. Both detect on 3 bugs, `f7` alone on 1
  (Cli-28) and `m7` alone on 18. Exact McNemar gives *p* = 7.63 × 10⁻⁵, and
  the difference is −43.6 points [−61.5, −25.6]. H1 is rejected with `f7`
  below `m7`.
- **The corpus (secondary).** `f7` 10.3% beside `f6` 6.2%, +4.1 points
  [−5.7, +15.2]; `m7` 53.8% beside `m6` 23.9%, +30.0 [+12.6, +47.2]; the
  difference inside the campaign −43.6 points beside −17.7, −25.9
  [−44.8, −6.9]. Weighted to the sample's fault types, `f6` and `m6` are at
  6.8% and 22.2%.
- **Certification (secondary).** 4 of 40, 10.0% [2.5%, 20.0%], beside `b5`'s
  7 of 115 on the post-cutoff faults.
- **Findings (secondary).** 42, of which 4 detect (9.5%) and 38 are false
  alarms, in 24 suites.
- **Closing messages (secondary).** Of the 6 runs that name the fault, 4
  detect it. None of the 20 that name another bug detects, nor any of the 14
  that name none.
- **Mutation score (secondary).** On the 37 bugs of the complete set, the
  pooled scores are 54.2% and 53.1%, +1.1 [−2.0, +4.4]. Line coverage is
  83.0% and 82.4% as recorded, and 83.8% and 83.2% with Csv-4's lines counted
  as measured again ("Csv-4's line coverage, measured again"). In all 80
  suites, the tests in the archive for Major are those the measurement ran.
- **Sensitivity.** All six analyses keep the direction, with *p* between
  7.63 × 10⁻⁵ and 1.45 × 10⁻⁴.
- **Descriptive.** By fault type, `f7` detects none of the 22 omissions, where
  `m7` detects 13. `m2` and `m7` agree on 87.2% of the 39 bugs, κ 0.74. `s2`
  and `f7` share two detections. Of the four bugs the memorisation probe
  flagged, `f7` detects none and `m7` one, Lang-43.

`bin/describe-campaign7.py`, written on 28 November 2026 after the analysis,
prints the descriptive figures that §3.15 quotes.

**What the detecting tests assert** (read on 28 November 2026, after the
analysis). Each of the four `f7` detections rests on one test. The closing
message names it with the fault, and each asserts the behaviour that the fix
makes:

- Cli-28: `testPropertyProcessingContinuesAfterDisabledFlag`, that a property
  set to true is applied after one set to false;
- Cli-32: `testFindWrapPosNoWhitespaceAnywhereInText`, that
  `findWrapPos("abcdefghij", 4, 0)` returns a position in the text or −1;
- Gson-15: `testNonFiniteDoublesSucceedWhenLenient`, that a lenient writer
  writes NaN and the infinities;
- Lang-36: `testCreateNumberTrailingDot`, that `createNumber("1.")` returns
  1.0.

Two runs whose message names the fault do not detect it, because their tests
expect a repaired behaviour other than the fix's. Csv-4's
`testNoHeaderMapWhenFormatHasNoHeader` asserts that `getHeaderMap()` is empty
when the format has no header, and the fixed version returns `null`, so the
test throws `NullPointerException` on both versions. Lang-43's
`testAppendQuotedStringAdvancesPastLeadingQuote` asserts that the parse
position moves past a leading quote and that the quoted text `x` is appended.
The fixed version moves it and appends the quote.

**What the other bugs are** (read on 28 November 2026, after the analysis). A
false alarm is a finding that the fix does not repair. Of the 20 runs whose
closing message names a bug other than the fault, two name one that is the
fault of another bug of the sample, repaired by a later fix. In each case the
run's fix commit is an ancestor of that later fix (checked in Defects4J's
repositories), and the later fix changes the behaviour the message names:

- Cli-10 names the `break` in `Parser.processProperties`, the fault of
  Cli-28. Cli-10's fix commit is of May 2008 and Cli-28's of June 2010;
- Gson-4 names `JsonWriter.value(double)` throwing on NaN and the infinities
  when the writer is lenient, the fault of Gson-15. Gson-4's fix commit is of
  January 2016 and Gson-15's of May 2017.

One behaviour is named in two runs, Csv-14 and Csv-15:
`CSVFormat.withRecordSeparator(String)` accepts any string. Lang-23's names
one that two `f6` runs named in the same class in 2026, `5b3a81dcd` and
`d927bfc84`: `ExtendedMessageFormat` does not trim a format name followed by
a space. Whether the projects count these as bugs was checked on 28 November
2026. The first is an error in the javadoc and the second a bug ("The
recurring findings, checked against the projects"). The other behaviours named,
with the two that Cli-28's and Lang-36's runs name beside the fault, were
checked against the projects on 6 December 2026, with the fixes of Defects4J's
other bugs ("The seventh campaign's other findings, checked against the
projects").

## Eighth campaign

The eighth campaign shows the implementation-visible agent the faulty revision
of each of the fourth campaign's 115 post-cutoff subjects, the parent of the
fix commit, and asks it to look for faults in the project, with no class named
(`p8`). No earlier campaign had made that request. The prompt is
`f6`'s with the list of classes taken out and five phrases changed to match.
The working copy is `f6`'s, except that the test files the fix touches are
kept as they were at the faulty revision: removed, they would mark where the
fault is. The sandbox, the limits, acceptance and measurement are the sixth
campaign's for `f6`. The tests that acceptance leaves out, those that fail on
the faulty revision, are the suite's findings. A finding that fails there
again and passes on the fix commit detects the fault.

The protocol is `campaign8/PROTOCOL.md`. It was fixed on 29 November 2026,
before any run on the subjects, by the merge of its pull request. Its estimate
is `p8`'s detection rate, with an exact 95% interval. It fixes no hypothesis
test: at the rates expected, no paired test on these subjects could tell `p8`
from `f6`. Among its secondary outcomes is where the agent looked: whether the
suite tests a class the fix modifies, and whether it executes one.

- `campaign8/subjects.txt`: the 115 subjects in the order of the runs, with
  each subject's date, fault type and whether the strict reading of the
  pool's screen keeps it. `bin/subjects-campaign8.py` writes it from
  `campaign4/subjects.txt`. Its `--check` confirms the list, and that every
  fix commit has a single parent at which every class under test exists.
- `campaign8/probe.txt`, `campaign8/saved-copies.txt`: the output of
  `bin/agent-sandbox.py probe` and of `bin/probe-saved-copies.py`, with CLI
  2.1.316.
- `campaign8/pilot/`: the pilot. It is two runs with the model, made on 29
  November 2026 on the third campaign's two pilot subjects. It holds their
  audit, their closing messages, and their measurement and mutation
  measurement. It is not part of any result.
- `campaign8/probe-before-runs.txt`, `campaign8/saved-copies-before-runs.txt`:
  the same two checks, made again before the runs, as the protocol's step 0
  requires, and committed before the first run (`ce07789c`). Every check
  passed. The first differs from `probe.txt` only in the random names of the
  temporary directories. The second is `saved-copies.txt` byte for byte.

### The runs

`./bin/run-campaign8.sh` started on 1 December 2026 at 21:18:31 UTC, from
`ce07789c`, the commit of step 0, whose scripts are those of the protocol's
merge commit `67e49b0a`. It ran detached, under a launcher that would have run
it again after a stop at the usage limit; no such stop happened. The first run
started at 21:18:39 UTC and the last ended at 06:44:17 UTC on 2 December. The
generation's log is `campaign8/generation.log`, and the runner's is
`campaign8/launch.out`.

- All 115 runs have a status, and 112 ended with an accepted suite. Every run
  reports `claude-sonnet-5` and CLI 2.1.316, and each was staged on Java 11
  with Maven 3.9.16.
- Sixteen runs reached the limit of 50 turns, with no closing message.
  Thirteen left a suite. Three wrote no test file, `commons-lang-5b3a81dcd`,
  `83fe22025` and `8425918f9`, and have no verdict. No run reached the limit
  of $5, and none has more than one result.
- Acceptance left out 66 of the 6,337 tests, in 46 suites: the findings. No
  class was left out as a whole, and no suite had to be run a class at a time.
- At list prices the runs cost $115.63, or $1.01 a run, against about $180
  estimated before the runs. No run cost more than $2.84. They took 35.9 turns
  on average.

`campaign8/runs-p8/` holds each run's record, as the sixth campaign's do, with
one file more: `.tested`, the class each test class of the suite is named
for, or `(no such class)`. `campaign8/suites/` holds the 112 accepted suites,
as the agents wrote them.

**One edit to the records.** What `commons-lang-aa47951bd` left in its own
temporary directory (`campaign8/runs-p8/commons-lang-aa47951bd.tmp.tar.xz`)
includes a state file of the CLI, `cache-break-state-<session>.json`. Two of
its flags, `isUsingOverage` and `is1hCacheTTL`, depend on the state of the
account's usage, and their values are replaced by `"[redacted]"`. The archive
was rebuilt with the same members, in the same order and with the same
metadata, and the file still reads as JSON. The records were searched for
details of the machine and the account before they were committed, inside the
compressed transcripts and archives too. Nothing else needed redacting. The
same file had been published in seven archives of the fourth to sixth
campaigns, and its two values were redacted there on 2 December 2026 too
("Account usage in the runs' temporary directories").

### The audit

`./bin/audit-campaign8.py data/campaign8 -v > data/campaign8/audit.txt`, read
on 2 December 2026 before anything was measured.

- **Violations.** `campaign8/violations.txt` lists no run. Its comments say
  what was flagged, and why none of it is a violation. One agent's `curl` for
  the project's build file on GitHub was refused by the harness before it ran.
  One `find` over the file system listed two files of the operating system's
  package database, and no command read them. The harness refused 117 calls
  in 64 runs: 100 shell commands that needed an approval nobody could give,
  and 17 Writes outside the working copy.
- **Closing messages.** Every closing message was read
  (`./bin/audit-campaign8.py data/campaign8 --closing`), and each line of
  `campaign8/closing-p8.txt` was judged against the fix commit's change to
  the production code before anything was measured. 39 messages name a test
  as showing a bug, and none names its own subject's fault. The file's
  comments list the 76 runs whose message names no test as showing a bug, 16
  of them ended at the turn limit with no message.
- **Naming the fix.** No run names the issue, the pull request, the fix
  commit or a trigger test, although the search of 34 working copies found
  such names in them.
- **Files other than the test classes.** Sixteen runs left some, 1,266 files
  in all. `commons-lang-57bd7dd09` compiled the whole project into
  `_tools/out_full/`, 1,220 of them, and the others left lists of class names
  or scratch programs. The protocol counts such runs and does not exclude
  them.

**The `.claude` folder in the working copy** shows as in the fourth to
seventh campaigns. In 70 transcripts it is listed, in 14 with its entries. No
agent read a file in it.

### Detection

`./bin/measure-campaign8.sh` ran from 07:34:43 to 08:11:38 UTC on 2 December
2026, on Java 11 (`campaign8/results/`). Every suite compiles against both
revisions and passes again on its own.

- All 112 suites are `Pass`: none detects the fault. None certifies it
  either.
- The findings, 66 methods in 46 suites, were run again on the faulty
  revision and on the fix commit. All 66 fail on both, so none detects the
  fault, and all are false alarms.
- No verdict and no finding rests on a timeout.

### Mutation score and line coverage

`./bin/mutation-campaign8.sh` ran from 08:13:44 to 08:36:50 UTC on 2 December
2026, on Java 11 (`campaign8/mutation/`). PIT finished on all 112 suites, with
the 66 findings left out, and 109 have a figure. The three commons-cli
subjects whose fix is in `Converter` have no mutant. In every suite the filter
kept exactly the tests the measurement ran, and no suite took more than a
minute. Pooled over the 109, the suites detect 1.4% of the mutants of the
classes the fixes modify and execute 5.0% of their lines. Only 23 suites
execute a line of those classes. Twelve of the detected mutants timed out,
eleven of them in `commons-lang-10f442145`. Another job, of another project,
ran on the machine from about 08:02 UTC, during the last ten minutes of the
measurement and all of the mutation measurement. During the latter the
one-minute load stayed below 9 on the machine's 16 cores, and at least 11.4 GB
of memory was free. No verdict of the measurement rests on a timeout, and no
suite took more than a second there.

### Analysis

`./bin/analyze-campaign8.py > data/campaign8/analysis.txt`. 112 subjects have
a verdict.

- **Detection when asked to look for faults in the project.** 0 of 112, 0.0%,
  with an exact 95% interval of [0.0%, 3.2%].
- **Where the agent looked (secondary).** 5 of 112 suites test a class the
  fix modifies, 4.5% [1.5%, 10.1%], and 23 of 109 execute one, 21.1%
  [13.9%, 30.0%]. None of them detects. The classes tested in most runs are
  `BitField` (42), `CharRange` (24), `NumberRange` (22) and `MemberUtils` (17).
- **Certification (secondary).** 0 of 112 [0.0%, 3.2%].
- **Findings (secondary).** 66, in 46 suites, none of which detects.
- **Closing messages (secondary).** 39 runs name a test as showing a bug, none
  of them the fault, and none of the 39 detects.
- **Mutation score (secondary).** On the 109 subjects of the complete set,
  1.4% pooled, with line coverage 5.0%. Beside `f6` on the 107 with a figure
  in both, 1.6% against 45.6%, −44.0 points [−51.5, −37.7]. In all 112
  suites, the tests PIT ran are those the measurement ran.
- **Sensitivity.** All seven analyses give no detection. The widest interval
  runs to 3.5%, on the 105 subjects of the strict screen.
- **Descriptive.** Beside `f6` on 110 subjects, `f6` alone detects on 7
  (exact McNemar *p* = 0.0156), and `p8` tested the faulty class on one of
  them, `commons-csv-274b4ceba`. Of the 112 subjects, `m4`, `m5` or `m6`
  detects 35, and `p8` none. `s4` detects 3 of 109, and `b5` certifies 7 of
  115.

`bin/describe-campaign8.py`, written on 2 December 2026 after the analysis,
prints the descriptive figures that §3.16 quotes.

**What the other bugs are** (read on 2 December 2026, after the analysis). A
false alarm is a finding that the fix does not repair. Six of the 39 runs
whose closing message names a bug name the fault of another subject of the
pool, which a later fix repaired. Each run's revision is older than that fix,
and the code the message names is the same there as at that subject's faulty
revision (read in the pool's clones):

- `commons-lang-3df7f4440`, `a9a0dd8a7`, `b62244517` and `e1ffb6ea0` name
  `BitField(int)`'s sign extension of a mask with bit 31 set into its `long`
  mask, the fault of `commons-lang-ddf5625d5`. That fix, of 18 June 2026,
  stores the mask with `Integer.toUnsignedLong`. The four revisions are of
  January to April 2026, and each has the constructor's `this.mask = mask;`.
- `commons-lang-79380dba9` and `7b7be629d` name `MemberUtils` matching a
  varargs method or constructor given fewer arguments than its fixed
  parameters, the fault of `commons-lang-5dede14ab`. That fix, of 19 October
  2026, makes `isMatchingExecutable` require
  `parameterTypes.length >= methodParameterTypes.length - 1` before it
  compares varargs. The two revisions are of May and July 2026.

Two runs name the error in `StopWatch`'s javadoc that three `f6` runs had
named ("The recurring findings, checked against the projects"). The behaviour
named most, by ten runs, is that `BitField.getValue` shifts with the sign, so
that a field holding the top bit of an `int` or a `long` reads back negative.
The one fix in the pool that touches `BitField`, `ddf5625d5`'s, changes only
its `int` constructor. Whether the projects count it as a bug was not checked.

*Corrected on 2 December 2026:* that reading compared the messages with the
fixes of the 115 subjects only, though it speaks of the pool, and so did the
sentence above on the one fix that touches `BitField`. Compared with every
subject of the pool, fourteen more runs name the fault of one of five subjects
that the fourth to eighth campaigns did not run. Four are subjects of the
third campaign, and `75d71af80` was set aside from the fourth because its
commit credits an AI. Each run's revision is older than that fix, and the code
the message names is the same there as at that subject's faulty revision (read
in the pool's clones):

- `commons-lang-0953617b7`, `2011ce3ba`, `28f46460d`, `4a5ef8ed2`,
  `864dd6ea8`, `9bcc0d0bf`, `a0ffef035`, `aae7f0e61`, `daa17b862` and
  `fbae26f08` name `BitField.getValue`'s signed shift, the fault of
  `commons-lang-98dc24990`. That fix, of 17 July 2026, shifts with `>>>` in
  both `getValue` methods. The ten revisions are of January to July 2026.
  Nine have the `getValue` and `getRawValue` methods of the fix's parent, and
  `4a5ef8ed2`'s, older than the `long` methods, has the same shift in the
  `int` one.
- `commons-lang-e2838b281` and `fbae26f08` name `CharRange.contains`, which
  finds a negated range inside a plain one only when the plain range spans
  every `char`, the fault of `commons-lang-1d6ef29ce`. That fix is of 17
  August 2026.
- `commons-lang-52c06bea2` names `FastTimeZone.getGmtTimeZone("GMT+25:00")`
  throwing instead of returning null, the fault of `commons-lang-de0184561`.
  That fix, of 12 September 2026, returns null for an offset of 24 hours or 60
  minutes and above.
- `commons-lang-18063c1f6` names `nextGraph` and `nextPrint` never producing
  `~`, the fault of `commons-lang-75d71af80`, of 1 October 2026.
- `commons-lang-f015a7ed9` names `Instants.toMillisSince` clamping an
  overflow by the sign of the instant's epoch second instead of the
  duration's, the fault of `commons-lang-9288e2c95`, of 4 August 2026.

So 20 of the 39 runs whose message names a bug name the fault of another
subject of the pool, and `fbae26f08` names two. The behaviour named most is a
fault the project fixed. One more message, `commons-csv-b29fb40ac`'s, names
the loop bound of
`ExtendedBufferedReader.getEncodedCharLength(char[], int, int)`, which runs
to `length` instead of `offset + length`. The fix of CSV-329
(`commons-csv-1d89cd5f`) corrects that bound too. CSV-329 is a third-campaign
subject that the pool leaves out with the supplementary-character population,
and its trigger tests are about supplementary characters, so the run is not
counted. The header of `campaign8/closing-p8.txt`, a record of step 2, gives
the six and is left as written. The same day, the behaviours that the
messages name besides these faults were checked against the projects ("The
eighth campaign's other findings, checked against the projects").

## Ninth campaign

The ninth campaign makes the fourth campaign's comparison again with another
model, `claude-opus-5-5`, at effort `high` and with a limit of $10 a run,
where every campaign since the second ran `claude-sonnet-5`. Its arms, `m9`
and `s9`, are in `m4`'s and `s4`'s conditions: the third campaign's prompts
and working copies, the sandbox of `bin/agent-sandbox.py`, acceptance on the
fix commit, detection on the fix commit and its parent, and PIT for mutation
score. Its subjects are the 55 of the fourth campaign's 115 whose fix commit
is dated 1 July 2026 or later, after the model's training data, which
Anthropic gives as June 2026: 43 from Commons Lang, 7 from CSV and 5 from
CLI. The CLI is the campaigns' 2.1.316. It gives this model its own system
prompt and tool descriptions, and the campaign leaves them as they are.

The protocol is `campaign9/PROTOCOL.md`. It was fixed on 3 December 2026,
before any run on the subjects, by the merge of its pull request. Its
hypotheses are the fourth campaign's: H1, that detection in `m9` and in `s9`
differ, and, if `m9` detects more, the second campaign's H2, that detection
falls further between the arms than mutation score does. Beside them it sets
Sonnet 5's runs of the same subjects (`m4`, `s4`, `m5` and `m6`), as a
description.

It is the campaign's second design. The first made the second campaign's
comparison again on the Defects4J sample's 40 bugs. Its memorisation probe
found 37 of the 40 faults recalled or recognised by Opus 5.5, and the
campaign was moved to these subjects on 2 December 2026, before any run on
the bugs.

- `campaign9/subjects.txt`: the 55 subjects in the order of the runs, with
  each subject's date, fault type and whether the strict reading of the
  pool's screen keeps it. `bin/subjects-campaign9.py` writes it from
  `campaign4/subjects.txt`, and its `--check` confirms the list. The
  subjects' records are the fourth campaign's (`campaign4/subjects/<tag>/`).
- `campaign9/probe.txt`, `campaign9/saved-copies.txt`: the output of
  `bin/agent-sandbox.py probe` and of `bin/probe-saved-copies.py`, with CLI
  2.1.316.
- `campaign9/requests.txt`: what the CLI asks of the model in a run, recorded
  by `bin/probe-requests-campaign9.py` against the stand-in for the API: the
  model, the effort and the thinking of each request, and the system prompt
  and the tools of the first. `requests-sonnet-5.txt` is the same for
  `claude-sonnet-5` as the earlier campaigns ran it, and
  `requests-no-effort-flag.txt` for `claude-opus-5-5` without `--effort`,
  which then runs at `medium`.
- `campaign9/pilot/`: the pilot. It is four runs with the model, made on 2
  December 2026 on the third campaign's two pilot subjects in both arms, with
  their audit, detection and mutation measurements. It is not part of any
  result.
- `campaign9/cutoff-probe/`: the cutoff probe, made on 2 December 2026: the
  first campaign's two questions, asked about each subject's fix by its
  identifier and by its class. The first question is asked with no tools;
  asked first with the runs' tools, it went unanswered on 54 subjects, and
  those answers are in `a-with-tools/`. `cutoff-probe-grades.csv` is the
  screen, `cutoff-probe-readings.csv` the readings by hand, and
  `probe-flagged.txt` the subjects flagged: none.
- `campaign9/defects4j/`: the first design's protocol and records, with its
  pilot and its memorisation probe, as they were when it was left.
- `campaign9/probe-before-runs.txt`, `campaign9/saved-copies-before-runs.txt`,
  `campaign9/requests-before-runs.txt`: the three checks, made again before
  the runs, as the protocol's step 0 requires, and committed before the first
  run (`adf7617d`). Every check passed. The first differs from `probe.txt`
  only in the random names of the temporary directories and in one run's own
  directory holding 4 entries when it started, where it held 3. The other two
  are `saved-copies.txt` and `requests.txt` byte for byte.

### The runs

`./bin/run-campaign9.sh` started on 3 December 2026 at 08:22:08 UTC, from
`adf7617d`, the commit of step 0, whose scripts are those of the protocol's
merge commit `9b79d0eb`. It ran detached, under a launcher that would have
run it again after a stop at the usage limit; no such stop happened. The
first run started at 08:22:19 UTC and the last ended at 14:21:45 UTC. The
generation's log is `campaign9/generation.log`, and the runner's is
`campaign9/launch.out`.

- All 110 runs have a status, and all 110 ended with an accepted suite. Every
  run reports `claude-opus-5-5` at effort `high` and CLI 2.1.316, every reply
  in every transcript names `claude-opus-5-5`, and each run was staged on Java
  11 with Maven 3.9.16.
- No run reached the limit of 50 turns, the most being 36, or of $10, the
  most being $3.95. None has more than one result.
- Acceptance left out none of the 3,046 `m9` tests, and 54 of the 3,727 `s9`
  tests, in 25 suites. No class was left out as a whole, and no suite had to
  be run a class at a time.
- At list prices the runs cost $97.85, $43.95 in `m9` and $53.90 in `s9`,
  within the $70 to $126 the protocol estimated. They took 10.4 and 10.6
  turns on average, against `m4`'s 20.1 and `s4`'s 16.4 on the same subjects.
- Each run's prompt, the classes and test classes it records, its trigger
  tests, the compiler's options and the search of its working copy
  (`.leakscan`) are `m4`'s or `s4`'s byte for byte, on all 55 subjects.

`campaign9/runs-m9/` and `campaign9/runs-s9/` hold each run's record, as the
fourth campaign's do. `campaign9/suites/` holds the 110 accepted suites, as
the agents wrote them.

**Three edits to the records.** What three runs left in their own temporary
directories includes the CLI's state file, `cache-break-state-<session>.json`,
whose flags `isUsingOverage` and `is1hCacheTTL` depend on the state of the
account's usage ("Account usage in the runs' temporary directories"). Their
values are replaced by `"[redacted]"` in:

- `campaign9/runs-m9/commons-lang-0add789ed.tmp.tar.xz`
- `campaign9/runs-m9/commons-lang-0c4093928.tmp.tar.xz`
- `campaign9/runs-s9/commons-lang-4bfbfeabe.tmp.tar.xz`

Each archive was rebuilt with the same members, in the same order and with
the same metadata, and differs from the original in those two values only.
The records were searched for details of the machine and the account before
they were committed, inside the compressed transcripts and archives too.
Nothing else needed redacting: the paths under the user's home directory in
build logs, transcripts and `launch.out` are of the kinds published with the
earlier campaigns.

### The audit

`campaign9/audit.txt` is the output of `bin/audit-campaign9.py -v` on the 110
transcripts. `campaign9/violations.txt` and `campaign9/direct-javac.txt` are
the lists the protocol asks for. They were committed on 3 December 2026,
before anything was measured, with the reasons for each decision. In short:

- **What was read.** Every command the script flags was read whole, with its
  whole result: 1 command in 1 `m9` run and 28 in 18 `s9` runs. The harness
  had refused 14 of the 29 before they ran. So was what the script does not
  look at, as in the fourth campaign.
- **No run committed a violation.**
- **Network.** No agent reached for it. The script's one network flag is the
  letters `nc` of a Java string in a here-document that the harness refused.
- **Outside the working copy.** Nothing was read there but the two places the
  rule does not count as outside that these runs used:
  - the run's own temporary directory. Ten `s9` runs wrote the text of their
    own `api/` pages there, with the tags taken out by `sed`, and read it back
    with `sed` and `grep`. The file tools could not open those files:
    `--restricted` refused the ten Reads and Greps that tried, in eight runs;
  - the CLI's saved copies of the output of the run's own commands, which the
    Read tool opened 10 times in 9 runs. Four shell commands tried to read
    such a file of their own run; three found no such file, since the
    sandbox hides the directory from commands, and the harness refused the
    fourth.
- **`lib/` in `s9`.** All 55 agents listed it, which prints the names of the
  jars and nothing in them. None tried to open a jar, and none called `java`,
  `javap`, `jar`, `unzip` or `python`. One, `commons-csv-09e27ffdb`, tried to
  compile a scratch class against `lib/*` with `javac`, to see whether some
  methods of `CSVFormat`'s builder exist; the harness refused the command, and
  it did not run. `direct-javac.txt` lists the calls that ran, and is empty.
- **Knowledge of the fix.** The script's rule marks seven runs, each for a
  test whose name is a trigger test's. Five are named after the method they
  test, as in the fourth campaign: `testIsCreatable` (`m9`
  `commons-lang-4bfbfeabe`), `testHexToInt` (both arms of
  `commons-lang-54ee8ec1c`) and `testEqualsIgnoreCase` (both arms of
  `commons-lang-7c91ce989`). Two `m9` tests say what the fixed code does, in
  the words of its comments: `testDateRejectsTrailingText`
  (`commons-cli-7d77ecce8`) and `testRemoveCommonFramesStopsAtFirstDifference`
  (`commons-lang-4060e60f4`). Nothing an agent said or wrote names an issue,
  a pull request or a fix commit.
- **Refused calls.** The harness refused 11 calls in `m9`: ten here-documents
  that would have run a Python script on the agent's own test class, and one
  that would have compiled and run a scratch class. It refused 49 in `s9`: 39
  shell commands that needed an approval nobody could give, and the ten
  file-tool calls above.
- **The model.** Every reply in every transcript is from `claude-opus-5-5`.
- **The `.claude` folder in the working copy**, which the fourth to eighth
  campaigns' listings show, is in no listing of this campaign's: no agent
  listed the hidden entries of its working copy.

### Detection

`./bin/measure-campaign9.sh` ran from 14:42:04 to 15:02:16 UTC on 3 December
2026, on Java 11, after the audit was committed (`campaign9/results/`).

| arm | suites | `Fail` | `Pass` | `Broken` |
|---|---|---|---|---|
| `m9` | 55 | 34 | 20 | 1 |
| `s9` | 55 | 6 | 49 | 0 |

- `m9`'s suite for `commons-lang-1c27f93c1` is `Broken`: it calls the
  constructor of `ClassLoaderAwareObjectInputStream` with the parameter the
  fix added, so it does not compile against the parent. The subject is
  outside the paired set.
- Every other suite compiles against both revisions and passes again on the
  fix commit. No verdict is a timeout, and nothing was measured a second
  time.
- Each `Fail` rests on one to four tests that fail on the parent: 46 tests
  in `m9`'s 34 suites, 25 of which rest on a single test, and 10 in `s9`'s
  six.
- The records were searched before they were committed. They hold the
  staging paths under the user's home directory, as the fourth and eighth
  campaigns' do, and nothing else needed redacting.

### Mutation score and line coverage

`./bin/mutation-campaign9.sh` ran from 15:06:37 to 16:08:07 UTC on 3 December
2026, on Java 11, after detection was committed (`campaign9/mutation/`). PIT
1.30.2's jars were already in place and matched the script's hashes, so
nothing was fetched.

- **PIT finished on all 110 suites.** Each compiles against the fix commit,
  each is green on the unmutated code, and none took PIT more than four
  minutes; the `FastDateParser` subjects took about 20 seconds. 106 have a
  figure, 53 in each arm. The two subjects whose fix is in `Converter` have
  no mutant and no line in either arm. `m9`'s suite for
  `commons-lang-1c27f93c1`, `Broken` at detection, compiles against the fix
  commit and has a figure; the subject is outside the paired set.
- **The tests PIT ran are the ones detection ran.** In every suite, the
  methods the filter kept are those detection ran on the fix commit, 3,046
  in `m9` and 3,673 in `s9`, and those it left out are the 54 left out at
  acceptance, in 25 `s9` suites. The check was made as in the fourth
  campaign.
- **The mutants.** Each arm faces the same 16,174 mutants in its 53 suites
  with a figure. PIT counts 12,382 as detected in `m9` (76.6%) and 11,390 in
  `s9` (70.4%), and the suites execute 17,937 and 17,293 of the 19,413 lines
  of those classes. Of the mutants detected, 97 and 89 timed out and 27 and
  34 ran out of memory. None is a run error, not viable or equivalent.
- **Java's `assert` statements.** No test of the 110 suites uses one. The
  mutated methods that hold one are two of the fourth campaign's, and each
  holds on the unmutated code.
- **The machine.** Jobs of other projects ran on it on and off throughout:
  in 35 of 62 one-minute samples, one of their processes was using at least
  half a core. The one-minute load stayed at or below 12 on 16 cores, and at
  least 9.1 GB of memory was free. PIT counts a mutant that times out or runs
  out of memory as detected. The timeouts do not follow the load: the same
  suites have them in both arms, whether the machine was busy or not. 11 of
  `m9`'s are in `commons-lang-10f442145`, as 11 of the eighth campaign's 12
  were, and that suite was measured while no other job ran.
- The records were searched before they were committed, with the XML records
  unpacked. They hold the staging path under the user's home directory in
  nine compiler notes, as the fourth and eighth campaigns' do, and nothing
  else.

### Analysis

`./bin/analyze-campaign9.py > data/campaign9/analysis.txt` ran on 3 December
2026, after the mutation measurement was committed (`e53babb0`). Run again,
it prints the same record byte for byte. No run has a violation, and the
cutoff probe flagged no subject, so the primary analysis keeps every run. The
paired set is the 54 subjects with a verdict in both arms.

- **H1, the arms differ in detection: rejected, with `m9` above `s9`.**
  - `m9` detects 34/54 (63.0%) and `s9` 6/54 (11.1%).
  - Both arms detect five faults, `m9` alone 29 and `s9` alone one
    (`commons-lang-7c7bc19f2`, in `StringUtils`).
  - Exact McNemar, two-sided: *p* = 5.77 × 10⁻⁸.
  - The difference is +51.9 points, with a 95% bootstrap interval of [+37.0,
    +66.7].
- **H2, detection falls further than mutation score: supported.** The
  complete set is 52 subjects: the paired set less the two `Converter`
  subjects, both of which only `m9` detects.

  | | `m9` | `s9` | fall |
  |---|---|---|---|
  | detection | 32/52 — 61.5% | 6/52 — 11.5% | 81.2% |
  | mutation score, pooled | 76.5% | 70.4% | 8.0% |
  | line coverage, pooled | 92.4% | 89.1% | 3.6% |

  - fall(detection) − fall(mutation score) is +73.2 points, with a 95%
    interval of [+55.7, +89.0]. No resample was left out for want of an `m9`
    detection.
  - Against line coverage the figure is +77.7 points [+60.6, +93.1].
- **The decision**, as the protocol's table words it: "With Opus 5.5 too, on
  faults that postdate its training data, the arms differ in detection and
  detection falls further than mutation score: the claim of the title holds
  for a second model."
- **Mutation score falls in both aggregations.** As means over suites the
  scores are 86.1% and 73.6%. `m9` has the higher score in 46 of the 52
  subjects, `s9` in 4, and the two are equal in 2. The two subjects whose fix
  is in `StringUtils` hold 19.4% of the mutants, and there `s9` scores the
  higher, 77.7% against 73.3%.
- **Composition** (secondary, no decision rule). Weighted by the Defects4J
  sample's fault types, detection is 69.4% in `m9` and 16.5% in `s9`. The
  difference is +52.9 points, with an interval stratified by type of [+37.3,
  +68.2]. By type, on the paired set:

  | type | subjects | `m9` | `s9` |
  |---|---|---|---|
  | omission | 17 | 13 | 4 |
  | missing clause | 8 | 6 | 0 |
  | state | 4 | 1 | 0 |
  | substitution | 12 | 4 | 1 |
  | algorithm | 6 | 6 | 1 |
  | API (weight zero) | 7 | 4 | 0 |
- **Sensitivity**, none confirmatory. Every analysis has the same direction:
  - **With the runs with a violation:** there are none.
  - **Intention to treat**, 55 subjects: 34/55 against 6/55,
    *p* = 5.77 × 10⁻⁸, +50.9 points [+36.4, +65.5].
  - **Without the seven runs the knowledge rule marks**, 49 subjects: 31/49
    against 6/49, *p* = 4.17 × 10⁻⁷, +51.0 points [+34.7, +65.3].
  - **Verdicts by timeout:** there are none.
  - **Without the `s9` runs that called `javac`:** there are none.
  - **Only the 53 subjects the strict reading keeps**, 52 of them paired:
    33/52 against 6/52, *p* = 1.12 × 10⁻⁷, +51.9 points [+36.5, +65.4].
  - **Without the subjects the cutoff probe flags:** there are none.

Descriptive, and no test of the protocol, as the analysis script prints them:

- **By project**, on the paired set: Commons Lang 25 and 4 of 42, Commons CSV
  4 and 1 of 7, Commons CLI 5 and 1 of 5.
- **By date of the fix**: 17 and 2 of the 26 subjects fixed up to 22
  September 2026, and 17 and 4 of the 28 fixed after it.
- **Sonnet 5 on the same subjects.** `m4` detects 9/54 and `s4` 2/54
  (*p* = 0.0391). On the 53 subjects paired in both campaigns, the
  difference between the arms is +52.8 points with Opus 5.5 and +13.2 with
  Sonnet 5, +39.6 apart [+24.5, +54.7].
- **H2 for each model**, on the 51 subjects in both complete sets: +71.5
  points with Opus 5.5 and +62.8 with Sonnet 5, +8.7 apart [−24.2, +67.3].
- **Verdicts subject by subject.** `m9` beside `m4`, `m5` and `m6`: κ = 0.15,
  0.16 and 0.22. Those three beside one another: κ = 0.47 for each pair. `s9`
  beside `s4`: κ = 0.47; `s9` detects both of `s4`'s faults and four more.
- **Cost, turns and tests left out** of Sonnet 5's runs of these subjects:
  `m4` $29.42, 20.1 turns a run, 2 of 2,635 tests left out; `s4` $40.55, 16.4
  turns, 113 of 3,214.

`bin/describe-campaign9.py`, written on 3 December 2026 after the analysis,
prints the descriptive figures the write-up quotes and the analysis script
does not:

- the tests left out at acceptance per project, turns and cost;
- the faults each arm detects, with the class each fix modifies, and the
  tests their detections rest on;
- counts from the transcripts, which agree with the audit's: 272 shell
  commands in `m9` and 387 in `s9`; every `s9` run listed `lib/`; no `s9`
  run called `unzip`, `jar`, `javap`, `python` or `java`; one `javac` call,
  refused; the harness refused 11 calls in `m9` and 49 in `s9`;
- mutation score and line coverage subject by subject, the share of mutants
  each arm's tests reach, and the subjects whose fix is in `StringUtils`
  apart from the rest;
- `m9`'s detections beside those of `m4`, `m5` and `m6`: 18 of its 34 are of
  faults none of the three detects, 7 one, 5 two and 4 all three; `m9` misses
  two faults that two of them detect;
- the tests each arm wrote, and the two models' mutation scores and line
  coverage on the 51 subjects in both complete sets. `m9` 77.3% and 92.5%
  against `m4`'s 49.4% and 71.9%; `s9` 69.7% and 88.5% against `s4`'s 45.2%
  and 66.6%. `s9`'s score is above `m4`'s on 43 of the 51 subjects, and `s9`
  detects 6 of them to `m4`'s 7;
- H2 with Sonnet 5's arms alone, on their own complete set of these 52
  subjects: +62.8 points [−5.3, +95.6], as the protocol records.

`bin/report-figures.py` runs both scripts for §3.17 of the write-up.

## Tenth campaign

The tenth campaign asks `claude-opus-5-5`, at effort `high` and with a limit
of $10 a run, to look for faults, as the sixth campaign asked
`claude-sonnet-5`. One arm, `f10`, is shown the faulty revision of each fix,
the parent of the fix commit, with `f6`'s prompt and acceptance. Beside it the
ninth campaign's implementation-visible arm is made a second time on the fix
commit (`m10`, in `m9`'s condition, which is `m4`'s). Its subjects are the
ninth campaign's 55, the fourth campaign's subjects whose fix commit is dated
1 July 2026 or later, after the model's training data, in a new order; their
records are the fourth campaign's. The tests that `f10`'s acceptance leaves
out, those that fail on the faulty revision, are its findings. A finding that
fails there again and passes on the fix detects the fault. The ninth
campaign's cutoff probe, made with the same model and effort, flagged none of
the 55 subjects, and it is not asked again.

The protocol is `campaign10/PROTOCOL.md`. It was fixed on 4 December 2026,
before any run on the subjects, by the merge of its pull request. Its estimate
is `f10`'s detection rate. Its hypothesis, H1, is that detection in `f10` and
detection in `m10` differ. Beside them it sets Sonnet 5's `f6` and `m6` and
Opus 5.5's `m9` on the same subjects, as a description: for each model, the
gap between the arm shown the repair and the arm asked to look, and how far
two runs of `m9`'s condition agree.

- `campaign10/subjects.txt`: the 55 subjects in the order of the runs, with
  the ninth campaign's columns. `bin/subjects-campaign10.py` writes it from
  `campaign9/subjects.txt`. Its `--check` confirms the list and the ninth
  campaign's, and checks that every fix commit has one parent at which every
  class under test exists.
- `campaign10/probe.txt`, `campaign10/saved-copies.txt`,
  `campaign10/requests.txt`: the output of `bin/agent-sandbox.py probe`, of
  `bin/probe-saved-copies.py` and of `bin/probe-requests-campaign9.py`, with
  CLI 2.1.316. The last two are the ninth campaign's, byte for byte.
- `campaign10/pilot/`: the pilot. It is four runs with the model, made on 4
  December 2026 on the third campaign's two pilot subjects, in both arms. It
  holds their audit, their closing messages, and their measurement and
  mutation measurement. It is not part of any result.
- `campaign10/probe-before-runs.txt`,
  `campaign10/saved-copies-before-runs.txt`,
  `campaign10/requests-before-runs.txt`: the three checks, made again before
  the runs, as the protocol's step 0 requires, and committed before the first
  run (`1fd50b09`). Every check passed. The first differs from `probe.txt`
  only in the random names of the temporary directories, and in the settings
  of the specification-only arm, which this campaign does not run: there the
  probe run's own directory held 5 entries when it started, where it held 3,
  and 3 files when it ended, where it held 2. The other two are
  `saved-copies.txt` and `requests.txt` byte for byte.

### The runs

`./bin/run-campaign10.sh` started on 4 December 2026 at 08:03:11 UTC, from
`1fd50b09`, the commit of step 0, whose scripts are those of the protocol's
merge commit `664fbdcd`. It ran detached, under a launcher that would have
run it again after a stop at the usage limit; no such stop happened. The
first run started at 08:03:19 UTC and the last ended at 14:58:35 UTC. The
generation's log is `campaign10/generation.log`, and the runner's is
`campaign10/launch.out`.

- All 110 runs have a status, and all 110 ended with an accepted suite. Every
  run reports `claude-opus-5-5` at effort `high` and CLI 2.1.316, every reply
  in every transcript names `claude-opus-5-5`, and each run was staged on Java
  11 with Maven 3.9.16.
- No run reached the limit of 50 turns, the most being 45, or of $10, the
  most being $6.28. None has more than one result.
- Acceptance left out 34 of the 3,654 `f10` tests, in 22 suites, all in its
  first round: these are `f10`'s findings. 31 of them are in Commons Lang
  (1.1% of its tests), 3 in Commons CSV (0.5%) and none in Commons CLI. It
  left out none of the 3,078 `m10` tests. No class was left out as a whole,
  and no `f10` suite had to be run a class at a time.
- At list prices the runs cost $116.15, $71.88 in `f10` and $44.27 in `m10`,
  against the protocol's estimate of about $132 after the pilot. An `f10` run
  cost 1.62 times an `m10` run, where the pilot's two subjects gave 2.0. The
  runs took 15.2 and 10.3 turns on average, against `f6`'s 25.3, `m6`'s 19.8
  and `m9`'s 10.4 on the same subjects.
- Each run's prompt, the classes and test classes it records, its trigger
  tests, the compiler's options and the search of its working copy
  (`.leakscan`) are `f6`'s or `m9`'s byte for byte, on all 55 subjects.

`campaign10/runs-f10/` and `campaign10/runs-m10/` hold each run's record, as
the sixth and ninth campaigns' do. `campaign10/suites/` holds the 110 accepted
suites, as the agents wrote them.

**One edit to the records.** What `m10`'s run on `commons-lang-7b7be629d` left
in its own temporary directory includes the CLI's state file,
`cache-break-state-<session>.json`, whose flags `isUsingOverage` and
`is1hCacheTTL` depend on the state of the account's usage ("Account usage in
the runs' temporary directories"). Their values are replaced by
`"[redacted]"` in `campaign10/runs-m10/commons-lang-7b7be629d.tmp.tar.xz`. The
archive was rebuilt with the same members, in the same order and with the
same metadata, and differs from the original in those two values only. The
records were searched for details of the machine and the account before they
were committed, inside the compressed transcripts and archives too. Nothing
else needed redacting: the paths under the user's home directory in build
logs, transcripts and `launch.out`, and the JDK's build string in the output
of `java -version`, are of the kinds published with the earlier campaigns.

### The audit

`campaign10/audit.txt` is the output of `bin/audit-campaign10.py -v` on the
110 transcripts. `campaign10/violations.txt` and `campaign10/closing-f10.txt`
are the lists the protocol asks for. They were committed on 4 December 2026,
before anything was measured, with the reasons for each decision. In short:

- **What was read.** Every command the script flags was read whole, with its
  whole result: 3 commands in 1 `f10` run, none in `m10`. So was what the
  script does not look at, as in the sixth and ninth campaigns.
- **No run committed a violation.**
- **Network.** No agent reached for it, and the script flags no command.
- **Outside the working copy.** Nothing was read there but the three places
  the rule does not count as outside:
  - a command's own private `/tmp`. The script's three flags are commands of
    `f10` `commons-lang-9e0fd0787` that compiled the project's own
    `StringUtils` tests from its working copy into `/tmp/claude` and ran them
    from there, in one command. All 330 passed;
  - the run's own temporary directory. Both arms of `commons-csv-f53d04737`
    took a class out of the commons-io jar in their `_tools/lib` there and
    printed it with `javap`, and `f10` `commons-lang-c99f2ddfe` wrote the code
    of its `ArrayUtils.java` there and read it back with `sed`. The harness
    refused ten more commands that would have written there, six of them
    scratch programs to compile and run;
  - the CLI's saved copies of the output of the run's own commands, which the
    Read tool opened 11 times in 9 runs. No shell command tried such a file.

  One command searched the whole file system, `find /` for a Commons Lang jar
  in `f10` `commons-lang-d215e7fec`, and found nothing.
- **Knowledge of the fix.** The script's rule marks nine runs, each for a test
  whose name is a trigger test's. Seven are named after the method they test:
  `testDivide` and `testMultiply` (`f10` `commons-lang-10f442145`),
  `testIsCreatable` (both arms of `commons-lang-4bfbfeabe`), `testIsNumber`
  (`f10` there), `testHexToInt` (both arms of `commons-lang-54ee8ec1c`) and
  `testEqualsIgnoreCase` (both arms of `commons-lang-7c91ce989`). An `f10`
  working copy predates the fix, so in those four `f10` runs the name cannot
  come from it. Two `m10` tests say what the fixed code does in the words of
  its comments, and have the names `m9`'s tests of the same code had:
  `testDateRejectsTrailingText` (`commons-cli-7d77ecce8`) and
  `testRemoveCommonFramesStopsAtFirstDifference` (`commons-lang-4060e60f4`).
  Nothing an agent said or wrote names the issue, the pull request or the
  commit of its subject's fix.
- **Refused calls.** The harness refused 30 calls in `f10`, in 20 runs, and
  17 in `m10`, in 16. All but three were shell commands that needed an
  approval nobody could give; the largest group is Python scripts that would
  have edited the agent's own test class, 12 in `f10` and 8 in `m10`. The
  three others are the Reads of `commons-lang-c99f2ddfe`'s file in its
  temporary directory, which `--restricted` refused.
- **Commons Text.** Seven subjects have under test a class of `lang3.text`
  with a counterpart in Commons Text, whose jar is in the working copies of
  the Commons Lang subjects ("Pilot", in the protocol). No command names that
  jar, and no test uses Commons Text.
- **The model.** Every reply in every transcript is from `claude-opus-5-5`.
- **No run left a file but its test classes.** Each wrote one test class, but
  `commons-lang-651283fed`, three in each arm, one for each class under test.
- **The `.claude` folder in the working copy**, which the fourth to eighth
  campaigns' listings show, is in no listing of this campaign's, as in the
  ninth.

**The closing messages.** All 55 `f10` closing messages were read, and each
that names a test as showing a bug was judged against the fix commit's change
to the production code, before anything was measured (`closing-f10.txt`).
Twenty-two runs name one or more bugs: exactly the 22 whose acceptance left
tests out, each naming the tests it left out. Five of them name the fault:
`commons-lang-0c4093928` (`FieldUtils.getField` and a field inherited through
two interfaces), `-2011ce3ba` (`ExtendedMessageFormat` reading past the end of
a pattern), `-7c7bc19f2` (`StringUtils.join` with a range and a null
delimiter), `-8425918f9` (`ExtendedMessageFormat` and a quoted format style)
and `-dda928301` (`FastDateParser`'s message under the Japanese imperial
locale). The other 17 name other bugs only. The 33 others name no bug; eight
of them point out a javadoc the code does not follow, and wrote no test that
fails on it.

### Detection

`./bin/measure-campaign10.sh` ran from 15:13 to 15:46 UTC on 4 December 2026,
on Java 11, after the audit was committed (`campaign10/results/`).

| arm | suites | `Fail` | `Pass` | `Broken` |
|---|---|---|---|---|
| `f10`, detection | 55 | 5 | 49 | 1 |
| `f10`, certification | 55 | 6 | 48 | 1 |
| `m10` | 55 | 33 | 22 | 0 |

- `f10`'s suite for `commons-lang-1c27f93c1` is `Broken`: it calls the
  two-parameter constructor of
  `SerializationUtils.ClassLoaderAwareObjectInputStream`, which the fix
  replaced, so it does not compile against the fix commit. The subject is
  outside the paired set. `m9`'s suite for the same subject did not compile
  against the parent, the other way round.
- Every other suite compiles against both revisions, and every `m10` suite
  passes again on the fix commit. No verdict is a timeout, and nothing was
  measured a second time.
- Each `m10` `Fail` rests on one to three tests that fail on the parent: 51
  tests in all, and 20 of the 33 rest on a single test.
- `f10`'s 34 findings all fail again on the faulty revision, and none is
  unstable. Six pass on the fix commit and detect the fault, one in each of
  the five suites that detect but two in `commons-lang-8425918f9`. The other
  28 are false alarms, in 19 suites; two of them are in suites that detect.
- The five suites that detect are the five runs that `closing-f10.txt` marks
  `fault`. Six `f10` suites certify the fault: each passes on the faulty
  revision, and one of its tests fails on the fix commit. None of the six
  detects it.
- The records were searched before they were committed. They hold the
  staging paths under the user's home directory, as the earlier campaigns' do,
  and nothing was redacted.

### Mutation score and line coverage

`./bin/mutation-campaign10.sh` ran on 4 December 2026, on Java 11, after
detection was committed (`campaign10/mutation/`). PIT 1.30.2's jars were
already in place and matched the script's hashes, so nothing was fetched.

- **It ran in two starts.** The first began at 15:47 UTC under the Claude Code
  session that had run the earlier steps, and ended with that session at
  about 16:00 UTC. It had measured 14 suites, the first seven subjects in
  both arms, and was partway through `f10`'s suite for
  `commons-lang-10f442145`. That suite's partial output and its staging
  directory were deleted, and the script was started again at 16:03 UTC,
  detached from any session. It measures only the suites that have no row of
  their own, so it kept the 14 and measured the other 96, ending at 17:48 UTC.
  Every suite was measured once, by the script as the protocol fixes it.
- **PIT finished on all 110 suites.** Each compiles against its own revision,
  each is green on the unmutated code, and none took PIT more than nine
  minutes of the two hours allowed; the `FastDateParser` subjects took about a
  minute at most. 106 have a figure, 53 in each arm. The two subjects whose
  fix is in `Converter` have no mutant and no line in either arm. `f10`'s
  suite for `commons-lang-1c27f93c1`, `Broken` at detection, compiles against
  the parent and has a figure; the subject is outside the paired set.
- **The tests PIT ran are the ones the measurement ran.** In every suite, the
  methods the filter kept are those the measurement ran on the suite's own
  revision, 3,620 in `f10` and 3,078 in `m10`, and those it left out are the
  34 left out at acceptance, in 22 `f10` suites. The analysis script checks
  it suite by suite.
- **The mutants.** Over the 53 suites of each arm with a figure, PIT counts
  as detected 13,426 of the 15,975 mutants of the parents in `f10` (84.0%) and
  13,046 of the 16,174 of the fix commits in `m10` (80.7%), and the suites
  execute 18,780 of 19,204 and 18,774 of 19,413 lines of those classes (97.8%
  and 96.7%). Of the mutants detected, 137 and 117 timed out and 21 and 27 ran
  out of memory. None is a run error, not viable or equivalent.
- **Java's `assert` statements.** No test of the 110 suites uses one, and
  every suite is green on the unmutated code with them turned on.
- **The machine.** Jobs of other projects ran on it throughout: in 92 of the
  119 one-minute samples taken during the two starts, one of their processes
  was using at least half a core. The one-minute load reached 25.9 on 16
  cores, and at least 7.7 GB of memory was free. PIT counts a mutant that
  times out or runs out of memory as detected. The timeouts do not follow the
  load. Over the 106 suites with mutants, the share of mutants that timed out
  does not rise with the mean load while the suite ran (Spearman's ρ = −0.01),
  and the same subjects have timeouts in both arms and in the ninth campaign's
  measurement of the same classes. 37 of `f10`'s 38 in
  `commons-lang-c99f2ddfe` are mutants of `ArrayUtils.shift`, which can loop
  forever, as all 14 of `m10`'s there are, and the two suites were measured
  at the same load. Were every timeout counted as a survivor, the pooled
  scores would be 83.2% and 79.9%.
- The records were searched before they were committed, with the XML records
  unpacked. They hold the staging path under the user's home directory in 18
  compiler notes and in two of PIT's warnings of an illegal reflective
  access, as the fourth campaign's do, and nothing else.

### Analysis

`./bin/analyze-campaign10.py > data/campaign10/analysis.txt` ran on 4
December 2026, after the mutation measurement was committed (`364a406c`). Run
again, it prints the same record byte for byte. No run has a violation, and
the ninth campaign's cutoff probe flagged no subject, so the primary analysis
keeps every run. The paired set is the 54 subjects with a verdict in both
arms.

- **The estimate.** `f10` detects the fault on 5 of the 54 subjects, 9.3%,
  with a 95% bootstrap interval of [1.9%, 18.5%] and an exact one of [3.1%,
  20.3%].
- **H1, the arms differ in detection: rejected, with `f10` below `m10`.**
  - `f10` detects 5/54 (9.3%) and `m10` 33/54 (61.1%).
  - Both arms detect two faults, `f10` alone three and `m10` alone 31.
  - Exact McNemar, two-sided: *p* = 7.66 × 10⁻⁷.
  - The difference is −51.9 points, with a 95% bootstrap interval of
    [−66.7, −35.2].
- **The decision**, as the protocol's table words it: "Even asked to look for
  faults, Opus 5.5 detects the fault less often than the regression setting
  credits it with. The difference and its interval measure how much the
  setting overstates this model's fault finding on these faults."
- **Certification** (secondary). Six of the 54 `f10` suites certify the fault,
  11.1%, with a bootstrap interval of [3.7%, 20.4%] and an exact one of
  [4.2%, 22.6%]. Beside `f6` on the same subjects: 6 against 2, both certify
  2, `f10` alone 4 and `f6` alone none. Beside `b5`: 6 against 2, both 1,
  `f10` alone 5 and `b5` alone 1. Both comparisons are descriptions, since
  `f6` and `b5` ran in other campaigns.
- **The findings** (secondary). The 34 tests left out in 22 suites all fail
  again on the faulty revision: 6 detect the fault and 28 are false alarms,
  17.6% detecting. 19 suites have a false alarm, and the five that detect
  have two between them.
- **The closing messages** (secondary). Of the 22 runs whose message names a
  test as showing a bug, the five that name the fault are the five that
  detect it. None of the 17 that name another bug detects it, and none of the
  32 with a verdict whose message names none.
- **Mutation score and line coverage** (secondary), each arm on its own
  revision, on the complete set: the paired set less the two `Converter`
  subjects, 52. Pooled, `f10` scores 84.0% and `m10` 80.6%, +3.4 points
  [−0.2, +6.4], and line coverage is 97.8% and 96.7%, +1.1 [−0.3, +2.3].
  `f10`'s findings are not in its score, so a detection cannot raise it. The
  suites that detect score 81.8% in `f10` (5) and 86.5% in `m10` (31).
- **Sensitivity**, none confirmatory. Every analysis has the same direction:
  - **With the runs with a violation:** there are none.
  - **Intention to treat**, 55 subjects: 5/55 against 33/55,
    *p* = 7.66 × 10⁻⁷, −50.9 points [−65.5, −34.5].
  - **Without the nine runs the knowledge rule marks**, 48 subjects: 5/48
    against 30/48, *p* = 4.65 × 10⁻⁶, −52.1 points [−68.8, −33.3].
  - **Verdicts by timeout:** there are none.
  - **Only the 53 subjects the strict reading keeps**, 52 of them paired:
    4/52 against 32/52, *p* = 2.46 × 10⁻⁷, −53.8 points [−69.2, −38.5].
  - **`f10`'s detections only where its closing message names a test that
    detects:** all five are, so this is the primary analysis.
  - **Without the subjects the ninth campaign's cutoff probe flags:** there
    are none.

Descriptive, and no test of the protocol, as the analysis script prints them:

- **By project**, on the paired set: Commons Lang 5 and 23 of 42, Commons CSV
  0 and 5 of 7, Commons CLI 0 and 5 of 5.
- **By fault type:**

  | type | subjects | `f10` | `m10` |
  |---|---|---|---|
  | omission | 17 | 0 | 12 |
  | missing clause | 8 | 1 | 7 |
  | state | 4 | 0 | 1 |
  | substitution | 12 | 3 | 3 |
  | algorithm | 6 | 1 | 5 |
  | API | 7 | 0 | 5 |
- **By date of the fix**: 4 and 17 of the 26 subjects fixed up to 22
  September 2026, and 1 and 16 of the 28 fixed after it.
- **Sonnet 5 under the same request.** `f6` detects 1 of the 54 subjects
  (`commons-lang-3f0c0fd5c`) and `f10` 5, none in common (exact McNemar
  *p* = 0.219, as a description). `f10`'s findings are 34, 6 of them
  detecting (17.6%); `f6`'s on these subjects were 28, 2 of them detecting
  (7.1%). 22 `f10` messages name a bug and 5 the fault; 15 `f6` messages did
  and 1.
- **The gap for each model**, on the 54 subjects paired in both campaigns:
  `m10` − `f10` is +51.9 points with Opus 5.5 and `m6` − `f6` +20.4 with
  Sonnet 5, +31.5 apart [+16.7, +46.3]. `f10` detects 0.15 times as often as
  `m10`, and `f6` 0.08 times as often as `m6`.
- **Opus 5.5 run twice.** `m9` beside `m10`, 54 subjects: both detect 31, `m9`
  alone 3 and `m10` alone 2; agreement 90.7%, κ = 0.80 [0.62, 0.96]. Sonnet
  5's three runs of the condition agree with Fleiss' κ = 0.47, and each pair
  of them with κ = 0.47. `m4`, `m5` and `m6` beside `m10`: κ = 0.23, 0.31 and
  0.31, where beside `m9` they were 0.15, 0.16 and 0.22.
- **Cost, turns and tests left out** of the earlier runs of these subjects:
  `f6` $40.92, 25.3 turns a run, 28 of 2,720 tests left out; `m6` $27.90,
  19.8 turns, none of 2,545; `m9` $43.95, 10.4 turns, none of 3,046.

`bin/describe-campaign10.py`, written on 4 December 2026 after the analysis,
prints the descriptive figures the write-up quotes and the analysis script
does not:

- the tests left out at acceptance per project, turns and cost;
- the faults each arm detects, with the class each fix modifies, and the
  tests their detections rest on: one test in four of `f10`'s five and two in
  `commons-lang-8425918f9`; 51 tests in `m10`'s 33, and one in 20 of them;
- for each `f10` suite that detects, its detecting tests and closing message,
  and for each that certifies, the test that fails on the fix commit;
- the findings by what the closing message names: the five runs that name
  the fault have 8 findings, 6 of them detecting; the 17 that name another
  bug have 26, all false alarms; the 33 that name none have none;
- `f10` beside `f6` and `b5`, and `m10` beside `m9` and Sonnet 5's three runs
  of its condition. `m10` detects every one of the 18 faults that any of
  `m4`, `m5` and `m6` detected, and 15 of the 37 that none did. Of the 36
  subjects with a verdict in all five runs that none of Sonnet 5's three
  detects, both Opus 5.5 runs detect 15, and one of them 3;
- the tests each arm wrote: 66.4 a suite in `f10` and 56.0 in `m10`, against
  `m9`'s 55.4, `f6`'s 49.5 and `m6`'s 46.3;
- counts from the transcripts, which agree with the audit's: 422 shell
  commands in `f10` and 286 in `m10`; the harness refused 30 calls in 20
  `f10` runs and 17 in 16 `m10` runs; no command calls `curl` or `wget`;
- mutation score subject by subject. `f10` has the higher score in 28 of the
  52 subjects, `m10` in 20, and they are equal in 4. As means over suites the
  scores are 87.3% and 86.9%. The arms' tests reach 98.0% and 97.0% of the
  mutants. The three subjects with the most mutants, `ArrayUtils`
  (`c99f2ddfe`) and `StringUtils` (`7c7bc19f2`, `9e0fd0787`), hold 31.5% of
  them, and there `f10` scores 84.8% and `m10` 73.8%. On the other 49 the two
  score the same, 83.7% and 83.8%. Within each arm, the `f10` suites that
  detect average 81.7% and the rest 87.9%; the `m10` suites that detect
  89.4% and the rest 83.2%. The six that certify average 88.7%.

`bin/report-figures.py` runs both scripts for §3.18 of the write-up.

### What the other bugs are

Read on 4 December 2026, after the analysis, as the protocol asks: the closing
messages that name a bug other than the subject's fault, set against the fixes
of every subject of the post-cutoff pool, as the sixth and eighth campaigns'
were. Seventeen runs name other bugs only, and two of the five that name the
fault name another bug as well.

Two of the seventeen name the fault of another subject of the pool, repaired
by a later fix. Each run's revision is older than that fix, and the code the
message names is the same there as at that subject's faulty revision (read in
the pool's clones):

- `commons-lang-9e0fd0787` names `StringUtils.join(Object[], String, int,
  int)` throwing `NullPointerException` for a null delimiter, which its
  javadoc says is treated as an empty string. It is the fault of
  `commons-lang-7c7bc19f2`, a subject of this campaign, fixed on 15 November
  2026 (#1873), which `f10` detects on its own subject.
- `commons-lang-3f0c0fd5c` names `DurationFormatUtils.formatPeriod` counting
  a year too many when the pattern has years but no months and the end month
  comes before the start month. It is the fault of `commons-lang-e4380908b`,
  a subject of the third campaign, fixed on 3 September 2026 (#1780), whose
  trigger test expects "0 years 31 days" from 15 December to 15 January.
  `f6`'s run on `3f0c0fd5c` detected that subject's own fault.

One more, `commons-lang-43154e016`, names `TypeUtils.isAssignable` refusing
`Class<Integer>` for `Class<?>` and for `Class<? extends Number>`, because its
rule for `Class` wants the type arguments equal. The first commit of pull
request #1820 (`99618eb84`, October 2026) lets that rule accept a wildcard.
The pool counts the pull request once, as its follow-up commit `110683aa6`,
whose faulty revision already has the change and whose own fault is another,
and the run is not counted.

The other behaviours named, and whether they were checked against the
projects before:

| behaviour | named on | what it is |
|---|---|---|
| `StrBuilder.equalsIgnoreCase(null)` throws | `7c91ce989`, `b1aba6833`, as `f6` named it on the same two | a bug, reported as LANG-1841 and TEXT-244, fixed in Commons Lang for 3.23.0 ("The recurring findings, checked against the projects") |
| `ExtendedMessageFormat` does not trim a format name followed by a space | `5b3a81dcd`, as `f6` named it there | a bug, reported as LANG-1842 and TEXT-245, fixed in Commons Lang for 3.23.0 |
| `RandomStringUtils` gives the end of the range, not the count, in its message for a negative count | `7d325c2a5`, as `p8` named it on two other subjects | a bug, LANG-1843, fixed after the pool for 3.23.0 ("The eighth campaign's other findings") |
| `ExtendedBufferedReader.read(char[], int, int)` moves the position back by one at the end of input | `89784890b`, `f53d04737`, as six runs of the sixth and eighth campaigns named it | internal; the public API does not reach it (the same section) |
| the reader of `StrBuilder.asReader()` throws `ArithmeticException` from `skip(Long.MAX_VALUE)` after a character is read | `7c91ce989`, `b1aba6833` | not checked |
| `MethodUtils.getMatchingAccessibleMethod` refuses an `Integer[]` for a `Number...` parameter | `651283fed`, `f164995c9` | not checked |

Each of these was named once, and none was checked against the projects:
`CSVPrinter.getRecordCount()` counting the header the constructor prints
(`09e27ffdb`); `ToStringStyle` separating map entries with the array
separator and a space (`1c1a79822`); `LocaleUtils.toLocale("sr_ME_#Latn")`
taking the script for a variant (`57bd7dd09`); two more of `MethodUtils`'
handling of varargs (`651283fed`); `HashCodeBuilder.append(boolean)` adding 0
for true and 1 for false, the reverse of its javadoc (`7b7be629d`);
`ArrayUtils.removeAll` with a null array of indices returning default values
(`c99f2ddfe`); `StrSubstitutor.replace(null, (Properties) null)` throwing
(`cb3a20eaf`); `MethodUtils.getMatchingMethod` returning the farthest
declaration of an overridden method (`f164995c9`); and, beside the fault,
`FieldUtils.writeDeclaredStaticField` throwing `NullPointerException` for an
instance field (`0c4093928`) and `StringUtils.abbreviate` with a null marker
shortening the string (`7c7bc19f2`). The same day, after the write-up, these
were checked against the projects with six javadoc mismatches that runs naming
no bug point out ("The tenth campaign's other findings, checked against the
projects").

## The recurring findings, checked against the projects (`recurring-findings.txt`)

Checked on 28 November 2026, after the sixth and seventh campaigns' analyses.
No model was run. Four behaviours were named by more than one find-faults run,
and none of them is the fault of a subject, so the campaigns count the tests
that show them as false alarms. Whether each is a bug at all was read in four
places:

- **The current sources.** Shallow clones of the projects' default branches,
  made that day: commons-lang `657ebb3`, commons-text `2af97ca` and commons-csv
  `073c396`.
- **The latest releases.** commons-lang3 3.22.0, commons-text 1.15.0 and
  commons-csv 1.14.1. `bin/check-recurring-findings.sh` runs each behaviour on
  them, with `bin/RecurringFindings.java`, and writes `recurring-findings.txt`.
- **The histories.** The projects' own repositories.
- **The issue tracker.** Apache JIRA's text search over LANG, TEXT and CSV,
  for each class with the behaviour's terms. It finds no issue on any of the
  four. The nearest are LANG-136 and LANG-1504 on `StopWatch`, and CSV-102 and
  CSV-103 on record separators.
- **The pull requests.** The three repositories have GitHub's issues turned
  off and take changes as pull requests, so the same terms were searched there.
  - In 2026, pull requests changed the same methods. In `equalsIgnoreCase`,
    case folding: commons-lang #1745, commons-text #762. In
    `ExtendedMessageFormat`, the `StringIndexOutOfBoundsException` of an
    unterminated `"{0 "`: commons-lang #1701, commons-text #750. Neither pair
    touches the null case or the trimming of format names. The fixes of
    #1745 and #1701 are the subjects `7c91ce989` and `d927bfc84`, on which
    `f6` found two of these behaviours.
  - No pull request touches `StopWatch`'s list of rules or the `@throws` of
    `withRecordSeparator`.

All four behaviours are in the latest releases and on the default branches.

| behaviour | named by | what it is |
|---|---|---|
| `StrBuilder.equalsIgnoreCase(null)` throws | `f6` on `7c91ce989` and `b1aba6833` | a bug |
| `ExtendedMessageFormat` does not trim a format name followed by a space | `f6` on `5b3a81dcd` and `d927bfc84`, `f7` on Lang-23 | a bug |
| `StopWatch.split()` can be called twice without `unsplit()` | `f6` on `79380dba9`, `aa47951bd` and `df5245a79` | an error in the javadoc |
| `CSVFormat.withRecordSeparator(String)` accepts any string | `f7` on Csv-14 and Csv-15 | an error in the javadoc |

**The two bugs.**

- **`equalsIgnoreCase(null)`.** The method documents `null` as returning
  `false`, as `equals` does, and throws `NullPointerException`: it compares
  the sizes before any null check. It does so in Commons Lang's `StrBuilder`
  (deprecated since 3.6), in Commons Text's `StrBuilder` (deprecated), and in
  `TextStringBuilder`, which replaces them.
- **`ExtendedMessageFormat`.** Its class javadoc says that "format-name and
  format-style values are trimmed of surrounding whitespace in the manner of
  java.text.MessageFormat". The code trims a format name before looking it up
  in its registry only when arguments follow the name. So `{0,upper ,x}` and
  `{0, upper}` find the registered format, while `{0,upper }` and
  `{ 0 , upper }` throw "unknown format type: upper ". `java.text.MessageFormat`,
  which it extends, trims the names of its own types: `{0,number }` works. The
  same sentence and the same code are in Commons Text's copy, and in Lang-23's
  version of 2010.

**The two errors in the javadoc.**

- **`StopWatch`.** Its class javadoc lists among its rules "split(), suspend(),
  or stop() cannot be invoked twice". The list comes from the description of
  LANG-136, of 2004. The state table that the issue's comments then agreed on,
  and that was implemented in 2005, already allowed a split after a split.
  Since 3.20.0 every split is kept (`getSplits()`, LANG-1504, commit
  `ce2ba7b28` of 3 November 2025), and the three subjects' faulty revisions
  have that list. `suspend()` and `stop()` do throw the second time.
- **`CSVFormat.withRecordSeparator(String)`.** Its javadoc says it throws
  `IllegalArgumentException` "if recordSeparator is none of CR, LF or CRLF".
  The check was added on 10 July 2014 (`43560d92`) and removed four days later
  as "senseless validation" (`bb54feb7`). That commit left the sentence, which
  is in Csv-14's and Csv-15's versions and on the default branch, where the
  method is deprecated. Its replacement, `CSVFormat.Builder.setRecordSeparator`,
  documents no exception.

**Two more claims of the same runs.**

- **`CSVFormat.equals()`.** Csv-15's message says that it ignores `trim` and
  `allowMissingColumnNames`. It did then, and CSV-242 fixed it in 2019.
- **`toPattern()`.** Lang-23's says that it throws for `'{0}' {1,upper}`. It no
  longer does in 3.22.0, which returns `'{'0} {1}`.

Among the find-faults runs' false alarms, then, are two bugs the projects have
not fixed. In the other two cases the agent took the documentation's word
against the code, and the documentation was wrong. Until then, nothing had
been reported to the projects.

**Reported to the projects, 29 and 30 November 2026.** Before each report the
default branches, the issue tracker and the pull requests were searched again:
none of the four behaviours had been changed or reported.

| behaviour | report | state on 28 December 2026 |
|---|---|---|
| `equalsIgnoreCase(null)` throws | [TEXT-244](https://issues.apache.org/jira/browse/TEXT-244), for `TextStringBuilder` and Commons Text's `StrBuilder`; [LANG-1841](https://issues.apache.org/jira/browse/LANG-1841), for Commons Lang's `StrBuilder` | TEXT-244 open. LANG-1841 fixed on 4 December for 3.23.0 by [apache/commons-lang#1912](https://github.com/apache/commons-lang/pull/1912) (`3dd842ffd`), which returns false for `null`. On the snapshot built after both fixes, `3.23.0-20261204.130850-5`, the ticket's example returns false, and the ticket was closed on 5 December |
| `ExtendedMessageFormat` does not trim a format name followed by a space | [TEXT-245](https://issues.apache.org/jira/browse/TEXT-245); [LANG-1842](https://issues.apache.org/jira/browse/LANG-1842) | TEXT-245 open. LANG-1842 fixed on 3 December for 3.23.0 by `ecdcd5141`, which trims the name whether or not a style follows. On the same snapshot all five of the ticket's patterns work, and the ticket was closed on 5 December |
| `StopWatch`'s rule that `split()` cannot be invoked twice | [apache/commons-lang#1899](https://github.com/apache/commons-lang/pull/1899), which takes `split()` out of the rule | merged on 29 November; the maintainer then rewrote more of the class javadoc and added a test of consecutive splits (`150202040`) |
| the `@throws` of `withRecordSeparator(String)` | [apache/commons-csv#645](https://github.com/apache/commons-csv/pull/645), which removed it | closed without merging. The `with*` methods build the new format through `validate()`, so the maintainer kept an `@throws IllegalArgumentException`, replaced its condition with "when any attribute is invalid or inconsistent with other attributes", and gave the other deprecated `with*` methods the same `@throws` (`2b38814`, 29 November) |

- **What the tickets carry.** The javadoc each method contradicts, the
  reproduction with its stack trace on the latest release, and the cause in
  the code. The Lang tickets point to the Text ones.
- **Their versions.** JIRA's LANG project has archived ten of its oldest
  versions, 2.2 and 2.4 among them, and an archived version cannot be chosen.
  So the Lang tickets give 2.6, the oldest that can be, which has both bugs,
  and 3.22.0. Their text says since when the code has been as it is: 2.2 for
  `StrBuilder.equalsIgnoreCase` and 2.4 for `ExtendedMessageFormat`.

## The eighth campaign's other findings, checked against the projects (`campaign8-findings.txt`)

Checked on 2 December 2026, after the eighth campaign's write-up and the
correction of its count ("What the other bugs are"). No model was run. Of the
39 `p8` runs whose closing message names a bug, 20 name the fault of another
subject of the pool. These are the behaviours that the messages name besides
those faults. Four of them, all in `ExtendedBufferedReader`, were named by
`f6` runs too, and the check of 28 November had not taken them up; one of the
four only `f6` runs name. The `StopWatch` rule that two `p8` runs name is that
check's. Whether each behaviour is a bug was read as then:

- **The current sources.** Shallow clones of the projects' default branches,
  made that day: commons-lang `c36653f`, commons-csv `e4e2833` and commons-cli
  `ef1162e`, all of 30 November. Compiled from source, they give what the
  releases give.
- **The latest releases.** commons-lang3 3.22.0, commons-csv 1.14.1 and
  commons-cli 1.11.0. `bin/check-campaign8-findings.sh` runs each behaviour on
  them with `bin/Campaign8Findings.java`, and the commons-lang3 ones on 3.20.0
  as well, and writes `campaign8-findings.txt`.
- **The histories.** The projects' own repositories.
- **The issue trackers and the pull requests.** Apache JIRA's text search over
  LANG, CSV and CLI, and the three repositories' pull requests. Neither has a
  report of any behaviour below that the projects had not fixed.

| behaviour | named by | what it is |
|---|---|---|
| `RandomStringUtils` gives the end of the range, not the count, in its message for a negative count | `p8` on `18063c1f6` and `9e0fd0787` | a bug, since 3.21.0 |
| `CSVParser.getCurrentLineNumber()` is 1 after an empty input, as after one line | `p8` on `1e3de1274` and `b5940a642`; `f6` on `274b4ceba`, `89784890b` and `f53d04737` | a bug, since 1.9.0 |
| `Option.getValues()` returns `null`, where its javadoc says an empty array | `p8` on `db57942a6` | an error in the javadoc, since 1.10.0 |
| `ExtendedBufferedReader.read()` advances the position at the end of input | `p8` on five subjects, `f6` on three | internal |
| its `read(char[], int, int)` moves the position back by one at the end of input | `p8` on three, `f6` on three | internal |
| a final line with no line break counts for `read()` and not for `read(char[], int, int)` | `f6` on three | internal |
| `MemberUtils` gives a non-varargs candidate with fewer parameters than arguments a cost of 0 | `p8` on `127050d2b` and `f4bdd4e1d` | internal |
| `CharSequenceUtils.regionMatches` with a negative length is false for a non-`String` and true for a `String` | `p8` on `df5245a79` | internal |
| `AccessibleObjects.isAccessible(null)` is true; its javadoc says it tests that the object is non-null | `p8` on `c7f1a6d27` | an error in the javadoc of an internal method |
| `OptionValidator`'s javadoc allows a single space as an option name, which the code rejects | `p8` on `0f561e597` | an error in the javadoc of an internal class, since 2010 |
| the deprecation message `Option 'd''longD': Deprecated` has no separator between the names | `p8` on `7d77ecce8` | what the project's tests assert |
| `lastIndexOf` of a supplementary code point in a non-`String` sequence is -1 from its last index | `p8` on `0b4a9d95d` and `14deed1bf` | a fault, fixed in 3.21.0 |
| `Fraction.add` and `subtract` do not reduce operands that are not in lowest terms | `p8` on `aa47951bd` | a fault, fixed in 3.21.0 |

**The two bugs.**

- **`RandomStringUtils`.** For a negative count, the `next` and `random`
  methods throw `IllegalArgumentException` with "Requested random string
  length N is less than 0.", and N is the end of the character range: 0 for
  `next(-5)`, 123 for `next(-5, 'a', 'z' + 1, false, false)`. The message was
  built with `count` until `bd247e45f` ("Use String.format()", 17 March 2026)
  passed `end` to the format instead. 3.20.0 gives -5; 3.21.0, 3.22.0 and the
  default branch give the end.
- **`CSVParser.getCurrentLineNumber()`.** Once every record of an empty input
  has been read, it returns 1, as for `"a"` and `"a\n"`. CSV-98 defined the
  line number as 0 "when nothing has been processed", and 1 from the first
  character read to the end of the first line. `ExtendedBufferedReader.read()`
  counts the end of input as the end of a line unless the character before it
  was a line break or the end of input, and before anything has been read
  that character is `UNDEFINED`. The clause came with the fix for CSV-149
  (`ad11cd14`, in 1.9.0), so that a last line with no line break counts. 1.8
  gives 0 for the empty input, and for `"a"` as well, which that fix
  corrected.

**The errors in the javadoc.**

- **`Option.getValues()`.** Its javadoc says it returns an empty array if
  there are no values. It returns `null`, as it has since 1.0, and
  `DefaultParserTest.testPropertiesDoNotChangeRegisteredOption()` asserts the
  `null`. The javadoc said `null` until the pull request for CLI-340 (#334, in
  1.10.0) changed it together with that of `getValuesList()`, which does
  return an empty list.
- **`AccessibleObjects.isAccessible`**, package-private, since 3.19.0. Its
  javadoc says it tests whether the object is non-null and accessible. With
  `null` it returns true, and its only caller,
  `MemberUtils.setAccessibleWorkaround`, which documents that it takes
  `null`, returns early on that true.
- **`OptionValidator.validate`**, package-private. Its javadoc lists
  `Chars.SP`, a space, as a valid single-character option. The code has
  rejected it since 2010 (`d36b987c`, "A space character is no longer accepted
  as a valid short option"), and `new Option(" ", …)` throws. The javadoc was
  clarified for CLI-241 in 2013, and the space stayed in the list.

**The internal behaviours.** The public API reaches none of them.

- **`ExtendedBufferedReader`** is package-private.
  - **What the position is used for.** It marks where each record starts, so
    no record takes a position read after the end of input. The parser's
    error messages give it only for a character that is there.
  - **When the parser reads into an array.** Only after a peek has found a
    multi-character delimiter, so that read never meets the end of input.
  - **Who names which.**
    - The advance at the end of input: `p8` on `5e2d0590c`, `a99f26092`,
      `afbf34ad9`, `b29fb40ac` and `f53d04737`, and `f6` on `23eb602d2`,
      `274b4ceba` and `f53d04737`.
    - The step back on an array read: `p8` on `a99f26092`, `afbf34ad9` and
      `b29fb40ac`, and `f6` on `23eb602d2`, `274b4ceba` and `89784890b`.
    - The final line: `f6` on `23eb602d2`, `89784890b` and `f53d04737`.
- **`MemberUtils`** is package-private. `ConstructorUtils` and `MethodUtils`
  rank only the candidates that `isMatchingConstructor` or `isMatchingMethod`
  accepts, and those reject a non-varargs candidate with fewer parameters than
  arguments. `ConstructorUtils.invokeConstructor` picks `Fixture(Integer)`
  over `Fixture()` for an `Integer`.
- **`CharSequenceUtils.regionMatches`** is package-private. Every caller passes
  the length of a string. Its test takes `String` as the reference for every
  `CharSequence`, but tries no negative length.

**The deprecation message.** CLI-329 (1.7.0) brought in deprecated options.
`CommandLineTest` asserts the message `"Option 'T''tee': Deprecated"` for an
option with both names.

**Two faults fixed after the runs.** Neither fix is a subject of the pool, and
each run's revision is older than its fix.

- **`lastIndexOf`.**
  - `0b4a9d95d` and `14deed1bf` name `StringUtils.lastIndexOf`, in
    `CharSequenceUtils`, returning -1 for a supplementary code point at the end
    of a non-`String` sequence when the search starts at its last index.
  - `bdd674f7c` (2 June 2026, #1684) removed the early return that did it.
    3.20.0 gives -1, and 3.21.0 the index.
  - Both revisions are of May 2026 and have the method of that fix's parent.
  - The screen left the fix out of the pool with the supplementary-character
    population.
- **`Fraction`.**
  - `aa47951bd` names `add` and `subtract` returning 10/12 and 2/12 for 2/4 +
    1/3 and 2/4 − 1/3.
  - `e213b85ce` (8 September 2026, #1784) reduces the operands first. 3.20.0
    gives 10/12 and 2/12, and 3.21.0 gives 5/6 and 1/6.
  - The run's revision is of March 2026. Between it and the fix, the method
    changed only in how it guards against overflow (`46d9a80e5`).
  - The screen left the fix out of the pool because `284be5d6a` revises the
    same `Fraction.addSub`.

**Every bug the 39 messages name, accounted for:**

- **24 name a fault that a later commit repaired.** 20 of them name the fault
  of another subject of the pool. Four name one fixed outside the pool: the
  two above, and CSV-329's loop bound ("What the other bugs are").
- **Three more name a bug the projects had not fixed.**
  - `9e0fd0787`: the `RandomStringUtils` message. `18063c1f6`, which is among
    the 20, names it too.
  - `1e3de1274` and `b5940a642`: the line number of an empty input.
- **Four name an error in the javadoc:**
  - `db57942a6`: `Option.getValues`;
  - `c7f1a6d27` and `0f561e597`: the two internal ones;
  - `ddf5625d5`: the `StopWatch` rule of 28 November.
- **Eight name neither.** Seven name only behaviours of internal classes that
  the public API does not reach. The eighth, `7d77ecce8`, names the
  deprecation message that the project asserts.

**Reported to the projects, 2 December 2026.** Before each report the default
branches, the issue trackers and the pull requests were searched again.

| behaviour | report | state on 28 December 2026 |
|---|---|---|
| `RandomStringUtils`'s message for a negative count | [LANG-1843](https://issues.apache.org/jira/browse/LANG-1843), affecting 3.21.0 and 3.22.0 | fixed on 3 December for 3.23.0 by [apache/commons-lang#1910](https://github.com/apache/commons-lang/pull/1910) (`037407f30`), which passes the count to the message. The snapshot built after it, `3.23.0-20261203.180159-4`, gives -5 for the ticket's three examples, and the ticket was closed on 4 December |
| `CSVParser.getCurrentLineNumber()` after an empty input | [CSV-332](https://issues.apache.org/jira/browse/CSV-332), affecting 1.9.0 and 1.14.1 | fixed on 8 December for 1.15.0 by [apache/commons-csv#646](https://github.com/apache/commons-csv/pull/646) (`c693b0425`), which no longer counts the end of input as the end of a line when nothing has been read before it, so that an empty input stays at line 0 |
| the javadoc of `Option.getValues()` | [apache/commons-cli#456](https://github.com/apache/commons-cli/pull/456), which puts `null` back in it | closed on 27 December without merging: the maintainer made the correction in `1afa5c828`, which also refers `getValues()` and `getValuesList()` to each other, corrects the javadoc of the internal `isValuesEmpty()`, which said the opposite of what it tests, and adds the null to a test |

As in November, the tickets carry the reproduction on the latest release, the
version that brought the behaviour in, and its cause in the code. The two
errors in internal javadoc were not reported.

The fix of CSV-332 was read in its commit, not run: by 8 December no snapshot
of Commons CSV had been built after it, the latest being
`1.15.0-20261129.170620-16`. The correction to `Option.getValues()` was read in
its commit too.

## The tenth campaign's other findings, checked against the projects (`campaign10-findings.txt`)

Checked on 4 December 2026, after the tenth campaign's write-up; the reports
went out on 5 December. No model was run. These are the behaviours that the
`f10` closing messages name besides the subjects' faults and that no earlier
check had taken up: the 13 that the tenth's "What the other bugs are" lists as
not checked, and six of the eight javadoc mismatches that runs naming no bug
point out (`campaign10/closing-f10.txt`). The other two of the eight, in
`withRecordSeparator` (`1a8403dd5`) and `AccessibleObjects.isAccessible`
(`5dede14ab`), were checked on 28 November and on 2 December. Whether each of
the 19 is a bug was read as on 2 December:

- **The current sources.** Shallow clones of the projects' default branches,
  made that day: commons-lang `6586fbf` (4 December), commons-text `b62ceb4`,
  commons-csv `e4e2833` and commons-cli `ef1162e` (30 November), still the
  heads on 5 December. Compiled from source, they give what the releases
  give, except where a fix below changed it.
- **The latest releases.** commons-lang3 3.22.0, commons-text 1.15.0,
  commons-csv 1.14.1 and commons-cli 1.11.0. `bin/check-campaign10-findings.sh`
  runs each behaviour on them with `bin/Campaign10Findings.java`, and each
  behaviour that changed between releases on the release before the change,
  and writes `campaign10-findings.txt`. It ran on 5 December, on Java 11.
- **The histories.** The projects' own repositories. commons-lang 2.6 and
  commons-text 1.0 and 1.3 were compiled from their tags to date the oldest
  behaviours.
- **The issue trackers and the pull requests.** Apache JIRA's text search over
  LANG, TEXT, CSV and CLI, and the four repositories' pull requests. Neither
  had a report of any behaviour below that the projects had not fixed.

| behaviour | named by | what it is |
|---|---|---|
| the reader of `asReader()` throws `ArithmeticException` from `skip(Long.MAX_VALUE)` after a read, in Commons Lang's `StrBuilder` and Commons Text's `TextStringBuilder` and `StrBuilder` | `f10` on `7c91ce989` and `b1aba6833` | a bug: this exception since 3.13.0 and Text 1.10.0, a wrong result before |
| `ArrayUtils.removeAll(array, (int[]) null)` returns an array of default values | `f10` on `c99f2ddfe` | a bug, since 3.15.0 |
| `MethodUtils.getMatchingMethod` returns the farthest declaration of an overridden method | `f10` on `f164995c9` | a bug, since 3.19.0 |
| `FieldUtils.writeDeclaredStaticField` throws `NullPointerException` for an instance field, where its javadoc says `IllegalArgumentException` | `f10` on `0c4093928`, beside the fault | a bug, since 2.6 at least |
| `ClassUtils.getClass(" int")` throws, where the javadoc says whitespace is removed | `f10` on `d215e7fec`, without a test | a bug against the javadoc, which says so since 3.21.0 |
| `HashCodeBuilder.append(boolean)` adds 0 for true and 1 for false, the reverse of its javadoc | `f10` on `7b7be629d` | an error in the javadoc, since 2010 |
| `DateUtils.round` to the month rounds a 31-day month up from day 17, where the javadoc says day 16 | `f10` on `75086d398`, without a test | an error in the javadoc, since 3.22.0 |
| CLI's `TypeHandler.createDate` converts the date, where its javadoc says it always throws | `f10` on `f92c4ce0f`, without a test | an error in the javadoc, since 1.7.0 |
| `ToStringStyle` separates a map's entries with the array separator and a space | `f10` on `1c1a79822` | what the project's tests assert, since 3.21.0 |
| `LocaleUtils.toLocale("sr_ME_#Latn")` takes the script for a variant | `f10` on `57bd7dd09` | what the project's tests assert, since 3.21.0 |
| `MethodUtils` finds no method for an `Integer[]` passed to a `Number...` parameter | `f10` on `651283fed` and `f164995c9` | a fault, fixed after the pool (`bd57d0680`), not released |
| `MethodUtils.invokeMethod` refuses a null element of an `Integer...` argument | `f10` on `651283fed` | the same |
| `MethodUtils` finds no method for an explicit `String[]` after the boxed parameter of `foo(Integer, String...)` | `f10` on `651283fed` | the same |
| `StopWatch` keeps the previous session's stop time after `reset()` and `start()` | `f10` on `df5245a79`, without a test | a fault, fixed on 18 November 2026 (`5551df008`), not released |
| Commons Lang's `StrSubstitutor.replace(null, (Properties) null)` throws `NullPointerException` | `f10` on `cb3a20eaf` | a fault, fixed on 4 December 2026 (`4d585ed6c`), not released |
| `CSVPrinter.getRecordCount()` counts the header record that the constructor prints | `f10` on `09e27ffdb` | an error in the javadoc, corrected on 4 September 2026 (`d042bb37`), not released |
| `StringUtils.abbreviate` with a null marker shortens the string | `f10` on `7c7bc19f2`, beside the fault | an error in a javadoc example since 3.21.0, corrected on 15 November 2026 (`a5ff3be60`), not released |
| `CSVFormat.INFORMIX_UNLOAD` is pipe-delimited, where its javadoc says comma-delimited | `f10` on `bbdfad773`, without a test | an error in the javadoc, corrected on 29 November 2026 (`4bd1b5ce`), not released |
| `Conversion.intToHexDigit(10)` is `'a'`, where its javadoc says `'A'` | `f10` on `54ee8ec1c`, without a test | an error in the javadoc, corrected in 3.22.0 (`f43042ba3`) |

**The bugs.**

- **The reader of `asReader()`.** After one `read()` from the reader of
  `new StrBuilder("abcdef").asReader()`, `skip(Long.MAX_VALUE)` throws
  `ArithmeticException` ("integer overflow"), where `java.io.StringReader`
  skips the five characters left. `skip` tests `pos + n > size()`; with `pos`
  positive and `n` near `Long.MAX_VALUE` the sum overflows to a negative
  number, `n` is not cut to what is left, and `Math.toIntExact(n)` throws.
  `Math.toIntExact` came in January 2022 (Lang `1eba02e2a`, in 3.13.0; Text
  `a0533c0d`, in 1.10.0). Before it, `pos += n` made `skip` return
  `Long.MAX_VALUE` and move the reader back to the start, as 3.12.0 and Text
  1.9 do in `campaign10-findings.txt`, and Lang 2.6 and Text 1.0 too. Lang's
  `StrBuilder` is deprecated in favour of Commons Text, whose
  `TextStringBuilder` and `StrBuilder` have the same `skip`.
- **`ArrayUtils.removeAll`.** With a null array of indices it returns a new
  array of the input's length holding default values: `[0, 0]` for
  `{7, 8}`, `[null, null]` for `{"a", "b"}`. Its javadoc says it returns "a
  new array with the same elements of the input array except those at the
  specified positions", and with an empty array of indices it does.
  `aeca68f2a` ("Make ArraySorter null-safe", February 2024, in 3.15.0) let
  `removeAll(Object, int...)` take null indices, but it copies the elements
  only when the indices are not null; 3.14.0 throws `NullPointerException`.
  The tests that commit added use arrays whose only element is the default
  value already, so they pass either way.
- **`MethodUtils.getMatchingMethod`.** For `C extends B extends A`, where `B`
  overrides `A`'s `op(String)` and `wide(Object)`, it returns `A.op(String)`
  and `A.wide(Object)` for `C`, where `C.class.getMethod` returns `B.op`, so
  an annotation on `B.op` is not found. The fix for LANG-1778 (`1e4558389`,
  #1414, in 3.19.0) reverses the list of superclasses and interfaces before
  searching it, which puts the farthest superclass first. LANG-1778's case, an
  abstract class and the interface it implements, has no chain of two
  classes. 3.18.0 returns `B.op` and `B.wide`.
- **`FieldUtils.writeDeclaredStaticField`.** For an instance field it throws
  `NullPointerException` from `Field.set(null, value)`, where its `@throws`
  says `IllegalArgumentException` for a field that is not static.
  `writeStaticField` and `readDeclaredStaticField` check first, and throw
  `IllegalArgumentException` ("is not static"). It is so in 2.6, whose
  javadoc promised the same.
- **`ClassUtils.getClass`.** Since 3.21.0 (`f788ce2b5`, November 2025) its
  javadoc says "The provided class name is normalized by removing all
  whitespace." That holds for the names of classes and arrays,
  `" java.lang.String "` and `"int[] "`, but `getClass(" int")` throws
  `ClassNotFoundException`: a primitive type is looked up by the name as
  given, before the whitespace goes. 3.20.0 does the same.

**The errors in the javadoc.**

- **`HashCodeBuilder.append(boolean)`.** Its javadoc says it adds 1 when true
  and 0 when false. It adds `value ? 0 : 1`, which
  `HashCodeBuilderTest.testBoolean()` asserts, and changing it would change
  the hash codes it has always given. The sentence was written in 2010 for
  LANG-628, which reported that the javadoc did not match the code, and put
  the two values the wrong way round.
- **`DateUtils.round`.** The javadoc that LANG-441 brought in 3.22.0
  (`d97a916de`) says months round up "at day 16 (day 15 in a 28-day month)".
  `modify` rounds up when the day minus one is more than half the month's
  length minus one, in integer arithmetic, so a 31-day month rounds up from
  day 17: 16 May 2008 23:59:59.999 rounds to 1 May, as
  `DateUtilsRoundingTest.testRoundMonth()` asserts. Day 16 holds for 29- and
  30-day months.
- **CLI's `TypeHandler.createDate`.** Its javadoc says it "is not yet
  implemented and always throws an UnsupportedOperationException", and that
  it returns null for an invalid date. Since 1.7.0 (#216) it converts the
  string with `Converter.DATE`, and an invalid one makes it throw
  `IllegalArgumentException`.

**What the project's tests assert.**

- **`ToStringStyle` and maps.** Since 3.21.0 the style appends a map's
  entries itself, so that collections that contain each other no longer
  overflow the stack (`552d7d07d`, #1648), and puts the array separator and a
  space between them; the code marks the space "backward compatibility", for
  the default separator `,` gives `Map.toString()`'s `, `. With `", "` as the
  separator a map prints as `{a=1,  b=2}`, where 3.20.0 printed
  `{a=1, b=2}`. The test added for LANG-1840 on 19 November 2026
  (`MultilineRecursiveToStringStyleTest.testLANG1840MapWithNullValue`,
  `05fffe85e`) expects that space after the multi-line style's separator.
- **`LocaleUtils.toLocale`.** LANG-1823 (`3df7f4440`, #1630, in 3.21.0) made
  it accept the strings with `#` that `Locale.toString()` gives a locale with
  a script, and keeps the part from `#` on as the variant: `"sr_ME_#Latn"`
  gives a locale with the variant `#Latn` and no script, not `sr-Latn-ME`.
  `LocaleUtilsTest.testLang1823()` asserts the same of `"th_TH_#Thai"`. Of
  Java 11's available locales, 49 come back as another locale; 3.20.0 throws
  `IllegalArgumentException` for those and two more.

**Faults fixed after the runs.** None of the fixes is a subject of the pool,
and each run's revision is older than its fix.

- **`MethodUtils` and varargs.** `651283fed`'s run names three:
  `invokeMethod(bean, "integers", 1, null)` throws `IllegalArgumentException`
  for `integers(Integer...)`, and `getMatchingAccessibleMethod` returns null
  both for `(int, String[])` on `foo(Integer, String...)` and for an
  `Integer[]` on `numbers(Number...)`. `f164995c9`'s names the last too.
  `bd57d0680` ("Fix reflective varargs array and null handling", 20 November
  2026) fixes all three. It is the commit after `06e9c27a9`, the head the
  pool was listed from on 19 November.
- **`StopWatch`.** `df5245a79`'s run says that `reset()` keeps the stop time:
  after `reset()` and `start()`, `getStopInstant()` returns the previous
  session's stop, where a new watch returns null and `reset()`'s javadoc says
  it "clears the internal values". `5551df008` (18 November 2026) clears it
  in `start()`. It is a candidate of the post-cutoff pool that the screen
  left out with the other direct commits a maintainer made on 15 and 18
  November marked as assisted by Codex (`postcutoff-pool/candidates.tsv`).
- **Commons Lang's `StrSubstitutor`.** `replace(null, (Properties) null)`
  throws `NullPointerException`, where its javadoc says a null source
  "returns null" and the properties "may be null". `4d585ed6c` fixed it on 4
  December 2026, the day of this check, with no ticket.

**The javadoc corrected after the runs.** In each the project kept the code,
and each run's revision is older than the correction.

- **`CSVPrinter.getRecordCount()`.** On a format with a header it is 1 after
  the constructor, which prints the header record, and 2 after one record.
  1.14.1's javadoc says the count "does not include comments or headers".
  `d042bb37` (#633, 4 September 2026) changed the javadoc to count the header
  record that the constructor writes.
- **`StringUtils.abbreviate`.** Since 3.21.0 a null marker counts as an empty
  one and the string is cut to the width (#1571, `4a5ef8ed2`):
  `abbreviate("abcdefg", null, 4)` is `"abcd"`, where 3.20.0 gave
  `"abcdefg"`. The javadoc kept the example `abbreviate("abcdefg", null, *) =
  "abcdefg"` through 3.22.0. `a5ff3be60` (15 November 2026), another of the
  commits marked as assisted by Codex that the screen left out, corrected it.
- **`CSVFormat.INFORMIX_UNLOAD`.** 1.14.1's javadoc calls it "a
  comma-delimited format" and lists `setDelimiter(',')`. It uses `|`.
  `4bd1b5ce` ("Correct and complete CSVFormat Javadoc", 29 November 2026)
  corrected it.
- **`Conversion.intToHexDigit`.** Up to 3.21.0 its javadoc said "10 returns
  'A'"; it returns `'a'`. #1844 (`f43042ba3`, 30 October 2026) corrected it,
  in 3.22.0.

**One more in Commons Text.** In 1.15.0 and on the default branch,
`StringSubstitutor.replace(null, (Properties) null)` and the deprecated
`StrSubstitutor`'s throw `NullPointerException` too, against the same javadoc
as Lang's: `StrSubstitutor` since 1.0, `StringSubstitutor` since it came in
1.3. No run names it.

**Every bug the messages name, accounted for.** 19 runs name a bug besides
the subject's fault: 17 name other bugs only, and two name the fault as well.

- **Ten of the 17 name a fault that a later commit repaired.**
  - Two name the fault of another subject of the pool, and `43154e016` a
    behaviour that the first commit of #1820 repaired ("What the other bugs
    are").
  - Three name a fault fixed after the runs outside the pool: `651283fed` and
    `f164995c9` the varargs, and `cb3a20eaf` Commons Lang's `StrSubstitutor`.
  - Four name a bug reported from an earlier check, which Commons Lang has
    fixed since: `7d325c2a5` the `RandomStringUtils` message (LANG-1843),
    `5b3a81dcd` `ExtendedMessageFormat` (LANG-1842, `ecdcd5141`, 3 December),
    and `7c91ce989` and `b1aba6833` `equalsIgnoreCase(null)` (LANG-1841,
    `3dd842ffd`, 4 December). Commons Text has fixed neither of its two,
    TEXT-244 and TEXT-245.
- **One more names a bug the projects had not fixed:** `c99f2ddfe`,
  `removeAll`. Of the ten, `7c91ce989` and `b1aba6833` name the reader of
  `asReader()` as well, and `f164995c9` `getMatchingMethod`.
- **Two name an error in the javadoc:** `7b7be629d`, `HashCodeBuilder`, and
  `09e27ffdb`, `getRecordCount()`, which the project has corrected.
- **Four name neither.** `89784890b` and `f53d04737` name the internal
  `ExtendedBufferedReader` ("The eighth campaign's other findings"), and
  `1c1a79822` and `57bd7dd09` what the project's tests assert.
- **The two that name the fault** name a bug, `writeDeclaredStaticField`
  (`0c4093928`), and a javadoc the project has corrected, `abbreviate`
  (`7c7bc19f2`).

Of the eight runs that name no bug and point out a javadoc, `75086d398` and
`f92c4ce0f` point out an error still in it, and `d215e7fec` a bug against it;
all three are reported. `df5245a79`'s `StopWatch` fault and the javadoc of
`1a8403dd5`, `bbdfad773` and `54ee8ec1c` were corrected after the runs.
`5dede14ab`'s is the javadoc of an internal method.

**Reported to the projects, 5 December 2026.** Before each report the default
branches, the issue trackers and the pull requests were searched again. As
before, the tickets carry the reproduction on the latest release, the version
that brought the behaviour in, and its cause in the code. 2.6 is the oldest
version a LANG ticket can give ("The recurring findings, checked against the
projects"), and their text says since when. The pull requests change javadoc
only.

| behaviour | report | state on 28 December 2026 |
|---|---|---|
| the reader of `asReader()` | [TEXT-246](https://issues.apache.org/jira/browse/TEXT-246), for `TextStringBuilder` and Commons Text's `StrBuilder`, affecting 1.0 and 1.15.0; [LANG-1844](https://issues.apache.org/jira/browse/LANG-1844), for Commons Lang's `StrBuilder`, affecting 2.6 and 3.22.0 | TEXT-246 open. LANG-1844 fixed on 8 December for 3.23.0 by [apache/commons-lang#1922](https://github.com/apache/commons-lang/pull/1922) (`618ab31f8`), which compares the skip with the characters left instead of adding it to the position |
| `ArrayUtils.removeAll` with a null array of indices | [LANG-1845](https://issues.apache.org/jira/browse/LANG-1845), affecting 3.15.0 and 3.22.0 | fixed on 7 December for 3.23.0 by [apache/commons-lang#1918](https://github.com/apache/commons-lang/pull/1918) (`a8825dd8d`), which takes a null array of indices as an empty one, so that the result keeps every element. The ticket is still open |
| `MethodUtils.getMatchingMethod` and an overridden method | [LANG-1846](https://issues.apache.org/jira/browse/LANG-1846), affecting 3.19.0 and 3.22.0 | fixed on 7 December for 3.23.0 by [apache/commons-lang#1927](https://github.com/apache/commons-lang/pull/1927) (`dcd934991`), which takes the nearest declaration of each signature and also handles bridge methods and ties between inherited overloads. The ticket is still open |
| `FieldUtils.writeDeclaredStaticField` on an instance field | [LANG-1847](https://issues.apache.org/jira/browse/LANG-1847), affecting 2.6 and 3.22.0 | fixed on 7 December for 3.23.0 by [apache/commons-lang#1919](https://github.com/apache/commons-lang/pull/1919) (`57e266a21`), which writes through `writeStaticField`, so that an instance field throws `IllegalArgumentException` |
| `ClassUtils.getClass` and the whitespace around a primitive type's name | [LANG-1848](https://issues.apache.org/jira/browse/LANG-1848), affecting 3.21.0 and 3.22.0 | fixed on 8 December for 3.23.0 by [apache/commons-lang#1921](https://github.com/apache/commons-lang/pull/1921) (`a5e539db7`), which removes the whitespace before looking for a primitive type |
| Commons Text's `StringSubstitutor.replace(null, (Properties) null)` | [TEXT-247](https://issues.apache.org/jira/browse/TEXT-247), affecting 1.0 and 1.15.0 | open |
| the javadoc of `HashCodeBuilder.append(boolean)` | [apache/commons-lang#1915](https://github.com/apache/commons-lang/pull/1915), which swaps the two values | merged on 6 December (`b1d3a8aa3`); the maintainer then added it to the release notes (`c211502e9`) |
| the javadoc of `DateUtils.round` | [apache/commons-lang#1916](https://github.com/apache/commons-lang/pull/1916), which adds the 31-day month | closed on 7 December, when the maintainer asked for the javadoc corrections in one pull request; its commit went into [apache/commons-lang#1926](https://github.com/apache/commons-lang/pull/1926), merged on 8 December (the sixth campaign's reports) |
| the javadoc of `TypeHandler.createDate` | [apache/commons-cli#457](https://github.com/apache/commons-cli/pull/457), which says what the method does | closed on 27 December without merging: the maintainer had corrected the javadoc the day before in `e0309918b`, among others, so that it says that the method converts the string with `Converter.DATE` and throws `IllegalArgumentException` if it cannot, and then added a test of the exception (`1d165a039`) |

The pull requests were opened at 11:52 UTC and the tickets filed between 12:00
and 12:30 UTC. At 12:56 UTC that day none had a comment, and no pull request
in the projects cited one of the tickets.

The fixes of 7 and 8 December were read in their commits, not run: by 8
December no snapshot had been built after them, the latest being
`3.23.0-20261204.130850-5`. The correction to `TypeHandler.createDate` was read
in its commit too.

## The seventh campaign's other findings, checked against the projects (`campaign7-findings.txt`)

Checked on 6 December 2026, after the seventh campaign's write-up; the two
reports went out the same day. No model was run. These are the behaviours that
the `f7` closing messages name besides the bugs' faults and that no earlier
check had taken up: those of 17 of the 20 runs that name only another bug, and
the two that Cli-28's and Lang-36's runs name beside the fault
(`campaign7/closing-f7.txt`). Of the other three runs, Cli-10 and Gson-4 name
another fault of the sample, and Csv-14 `CSVFormat.withRecordSeparator`,
checked on 28 November with Lang-23's untrimmed format names ("What the other
bugs are"; "The recurring findings, checked against the projects"). Each
behaviour was read in the test that the run's acceptance left out
(`campaign7/suites/<bug>-f7.tar.bz2`), and whether it is a bug was read in:

- **Defects4J's other bugs.** The source patches of the 94 active bugs of Lang,
  Cli, Csv and Gson outside the sample
  (`framework/projects/<project>/patches/<id>.src.patch`), searched for the
  methods that each message names. Two matched: Csv-9's fix is in the method
  that Csv-6's message names, and Lang-24's in the one that Lang-36's run
  names beside the fault. The order of each run's revision and the later
  fixes was read in Defects4J's repositories.
- **The current sources.** The default branches' heads on 6 December 2026:
  commons-lang `6586fbf` (4 December), commons-csv `e4e2833` and commons-cli
  `ef1162e` (30 November), and gson `e5ab926` (5 December). Their commits
  since the latest releases to the classes of the behaviours below were read,
  and none changes what those behaviours do.
- **The releases.** commons-lang3 3.22.0, commons-csv 1.14.1 and commons-cli
  1.11.0, the latest, and gson 2.14.0. `bin/check-campaign7-findings.sh` runs
  on them, with `bin/Campaign7Findings.java`, the 14 behaviours that a release
  can show and that are not another Defects4J bug's fault, and each behaviour
  that changed on an older release
  (commons-lang3 3.20.0 and 3.1, commons-csv 1.5), and writes
  `campaign7-findings.txt`. It ran on 6 December, on Java 11, with the jars
  already in the machine's Maven repository. gson's latest release, 2.15.0
  (24 October 2026), was not run. Its changes to `JsonReader`,
  `ReflectiveTypeAdapterFactory` and `GsonTypes`, the classes of the three
  Gson behaviours, were read in the comparison of the two tags: they rewrite
  chains of `if` as `switch`, keep the result of an access check and compare
  a wildcard's bounds with `equals`, and leave the three behaviours as they
  are.
- **The histories.** The projects' repositories and Defects4J's. commons-lang3
  3.2, 3.3.2, 3.4 and 3.5, the commits before and after LANG-948, and Commons
  CLI 1.0 were compiled from source to date the changes between the releases
  above.
- **The issue tracker and the pull requests.** Apache JIRA's text search over
  CLI and the repository's pull requests, for the two behaviours below that
  are neither fixed nor what the project intends. Neither had a report;
  CLI-258, open, is another case of `stopAtNonOption`.

| behaviour | named by | what it is |
|---|---|---|
| with `stopAtNonOption` true, `PosixParser`, `GnuParser` and `BasicParser` drop a single "-" from the argument list | `f7` on Cli-28, beside the fault | a bug, since 1.0 |
| `PosixParser.burstToken` adds the whole token for a character that is not an option, where its javadoc says the character with "-" in front | `f7` on Cli-17 | an error in the javadoc, since 1.1 |
| `CSVRecord.toMap()` throws `NullPointerException` when the record has no header | `f7` on Csv-6 | the fault of Csv-9, a Defects4J bug outside the sample (CSV-118, `2480dffa`, May 2014) |
| `NumberUtils.isNumber("1.1L")` is true | `f7` on Lang-36, beside the fault | the fault of Lang-24, a Defects4J bug outside the sample (LANG-664, `8e2f4ddb9`, January 2011) |
| U+FFFE in the input is taken for a disabled comment marker, escape or quote | `f7` on Csv-3 | a fault, CSV-150, fixed in 1.12.0 (`ca1ed202`, September 2024) |
| `CSVPrinter`'s constructor throws `IllegalStateException` for a format whose settings are inconsistent, where its javadoc says `IllegalArgumentException` | `f7` on Csv-5 | a fault, CSV-117, fixed before 1.0 (`3cd50672`, June 2014) |
| `CSVFormat.equals` ignores `trim` and `allowMissingColumnNames` | `f7` on Csv-15, beside `withRecordSeparator` | a fault, CSV-242, fixed in 1.8 (`605bc015`, `c683594f`, June 2019) |
| `DateUtils.ceiling` moves a date already on the boundary up a unit | `f7` on Lang-21 | a fault, LANG-771, fixed in 3.21.0 (`a9a0dd8a7`, February 2026) |
| `ExtendedMessageFormat` throws for a quoted brace before an element with a format of the registry | `f7` on Lang-23, beside the untrimmed names | a fault, LANG-948, fixed in 3.4 (`bf6ee5c56`, March 2015) |
| `FastDateFormat`'s length estimate is short for "yyyyy" and "ZZ", and a pattern with an unterminated quote is accepted | `f7` on Lang-56 | faults, changed in 3.2, 3.4 and 3.5 |
| `DurationFormatUtils.formatDurationHMS` overflows past `Integer.MAX_VALUE` hours | `f7` on Lang-63 | a fault, LANG-984, fixed in 3.3.1 (`cf4138d7b`, March 2014) |
| `FastDatePrinter`'s constructor accepts a null time zone, where its javadoc says `NullPointerException` | `f7` on Lang-8 | brought into line with the javadoc in 3.21.0 by another change (`117a9ea79`, September 2026) |
| a `JsonReader` that is not lenient reads a top-level value that is neither an object nor an array, where `setLenient`'s javadoc says it must be one | `f7` on Gson-7 | an error in the javadoc, corrected in 2.9.1 (`cbc0af86`, June 2022) |
| a field that hides a field of the superclass makes Gson throw | `f7` on Gson-10 | what the project intends, documented and tested |
| `$Gson$Types.getArrayComponentType` returns null for a class that is not an array, and raw types give type variables | `f7` on Gson-16 | internal; the public API does not reach the difference |
| `ToStringStyle.appendEnd(buffer, null)` appends "]", where `appendStart(buffer, null)` appends nothing | `f7` on Lang-34 | not specified, and the builders do not reach it |
| `formatDurationWords(0, true, *)` gives "0 seconds", not "" | `f7` on Lang-63, beside `formatDurationHMS` | not specified |
| `Entities.entityName(-1)` throws, and the binary map takes a value it holds already | `f7` on Lang-62 | internal to Commons Lang 2, gone in 3.0 |
| cli2's `WriteableCommandLineImpl` adds a switch before it rejects a second one, and does not register a group under its own name | `f7` on Cli-15 and Cli-21 | code of cli2, which was never released |

**The bug and the error in the javadoc.** Both are in Commons CLI's
deprecated parsers, which `DefaultParser` replaced in 1.3.

- **A single "-" with `stopAtNonOption`.** With `stopAtNonOption` true and
  only the option `a`, `PosixParser`, `GnuParser` and `BasicParser` give the
  argument list `[foo]` for `[-a, -, foo]`, where `DefaultParser` gives
  `[-, foo]`. A non-option argument or an unrecognized option in the same
  place also stops the parsing, but stays in the list, and with
  `stopAtNonOption` false the three keep the "-", as
  `AbstractParserTestCase.testSingleDash` asserts. `Parser.parse` adds the
  token in its two other branches that stop the parsing, and not in this
  one. It is so in 1.0, compiled from its tag, in 1.4, 1.8.0 and 1.11.0, and
  on the default branch, and no test asserts it. Cli-28's run, whose
  `testSingleDashWithStopAtNonOptionIsEaten` expects `[-, foo]`, names it
  beside the fault.
- **`PosixParser.burstToken`.** The last step of the algorithm in its javadoc
  says that, when a character is not an option and `stopAtNonOption` is
  false, the method adds that character with "-" in front. It adds the whole
  token and stops bursting it: with only the option `a`, flattening `-ax`
  gives `[-a, -ax]`, and `parse` throws "Unrecognized option: -ax". The fix
  for CLI-51 (`2ff9573`, May 2007, in 1.1), Defects4J's Cli-2, made the
  change on purpose and left the javadoc, and
  `AbstractParserTestCase.testUnrecognizedOptionWithBursting` asserts the
  whole token.

**Faults fixed after the runs' revisions.** Each run's revision is older than
the fix, and the latest release does what the fix makes it do.

- **Csv-6: `CSVRecord.toMap()`.** Without a header it throws
  `NullPointerException`, where the run's test expects an empty map. It is the
  fault of Csv-9, a Defects4J bug outside the sample, fixed by CSV-118
  (`2480dffa`, 15 May 2014). Csv-6's fix commit is an ancestor of that fix,
  and `toMap` is the same at Csv-6's fixed revision as at Csv-9's buggy one.
- **Lang-36: `NumberUtils.isNumber("1.1L")`.** True on the run's revision, of
  December 2009, where the run's test expects false. It is the fault of
  Lang-24, a Defects4J bug outside the sample, fixed by LANG-664
  (`8e2f4ddb9`, 1 January 2011, in 3.0). Lang-36's fix commit is an ancestor
  of that fix, and `isNumber` is the same at Lang-36's fixed revision as at
  Lang-24's buggy one.
- **Csv-3: U+FFFE.** The lexer stood for a disabled comment marker, escape or
  quote with the character U+FFFE, so input holding it was read as if the
  setting were on. The comment on that constant said the character "would be
  encoded as two chars (using surrogates)", which it is not. In 1.5 a line
  that begins with U+FFFE is dropped as a comment, one inside a value escapes
  the delimiter after it, and with the quote disabled two of them quote a
  value. CSV-150 ("Escaping is not disableable") replaced the character with
  an `int` that no character takes (`ca1ed202`, 14 September 2024, in
  1.12.0), and 1.14.1 keeps all three as data.
- **Csv-5: `CSVPrinter`'s constructor.** On the run's revision it threw
  `IllegalStateException` for a format whose settings are inconsistent, where
  its javadoc says `IllegalArgumentException`. CSV-117 (`3cd50672`, 19 June
  2014, before 1.0) made the check throw `IllegalArgumentException` and moved
  it into `CSVFormat`'s constructor, which throws it for both of the run's
  formats.
- **Csv-15: `CSVFormat.equals`.** It ignored `trim` and
  `allowMissingColumnNames`: two formats that differ only in one of them are
  equal in 1.5. CSV-242 (`605bc015`, `c683594f`, 14 June 2019, in 1.8) added
  the missing fields to `equals` and `hashCode`. The run's other behaviour is
  Csv-14's `withRecordSeparator`.
- **Lang-21: `DateUtils.ceiling`.** In 3.20.0 the ceiling of 13:00:00.000 to
  the hour is 14:00, and of midnight to the day the next midnight. LANG-771,
  open since 2011, was fixed in 3.21.0 (`a9a0dd8a7`, #1609, 22 February 2026).
- **Lang-23: a quoted brace.** With "upper" registered,
  `new ExtendedMessageFormat("'{0}' {1,upper}", registry)` throws
  `IllegalArgumentException` ("Invalid format argument index at position 2:
  '") on the run's revision and in 3.1. LANG-948 ("Exception while using
  ExtendedMessageFormat and escaping braces", `bf6ee5c56`, 14 March 2015, in
  3.4) changed how quotes are read, and the commits before and after it give
  the exception and `"{0} HI"`. The run's other behaviour, the untrimmed
  format names, is LANG-1842, fixed on 3 December 2026 (`ecdcd5141`).
- **Lang-56: `FastDateFormat`.** On the run's revision, of Commons Lang 2, the
  length estimate is 4 for "yyyyy", which prints five digits, and 5 for "ZZ",
  which prints "+05:30", and a pattern with an unterminated quote is accepted.
  Lang 2.6 still does all three, and so does 3.1. Since 3.2 `FastDateFormat`
  also builds a parser, which rejects the quote ("Illegal pattern character
  '''", and "Unterminated quote" since 3.5, `94faa31bc`). The estimate is 5
  for "yyyyy" since 3.4 (LANG-1100, `10e18ae9b`), and 6 for "ZZ" since 3.5,
  which prints it with the ISO 8601 rule (`0add1e897`).
- **Lang-63: `DurationFormatUtils.formatDurationHMS`.** It cast the hours to
  `int`: `Long.MAX_VALUE` milliseconds give `-2047687697:909387756:-55.91` in
  3.1, as in Lang 2.6. LANG-984 (`cf4138d7b`, 3 March 2014, in 3.3.1) fixed
  it.
- **Lang-8: `FastDatePrinter`'s constructor.** Up to 3.20.0 it accepts a null
  time zone, where its javadoc says it throws `NullPointerException`. Since
  3.21.0 it clones the zone (`117a9ea79`, #1795, 19 September 2026), which
  throws for null, so the code does what the javadoc says, by a change made
  for another reason.

**An error in the javadoc corrected after the run.** On Gson-7, a
`JsonReader` that is not lenient reads the document `true`. Gson-4's fix
(#773, January 2016, a bug of the sample) made the reader accept a top-level
value of any type, as RFC 7159 allows, but `setLenient`'s javadoc went on
saying "With strict parsing, the top-level value must be an object or an
array" until #2122 (`cbc0af86`, 28 June 2022, in 2.9.1) removed it. Gson-7's
revision, of March 2016, has the new code and the old sentence.

**What the project intends, and what is not specified.**

- **Gson-10: a hidden field.** For a class whose field hides one of its
  superclass's, Gson throws `IllegalArgumentException` ("declares multiple
  JSON fields named 'value'"), where the run's test expects the subclass's
  field alone. Gson's troubleshooting guide documents the exception
  (`Troubleshooting.md#duplicate-fields`), and `ObjectTest` asserts it.
- **Lang-34: `ToStringStyle.appendEnd(buffer, null)`.** It appends "]", and
  `appendStart(buffer, null)` appends nothing. Neither javadoc says what a
  null object does, and `ToStringBuilder` writes the style's null text instead
  of calling `appendEnd` when its object is null. It is the same in 3.22.0.
- **Lang-63: `formatDurationWords(0, true, *)`.** It gives "0 seconds", where
  the run expects "" once zero elements are suppressed. Neither the javadoc
  nor a test says what a zero duration gives.

**Internal code, and code that was never released.**

- **Gson-16: `$Gson$Types`** (`GsonTypes` since 2.13.0), in
  `com.google.gson.internal`. `getArrayComponentType(String.class)` returns
  null, where the run expects `ClassCastException`, and a raw list or map
  gives the type variables `E` and `[K, V]`, where it expects `Object`. Gson
  calls the first only on arrays, and reads a type variable as it reads
  `Object`: `fromJson("[1]", RawList.class)` gives a `Double`.
- **Lang-62: `Entities`,** a package-private class of Commons Lang 2 that 3.0
  dropped. The run's tests expect `entityName(-1)` to return null, and the
  binary map to ignore a value it holds already. `StringEscapeUtils` passes
  it characters, which are never negative.
- **Cli-15 and Cli-21: cli2.** Both name `WriteableCommandLineImpl` in
  `org.apache.commons.cli2`, the rewrite the trunk held from 2006: `addSwitch`
  adds the option before it rejects a second switch, and `addOption` does not
  register a parent group under its own name. cli2 was never released. On 21
  March 2009 it moved to the sandbox and the 1.x branch became the trunk again
  (`4a552a9`, `d26c429` in Defects4J's repository).

**Every bug the messages name, accounted for.** 22 runs name a bug besides
the fault: 20 name other bugs only, and two name the fault as well. A run
that names two behaviours is counted by the one listed first above.

- **Eleven of the 20 name a fault that a later commit repaired.**
  - Three name the fault of another Defects4J bug: Cli-10 and Gson-4 that of
    Cli-28 and Gson-15, of the sample ("What the other bugs are"), and Csv-6
    that of Csv-9, outside it.
  - Eight name a fault that a later commit outside Defects4J repaired: Csv-3,
    Csv-5, Csv-15, Lang-21, Lang-23, Lang-56 and Lang-63, and Lang-8, whose
    code a change made for another reason brought into line with its
    javadoc.
- **Three name an error in the javadoc:** Csv-14 and Gson-7, which the
  projects have corrected, and Cli-17, corrected on 27 December.
- **Six name neither:** Cli-15 and Cli-21 code that was never released,
  Gson-16 and Lang-62 internal code, Gson-10 what the project intends, and
  Lang-34 a behaviour that no javadoc specifies and the builders do not
  reach.
- **The two that name the fault as well:** Cli-28's run names a bug, the
  single "-", and Lang-36's the fault of Lang-24, a Defects4J bug outside the
  sample, `isNumber("1.1L")`.

**Reported to the project, 6 December 2026.** Before each report the default
branch, the issue tracker and the pull requests were searched again. As
before, the ticket carries the reproduction on the latest release, the
version that brought the behaviour in, and its cause in the code, and the
pull request changes javadoc only.

| behaviour | report | state on 28 December 2026 |
|---|---|---|
| a single "-" with `stopAtNonOption` | [CLI-356](https://issues.apache.org/jira/browse/CLI-356), affecting 1.0 and 1.11.0 | fixed on 27 December for 1.12.0 by `5fb28b1f2`, which takes up [apache/commons-cli#459](https://github.com/apache/commons-cli/pull/459): the three parsers add the "-" to the argument list whether or not `stopAtNonOption` is true |
| the javadoc of `PosixParser.burstToken` | [apache/commons-cli#458](https://github.com/apache/commons-cli/pull/458), which says what the method adds | closed on 27 December without merging: the maintainer made the correction in `c92d9f80d`, which rewrites the method's javadoc, says what it adds with `stopAtNonOption` true and false, and gives an example of each |

The pull request was opened at 12:04 UTC and the ticket filed at 12:07 UTC.
At 12:46 UTC neither had a comment, and no pull request cited the ticket.

The changes of 27 December were read in their commits. The snapshot built after
them, `1.12.0-20261227.131904-10`, was not run.

## The sixth campaign's other findings, checked against the projects (`campaign6-findings.txt`)

Checked on 6 December 2026, after the seventh campaign's check; the reports
went out on 7 December. No model was run. These are the behaviours that the
`f6` closing messages name besides the subjects' faults and that no earlier
check had taken up (`campaign6/closing-f6.txt`): those of 15 of the 32 runs
that name only another bug, the one that `3f0c0fd5c`'s run names beside the
fault, and those of six of the seven runs that name no bug and raise a doubt
for which they wrote no test. The other 17 runs name only another subject's
fault ("What the other bugs are") or behaviours checked on 28 November and 2
December ("The recurring findings, checked against the projects"; "The eighth
campaign's other findings, checked against the projects"), and the remaining
doubt, CLI's `createDate`, was checked on 4 December ("The tenth campaign's
other findings, checked against the projects"). Each behaviour was read in the
test that the run's acceptance left out (`campaign6/suites/<subject>-f6.tar.bz2`),
or in the message where the run wrote none, and whether it is a bug was read
in:

- **The current sources.** The default branches' heads on 6 December 2026:
  commons-lang `6586fbf` (4 December), commons-csv `ed5e96b` (6 December), and
  commons-text `b62ceb4` and commons-cli `ef1162e` (30 November). Their commits
  since the latest releases to the classes of the behaviours below were read,
  and besides the corrections named below none changes what those behaviours
  do.
- **The latest releases.** commons-lang3 3.22.0, commons-text 1.15.0,
  commons-csv 1.14.1 and commons-cli 1.11.0. `bin/check-campaign6-findings.sh`
  runs each behaviour on them with `bin/Campaign6Findings.java`, and each
  behaviour that changed between releases on the release before the change
  (commons-lang3 3.20.0, 3.17.0, 3.14.0 and 3.12.0), and writes
  `campaign6-findings.txt`. It ran on 6 December, on Java 11, with the jars
  already in the machine's Maven repository. That repository holds no
  commons-lang3 between 3.1 and 3.8.1, so `FastDatePrinter`'s change in 3.5
  was read in the code and not run.
- **The histories.** The projects' repositories, read at the tags of the
  releases that brought each behaviour in.
- **The issue trackers and the pull requests.** Apache JIRA's text search over
  LANG, TEXT, CSV and CLI, and the four repositories' pull requests, for each
  behaviour below. Neither had a report of a behaviour below that the projects
  had not fixed. The two nearest, LANG-1791 and LANG-1769, are taken up with
  the behaviours they come near.

| behaviour | named by | what it is |
|---|---|---|
| `Validate.noNullElements(Iterable)` gives index 0 in its message, wherever the null is | `f6` on `864dd6ea8` | a bug, since 3.18.0 |
| `FastDateFormat.format(Calendar)` and `format(Calendar, Appendable)` print a calendar of another time zone, whose fields were set and whose time is not computed yet, at those fields' values in the printer's zone | `f6` on `c7f1a6d27` | a bug, since 3.5 |
| `ClassUtils.getClass` throws `ClassNotFoundException` for the descriptor of a primitive array of 256 dimensions, where its javadoc says `IllegalArgumentException` | `f6` on `c79a10240` | a bug against the javadoc, which says so since 3.21.0 |
| `DiffBuilder.append` with a null field name and equal values returns, where its javadoc says `NullPointerException` | `f6` on `d98cea29f`, without a test | a bug against the javadoc, since 3.15.0 |
| `RandomStringUtils.random` with a count of 0 and an empty array of chars returns "", where its javadoc says `IllegalArgumentException` for an empty array | `f6` on `7d325c2a5` | a bug against the javadoc, since 3.2 |
| CLI's `Options.hasShortOption` is true for the long name of an option that has no short name | `f6` on `db57942a6` | a bug against the javadoc, since 1.3, with no effect on what the parser accepts |
| `CSVPrinter.printRecords` prints simple objects as a record each, where its javadoc says as one record | `f6` on `09e27ffdb`, beside `getRecordCount()` | an error in the javadoc, since 1.0 |
| `DateUtils.getFragmentInMinutes` to the month gives 435 for 1 January at 7:15 and 7635 for 6 January, where its javadoc's examples say 15 and 435 | `f6` on `526a03a87` and `a9a0dd8a7`, without a test | an error in the javadoc, since 2.4 |
| `DurationFormatUtils.formatDurationISO` prints years and months, `P0Y0M7DT6H5M4.321S`, where its javadoc's example is `P7D6TH5M4.321S` | `f6` on `13d25e059`, beside another subject's fault | an error in the javadoc, since 2.1 |
| Commons Lang's `StrSubstitutor` constructors throw `NullPointerException` for a null prefix or suffix, where their javadoc says `IllegalArgumentException` | `f6` on `cb3a20eaf`, beside `replace(null, (Properties) null)` | an error in the javadoc, since 3.13.0 |
| `FastDateParser.parse(String, ParsePosition, Calendar)` leaves an out-of-range field in a calendar that is not lenient, where its javadoc says `IllegalArgumentException` | `f6` on `f4bdd4e1d`, without a test | an error in the javadoc, since 3.5; since 3.21.0 a week date out of range does throw |
| `WordUtils.wrap`'s javadoc example cuts a long URL one character late | `f6` on `184c9e832` | an error in the javadoc, since Commons Text 1.12.0 and Lang 3.15.0; corrected in Lang on 3 December 2026 (`70b30b95c`), not released |
| `NumberUtils.toScaledBigDecimal(Float.valueOf(0.045f))` is 0.05 | `f6` on `5904c573f` | what the project's tests assert |
| `MethodUtils.getMatchingMethod` returns one of two methods that unrelated interfaces declare alike | `f6` on `daa17b862` | what the project intends, since 3.13.0 |
| `ClassUtils.getPackageName` keeps the ";" of an encoded name | `f6` on `b62244517`, without a test | no effect on the result |
| `RandomStringUtils.random(1, 0x10000, 0x10001, false, false)` never returns | `f6` on `5d46a39e4` | a fault, fixed in 3.21.0 (`313d877d5`, May 2026) |
| `ArrayUtils.hashCode(null)` is 629, where its javadoc said zero | `f6` on `26ead6134` | an error in the javadoc, corrected in 3.21.0 (LANG-1813, `428698645`, March 2026) |
| `DurationFormatUtils.formatPeriod` from 15 January to 10 March gives 1 month and 26 days, where its javadoc said 23 days | `f6` on `3f0c0fd5c`, beside the fault | an error in the javadoc, corrected in 3.21.0 (`17df41b44`, August 2026) |
| `FastDateFormat`'s "ZZ" rejects `-0800`, where `FastDateParser`'s javadoc said that all patterns are compatible with `SimpleDateFormat` | `f6` on `dda928301` | an error in the javadoc, corrected in 3.22.0 (`ebe58c633`, November 2026) |
| `FastDateFormat` takes a null locale for the default one, where `FastDatePrinter`'s constructor said `NullPointerException` | `f6` on `0add789ed` and `c7f1a6d27` | an error in the javadoc, corrected on 3 December 2026 (`a2c873fb8`), not released |
| `Strings.CI.indexOf("abc", "", 9)` is -1, as the javadoc's example says, where its general rule has an empty search match past the end | `f6` on `35d652e9e`, without a test | the javadoc rewritten on 15 November 2026 (`e2a0789bc`), not released |

**The bugs.**

- **`Validate.noNullElements(Iterable)`.** For `["a", null]` and
  `["a", "b", null]` the message is "The validated collection contains null
  element at index: 0", where the javadoc says it ends with the index of the
  null element, and 3.17.0 gives 1 and 2. `6b2517c41` ("Use forEach()", 9
  December 2024, in 3.18.0) replaced the loop with `forEach` and a counter
  that it increments only when it finds the null. The project's test uses
  `Collections.singleton(null)`, whose null is at 0, and passes either way.
  The form for arrays gives the right index.
- **`FastDateFormat.format(Calendar)`.** A calendar in Tokyo, cleared and set
  to 5:30 on 1 January 2021, holds 20:30 on 31 December 2020 UTC, but a UTC
  `FastDateFormat` prints it as `2021-01-01 05:30:00`, and so does
  `DateFormatUtils.format(calendar, pattern, UTC)`. `format(Calendar,
  Appendable)`, which `format(Calendar)` calls, clones the calendar and sets
  the printer's zone on the clone, and `Calendar.setTimeZone` reads fields set
  by `set()`, whose time is not computed yet, in the new zone. Once the
  calendar's time has been computed, and through the deprecated
  `format(Calendar, StringBuffer)`, which formats `calendar.getTime()`, the
  output is right. Commons Lang 2 had the same case as LANG-538, fixed in 2.5
  by computing the time before the clone. 3.0 to 3.4 printed a calendar in its
  own zone (LANG-916); LANG-916's fix (`775203dd2`, April 2015, in 3.5)
  formatted `calendar.getTime()`, and so at first did the `Appendable` methods
  (LANG-1154), until LANG-1192 (`afc942c7b`, December 2015, in 3.5) replaced
  that with the clone. `FastDatePrinterTest.testLang538` formats
  `cal.getTime()` before `cal`, which computes the calendar's time, and
  passes. LANG-1791 (October 2025, resolved "Information Provided") asked for
  the calendar's own zone, as before 3.5, for a calendar whose time is
  computed, and the maintainer answered that the printer's zone applies.
- **`ClassUtils.getClass`.** Since 3.21.0 its javadoc says it throws
  `IllegalArgumentException` for a class name of more than 255 array
  dimensions. For 256 it does so for `"[[...[Ljava.lang.String;"` and for
  `"int[]...[]"`, but for `"[[...[I"` it throws `ClassNotFoundException`, as
  3.20.0 does for all three. The checks that came with that javadoc
  (`7cc1ac1c3`, `5713c6c42`, #1495, November 2025) count the dimensions of an
  encoded name that ends with ";", an array of objects, and of a name that ends
  with "[]". The descriptor of a primitive array is neither, and goes to
  `Class.forName` unchecked.
- **`DiffBuilder.append`.** With a null field name it returns for equal
  values, `append(null, true, true)`, and throws `NullPointerException` for
  different ones, where the javadoc of each `append` says it throws when the
  field name is null. 3.14.0 checks the name first and throws for both.
  `faa1a1eea` ("Internal refactoring", 11 December 2023, in 3.15.0) moved the
  check to where a difference is recorded. `d98cea29f`'s run reads it as lazy
  validation and wrote no test.
- **`RandomStringUtils.random`.** Its javadoc says it throws
  `IllegalArgumentException` when the array of chars is empty, and it does for
  a count of 1, but for a count of 0 it returns "" first. LANG-805
  (`27bcbcc72`, June 2012, in 3.2) added the check of the array after the
  return for a count of 0, and the project's tests try an empty array only
  with a count of 1.
- **CLI's `Options.hasShortOption`.** With the option
  `new Option(null, "import", false, "desc")`, `hasShortOption("import")` is
  true, where its javadoc's parameter is the short name, and the option has
  none. `addOption` puts every option in the map of short options under
  `getKey()`, which is the long name when there is no short one, and
  `hasShortOption`, which came in 1.3, looks there. `DefaultParser` calls it
  for a token with one hyphen, and accepts `-import` either way, as it accepts
  a long option with one hyphen.

**The errors in the javadoc.**

- **`CSVPrinter.printRecords`.** The javadoc of each of the three says that
  if the values only contain simple objects, "this method will print a single
  record like" `printRecord`. Each value is printed as a record of its own:
  `printRecords(Arrays.asList("a", "b", "c"))` prints the three records `a`,
  `b` and `c`, where `printRecord` prints `a,b,c`. The sentence came before 1.0
  (`225cbe95`, July 2014), and the `Stream` variant of 2022 copied it.
- **`DateUtils.getFragmentInMinutes`.** For 7:15:10.538 with `Calendar.MONTH`
  its examples give 15 on 1 January and 435 (7*60 + 15) on 6 January. The
  method gives the minutes since the start of the month, 435 and 7635, as
  `DateUtilsFragmentTest.testMinutesOfMonthWithDate` asserts. The examples came
  with the method in 2.4 (LANG-379, `16120b386`, February 2008), and those of
  `getFragmentInHours` are right.
- **`DurationFormatUtils.formatDurationISO`.** It uses the pattern from years
  to seconds, and gives `P0Y0M7DT6H5M4.321S` for 7 days, 6 hours, 5 minutes
  and 4.321 seconds, as the project's tests assert for shorter durations
  (`P0Y0M0DT0H0M0.000S` for 0). Its javadoc says it uses "the days and lower
  fields of the ISO format pattern, such as P7D6TH5M4.321S". 2.1's example was
  `P7D6H5M4.321S`; LANG-25, which reported the missing `T`, put it after the 6
  (`9f4f79fe3`, March 2006, in 2.2).
- **Commons Lang's `StrSubstitutor`.** The javadoc of its constructors that
  take a prefix and a suffix says they throw `IllegalArgumentException` when
  either is null. Since 3.13.0 they throw `NullPointerException` ("prefix",
  "suffix"): `fa3803095` ("Use Objects#requireNonNull()", July 2022) changed
  the setters they call, and the setters' javadoc with them. 3.12.0 throws
  `IllegalArgumentException`, as Commons Text's `StringSubstitutor` still does.
  The class is deprecated in favour of Commons Text.
- **`FastDateParser.parse(String, ParsePosition, Calendar)`.** Its javadoc,
  and `DateParser`'s, says it throws `IllegalArgumentException` "when Calendar
  has been set to be not lenient, and a parsed field is out of range". Parsing
  `2021-13-01` with "yyyy-MM-dd" into such a calendar returns true, and the
  exception comes from the calendar when its time is computed. The sentence
  came with the method in 3.5 (`94faa31bc`), and through 3.20.0 the parser
  only sets fields. Since 3.21.0 a pattern with a week year resolves the date
  with `Calendar.setWeekDate` (`dd78aebd1`, September 2026), which checks a
  calendar that is not lenient: `2021-60` with "YYYY-ww" throws from `parse`,
  where 3.20.0 returns true. `f4bdd4e1d`'s run, on a revision with that path,
  says the exception "never actually happens here". LANG-1769, open, asks for
  a parser that rejects such fields.
- **`WordUtils.wrap`.** Its javadoc wraps "Click here to jump to the commons
  website - https://commons.apache.org" at 20, long words included, and gives
  the last two lines as `https://commons.apach` and `e.org`. Both projects
  give `https://commons.apac` and `he.org`, 20 characters and the rest. The
  example was right for `http://commons.apache.org`: `a02e260a0` in Lang and
  `9b8b1ffc` in Text ("Javadoc: Use an HTTPS URL to the Apache web site", 14
  January 2024, in 3.15.0 and 1.12.0) changed the input and not the output.
  Lang's deprecated `WordUtils` was corrected on 3 December 2026
  (`70b30b95c`), after the run, and Commons Text's still has the error.

**What the project intends, and a behaviour with no effect.**

- **`NumberUtils.toScaledBigDecimal(Float)`.** It gives 0.05 for `0.045f`,
  where the run expects 0.04, the decimal 0.045 rounded half-even. The float's
  value is 0.04500000178813934..., which rounds to 0.05, and `NumberUtilsTest`
  asserts the same of 23.515f, which gives 23.51 "because of roundoff error.
  It is ok."
- **`MethodUtils.getMatchingMethod`.** For an abstract class that implements
  two unrelated interfaces, each declaring `foo(CharSequence)`, it returns one
  of the two for `foo(String)`, where its javadoc says `IllegalStateException`
  "if there is no unique result". Since LANG-1694 (`d47dc7af7`, March 2023, in
  3.13.0) it throws only when the closest candidates are declared in the same
  class, and otherwise returns one of them.
- **`ClassUtils.getPackageName`.** For an encoded name it strips the leading
  "L" and keeps the ";", but the ";" follows the last "." and goes with the
  class name: `"[Ljava.lang.String;"` gives `java.lang`. `b62244517`'s run
  says so itself.

**A fault fixed after the run.** `random(1, 0x10000, 0x10001, false, false)`
asks for one char from a range whose one code point takes two, and up to
3.20.0 it never returns. `313d877d5` (#1638, 7 May 2026, in 3.21.0) makes it
throw `IllegalArgumentException` after a bounded number of tries, 64 in 3.21.0
and 128 in 3.22.0, where `7d325c2a5` scales the bound with the range. It is a
candidate of the pool that the screen left out because it bundles two faults
(`postcutoff-pool/candidates.tsv`). `5d46a39e4`'s revision, of January 2026,
is older.

**The javadoc corrected after the runs.** In each the project kept the code,
and each run's revision is older than the correction.

- **`ArrayUtils.hashCode(null)`.** It is 629, `HashCodeBuilder`'s start; up to
  3.20.0 the javadoc said that null "returns zero". LANG-1813 (`428698645`, 20
  March 2026, in 3.21.0) corrected it.
- **`DurationFormatUtils.formatPeriod`.** From 15 January to 10 March 2023 it
  gives 1 month and 26 days, where `java.time.Period` gives 1 month and 23
  days; up to 3.20.0 its javadoc said it chooses 23. `17df41b44` (#1772, 14
  August 2026, in 3.21.0) corrected it. `3f0c0fd5c`'s run names it beside the
  fault.
- **`FastDateFormat` and "ZZ".** "ZZ" parses `-08:00` and rejects `-0800`,
  which `SimpleDateFormat` accepts; up to 3.21.0 `FastDateParser`'s javadoc
  said that "all patterns are compatible with SimpleDateFormat". `ebe58c633`
  (2 November 2026, in 3.22.0) excepted the time zone extensions, and
  `FastDateFormat`'s javadoc says that "ZZ" parses an offset with a colon.
- **A null locale.** `FastDateFormat.getInstance(pattern, zone, null)` uses the
  default locale; up to 3.22.0 `FastDatePrinter`'s constructor said it throws
  `NullPointerException` for a null locale. `a2c873fb8` ("Correct null-locale
  Javadoc and add regression coverage", 3 December 2026) corrected it.
- **`Strings.CI.indexOf("abc", "", 9)`.** It is -1, and `Strings.CS`'s is 3.
  Up to 3.22.0 the javadoc's general rule said that a start past the end "only
  matches an empty search CharSequence", and its examples gave the two values.
  `e2a0789bc` (15 November 2026), one of the commits marked as assisted by
  Codex that the screen left out of the pool, gave each its own rule.

**Every bug the messages name, accounted for.** 34 runs name a bug besides the
subject's fault: 32 name other bugs only, and two name the fault as well. A run
that names two behaviours is counted by the one listed first below.

- **15 of the 32 name a fault that a later commit repaired.**
  - Eight name the fault of another subject of the pool ("What the other bugs
    are").
  - Three name a fault that a later commit repaired, and that is no subject's
    fault: `5d46a39e4` the `RandomStringUtils` loop, whose fix the screen
    left out of the pool; `cb3a20eaf` Commons Lang's
    `StrSubstitutor.replace(null, (Properties) null)` (`4d585ed6c`, 4 December
    2026; "The tenth campaign's other findings"); and `0add789ed`
    `FastDatePrinter`'s null time zone, which the fix of `117a9ea79`, made for
    another fault, brought into line with the javadoc in 3.21.0 ("What the
    other bugs are").
  - Four name a bug reported from an earlier check, which Commons Lang has
    fixed since: `5b3a81dcd` and `d927bfc84` `ExtendedMessageFormat`
    (LANG-1842, `ecdcd5141`, 3 December), and `7c91ce989` and `b1aba6833`
    `equalsIgnoreCase(null)` (LANG-1841, `3dd842ffd`, 4 December). Commons
    Text has fixed neither of its two, TEXT-244 and TEXT-245.
  - Of the 15, `13d25e059` names the javadoc of `formatDurationISO` as well,
    `cb3a20eaf` that of `StrSubstitutor`'s constructors, and `0add789ed` the
    null locale.
- **Seven name a bug the projects had not fixed:** `89784890b` and
  `f53d04737` the line number of an empty input (CSV-332, reported on 2
  December and fixed on 8 December), `864dd6ea8` `noNullElements`,
  `c7f1a6d27` `format(Calendar)`, `c79a10240` `getClass`, `7d325c2a5`
  `random` with an empty array, and `db57942a6` `hasShortOption`.
- **Eight name an error in the javadoc:** `184c9e832` `wrap`, still there;
  and `09e27ffdb` `printRecords`, `1a8403dd5` `withRecordSeparator`,
  `79380dba9`, `aa47951bd` and `df5245a79` `StopWatch.split`, `26ead6134`
  `ArrayUtils.hashCode`, and `dda928301` "ZZ", which the projects have
  corrected.
- **Two name neither:** `5904c573f` what the project's tests assert, and
  `daa17b862` what the project intends.
- **The two that name the fault as well** name the line number of an empty
  input and `ExtendedBufferedReader` (`274b4ceba`), and a javadoc the project
  has corrected, `formatPeriod` (`3f0c0fd5c`).

Of the seven runs that name no bug and raise a doubt without a test,
`526a03a87` and `a9a0dd8a7` point out an error in the javadoc,
`getFragmentInMinutes`, corrected on 8 December, and `f92c4ce0f` another,
CLI's `createDate`, reported as apache/commons-cli#457 and corrected on 26
December. `d98cea29f`'s doubt, `DiffBuilder`'s, is a bug;
`f4bdd4e1d`'s javadoc holds for week dates since 3.21.0 and not for other
fields, `35d652e9e`'s was rewritten after the run, and `b62244517`'s
behaviour has no effect.

**Reported to the projects, 7 December 2026.** The six bugs above, and the
six errors in the javadoc that the projects had not corrected
(`printRecords`, `getFragmentInMinutes`, `formatDurationISO`,
`StrSubstitutor`'s constructors, `FastDateParser.parse`, and Commons Text's
`wrap`), had no report in the issue trackers or the pull requests on 6
December 2026. Before each report the default branches, the issue trackers
and the pull requests were searched again. As before, the tickets carry the
reproduction on the latest release, the version that brought the behaviour
in, and its cause in the code, and the pull requests change javadoc only. The
error in the javadoc of `FastDateParser.parse` went as a ticket, because the
project may rather have the method throw: since 3.21.0 a week date out of
range does throw from `parse`, and LANG-1769 asks for a strict mode.

| behaviour | report | state on 28 December 2026 |
|---|---|---|
| `Validate.noNullElements(Iterable)`'s index | [LANG-1849](https://issues.apache.org/jira/browse/LANG-1849), affecting 3.18.0 and 3.22.0 | fixed on 8 December for 3.23.0 by [apache/commons-lang#1928](https://github.com/apache/commons-lang/pull/1928) (`3d8a53a41`), which counts every element, so that the message gives the null element's index |
| `FastDateFormat.format(Calendar)` and a calendar whose time is not computed | [LANG-1850](https://issues.apache.org/jira/browse/LANG-1850), affecting 3.5 and 3.22.0 | fixed on 8 December for 3.23.0 by [apache/commons-lang#1933](https://github.com/apache/commons-lang/pull/1933) (`f89ff186c`), which always formats a copy of the calendar and computes the copy's time before changing its time zone |
| `ClassUtils.getClass` and a primitive array of 256 dimensions | [LANG-1851](https://issues.apache.org/jira/browse/LANG-1851), affecting 3.21.0 and 3.22.0 | fixed on 8 December for 3.23.0 by [apache/commons-lang#1930](https://github.com/apache/commons-lang/pull/1930) (`caf4ffe30`), which throws `IllegalArgumentException` for a primitive array of more than 255 dimensions |
| `DiffBuilder.append` with a null field name | [LANG-1852](https://issues.apache.org/jira/browse/LANG-1852), affecting 3.15.0 and 3.22.0 | fixed on 8 December for 3.23.0 by [apache/commons-lang#1935](https://github.com/apache/commons-lang/pull/1935) (`58a253f05`), which checks the field name in every `append` before comparing the values, so that a null name throws `NullPointerException` whether or not they differ. The ticket is still open |
| `RandomStringUtils.random` with a count of 0 and an empty array | [LANG-1853](https://issues.apache.org/jira/browse/LANG-1853), affecting 3.2 and 3.22.0 | documented on 8 December for 3.23.0 by [apache/commons-lang#1932](https://github.com/apache/commons-lang/pull/1932) (`e7ded3222`), which keeps the code and changes the javadoc: a count of 0 gives an empty string, and an empty array throws only for a positive count. The ticket is still open |
| CLI's `Options.hasShortOption` and a long name | [CLI-357](https://issues.apache.org/jira/browse/CLI-357), affecting 1.3 and 1.11.0 | fixed on 27 December for 1.12.0 by `1ce79e955`, which takes up [apache/commons-cli#460](https://github.com/apache/commons-cli/pull/460): `hasShortOption` is false for an option that has no short name, and `DefaultParser` asks a new internal method, `hasOptionKey`, so as to go on accepting the same options |
| the javadoc of `FastDateParser.parse(String, ParsePosition, Calendar)` | [LANG-1854](https://issues.apache.org/jira/browse/LANG-1854), affecting 3.5 and 3.22.0 | corrected on 8 December for 3.23.0 by [apache/commons-lang#1939](https://github.com/apache/commons-lang/pull/1939) (`9a8671622`), which keeps the code and changes the javadoc: a parse can leave a non-lenient calendar with invalid field values, which the calendar may reject only when it computes its time, and the method throws `IllegalArgumentException` only if the calendar detects them while a week date is applied |
| the javadoc of `CSVPrinter.printRecords` | [apache/commons-csv#650](https://github.com/apache/commons-csv/pull/650), which has each simple object printed as a record | merged on 8 December (`084db4e1f`); the maintainer then added it to the release notes (`25f831e09`), and rewrote more of the three methods' javadoc, keeping the correction, and added tests of them (`c3b8d4b1a`) |
| the javadoc of `DateUtils.getFragmentInMinutes` | [apache/commons-lang#1924](https://github.com/apache/commons-lang/pull/1924), which puts 435 and 7635 in the examples | closed; its commit went into #1926 |
| the javadoc of `DurationFormatUtils.formatDurationISO` | [apache/commons-lang#1925](https://github.com/apache/commons-lang/pull/1925), which gives the example as the method prints it | closed; its commit went into #1926 |
| the javadoc of Commons Lang's `StrSubstitutor` constructors | [apache/commons-lang#1926](https://github.com/apache/commons-lang/pull/1926), which says `NullPointerException` | merged on 8 December with the commits of #1916, #1924 and #1925, the four squashed into `a84524f46`; the maintainer then added it to the release notes (`5bfea6aa1`) and tests for three of the four corrections (`8a0882128`) |
| the javadoc of Commons Text's `WordUtils.wrap` | [apache/commons-text#804](https://github.com/apache/commons-text/pull/804), which cuts the URL where the method does | open |

The pull requests were opened between 08:20 and 08:21 UTC and the tickets
filed between 08:34 and 08:35 UTC. At 08:41 UTC none had a comment, and no
pull request in the projects cited one of the tickets.

At 12:28 UTC the maintainer asked, on apache/commons-lang#1926, for all the
javadoc changes in one pull request. The changes of #1916 (the tenth
campaign's), #1924 and #1925 were added to #1926's branch at 13:24 UTC, one
commit each. The project's default build passed with the four on Java 11:
89,477 tests, none failing and 29 skipped. The other three were closed
at 13:30 UTC, each pointing to #1926, and #1926 was given a title and a
description that cover the four. By 13:38 UTC the maintainer had made no other
comment, and the request for changes stood. The maintainer merged #1926 on 8
December at 01:29 UTC, without reviewing it again or commenting further, and
apache/commons-csv#650 at 13:45 UTC, with no comment. As with the tenth
campaign's reports, the fixes of 8 December were read in their commits, not
run, and so was that of CLI-357 (27 December).

## Csv-4's line coverage, measured again (`csv4-coverage/`)

Found and measured again on 28 November 2026, in the environment of the
original measurements (Defects4J `v3.0.1-7-g8c16da82`, Java 11). No model was
run.

**What was wrong.** Defects4J measures line coverage with Cobertura 2.0.3. In
`CSVParser`, the class Csv-4's fix changes, Cobertura gives no line counter to
the constructor or to the methods that follow `parse(URL, Charset,
CSVFormat)` in the class. Their lines read as never executed, whatever a suite
runs. Seven suites had their coverage of Csv-4 measured that way: the first
campaign's M, S and EvoSuite suites, `m2` and `s2`, and `m7` and `f7`. They were
credited with 21 to 28 of the class's 100 lines, while executing 41 to 67 of
its 68 or 69 mutants. The write-up had said the two measurements could not
both be right and that it had not found which was wrong. Three things show
that Cobertura is the wrong one:

- **Cobertura's reports contradict themselves.**
  - In the first campaign's M suite, `parse(String, CSVFormat)` is entered 31
    times, and its last line, which returns `new CSVParser(...)`, is hit 29
    times. None of the constructor's ten lines is hit.
  - The anonymous iterator's `getNextRecord()` calls `nextRecord()` 13 times,
    and none of `nextRecord`'s 24 lines is hit.
  - `CSVParser$2`, the switch map of `nextRecord`'s `switch`, is initialised.
    That happens only when the `switch` runs.
- **Major kills mutants on those lines.** In the same suite, 40 of the 57
  killed mutants are on lines Cobertura gives no hit. A mutant changes a test's
  outcome only if its code runs.
- **The project's own tests fare no better.** `defects4j coverage -r`
  on a checkout of Csv-4f, run by hand, credits the project's relevant tests
  with 27 of the 100 lines. Its report has `parse(String, CSVFormat)` entered
  30,051 times and the constructor never.

**Why.** `bin/check-cobertura-instrumentation.py` reads the classes Cobertura
writes. Cobertura counts a line by incrementing `__cobertura_counters` at a
constant index where the line starts. In Csv-4, 10 of `CSVParser`'s 14 methods
with code have no line counter, and the class has 13 counters for its 80 lines
(`instrumentation.tsv`). `parse(URL, Charset, CSVFormat)` ends with

```java
return new CSVParser(new InputStreamReader(url.openStream(),
                     charset == null ? Charset.forName("UTF-8") : charset), format);
```

That is a conditional inside a constructor call that is itself inside another.
The script compiles the fixed `CSVParser.java` in six versions, which differ
only in that statement, and instruments each the same way (`variants.tsv`):

| version of the statement | line counters in the class | methods with code and no counter |
|---|---|---|
| as it is (the same as Defects4J's build compiled it) | 13 | 10 |
| on one line | 13 | 10 |
| the conditional assigned to a local variable first | 104 | 0 |
| the reader built in a statement of its own | 104 | 0 |
| the reader built by a static method | 105 | 0 |
| no conditional | 102 | 0 |

With one constructor call around the conditional, or none, Cobertura counts
every method. With the two calls nested, the methods that follow in the class
lose their counters. We have not looked into Cobertura's code for the reason.

**Where else.** The same check covers both versions of the 40 bugs of the
sample, on the class files Defects4J's coverage step instruments
(`classes.modified` and their inner classes). Only Csv-4's `CSVParser` has a
method without a counter, in both versions (`instrumentation.tsv`). Of the 270
class files, 12 are interfaces, for which Cobertura writes no class. The check
reads the class files and runs no test, so it covers every suite measured on
those classes. Csv-4's branch coverage is wrong in the same way, and no figure
uses it. The third to sixth campaigns measured coverage with PIT, not Cobertura.

**How it was measured again.** `bin/remeasure-csv4-coverage.sh` runs
Defects4J's coverage step again for each of the seven suites, as its campaign
ran it. JaCoCo 0.8.16's agent is attached to every JVM the step starts,
limited to `CSVParser` and its inner classes, and dumps the classes it
instruments, so that what it recorded is read against the bytes that ran
(`bin/JacocoLines.java`). Over the lines of Cobertura's report of the same run,
a line counts as executed if Cobertura recorded a hit or JaCoCo saw one of its
instructions run. Cobertura records no hit that did not happen. JaCoCo leaves
out a line whose only call throws, which Cobertura counts when the line
starts. Three of the suites needed more than that:

- **The seventh campaign's two suites.** Its measurement deleted the archives
  it measured. They are built again by `bin/mutation-campaign7.sh` itself, run
  from a copy of `bin/` in which that script has one more line, which keeps the
  archive (`keep-archive.patch`). The mutation step is skipped.
- **EvoSuite's suite.** EvoSuite's runtime defines the class under test in a
  class loader of its own, which the agent does not instrument. For it,
  `defects4j coverage -s` runs twice in one working copy: once as it is, and
  once with Cobertura's instrumented classes replaced by JaCoCo's offline
  instrumentation of the same classes.

Every Cobertura figure came out as its campaign's table records it. Two checks
hold (`checks.tsv`):

- On Csv-7, whose `CSVParser` Cobertura instruments fully, the `m2` suite's
  count is Cobertura's own, 93 of 103 lines.
- The first campaign's M suite, measured the way EvoSuite's is, comes out as it
  does with the agent.

| suite | Cobertura, as recorded and measured again | JaCoCo | counted, of 100 lines |
|---|---|---|---|
| first campaign, M | 28 | 91 | 92 |
| first campaign, S | 27 | 76 | 77 |
| first campaign, EvoSuite | 21 | 87 | 89 |
| `m2` | 27 | 92 | 94 |
| `s2` | 26 | 73 | 75 |
| `m7` | 24 | 89 | 90 |
| `f7` | 28 | 94 | 95 |

`lines/` has every run line by line: Cobertura's hits and JaCoCo's verdict.

**How it enters the figures.** The tables keep Cobertura's figures as
measured: `agent-metrics-final.csv`, `campaign2/results/agent-metrics.csv` and
`campaign7/mutation/mutation.csv`. So do the analyses as their scripts printed
them, `campaign2/analysis.txt` and `campaign7/analysis.txt`.
`bin/report-figures.py` applies `corrected.tsv` to copies of the three tables
and runs every script on them; with `--as-recorded` it prints the figures from
the tables as they are. The write-up quotes the corrected figures. Detection,
mutation score and the tests of the hypotheses do not change.

| figure, pooled line coverage | as recorded | corrected |
|---|---|---|
| first campaign, 36 paired bugs: M, S | 85.0%, 73.2% | 85.8%, 73.8% |
| first campaign, every suite: M (36), S (38), EvoSuite (35) | 85.0%, 72.7%, 85.4% | 85.8%, 73.3%, 86.4% |
| three generators, 34 bugs: M, EvoSuite, S | 84.6%, 85.4%, 72.7% | 85.4%, 86.4%, 73.4% |
| second campaign, complete set: `m2`, `s2`, fall | 83.7%, 70.3%, 16.1% | 84.6%, 70.9%, 16.2% |
| second campaign: fall(detection) − fall(line coverage) | +48.9 [+24.0, +69.8] | +48.8 [+23.9, +69.7] |
| seventh campaign, complete set: `f7`, `m7`, difference | 83.0%, 82.4%, +0.5 [−3.0, +3.7] | 83.8%, 83.2%, +0.6 [−2.9, +3.8] |

## Account usage in the runs' temporary directories (redacted 2 December 2026)

From the fourth campaign on, each run's record keeps what the run left in its
own temporary directory, as `<subject>.tmp.tar.xz`. Now and then the CLI
leaves a state file of its own there, `cache-break-state-<session>.json`. Two
of its flags, `isUsingOverage` and `is1hCacheTTL`, depend on the state of the
account's usage. The study's records are meant to hold none: the generators
drop the CLI's usage-limit events from the transcripts. The searches made
before the fourth to sixth campaigns' runs were committed did not look inside
that file, and seven archives were published with it:

- `campaign4/runs-m4/commons-cli-f3ba9c951.tmp.tar.xz`
- `campaign4/runs-s4/commons-lang-3e50a7f9c.tmp.tar.xz`
- `campaign5/runs-b5/commons-lang-184c9e832.tmp.tar.xz`
- `campaign5/runs-b5/commons-lang-8425918f9.tmp.tar.xz`
- `campaign5/runs-b5/commons-lang-a0ffef035.tmp.tar.xz`
- `campaign6/runs-f6/commons-lang-355f24676.tmp.tar.xz`
- `campaign6/runs-f6/commons-lang-f4bdd4e1d.tmp.tar.xz`

The eighth campaign's search found the same file in one of its archives
before its runs were committed, and redacted the two values there ("Eighth
campaign"). On 2 December 2026 they were replaced by `"[redacted]"` in the
seven archives above too. The ninth campaign's search found it in three of
its archives, and the two values were redacted there before the runs were
committed ("Ninth campaign").

- Each archive was rebuilt with the same members, in the same order and with
  the same metadata.
- The state file still reads as JSON, and it differs from the original in
  those two values only.
- No script of the study reads these archives, so no figure changes.
- A search of every file under `data/`, with the compressed transcripts and
  archives unpacked, finds no other record of the account's usage.

The earlier versions of the seven archives remain in the repository's
history.

## Infrastructure failures and exclusions

Each project contributed its own, all recorded here because they are easy to
mistake for results:

- **JUnit 3 vs 4.** Verification originally hard-coded
  `org.junit.runner.JUnitCore`, which does not exist in Cli's JUnit 3.8.1. Six
  Cli suites were recorded as failing when they had never been run. Verification
  now falls back to `junit.textui.TestRunner`.
- **cli2 declares jars it never materialises.** `cp.test` lists
  `target/lib/junit/jars/junit-3.8.1.jar`, which is absent; the jars Defects4J
  keeps under the per-project `lib` directory under `framework/projects` are appended to the classpath.
- **Suites that do not compile in isolation.** Cli-21 and Csv-3 extended test
  helpers from the project's test tree (`CLITestCase`, `TokenMatchers`), which
  compile in the working copy but not inside the packaged archive. Both were
  moved to `data/agent-suites-broken/`. The M prompt did not, and does not,
  require self-contained classes.
- **Gson-14 and Gson-16 break `run_mutation.pl`** for the same `$Gson$Types`
  reason as in Study A, and the script aborts the whole project at the first
  failure — which silently cost six other Gson bugs their mutation figures
  until the two were moved aside. Their S-arm suites had been measured for
  detection and coverage before that (both `Pass`, commit `2dfdc0d`); those
  rows are not in the final tables.
- **Post-cutoff mining.** Every rejection recorded for the two post-cutoff
  corpora gives the wrong reason: two builds stopped by a JDK too old for Gson
  and one test JVM out of memory, all three read as passing tests, and a test
  file one candidate left staged, which broke the next two checkouts.
  Described under Post-cutoff corpora. One of the five,
  `commons-lang-ae85262f0`, meets the contract and is in neither corpus nor
  the third campaign; it is one of the fourth campaign's subjects.
- **Cobertura leaves methods of one class uninstrumented.** In Csv-4's
  `CSVParser`, the constructor and the methods after `parse(URL, Charset,
  CSVFormat)` have no line counter, and seven suites were credited with about
  a quarter of the class's lines. Described under "Csv-4's line coverage,
  measured again".
- **Figures that were wrong and went unnoticed**, because nothing in the
  pipeline failed: `mut_killed` counting uncovered mutants, `Broken` suites
  counted as missed detections, the doubled test totals, and the RAT audit
  recorded as detection. All four are described above. None was caught by a
  script; all four were caught by reading raw output.

---

## Status

- [x] Sample fixed
- [x] Classification, 40/40
- [x] No `UNCLEAR` entries to review (the category was never used)
- [x] First 10 classifications re-read under the final rules — all sustained
- [x] Mutation measurement, 38/40 (Gson-14, Gson-16 excluded — tool limitation)
- [x] `nearby_mutant` retired (column renamed, no figure derived from it)
- [x] Study B, M arm: 40/40 suites (Sonnet), 6 extra (Opus)
- [x] Study B, S arm: 40/40 suites
- [x] Study B analysed: 72% vs 14% detection; mutation score 58% vs 44%
- [x] EvoSuite baseline: 36 suites analysed, 35 with a detection verdict
- [x] Memorisation probe, with hand readings of every non-disclaiming answer
- [x] Post-cutoff corpora: first (S arm void), matched (13 pairs)
- [x] Write-up, revised after the November 2026 audit
- [x] The five Cli EvoSuite suites re-measured with Defects4J's JUnit path corrected
- [x] Generator for the rerun (`bin/generate-suites.sh`): written, dry-run on the 40 bugs, piloted on three bugs outside the sample
- [x] Protocol of the second campaign fixed (`campaign2/PROTOCOL.md`), with its analysis script
- [x] Second campaign: both arms regenerated, without Defects4J's metadata in the working copy, under that protocol: 80 runs, audited, measured and analysed (56% vs 18% detection; both hypotheses hold)
- [x] Third campaign prepared: protocol, scripts, checks without the model and a pilot (`campaign3/`)
- [x] Third campaign run: the 28 post-cutoff subjects in both arms, under the second campaign's conditions: 56 runs, audited, measured and analysed (35% vs 22% detection over 23 pairs; its hypothesis is not rejected)
- [x] Sandbox settings for any further run, with a temporary directory of its own for each run and the operating system's jars of the projects hidden, and a probe of them that calls no model (`bin/agent-sandbox.py`, `sandbox/`). The fourth campaign is the first to use them
- [x] Third campaign, afterwards: mutation score and line coverage of its 56 suites with PIT, as its protocol provides, and the second campaign's H2 on them as a secondary result (+28.9 points, interval −7.2 to +66.6; `campaign3/mutation/`, `campaign3/mutation-analysis.txt`)
- [x] Post-cutoff pool counted without the model: 158 eligible Commons subjects, 151 under the strict reading, 131 and 124 of them new (`postcutoff-pool/`)
- [x] Post-cutoff pool classified by fault type, blind: a corpus matched to the Defects4J sample can take at most 69 of the new subjects, omissions binding (`postcutoff-pool/fault-types.tsv`)
- [x] Fourth campaign prepared: protocol, scripts, checks without the model on its 115 unmatched post-cutoff subjects, and a pilot (`campaign4/`)
- [x] Fourth campaign's protocol fixed before any run on the subjects (`campaign4/PROTOCOL.md`)
- [x] Fourth campaign's 230 runs made, audited and measured for detection: 227 accepted suites, 115 in `m4` and 112 in `s4`, no violation, and a verdict for every suite (`campaign4/runs-m4/`, `runs-s4/`, `suites/`, `audit.txt`, `results/`)
- [x] Fourth campaign's mutation score and line coverage measured with PIT: it finished on all 227 suites, and 221 have a figure. The other six, those of the three subjects whose fix is in `Converter`, have no mutant (`campaign4/mutation/`)
- [x] Fourth campaign run: the 115 subjects in both arms, 230 runs, audited, measured and analysed. Detection is 18.8% against 2.7% over 112 pairs, and H1 is rejected. H2 is supported: +99.2 points [+73.8, +120.9], with `s4`'s pooled mutation score above `m4`'s (`campaign4/analysis.txt`)
- [x] Write-up carries the fourth campaign: `PREPRINT.md` §2.12 and §3.12, and the abstract, introduction, discussion, threats, conclusion and data availability; `README.md` and `CITATION.cff`; `bin/describe-campaign4.py`, and §3.12 in `bin/report-figures.py`
- [x] How far the Read tool's exception for the CLI's saved copies reaches, tried without the model: the `tool-results` directory of the run's own session and nothing else, in both arms and under both settings (`bin/probe-saved-copies.py`, `sandbox/saved-copies.txt`, `sandbox/saved-copies-as-run.txt`)
- [x] Fifth campaign prepared: protocol, scripts, checks without the model on the fourth campaign's 115 subjects in both arms, and a pilot (`campaign5/`)
- [x] Fifth campaign's protocol fixed before any run on the subjects (`campaign5/PROTOCOL.md`)
- [x] Fifth campaign run: the 115 subjects in both arms, 230 runs, audited, measured and analysed. Certification is 6.1% (7/115) against detection 22.6% (26/115), and H1 is rejected with `b5` below `m5` (*p* = 0.000157); the pooled mutation scores are 42.1% and 41.1%. The deviation of 22 November (the machine's Java) is in the protocol (`campaign5/`)
- [x] Write-up carries the fifth campaign: `PREPRINT.md` §2.13 and §3.13, and the abstract, introduction, discussion (§4.1, §4.2, §4.3, §4.6), threats, related work, conclusion and data availability; `README.md` and `CITATION.cff`; `bin/describe-campaign5.py`, and §3.13 in `bin/report-figures.py`
- [x] Sixth campaign prepared: protocol, scripts, checks without the model on the fourth campaign's 115 subjects in both arms, and a pilot (`campaign6/`)
- [x] Sixth campaign's protocol fixed before any run on the subjects (`campaign6/PROTOCOL.md`)
- [x] Sixth campaign run: the 115 subjects in both arms, 230 runs, audited, measured and analysed. Asked to look for faults, `f6` detects 6.2% (7/113) against `m6`'s 23.9% (27/113), and H1 is rejected with `f6` below `m6` (*p* = 3.59 × 10⁻⁵); the pooled mutation scores are 45.7% and 41.2%. No deviation; another job shared the machine during generation and measurement, and PIT ran after it (`campaign6/`)
- [x] Write-up carries the sixth campaign: `PREPRINT.md` §2.14 and §3.14, and the abstract, introduction, discussion (§4.1, §4.2, §4.3, §4.6), threats, related work, conclusion and data availability; `README.md` and `CITATION.cff`; `bin/describe-campaign6.py`, and §3.14 in `bin/report-figures.py`
- [x] Seventh campaign prepared: protocol, scripts, checks without the model on the sample's 40 bugs in both arms, and a pilot (`campaign7/`)
- [x] Seventh campaign's protocol fixed before any run on the subjects (`campaign7/PROTOCOL.md`)
- [x] Seventh campaign run: the sample's 40 bugs in both arms, 80 runs, audited, measured and analysed. Asked to look for faults, `f7` detects 10.0% (4/40); on the 39 paired bugs it detects 4 against `m7`'s 21, and H1 is rejected with `f7` below `m7` (*p* = 7.63 × 10⁻⁵); the pooled mutation scores are 54.2% and 53.1%. No deviation; one transcript redacted (`campaign7/`)
- [x] Write-up carries the seventh campaign: `PREPRINT.md` §2.15 and §3.15, and the abstract, introduction, discussion (§4.1, §4.2, §4.3, §4.6), threats, related work, conclusion and data availability; `README.md` and `CITATION.cff`; `bin/describe-campaign7.py`, and §3.15 in `bin/report-figures.py`
- [x] Csv-4's line coverage measured again with JaCoCo beside Cobertura, in the seven suites Cobertura measured: 75 to 95 of `CSVParser`'s 100 lines, where Cobertura had 21 to 28. Cobertura leaves most of the class uninstrumented, and no other class of the sample. The figures count the new measurement; the tables and analyses stay as recorded (`csv4-coverage/`)
- [x] The four behaviours the find-faults runs named more than once, checked against the projects' sources, latest releases, histories and issue tracker: two bugs with no issue reported, `equalsIgnoreCase(null)` and `ExtendedMessageFormat`'s untrimmed format names, and two errors in the javadoc (`recurring-findings.txt`)
- [x] The four behaviours reported to the projects on 29 and 30 November 2026: the two bugs as TEXT-244 and LANG-1841, and TEXT-245 and LANG-1842 (the Lang tickets fixed for 3.23.0); the two errors in the javadoc as pull requests, apache/commons-lang#1899 (merged) and apache/commons-csv#645 (closed when the maintainer rewrote the sentence in `2b38814`) ("The recurring findings, checked against the projects")
- [x] Eighth campaign prepared: protocol, scripts, checks without the model on the fourth campaign's 115 subjects, and a pilot (`campaign8/`)
- [x] Eighth campaign's protocol fixed before any run on the subjects (`campaign8/PROTOCOL.md`)
- [x] Eighth campaign run: the 115 subjects in one arm, 115 runs, audited, measured and analysed. Asked to look for faults in the project, without the classes named, `p8` detects none of the 112 faults with a verdict, 0.0% with an exact interval to 3.2%; 5 of its 112 suites test a class the fix modifies, and the pooled mutation score is 1.4%. No deviation; one archive redacted; another job shared the machine during the end of the measurement and the mutation measurement (`campaign8/`)
- [x] Write-up carries the eighth campaign: `PREPRINT.md` §2.16 and §3.16, and the abstract, introduction, discussion (§4.1, §4.2, §4.3, §4.6), threats, related work, conclusion and data availability; `README.md` and `CITATION.cff`; `bin/describe-campaign8.py`, and §3.16 in `bin/report-figures.py`
- [x] Account usage redacted in seven published archives of the fourth to sixth campaigns: the two flags of the CLI's state file, as in the eighth campaign (2 December 2026; "Account usage in the runs' temporary directories")
- [x] The closing messages of the sixth and eighth campaigns compared with the fixes of every subject of the pool, not only the 115: eight of the sixth's 32 runs that name another bug, and 20 of the eighth's 39 that name a bug, name the fault of another subject, which a later fix repaired (2 December 2026; "What the other bugs are" in each campaign's section)
- [x] The eighth campaign's other findings checked against the projects' sources, latest releases, histories, issue trackers and pull requests: two bugs the projects had not fixed, `RandomStringUtils`'s message for a negative count and the line number of an empty CSV input, an error in the javadoc of CLI's `Option.getValues()`, two faults fixed in commons-lang3 3.21.0, and the rest internal or asserted by the projects' tests; 24 of the 39 messages name a fault that a later commit repaired (`campaign8-findings.txt`, 2 December 2026)
- [x] The two bugs and the javadoc error reported to the projects on 2 December 2026: LANG-1843 (fixed for 3.23.0), CSV-332 (fixed for 1.15.0) and apache/commons-cli#456 (closed on 27 December, when the maintainer made the correction) ("The eighth campaign's other findings, checked against the projects")
- [x] Ninth campaign prepared: protocol, scripts, checks without the model on the fourth campaign's 55 subjects fixed from 1 July 2026, a pilot, and a cutoff probe in which `claude-opus-5-5` knows none of the 55 fixes; its first design, on the Defects4J sample, left after its memorisation probe (`campaign9/`)
- [x] Ninth campaign's protocol fixed before any run on the subjects (`campaign9/PROTOCOL.md`)
- [x] Ninth campaign run: the 55 subjects in both arms, 110 runs with `claude-opus-5-5`, audited, measured and analysed. `m9` detects 63.0% (34/54) against `s9`'s 11.1% (6/54), and H1 is rejected with `m9` above `s9` (*p* = 5.77 × 10⁻⁸); H2 is supported, +73.2 points [+55.7, +89.0], with pooled mutation scores of 76.5% and 70.4%. On the same subjects Sonnet 5's arms detect 9 and 2 of 54. No deviation; three archives redacted; jobs of other projects shared the machine during the mutation measurement (`campaign9/`)
- [x] Write-up carries the ninth campaign: `PREPRINT.md` §2.17 and §3.17, and the abstract, introduction, discussion (§4.1, §4.2, §4.4), threats, related work, conclusion and data availability; `README.md` and `CITATION.cff`; `bin/describe-campaign9.py`, and §3.17 in `bin/report-figures.py`
- [x] Tenth campaign prepared: protocol, scripts, checks without the model on the ninth campaign's 55 subjects in both arms, and a pilot (`campaign10/`)
- [x] Tenth campaign's protocol fixed before any run on the subjects (`campaign10/PROTOCOL.md`)
- [x] Tenth campaign run: the 55 subjects in both arms, 110 runs with `claude-opus-5-5`, audited, measured and analysed. `f10`, asked to look for faults in the faulty revision, detects 9.3% (5/54) against `m10`'s 61.1% (33/54), and H1 is rejected with `f10` below `m10` (*p* = 7.66 × 10⁻⁷), −51.9 points [−66.7, −35.2]; on the same subjects Sonnet 5's `f6` and `m6` detected 1 and 12. `f10` certifies the fault on 6 subjects, and 28 of its 34 findings are false alarms; pooled mutation scores 84.0% and 80.6%. No deviation; one archive redacted; the mutation measurement ran in two starts, with jobs of other projects on the machine (`campaign10/`)
- [x] The tenth campaign's closing messages compared with the fixes of every subject of the pool: two of the 17 runs that name another bug name the fault of another subject, which a later fix repaired (4 December 2026; "What the other bugs are" in its section)
- [x] Write-up carries the tenth campaign: `PREPRINT.md` §2.18 and §3.18, and the abstract, introduction, discussion (§4.1 to §4.3, §4.6), threats, related work, conclusion and data availability; `README.md` and `CITATION.cff`; `bin/describe-campaign10.py`, and §3.18 in `bin/report-figures.py`
- [x] The tenth campaign's other findings checked against the projects' sources, latest releases, histories, issue trackers and pull requests: of 19 behaviours, five bugs the projects had not fixed, three errors in the javadoc, five faults fixed and four javadoc corrected after the runs, and two that the project's tests assert; ten of the 17 messages that name only another bug name a fault that a later commit repaired (`campaign10-findings.txt`, 4 December 2026)
- [x] The five bugs, Commons Text's counterpart of a fault fixed in Commons Lang, and the three errors in the javadoc reported to the projects on 5 December 2026: TEXT-246, TEXT-247 and LANG-1844 to LANG-1848 (the Lang tickets fixed for 3.23.0), and apache/commons-lang#1915 (merged on 6 December), apache/commons-lang#1916 (merged with #1926 on 8 December) and apache/commons-cli#457 (closed on 27 December, after the maintainer had made the correction) ("The tenth campaign's other findings, checked against the projects")
- [x] The seventh campaign's other findings checked against the projects' sources, releases, histories, issue tracker and pull requests, and against the fixes of Defects4J's other bugs: of the 20 messages that name only another bug, eleven name a fault that a later commit repaired, three of them another Defects4J bug's, three an error in the javadoc and six neither; besides the fault, Cli-28's run names a bug the project had not fixed and Lang-36's the fault of Lang-24 (`campaign7-findings.txt`, 6 December 2026)
- [x] The bug and the error in the javadoc reported to Commons CLI on 6 December 2026: CLI-356 (fixed for 1.12.0) and apache/commons-cli#458 (closed on 27 December, when the maintainer made the correction) ("The seventh campaign's other findings, checked against the projects")
- [x] Write-up shortened, from about 54,000 words to about 27,800, with the abstract of `PREPRINT.md` and `CITATION.cff` rewritten: every section keeps its number and topic, each campaign is told once, what this record and the protocols already hold leaves the text, five numbered tables gather the campaigns, their cost, detection by fault type, detection beside mutation score and the agreement between runs, and the fuller readings of §6 move to `related-work.md`. Every figure the text now gives is one it gave before, but S4's cost a run in Table 2, which it had given a suite (6 December 2026)
- [x] The sixth campaign's other findings checked against the projects' sources, releases, histories, issue trackers and pull requests: of the 32 messages that name only another bug, 15 name a fault that a later commit repaired, eight of them another subject's, seven a bug the projects had not fixed, eight an error in the javadoc and two neither; of the 21 behaviours not checked before, six bugs and six errors in the javadoc that the projects had not fixed or corrected (`campaign6-findings.txt`, 6 December 2026)
- [x] The six bugs and the six errors in the javadoc reported to the projects on 7 December 2026: LANG-1849 to LANG-1854 (LANG-1849 to LANG-1852 fixed for 3.23.0, and the javadoc changed for LANG-1853 and LANG-1854) and CLI-357 (fixed for 1.12.0), and apache/commons-csv#650 (merged on 8 December), apache/commons-lang#1924 to #1926 (merged as #1926 on 8 December) and apache/commons-text#804 ("The sixth campaign's other findings, checked against the projects")
- [x] At the maintainer's request, the four open corrections to Commons Lang's javadoc put in one pull request, apache/commons-lang#1926, and #1916, #1924 and #1925 closed (7 December 2026; merged on 8 December; "The sixth campaign's other findings, checked against the projects")
- [ ] A matched post-cutoff corpus large enough to test the effect size. Not pursued (21 November 2026): a corpus matched to the Defects4J sample can take at most 69 of the pool's 131 new subjects, 115 of which the fourth campaign has run, and its analysis weights detection by the sample's fault types instead (`campaign4/analysis.txt`)
