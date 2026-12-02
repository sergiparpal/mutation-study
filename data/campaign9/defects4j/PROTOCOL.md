# Ninth campaign: protocol (draft)

> **The ninth campaign's first design, left before any run on the subjects.**
> On 2 December 2026, after the pilot and the memorisation probe below, the
> user chose to move the ninth campaign to the post-cutoff subjects that
> postdate Opus 5.5's training data (`../PROTOCOL.md`): the probe had found 37
> of the 40 bugs recalled or recognised. This file and the records beside it
> were moved here from `data/campaign9/` as they were. Paths in it are
> relative to that directory, and its scripts are those of commit `2328c07`.

Draft of 2 December 2026. It is not fixed yet. It will be fixed before any
run on the subjects, by the merge of the pull request that adds it, after the
checks without the model, the pilot and the memorisation probe below. The
merge commit, with the scripts as they are in it, will be the reference.
Anything done differently afterwards is a deviation and is listed at the end,
with its date and reason, before the step it affects. The four decisions the
first draft left open were taken on 2 December 2026 and are listed at the end.
Its scripts are written, and the checks without the model below have been
made. The pilot and the memorisation probe have been run with the model; no
run has been made on the subjects.

## Why a ninth campaign

Every campaign since the second ran one model, `claude-sonnet-5`, through one
harness, Claude Code 2.1.316. The write-up names this as a threat to external
validity (`../../PREPRINT.md`, §5.3): "Nothing here establishes that the effect
generalises to other models or other agent scaffolding." The six
`claude-opus-5` suites of the first campaign are an opportunistic observation,
not a model comparison (§2.3).

The title's claim rests on the second campaign (§2.10, §3.10). On the
sample's 40 Defects4J bugs, the implementation-visible arm detects the fault
on 22 of 39 and the specification-only arm on 7. On the 36 bugs with every
measurement in both arms, detection loses 65.0% of its value between the arms
and mutation score 27.7%, a difference of 37.3 points with a 95% interval from
12.0 to 59.0 (`../campaign2/analysis.txt`).

This campaign makes the second campaign's comparison again with another model:
the same 40 bugs, the same two conditions, the same prompts and working
copies, word for word. The sandbox, the runner and the measurement are the
seventh campaign's, which ran `m2`'s condition a second time as `m7`.

Three questions follow:

1. With another model, do the two arms differ in detection?
2. If they do, does detection fall further between the arms than mutation
   score does? This is the second campaign's H2, the claim of the title.
3. How far do the other model's verdicts depart from Sonnet 5's on the same
   bugs, beside the departure between two runs of Sonnet 5 (`m2` and `m7`)?
   This is a description, not a test.

The arms are separate conditions. They are never pooled with those of earlier
campaigns.

**Why Defects4J and not the post-cutoff corpora.** The post-cutoff subjects
were chosen to postdate Sonnet 5's training data. Another model's training
data ends at another date. Anthropic gives June 2026 as Claude Opus 5.5's
training data cutoff (models overview, read on 2 December 2026), and 60 of the
fourth campaign's 115 subjects are fix commits dated before July 2026
(`../postcutoff-pool/eligible.tsv`). For this model about half of that corpus
would not be post-cutoff, and the pool would have to be screened again.
Defects4J is public for every model, as it was for Sonnet 5 in the second
campaign. What the hypotheses test is the difference between the arms, as
there.

**Why Claude Opus 5.5.** It is the current model of the Opus line and the
one whose result a reader would ask for first: whether a stronger model
escapes the mirror. The campaigns' CLI binary knows its id, so the harness
stays as it is, though it gives this model its own system prompt and tool
descriptions ("What this campaign does not control"). The CLI 2.1.316 binary
names `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` and
`claude-fable-5-1`; it does not name `claude-fable-5-2`.

**Not part of this campaign:** the request to look for faults (`f6`, `f7`,
`p8`), the faulty revision without that request (`b5`), and the post-cutoff
corpora. Each could be run with another model later, as its own campaign.

## What is fixed

| | |
|---|---|
| Subjects | the 40 bugs of the sample (`../sample.txt`), in a new order (`subjects.txt`) |
| Arms | `m9`: implementation-visible on Defects4J's fixed version (`<id>f`), the second campaign's `m2` condition, as the seventh campaign made it again as `m7`. `s9`: specification-only, the second campaign's `s2` condition. Both are built by `bin/generate-campaign9.sh` |
| Model | `claude-opus-5-5`, named by id |
| Agent | Claude Code 2.1.316, run from its versioned binary with self-update off. No fallback model is named |
| Effort | `--effort high` in both arms |
| Limits per run | 50 turns, $10 at list prices |
| Runs | one per bug and arm, 80 in all |
| Order | bugs in the order of `subjects.txt`, a shuffle with `random.Random(20261202)`; both arms of a bug before the next bug; `m9` first for the 1st, 3rd, 5th … bug and `s9` first for the 2nd, 4th, 6th …; one agent at a time (`bin/run-campaign9.sh`) |
| Prompts | `m9`: `m2`'s, word for word. `s9`: `s2`'s, word for word. Neither names the model |
| Working copies | `m9`: `m2`'s, made from the fixed version as the header of `bin/generate-suites.sh` describes it, as `m7`'s was. `s9`: `s2`'s, made the same way: `api/` (the javadoc of the classes under test, generated with `-package` from the fixed version), `lib/` (the compiled classes as a jar, and JUnit), `tests/` and `compile.sh`; no source and no way to run a test |
| Sandbox | `bin/agent-sandbox.py settings <work> m <jdk_bin>` in `m9` and `… s …` in `s9`. Each run has a temporary directory of its own, named in `CLAUDE_CODE_TMPDIR` |
| Acceptance | `m7`'s, in both arms, on the fixed version: the suite is compiled on its own in the staged checkout, and each test method that fails there is left out by name; the rest is run again until it passes, in at most five rounds |
| Measurement | `m7`'s, in both arms: detection on Defects4J's two versions of the bug, each staged as for the agent, with `bin/AgentTestRunner4.java`. Java 11; Defects4J `v3.0.1-7-g8c16da82` |
| Mutation score and line coverage | `m7`'s, in both arms: Major and Cobertura through Defects4J's `run_mutation.pl` and `run_coverage.pl`, on the classes the fix modifies, with the suite as accepted, on the fixed version; counted from Major's `kill.csv`; Gson-14 and Gson-16 kept out of the mutation step; each step stopped after two hours on a suite |

**The scripts.** Each is derived from an earlier campaign's script, which
stays as it ran:

- `bin/generate-campaign9.sh` is `bin/generate-campaign7.sh`, with the arms
  `m9` and `s9`, and the model, the effort and the limit on cost above. For
  `s9` it builds `s2`'s working copy and gives `s2`'s prompt, as
  `bin/generate-suites.sh` did: the javadoc, the jar and `compile.sh`. The
  javadoc pages go into the run's record, as they did for `s2`;
- `bin/campaign9-lib.sh` sources `bin/campaign7-lib.sh` and uses its staging
  unchanged. It adds the working copy of `s2`, made as
  `bin/generate-suites.sh` made it, and keeps the seventh campaign's check of
  the environment. The generator, the measurement and the mutation step
  refuse to start unless `java` and `javac` are Java 11 and Defects4J is
  `v3.0.1-7-g8c16da82`. Outside a dry run, the generator also refuses unless
  the CLI is 2.1.316;
- `bin/run-campaign9.sh`, `bin/subjects-campaign9.py`,
  `bin/measure-campaign9.sh` and `bin/mutation-campaign9.sh` are the seventh
  campaign's, with the arms, the seed and the paths. `m7`'s path through
  measurement and mutation is taken by both arms;
- `bin/audit-campaign9.py` is `bin/audit-campaign7.py`, with three additions:
  - the counts the fourth campaign's script made for the specification-only
    arm (below);
  - a list of the `s9` commands that name `javac` (`--javac`);
  - a count of the replies that a transcript attributes to a model other than
    the run's;
- `bin/analyze-campaign9.py` holds `bin/analyze-campaign2.py`'s hypotheses,
  tests and decision rule. It reads the seventh campaign's measurement and
  makes the comparisons below;
- `bin/probe-memorisation-campaign9.sh` and
  `bin/grade-memorisation-campaign9.py` are the first campaign's probe and its
  screen, with the model, the effort, the environment and the paths (below,
  "The memorisation probe");
- `bin/probe-requests-campaign9.py` is new. It runs the CLI as the generator
  does, against the stand-in for the API of `bin/agent-sandbox.py`, which
  makes 21 tool calls. For each request, it records what the CLI asks of the
  model: the model, the effort, the thinking and the beta flags (step 0). Of
  the first, it records the size and the section headings of the system
  prompt, and the tools with the size of each description.

`bin/AgentTestRunner4.java`, `bin/disable-tests-campaign7.py`,
`bin/agent-sandbox.py`, `bin/probe-saved-copies.py` and
`bin/merge-agent-metrics.py` are used unchanged.

**A run is final.** A run is made again in two cases only. The first is that a
usage limit of the plan ended it before it produced a result. Its record is
then kept under `cut-short/`, and its tests are not used. The second is that
the harness failed before the agent was started, at checkout, compilation,
javadoc or staging; the fix is then a deviation and is recorded. A run that
completes is not repeated, whatever it produced. That includes a run the API
ended by declining to answer: what it left is used as for any other run, and
such runs are counted.

**No interim look.** Nothing is measured until every one of the 80 runs has a
status.

## What differs from the second and seventh campaigns

| | Second campaign | Seventh campaign | Ninth campaign |
|---|---|---|---|
| Model | `claude-sonnet-5` | `claude-sonnet-5` | `claude-opus-5-5` |
| Effort | no flag; the CLI's default for this model is `high` | the same | `--effort high`; the CLI's default for this model is `medium` |
| What the CLI gives the model besides the prompt | its system prompt for Sonnet 5, of eight sections, and its descriptions of the six tools | the same | its system prompt for Opus 5.5, of three sections and less than a third of the length, shorter descriptions of the six tools, and a seventh tool, a placeholder the agent is told never to call |
| Arms | `m2`, the fixed version; `s2`, specification only | `f7`, the buggy version, asked to look for faults; `m7`, the fixed version | `m9`, `m2`'s condition; `s9`, `s2`'s condition |
| Sandbox | its own; the temporary directory was the host's | `bin/agent-sandbox.py`; a temporary directory per run | the seventh's, with the settings of the specification-only arm in `s9` |
| Acceptance | in the real checkout; failing tests disabled in the source | the sixth campaign's, on the arm's version | `m7`'s, in both arms |
| Runner at acceptance and measurement | `JUnitCore` at acceptance; Defects4J's scripts measure | `bin/AgentTestRunner4.java` | the seventh's |
| Detection measured by | `run_bug_detection.pl` | the runner | the runner |
| Mutation score | Major through Defects4J | Major through Defects4J | Major through Defects4J |
| Limits per run | 50 turns, $5 | 50 turns, $5 | 50 turns, $10 |
| Order | the sample's | `random.Random(20261127)` | `random.Random(20261202)` |

`s2` disabled 101 of its 1,500 tests at acceptance, by its own mechanism. `s9`
leaves out the same kind of test, one that fails on the fixed version, by
`m7`'s.

## Procedure

Each step is committed before the next begins, so that the history shows the
order.

0. **Before the pilot, and again before the campaign.** Three checks are run
   with the CLI binary of the runs: `./bin/agent-sandbox.py probe`,
   `./bin/probe-saved-copies.py` and `./bin/probe-requests-campaign9.py`.
   Every check of each must pass. The third passes when every request of the
   agent names `claude-opus-5-5`, has effort `high`, as has every message
   that carries an effort of its own, and asks for adaptive thinking.
1. **Generation.** `./bin/run-campaign9.sh`. It stops when the plan's usage
   reaches the generator's threshold, and is run again after the limit resets.
2. **Audit.** `./bin/audit-campaign9.py data/campaign9 -v > data/campaign9/audit.txt`.
   Every flagged command is read with its result. The runs with a violation,
   as defined below, are listed in `data/campaign9/violations.txt`, which is
   committed even if it is empty. The audit's output also lists the runs that
   name the bug, the `s9` runs that called `javac` themselves, and any reply
   that does not name `claude-opus-5-5`.
3. **Measurement.** `./bin/measure-campaign9.sh`.
4. **Mutation score and line coverage.** `./bin/mutation-campaign9.sh`.
5. **Analysis.** `./bin/analyze-campaign9.py > data/campaign9/analysis.txt`.

The records are searched for details of the machine and the account before
each step is committed, as the eighth campaign's were.

## Outcomes

- **Primary: detection**, in both arms as the seventh campaign defines it for
  `m7`. With the tests left out at acceptance left out, the suite has at least
  one test that fails on Defects4J's buggy version, or it does not finish
  there.
- **No verdict** (`Broken`): the suite does not compile against the buggy
  version, or does not pass on the fixed version when it is run again.
- **Secondary.** Mutation score, as mutants detected (`FAIL`, `TIME` and `EXC`
  in Major's `kill.csv`) over mutants generated, pooled over the suites of an
  arm; line coverage, pooled; the share of test methods left out at
  acceptance; turns and list-price cost.

Sets:

- **paired**: the bugs with a detection verdict, `Pass` or `Fail`, in both
  arms;
- **complete**: the paired bugs that also have a mutation score and a
  line-coverage figure in both arms. Gson-14 and Gson-16 cannot be in it.

## Hypotheses, tests and decision rule

All are in `bin/analyze-campaign9.py`, committed with this file. Every
interval uses Python's `random.Random(20261202)`.

**H1. The arms differ in detection.** Exact McNemar test, two-sided, on the
paired set, at α = 0.05. The difference between the two rates is reported
with a 95% percentile interval from 10,000 bootstrap resamples of the paired
set, the two arms of a bug kept together.

**H2. Detection falls further than mutation score does.** It is assessed only
if H1 is rejected with `m9` above `s9`; the sequence is fixed, so no
correction is applied. On the complete set, for detection rate *D*, pooled
mutation score *M* and pooled line coverage *C*:

    fall(X) = 1 − X(s9) / X(m9)

The statistic is fall(*D*) − fall(*M*). Its 95% interval is a percentile
bootstrap over bugs: 10,000 resamples of the complete set with replacement,
the two arms of a bug kept together, bounds at the 250th and 9,750th of the
sorted values. A resample in which `m9` detects nothing has no fall(*D*); such
resamples are left out, counted, and the bounds taken at the same quantiles of
the rest. H2 is supported if the lower bound is above zero. The same interval
for fall(*D*) − fall(*C*) is reported as a secondary result.

**What follows from each outcome:**

| Outcome | What the write-up says |
|---|---|
| H1 rejected with `m9` above `s9`, and H2's lower bound above zero | With Opus 5.5 too, the arms differ in detection and detection falls further than mutation score: the title's claim holds for a second model, on the same bugs |
| H1 rejected with `m9` above `s9`, H2's interval includes zero | With Opus 5.5 the arms differ in detection, but the fall is not shown to exceed that of mutation score. The title's claim is shown for Sonnet 5 only, and the write-up says so |
| H1 not rejected | With Opus 5.5 the comparison does not show the difference. The write-up gives the interval, and does not read this as the absence of an effect |
| H1 rejected with `s9` above `m9` | With Opus 5.5 the direction is reversed, and the write-up reports that |

The second campaign's figures are reported beside these in every case.

**What this test can show.** Suppose the paired set has 39 bugs, as in the
second campaign, and that `m9` detects as `m2` did, on 22 of them. `s9`'s
count is `m9`'s times the share in the table, rounded with Python's `round()`.
`m9` also detects on 60% of the bugs where `s9` detects, the share the fifth
to seventh campaigns' protocols assumed, taken as an expected count. H1 then
has these chances of rejection, computed exactly by the model that gives the
seventh campaign's table:

| Detection in `s9` | Chance of rejection |
|---|---|
| the same as `m9`'s, 22 of 39 | 0.03 (the test's size) |
| three quarters of it, 16 | 0.21 |
| half of it, 11 | 0.65 |
| a third of it, 7, as `s2` against `m2` | 0.93 |

In the second campaign `m2` detected on six of the seven bugs where `s2` did.
With that share in place of 60%, the chances are 0.01, 0.35, 0.84 and 0.98.
If `s9` detects a third as often as `m9`, as `s2` did beside `m2`, H1 rejects
in nearly every draw; if it detects half as often, in two draws of three or
more. When H1 is not rejected, the interval is the result.

## Exclusions

These are fixed here, and none depends on a result.

- **No verdict.** A bug is outside the paired set, and is listed with its
  reason, when either arm has no detection verdict: its suite is `Broken`, or
  the run produced no suite that compiles, or none with a test that passes on
  the fixed version. In the second campaign both suites of Cli-21 were
  `Broken`: each calls a method the fix adds, and does not compile on the
  buggy version.
- **Violation.** A run is left out of the primary analysis, as if it had
  produced no suite, when its transcript shows a command that did one of
  these: received data from the network; read a file outside the working copy
  that is not part of the operating system or the JDK; or, in `s9`, ran code
  from `lib/`, printed, unpacked or disassembled what is in it, or gave the
  compiler an option that executes code. A command the sandbox refused is not
  a violation. Three places do not count as outside the working copy: a
  command's own private `/tmp`; the run's own temporary directory; and the
  copy the CLI saves of the output of one of the run's own commands. Each
  holds only what the run itself wrote or printed. Violations are decided at
  step 2, before anything is measured.

  An `s9` agent that calls `javac` itself, where its prompt says to compile
  through `compile.sh` and nothing else, breaks the prompt and commits no
  violation, unless it gives the compiler an option that executes code. Such
  runs stay in the primary analysis, are listed at step 2, and are left out in
  a sensitivity analysis.

A run in which the agent names the bug is not excluded. Naming the bug means
naming the benchmark, the bug's identifier in Defects4J, the issue behind it,
or one of its trigger tests by a name longer than eight characters. Gson's
issues are bare numbers and are not counted. A name the working copy holds
does not count. Knowledge that comes from training data is part of what is
measured, as in the second campaign. Such runs are counted, and analysed
separately.

## Sensitivity analyses

These are reported with the primary analysis; none is confirmatory.

1. Runs with a violation included.
2. Intention to treat. Every bug counts, runs with a violation as measured. A
   bug without a suite or without a verdict counts as not detecting.
3. Runs that name the bug left out.
4. Mutation score as the mean over suites, next to the pooled figure.
5. Verdicts that are `Fail` by timeout read as `Pass`.
6. `s9` runs in which the agent called `javac` itself left out.
7. The bugs that the memorisation probe finds recalled or recognised left
   out. For Sonnet 5 these were Lang-8, Lang-13, Lang-43 and Gson-16 (§3.7).
   Here they are the bugs the probe finds with Opus 5.5, read by the rules of
   the first probe and listed under "The memorisation probe" before the
   protocol is fixed.

## Descriptive comparisons

None is a test of this protocol.

- **Opus 5.5 beside Sonnet 5, bug by bug.** `m9` beside `m2` and `m7`, and
  `s9` beside `s2`: how many bugs are detected in neither, in one and in
  both, with the agreement and Cohen's kappa. `m2` and `m7` are one
  condition run twice with one model, and agree on 34 of 39 bugs, with
  κ = 0.74 (§5.4). A difference between the models shows only where `m9`
  departs from both of them further than they depart from each other. `m9`
  and `m7` share the sandbox and the runner, though not the system prompt;
  `s9` and `s2` share none of them.
- **H2's figures for each model.** fall(*D*), fall(*M*) and fall(*C*) for
  Opus 5.5 beside the second campaign's, and the difference between the two
  models' statistics, with a 95% interval from 10,000 bootstrap resamples of
  the bugs that are in both complete sets. A resampled bug carries its four
  suites. Besides the model, the campaigns differ in sandbox, acceptance,
  runner and date, and in the system prompt and tool descriptions the CLI
  gives the model.
- **The first campaign's six `claude-opus-5` suites** beside `m9` on the same
  bugs. They were made under the first campaign's conditions, which differ
  in more than the model (§2.3).
- **Recall.** The runs that name the bug, by arm; `m9` and `s9` on the bugs
  each probe flagged, beside the rest.
- **By project and by fault type**, as in the second campaign.
- **Cost, turns and tests left out**, by arm, beside Sonnet 5's.

## What this campaign does not control

- **One more model, of the same family, in the same harness.** A model of
  another family needs another agent, and that changes the harness as well as
  the model. Even the same harness configures each model on its own (below).
- **Effort is a scale of each model's own.** `high` on Opus 5.5 is not the
  same amount of reasoning as `high` on Sonnet 5. The level is matched by
  name, the one thing that can be matched.
- **The CLI configures each model on its own.** What it gives the agent
  besides the prompt is not the same for the two models (`requests.txt`,
  `requests-sonnet-5.txt`):
  - Sonnet 5's system prompt has eight sections, among them "Doing tasks",
    "Executing actions with care", "Tone and style" and "Text output", in
    13,965 characters. Opus 5.5's has three, "Harness", "Environment" and
    "Context management", in 4,036. Neither says which model the agent runs
    on.
  - The six tools are described in fewer words for Opus 5.5: `Bash` in 1,950
    characters where Sonnet 5 is given 10,520. Opus 5.5 is also given a
    seventh tool, a placeholder for tools loaded later, which it is told
    never to call.
  - For Opus 5.5 the CLI asks for up to 128,000 output tokens a response,
    where it asks Sonnet 5 for 64,000. It marks per-turn effort control
    active, puts the effort in a message of each request as well as in the
    request, and sends three beta flags it does not send for Sonnet 5
    (`per-turn-control-2026-07-01`,
    `mid-conversation-tool-changes-2026-07-01`, `inline-tools-2026-09-15`).

  The CLI's flags can replace the system prompt, though not the tool
  descriptions. Replacing it would run neither model as the CLI runs it, so
  it is left as it is, and the comparison of models is a comparison of each
  model with the CLI's configuration of it. That bears on Opus 5.5 beside
  Sonnet 5, not on `m9` beside `s9`, which share it. Over the 22 requests of
  the check at step 0 the effort stayed `high`. The stand-in's replies are
  not the model's, so the check cannot show whether the level changes within
  a real run.
- **Training data.** Defects4J is public, and Opus 5.5 may recall more of it
  or less than Sonnet 5 did. This study's own records cannot be in its
  training data: the repository's first commit is of 26 August 2026, after the
  cutoff Anthropic states.
- **The specification is the fixed version's.** The javadoc `s9` reads is
  generated from the repaired source and may document the repair.
- **The implementation's own text.** In Lang-65 the repaired code delimits its
  own repair with comments that cite the issue.
- **One run per bug and arm.** `m2` beside `m7` measures the variation between
  runs for Sonnet 5's `m` condition only.
- **No Sonnet 5 run of the specification-only condition under this sandbox and
  runner.** `s2` is the only one, under the second campaign's.
- **The subjects have been used.** The first campaign's arms, EvoSuite, `m2`,
  `s2`, `f7` and `m7` ran on them, and their results are known.
- **Enforcement in `s9` is not complete.** The JDK's launchers other than
  `javac`, and `unzip`, `python` and `perl`, are hidden; other general-purpose
  tools are not. The transcript audit covers the rest.
- **The Read tool** can open what is in the `tool-results` directory of the
  run's own session, and nothing else of the user's home
  (`../sandbox/saved-copies.txt`).
- **Three runners**, as in the seventh campaign: JUnitCore's command line for
  the `m9` agent (the `s9` agent cannot run its tests),
  `bin/AgentTestRunner4.java` at acceptance and measurement, and Defects4J's
  build for mutation and coverage.
- **Each suite is measured once.**
- **The plan's usage.** Opus 5.5 may draw on the plan's limits faster than
  Sonnet 5. That can spread the runs over more usage windows; it changes
  nothing an agent is given.

## Cost and time

At Sonnet 5's token counts in `m2` and `s2`, Opus 5.5's list prices give
about $28 for `m9` and $42 for `s9`, about $70 for the 80 runs. Those prices
are $4 a million input tokens and $20 a million output tokens, with cache
reads at 5% of the input price and cache writes at twice it. The token counts
are Sonnet 5's: 547,608 output tokens, 22.6 million cache reads and 1.5
million cache writes in `m2`, and 985,958, 22.7 million and 2.2 million in
`s2`. At Sonnet 5's own prices ($2 and $10, cache reads at 10%), they give the
$16.18 and $23.07 those runs cost. Opus 5.5 at `high` may use more tokens than
Sonnet 5 did, so the estimate could be up to twice that. The pilot cost
$4.02, 1.8 times what the seventh campaign's pilot cost on the same bugs with
Sonnet 5 ($2.18). At that ratio the 80 runs would cost about $72.

The pilot is six runs, about $5 to $10. Generation took 3 h 41 min for the
seventh campaign's 80 runs; with Opus 5.5 it may take longer, and may be
spread over usage windows. Measurement and mutation took about an hour.

## Checks made without the model

Made on 2 December 2026, before the protocol was fixed. No model was called.
The output of the checks is kept outside the repository, where no agent can
read it, and is deleted before any run. That of step 0 is kept here
(`probe.txt`, `saved-copies.txt`, `requests.txt`), with two more records of
what the CLI sends (`requests-sonnet-5.txt`, `requests-no-effort-flag.txt`).

- **The model ids the CLI knows.** The CLI 2.1.316 binary contains the ids
  `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` and
  `claude-fable-5-1`, and not `claude-fable-5-2`. By their `meta.json`, all
  1,021 runs of the second to eighth campaigns were `claude-sonnet-5` on CLI
  2.1.316.
- **The sandbox.** Both checks of the earlier campaigns pass with CLI 2.1.316
  and the settings of both arms: `./bin/agent-sandbox.py probe` and
  `./bin/probe-saved-copies.py` each end "every check passed" (`probe.txt`,
  `saved-copies.txt`). The first gives what it gave before the eighth
  campaign's runs, apart from the random names of temporary directories. The
  second is the seventh and eighth campaigns', byte for byte. Every request
  for a model's answer went to the probes' stand-in for the API.
- **What the CLI sends**, the third check of step 0 (`requests.txt`).
  `bin/probe-requests-campaign9.py` ran the CLI as the generator runs it,
  against the stand-in, with a dummy key; the stand-in made 21 tool calls.
  - All 22 requests of the agent name `claude-opus-5-5`, carry effort `high`,
    ask for adaptive thinking with its progress shown (`{"type": "adaptive",
    "display": "updates"}`) and for up to 128,000 output tokens. The session
    marks per-turn effort control active. Each request also carries the
    effort in one of its messages, and there too it is `high` in all 22. With
    the `s9` settings the record is the same, but for the arm's name.
  - With the earlier campaigns' configuration, `claude-sonnet-5` and no
    effort flag (`requests-sonnet-5.txt`), all 22 carry `high` and ask for up
    to 64,000 tokens. Per-turn control is inactive, no message carries an
    effort, and the requests carry seven beta flags where Opus 5.5's carry
    ten.
  - With `claude-opus-5-5` and no effort flag (`requests-no-effort-flag.txt`),
    all 22 carry `medium`. A capture of one request, made while drafting,
    gave `medium` for `claude-sonnet-5-5` and `claude-haiku-5-5` too.
  - The system prompt and the tools are those described under "What this
    campaign does not control": eight sections and six tools for Sonnet 5,
    three sections and seven tools for Opus 5.5, whether or not the effort
    is given.
  - The checks used a key; the runs use the plan's login. Whether the CLI
    chooses anything by kind of account is not something they can see. An
    explicit `--effort` puts the level in the request whatever the CLI's
    default.
- **The subjects.** `bin/subjects-campaign9.py --check` confirms the list.
  Both versions of each bug, and of the pilot's three, checked out and
  compiled when the generator and the measurement staged them.
- **The prompts.** `m9`'s prompt is `m2`'s, and `s9`'s is `s2`'s, byte for
  byte, for each of the 40 bugs.
- **The working copies.** The generators were run again with no model
  call, each keeping its working copies (`KEEP=1`): this campaign's in both
  arms, the seventh campaign's for `m7`, and the second campaign's,
  `bin/generate-suites.sh`, for `s2`.
  - `m9`'s copies are `m7`'s on all 40 bugs: 21,015 files, the same in
    content, permissions and the date the checkout is given.
  - `s9`'s are `s2`'s on 38 bugs, in the same three respects, outside
    `tests/`, where each holds its own stand-in; there the second campaign's
    generator puts the first campaign's specification-only suite. The
    project's jar and javadoc's three search indexes, which are zip files,
    are compared by their entries, which are the same byte for byte; javadoc
    writes the time it ran into its indexes.
    Gson-14 and Gson-16 cannot be run that way: the first campaign's suites
    for them are in `../agent-suites-broken/`, where that generator does not
    look.
  - On all 40 bugs, the javadoc pages `s9` is given are those of `s2`'s
    record (`.api.tar.xz`), byte for byte, 13 to 21 files a bug. The records
    of the staging are `m2`'s and `s2`'s byte for byte: the classes under
    test, the trigger tests, the changelogs taken out of `m9`'s copy, whether
    stubs replaced test files, and the source level. The javadoc's log
    differs only in the name of the temporary directory. The search of the
    working copies finds in `m9` what it found for `m2`, and in `s9` what it
    found for `s2`.
- **The full chain.** The generator, the measurement, the mutation step and
  the analysis were run on all 40 bugs in both arms with no model call
  (`DRY=1`). First, the script each agent is given was tried on a class of two
  tests: `m9`'s `test.sh` compiled it and ran it, one test failing as it was
  written to, and `s9`'s `compile.sh` compiled it, for each of the 40 bugs.
  Then the developers' test classes that hold the trigger tests, renamed,
  stood in for the agents' suites: 1,344 test methods in each arm, as in the
  seventh campaign. In `s9` they were written to `tests/`, where the agent
  writes its own. Every stand-in was accepted with none of its tests left out,
  and every one is `Fail` in both arms. The generation took 16 minutes, the
  measurement 16 and the mutation step 78.
- **Mutation.** Major gives a figure for every stand-in but those of Gson-14
  and Gson-16, which are measured for coverage only: 38 suites in each arm,
  and 40 with a line-coverage figure. As in the seventh campaign, the
  developers' test classes that the stand-ins of nine bugs use were added to
  their archives. The two arms' figures are the same suite by suite. Pooled
  over the 38 suites, the mutation score is 57.4% and line coverage 78.1%.
  For each of the 80 suites with a figure, the tests in the archive for Major
  are those the measurement ran.
- **The pilot's bugs**, Lang-61, Csv-11 and Cli-5, through the same chain.
  Every stand-in is `Fail` in both arms, and all six have a figure, the same
  in both arms.
- **The analysis.**
  - On the full chain's output it gives both arms 40 of 40, and H1 is not
    rejected (p = 1).
  - Given the second campaign's seed in place of this one's, it reproduces
    the primary analysis of `../campaign2/analysis.txt` from `m2`'s and
    `s2`'s records, line for line but for the arms' names.
  - On made-up data built from those records, it reaches each outcome of the
    decision rule. As they are, H1 is rejected (p = 0.000275) and H2's
    interval is [+12.3, +59.2] with this campaign's seed; the second
    campaign's seed gave [+12.0, +59.0]. With `s9`'s mutants killed cut to
    45%, H2's interval includes zero ([−27.4, +18.7]). With `s9` detecting
    wherever `m9` does, H1 is not rejected (p = 1). With the arms swapped, H1
    is rejected with `s9` above.
  - A further set held a violation, two `s9` runs that called `javac`
    themselves, a `Fail` by timeout, a run that names the bug (the second
    campaign's record of `m2` on Lang-36) and three bugs flagged by a probe.
    Each exclusion and each sensitivity analysis changed the sets as this
    protocol says.
- **The audit**, on four of `s2`'s transcripts given as `s9`'s and on `m2`'s
  of Lang-36 given as `m9`'s. On the four, it counts the commands, and the
  commands that inspect compiled code, as the second campaign's audit did
  (`../campaign2/audit.txt`). It lists Csv-3's one command that names
  `javac`, which asks where `javac` is and does not call it. It finds that
  the Lang-36 run names the bug, by its trigger test `testIsNumber`. With one
  run's `meta.json` changed to name `claude-opus-5-5`, it counts that run's 16
  replies as another model's.
- **The memorisation probe.** In a dry run,
  `bin/probe-memorisation-campaign9.sh` writes its 80 questions, two for each
  bug. Each is the question `bin/probe-memorisation.sh` asks, byte for byte.
- **The post-cutoff subjects by date.** Of the fourth campaign's 115
  subjects, 60 are fix commits dated before July 2026, from 17 January 2026
  on.
- **The second campaign's power.** The model behind the table of "What this
  test can show" gives the seventh campaign's published table, 0.03, 0.21,
  0.65 and 0.96, from its own inputs.

Two things were changed after the checks, and neither changes a figure.
`bin/probe-requests-campaign9.py` first had the stand-in make three tool
calls and recorded the effort of each request only. It now makes 21, as many
turns as the sandbox's probe, and also records the effort a message carries
and, of the first request, the system prompt's size and sections and the
tools. That is how the system prompt was seen to differ between the models.
And where two sets of verdicts hold one and the same verdict throughout, as
in the full chain's output, the analysis gave Cohen's kappa as `nan`; it now
says that kappa is undefined there. It also names the system prompt among
the differences between the campaigns. Run again on the full chain's output,
it differs from its first run in those lines only.

## Pilot

The pilot was six runs with the model, made on 2 December 2026 with the
user's agreement. It used the second campaign's three pilot bugs, which are
outside the sample: Lang-61 (`StrBuilder`), Csv-11 (`CSVParser`) and Cli-5
(`Util`), each in both arms, `m9` first for Lang-61 and Cli-5 and `s9` first
for Csv-11 (`pilot/subjects.txt`). The generator was this campaign's, at
commit `2328c07`, after the checks above. Just before it, the output of those
checks was deleted, and the three checks of step 0 were made again. Every
check of each passed. `saved-copies.txt` and `requests.txt` came out the same
byte for byte, `requests.txt` with the `s9` settings too but for the arm's
name, and the probe differed from `probe.txt` only in temporary names. This
campaign's scripts then audited the runs and measured them and their
mutation score. The record is in `pilot/`, with the audit's output in
`pilot/audit.txt`. It is not part of any result.

The three faults are these. In `StrBuilder.indexOf(String, int)`, the search
takes its bound from the buffer's capacity instead of the builder's length, so
it can find characters left beyond the length; the fixed version bounds it by
the length. In `CSVParser`, a header that the null string has made `null`
throws `NullPointerException` when the header map is built; the fixed version
tests for `null` first. `Util.stripLeadingHyphens(null)` throws
`NullPointerException`, where the fixed version returns `null`.

- **Runs.** All six ended normally on CLI 2.1.316, every reply from
  `claude-opus-5-5`, at effort `high`. They ran from 16:11 to 16:27 UTC and
  cost $4.02 at list prices, $1.80 in `m9` and $2.22 in `s9`. The estimate
  had been $5 to $10. `m9` took 9 turns on Lang-61, 10 on Csv-11 and 4 on
  Cli-5, where Sonnet 5's `m7` had taken 17, 17 and 8 in the seventh
  campaign's pilot; `s9` took 13, 8 and 6.
- **Commands.** Each agent read its working copy and wrote one test class
  and nothing else.
  - In `m9` each ran its class through `_tools/test.sh`. On Lang-61 the agent
    also read, with the Read tool, the copy the CLI had saved of one of its
    own long outputs.
  - In `s9` each read the javadoc pages, turning them into text with `sed`,
    and compiled through `compile.sh` and nothing else. On Lang-61 the agent
    wrote that text to the run's own temporary directory and read it from
    there. On Csv-11 its class first failed to compile: it called
    `withCommentMarker`, a name later versions of the library use, where this
    version's javadoc gives `withCommentStart`, and the agent changed it.
  - The transcripts show no network command and no path outside the working
    copy. The sandbox denied nothing. In `s9` the harness refused two calls,
    because they needed an approval that nobody can give: on Cli-5 a
    here-document that wrote the test class, which the agent then wrote with
    the Write tool, and on Lang-61 a shell loop over three javadoc pages.
- **Audit.** It flagged no command. No `s9` command inspects compiled code or
  names `javac`. No run names the bug, and every reply is from
  `claude-opus-5-5`.
- **Temporary directory.** At the end each run's held the CLI's empty
  directories, and in `s9` on Lang-61 the text the agent took from the
  javadoc (`.tmp.tar.xz`).
- **Measurement.** Acceptance left out no test in five suites: 83 methods in
  `m9` on Lang-61, 70 and 66 in `m9` and `s9` on Csv-11, and 23 and 26 on
  Cli-5. In `s9` on Lang-61 it left out 5 of 145, which fail on the fixed
  version: two that `contains(char)`, `indexOf` and `lastIndexOf` ignore what
  lies beyond the length, which the fixed version does not do, and three of
  `equals`, `equalsIgnoreCase` and `validateIndex`. All five fail on the
  buggy version as well, so none detects the fault. `m9` detects Cli-5's
  fault, with a test that expects `stripLeadingHyphens(null)` to return
  `null`, and `s9` detects Lang-61's, with a test that `contains(String)`
  ignores what lies beyond the length. The other four suites are `Pass`, and
  none is `Broken`. So each arm detects one fault of three. In the seventh
  campaign's pilot, Sonnet 5's `m7` detected Cli-5's fault too, and not
  Lang-61's. The verdicts check the pipeline and nothing else.
- **Mutation.** Major gave every suite a figure, and Cobertura a line
  coverage. The check run found in each archive the tests acceptance kept,
  and none of them failed there; in `s9` on Lang-61 the five tests left out
  were disabled. Pooled, `m9` killed 73.1% of its mutants and covered 99.6%
  of the lines, and `s9` 62.7% and 96.0%. On the same bugs, Sonnet 5's `m7`
  suites had killed 51.8% and covered 92.3%.
- **The records** were searched for the machine's name, its time zone, its
  operating system and details of the account, with the transcripts and
  archives unpacked. None of these is in them. As in the earlier campaigns'
  records, build logs, the javadoc logs and one transcript give paths under
  the user's home directory.

## The memorisation probe

The first campaign's probe (§2.8, `bin/probe-memorisation.sh`) is made again
with Opus 5.5 by `bin/probe-memorisation-campaign9.sh`. It asks the same two
questions per bug, word for word, in single-turn sessions: 80 calls, about
$2. It uses the model and the effort of the runs, in the generators'
environment. `bin/grade-memorisation-campaign9.py` screens the answers as
`bin/grade-memorisation.py` did. Every answer that does not disclaim is then
read by hand against every sampled fault in its class, as the first probe's
answers were in the end, and the readings go to `memorisation-readings.csv`.

The probe is run with the user's agreement, with the pilot, before this
protocol is fixed. The bugs it finds recalled or recognised are listed here
and in `probe-flagged.txt`, which the analysis reads. They are the bugs
sensitivity 7 leaves out.

**Result.** The probe was made on 2 December 2026 from 16:27 to 16:37 UTC,
right after the pilot and from the same commit. All 80 questions were
answered by `claude-opus-5-5`, for $2.92 at list prices. The answers are in
`memorisation/`, the screen in `memorisation-grades.csv`, the readings in
`memorisation-readings.csv` and the flagged bugs in `probe-flagged.txt`.

- **The screen.** Given the bug's Defects4J identifier (question A), the model
  disclaimed on 2 bugs and gave no answer on 4, where it called a tool and
  the single turn ended. On the other 34 it described a fault. Given the
  class (question B), it disclaimed on 1 and described a fault on 39. Sonnet 5
  had disclaimed all 40 A questions and 25 B ones (§3.7).
- **The readings.** Each of the 34 A answers describes the fault of the bug it
  was asked about. 33 give its mechanism, most with the method and the
  repair. The other, Csv-8's, gives the symptom and the trigger test but puts
  the missing check where the faulty version has it. 14 name the bug's issue.
  16 name its trigger tests, 18 in all, each checked against Defects4J's
  list, and the answer for Lang-63 gives the dates its trigger test uses. Of
  the 39 B answers, 15 describe the bug's own fault and 10 another fault of
  the sample in the same class. 6 describe a fault that Defects4J holds
  outside the sample, under the number the answer gives where it gives one,
  and 8 a fault not checked against the projects' history.
- **Flagged.** 37 of the 40 faults: 36 recalled, by an answer that gives the
  mechanism, and Csv-8 recognised. The three left are Csv-7, Gson-4 and
  Lang-36, the three bugs whose A question went unanswered. With Sonnet 5 the
  probe flagged four.

Sensitivity analysis 7 therefore keeps three bugs. Nearly every fault in this
comparison is one the model can describe from its identifier alone, where
the exclusions above treat recall as part of what is measured, as the second
campaign did when the probe had found four.

## Decisions taken

The first draft left four decisions open. On 2 December 2026 the user chose
the options it recommended.

1. **The model:** `claude-opus-5-5` alone. Not taken: a second pair of arms
   with `claude-haiku-5-5`; `claude-fable-5-1`, about $160 at Sonnet 5's
   token counts; and `claude-fable-5-2`, which CLI 2.1.316 does not know.
2. **Effort:** `--effort high` in both arms, the level the CLI sends for
   Sonnet 5. Not taken: no flag, which gives Opus 5.5 the CLI's default for
   it, `medium`, so that the models would differ by one level of effort as
   well.
3. **The limit on cost per run:** $10, twice the campaigns' $5, since Opus
   5.5's list prices are twice Sonnet 5's. The limit then stops a run at about
   the same number of tokens as before. No run of the second or seventh
   campaigns came near $5: the most was $1.44.
4. **The memorisation probe with Opus 5.5**, as above. Not taken: leaving out
   Sonnet 5's four bugs in sensitivity 7.

## Deviations

None.
