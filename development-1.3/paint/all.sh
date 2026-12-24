#!/bin/bash
# Paints every sheet in every finish, four at a time: paint/all.sh FLAT_FOLDER OUT_FOLDER [finish...]
H="$(cygpath -m "$(cd "$(dirname "$0")" && pwd)")"; F="$1"; O="$2"; shift 2; for f in "${@:-DVRT DVRT_New Null}"; do for q in $f; do for s in engine tender cab; do echo "$s $q"; done; done; done | xargs -P 4 -L 1 bash -c 'python "$2/paint.py" $4 $5 "$1" "$3/$5" 2>&1 | tail -3' _ "$F" "$H" "$O"
