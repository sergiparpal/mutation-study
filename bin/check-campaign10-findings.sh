#!/bin/bash
#
# The behaviours that the tenth campaign's closing messages name and that no
# earlier check had taken up, tried on the projects' releases.
#
# WHY
# ---
# The tenth campaign counts a test that fails on the faulty code and does not
# pass on the fix as a false alarm. Of its 55 closing messages, 19 name a bug
# besides the subject's fault, and eight of those that name no bug say that
# the code does not do what a javadoc says (data/README.md, "What the other
# bugs are"; data/campaign10/closing-f10.txt). Some of those behaviours are
# other subjects' faults or were checked before; whether the other 19 are bugs
# was checked on 4 December 2026 against the projects' sources, histories and
# issue trackers (data/README.md, "The tenth campaign's other findings,
# checked against the projects"). This script is the part of that check that
# runs code: what each behaviour does in the releases.
#
# WHAT THIS DOES
# --------------
# Fetches commons-lang3 3.22.0, commons-text 1.15.0, commons-csv 1.14.1 and
# commons-cli 1.11.0, the latest releases on 4 December 2026, with commons-io
# and commons-codec, which commons-csv needs. It also fetches, each into a
# directory of its own, the release before each one in which a behaviour
# changed: commons-lang3 3.20.0, 3.18.0, 3.14.0 and 3.12.0, and commons-text
# 1.9 with the commons-lang3 3.11 it depends on. Maven fetches them from Maven
# Central, once, into $JARS_DIR, and they are checked against the hashes
# written here. The script then compiles bin/Campaign10Findings.java and runs
# it on the latest releases, and then on each older release for the items
# that changed after it.
#
# Output: data/campaign10-findings.txt
#
# Needs Java 11 and Maven 3.9+. No model and no Defects4J.
#
# Usage:
#   ./bin/check-campaign10-findings.sh

set -euo pipefail
shopt -s inherit_errexit

ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=$ROOT/data/campaign10-findings.txt
JARS_DIR=${JARS_DIR:-$HOME/.cache/campaign10-findings-jars}
JARS="8f7f8605d68e15bf32db61ec94eac6fdafc51b1bdbe1e0e0802b57d23f387792  commons-cli-1.11.0.jar
5c3881e4f556855e9c532927ee0c9dfde94cc66760d5805c031a59887070af5f  commons-codec-1.19.0.jar
32be0e1e76673092f5d12cb790bd2acb6c2ab04c4ea6efc69ea5ee17911c24fe  commons-csv-1.14.1.jar
df90bba0fe3cb586b7f164e78fe8f8f4da3f2dd5c27fa645f888100ccc25dd72  commons-io-2.20.0.jar
2ea88052c8662bf51874f4159467ba24b040b22dfd54d2596e11936896c76192  commons-lang3-3.22.0.jar
58d2da30f058512a1e7f914e39241deca4dff5c27a085b4ed2faa9e7208067f6  commons-text-1.15.0.jar"
OLD="commons-lang3-3.20.0 commons-lang3-3.18.0 commons-lang3-3.14.0 commons-lang3-3.12.0 commons-text-1.9"

# old_jars <directory>: the jars an older release's directory holds, with their hashes
old_jars() {
    case $1 in
        commons-lang3-3.20.0) echo "69e5c9fa35da7a51a5fd2099dfe56a2d8d32cf233e2f6d770e796146440263f4  commons-lang3-3.20.0.jar" ;;
        commons-lang3-3.18.0) echo "4eeeae8d20c078abb64b015ec158add383ac581571cddc45c68f0c9ae0230720  commons-lang3-3.18.0.jar" ;;
        commons-lang3-3.14.0) echo "7b96bf3ee68949abb5bc465559ac270e0551596fa34523fddf890ec418dde13c  commons-lang3-3.14.0.jar" ;;
        commons-lang3-3.12.0) echo "d919d904486c037f8d193412da0c92e22a9fa24230b9d67a57855c5c31c7e94e  commons-lang3-3.12.0.jar" ;;
        commons-text-1.9) printf '%s\n' "4ee380259c068d1dbe9e84ab52186f2acd65de067ec09beff731fca1697fdb16  commons-lang3-3.11.jar" \
            "0812f284ac5dd0d617461d9a2ab6ac6811137f25122dfffd4788a4871e732d00  commons-text-1.9.jar" ;;
    esac
}

for c in java javac mvn; do command -v "$c" >/dev/null || { echo "$c not found"; exit 1; }; done

# check <dir> <hashes>: the directory holds exactly the jars listed, with those hashes
check() {
    [ -d "$1" ] || return 1
    (cd "$1" && echo "$2" | sha256sum --check --quiet --strict -) >/dev/null 2>&1 || return 1
    [ "$(find "$1" -maxdepth 1 -name '*.jar' | wc -l)" -eq "$(echo "$2" | wc -l)" ]
}
# fetched: every directory holds the jars listed for it
fetched() {
    local d
    check "$JARS_DIR" "$JARS" || return 1
    for d in $OLD; do check "$JARS_DIR/$d" "$(old_jars "$d")" || return 1; done
}
# fetch <dir> <dependency elements>: copies them, with their runtime dependencies, into dir
fetch() {
    local t
    t=$(mktemp -d) || return 1
    cat > "$t/pom.xml" <<EOF
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>local</groupId>
  <artifactId>campaign10-findings-fetch</artifactId>
  <version>1</version>
  <dependencies>
$2
  </dependencies>
</project>
EOF
    mkdir -p "$1"
    (cd "$t" && mvn -B -q dependency:copy-dependencies -DoutputDirectory="$1" -DincludeScope=runtime) || { rm -rf "$t"; return 1; }
    rm -rf "$t"
}
dep() {
    echo "    <dependency><groupId>$1</groupId><artifactId>$2</artifactId><version>$3</version></dependency>"
}

if ! fetched; then
    if [ -d "$JARS_DIR" ] && [ -n "$(ls -A "$JARS_DIR")" ]; then
        echo "$JARS_DIR holds something other than the jars listed in this script"; exit 1
    fi
    echo "fetching the releases into $JARS_DIR"
    fetch "$JARS_DIR" "$(dep org.apache.commons commons-lang3 3.22.0; dep org.apache.commons commons-text 1.15.0
        dep org.apache.commons commons-csv 1.14.1; dep commons-cli commons-cli 1.11.0)" || { echo "could not fetch the releases"; exit 1; }
    for v in 3.20.0 3.18.0 3.14.0 3.12.0; do
        fetch "$JARS_DIR/commons-lang3-$v" "$(dep org.apache.commons commons-lang3 "$v")" || { echo "could not fetch commons-lang3 $v"; exit 1; }
    done
    fetch "$JARS_DIR/commons-text-1.9" "$(dep org.apache.commons commons-text 1.9)" || { echo "could not fetch commons-text 1.9"; exit 1; }
    fetched || { echo "the jars fetched are not the ones listed in this script"; exit 1; }
fi
CP=$(echo "$JARS" | awk -v d="$JARS_DIR" '{ print d "/" $2 }' | paste -sd: -)

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
javac -nowarn -cp "$CP" -d "$WORK" "$ROOT/bin/Campaign10Findings.java" 2>&1 | { grep -v '^Note:' || true; }

# older <heading> <directory> <arguments>: runs the program on an older release alone
older() {
    local heading=$1 dir=$2 cp
    shift 2
    cp=$(old_jars "$dir" | awk -v d="$JARS_DIR/$dir" '{ print d "/" $2 }' | paste -sd: -)
    echo
    echo "$heading"
    echo
    java -cp "$WORK:$cp" Campaign10Findings "$@"
}
{
    java -cp "$WORK:$CP" Campaign10Findings
    older "Items 9, 10 and 17 on commons-lang3 3.20.0, the release before 3.21.0" commons-lang3-3.20.0 lang 9 10 17
    older "Item 3 on commons-lang3 3.18.0, the release before 3.19.0" commons-lang3-3.18.0 lang 3
    older "Item 2 on commons-lang3 3.14.0, the release before 3.15.0" commons-lang3-3.14.0 lang 2
    older "Item 1 on commons-lang3 3.12.0, the release before 3.13.0" commons-lang3-3.12.0 lang 1
    older "Item 1 on commons-text 1.9, the release before 1.10.0" commons-text-1.9 text 1
} > "$OUT"
echo "wrote ${OUT#$ROOT/}"
