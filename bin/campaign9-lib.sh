#!/bin/bash
#
# Ninth campaign: what the generator and the measurement share. Sourced, not
# run.
#
# It sources bin/campaign7-lib.sh, which stays as the seventh campaign ran it,
# and uses its helpers unchanged: stage_bug, which stages a version of one of
# the sample's bugs as the second campaign's generator (bin/generate-suites.sh)
# staged it; build_runner4; javac_level; and, through it, the helpers of
# bin/campaign3-lib.sh (c3_env, excluded_from, count_methods, RUN_TIMEOUT).
#
# What it adds is the working copy of the specification-only arm, s2's, made as
# bin/generate-suites.sh made it (stage_spec), and the check of the
# environment, which is the seventh campaign's: Java 11, Defects4J
# v3.0.1-7-g8c16da82 and, for the generator, Claude Code 2.1.316.

ROOT_LIB9=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
. "$ROOT_LIB9/bin/campaign7-lib.sh"

# c9_check_env [cli]       the seventh campaign's check, with the same versions
c9_check_env() { c7_check_env "$@"; }

# stage_spec <project> <staged dir> <working copy> <javadoc log>
#
# s2's working copy, from a version staged by stage_bug, as
# bin/generate-suites.sh built it:
#   api/        the javadoc of the classes under test, generated with -package
#               from the staged source
#   lib/        the compiled classes as a jar (project.jar), and the JUnit jars
#               Defects4J keeps for the project and those on the test class path
#   tests/      empty: where the agent writes its test classes
#   compile.sh  compiles everything under tests/ against lib/, at the project's
#               -source level; there is no script that runs a test
# Sets JUNIT_HINT, the first JUnit jar in lib/, which s2's prompt names.
# Returns non-zero, with the reason in STAGE_FAIL, if a step fails.
JUNIT_HINT=""
stage_spec() {
    local P=$1 S=$2 W=$3 log=$4 C SRC_FILES SRC_CLASSES BIN_CLASSES CP_COMPILE CP SRC_LEVEL
    STAGE_FAIL=""
    JUNIT_HINT=""
    SRC_CLASSES=$(cat "$S/.c7/src-classes")
    BIN_CLASSES=$(cat "$S/.c7/bin-classes")
    CP_COMPILE=$(cat "$S/.c7/cp-compile")
    CP=$(cat "$S/.c7/cp-test")
    SRC_LEVEL=$(cat "$S/.c7/srclevel")
    mkdir -p "$W/api" "$W/lib" "$W/tests"

    SRC_FILES=""
    for C in $(cat "$S/.c7/classes"); do
        SRC_FILES="$SRC_FILES $S/$SRC_CLASSES/$(echo "$C" | tr '.' '/').java"
    done
    # see run-spec-suites.sh for why file paths, -sourcepath and -package
    javadoc -quiet -package -Xdoclint:none -notimestamp \
        -d "$W/api" \
        -sourcepath "$S/$SRC_CLASSES" \
        -classpath "$CP_COMPILE" \
        $SRC_FILES > "$log" 2>&1
    [ -f "$W/api/index.html" ] || { STAGE_FAIL="javadoc failed"; return 1; }

    if [ -n "$BIN_CLASSES" ] && [ -d "$S/$BIN_CLASSES" ]; then
        (cd "$S/$BIN_CLASSES" && jar cf "$W/lib/project.jar" .) \
            || { STAGE_FAIL="could not jar the compiled classes"; return 1; }
    else
        STAGE_FAIL="could not locate dir.bin.classes"; return 1
    fi
    find "$D4J_HOME/framework/projects/$P/lib" -name 'junit*.jar' \
        -exec cp {} "$W/lib/" \; 2>/dev/null
    echo "$CP" | tr ':' '\n' | grep -i 'junit.*\.jar$' | while read -r j; do
        [ -f "$j" ] && cp "$j" "$W/lib/" 2>/dev/null
    done
    if ! ls "$W/lib" | grep -qi junit; then
        STAGE_FAIL="no junit jar found for the sandbox"; return 1
    fi

    cat > "$W/compile.sh" <<EOS
#!/bin/bash
# Compile the tests under tests/ against the project's API, at the project's
# own -source level. There is no run script: executing the tests is not part
# of this task.
set -e
cd "\$(dirname "\$0")"
rm -rf out && mkdir -p out
find tests -name '*.java' > .sources
javac -nowarn -source $SRC_LEVEL -target $SRC_LEVEL -cp "lib/*" -d out @.sources
echo "compiled OK"
EOS
    chmod +x "$W/compile.sh"
    JUNIT_HINT=$(ls "$W/lib" | grep -i junit | head -1)
    return 0
}
