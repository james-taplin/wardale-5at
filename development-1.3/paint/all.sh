#!/bin/bash
# Paints every sheet in every finish, four at a time, then the two old-paint detail pictures, and renews ModData/BuiltinPaints: paint/all.sh FLAT_FOLDER OUT_FOLDER [finish...]
# DVRT New is not painted here: it is the SOL black skin, brought over by paint/adopt.py.
H="$(cygpath -m "$(cd "$(dirname "$0")" && pwd)")"; F="$1"; O="$2"; shift 2; for f in "${@:-DVRT Relic Relic_Rusty Null}"; do for q in $f; do for s in engine tender cab; do echo "$s $q"; done; done; done | xargs -P 4 -L 1 bash -c 'python "$2/paint.py" $4 $5 "$1" "$3/$5" 2>&1 | tail -3' _ "$F" "$H" "$O"
python "$H/detail.py" "$O"
[ -e "$O/Null/5AT_tender_normal.png" ] && [ -e "$O/DVRT_New/5AT_tender_normal.png" ] && python "$H/ship.py" "$O"
