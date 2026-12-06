# Related work: the fuller readings

§6 of [PREPRINT.md](../PREPRINT.md) gives each paper in a paragraph or two.
This file holds the fuller readings it summarises: what each paper did, the
figures it reports, and how they bear on this study. Section numbers refer to
PREPRINT.md, and the table is the one in its §6.

All figures below were checked against the bodies of the papers themselves,
not against abstracts or search results.

## The regression evaluation setting was already named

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

## Documentation in place of the method's code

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

## Error propagation in code-then-test workflows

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

## Tests written before the fix exists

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

## Nine conditions side by side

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

## Coverage and mutants as proxies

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
