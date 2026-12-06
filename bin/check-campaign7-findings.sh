#!/bin/bash
#
# The behaviours that the seventh campaign's closing messages name and that no
# earlier check had taken up, tried on the projects' releases.
#
# WHY
# ---
# The seventh campaign counts a test that fails on the buggy version and does
# not pass on the fixed version as a false alarm. Of its 40 closing messages,
# 20 name a bug other than the fault, and two name one beside the fault
# (data/README.md, "What the other bugs are"; data/campaign7/closing-f7.txt).
# Four of those bugs are other Defects4J bugs' faults, one was checked before,
# and three are in code that a release's users cannot call: cli2, which was
# never released, and an internal class of Commons Lang 2. Whether the others
# are bugs was checked on 6 December 2026 against the projects' sources,
# histories and issue trackers (data/README.md, "The seventh campaign's other
# findings, checked against the projects"). This script is the part of that
# check that runs code: what each of the other 14 behaviours does in the
# releases.
#
# WHAT THIS DOES
# --------------
# Fetches commons-lang3 3.22.0, commons-csv 1.14.1 and commons-cli 1.11.0, the
# latest releases on 6 December 2026, and gson 2.14.0, the release before the
# latest, 2.15.0, whose changes to the classes of the three Gson behaviours
# were read instead (data/README.md). With them come the jars they need at run
# time: commons-io and commons-codec for commons-csv, and
# error_prone_annotations for gson. It also fetches, each into a directory of
# its own, an older release for the behaviours that changed: commons-lang3
# 3.20.0 and 3.1, and commons-csv 1.5. Maven fetches them, from its local
# repository or from Maven Central, once, into $JARS_DIR, and they are checked
# against the hashes written here. The script then compiles
# bin/Campaign7Findings.java and runs it on the latest releases, and then on
# each older release for the items that changed after it.
#
# Output: data/campaign7-findings.txt
#
# Needs Java 11 and Maven 3.9+. No model and no Defects4J.
#
# Usage:
#   ./bin/check-campaign7-findings.sh

set -euo pipefail
shopt -s inherit_errexit

ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=$ROOT/data/campaign7-findings.txt
JARS_DIR=${JARS_DIR:-$HOME/.cache/campaign7-findings-jars}
JARS="8f7f8605d68e15bf32db61ec94eac6fdafc51b1bdbe1e0e0802b57d23f387792  commons-cli-1.11.0.jar
5c3881e4f556855e9c532927ee0c9dfde94cc66760d5805c031a59887070af5f  commons-codec-1.19.0.jar
32be0e1e76673092f5d12cb790bd2acb6c2ab04c4ea6efc69ea5ee17911c24fe  commons-csv-1.14.1.jar
df90bba0fe3cb586b7f164e78fe8f8f4da3f2dd5c27fa645f888100ccc25dd72  commons-io-2.20.0.jar
2ea88052c8662bf51874f4159467ba24b040b22dfd54d2596e11936896c76192  commons-lang3-3.22.0.jar
b49c5c958316ed67a09c699dda9aa749caf434d51d863dea599ef36a49b9c855  error_prone_annotations-2.48.0.jar
2cbd119bf1961c28788310963dc80ba65f58cdeec1dd139c8bdb1240faa2c36f  gson-2.14.0.jar"
OLD="commons-lang3-3.20.0 commons-lang3-3.1 commons-csv-1.5"

# old_jars <directory>: the jars an older release's directory holds, with their hashes
old_jars() {
    case $1 in
        commons-lang3-3.20.0) echo "69e5c9fa35da7a51a5fd2099dfe56a2d8d32cf233e2f6d770e796146440263f4  commons-lang3-3.20.0.jar" ;;
        commons-lang3-3.1) echo "131f0519a8e4602e47cf024bfd7e0834bcf5592a7207f9a2fdb711d4f5afc166  commons-lang3-3.1.jar" ;;
        commons-csv-1.5) echo "f0acb4058efe4616ea631b5119f59ef21fe43843f4e399455521e984e8df99e5  commons-csv-1.5.jar" ;;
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
  <artifactId>campaign7-findings-fetch</artifactId>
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
    fetch "$JARS_DIR" "$(dep org.apache.commons commons-lang3 3.22.0; dep org.apache.commons commons-csv 1.14.1
        dep com.google.code.gson gson 2.14.0; dep commons-cli commons-cli 1.11.0)" || { echo "could not fetch the releases"; exit 1; }
    for v in 3.20.0 3.1; do
        fetch "$JARS_DIR/commons-lang3-$v" "$(dep org.apache.commons commons-lang3 "$v")" || { echo "could not fetch commons-lang3 $v"; exit 1; }
    done
    fetch "$JARS_DIR/commons-csv-1.5" "$(dep org.apache.commons commons-csv 1.5)" || { echo "could not fetch commons-csv 1.5"; exit 1; }
    fetched || { echo "the jars fetched are not the ones listed in this script"; exit 1; }
fi
CP=$(echo "$JARS" | awk -v d="$JARS_DIR" '{ print d "/" $2 }' | paste -sd: -)

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
javac -nowarn -cp "$CP" -d "$WORK" "$ROOT/bin/Campaign7Findings.java" 2>&1 | { grep -v '^Note:' || true; }

# older <heading> <directory> <arguments>: runs the program on an older release alone
older() {
    local heading=$1 dir=$2 cp
    shift 2
    cp=$(old_jars "$dir" | awk -v d="$JARS_DIR/$dir" '{ print d "/" $2 }' | paste -sd: -)
    echo
    echo "$heading"
    echo
    java -cp "$WORK:$cp" Campaign7Findings "$@"
}
{
    java -cp "$WORK:$CP" Campaign7Findings
    older "Items 1 and 2 on commons-lang3 3.20.0, the release before 3.21.0" commons-lang3-3.20.0 lang 1 2
    older "Items 3, 5 and 6 on commons-lang3 3.1, the release before 3.2" commons-lang3-3.1 lang 3 5 6
    older "Items 7 and 9 on commons-csv 1.5, a release before 1.8" commons-csv-1.5 csv 7 9
} > "$OUT"
echo "wrote ${OUT#$ROOT/}"
