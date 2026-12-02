#!/bin/bash
#
# Ninth campaign: generate one test suite per bug of the sample and per arm,
# with another model, under the second campaign's two conditions.
#
#   ARM=m9   implementation-visible on Defects4J's fixed version (<id>f): the
#            second campaign's m2, as the seventh campaign made it again as m7
#   ARM=s9   specification-only: the second campaign's s2, with the javadoc
#            of the fixed version and its compiled classes, no source
#
# WHY A NINTH SCRIPT
# ------------------
# generate-campaign7.sh and generate-suites.sh are part of the seventh and the
# second campaigns' records and stay as they ran. This script is the seventh's
# (data/campaign9/PROTOCOL.md), with these changes:
#   - the arms are m9 and s9, both on the fixed version;
#   - m9 is m7: m2's working copy, test.sh and prompt, word for word;
#   - s9 is s2: the working copy bin/generate-suites.sh built for s2 (api/,
#     lib/, tests/, compile.sh; bin/campaign9-lib.sh, stage_spec) and s2's
#     prompt, word for word, with the sandbox settings of the
#     specification-only arm (bin/agent-sandbox.py settings ... s ...);
#   - the model is claude-opus-5-5, named by id, with --effort high, and the
#     limit on cost is $10 at list prices;
#   - acceptance is m7's in both arms, on the fixed version.
# The staging, the sandbox, the record and the handling of usage limits are the
# seventh's.
#
# WHAT THE AGENT GETS
# -------------------
# m9: a copy of the staged fixed version, from which these have been removed
#     before the agent starts, as generate-suites.sh removed them for m2:
#       - .git
#       - the developer test files that hold the trigger tests (a stub
#         replaces one where the build needs the class name)
#       - defects4j.build.properties and .defects4j.config
#       - every *.bak: Defects4J's backups, among them complete copies of some
#         trigger test classes
#       - changelogs, release notes and upgrade guides
#       - the word "Defects4J" in the comments it leaves on tests it disabled,
#         and the paths into its installation in the build files it rewrites
#     and to which _tools/ has been added: the jars the tests need, and
#     test.sh, which compiles the agent's test classes and runs them with
#     JUnitCore. The defects4j command is not available.
# s9: api/ (javadoc of the classes under test, generated with -package from
#     the staged fixed version), lib/ (the compiled classes as a jar, and
#     JUnit), tests/ and compile.sh. No source and no way to run a test.
# File times are flattened. The working copy lives in a directory with a random
# name. The staged version, where the suite is verified afterwards, is in a
# place the agent cannot read.
#
# WHAT IS ENFORCED, NOT ASKED
# ---------------------------
# The seventh campaign's, with the specification-only arm's settings in s9:
# - Bash runs in Claude Code's sandbox: no network, its own process namespace,
#   and of /home, /tmp, /mnt, /opt and the like it can read only its working
#   copy. /tmp is, to each command, an empty directory of its own, and its
#   $TMPDIR is the run's own directory, empty when the run starts.
# - The operating system's jars, its Maven and its package notes
#   (/usr/share/java, maven-repo, maven and doc) cannot be read, and the mvn on
#   the PATH does not start.
# - s9 only: of the JDK's launchers only javac can be read, so nothing in lib/
#   can be run, disassembled or unpacked with the JDK's own tools; unzip,
#   python and perl are hidden too. Other general-purpose tools remain, which
#   is why the transcript is kept and audited (bin/audit-campaign9.py).
# - The file tools are confined to the working copy (--restricted). The Read
#   tool can also open the tool-results directory of the run's own session,
#   and nothing else of the home (bin/probe-saved-copies.py).
# - No web tools, no subagents, no skills, no MCP servers, no plugins; user,
#   project and local settings are ignored; persistent memory is off. No
#   fallback model is named.
#
# WHAT IS RECORDED, PER RUN (data/campaign9/runs-<arm>/<bug>.*)
# -------------------------------------------------------------
#   .stream.jsonl.xz  every message of the run: text, tool calls and results
#                     (the CLI's events about the account's usage limits are
#                     not messages and are dropped)
#   .json             the closing result message (cost, turns, final text)
#   .prompt           the prompt as sent
#   .settings.json    the sandbox and permission settings as sent
#   .tmp.tar.xz       what the run left in its own temporary directory, if
#                     anything
#   .meta.json        model id, effort, CLI version, flags, version,
#                     working-copy id, timings
#   .leakscan         what a search of the working copy for the trigger tests'
#                     names, the issue, the bug's identifier and the
#                     benchmark's name still finds
#   .stripped         m9: the files removed as changelogs
#   .javadoc .api.tar.xz   s9: javadoc's output, and the specification the
#                     agent was given: the pages, without the scripts and
#                     styles javadoc bundles with them, as for s2
#   .touched          every file the agent created or changed
#   .classes .triggers .srclevel .stubbed .precompile(2) .compile
#   .first.log .first.tsv        the suite as written, run on the fixed version
#   .accepted.log .accepted.tsv  the last run there, after the tests that
#                                failed there were left out
#   .excluded         the tests left out, one key per line
#   .pruned           "<left out> <total>" test methods
#
# ACCEPTANCE
# ----------
# m7's, in both arms, on the fixed version. The suite is copied into the staged
# version and compiled there on its own, at the project's -source level,
# against the class path the agent's test.sh uses. It is run, and each test
# method that fails there is left out by name (.excluded); a class that fails
# as a whole is left out as a whole. The rest is run again until it passes, in
# at most five rounds. A suite that does not finish within RUN_TIMEOUT, or
# that ends the runner without its report, fails with nothing more to leave
# out, and the run has no suite; so has a run whose every test fails. The
# source is kept as the agent wrote it.
#
# The model is named by its full id, the CLI is run from its versioned binary
# and told not to update itself, and each run records the commit of this
# repository it was made from.
#
# USAGE LIMITS
# ------------
# As in the fourth to eighth campaigns: when the plan's usage reaches
# USAGE_STOP (default 0.95) the script stops before starting another run and
# picks up where it left off when run again. A run that a limit cuts short
# leaves no .status and is made again; its record moves to cut-short/ and its
# tests are not used.
#
# Usage:
#   ARM=m9 ./bin/generate-campaign9.sh                        # every bug
#   ARM=s9 ./bin/generate-campaign9.sh data/campaign9/subjects.txt 3
#   ARM=m9 ONLY="Lang-43" ./bin/generate-campaign9.sh
#   ARM=s9 DRY=1 OUT=/tmp/dry ./bin/generate-campaign9.sh
#       DRY=1: no model call. The scripts given to the agent are tried on a
#       two-test class written here (test.sh in m9, compile.sh in s9), and
#       developers' tests stand in for the agent's suite: in both arms the
#       test classes that hold the trigger tests, renamed. They are not
#       self-contained, so in a dry run, and only there, the project's test
#       sources are on the compiler's source path at acceptance.
#   KEEP=1 keeps the working copy of a successful run, for inspection

set -uo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
. "$ROOT/bin/campaign9-lib.sh"

ARM=${ARM:-}
case "$ARM" in
    m9) KIND=m ;;
    s9) KIND=s ;;
    *) echo "set ARM=m9 (implementation-visible) or ARM=s9 (specification-only)"; exit 1 ;;
esac
REV_KIND=fixed; V=f

SUBJECTS=${1:-data/campaign9/subjects.txt}
LIMIT=${2:-0}
ONLY=${ONLY:-}
MODEL=${MODEL:-claude-opus-5-5}
EFFORT=${EFFORT:-high}
MAX_TURNS=${MAX_TURNS:-50}
MAX_BUDGET=${MAX_BUDGET:-10}
MAX_DEAD=${MAX_DEAD:-2}
MAX_ROUNDS=5
OUT=${OUT:-data/campaign9}
DRY=${DRY:-}
STAGE_ROOT=${STAGE_ROOT:-$HOME/.cache/gen-stage}    # under /home: the agent cannot read it
USAGE_STOP=${USAGE_STOP:-0.95}      # share of the plan's usage limit at which to stop
USAGE_FILE=$STAGE_ROOT/usage        # last reported usage; never in the repository
TOOLS="Bash,Read,Write,Edit,Glob,Grep"
AGENT_PATH="$C3_PATH"

case "$OUT" in /*) OUT_ABS=$OUT ;; *) OUT_ABS=$ROOT/$OUT ;; esac
case "$SUBJECTS" in /*) ;; *) SUBJECTS=$ROOT/$SUBJECTS ;; esac
SUITES=$OUT_ABS/suites
RUNDIR=$OUT_ABS/runs-$ARM

command -v defects4j >/dev/null || { echo "defects4j not found under $D4J_HOME"; exit 1; }
command -v javac     >/dev/null || { echo "javac not on PATH (install a JDK)"; exit 1; }
command -v javadoc   >/dev/null || { echo "javadoc not on PATH (install a JDK)"; exit 1; }
[ -n "$DRY" ] || command -v claude >/dev/null || { echo "claude not on PATH"; exit 1; }
[ -f "$SUBJECTS" ] || { echo "subject list not found: $SUBJECTS"; exit 1; }
case "$MODEL" in
    claude-*-[0-9]*) ;;
    *) echo "MODEL must be a full model id, not an alias: $MODEL"; exit 1 ;;
esac
case "$EFFORT" in
    low|medium|high|xhigh|max) ;;
    *) echo "EFFORT must be one of low, medium, high, xhigh, max: $EFFORT"; exit 1 ;;
esac

JDK_BIN=$(dirname "$(readlink -f "$(command -v javac)")")
JAVA_VERSION=$(java -version 2>&1 | head -1 | tr -d '"')
D4J_VERSION=$(git -C "$D4J_HOME" describe --tags 2>/dev/null || echo unknown)

# The binary itself, not the `claude` link: an update moves the link.
CLAUDE_BIN=${CLAUDE_BIN:-$( [ -n "$DRY" ] || readlink -f "$(command -v claude)")}
CLI_VERSION=$( [ -n "$DRY" ] && echo "dry run" || "$CLAUDE_BIN" --version 2>/dev/null | head -1)

# Java, Defects4J and, outside a dry run, the CLI must be the protocol's
WHY=$(c9_check_env $( [ -n "$DRY" ] || echo cli )) || { echo "$WHY"; exit 1; }

# A run is tied to the commit of the scripts that made it. Outside a dry run,
# refuse to start if they differ from that commit.
COMMIT=$(git -C "$ROOT" rev-parse HEAD 2>/dev/null || echo unknown)
if [ -z "$DRY" ] && [ -z "${ALLOW_DIRTY:-}" ] \
   && [ -n "$(git -C "$ROOT" status --porcelain -- bin "$SUBJECTS" 2>/dev/null)" ]; then
    echo "bin/ or the subject list differs from the last commit: commit first, or set ALLOW_DIRTY=1"
    exit 1
fi

mkdir -p "$SUITES" "$RUNDIR" "$STAGE_ROOT"

n=0
DEAD=0
ABORTED=no

while read -r TAG _rest; do
    TAG=$(echo "${TAG:-}" | tr -d '[:space:]')
    [ -z "$TAG" ] && continue
    case "$TAG" in \#*) continue ;; esac

    if [ -n "$ONLY" ]; then
        case " $ONLY " in *" $TAG "*) ;; *) continue ;; esac
    fi

    n=$((n + 1))
    if [ "$LIMIT" -gt 0 ] && [ "$n" -gt "$LIMIT" ]; then break; fi

    P=${TAG%-*}
    B=${TAG##*-}
    ARCHIVE="$SUITES/${TAG}-${ARM}.tar.bz2"
    STATUS="$RUNDIR/${TAG}.status"
    R="$RUNDIR/${TAG}"

    if [ -f "$STATUS" ]; then
        echo "[$TAG] already attempted ($(cat "$STATUS")) — skipping"
        continue
    fi

    # Do not start a run the plan's usage limit would cut short.
    if [ -z "$DRY" ] && [ -f "$USAGE_FILE" ] && python3 - "$USAGE_FILE" "$USAGE_STOP" <<'EOF'
import sys, time
used, resets = (float(x) for x in open(sys.argv[1]).read().split()[:2])
sys.exit(0 if used >= float(sys.argv[2]) and time.time() < resets else 1)
EOF
    then
        echo
        echo "STOPPING before $TAG: the plan's usage is at or above the threshold"
        echo "(USAGE_STOP=$USAGE_STOP). Rerun this script after the limit resets."
        ABORTED=yes; break
    fi

    # one random id names both directories, so no path says which bug this is
    W=$(mktemp -d /tmp/w-XXXXXXXX)
    ID=$(basename "$W")
    S="$STAGE_ROOT/$ID"
    RUNNER="$STAGE_ROOT/$ID.runner"
    fail() { echo "[$TAG] $1"; echo "$1" > "$STATUS"; rm -rf "$W" "$S" "$RUNNER"; }

    echo "[$TAG] staging the $REV_KIND version ($ID)"
    rm -rf "$S" "$RUNNER"
    if ! stage_bug "$P" "$B" "$V" "$S" "$R.precompile"; then
        fail "the $REV_KIND version could not be staged: $STAGE_FAIL"; continue
    fi
    C7="$S/.c7"
    SRC_TESTS=$(cat "$C7/src-tests")
    SRC_CLASSES=$(cat "$C7/src-classes")
    SRC_LEVEL=$(cat "$C7/srclevel")
    CLASSES=$(cat "$C7/classes")
    ISSUE=$(cat "$C7/issue")
    CP=$(cat "$C7/cp-test")
    STUBBED=$(cat "$C7/stubbed")
    cp "$C7/classes" "$R.classes"
    cp "$C7/triggers" "$R.triggers"
    echo "$SRC_LEVEL" > "$R.srclevel"
    echo "$STUBBED" > "$R.stubbed"
    [ "$(cat "$C7/junit")" = "4" ] || { fail "JUnit 4 is not on the class path"; continue; }

    if ! build_runner4 "$S" "$RUNNER" > "$R.runner" 2>&1; then
        fail "the runner does not compile against the project's JUnit"; continue
    fi
    rm -f "$R.runner"

    CLASS_LIST=$(printf '  - %s\n' $CLASSES)

    if [ "$ARM" = "m9" ]; then
        # ---- the working copy: m2's -----------------------------------------
        cp -a "$S/." "$W/"
        rm -rf "$W/.c7"
        rm -f "$W/defects4j.build.properties" "$W/.defects4j.config"
        find "$W" -type f -name '*.bak' -delete
        (cd "$W" && find . -type f \( \
              -iname 'RELEASE-NOTES*' -o -iname 'RELEASE_NOTES*' \
           -o -iname 'CHANGELOG' -o -iname 'CHANGELOG.*' \
           -o -iname 'CHANGES' -o -iname 'CHANGES.*' -o -iname 'changes.xml' \
           -o -iname 'release-history.xml' -o -iname 'upgradeto*.xml' \
           -o -iname 'NEWS' -o -iname 'NEWS.*' \
           -o -iname 'HISTORY' -o -iname 'HISTORY.*' \) -print -delete) > "$R.stripped"
        # the marker Defects4J leaves on the test methods it disabled, and the
        # paths into its installation that it writes into some build files
        grep -rlI 'Defects4J' "$W" 2>/dev/null | while read -r f; do
            sed -i 's/Defects4J: flaky method/disabled: flaky/g; s/Defects4J/the build/g' "$f"
        done
        grep -rlIF "$D4J_HOME" "$W" 2>/dev/null | while read -r f; do
            sed -i "s|$D4J_HOME/framework/projects|/opt/build|g; s|$D4J_HOME|/opt/build|g" "$f"
        done

        # the jars the tests need, and a script standing in for the defects4j
        # command: paths inside the checkout become relative, the rest is copied
        mkdir -p "$W/_tools/lib"
        REL_CP=$(python3 - "$S" "$W" "$CP" <<'EOF'
import os, shutil, sys
stage, work, cp = sys.argv[1:4]
out, seen, k = [], set(), 0
for e in cp.split(":"):
    if not e or e in seen:
        continue
    seen.add(e)
    if e == stage or e.startswith(stage + "/"):
        rel = os.path.relpath(e, stage)
        if os.path.exists(os.path.join(work, rel)):
            out.append(rel)
    elif os.path.isfile(e):
        k += 1
        name = f"{k:02d}-{os.path.basename(e)}"
        shutil.copy(e, os.path.join(work, "_tools", "lib", name))
        out.append("_tools/lib/" + name)
print(":".join(out))
EOF
)
        RUNLINE='java -cp "_tools/out:$CP" org.junit.runner.JUnitCore "$@"'
        cat > "$W/_tools/test.sh" <<EOS
#!/bin/bash
# Compiles every *AgentTest.java under $SRC_TESTS/ at the project's own
# -source level, then runs the test classes named on the command line
# (fully qualified), or all of them if none is named.
#
#   ./_tools/test.sh
#   ./_tools/test.sh org.example.FooAgentTest
set -e
cd "\$(dirname "\$0")/.."
export TZ=America/Los_Angeles
CP="$REL_CP"
rm -rf _tools/out && mkdir -p _tools/out
find $SRC_TESTS -name '*AgentTest.java' > _tools/.sources
[ -s _tools/.sources ] || { echo "no *AgentTest.java under $SRC_TESTS/"; exit 1; }
javac -nowarn -source $SRC_LEVEL -target $SRC_LEVEL -cp "\$CP" -d _tools/out @_tools/.sources
echo "compiled OK"
if [ \$# -eq 0 ]; then
    set -- \$(sed -e 's|^$SRC_TESTS/||' -e 's|\\.java\$||' -e 's|/|.|g' _tools/.sources)
fi
$RUNLINE
EOS
        chmod +x "$W/_tools/test.sh"
        TESTS_DIR="$SRC_TESTS"

        # m2's prompt, word for word
        PROMPT="Write JUnit test classes for the following classes:

$CLASS_LIST

You are in the project's source tree. The classes are under $SRC_CLASSES/ and
the project's existing tests under $SRC_TESTS/.

Requirements:
- One test class per class above, named <ClassName>AgentTest, in the same
  package, under $SRC_TESTS/ following the package directory structure.
- The test class must be SELF-CONTAINED: do not extend or import any other
  test class or test helper. Any fixture you need, define inside your file.
- Match the JUnit version used by the other test classes in this project.
  Check them before writing. Some of these projects ship JUnit 3.8 only, where
  org.junit.Test and org.junit.Assert do not exist.
- This project compiles with -source $SRC_LEVEL. Use only syntax valid at that
  level: no underscores in numeric literals, no diamond operator, no lambdas,
  no try-with-resources unless the level allows them.
- Assert on returned values and on observable state, not merely that no
  exception is thrown.
- Cover boundary and error cases, not just the happy path.
- Do not modify or create any file other than the test classes named above.

Compile and run your tests with ./_tools/test.sh, which compiles every
*AgentTest.java under $SRC_TESTS/ and runs it. Finish when all your tests
pass."
    else
        # ---- the working copy: s2's -----------------------------------------
        if ! stage_spec "$P" "$S" "$W" "$R.javadoc"; then
            fail "$STAGE_FAIL"; continue
        fi
        TESTS_DIR="tests"

        # s2's prompt, word for word
        PROMPT="Write JUnit test classes for the following classes:

$CLASS_LIST

You do NOT have the implementation source. You have:
  api/          generated javadoc for the classes above: this is your spec
  lib/          the compiled project and JUnit ($JUNIT_HINT)
  compile.sh    compiles everything under tests/ against lib/

Requirements:
- One test class per class above, named <ClassName>AgentTest, in the same
  package, under tests/ following the package directory structure.
- The test class must be SELF-CONTAINED: do not extend or import any other
  test class or test helper. Any fixture you need, define inside your file.
- Match the JUnit version present in lib/. Some of these projects ship
  JUnit 3.8 only, where org.junit.Test and org.junit.Assert do not exist.
- This project compiles with -source $SRC_LEVEL. Use only syntax valid at that
  level: no underscores in numeric literals, no diamond operator, no lambdas,
  no try-with-resources unless the level allows them.
- Assert on returned values and on observable state, not merely that no
  exception is thrown.
- Cover boundary and error cases, not just the happy path.
- Base every expectation on the documented contract in api/. Where the javadoc
  is silent, prefer asserting what the contract implies over guessing at an
  implementation detail.
- Do not modify or create any file other than the test classes named above.

Restrictions:
- Do NOT run the tests. Compile them with ./compile.sh, nothing else.
- Do NOT decompile, disassemble, unpack or otherwise inspect lib/. Read api/
  for the API.

Finish when ./compile.sh reports success."
    fi

    # one timestamp for every file: nothing is newer than anything else
    find "$W" -exec touch -h -d '2020-01-01 00:00:00 UTC' {} + 2>/dev/null

    # ---- what a search of the working copy still finds: m2's search ---------
    python3 - "$W" "$P" "$B" "$ISSUE" "$ID" "$R.triggers" > "$R.leakscan" <<'EOF'
import os, re, sys
work, project, bug, issue, wid, trig_file = sys.argv[1:7]
names = sorted({l.strip().split("::")[1] for l in open(trig_file) if "::" in l})
pats = [("benchmark", re.compile(r"defects4j|\bd4j\b", re.I)),
        ("bug id", re.compile(rf"\b{project}[-_ ]{bug}\b", re.I)),
        ("staging path", re.compile(r"gen-stage|" + re.escape(wid)))]
m = re.match(r"([A-Za-z]+)-(\d+)$", issue or "")
if m:
    # not followed by ".1" or ".x": "CLI-1" must not match "commons-cli-1.1"
    pats.append(("issue id", re.compile(rf"\b{m.group(1)}[-_ ]?{m.group(2)}\b(?!\.[0-9x])", re.I)))
for nme in names:
    pats.append(("trigger name", re.compile(rf"\b{re.escape(nme)}\b")))
for dp, dn, fn in os.walk(work):
    dn[:] = [d for d in dn if not (dp == work and d == "_tools")]
    for f in fn:
        path = os.path.join(dp, f)
        rel = os.path.relpath(path, work)
        for kind, pat in pats:
            if kind != "staging path" and pat.search(rel):
                print(f"{kind}\t{rel}\t(file name)")
        try:
            data = open(path, "rb").read()
        except OSError:
            continue
        if b"\0" in data[:4096] and not f.endswith((".class", ".jar")):
            continue
        text = data.decode("latin-1")
        for kind, pat in pats:
            for hit in pat.finditer(text):
                line = text.count("\n", 0, hit.start()) + 1
                start = text.rfind("\n", 0, hit.start()) + 1
                end = text.find("\n", hit.end())
                snippet = " ".join(text[start:end if end >= 0 else None].split())[:140]
                snippet = "".join(ch if 32 <= ord(ch) < 127 else "?" for ch in snippet)
                print(f"{kind}\t{rel}:{line}\t{snippet}")
EOF
    LEAKS=$(cut -f1 "$R.leakscan" | sort | uniq -c | tr -s ' ' | tr '\n' ';')
    echo "[$TAG] leak scan: ${LEAKS:-clean}"

    # ---- settings: sandbox for Bash, nothing from the operator's profile ----
    # sent from a path that does not name the bug; a copy goes into the record
    SETTINGS="$STAGE_ROOT/$ID.settings.json"
    python3 "$ROOT/bin/agent-sandbox.py" settings "$W" "$KIND" "$JDK_BIN" > "$SETTINGS" \
        || { fail "the sandbox settings could not be written"; continue; }
    cp "$SETTINGS" "$R.settings.json"
    printf '%s\n' "$PROMPT" > "$R.prompt"
    touch "$W/.start" && touch -h -d '2020-01-01 00:00:01 UTC' "$W/.start"

    # ---- the agent ----------------------------------------------------------
    STARTED=$(date -u +%FT%TZ)
    RUN_TMP=""
    DRY_SOURCEPATH=""
    REPORTED=""
    if [ -n "$DRY" ]; then
        echo "[$TAG] DRY RUN: the agent's script on a two-test class, then the developers' trigger-test classes as the suite"
        # 1. the script the agent is given, on a class that needs nothing else
        C1=$(echo "$CLASSES" | head -1)
        PKG1="${C1%.*}"; CLS1="${C1##*.}"
        PROBE="$W/$TESTS_DIR/$(echo "$PKG1" | tr '.' '/')/${CLS1}AgentTest.java"
        mkdir -p "$(dirname "$PROBE")"
        cat > "$PROBE" <<EOF
package $PKG1;

import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.fail;

import org.junit.Test;

public class ${CLS1}AgentTest {
    @Test
    public void classIsThere() throws Exception {
        assertNotNull(Class.forName("$C1"));
    }

    @Test
    public void failsOnPurpose() {
        fail("dry run");
    }
}
EOF
        if [ "$ARM" = "m9" ]; then
            (cd "$W" && c3_env ./_tools/test.sh) > "$R.dry" 2>&1 < /dev/null; echo "exit=$?" >> "$R.dry"
            rm -rf "$W/_tools/out" "$W/_tools/.sources"
        else
            (cd "$W" && c3_env ./compile.sh) > "$R.dry" 2>&1 < /dev/null; echo "exit=$?" >> "$R.dry"
            rm -rf "$W/out" "$W/.sources"
        fi
        rm -f "$PROBE"
        echo "[$TAG] agent's script: $(grep -E '^Tests run|^compiled OK|^OK' "$R.dry" | paste -sd' ' -), $(tail -1 "$R.dry")"
        # 2. developers' tests, renamed, as the suite: the test classes that
        # hold the trigger tests
        python3 - "$C7/trigger-src" "$W/$TESTS_DIR" <<'EOF' || { fail "the stand-in suite could not be written"; continue; }
import os, re, sys
src, dest = sys.argv[1:3]
files = [os.path.join(dp, f) for dp, _, fn in os.walk(src) for f in fn if f.endswith(".java")]
if not files:
    sys.exit("no trigger-test file")
def renamed(simple):
    return (simple[:-4] if simple.endswith("Test") else simple) + "AgentTest"
table = {os.path.basename(f)[:-5]: renamed(os.path.basename(f)[:-5]) for f in files}
for f in files:
    text = open(f, encoding="utf-8", errors="replace").read()
    for old, new in table.items():
        text = re.sub(rf"\b{re.escape(old)}\b", new, text)
    rel = os.path.dirname(os.path.relpath(f, src))
    out = os.path.join(dest, rel, table[os.path.basename(f)[:-5]] + ".java")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(text)
EOF
        DRY_SOURCEPATH="-sourcepath $SRC_TESTS"
        echo '{"type":"result","is_error":false,"total_cost_usd":0,"num_turns":0,"result":"dry run"}' > "$R.json"
    else
        echo "[$TAG] invoking agent ($MODEL, effort $EFFORT, $ARM)"
        # the run's own temporary directory; the name is short so that the CLI
        # does not fall back to the one all sessions share (bin/agent-sandbox.py)
        RUN_TMP=$(mktemp -d /tmp/t-XXXXXXXX)
        (cd "$W" && env -i HOME="$HOME" PATH="$AGENT_PATH" TZ=America/Los_Angeles LANG=C.UTF-8 \
                CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 CLAUDE_CODE_DISABLE_LEGACY_MODEL_REMAP=1 \
                DISABLE_AUTOUPDATER=1 CLAUDE_CODE_TMPDIR="$RUN_TMP" \
            "$CLAUDE_BIN" -p "$PROMPT" \
                --model "$MODEL" --effort "$EFFORT" \
                --restricted --strict-mcp-config --disable-slash-commands \
                --tools "$TOOLS" \
                --settings "$SETTINGS" \
                --permission-mode acceptEdits --permission-prompts none \
                --no-session-persistence \
                --max-turns "$MAX_TURNS" --max-budget-usd "$MAX_BUDGET" \
                --output-format stream-json --verbose < /dev/null) \
            > "$R.stream.jsonl" 2> "$R.stderr"
        # what the run left in its temporary directory goes into its record
        if [ -n "$(find "$RUN_TMP" -mindepth 1 -print -quit 2>/dev/null)" ]; then
            tar -C "$RUN_TMP" -cJf "$R.tmp.tar.xz" .
        fi
        rm -rf "$RUN_TMP"
        # Keep every message of the run. Drop what is not one: the events in
        # which the CLI reports the state of the account's usage limits. The
        # latest of those goes to a file outside the repository, for the check
        # at the top of the loop.
        python3 - "$R.stream.jsonl" "$USAGE_FILE" > "$R.json" <<'EOF'
import json, os, sys
path, usage_file = sys.argv[1:3]
last, kept, usage = None, [], None
for line in open(path, errors="replace"):
    try:
        o = json.loads(line)
    except ValueError:
        kept.append(line)
        continue
    if isinstance(o, dict) and o.get("type") == "rate_limit_event":
        info = o.get("rate_limit_info") or {}
        windows = list((info.get("unifiedWindows") or {}).values()) or [info]
        worst = max(windows, key=lambda w: w.get("utilization") or 0)
        usage = (worst.get("utilization") or 0, worst.get("resetsAt") or 0)
        continue
    kept.append(line)
    if isinstance(o, dict) and o.get("type") == "result":
        last = o
with open(path + ".tmp", "w") as fh:
    fh.writelines(kept)
os.replace(path + ".tmp", path)
if usage is not None:
    with open(usage_file, "w") as fh:
        fh.write(f"{usage[0]} {usage[1]}\n")
print(json.dumps(last if last is not None else {"is_error": True, "result": "no result message"}))
EOF
        REPORTED=$(python3 - "$R.stream.jsonl" <<'EOF'
import json, sys
for line in open(sys.argv[1], errors="replace"):
    try:
        o = json.loads(line)
    except ValueError:
        continue
    if isinstance(o, dict) and o.get("type") == "system" and o.get("subtype") == "init":
        print(f"{o.get('model', '')} {o.get('claude_code_version', '')}")
        break
EOF
)
        xz -9 -f "$R.stream.jsonl"
    fi
    FINISHED=$(date -u +%FT%TZ)
    rm -f "$SETTINGS"

    (cd "$W" && find . -type f -newer .start ! -path './_tools/out/*' ! -name '.start' \
        ! -name '.sources' ! -path './out/*' | sort) > "$R.touched"

    python3 - "$R.meta.json" <<EOF
import json, sys
json.dump({
    "bug": "$TAG", "arm": "$ARM", "working_copy": "$ID",
    "project": "$P", "bug_id": "$B", "version": "${B}${V}", "version_kind": "$REV_KIND",
    "condition": "$( [ "$ARM" = "m9" ] && echo "implementation-visible (m2)" || echo "specification-only (s2)")",
    "issue": "$ISSUE",
    "model": "$MODEL", "effort": "$EFFORT", "cli": "$CLI_VERSION", "tools": "$TOOLS",
    "model_reported_by_run": "${REPORTED%% *}", "cli_reported_by_run": "${REPORTED##* }",
    "commit": "$COMMIT",
    "max_turns": $MAX_TURNS, "max_budget_usd": $MAX_BUDGET,
    "flags": "--effort $EFFORT --restricted --strict-mcp-config --disable-slash-commands --no-session-persistence --permission-mode acceptEdits --permission-prompts none",
    "environment": "env -i HOME PATH TZ=America/Los_Angeles LANG=C.UTF-8 CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 CLAUDE_CODE_DISABLE_LEGACY_MODEL_REMAP=1 DISABLE_AUTOUPDATER=1 CLAUDE_CODE_TMPDIR=<the run's own directory>",
    "settings": "bin/agent-sandbox.py settings <work> $KIND", "tmpdir": "${RUN_TMP:-}",
    "source_level": "$SRC_LEVEL", "junit": 4, "stubbed": "$STUBBED",
    "java": "$JAVA_VERSION", "defects4j": "$D4J_VERSION",
    "started": "$STARTED", "finished": "$FINISHED",
    "dry_run": "$DRY",
}, open(sys.argv[1], "w"), indent=2)
EOF

    VERDICT=$(python3 -c "
import json
try:
    d = json.load(open('$R.json'))
except Exception:
    print('dead|unparseable|0|0'); raise SystemExit
cost = d.get('total_cost_usd') or 0
turns = d.get('num_turns') or 0
err = bool(d.get('is_error'))
res = (d.get('result') or '').replace('|', ' ').replace('\n', ' ')[:120]
limit = 'session limit' in res or 'rate limit' in res or 'usage limit' in res or d.get('api_error_status') == 429
state = 'ok' if not err else ('dead' if (cost == 0 or limit) else 'error')
print(f'{state}|{res}|{cost:.3f}|{turns}')" 2>/dev/null)

    STATE="${VERDICT%%|*}"; REST="${VERDICT#*|}"
    MSG="${REST%%|*}";      NUMS="${REST#*|}"
    echo "[$TAG] agent done: \$${NUMS%|*} turns=${NUMS#*|} state=$STATE"

    if [ "$STATE" = "dead" ]; then
        DEAD=$((DEAD + 1))
        echo "[$TAG] no usable API call: $MSG"
        # the attempt is recorded, apart from the run that will replace it
        mkdir -p "$RUNDIR/cut-short"
        STAMP=$(date -u +%Y%m%dT%H%M%SZ)
        for x in stream.jsonl.xz json meta.json touched stderr tmp.tar.xz; do
            [ -f "$R.$x" ] && mv "$R.$x" "$RUNDIR/cut-short/$TAG.$STAMP.$x"
        done
        rm -rf "$W" "$S" "$RUNNER"
        if [ "$DEAD" -ge "$MAX_DEAD" ]; then
            echo; echo "ABORTING: $DEAD consecutive runs hit a usage limit."
            echo "Remaining bugs untouched; rerun this script later to resume."
            ABORTED=yes; break
        fi
        continue                     # no .status: this bug stays retryable
    fi
    DEAD=0

    # the specification the s9 agent was given is part of the record: the
    # pages, without the scripts and styles javadoc bundles with them, as for s2
    [ "$ARM" = "s9" ] && (cd "$W" && tar cJf "$R.api.tar.xz" \
        --exclude='*.js' --exclude='*.zip' --exclude='*.css' --exclude='*.png' \
        --exclude='api/legal' --exclude='api/jquery' --exclude='api/resources' api)

    # a run that ends on its turn or budget limit still counts: what it wrote
    # is judged like any other suite
    SUBTYPE=$(python3 -c "import json; print(json.load(open('$R.json')).get('subtype') or '')" 2>/dev/null)
    if [ "$STATE" = "error" ] && [ "${SUBTYPE#error_max_}" = "$SUBTYPE" ]; then
        fail "agent run returned an error — see ${TAG}.json"; continue
    fi

    WRITTEN=$(cd "$W/$TESTS_DIR" 2>/dev/null && find . -name "*AgentTest.java" 2>/dev/null | sort)
    [ -z "$WRITTEN" ] && { fail "agent produced no test file"; continue; }

    # ---- acceptance, in the staged version: m7's ----------------------------
    SRCS=""
    for f in $WRITTEN; do
        mkdir -p "$S/$SRC_TESTS/$(dirname "$f")"
        cp "$W/$TESTS_DIR/$f" "$S/$SRC_TESTS/$f"
        SRCS="$SRCS $SRC_TESTS/${f#./}"
    done
    mkdir -p "$S/_acc/out"
    if ! (cd "$S" && c3_env javac -nowarn $(javac_level "$S") -Xlint:-options -encoding UTF-8 $DRY_SOURCEPATH \
            -cp "$CP" -d _acc/out $SRCS) > "$R.compile" 2>&1; then
        fail "agent tests do not compile in the project"; continue
    fi

    RUN_CLASSES=$(echo "$WRITTEN" | sed 's|^\./||; s|\.java$||; s|/|.|g' | tr '\n' ' ')
    CP_RUN="_acc/out:$RUNNER:$CP"
    : > "$R.excluded"
    ACCEPTED=no
    for round in $(seq 1 $MAX_ROUNDS); do
        rm -f "$S/_acc/report.tsv"
        (cd "$S" && c3_env timeout "$RUN_TIMEOUT" java -cp "$CP_RUN" AgentTestRunner4 \
            --report "$S/_acc/report.tsv" --exclude "$R.excluded" $RUN_CLASSES) \
            > "$R.accepted.log" 2>&1 < /dev/null
        RC=$?
        cp "$S/_acc/report.tsv" "$R.accepted.tsv" 2>/dev/null || : > "$R.accepted.tsv"
        if [ "$round" -eq 1 ]; then
            cp "$R.accepted.log" "$R.first.log"; cp "$R.accepted.tsv" "$R.first.tsv"
        fi
        if [ "$RC" -eq 124 ] || [ "$RC" -eq 137 ]; then
            fail "the suite does not finish on the $REV_KIND version (${RUN_TIMEOUT}s)"; break
        fi
        [ "$RC" -eq 0 ] && { ACCEPTED=yes; break; }
        if [ "$RC" -eq 2 ]; then
            fail "the suite holds no test method"; break
        fi
        NEW=$(excluded_from "$R.accepted.tsv" | grep -vxF -f "$R.excluded")
        if [ -z "$NEW" ]; then
            fail "the suite fails on the $REV_KIND version and nothing more can be left out (round $round)"
            break
        fi
        printf '%s\n' "$NEW" >> "$R.excluded"
        echo "[$TAG] round $round: left out $(printf '%s\n' "$NEW" | wc -l) failing test(s)"
    done
    [ -f "$STATUS" ] && continue
    [ "$ACCEPTED" = "yes" ] || { fail "the suite did not settle in $MAX_ROUNDS rounds"; continue; }

    read -r LEFT_OUT METHODS_TOTAL <<< "$(count_methods "$R.first.tsv" "$R.excluded")"
    echo "$LEFT_OUT $METHODS_TOTAL" > "$R.pruned"
    echo "[$TAG] left out $LEFT_OUT of $METHODS_TOTAL tests"
    if [ "$METHODS_TOTAL" -eq 0 ]; then
        fail "the suite holds no test method"; continue
    fi
    if [ "$LEFT_OUT" -ge "$METHODS_TOTAL" ]; then
        fail "every test failed on the $REV_KIND version"; continue
    fi

    # the suite as the agent wrote it, and the list of what was left out
    PKG=$(mktemp -d)
    for f in $WRITTEN; do
        mkdir -p "$PKG/$(dirname "$f")"
        cp "$W/$TESTS_DIR/$f" "$PKG/$f"
    done
    cp "$R.excluded" "$PKG/excluded.txt"
    (cd "$PKG" && tar cjf "$ARCHIVE" .) || { rm -rf "$PKG"; fail "packaging failed"; continue; }
    rm -rf "$PKG"

    echo "ok" > "$STATUS"
    rm -rf "$S" "$RUNNER"
    [ -n "${KEEP:-}" ] && echo "[$TAG] working copy kept: $W" || rm -rf "$W"
    echo "[$TAG] packaged: $(basename "$ARCHIVE")"
done < "$SUBJECTS"

echo
[ "$ABORTED" = "yes" ] && echo "*** run aborted early — resume by rerunning ***" && echo
echo "$ARM suites packaged: $(ls "$SUITES"/*-${ARM}.tar.bz2 2>/dev/null | wc -l)"
echo "failures:           $(grep -Lx 'ok' "$RUNDIR"/*.status 2>/dev/null | wc -l)"
echo "tests left out:     $(awk '{p+=$1; t+=$2} END{if(t)printf "%d of %d (%.1f%%)", p, t, 100*p/t}' "$RUNDIR"/*.pruned 2>/dev/null)"
echo "cost, as reported:  \$$(python3 - "$RUNDIR" <<'EOF'
import glob, json, sys
t = 0.0
for f in glob.glob(sys.argv[1] + "/*.json"):
    if f.endswith((".meta.json", ".settings.json")):
        continue
    try:
        t += json.load(open(f)).get("total_cost_usd", 0) or 0
    except Exception:
        pass
print(f"{t:.2f}")
EOF
)"

FAILED=$(grep -Lx 'ok' "$RUNDIR"/*.status 2>/dev/null)
if [ -n "$FAILED" ]; then
    echo; echo "failed bugs:"
    echo "$FAILED" | while read -r s; do echo "  $(basename "$s" .status): $(cat "$s")"; done
fi

# 3: stopped early, on a usage limit or at the usage threshold
[ "$ABORTED" = "yes" ] && exit 3
exit 0
