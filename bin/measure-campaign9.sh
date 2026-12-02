#!/bin/bash
#
# Ninth campaign, measurement: does each archived suite tell the two versions
# of its bug apart? The seventh campaign's bin/measure-campaign7.sh, with the
# arms, the paths and the subjects' list changed, and m7's path taken by both
# arms (data/campaign9/PROTOCOL.md).
#
# Both arms were accepted on the fixed version:
#
#   m9, s9   own: the fixed version (<id>f)     other: the buggy version (<id>b)
#
# For every bug of the list and every arm with a suite in <OUT>/suites:
#
#   - both versions are staged as the generator stages them
#     (bin/campaign7-lib.sh, through bin/campaign9-lib.sh): checked out by
#     Defects4J, without the history and without the developer test files that
#     hold the trigger tests, and compiled by Defects4J
#   - the suite, as the agent wrote it, is compiled on its own against each
#     version, at the project's -source level, on the class path the m9
#     agent's test.sh uses
#   - it is run on the fixed version with the tests of its excluded.txt left
#     out, the ones that failed there at acceptance. It has to pass again.
#   - it is run on the buggy version with the same tests left out
#   - the tests of excluded.txt, and only those, are run one class at a time on
#     the buggy version, a secondary outcome: those that pass there expected
#     the faulty behaviour
#
# The runner is bin/AgentTestRunner4.java, the same that accepted the suite.
#
# VERDICTS  (<OUT>/results/verdicts.csv, one row per bug and arm)
#
#   verdict      the suite as accepted, run on the buggy version:
#     Fail       a test that passes on the fixed version fails on the buggy
#                one: the fault is detected
#     Pass       every test that passes on the fixed version passes on the
#                buggy one
#     Broken     no verdict. The suite does not compile against the buggy
#                version, or, run again, does not pass on the fixed one.
#   detection    the primary outcome: the verdict, in both arms
#
# The seventh campaign's rules for m7. A test that is aborted because an
# assumption does not hold, or ignored, has not failed, and has not passed. A
# class whose set-up fails on the buggy version and not on the fixed one counts
# as a failing test. A suite that finishes on the fixed version and does not
# finish on the buggy one within RUN_TIMEOUT seconds is `Fail`, with the note
# `timeout`; the analysis is repeated with such verdicts read as `Pass`. A
# suite that ends the runner without its report on the buggy version is
# `Fail` with no failing test named, as in the fourth and seventh campaigns.
#
# THE LEFT-OUT TESTS
#   As in the seventh campaign's m7. Each class of the suite that holds a
#   left-out test is run on its own on the buggy version, with every other
#   method of the suite's first run at acceptance (runs-<arm>/<bug>.first.tsv)
#   left out, so that only its left-out tests run. A class left out as a whole
#   runs whole. Each class has RUN_TIMEOUT seconds; one that does not finish is
#   recorded with the line `NOT_FINISHED<tab>class<tab><class>` in the report,
#   and one that ends the runner without its report with
#   `NO_REPORT<tab>class<tab><class>`.
#
# Columns of verdicts.csv: the seventh campaign's twenty. The last five, which
# only f7 had, are empty.
#
# Per suite, in <OUT>/results/:
#   <bug>.<arm>.own.log .own.tsv           the run on the fixed version
#   <bug>.<arm>.other.log .other.tsv       the run on the buggy version
#   <bug>.<arm>.leftout.log .leftout.tsv   the left-out tests, on the buggy
#   <bug>.<arm>.compile.log                javac, both versions
#   <bug>.<arm>.verdict                    the row of verdicts.csv
# and per bug <bug>.fixed.build.log and <bug>.buggy.build.log, Defects4J's
# compilation of each version (with .build.log2 where stubs were needed).
#
# A suite that has a .verdict is not measured again (FORCE=1 to redo).
#
# Usage:
#   ./bin/measure-campaign9.sh                       # data/campaign9
#   ONLY="Lang-43" ./bin/measure-campaign9.sh
#   DRY=1 OUT=/tmp/dry ./bin/measure-campaign9.sh
#       the suites of a dry run of the generator: the developers' test classes
#       that hold the trigger tests, which are not self-contained, so each
#       version's test sources are on the compiler's source path. Every one of
#       them should come out `Fail`.

set -uo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
. "$ROOT/bin/campaign9-lib.sh"

OUT=${OUT:-data/campaign9}
SUBJECTS=${1:-data/campaign9/subjects.txt}
ONLY=${ONLY:-}
DRY=${DRY:-}
FORCE=${FORCE:-}
ARMS=${ARMS:-"m9 s9"}
STAGE_ROOT=${STAGE_ROOT:-$HOME/.cache/gen-stage}

case "$OUT" in /*) OUT_ABS=$OUT ;; *) OUT_ABS=$ROOT/$OUT ;; esac
case "$SUBJECTS" in /*) ;; *) SUBJECTS=$ROOT/$SUBJECTS ;; esac
SUITES=$OUT_ABS/suites
RES=$OUT_ABS/results

command -v defects4j >/dev/null || { echo "defects4j not found under $D4J_HOME"; exit 1; }
command -v javac >/dev/null || { echo "javac not on PATH (install a JDK)"; exit 1; }
[ -f "$SUBJECTS" ] || { echo "subject list not found: $SUBJECTS"; exit 1; }
[ -d "$SUITES" ] || { echo "no suites under $SUITES"; exit 1; }
WHY=$(c9_check_env) || { echo "$WHY"; exit 1; }
mkdir -p "$RES" "$STAGE_ROOT"


# csv_field <text>: quoted if it needs to be
csv() { python3 -c 'import csv, sys; csv.writer(sys.stdout, lineterminator="").writerow(sys.argv[1:])' "$@"; }

# left_out_runs <version dir> <prefix> <first.tsv> <excluded.txt> <tmp dir>
#
# The left-out tests on one version, one class at a time, from the classes
# compiled into <version dir>/_m-$ARM. Writes <prefix>.log and <prefix>.tsv:
# the runner's reports one after another, NOT_FINISHED for a class that does
# not finish within RUN_TIMEOUT seconds and NO_REPORT for one that ends the
# runner without its report.
left_out_runs() {
    local rev=$1 prefix=$2 first=$3 excl=$4 t=$5 C RC
    : > "$prefix.log"; : > "$prefix.tsv"
    # everything else is left out: the methods of the first run that were kept
    python3 - "$first" "$excl" > "$t/keep-out-$ARM" <<'EOF'
import sys
first, excl = sys.argv[1:3]
excluded = {l.strip() for l in open(excl) if l.strip()}
def left_out(key):
    if key in excluded:
        return True
    # a method of a class left out as a whole, or of a class nested in one; a
    # class's own name may hold a $, so the classes are matched by prefix
    cls = key.split("#")[0]
    return any(cls == e or cls.startswith(e + "$") for e in excluded if "#" not in e)
for line in open(first, errors="replace"):
    cols = line.rstrip("\n").split("\t")
    if len(cols) > 2 and cols[1] == "method" and not left_out(cols[2]):
        print(cols[2])
EOF
    for C in $(python3 - "$excl" $RUN_CLASSES <<'EOF'
import sys
keys = [l.strip() for l in open(sys.argv[1]) if l.strip()]
for c in sys.argv[2:]:
    if any(k == c or k.startswith(c + "#") or k.startswith(c + "$") for k in keys):
        print(c)
EOF
); do
        echo "---- $C ----" >> "$prefix.log"
        rm -f "$t/one.tsv"
        (cd "$rev" && c3_env timeout "$RUN_TIMEOUT" java -cp "_m-$ARM:$RUNNER:$(cat "$rev/.c7/cp-test")" AgentTestRunner4 \
            --report "$t/one.tsv" --exclude "$t/keep-out-$ARM" "$C") >> "$prefix.log" 2>&1 < /dev/null
        RC=$?
        if [ "$RC" -eq 124 ] || [ "$RC" -eq 137 ]; then
            printf 'NOT_FINISHED\tclass\t%s\t0\t0\tdid not finish within %s seconds\n' "$C" "$RUN_TIMEOUT" >> "$prefix.tsv"
        elif [ -f "$t/one.tsv" ]; then
            cat "$t/one.tsv" >> "$prefix.tsv"
        else
            printf 'NO_REPORT\tclass\t%s\t0\t0\tthe runner ended without its report (exit %s)\n' "$C" "$RC" >> "$prefix.tsv"
        fi
    done
}

# left_out_counts <other report> <excluded.txt> <first.tsv>
#
# Prints, separated by the character 0x1f: the left-out methods that ran on
# the buggy version, and those that passed there.
left_out_counts() {
    python3 - "$@" <<'EOF'
import sys
other_path, excl_path, first_path = sys.argv[1:4]
excluded = {l.strip() for l in open(excl_path) if l.strip()}

def within(key, outer):
    """A key's class is outer or nested in it. A class's own name may hold a $
    (Gson's $Gson$Types), so the classes are not read by cutting at each $."""
    cls = key.split("#")[0]
    return cls == outer or cls.startswith(outer + "$")

def left_out(key):
    return key in excluded or any(within(key, e) for e in excluded if "#" not in e)

methods = {}
try:
    rows = [l.rstrip("\n").split("\t") for l in open(other_path, errors="replace")]
except OSError:
    rows = []
for cols in rows:
    if len(cols) >= 3 and cols[1] == "method" and left_out(cols[2]):
        methods[cols[2]] = cols[0]
known = set(methods)
for line in open(first_path, errors="replace"):
    cols = line.rstrip("\n").split("\t")
    if len(cols) > 2 and cols[1] == "method" and left_out(cols[2]):
        known.add(cols[2])
ran = sum(1 for k in known if k in methods)
passed = sum(1 for k in known if methods.get(k) == "SUCCESSFUL")
print("\x1f".join(str(x) for x in (ran, passed)))
EOF
}

while read -r TAG _rest; do
    TAG=$(echo "${TAG:-}" | tr -d '[:space:]')
    [ -z "$TAG" ] && continue
    case "$TAG" in \#*) continue ;; esac
    if [ -n "$ONLY" ]; then
        case " $ONLY " in *" $TAG "*) ;; *) continue ;; esac
    fi

    TODO=""
    for ARM in $ARMS; do
        [ -f "$SUITES/${TAG}-${ARM}.tar.bz2" ] || continue
        if [ -f "$RES/$TAG.$ARM.verdict" ] && [ -z "$FORCE" ]; then continue; fi
        TODO="$TODO $ARM"
    done
    [ -z "$TODO" ] && continue

    PRJ=${TAG%-*}; BID=${TAG##*-}

    T=$(mktemp -d "$STAGE_ROOT/measure-XXXXXXXX")
    F="$T/fixed"; B="$T/buggy"; RUNNER="$T/runner"
    echo "[$TAG] staging both versions"
    if ! stage_bug "$PRJ" "$BID" f "$F" "$RES/$TAG.fixed.build.log"; then
        echo "[$TAG] the fixed version could not be staged: $STAGE_FAIL"; rm -rf "$T"; exit 1
    fi
    if ! stage_bug "$PRJ" "$BID" b "$B" "$RES/$TAG.buggy.build.log"; then
        echo "[$TAG] the buggy version could not be staged: $STAGE_FAIL"; rm -rf "$T"; exit 1
    fi
    if ! build_runner4 "$F" "$RUNNER" > "$T/runner.log" 2>&1; then
        echo "[$TAG] the runner does not compile"; cat "$T/runner.log"; rm -rf "$T"; exit 1
    fi

    for ARM in $TODO; do
        OWN=$F; OTHER=$B; OWN_KIND=fixed; OTHER_KIND=buggy
        P="$RES/$TAG.$ARM"
        rm -f "$P.own.log" "$P.own.tsv" "$P.other.log" "$P.other.tsv" "$P.leftout.log" "$P.leftout.tsv" \
              "$P.compile.log" "$P.verdict"
        SUITE="$T/suite-$ARM"
        mkdir -p "$SUITE"
        tar -xjf "$SUITES/${TAG}-${ARM}.tar.bz2" -C "$SUITE"
        [ -f "$SUITE/excluded.txt" ] || : > "$SUITE/excluded.txt"
        WRITTEN=$(cd "$SUITE" && find . -name '*AgentTest.java' | sort)
        RUN_CLASSES=$(echo "$WRITTEN" | sed 's|^\./||; s|\.java$||; s|/|.|g' | tr '\n' ' ')
        SRCS=""
        for f in $WRITTEN; do SRCS="$SRCS $SUITE/${f#./}"; done

        VERDICT=""; NOTE=""; FAILING=""; SEC_O=0; SEC_X=0; OWN_COMPILED=no; OTHER_COMPILED=no
        LO_RUN=""; LO_PASS=""

        # ---- the fixed version ----
        mkdir -p "$OWN/_m-$ARM"
        SP=""
        [ -n "$DRY" ] && SP="-sourcepath $(cat "$OWN/.c7/src-tests")"
        if ! (cd "$OWN" && c3_env javac -nowarn $(javac_level "$OWN") -Xlint:-options -encoding UTF-8 $SP \
                -cp "$(cat "$OWN/.c7/cp-test")" -d "_m-$ARM" $SRCS) > "$P.compile.log" 2>&1; then
            VERDICT=Broken; NOTE="does not compile against its own version"
        else
            OWN_COMPILED=yes
        fi
        if [ -z "$VERDICT" ]; then
            SECONDS=0
            (cd "$OWN" && c3_env timeout "$RUN_TIMEOUT" java -cp "_m-$ARM:$RUNNER:$(cat "$OWN/.c7/cp-test")" AgentTestRunner4 \
                --report "$P.own.tsv" --exclude "$SUITE/excluded.txt" $RUN_CLASSES) > "$P.own.log" 2>&1 < /dev/null
            RC=$?; SEC_O=$SECONDS
            case "$RC" in
                0) ;;
                124|137) VERDICT=Broken; NOTE="does not finish on its own version" ;;
                2) VERDICT=Broken; NOTE="no test method left" ;;
                *) VERDICT=Broken; NOTE="fails on its own version when run again" ;;
            esac
        fi
        METHODS=$(awk -F'\t' '$2 == "method"' "$P.own.tsv" 2>/dev/null | wc -l)

        # ---- the buggy version, for a suite that passed again on the fixed one ----
        if [ "$OWN_COMPILED" = "yes" ] && [ -z "$VERDICT" ]; then
            mkdir -p "$OTHER/_m-$ARM"
            echo "---- the other version ($OTHER_KIND) ----" >> "$P.compile.log"
            SP=""
            [ -n "$DRY" ] && SP="-sourcepath $(cat "$OTHER/.c7/src-tests")"
            if (cd "$OTHER" && c3_env javac -nowarn $(javac_level "$OTHER") -Xlint:-options -encoding UTF-8 $SP \
                    -cp "$(cat "$OTHER/.c7/cp-test")" -d "_m-$ARM" $SRCS) >> "$P.compile.log" 2>&1; then
                OTHER_COMPILED=yes
            else
                VERDICT=Broken; NOTE="does not compile against the other version"
            fi
        fi
        if [ -z "$VERDICT" ]; then
            SECONDS=0
            (cd "$OTHER" && c3_env timeout "$RUN_TIMEOUT" java -cp "_m-$ARM:$RUNNER:$(cat "$OTHER/.c7/cp-test")" AgentTestRunner4 \
                --report "$P.other.tsv" --exclude "$SUITE/excluded.txt" $RUN_CLASSES) > "$P.other.log" 2>&1 < /dev/null
            RC=$?; SEC_X=$SECONDS
            case "$RC" in
                0) VERDICT=Pass ;;
                1) VERDICT=Fail; FAILING=$(excluded_from "$P.other.tsv" | paste -sd';' -) ;;
                124|137) VERDICT=Fail; NOTE="timeout" ;;
                *) VERDICT=Broken; NOTE="the runner ended with status $RC on the other version" ;;
            esac
        fi

        # ---- the tests left out at acceptance, on the buggy version ----
        LEFT=$(grep -c . "$SUITE/excluded.txt")
        FIRST="$OUT_ABS/runs-$ARM/$TAG.first.tsv"
        if [ "$LEFT" -gt 0 ] && [ "$OTHER_COMPILED" = "yes" ] && [ -f "$FIRST" ]; then
            left_out_runs "$OTHER" "$P.leftout" "$FIRST" "$SUITE/excluded.txt" "$T"
            IFS=$'\x1f' read -r LO_RUN LO_PASS \
                <<< "$(left_out_counts "$P.leftout.tsv" "$SUITE/excluded.txt" "$FIRST")"
        fi

        # ---- detection, the primary outcome: the verdict ----
        DET=$VERDICT; DET_NOTE=$NOTE

        NFAIL=0; [ -n "$FAILING" ] && NFAIL=$(echo "$FAILING" | tr ';' '\n' | wc -l)
        csv "$TAG" "$ARM" "$OWN_KIND" "$VERDICT" "$NOTE" "$METHODS" "$LEFT" "$NFAIL" "$FAILING" \
            "$LO_RUN" "$LO_PASS" "$SEC_O" "$SEC_X" "$DET" "$DET_NOTE" "" "" "" "" "" > "$P.verdict"
        echo >> "$P.verdict"
        printf '[%s] %s  %-6s %s%s%s\n' "$TAG" "$ARM" "$VERDICT" "${NOTE:+($NOTE) }" "${NFAIL/#0/}" \
            "${LO_RUN:+  left out: $LO_PASS of $LO_RUN pass on the buggy version}"
    done
    rm -rf "$T"
done < "$SUBJECTS"

{
    echo "subject,arm,own_version,verdict,note,methods_run_on_own,keys_left_out,failing_on_other,failing_keys,left_out_methods_run_on_other,left_out_passing_on_other,seconds_own,seconds_other,detection,detection_note,left_out_failing_again_on_own,left_out_detecting,left_out_false_alarms,left_out_unstable,detecting_keys"
    while read -r TAG _rest; do
        TAG=$(echo "${TAG:-}" | tr -d '[:space:]')
        [ -z "$TAG" ] && continue
        case "$TAG" in \#*) continue ;; esac
        for ARM in m9 s9; do
            if [ -f "$RES/$TAG.$ARM.verdict" ]; then cat "$RES/$TAG.$ARM.verdict"; fi
        done
    done < "$SUBJECTS"
} > "$RES/verdicts.csv"

echo
# the keys can hold commas, so the file is read as CSV
python3 - "$RES/verdicts.csv" <<'EOF'
import collections, csv, sys
rows = list(csv.DictReader(open(sys.argv[1])))
for arm in ("m9", "s9"):
    d = collections.Counter(r["detection"] for r in rows if r["arm"] == arm)
    print(f"{arm}: detection: Fail {d['Fail']}, Pass {d['Pass']}, Broken {d['Broken']}")
EOF
