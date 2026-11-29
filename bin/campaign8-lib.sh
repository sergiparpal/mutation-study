# Eighth campaign: what its generator, measurement and mutation measurement
# share (data/campaign8/PROTOCOL.md). Sourced, not run.
#
# It is bin/campaign3-lib.sh, the third campaign's, unchanged, which it
# sources, and one function the seventh campaign added (bin/campaign7-lib.sh):
# a check of the environment that the scripts make before they start. In the
# fifth campaign an update of the system's Java during the runs made 111 of
# them fail at staging; here a script refuses to start on another Java, and
# the generator, outside a dry run, on another version of the CLI.
#
# As for bin/campaign3-lib.sh, SUBJECT_ROOTS and MINING are read when this file
# is sourced, so set them first.

. "$(dirname "${BASH_SOURCE[0]}")/campaign3-lib.sh"

C8_JAVA=11
C8_CLI="2.1.316 (Claude Code)"

# c8_check_env [cli]: Java and javac are 11; with `cli`, the CLI that
# ${CLAUDE_BIN:-claude} runs is the version the protocol fixes
c8_check_env() {
    local j jc c
    j=$(c3_env java -version 2>&1 | head -1 | sed -nE 's/.*version "([0-9]+)[."].*/\1/p')
    jc=$(c3_env javac -version 2>&1 | head -1 | sed -nE 's/^javac ([0-9]+)[.].*/\1/p')
    if [ "$j" != "$C8_JAVA" ] || [ "$jc" != "$C8_JAVA" ]; then
        echo "java ${j:-?} and javac ${jc:-?}: the protocol fixes Java $C8_JAVA"; return 1
    fi
    if [ "${1:-}" = cli ]; then
        c=$("${CLAUDE_BIN:-claude}" --version 2>/dev/null | head -1)
        if [ "$c" != "$C8_CLI" ]; then
            echo "Claude Code ${c:-unknown}: the protocol fixes $C8_CLI"; return 1
        fi
    fi
    return 0
}
