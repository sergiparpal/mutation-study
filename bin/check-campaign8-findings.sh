#!/bin/bash
#
# The behaviours that the eighth campaign's closing messages name and that no
# fix in the pool accounts for, tried on the projects' latest releases.
#
# WHY
# ---
# The eighth campaign counts a test that fails on the faulty code and does not
# pass on the fix as a false alarm. Of its 39 closing messages that name a bug,
# 20 name the fault of another subject of the pool (data/README.md, "What the
# other bugs are"). Whether the behaviours the rest name are bugs was checked
# on 2 December 2026 against the projects' sources, histories and issue
# trackers (data/README.md, "The eighth campaign's other findings, checked
# against the projects"). This script is the part of that check that runs code:
# what each behaviour does in the releases.
#
# WHAT THIS DOES
# --------------
# Fetches commons-lang3 3.22.0, commons-csv 1.14.1 and commons-cli 1.11.0, the
# latest releases on 2 December 2026, with commons-io and commons-codec, which
# commons-csv needs. It also fetches commons-lang3 3.20.0, the release before
# the one in which three of the behaviours changed. Maven fetches them from
# Maven Central, once, into $JARS_DIR, and they are checked against the hashes
# written here. The script then compiles bin/Campaign8Findings.java and runs
# it twice: on the latest releases, and with commons-lang3 3.20.0 in place of
# 3.22.0 for the commons-lang3 items.
#
# Output: data/campaign8-findings.txt
#
# Needs Java 11 and Maven 3.9+. No model and no Defects4J.
#
# Usage:
#   ./bin/check-campaign8-findings.sh

set -euo pipefail
shopt -s inherit_errexit

ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=$ROOT/data/campaign8-findings.txt
JARS_DIR=${JARS_DIR:-$HOME/.cache/campaign8-findings-jars}
OLD_DIR=$JARS_DIR/commons-lang3-3.20.0
JARS="8f7f8605d68e15bf32db61ec94eac6fdafc51b1bdbe1e0e0802b57d23f387792  commons-cli-1.11.0.jar
5c3881e4f556855e9c532927ee0c9dfde94cc66760d5805c031a59887070af5f  commons-codec-1.19.0.jar
32be0e1e76673092f5d12cb790bd2acb6c2ab04c4ea6efc69ea5ee17911c24fe  commons-csv-1.14.1.jar
df90bba0fe3cb586b7f164e78fe8f8f4da3f2dd5c27fa645f888100ccc25dd72  commons-io-2.20.0.jar
2ea88052c8662bf51874f4159467ba24b040b22dfd54d2596e11936896c76192  commons-lang3-3.22.0.jar"
OLD_JAR="69e5c9fa35da7a51a5fd2099dfe56a2d8d32cf233e2f6d770e796146440263f4  commons-lang3-3.20.0.jar"

for c in java javac mvn; do command -v "$c" >/dev/null || { echo "$c not found"; exit 1; }; done

# check <dir> <hashes>: the directory holds exactly the jars listed, with those hashes
check() {
    [ -d "$1" ] || return 1
    (cd "$1" && echo "$2" | sha256sum --check --quiet --strict -) >/dev/null 2>&1 || return 1
    [ "$(find "$1" -maxdepth 1 -name '*.jar' | wc -l)" -eq "$(echo "$2" | wc -l)" ]
}
# fetch <dir> <dependency elements>: copies them, with their runtime dependencies, into dir
fetch() {
    local t
    t=$(mktemp -d) || return 1
    cat > "$t/pom.xml" <<EOF
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>local</groupId>
  <artifactId>campaign8-findings-fetch</artifactId>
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

if ! check "$JARS_DIR" "$JARS" || ! check "$OLD_DIR" "$OLD_JAR"; then
    if [ -d "$JARS_DIR" ] && [ -n "$(ls -A "$JARS_DIR")" ]; then
        echo "$JARS_DIR holds something other than the jars listed in this script"; exit 1
    fi
    echo "fetching the releases into $JARS_DIR"
    fetch "$JARS_DIR" "$(dep org.apache.commons commons-lang3 3.22.0; dep org.apache.commons commons-csv 1.14.1; dep commons-cli commons-cli 1.11.0)" \
        || { echo "could not fetch the releases"; exit 1; }
    fetch "$OLD_DIR" "$(dep org.apache.commons commons-lang3 3.20.0)" || { echo "could not fetch commons-lang3 3.20.0"; exit 1; }
    check "$JARS_DIR" "$JARS" && check "$OLD_DIR" "$OLD_JAR" || { echo "the jars fetched are not the ones listed in this script"; exit 1; }
fi
CP=$(echo "$JARS" | awk -v d="$JARS_DIR" '{ print d "/" $2 }' | paste -sd: -)
CP_OLD=$(echo "$JARS" | grep -v commons-lang3 | awk -v d="$JARS_DIR" '{ print d "/" $2 }' | paste -sd: -):$OLD_DIR/commons-lang3-3.20.0.jar

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
javac -nowarn -cp "$CP" -d "$WORK" "$ROOT/bin/Campaign8Findings.java" 2>&1 | { grep -v '^Note:' || true; }
{
    java -cp "$WORK:$CP" Campaign8Findings
    echo
    echo "The commons-lang3 items on the release before 3.21.0"
    echo
    java -cp "$WORK:$CP_OLD" Campaign8Findings lang
} > "$OUT"
echo "wrote ${OUT#$ROOT/}"
