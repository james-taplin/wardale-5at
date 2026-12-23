"""Preserve the reported session and summarise evidence without changing mods."""
from pathlib import Path
from collections import Counter
import hashlib,json,re,statistics,sys
ROOT=Path(__file__).resolve().parents[1]
OUT=(ROOT/(sys.argv[1] if len(sys.argv)>1 else 'reference/cp83_live098_ejection_20261018')).resolve()
assert OUT.is_relative_to((ROOT/'reference').resolve())
OUT.mkdir(parents=True,exist_ok=True)
player=Path('C:/Users/USER/AppData/LocalLow/Altfuture/Derail Valley/Player.log')
perf=Path('B:/SteamLibrary/steamapps/common/Derail Valley/perfprobe.log')
praw,fraw=player.read_bytes(),perf.read_bytes()
pl=praw.decode('utf-8-sig',errors='replace').splitlines()
allperf=fraw.decode('utf-8-sig',errors='replace').splitlines()
start=max(i for i,l in enumerate(allperf) if '| SESSION |' in l)
fl=allperf[start:]
(OUT/'Player.log').write_bytes(praw)
(OUT/'perfprobe-latest-session.log').write_text('\n'.join(fl)+'\n',encoding='utf-8')
def fields(l):return dict(re.findall(r'([A-Za-z][\w]*)=([^\s|]+)',l))
world=[(l,fields(l)) for l in fl if '| MEM ' in l and 'ctx=world ' in l]
duration=sum(float(d['win'].rstrip('s')) for l,d in world)
frames=sum(int(d['frames']) for l,d in world)
gchit=[(l,float(re.search(r'ms=([\d.]+)',l)[1])) for l in fl if '| GCHIT ' in l and 'ctx=world ' in l]
gc,nogc=0,0
for l,d in world:
 m=re.search(r'hitch>=50ms: gc=(\d+) nogc=(\d+)',l)
 if m:gc+=int(m[1]);nogc+=int(m[2])
errors=Counter(l for l in pl if '[Error]' in l or '[Warning]' in l)
report=dict(sources={str(path):dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) for path,raw in [(player,praw),(perf,fraw)]},
 session=fl[0],mode=[l for l in fl if '| MODE ' in l],world_enter=[l for l in fl if '| WORLD ' in l],
 world=dict(windows=len(world),sampled_seconds=duration,frames=frames,weighted_fps=frames/duration,
  min_window_fps=min(float(d['fps']) for l,d in world),median_window_fps=statistics.median(float(d['fps']) for l,d in world),
  max_window_fps=max(float(d['fps']) for l,d in world),hitches_at_least_50ms=dict(gc=gc,nogc=nogc),
  worst_gc_frames=[dict(line=l,ms=ms) for l,ms in sorted(gchit,key=lambda x:x[1],reverse=True)[:10]],
  slowest_windows=sorted((l for l,d in world),key=lambda l:float(fields(l)['fps']))[:8]),
 session_summary=[l for l in fl if '| MEMSUM ' in l],
 errors=dict(errors),generic_maintex_warnings=sum("Material doesn't have a texture property '_MainTex'" in l for l in pl),
 exceptions=[dict(line=i+1,text='\n'.join(pl[max(0,i-1):i+10])) for i,l in enumerate(pl) if re.search(r'^\w+Exception\b',l) or '[Exception]' in l or '[Error] Error in ' in l],
 fiveat_events=[dict(line=i+1,text=l) for i,l in enumerate(pl) if ('[PROTO5AT]' in l or 'Player entering car' in l or 'Player exiting car' in l or '[MultiCylinderChuffFix]' in l or 'Loco Sound Pitch: PROTO5AT' in l)],
 boundaries=['Inspect this session mode: mode 1 has no loop attribution; mode 2 has aggregate frame-loop attribution but no individual scripts unless timed_scripts is nonzero','Player car entry/exit lines have no wall clock time and cannot identify the two ejections precisely','No player capsule pose or collision/carry trace exists in these logs','No captured audio supplied'])
(OUT/'log-summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:report[k] for k in ['session','mode','world_enter','world','session_summary','generic_maintex_warnings','exceptions']},indent=2))
print('Top errors',errors.most_common(6))
