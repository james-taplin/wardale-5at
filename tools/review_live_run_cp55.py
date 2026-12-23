"""Read-only latest-session summary; preserve logs before the next launch."""
from pathlib import Path
from collections import Counter
from datetime import datetime
import hashlib,json,re,statistics
R=Path(__file__).resolve().parents[1]
paths={'player':Path('C:/Users/USER/AppData/LocalLow/Altfuture/Derail Valley/Player.log'),
       'perf':Path('B:/SteamLibrary/steamapps/common/Derail Valley/perfprobe.log'),
       'state':Path('B:/SteamLibrary/steamapps/common/Derail Valley/Mods/DVStateProbe/DVStateProbe.log')}
data={k:p.read_bytes() for k,p in paths.items()}
lines={k:v.decode('utf-8-sig',errors='replace').splitlines() for k,v in data.items()}
perf=lines['perf'];start=max(i for i,l in enumerate(perf) if '| SESSION |' in l);perf=perf[start:]
out=R/'reference/cp55_live_run_20261012_232847';out.mkdir(parents=True,exist_ok=True)
for k,raw in data.items():
 (out/(paths[k].name if k!='perf' else 'perfprobe-all-sessions.log')).write_bytes(raw)
(out/'perfprobe-latest-session.log').write_text('\n'.join(perf)+'\n',encoding='utf-8')
def fields(line):return dict(re.findall(r'([A-Za-z][\w]*)=([^\s|]+)',line))
world=[(l,fields(l)) for l in perf if '| MEM ' in l and 'ctx=world ' in l]
def perf_stats(rows):
 fps=[float(d['fps']) for l,d in rows];duration=sum(float(d['win'][:-1]) for l,d in rows);frames=sum(int(d['frames']) for l,d in rows)
 return dict(windows=len(rows),sampledSeconds=duration,frames=frames,weightedFps=frames/duration,minWindowFps=min(fps),medianWindowFps=statistics.median(fps),maxWindowFps=max(fps),p10WindowFps=sorted(fps)[int(len(fps)*.1)],p90WindowFps=sorted(fps)[int(len(fps)*.9)],unityMemoryRangeMB=[min(int(d['unity'][:-2]) for l,d in rows),max(int(d['unity'][:-2]) for l,d in rows)])
summary={'sources':{k:dict(path=str(paths[k]),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw)) for k,raw in data.items()},'sessionStart':perf[0],'perfSummary':next(l for l in perf if '| MEMSUM ' in l),'world':perf_stats(world),'after5ATTracked':perf_stats([(l,d) for l,d in world if l[:19]>='2026-10-12 23:33:14'])}
gc=[(l,float(re.search(r'ms=([\d.]+)',l).group(1))) for l in perf if '| GCHIT ' in l]
summary['gcHitches']={'count':len(gc),'medianMs':statistics.median(x for l,x in gc),'maxMs':max(x for l,x in gc),'worst':sorted(gc,key=lambda row:row[1],reverse=True)[:4]}
player=lines['player'];errors=Counter(l for l in player if '[Error]' in l or '[Warning]' in l)
summary['playerErrorWarningCounts']=dict(errors)
summary['exceptionBlocks']=[dict(line=i+1,text='\n'.join(player[max(0,i-1):i+12])) for i,l in enumerate(player) if re.search(r'^(?:\w+Exception\b|10/12/2026 .*\|Fatal\|)',l) or 'System.InvalidOperationException:' in l]
summary['fiveATLoading']=[dict(line=i+1,text=l) for i,l in enumerate(player) if ('[PROTO5AT]' in l or 'car type PROTO5AT' in l or 'prefab for PROTO5AT' in l)]
state=lines['state'];tags=Counter(l.split(' | ')[2] for l in state if len(l.split(' | '))>=3)
summary['stateEventTypes']=dict(tags)
summary['fiveATHealth']={}
for name in ['PROTO5AT','PROTO5AT_tender']:
 rows=[(i+1,l,fields(l)) for i,l in enumerate(state) if 'livery='+name+' ' in l and '| HS ' in l]
 samples=[(n,l,d) for n,l,d in rows if 'speedKmh' in d]
 changed=[(n,l,d) for n,l,d in samples if d.get('body','').split('/')[0]!='8000']
 derailed=[(n,l,d) for n,l,d in samples if d.get('derailed')=='1']
 before=[(n,l,d) for n,l,d in samples if not changed or n<changed[0][0]]
 summary['fiveATHealth'][name]=dict(rows=len(rows),first=rows[0][:2],last=rows[-1][:2],peakSampledKmh=max(float(d['speedKmh']) for n,l,d in samples),firstBodyLoss=changed[0][:2] if changed else None,firstDerailed=derailed[0][:2] if derailed else None,preDamageRows=len(before),preDamageMaxStress=float(max((float(d.get('peakStress','0')) for n,l,d in before),default=0)),preDamageMaxBuildup=float(max((float(d.get('peakBuildup','0')) for n,l,d in before),default=0)),maxCallbackFailures=max(int(d.get('callbackFailures','0')) for n,l,d in rows))
summary['stateCallbackFailures']=[dict(line=i+1,text=l) for i,l in enumerate(state) if 'callbackFailures=' in l and int(fields(l).get('callbackFailures','0'))>0]
summary['stateSuspiciousSkins']=dict(Counter(re.search(r'livery=([^ ]+)',l).group(1) if re.search(r'livery=([^ ]+)',l) else 'unknown' for l in state if 'SKIN SetAppliedCarSkin suspicious' in l))
summary['stateSuspiciousSaveEntries']=dict(Counter(re.search(r'livery=([^ ]+)',l).group(1) if re.search(r'livery=([^ ]+)',l) else 'unknown' for l in state if 'CCL AugmentCarSaveData suspicious' in l))
summary['genericWarningCounts']={phrase:sum(phrase in l for l in player) for phrase in ["Material doesn't have a texture property '_MainTex'","GameObjects can not be made active when they are being destroyed","logicCar not set","PortParticleUpdateDefinition isn't initialized properly","async texture load: failed"]}
summary['playerLastLocoBeforeAudioException']=next((l for l in reversed(player[:13872]) if 'as Player\'s last loco' in l),None)
summary['steadyGcHitches']={'count':sum(l[:19]>='2026-10-12 23:33:14' for l,x in gc),'rangeMs':[min(x for l,x in gc if l[:19]>='2026-10-12 23:33:14'),max(x for l,x in gc if l[:19]>='2026-10-12 23:33:14')]}
summary['stateFailureLines']=[dict(line=i+1,text=l) for i,l in enumerate(state) if re.search(r'EXCEPTION|THREW|ERROR|FAIL|Exception',l)]
(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k not in ['playerErrorWarningCounts','stateEventTypes']},indent=2))
print('Error/warning totals:',sum(errors.values()),'distinct',len(errors));print(json.dumps(errors.most_common(10),indent=2));print('State event types:',dict(tags))
