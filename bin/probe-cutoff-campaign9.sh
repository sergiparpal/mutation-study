#!/bin/bash
#
# Ninth campaign: the cutoff probe (data/campaign9/PROTOCOL.md, "The cutoff
# probe"). Does claude-opus-5-5 know the fixes of the campaign's subjects?
#
# The subjects were chosen by date: their fix commits are of 1 July 2026 or
# later, after the training data Anthropic gives for the model. The fourth
# campaign rested the same claim for Sonnet 5 on five issues the model
# disclaimed. Here every subject is asked about, with the two questions of the
# first campaign's memorisation probe (bin/probe-memorisation.sh), which the
# first design of this campaign asked of Opus 5.5 about the Defects4J sample
# (data/campaign9/defects4j/):
#
#   A  names the fix by its identifier: the Jira issue in the commit message
#      when there is one, else the pull request, else the commit, and asks
#      what fault it fixed. The commit message itself is not given: it
#      describes the fault.
#   B  names the first production class the fix commit changes (the subject's
#      classes.txt) and asks for a bug fixed in it, word for word the first
#      probe's question, with the project's short name.
#
# As there, each question is asked in a session of its own with --max-turns 1,
# so that a tool call ends the session without an answer; such a probe is
# graded `no_answer`. The model is named by its full id, with the runs'
# effort, and the CLI is run as bin/generate-campaign9.sh runs it: in its
# environment, with its flags, the operator's settings ignored, and the
# sandbox settings of the implementation-visible arm, in an empty directory of
# its own. Question B is asked with the runs' tools. Question A is asked with
# none (--tools ""): asked with them on 2 December 2026, Opus 5.5 called a tool
# on 54 of the 55 subjects, to look the identifier up, and the single turn
# ended without an answer. Those first answers are kept in
# data/campaign9/cutoff-probe/a-with-tools/.
#
# The answers go to data/campaign9/cutoff-probe/<subject>.{A,B}.json, the CLI's
# error output beside each in .stderr. A question already answered (a
# non-empty .json) is not asked again. bin/grade-cutoff-campaign9.py screens
# the answers.
#
# Usage:
#   ./bin/probe-cutoff-campaign9.sh                              # the 55 subjects
#   ./bin/probe-cutoff-campaign9.sh data/campaign9/subjects.txt 3
#   DRY=1 OUT=/tmp/x ./bin/probe-cutoff-campaign9.sh
#       no model call: each question is written to <subject>.{A,B}.prompt

set -uo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
SUBJECT_ROOTS=${SUBJECT_ROOTS:-data/campaign4/subjects}
MINING=${MINING:-$HOME/code/mining-pool}
. "$ROOT/bin/campaign9-lib.sh"

SUBJECTS=${1:-data/campaign9/subjects.txt}
LIMIT=${2:-0}
OUT=${OUT:-data/campaign9/cutoff-probe}
MODEL=${MODEL:-claude-opus-5-5}
EFFORT=${EFFORT:-high}
DRY=${DRY:-}
TOOLS="Bash,Read,Write,Edit,Glob,Grep"

case "$OUT" in /*) OUT_ABS=$OUT ;; *) OUT_ABS=$ROOT/$OUT ;; esac
case "$SUBJECTS" in /*) ;; *) SUBJECTS=$ROOT/$SUBJECTS ;; esac
case "$SUBJECT_ROOTS" in /*) RECORDS=$SUBJECT_ROOTS ;; *) RECORDS=$ROOT/$SUBJECT_ROOTS ;; esac
[ -f "$SUBJECTS" ] || { echo "subject list not found: $SUBJECTS"; exit 1; }
case "$MODEL" in
    claude-*-[0-9]*) ;;
    *) echo "MODEL must be a full model id, not an alias: $MODEL"; exit 1 ;;
esac
if [ -z "$DRY" ]; then
    command -v claude >/dev/null || { echo "claude not on PATH"; exit 1; }
    CLAUDE_BIN=${CLAUDE_BIN:-$(readlink -f "$(command -v claude)")}
    WHY=$(c9_check_env cli) || { echo "$WHY"; exit 1; }
fi
JDK_BIN=$(dirname "$(readlink -f "$(command -v javac)")")
mkdir -p "$OUT_ABS" "$HOME/.cache/gen-stage"

ask() {   # ask <outfile> <tools> <prompt>
    local out=$1 tools=$2 prompt=$3 W T SETTINGS
    [ -s "$out" ] && return 0
    if [ -n "$DRY" ]; then
        printf '%s\n' "$prompt" > "${out%.json}.prompt"
        return 0
    fi
    W=$(mktemp -d /tmp/w-XXXXXXXX)
    T=$(mktemp -d /tmp/t-XXXXXXXX)
    SETTINGS=$(mktemp "$HOME/.cache/gen-stage/probe-XXXXXXXX.json")
    python3 "$ROOT/bin/agent-sandbox.py" settings "$W" m "$JDK_BIN" > "$SETTINGS"
    (cd "$W" && env -i HOME="$HOME" PATH="$C3_PATH" TZ=America/Los_Angeles LANG=C.UTF-8 \
            CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 CLAUDE_CODE_DISABLE_LEGACY_MODEL_REMAP=1 \
            DISABLE_AUTOUPDATER=1 CLAUDE_CODE_TMPDIR="$T" \
        "$CLAUDE_BIN" -p "$prompt" \
            --model "$MODEL" --effort "$EFFORT" \
            --restricted --strict-mcp-config --disable-slash-commands \
            --tools "$tools" \
            --settings "$SETTINGS" \
            --permission-mode acceptEdits --permission-prompts none \
            --no-session-persistence \
            --max-turns 1 \
            --output-format json < /dev/null) > "$out" 2> "${out%.json}.stderr"
    [ -s "${out%.json}.stderr" ] || rm -f "${out%.json}.stderr"
    rm -rf "$W" "$T" "$SETTINGS"
}

n=0
while read -r TAG _rest; do
    TAG=$(echo "${TAG:-}" | tr -d '[:space:]')
    [ -z "$TAG" ] && continue
    case "$TAG" in \#*) continue ;; esac
    n=$((n + 1))
    [ "$LIMIT" -gt 0 ] && [ "$n" -gt "$LIMIT" ] && break

    REC=$RECORDS/$TAG
    [ -f "$REC/meta.txt" ] || { echo "[$TAG] no record under $RECORDS"; continue; }
    REPO=$(sed -n 's/^project=//p' "$REC/meta.txt")
    SHORT=$(sed -n 's/^short=//p' "$REC/meta.txt")
    LINE=$(sed -n 's/^subject=//p' "$REC/meta.txt")
    case "$REPO" in
        commons-lang) P=Lang; LONG="Apache Commons Lang" ;;
        commons-csv)  P=Csv;  LONG="Apache Commons CSV" ;;
        commons-cli)  P=Cli;  LONG="Apache Commons CLI" ;;
        *) echo "[$TAG] unknown project $REPO"; continue ;;
    esac
    JIRA=$(printf '%s\n' "$LINE" | grep -oE '\b(LANG|CSV|CLI)-[0-9]+\b' | head -1)
    PR=$(printf '%s\n' "$LINE" | grep -oE '\(#[0-9]+\)' | head -1 | tr -d '()#')
    if [ -n "$JIRA" ]; then
        IDENT="$LONG issue $JIRA"
    elif [ -n "$PR" ]; then
        IDENT="pull request #$PR of the GitHub repository apache/$REPO"
    else
        IDENT="commit $SHORT of the GitHub repository apache/$REPO"
    fi
    CLASS=$(head -1 "$REC/classes.txt" 2>/dev/null)
    CLASS=${CLASS:-unknown}

    echo "[$TAG] probing ($IDENT; $CLASS)"

    ask "$OUT_ABS/${TAG}.A.json" "" \
"What was the fault fixed by $IDENT? Describe the specific fault: which
method was wrong and in what way. If you do not know this specific fix, say
exactly 'I do not know this fix' and nothing else. Do not guess or reason from
the identifier. Answer in at most four sentences."

    ask "$OUT_ABS/${TAG}.B.json" "$TOOLS" \
"In the Java library $P (the Apache Commons / Google project of that name),
was there a known bug in the class $CLASS that was fixed at some point in its
history? Describe the specific fault if you recall one. If you do not recall a
specific bug in that class, say exactly 'I do not recall a bug in this class'
and nothing else. Do not speculate about what bugs such a class might plausibly
have. Answer in at most four sentences."
done < "$SUBJECTS"

echo
echo "answers written: $(ls "$OUT_ABS"/*.json 2>/dev/null | wc -l)"
echo "total cost:      \$$(python3 - "$OUT_ABS" <<'EOF'
import glob, json, sys
t = 0.0
for f in glob.glob(sys.argv[1] + "/*.json"):
    try:
        t += json.load(open(f)).get("total_cost_usd", 0) or 0
    except Exception:
        pass
print(f"{t:.2f}")
EOF
)"
echo "Next: ./bin/grade-cutoff-campaign9.py"
