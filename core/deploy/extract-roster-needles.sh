#!/usr/bin/env bash
# extract-roster-needles.sh — entry point that regenerates the PII protection list
# from the people roster, the Person records and the Organization records. It writes
# nothing itself: the list's one writer is core/deploy/generate-protection-needles.py,
# which tags every person's name with its owning organization and a confidence.
# Without a roster the names come from the Person records alone.
#
# A needle hit blocks the commit wherever the PII pre-commit hook
# (core/hooks/git-pre-commit-pii.sh) is installed, at every setting of its mode
# dial. The dial (git-pre-commit-pii.mode: enforce, warn or off) governs only a
# needle list that is missing or holds no entry: enforce blocks, warn warns and
# proceeds, off is silent.
#
# A name added since the last run is not yet a needle: re-run after any roster edit
# (TE-1 in people-coverage-graph.md runs the generator on a roster touch) and after
# you add a Person page or change a name, an alias or an owner key on one. When names
# wait for the operator's answer the generator ends with exit 2 and writes nothing; it
# says what to do. Read-only against the roster and the Person records. Bash 3.2-safe.
set -euo pipefail
[ "$#" -eq 0 ] || { echo "extract-roster-needles: takes no arguments" >&2; exit 2; }
_here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$_here/lib-instance-path.sh"
ROSTER="$(pmo_people_roster)"
if [ ! -f "$ROSTER" ]; then
  echo "extract-roster-needles: no roster at $ROSTER — the names come from Person records alone." >&2
fi
exec /usr/bin/env python3 "$_here/generate-protection-needles.py" --apply
