#!/bin/bash
# Lays the sheets out flat: paint/bake.sh EXCHANGE PARTS FLAT_FOLDER [sheet...]      every job does one band of a sheet by itself, 16 at a time
H="$(cygpath -m "$(cd "$(dirname "$0")" && pwd)")"; export H B="${W13_BLENDER:-/b/SteamLibrary/steamapps/common/Blender/blender.exe}" E="$1" P="$2" F="$3" N=10; shift 3; S="${*:-engine tender cab}"; mkdir -p "$F/parts"; rm -f "$F"/parts/*.npz
for k in $(seq 0 $((N - 1))); do for s in $S; do echo $s $k; done; done | xargs -P 16 -L 1 bash -c '"$B" -b --factory-startup -P "$H/bake.py" -- "$E" "$P" $0 "$F/parts/$0.$1.npz" $1/$N 2>&1 | grep -i "error\|traceback\|line "'
for s in $S; do python -c "
import sys, numpy as np; F, s, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); d = [dict(np.load(f'{F}/parts/{s}.{k}.npz')) for k in range(n)]; j = {q: np.concatenate([e[q] for e in d]) for q in ('pos', 'nrm', 'part', 'half')}; assert j['part'].shape == (2048, 2048) and j['half'].shape[:2] == (1024, 1024)
np.savez(f'{F}/{s}.npz', names=d[0]['names'], **j); lit = int((j['half'][..., 0] < .999).any(1).sum()); assert lit > 950, 'rows without shading'; print('W13 laid out', s, '%.2f in use' % (j['part'] >= 0).mean(), len(d[0]['names']), 'parts, buried pixels given to the open one', sum(int(e['given']) for e in d), ', shaded rows', lit, 'of 1024')" "$F" $s $N & done; wait; rm -f "$F"/parts/*.npz; rmdir "$F/parts"
