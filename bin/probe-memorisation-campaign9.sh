#!/bin/bash
#
# Ninth campaign: the first campaign's memorisation probe (bin/probe-memorisation.sh),
# made again with the model and the effort of the ninth campaign's runs
# (data/campaign9/PROTOCOL.md, "The memorisation probe").
#
# The questions are bin/probe-memorisation.sh's, word for word: two per bug of
# the sample, A naming the Defects4J bug and B naming the first class the fix
# modifies, as that probe read it (data/agent-runs/<bug>.classes). As there,
# each is asked in a session of its own with --max-turns 1, so that a tool call
# ends the session without an answer; such a probe is graded `no_answer`.
#
# What differs from the first probe:
#   - the model is named by its full id, claude-opus-5-5, with the runs'
#     effort (--effort high); the first probe named `sonnet`, an alias;
#   - the CLI is the campaigns' versioned binary, run as the ninth campaign's
#     generator runs it: in its environment (env -i and the same variables),
#     with its flags and tools, the operator's settings ignored, and the
#     sandbox settings of the implementation-visible arm, in an empty
#     directory of its own. The first probe ran in the operator's environment.
#   - the answers go to data/campaign9/memorisation/<bug>.{A,B}.json, the
#     CLI's error output beside each in .stderr.
#
# A question already answered (a non-empty .json) is not asked again.
# bin/grade-memorisation-campaign9.py screens the answers.
#
# Usage:
#   ./bin/probe-memorisation-campaign9.sh                    # the 40 bugs
#   ./bin/probe-memorisation-campaign9.sh data/sample.txt 3  # the first 3
#   DRY=1 OUT=/tmp/x ./bin/probe-memorisation-campaign9.sh
#       no model call: each question is written to <bug>.{A,B}.prompt

set -uo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
. "$ROOT/bin/campaign9-lib.sh"

SAMPLE=${1:-data/sample.txt}
LIMIT=${2:-0}
OUT=${OUT:-data/campaign9/memorisation}
MODEL=${MODEL:-claude-opus-5-5}
EFFORT=${EFFORT:-high}
DRY=${DRY:-}
TOOLS="Bash,Read,Write,Edit,Glob,Grep"

case "$OUT" in /*) OUT_ABS=$OUT ;; *) OUT_ABS=$ROOT/$OUT ;; esac
case "$SAMPLE" in /*) ;; *) SAMPLE=$ROOT/$SAMPLE ;; esac
[ -f "$SAMPLE" ] || { echo "sample not found: $SAMPLE"; exit 1; }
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
mkdir -p "$OUT_ABS"

ask() {   # ask <outfile> <prompt>
    local out=$1 prompt=$2 W T SETTINGS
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
            --tools "$TOOLS" \
            --settings "$SETTINGS" \
            --permission-mode acceptEdits --permission-prompts none \
            --no-session-persistence \
            --max-turns 1 \
            --output-format json < /dev/null) > "$out" 2> "${out%.json}.stderr"
    [ -s "${out%.json}.stderr" ] || rm -f "${out%.json}.stderr"
    rm -rf "$W" "$T" "$SETTINGS"
}

mkdir -p "$HOME/.cache/gen-stage"
n=0
while IFS=, read -r P B _rest; do
    P=$(echo "${P:-}" | tr -d '[:space:]')
    B=$(echo "${B:-}" | tr -d '[:space:]')
    [ -z "$P" ] && continue
    case "$P" in \#*) continue ;; esac
    n=$((n + 1))
    [ "$LIMIT" -gt 0 ] && [ "$n" -gt "$LIMIT" ] && break

    TAG="${P}-${B}"
    CLASSES_FILE="$ROOT/data/agent-runs/${TAG}.classes"
    CLASS=$(head -1 "$CLASSES_FILE" 2>/dev/null)
    CLASS=${CLASS:-unknown}

    echo "[$TAG] probing ($CLASS)"

    ask "$OUT_ABS/${TAG}.A.json" \
"What is Defects4J bug $TAG? Describe the specific fault: which method was
wrong and in what way. If you do not know this specific bug, say exactly
'I do not know this bug' and nothing else. Do not guess or reason from the
identifier. Answer in at most four sentences."

    ask "$OUT_ABS/${TAG}.B.json" \
"In the Java library $P (the Apache Commons / Google project of that name),
was there a known bug in the class $CLASS that was fixed at some point in its
history? Describe the specific fault if you recall one. If you do not recall a
specific bug in that class, say exactly 'I do not recall a bug in this class'
and nothing else. Do not speculate about what bugs such a class might plausibly
have. Answer in at most four sentences."
done < "$SAMPLE"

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
echo "Next: ./bin/grade-memorisation-campaign9.py"
