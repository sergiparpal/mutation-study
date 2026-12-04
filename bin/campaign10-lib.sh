# Tenth campaign: what its generator, measurement and mutation measurement
# share (data/campaign10/PROTOCOL.md). Sourced, not run.
#
# It is bin/campaign8-lib.sh, which it sources unchanged, as
# bin/campaign9-lib.sh does: the third campaign's bin/campaign3-lib.sh, which
# stages, compiles and runs a suite, and the check of the environment the
# seventh campaign added. A script refuses to start on a Java other than 11,
# and the generator, outside a dry run, on a CLI other than 2.1.316. The sixth
# campaign's scripts, from which the tenth's are derived, sourced
# bin/campaign3-lib.sh alone; the check changes nothing a run is given or
# measured with.
#
# As for bin/campaign3-lib.sh, SUBJECT_ROOTS and MINING are read when this file
# is sourced, so set them first.

. "$(dirname "${BASH_SOURCE[0]}")/campaign8-lib.sh"

# c10_check_env [cli]: bin/campaign8-lib.sh's check, under this campaign's name
c10_check_env() { c8_check_env "$@"; }
