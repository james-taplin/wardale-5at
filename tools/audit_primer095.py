"""Protect the complete 0.9.4 asset/config baseline except the named primer graph."""
from pathlib import Path
import collections, hashlib, json, sys
ROOT=Path(__file__).resolve().parents[1]
# Reuse the proven read-only bundle canonicalizer without invoking its CLI checks.
source=(ROOT/'tools/audit_builtin094.py').read_text()
source=source[:source.index('b=Bundle(a.baseline)')]
sys.argv=['audit',str(ROOT/'build_out/release094_builtin_panels/Wardale 5AT/ccl_bundle'),
          str(ROOT/'build_out/release095_physical_primer/Wardale 5AT/ccl_bundle'),'--out',str(ROOT/'build_out/release095_physical_primer/checks/preservation.json')]
exec(compile(source,'audit_builtin094_helpers','exec'))
baseline=Bundle(a.baseline);candidate=Bundle(a.candidate)
expected={'fiveATPrimeConstants','fiveATPrimePress','fiveATPrimeLoad','fiveATPrimeChargeScale','fiveATPrimeChargeAvailable',
          'fiveATPrimePowered','fiveATPrimeAdmitted','fiveATPrimeFuelAvailable','fiveATPrimeFuel','fiveATPrimeIgnition'}
def new_go(bundle,i):
 if not i:return False
 d=bundle.tree(i)
 if d['m_Name'] not in expected:return False
 t=bundle.tree(next(c for c in bundle.comps(i) if bundle.objects[c].type.name=='Transform'))
 return bundle.tree(bundle.goid(t['m_Father']['m_PathID']))['m_Name']=='[sim]'
def inventory(bundle,kind):
 rows=collections.Counter()
 if not hasattr(bundle,'audit_rows'):bundle.audit_rows={}
 bundle.audit_rows[kind]={}
 for o in bundle.env.objects:
  if o.type.name!=kind:continue
  d=bundle.tree(o.path_id);go=o.path_id if kind=='GameObject' else bundle.goid(o.path_id)
  if go and new_go(bundle,go):continue
  d=dict(d)
  if kind=='Transform':
   d['m_Children']=[p for p in d['m_Children'] if not new_go(bundle,bundle.goid(p['m_PathID']))]
  if kind=='MonoBehaviour':
   cls=bundle.tree(d['m_Script']['m_PathID'])['m_ClassName']
   if cls=='CustomCarPack':d.pop('Version',None)
   if cls=='SimConnectionsDefinitionProxy':
    d['executionOrder']=[p for p in d['executionOrder'] if not new_go(bundle,bundle.goid(p['m_PathID']))]
    d['portReferenceConnections']=[r for r in d['portReferenceConnections']
      if not r['portReferenceId'].startswith('fiveATPrime') and r['portReferenceId']!='fiveATPowerSum.P4']
    d['portReferenceConnectionsJson']=json.dumps([r for r in json.loads(d['portReferenceConnectionsJson'])
      if not r['portReferenceId'].startswith('fiveATPrime') and r['portReferenceId']!='fiveATPowerSum.P4'],sort_keys=True)
   if cls=='MultiplePortSumDefinitionProxy' and d.get('ID')=='fiveATPowerSum':
    d['inputs']=[r for r in d['inputs'] if r['ID']!='P4']
    d['_jsonIn']=json.dumps([r for r in json.loads(d['_jsonIn']) if r['ID']!='P4'],sort_keys=True)
  if kind=='Mesh' and re.fullmatch(r'damage_mesh_[0-9a-f]{32}',d.get('m_Name','')):d['m_Name']='damage_mesh_generated_GUID'
  if kind=='Texture2D':
   d={k:d.get(k) for k in ['m_Name','m_Width','m_Height','m_TextureFormat','m_ColorSpace','m_MipCount']}
   d['image']=sha(o.read().get_image_data())
  normalized=bundle.norm(d);key=digest(normalized);rows[key]+=1
  bundle.audit_rows[kind][key]={'name':bundle.identity(o.path_id),'data':normalized}
 return rows
details={}
for kind in ['GameObject','Mesh','Texture2D','AnimationClip','AnimatorController','Animator','Transform','MeshFilter','MeshRenderer','Material',
             'MonoBehaviour','BoxCollider','MeshCollider','SphereCollider','CapsuleCollider','Light']:
 old,new=inventory(baseline,kind),inventory(candidate,kind)
 check(old==new,kind+' complete protected baseline unchanged')
 details[kind]={'removed':sum((old-new).values()),'added':sum((new-old).values()),'protected_count':sum(old.values())}
 if old!=new:
  details[kind]['removed_records']=[baseline.audit_rows[kind][key] for key in old-new]
  details[kind]['added_records']=[candidate.audit_rows[kind][key] for key in new-old]
new_ids=set();refs=[];connection_rows=[];sum_def=None
for o in candidate.env.objects:
 if o.type.name!='MonoBehaviour':continue
 d=candidate.tree(o.path_id);cls=candidate.tree(d['m_Script']['m_PathID'])['m_ClassName']
 if d.get('ID','').startswith('fiveATPrime'):new_ids.add(d['ID'])
 if cls=='SimConnectionsDefinitionProxy':
  rows=json.loads(d['portReferenceConnectionsJson'])
  if any(r['portReferenceId'].startswith('fiveATPrime') for r in rows):refs=rows;connection_rows=d['executionOrder']
 if d.get('ID')=='fiveATPowerSum':sum_def=d
check(new_ids==expected,'exactly ten approved native primer/load definitions')
refmap={r['portReferenceId']:r['portId'] for r in refs}
for name,port in {'fiveATPrimePress.INPUT':'firebox.IGNITION_EXT_IN','fiveATPrimeAdmitted.B':'fiveATOilSupply.MASTER',
                  'fiveATPrimeFuel.COAL_CONSUMPTION':'tenderCoal.CONSUME_EXT_IN',
                  'fiveATPrimeFuel.FIREBOX_COAL_CONTROL':'firebox.COAL_CONTROL_EXT_IN',
                  'fiveATPrimeFuel.FIREBOX_COAL_CAPACITY':'firebox.COAL_CAPACITY',
                  'fiveATPrimeIgnition.FIREBOX_COAL_CONTROL':'firebox.IGNITION_EXT_IN',
                  'fiveATPrimeIgnition.COAL_AMOUNT':'fiveATPrimeAdmitted.MUL_OUT',
                  'fiveATPowerSum.P4':'fiveATPrimeLoad.OUT'}.items():check(refmap.get(name)==port,'exported binding '+name)
check(len(sum_def['inputs'])==5 and sum_def['inputs'][-1]['ID']=='P4','one extra electrical demand in original native sum')
order=[candidate.tree(p['m_PathID']).get('ID') for p in connection_rows]
check(all(order.index(x)<order.index('firebox') for x in expected),'all primer definitions execute before native firebox')
check(order.index('fiveATPrimePress')<order.index('fiveATPrimeLoad')<order.index('fiveATPrimeFuel')<order.index('fiveATPrimeIgnition'),
      'request/load snapshot precedes resource transfer and authorization')
for o in candidate.env.objects:
 if o.type.name=='MonoBehaviour':
  d=candidate.tree(o.path_id)
  if d.get('ID') in ['fiveATPrimeFuel','fiveATPrimeIgnition']:
   check(d['MaxSteamConsumption']==0 and d['SmoothTime']==0 and d['MaxWorkingPressure']==5,'cold immediate native transfer '+d['ID'])
  if d.get('ID')=='fiveATPrimeLoad':check(d['Multiplier']==150 and d['Offset']==0,'explicit 150 W momentary load')
oldpack=a.baseline.parent;newpack=a.candidate.parent
olddata={p.relative_to(oldpack).as_posix():sha(p.read_bytes()) for p in (oldpack/'BuiltinPaints').rglob('*') if p.is_file()}
newdata={p.relative_to(newpack).as_posix():sha(p.read_bytes()) for p in (newpack/'BuiltinPaints').rglob('*') if p.is_file()}
check(olddata==newdata,'all 24 built-in skin data files byte-identical')
info=json.loads((newpack/'Info.json').read_text())
check(info['Version']=='0.9.5' and info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'],'version and unchanged dependencies')
report={'baseline_sha256':sha(a.baseline.read_bytes()),'candidate_sha256':sha(a.candidate.read_bytes()),'checks':len(checks),
        'failures':sum(not x['passed'] for x in checks),'results':checks,'details':details,
        'allowed_changes':'Ten named native definitions, their reference/order additions, PowerSum.P4, pack version; random damage-mesh GUID labels normalized with full geometry retained.'}
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2));sys.exit(bool(report['failures']))
