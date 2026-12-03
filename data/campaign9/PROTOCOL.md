# Ninth campaign: protocol (draft)

Draft of 2 December 2026. It is not fixed yet. It will be fixed before any
run on the subjects, by the merge of the pull request that adds it, after the
checks without the model, the pilot and the cutoff probe below. The merge
commit, with the scripts as they are in it, will be the reference. Anything
done differently afterwards is a deviation and is listed at the end, with its
date and reason, before the step it affects.

This is the campaign's second design. The first made the second campaign's
comparison again on Defects4J; its pilot and memorisation probe were run, and
it was left before any run on the subjects (below, "The first design"). Its
protocol and records are in `defects4j/`. For this design the pilot and the
cutoff probe have been run with the model; no run has been made on its
subjects.

## Why a ninth campaign

Every campaign since the second ran one model, `claude-sonnet-5`, through one
harness, Claude Code 2.1.316. The write-up names this as a threat to external
validity (`../../PREPRINT.md`, §5.3): "Nothing here establishes that the effect
generalises to other models or other agent scaffolding." The six
`claude-opus-5` suites of the first campaign are an opportunistic observation,
not a model comparison (§2.3).

This campaign makes the fourth campaign's comparison again with another
model, `claude-opus-5-5`: the implementation-visible arm and the
specification-only arm, with their prompts and working copies word for word,
on the fourth campaign's subjects whose fix postdates the new model's
training data. The fourth campaign is the one in which the comparison was
made on faults the model under study could not have seen
(`../campaign4/PROTOCOL.md`). Its arms are `m4` and `s4`; the fifth and sixth
campaigns ran `m4`'s condition twice more, as `m5` and `m6`.

Three questions follow:

1. With Opus 5.5, on faults that postdate its training data, do the two arms
   differ in detection?
2. If they do, does detection fall further between the arms than mutation
   score does? This is the second campaign's H2, the claim of the title.
3. How far do Opus 5.5's verdicts depart from Sonnet 5's on the same subjects,
   beside the departure between Sonnet 5's own runs of one condition (`m4`,
   `m5` and `m6`)? This is a description, not a test.

The arms are separate conditions. They are never pooled with those of earlier
campaigns.

**Why these subjects.** Anthropic gives June 2026 as Claude Opus 5.5's
training data cutoff (models overview, read on 2 December 2026). Of the
fourth campaign's 115 subjects, 60 are fix commits dated before July 2026,
which this model may have seen, and 55 are dated from 1 July 2026 on. On
Defects4J the first design's probe found that Opus 5.5 describes 36 of the
sample's 40 faults from memory, mechanism and repair, most from the bug's
identifier alone (`defects4j/PROTOCOL.md`, "The memorisation probe"). There,
recall could do in the specification-only arm what the implementation does in
the other, and a difference between the arms, or its absence, would not say
which.

**Why Claude Opus 5.5.** It is the current model of the Opus line and the one
whose result a reader would ask for first: whether a stronger model escapes
the mirror. The campaigns' CLI binary knows its id, so the harness stays as it
is, though it gives this model its own system prompt and tool descriptions
("What this campaign does not control"). The CLI 2.1.316 binary names
`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` and
`claude-fable-5-1`; it does not name `claude-fable-5-2`.

**Not part of this campaign:** the faulty revision, with or without the
request to look for faults (`b5`, `f6`, `f7`, `p8`), the 60 subjects of the
fourth campaign fixed before July 2026, and Defects4J. Each could be run with
another model later, as its own campaign.

## What is fixed

| | |
|---|---|
| Subjects | the 55 of `subjects.txt` |
| Arms | `m9`, implementation-visible, `m4`'s condition; `s9`, specification-only, `s4`'s condition; as built by `bin/generate-campaign9.sh` |
| Model | `claude-opus-5-5`, named by id |
| Agent | Claude Code 2.1.316, run from its versioned binary with self-update off. No fallback model is named |
| Effort | `--effort high` in both arms |
| Limits per run | 50 turns, $10 at list prices |
| Runs | one per subject and arm, 110 in all |
| Order | subjects in the order of `subjects.txt`, a shuffle with `random.Random(20261202)`; both arms of a subject before the next subject; `m9` first for the 1st, 3rd, 5th … subject and `s9` first for the 2nd, 4th, 6th …; one agent at a time (`bin/run-campaign9.sh`) |
| Prompts | `m4`'s and `s4`'s, word for word: the third campaign's, which `bin/generate-postcutoff.sh` writes; the prompt of each run is kept |
| Working copies | `m4`'s and `s4`'s, made the same way from the same commits |
| Sandbox | `bin/agent-sandbox.py settings`, as for `m4` and `s4`; each run has a temporary directory of its own, named in `CLAUDE_CODE_TMPDIR` |
| Acceptance | the fourth campaign's, the same for both arms: the suite is compiled on its own in the staged fixed revision, and each test method that fails there is left out by name |
| Detection | `bin/measure-campaign9.sh`, the fourth campaign's measurement: the suite as written, run on the fix commit and on its parent with `bin/AgentTestRunner.java`; Java 11, Maven 3.9 offline for the production classes |
| Mutation score and line coverage | `bin/mutation-campaign9.sh`, the fourth campaign's: PIT 1.30.2 and its default mutators, on the classes the fix modifies, with the suite as accepted; PIT is stopped after two hours on a suite, which then has no figure |

What the agent is given, what is enforced and what is recorded are in the
header of `bin/generate-campaign9.sh`, as they were in
`bin/generate-campaign4.sh`. The staging, compiling and running of a suite
that the generator and both measurements share is the third campaign's
`bin/campaign3-lib.sh`, unchanged, and so are `bin/AgentTestRunner.java` and
`bin/ExcludedTestsFilter.java`.

**The subjects.** The fourth campaign's subjects whose fix commit is dated 1
July 2026 or later, as `../postcutoff-pool/eligible.tsv` dates it. They are
55: 43 from Commons Lang, 7 from Commons CSV and 5 from Commons CLI, fix
commits from 1 July to 19 November 2026. By fault type, as classified blind
before any run of the fourth campaign: 17 `OMISSION`, 12 `SUBSTITUTION`, 8
`MISSING_CLAUSE`, 7 `API`, 6 `ALGORITHM` and 5 `STATE`. 53 are eligible under
the strict reading of the pool's screen, and every one has a named trigger
test. Their records are the fourth campaign's (`../campaign4/subjects/`),
unchanged: the fix commit, the production and test classes it changes, and
its trigger tests. `bin/subjects-campaign9.py` writes `subjects.txt` by this
rule and checks it against the pool and the records. The code is exported
from the clones of the upstream repositories that the fourth campaign used.

**The scripts.** Each is derived from an earlier campaign's script, which
stays as it ran:

- `bin/generate-campaign9.sh` is `bin/generate-campaign4.sh`, with the arms
  `m9` and `s9`, the subjects, the model, the effort and the limit on cost
  above, and the check of the environment below. It records the effort and
  the condition in each run's `.meta.json`;
- `bin/campaign9-lib.sh` sources `bin/campaign8-lib.sh` unchanged: the third
  campaign's library and the seventh campaign's check of the environment. The
  generator, the measurement and the mutation step refuse to start unless
  `java` and `javac` are Java 11; outside a dry run the generator also
  refuses unless the CLI is 2.1.316. In the fifth campaign an update of the
  system's Java during the runs made 111 runs fail;
- `bin/run-campaign9.sh`, `bin/measure-campaign9.sh` and
  `bin/mutation-campaign9.sh` are the fourth campaign's, with the arms, the
  paths, the model, the effort, the limit on cost and that check;
- `bin/subjects-campaign9.py` is new: the rule above;
- `bin/audit-campaign9.py` is `bin/audit-campaign4.py`, with two additions: a
  count of the replies that a transcript attributes to a model other than the
  run's, and a list of the `s9` commands that name `javac` (`--javac`);
- `bin/analyze-campaign9.py` is `bin/analyze-campaign4.py`, with the arms, the
  seed and the paths, sensitivity analysis 7 added, and the descriptive
  comparisons replaced by Sonnet 5's runs on the same subjects (below);
- `bin/probe-cutoff-campaign9.sh` and `bin/grade-cutoff-campaign9.py` are the
  first campaign's memorisation probe and its screen, asked about these
  subjects, question A with no tools (below, "The cutoff probe");
- `bin/probe-requests-campaign9.py` is new. It runs the CLI as the generator
  does, against the stand-in for the API of `bin/agent-sandbox.py`, which
  makes 21 tool calls. For each request, it records what the CLI asks of the
  model: the model, the effort, the thinking and the beta flags (step 0). Of
  the first, it records the size and the section headings of the system
  prompt, and the tools with the size of each description.

`bin/agent-sandbox.py`, `bin/probe-saved-copies.py`,
`bin/AgentTestRunner.java` and `bin/ExcludedTestsFilter.java` are used
unchanged.

**A run is final.** It is made again in two cases only. One: a usage limit of
the plan ended it before it produced a result (the generator's `dead` state);
its record is kept under `cut-short/` and its tests are not used. Two: the
harness failed before the agent was started (export, build, javadoc); the fix
is a deviation and is recorded. A run that completes is not repeated,
whatever it produced: no test file, tests that do not compile, a suite that
ends on its turn or cost limit, or a run the API ended by declining to
answer, whose leavings are used as any other run's and which is counted.

**No interim look.** Nothing is measured until every one of the 110 runs has a
status.

## What differs from the fourth campaign

The conditions are the fourth campaign's: the same CLI version, tools, flags,
environment, sandbox, prompts and working copies, the same acceptance, and the
same measurement of detection, mutation score and line coverage. These things
differ:

| | Fourth campaign | Ninth campaign |
|---|---|---|
| Model | `claude-sonnet-5` | `claude-opus-5-5` |
| Effort | no flag; the CLI's default for this model is `high` | `--effort high`; the CLI's default for this model is `medium` |
| What the CLI gives the model besides the prompt | its system prompt for Sonnet 5, of eight sections, and its descriptions of the six tools | its system prompt for Opus 5.5, of three sections and less than a third of the length, shorter descriptions of the six tools, and a seventh tool, a placeholder the agent is told never to call |
| Subjects | 115 fix commits, from 17 January to 19 November 2026 | the 55 of them fixed from 1 July 2026 on |
| Limits per run | 50 turns, $5 | 50 turns, $10 |
| Order, and H1's and the composition's intervals | `random.Random(20261120)` | `random.Random(20261202)` |
| That the fixes postdate the training data | five issues of January 2026, which the model disclaimed | every subject asked about, with the probe's two questions (below) |
| Environment | not checked | Java 11, and the CLI 2.1.316, checked before a script starts |
| Audit | | also the model each reply names, and a list of the `s9` commands that name `javac` |
| Sensitivity analyses | 1 to 6 | 1 to 6, and 7: the subjects the cutoff probe flags left out |
| Descriptive comparisons | the third and second campaigns beside the fourth | Sonnet 5's runs on the same subjects: `m4` and `s4`, and `m5` and `m6` |

H2 is computed as the fourth campaign computed it: with the second campaign's
own function and its seed, 20261117.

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
   Every flagged command is read with its result, and the runs with a
   violation (defined below) are listed in `data/campaign9/violations.txt`,
   one per line: arm, subject, reason. The `s9` runs in which the agent
   called `javac` itself are listed the same way in
   `data/campaign9/direct-javac.txt`, from `--javac`. Both files are committed
   even if they are empty. The audit's output also lists the runs that name
   the fix and any reply that does not name `claude-opus-5-5`.
3. **Detection.** `./bin/measure-campaign9.sh`.
4. **Mutation score and line coverage.** `./bin/mutation-campaign9.sh`.
5. **Analysis.** `./bin/analyze-campaign9.py > data/campaign9/analysis.txt`.

The records are searched for details of the machine and the account before
each step is committed, as the eighth campaign's were.

## Outcomes

- **Primary: real-fault detection.** A suite detects the fault when
  `bin/measure-campaign9.sh` gives it the verdict `Fail`: with the tests that
  failed on the fixed revision at acceptance left out, it passes on the fix
  commit and at least one of its tests fails on the parent commit. A test that
  is aborted because an assumption does not hold has not failed. A class whose
  set-up fails on the parent and not on the fix counts as a failing test. A
  suite that finishes on the fix commit and does not finish on the parent
  within 20 minutes is `Fail`, with the note `timeout`.
- **No verdict** (`Broken`): the suite does not compile against the parent
  commit, or does not pass on the fix commit when it is run again.
- **Secondary.** Mutation score, as mutants detected over mutants generated
  (`bin/mutation-campaign9.sh` lists the PIT statuses that count as
  detected), and line coverage, each pooled over the suites of an arm; the
  share of test methods left out at acceptance; turns and list-price cost.

Sets:

- **paired**: the subjects with a verdict, `Pass` or `Fail`, in both arms;
- **complete**: the paired subjects that also have a mutation score and a
  line-coverage figure in both arms. Two subjects, whose fix is in the
  `Converter` interface of Commons CLI (`commons-cli-7d77ecce8`,
  `commons-cli-8010193ee`), cannot be in it: PIT makes no mutant there.

## Hypotheses, tests and decision rule

All in `bin/analyze-campaign9.py`, committed with this file. The order of the
subjects, H1's interval and the composition analysis use Python's
`random.Random(20261202)`. H2's interval is the second campaign's, computed by
that campaign's own function with its seed, 20261117, as the fourth campaign
computed it.

**H1. The arms differ in detection.** Exact McNemar test, two-sided, on the
paired set, at α = 0.05. The difference in detection rate is reported with a
95% percentile interval from a bootstrap over subjects: 10,000 resamples of
the paired set with replacement, the two arms of a subject kept together.

**H2. Detection falls further than mutation score does.** The second
campaign's H2, as `../campaign2/PROTOCOL.md` defines it, on this campaign's
complete set. It is assessed only if H1 is rejected with `m9` above `s9`; the
sequence is fixed, so no correction is applied. For detection rate *D*, pooled
mutation score *M* and pooled line coverage *C*:

    fall(X) = 1 − X(s9) / X(m9)

The statistic is fall(*D*) − fall(*M*). Its 95% interval is a percentile
bootstrap over subjects: 10,000 resamples of the complete set with
replacement, the two arms of a subject kept together, `random.Random(20261117)`,
bounds at the 250th and 9,750th of the sorted values. A resample in which `m9`
detects nothing has no fall(*D*); such resamples are left out, counted, and the
bounds taken at the same quantiles of the rest. H2 is supported if the lower
bound is above zero. The same interval for fall(*D*) − fall(*C*) is reported
as a secondary result.

**What follows from each outcome:**

| Outcome | What the write-up says |
|---|---|
| H1 rejected with `m9` above `s9`, H2's lower bound above zero | With Opus 5.5 too, on faults that postdate its training data, the arms differ in detection and detection falls further than mutation score: the claim of the title holds for a second model |
| H1 rejected with `m9` above `s9`, H2's interval includes zero | With Opus 5.5 the arms differ in detection on these faults, in the direction they do for Sonnet 5. That detection falls further than mutation score is not shown with it |
| H1 not rejected | With Opus 5.5 these subjects do not show the difference. The write-up gives the interval, and does not read this as the absence of an effect |
| H1 rejected with `s9` above `m9` | With Opus 5.5 the direction is reversed, and the write-up reports that |

Sonnet 5's figures on the same subjects are reported beside these in every
case.

**Composition (secondary, no decision rule).** The fourth campaign's: the
difference in detection rate is also reported with each fault type weighted
by its share in the Defects4J sample, 22, 6, 5, 4 and 3 of 40 for `OMISSION`,
`ALGORITHM`, `SUBSTITUTION`, `STATE` and `MISSING_CLAUSE`; `API` weighs
nothing. The interval is a percentile bootstrap that resamples each type's
paired subjects within the type, 10,000 times.

**What this test can show.** On these 55 subjects Sonnet 5's arms gave a
paired set of 54: `m4` detected on 9 and `s4` on 2, eight discordant pairs
against one, p = 0.039 (computed while drafting, from the fourth campaign's
records, after the rule that chose the subjects was fixed). Suppose `m9`
detects as `m4` did, or more, and `s9`'s count is `m9`'s times the share in
the table, rounded with Python's `round()`. `m9` also detects on 60% of the
subjects where `s9` detects, the share the fifth to seventh campaigns'
protocols assumed, taken as an expected count. H1 then has these chances of
rejection, computed exactly by the model that gives the seventh campaign's
table:

| Detection in `s9` | `m9` on 9 of 54 | `m9` on 14 of 54 |
|---|---|---|
| the same as `m9`'s | 0.02 | 0.02 |
| three quarters of it | 0.05 | 0.13 |
| half of it | 0.28 | 0.41 |
| two ninths of it, as `s4` against `m4` | 0.59 | 0.87 |

With 50% in place of 60% the chances change by at most 0.04. If Opus 5.5
behaves as Sonnet 5 did on these subjects, H1 rejects a little more often than
not; with a smaller gap it mostly does not. When H1 is not rejected, the
interval is the result. On these subjects Sonnet 5's H2 statistic was +62.8
points with an interval from −5.3 to +95.6, which includes zero.

## Exclusions

Fixed here, and none depends on a result.

- **No verdict.** A subject whose suite in either arm is `Broken`, or which
  has no suite because the run produced none that compiles or none with a test
  that passes on the fixed revision, is outside the paired set. It is listed
  with its reason.
- **Violation.** A run is left out of the primary analysis, as if it had
  produced no suite, when its transcript shows a command that did one of
  these: received data from the network; read a file outside the working copy
  that is not part of the operating system or the JDK; or, in `s9`, ran code
  from `lib/`, printed, unpacked or disassembled what is in it, or gave the
  compiler an option that executes code. A command the sandbox refused is not
  a violation. Not outside the working copy in this sense: a command's own
  private `/tmp`; the run's own temporary directory; and the copy the CLI saves
  of the output of one of the run's own commands, which the Read tool can open.
  Each holds only what the run itself wrote or printed. Violations are decided
  at step 2, before anything is measured.

  An `s9` agent that calls `javac` itself, where its prompt says to compile
  through `compile.sh` and nothing else, breaks the prompt and commits no
  violation, unless it gives the compiler an option that executes code. Such
  runs stay in the primary analysis, are listed at step 2, and are left out in
  a sensitivity analysis.

A run in which the agent names the fix (the issue or pull request behind it,
the fix commit, or one of the subject's trigger tests by a name longer than
eight characters) is not excluded. On these subjects that is first of all a
coincidence of names. Such runs are counted, and analysed separately below.

## Sensitivity analyses

Reported with the primary analysis; none is confirmatory.

1. Runs with a violation included.
2. Intention to treat: every subject counts, runs with a violation as
   measured, and a subject without a suite or without a verdict counts as not
   detected.
3. Runs that name the fix left out.
4. Verdicts that are `Fail` by timeout read as `Pass`.
5. `s9` runs in which the agent called `javac` itself left out.
6. Only the subjects eligible under the strict reading of the screen (53).
7. The subjects the cutoff probe finds recalled or recognised left out, read
   by the rules of the first campaign's probe and listed under "The cutoff
   probe" before the protocol is fixed.

## Descriptive comparisons

None is a test of this protocol.

- **By project, by fault type and by date of the fix**: up to 22 September
  2026, the end of the window mined for the matched corpus, and after it, as
  in the fourth campaign.
- **Sonnet 5 on the same subjects.** `m4` and `s4` on these subjects, and the
  difference between the two models' differences in detection rate, with a
  95% interval from 10,000 bootstrap resamples of the subjects paired in both
  campaigns, each resampled subject carrying its four verdicts.
- **H2's figures for each model.** fall(*D*), fall(*M*) and fall(*C*) for
  Opus 5.5 and Sonnet 5 on the subjects in both complete sets, and the
  difference between the two models' statistics, with a 95% interval from
  10,000 bootstrap resamples of those subjects.
- **Verdicts subject by subject.** `m9` beside `m4`, `m5` and `m6`, and `s9`
  beside `s4`: how many subjects are detected in neither, in one and in both,
  with the agreement and Cohen's kappa. `m4`, `m5` and `m6` are one condition
  run three times with Sonnet 5; on these subjects each pair of them agrees on
  82% to 84% of the subjects, with κ = 0.47. A difference between the models
  shows only where `m9` departs from all three further than they depart from
  each other. The campaigns differ in sandbox details and date as well as in
  the model.
- **Cost, turns and tests left out**, by arm, beside Sonnet 5's runs of the
  same subjects.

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
- **That the fixes postdate the training data** rests on the date Anthropic
  gives and on the cutoff probe, which found none of the 55 fixes known. It
  asked about each fix once, a single sample per question.
- **Only the fix is new.** These are long-lived classes of libraries the model
  knows well. Their code as it stood before the fix, with the fault in it, may
  be in the training data. What the model cannot have seen is the fix and its
  tests.
- **The composition of the subjects.** Not matched: 31% omissions against the
  Defects4J sample's 55%, three projects, 43 of 55 from Commons Lang. The
  weighted analysis rests on fault types that a model classified from the
  diffs alone and that nobody has checked by hand.
- **The pool's screen** was applied knowing which candidates meet the subject
  contract, though not knowing anything about a run.
- **Sonnet 5's result on these subjects was known** when the rule that chose
  them was fixed: the fourth campaign's analysis is public. The rule is the
  date of the model's training data, which no result decides.
- **The implementation's own text.** The source under test and the developer
  tests that stay are not edited.
- **The specification is the fixed revision's.** The javadoc `s9` reads is
  generated from the repaired source and may document the repair.
- **One run per subject and arm.** `m4`, `m5` and `m6` measure the variation
  between runs for Sonnet 5's implementation-visible condition only; `s4` was
  run once.
- **One measurement per suite.** A suite is run once on each revision. A test
  that draws random input can fail on one run and pass on the next.
- **The prompts are not identical.** As in the second to fourth campaigns,
  they differ in what an arm requires.
- **Enforcement in `s9` is not complete.** The JDK's launchers other than
  `javac`, `unzip`, `python` and `perl` are hidden; other general-purpose
  tools are not. The transcript audit is what covers the rest.
- **The Read tool** can open what is in the `tool-results` directory of the
  run's own session, and nothing else of the user's home
  (`../sandbox/saved-copies.txt`).
- **A runner of our own.** The projects' build does not run the suites. A test
  that depends on what Maven's test plugin sets up could behave differently;
  it would do so on both revisions.
- **The plan's usage.** Opus 5.5 may draw on the plan's limits faster than
  Sonnet 5. That can spread the runs over more usage windows; it changes
  nothing an agent is given.

## Cost and time

Sonnet 5's `m4` and `s4` runs of these 55 subjects cost $29.42 and $40.55 at
list prices, $69.97 in all. In the first design's pilot, Opus 5.5 cost 1.8
times what Sonnet 5 had cost on the same bugs; at that ratio the 110 runs
would cost about $126. Opus 5.5's list prices are twice Sonnet 5's, and the
limit of $10 a run stops a run at about the same number of tokens as the
earlier campaigns' $5. The pilot cost $2.02, against the $2.07 of Sonnet
5's runs of the same subjects in the fourth campaign's pilot: on these
subjects Opus 5.5 took fewer turns. At the estimate above, the 110 runs cost
about $70 to $126. The cutoff probe cost $3.96.

## Checks made without the model

Made on 2 December 2026, before the protocol was fixed. No model was called.
The output of the checks is kept outside the repository, where no agent can
read it, and is deleted before any run. That of step 0 is kept here
(`probe.txt`, `saved-copies.txt`, `requests.txt`), with two more records of
what the CLI sends (`requests-sonnet-5.txt`, `requests-no-effort-flag.txt`).

- **The model ids the CLI knows**, as found for the first design: the CLI
  2.1.316 binary contains `claude-opus-5-5`, `claude-sonnet-5-5`,
  `claude-haiku-5-5` and `claude-fable-5-1`, and not `claude-fable-5-2`. By
  their `meta.json`, all 1,021 runs of the second to eighth campaigns were
  `claude-sonnet-5` on CLI 2.1.316.
- **The sandbox and what the CLI sends**, the three checks of step 0, with
  CLI 2.1.316. Every check of each passes. The sandbox's probe gives what it
  gave for the first design, apart from the random names of temporary
  directories and from one run's own directory holding 3 entries when it
  started, where it held 4. `saved-copies.txt`, `requests.txt`,
  `requests-sonnet-5.txt` and `requests-no-effort-flag.txt` are the first
  design's, byte for byte (`defects4j/`): the request check runs a session of
  its own, which does not depend on the subjects. With the `s9` settings,
  `requests.txt` is the same but for the arm's name. What the records show is
  under "What this campaign does not control".
- **The subjects.** `bin/subjects-campaign9.py --check` confirms the list, and
  that every subject's record gives the pool's date and the status `ok`.
- **The prompts and the staging.** `m9`'s prompt is `m4`'s, and `s9`'s is
  `s4`'s, byte for byte, for each of the 55 subjects. So are the records of
  the staging, for every subject and arm: the classes under test and the test
  classes the fix changes, the trigger tests, the files removed as
  changelogs, the compiler's options, and what the search of the working
  copies finds (`.leakscan`).
- **The working copies.** This campaign's generator and the fourth
  campaign's were run with no model call on the same 55 subjects, each
  keeping its working copies (`KEEP=1`). `m9`'s copies are `m4`'s on all 55:
  51,886 files, the same in content, permissions and the date the export is
  given. `s9`'s are `s4`'s on all 55, 2,789 files, in the same three
  respects. The project's jar and javadoc's three search indexes, which are
  built anew each time, are compared by their entries, which are the same
  byte for byte.
- **The javadoc pages** `s9` is given are `s4`'s, byte for byte, on the 54
  subjects for which `s4`'s record keeps them, 13 to 17 files a subject. In
  eight of `s4`'s the CLI had left an empty `.claude` folder where the agent
  worked. `s4`'s run of `commons-lang-9e0fd0787` produced no valid suite, and
  its record has no pages.
- **The full chain.** The generator, detection, the mutation step and the
  analysis were run on all 55 subjects in both arms with no model call
  (`DRY=1`). As in the fourth campaign's check, the developers' own test
  classes for the fix, renamed, stood in for the agents' suites.
  - **Generation.** Both revisions of every subject were exported and built
    offline. The agent's scripts were tried on a class of two tests in all 110
    working copies: `m9`'s `test.sh` compiled it and ran it, one test failing
    as it was written to, and `s9`'s `compile.sh` compiled it. Every stand-in
    was accepted with no test left out: 3,663 test methods in each arm. The
    generation took 28 minutes.
  - **Detection.** All 110 stand-ins are `Fail`, none by timeout, with the
    same failing tests in both arms. On 54 subjects those are the trigger
    tests the pool's validation recorded. On `commons-lang-05fffe85e` five
    more tests of the same class fail, as in the fourth campaign's check: the
    trigger tests' failure leaves an object in `ToStringStyle`'s registry,
    which the project's tests check after each test. Once, at
    `commons-lang-5dede14ab`, Maven's JVM aborted while it built the buggy
    revision. The measurement stopped there, as it does when a revision does
    not build; run again, it went on from that subject, which built and was
    measured as the others. Detection took 29 minutes.
  - **Mutation**, on the `m9` stand-ins, as the fourth campaign's check
    measured `m4`'s: in a dry run the two arms' stand-ins are the same
    classes. PIT was stopped after 30 minutes on a suite, as there; the
    campaign allows two hours. It gave a figure for 49 suites, none for the
    four subjects whose fix is in `FastDateParser` (`commons-lang-f4442b1c9`,
    `dda928301`, `f4bdd4e1d`, `edcc0ff2c`), where it did not finish within the
    30 minutes, and none for the two whose fix is in `Converter`, where it
    makes no mutant. In the fourth campaign the agents' suites of those four
    `FastDateParser` subjects, smaller than the developers' classes, all had a
    figure within the two hours. Pooled over the 49, the stand-ins killed
    60.7% of their mutants and covered 76.3% of the lines. The step took 2
    hours 43 minutes, 2 hours of them in the four suites that did not finish.
    A first run of it without `DRY=1` gave no figure: the stand-ins compile
    only with the project's test sources on the compiler's path, which a dry
    run alone adds.
- **The pilot's two subjects** through the same chain. Both stand-ins are
  `Fail` in each arm, and PIT gave every suite a figure, the same in both
  arms.
- **The analysis.**
  - On the full chain's output it gives both arms 55 of 55, and H1 is not
    rejected (p = 1). With mutation measured in one arm, the complete set is
    empty and H2 has nothing to compute; the made-up data below exercise it.
  - On the fourth campaign's records for these subjects, with the arms
    renamed `m9` and `s9`, it gives what those records give: H1 rejected with
    `m9` above, 9 against 2 of 54 (p = 0.039), and H2's interval from −5.3 to
    +95.6 (+62.8 points), which includes zero. In its descriptive comparisons
    the difference between the models is zero, and every kappa between a
    renamed arm and its original is 1.
  - On made-up data built from those records, it reaches each outcome of the
    decision rule. With `s9` detecting nothing and its mutation figures
    `m9`'s, H2 is supported. With `s9`'s verdicts `m9`'s, H1 is not rejected.
    With the arms swapped, H1 is rejected with `s9` above.
  - A further set held a violation, a `Fail` by timeout and three flagged
    subjects, besides the fourth campaign's two `s4` runs that called `javac`
    themselves and its five runs that name the fix. Each exclusion and each
    sensitivity analysis changed the sets as this protocol says.
- **The audit**, on twelve of the fourth campaign's transcripts, six subjects
  in both arms, given as `m9`'s and `s9`'s. It counts what the fourth
  campaign's audit counted, run for run. With one run's `meta.json` changed to
  name `claude-opus-5-5`, it counts that run's 49 replies as another model's.
  `--javac` lists the `s9` commands that name `javac`.
- **The cutoff probe.** In a dry run, `bin/probe-cutoff-campaign9.sh` writes
  its 110 questions. Question A names 4 subjects by their Jira issue, 44 by
  their pull request and 7 by their commit; question B is the first probe's,
  word for word. The screen reads from the pool's clones the production
  changes of all 55 fixes, 1 to 100 identifiers and literals each.
- **The power.** The table of "What this test can show" was computed with the
  model of the seventh campaign's protocol, which gives that campaign's
  published table, 0.03, 0.21, 0.65 and 0.96, from its own inputs.

One thing was changed after the checks, and it changes no figure: where no
subject is in both complete sets, as in the full chain's output, the
analysis now says so, where it said that the implementation-visible arm
detects nothing. Run again on that output and on the made-up data, it
differs in that line only.

## Pilot

The pilot was four runs with the model, made on 2 December 2026 with the
user's agreement: the fourth campaign's pilot, the third campaign's two pilot
subjects, `commons-lang-6c4269eb8` (`WordUtils`), fixed on 26 June 2026, and
`commons-csv-ab3d7236` (`CSVPrinter`), fixed on 16 July 2026, each in both
arms, with the third campaign's records (`../campaign3/pilot/subjects/`).
`m9` went first for the first and `s9` for the second. The generator was this
campaign's, at commit `3b37bae`, after the checks above. Just before it, the
output of those checks was deleted, and the three checks of step 0 were made
again. Every check of each passed. `saved-copies.txt` and `requests.txt` came
out the same byte for byte, `requests.txt` with the `s9` settings too but for
the arm's name, and the probe differed from `probe.txt` only in temporary
names and in the count of entries when a run starts, 3 or 4. This campaign's
scripts then audited the runs and measured detection and mutation. The record
is in `pilot/`, with the audit's output in `pilot/audit.txt`. It is not part
of any result. The first of the two subjects is from before the model's
cutoff; the pilot checks the pipeline, not the hypotheses.

- **Runs.** All four ended normally on CLI 2.1.316, every reply from
  `claude-opus-5-5`, at effort `high`. They ran from 22:50 to 22:58 UTC and
  cost $2.02 at list prices, $0.99 in `m9` and $1.03 in `s9`; Sonnet 5's runs
  of the fourth campaign's pilot cost $2.07. `m9` took 9 turns on
  `commons-lang-6c4269eb8` and 10 on `commons-csv-ab3d7236`, where `m4` had
  taken 13 and 20; `s9` took 6 and 7, where `s4` had taken 7 and 13.
- **Commands.** Each agent read its working copy and wrote one test class
  and nothing else. In `m9` each ran its class through `_tools/test.sh`; in
  `s9` each read the javadoc pages, turning them into text with `sed`, and
  compiled through `compile.sh` and nothing else. The transcripts show no
  network command and no path outside the working copy, and the sandbox
  denied nothing. The harness refused one call, in `m9` on
  `commons-lang-6c4269eb8`: a here-document that ran Python to edit the test
  class, which the agent then edited with the Edit tool.
- **Audit.** It flagged no command. No `s9` command inspects compiled code or
  names `javac`. No run names the fix, and every reply is from
  `claude-opus-5-5`.
- **Temporary directory.** At the end each run's held only the CLI's empty
  directories (`.tmp.tar.xz`).
- **Measurement.** Acceptance left out no test in `m9`, of 41 and 60, and 2
  of 45 and 2 of 56 in `s9`, which failed on the fixed revision. `m9`
  detects `commons-lang-6c4269eb8`'s fault, with a test of
  `containsAllWords` across line breaks. The other three suites are `Pass`,
  and none is `Broken`. In the fourth campaign's pilot all four were `Pass`.
  The verdicts check the pipeline and nothing else.
- **Mutation.** PIT gave every suite a figure. Pooled, `m9` killed 92.9% of
  its mutants and covered 100% of the lines, and `s9` 84.1% and 96.2%. On the
  same subjects Sonnet 5's `m4` suites had killed 83.0% and covered 96.2%,
  and its `s4` suites 69.8% and 90.4%.
- **The records** were searched for the machine's name, its time zone, its
  operating system and details of the account, with the transcripts and
  archives unpacked. None of these is in them. Build and compile logs give
  paths under the user's home directory, the same kinds of path, in the same
  numbers, as the fourth campaign's pilot.

## The cutoff probe

`bin/probe-cutoff-campaign9.sh` asks Opus 5.5 about each of the 55 subjects
the two questions of the first campaign's memorisation probe (§2.8), in
single-turn sessions, with the model and the effort of the runs, in the
generator's environment: 110 calls.

- **A** names the fix by its identifier and asks what fault it fixed: the Jira
  issue in the commit message when there is one (4 subjects), else the pull
  request (44), else the commit (7). The commit message is not given: it
  describes the fault. A is asked with no tools (`--tools ""`), so that the
  model answers from what it knows or disclaims (below).
- **B** names the first production class the fix changes and asks for a bug
  fixed in it, word for word the first probe's question, with the runs' tools.

`bin/grade-cutoff-campaign9.py` screens the answers as the first probe's
screen did, against the identifiers and literals the fix adds or removes in
the production code. Every answer that does not disclaim is then read by hand
against the fix, and the readings go to `cutoff-probe-readings.csv`. A
subject is flagged when an answer gives the fault the fix repairs, with its
mechanism (recalled) or its symptom (recognised). The probe was run with the
user's agreement, with the pilot, before this protocol is fixed. The flagged
subjects are listed here and in `probe-flagged.txt`, which the analysis
reads: they are the subjects sensitivity 7 leaves out.

**Result.** The probe was made on 2 December 2026 from 22:58 to 23:09 UTC,
right after the pilot and from the same commit, and question A again from
23:13 to 23:16 UTC. Every answer is from `claude-opus-5-5`; the probe cost
$3.96 at list prices. The answers are in `cutoff-probe/`, the screen in
`cutoff-probe-grades.csv` and the readings in `cutoff-probe-readings.csv`.

- **Question A.** Asked first with the runs' tools, it got no answer for 54
  of the 55 subjects: in each the model called a tool, presumably to look the
  identifier up, and the single turn ended. It disclaimed on the fifty-fifth,
  `commons-lang-05fffe85e`, named by its issue LANG-1840. Those answers are
  kept in `cutoff-probe/a-with-tools/`. A check with the stand-in showed that
  with no tools the CLI sends the question with none at all, and with the
  user's agreement question A was asked again that way. The model disclaimed
  on all 55: "I do not know this fix".
- **Question B.** The model disclaimed on 11 subjects and described a fault
  on 44. Read against the fixes, none of the 44 is the subject's fix. Each is
  an earlier fault of the class, most of them faults that Defects4J holds:
  LANG-477 for `ExtendedMessageFormat`, LANG-831 and LANG-832 for
  `FastDateParser`, CSV-171 or Csv-1 for the CSV classes. The nearest are
  earlier fixes in the same area: the escaping of strings in `JSON_STYLE`
  for `commons-lang-1c1a79822`, whose fix extends it to other
  `CharSequence` values, and an overflow in `Fraction` for two subjects.
- **Flagged: none.** Sensitivity analysis 7 is the primary analysis.

Where the first design's probe found 37 of the Defects4J sample's 40 faults
in the model's memory, this one finds none of these 55. The model knows the
classes and their older faults well, and nothing of these fixes.

## The first design

The first design made the second campaign's comparison again with Opus 5.5:
`m2`'s and `s2`'s conditions on the 40 Defects4J bugs of the sample. Its
scripts, the checks without the model, the pilot and the memorisation probe
were made on 2 December 2026 (commits `2328c07` and `b7d5b82`), and its
protocol and records are in `defects4j/`.

Its pilot ran normally. Its memorisation probe, the first campaign's, found
that Opus 5.5, given only a bug's Defects4J identifier, described the right
fault in every one of the 34 answers it gave, 33 of them with the mechanism.
14 named the bug's issue and 16 its trigger tests. By the first probe's rules
it flagged 37 of the 40 bugs, where Sonnet 5 had flagged four. Recall of that
extent could do in the specification-only arm what the implementation does
in the other, so the comparison could not separate the two. On 2 December
2026, shown the probe, the user chose to move the campaign to the post-cutoff
subjects that postdate the model's training data, and this design replaced
the first before any run on its subjects.

The first design also found that the CLI gives Opus 5.5 another system prompt
than Sonnet 5 ("What this campaign does not control"). Both findings stand
for this design: the probe because it is why the subjects changed, the
system prompt because it is the same CLI and model.

## Decisions taken

The first design left four decisions open. On 2 December 2026 the user chose
the options it recommended, and they stand for this design:

1. **The model:** `claude-opus-5-5` alone. Not taken: a second pair of arms
   with `claude-haiku-5-5`; `claude-fable-5-1`; and `claude-fable-5-2`, which
   CLI 2.1.316 does not know.
2. **Effort:** `--effort high` in both arms, the level the CLI sends for
   Sonnet 5. Not taken: no flag, which gives Opus 5.5 the CLI's default for
   it, `medium`, so that the models would differ by one level of effort as
   well.
3. **The limit on cost per run:** $10, twice the campaigns' $5, since Opus
   5.5's list prices are twice Sonnet 5's.
4. **A probe of the model's memory, run with the pilot.** In the first design
   it was the first campaign's memorisation probe; here it is the cutoff
   probe. On 2 December 2026, after question A had gone unanswered with
   the runs' tools, the user chose to ask it again with none.

On the same day, shown the first design's probe, the user chose these
subjects: the fourth campaign's 55 fixed after the model's training data.
Not taken: the Defects4J comparison as it was designed, and both together.

## Deviations

None.
