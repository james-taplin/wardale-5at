"""Reads W13Walk's rays: where the solid shape differs from what is seen by more than LIMIT metres. python walk.py FILE [LIMIT]"""
import sys, collections
lim = float(sys.argv[2]) if len(sys.argv) > 2 else .06; G = collections.defaultdict(list); n = 0
for l in open(sys.argv[1]):
    if l[0] == '#': print(l.strip()); continue
    k, x, y, z, s, w, sn, wn = l.rstrip('\n').split('\t'); n += 1
    if s == '-' and w == '-': continue
    if s == '-': G[k, 'invisible solid', '', wn].append((0, float(x), float(z), float(y))); continue
    if w == '-': G[k, 'seen, not solid', sn, ''].append((0, float(x), float(z), float(y))); continue
    d = float(w) - float(s)
    if abs(d) > lim: G[k, 'sink into' if d > 0 else 'held off', sn, wn].append((abs(d), float(x), float(z), float(y)))
for k, v in sorted(G.items(), key=lambda q: -len(q[1])):
    if len(v) < 4: continue
    print(f"{k[0]:5}{k[1]:16} rays {len(v):4} up to {max(q[0] for q in v):.2f}  x {min(q[1] for q in v):.2f}..{max(q[1] for q in v):.2f} z {min(q[2] for q in v):.2f}..{max(q[2] for q in v):.2f}  {k[2]} | {k[3]}")
