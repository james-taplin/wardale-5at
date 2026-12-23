"""Compare ladder/audio candidate to momentary-whistle candidate.

Only the normal/damaged whistle's input component and two spring fields may
change, plus one required native proxy MonoScript. All other serialized data,
stream payloads and nonbundle files remain exact. Preload indices/order are
packaging metadata; named exports and referenced asset sets remain protected.
"""
from pathlib import Path
import collections, json, math
ROOT=Path(__file__).resolve().parents[1]
s=(ROOT/'tools/audit_exhaust_repair098.py').read_text()
exec(compile(s[:s.index('before, after = StrictBundle(')],'strict_asset_helpers','exec'))
old_identity=StrictBundle.identity
old_norm=StrictBundle.norm
def norm(self,value):
    # UnityPy exposes serialized key/value pairs as tuples. Normalize their
    # nested PPtrs too; resource relocation IDs are not material changes.
    if isinstance(value,tuple):return [self.norm(v) for v in value]
    return old_norm(self,value)
StrictBundle.norm=norm
def identity(self,i):
    if i and self.objects[i].type.name=='MonoBehaviour':
        d=self.tree(i);g=self.goid(i);cls=self.tree(d['m_Script']['m_PathID'])['m_ClassName']
        if g and self.tree(g)['m_Name']=='Control whistle' and cls in ('MouseScrollKeyboardInputProxy','PhysicsTorqueKeyboardInputProxy'):
            return 'MonoBehaviour:declared_whistle_input@'+self.pathgo(g)
    return old_identity(self,i)
StrictBundle.identity=identity
before,after=StrictBundle(a.baseline),StrictBundle(a.candidate)
seen=set();counts=collections.Counter()
def stable(b,o):
    d=raw_stable(b,o);g=b.goid(o.path_id)
    if o.type.name=='MonoBehaviour' and g and b.tree(g)['m_Name']=='Control whistle':
        cls=b.tree(d['m_Script']['m_PathID'])['m_ClassName'];new=b is after
        if cls=='LeverProxy':
            valid=math.isclose(d['jointSpring'],.05 if new else 15,rel_tol=1e-6) and math.isclose(d['jointDamper'],.005 if new else .1,rel_tol=1e-6)
            key=(new,o.path_id)
            if key not in seen: record(valid,'exact declared whistle spring/damper '+b.pathgo(g));seen.add(key);counts[('spring',new)]+=1
            d['jointSpring']='declared return spring';d['jointDamper']='declared return damper'
        if cls in ('MouseScrollKeyboardInputProxy','PhysicsTorqueKeyboardInputProxy'):
            valid=cls==('PhysicsTorqueKeyboardInputProxy' if new else 'MouseScrollKeyboardInputProxy')
            action=d.pop('applyAction' if new else 'scrollAction')
            valid &= action=={'name':'HornIncremental','flip':0} and json.loads(d['_json'])=={'name':'HornIncremental','flip':False}
            if new: valid &= d.pop('forceVector')=={'x':-12.0,'y':0.0,'z':0.0}
            else: valid &= d.pop('onlyScrollOnce')==0
            key=(new,o.path_id)
            if key not in seen: record(valid,'exact momentary whistle key mapping '+b.pathgo(g));seen.add(key);counts[('input',new)]+=1
            d['_json']='validated HornIncremental action';d['m_Script']='declared native whistle input'
    return b.norm(d)
def extra_script(b,o):
    return o.type.name=='MonoScript' and b.tree(o.path_id).get('m_ClassName')=='PhysicsTorqueKeyboardInputProxy'
for b,new in [(before,False),(after,True)]:
    extras=[o for o in b.env.objects if extra_script(b,o)]
    record(len(extras)==(1 if new else 0),'only expected new native torque proxy script '+str(new))
    if extras:
        t=b.tree(extras[0].path_id)
        record(t['m_Namespace']=='CCL.Types.Proxies.Controls' and t['m_AssemblyName']=='CCL.Types.dll','new script is the existing CCL native-input proxy')
    counts_types=collections.Counter(o.type.name for o in b.env.objects if not extra_script(b,o))
    if new:record(counts_types==old_counts,'all other serialized type counts exact')
    else:old_counts=counts_types
kinds={o.type.name for o in before.env.objects}|{o.type.name for o in after.env.objects}
for kind in sorted(kinds-{'AssetBundle'}):
    def inv(b): return collections.Counter(digest(stable(b,o)) for o in b.env.objects if o.type.name==kind and not extra_script(b,o))
    l,r=inv(before),inv(after)
    record(l==r,'complete protected content exact: '+kind,removed=sum((l-r).values()),added=sum((r-l).values()))
record(all(counts[(what,new)]==2 for what in ('spring','input') for new in (False,True)),'only normal and damaged whistle input/spec pairs changed')
def metadata(b):
    d=b.tree(next(o.path_id for o in b.env.objects if o.type.name=='AssetBundle'))
    refs={digest(b.norm(p)) for p in d['m_PreloadTable'] if not (not p['m_FileID'] and p['m_PathID'] and extra_script(b,b.objects[p['m_PathID']]))}
    return {'name':d['m_Name'],'deps':d['m_Dependencies'],'exports':{k:b.norm(v['asset']) for k,v in d['m_Container']},'main':b.norm(d['m_MainAsset']['asset']),'preload_asset_set':sorted(refs)}
record(metadata(before)==metadata(after),'named exports dependencies and complete preload asset set exact apart from declared new input script')
old_files={p.relative_to(a.baseline.parent).as_posix():p for p in a.baseline.parent.rglob('*') if p.is_file()}
new_files={p.relative_to(a.candidate.parent).as_posix():p for p in a.candidate.parent.rglob('*') if p.is_file()}
record(set(old_files)==set(new_files),'all payload paths retained')
generated={'ccl_bundle','ccl_bundle.manifest','Wardale 5AT','Wardale 5AT.manifest'}
for name in sorted(set(old_files)&set(new_files)-generated):record(old_files[name].read_bytes()==new_files[name].read_bytes(),'exact unchanged payload '+name)
report={'baseline':str(a.baseline),'candidate':str(a.candidate),'checks':len(results),'failures':sum(not r['passed'] for r in results),'candidate_sha256':sha(a.candidate.read_bytes()),'limits':'Full serialized objects and streamed resources protected except the explicitly checked two whistle pairs/new input script. Preload physical order/indices and generated build manifests are packaging metadata. Not a gameplay acceptance result.','results':results}
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('checks','failures','candidate_sha256')},indent=2))
for row in results:
    if not row['passed']:print(json.dumps(row))
sys.exit(bool(report['failures']))
