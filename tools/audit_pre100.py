"""Read-only 1.0-pre export checks against frozen 0.9.9. No live-game claim."""
from pathlib import Path
import collections,copy,json,re,sys
ROOT=Path(__file__).resolve().parents[1]
s=(ROOT/'tools/audit_exhaust_repair098.py').read_text()
exec(compile(s[:s.index('before, after = StrictBundle(')],'asset_helpers','exec'))
old_norm=StrictBundle.norm
def norm(self,value):
    if isinstance(value,tuple):return [self.norm(v) for v in value]
    return old_norm(self,value)
StrictBundle.norm=norm
before,after=StrictBundle(a.baseline),StrictBundle(a.candidate)

def stable(b,o):return b.norm(raw_stable(b,o))
def inventory(b,kind,predicate=lambda b,o:True):
    return collections.Counter(digest(stable(b,o)) for o in b.env.objects if o.type.name==kind and predicate(b,o))
def compare(kind,predicate=lambda b,o:True):
    l,r=inventory(before,kind,predicate),inventory(after,kind,predicate)
    record(l==r,'protected '+kind,removed=sum((l-r).values()),added=sum((r-l).values()))
for kind in ['AnimationClip','AnimatorController','Animator','Light','MeshCollider','SphereCollider','CapsuleCollider']:
    compare(kind)
compare('Texture2D',lambda b,o:b.tree(o.path_id).get('m_Name','').startswith('5AT_'))
# All original physical boxes remain exact; the only extra box is a water trigger.
l,r=inventory(before,'BoxCollider'),inventory(after,'BoxCollider')
record(not (l-r) and sum((r-l).values())==1,'all existing BoxColliders exact; one new tender water trigger',removed=sum((l-r).values()),added=sum((r-l).values()))
# Protect every named original model mesh except the revised instrument plaque
# triangle list and superseded TextMesh plaque quads. Damage geometry is derived.
def protected_mesh(b,o):
    n=b.tree(o.path_id).get('m_Name','')
    return not (n.startswith('damage_mesh_') or n.startswith('burner_plaque_') or n in {'cab_instrument_art_model_polish_burner_labels','cab_instrument_art_model_polish_cab_labels100'})
compare('Mesh',protected_mesh)
def mesh_named(b,name):
    return next(raw_stable(b,o) for o in b.env.objects if o.type.name=='Mesh' and b.tree(o.path_id).get('m_Name')==name)
x=mesh_named(before,'cab_instrument_art_model_polish_burner_labels')
y=mesh_named(after,'cab_instrument_art_model_polish_cab_labels100')
record(len(x['m_IndexBuffer'])-len(y['m_IndexBuffer'])==12,'only the superseded FEED PUMP quad removed from existing instrument atlas mesh')
for key in x.keys()-{'m_Name','m_IndexBuffer','m_SubMeshes'}:
    record(before.norm(x[key])==after.norm(y[key]),'instrument mesh field retained '+key)

# Native simulation and controls are unchanged; all old component instances must
# remain, except label references/damage object lists/version metadata.
classes=['SimConnectionsDefinitionProxy','ConfigurablePortsDefinitionProxy','BoilerDefinitionProxy','PortValueMultiplierDefinitionProxy','LeverProxy','PhysicsTorqueKeyboardInputProxy','MouseScrollKeyboardInputProxy','ButtonProxy','BrakeCylinderReleaseButtonFeederProxy','TrainBrakeFeederProxy','IndependentBrakeFeederProxy','IndicatorGaugeReaderProxy','IndicatorSliderProxy','Ladder','LadderProxy']
for cls in classes:
    def filtered(b,o):
        t=b.tree(o.path_id)
        return b.tree(t['m_Script']['m_PathID']).get('m_ClassName')==cls
    l,r=inventory(before,'MonoBehaviour',filtered),inventory(after,'MonoBehaviour',filtered)
    if l or r:record(l==r,'unchanged native '+cls,baseline=sum(l.values()),candidate=sum(r.values()))
# Fan and burner motor audio have deliberately retained exact streamed payloads.
for name in ['5AT_draught_fan','5AT_starting_burner']:
    def audio_named(b,o):return b.tree(o.path_id).get('m_Name')==name
    l,r=inventory(before,'AudioClip',audio_named),inventory(after,'AudioClip',audio_named)
    record(l==r and bool(l),'protected accepted audio '+name,baseline=sum(l.values()),candidate=sum(r.values()))
info=json.loads((a.candidate.parent/'Info.json').read_text(encoding='utf-8-sig'))
record(info['Version']=='1.0-pre' and info['Requirements']==['DVCustomCarLoader','DVCustomLicenses'],'1.0-pre manifest and unchanged requirements')
record((a.baseline.parent/'Wardale5ATPaints.dll').read_bytes()==(a.candidate.parent/'Wardale5ATPaints.dll').read_bytes(),'existing runtime DLL byte-identical')
for p in (a.baseline.parent/'BuiltinPaints').rglob('*'):
    if p.is_file():record(p.read_bytes()==(a.candidate.parent/p.relative_to(a.baseline.parent)).read_bytes(),'retained built-in paint '+p.relative_to(a.baseline.parent).as_posix())
# Enumerate all exported audio clips: all intended revised banks plus exact PCM metadata.
audios={after.tree(o.path_id).get('m_Name'):after.tree(o.path_id) for o in after.env.objects if o.type.name=='AudioClip'}
expected={f'5at_{p}_phase{phase}_take{take}' for p in ['low','medium','high'] for phase in range(4) for take in range(3)}|{f'5at_{p}_{hz}chuffs_loop' for p in ['low','medium','high'] for hz in [12,24,36]}|{'5at_single_note_hooter_loop'}
for name in sorted(expected):
    d=audios.get(name,{})
    record(d.get('m_Channels')==1 and d.get('m_Frequency')==48000 and d.get('m_CompressionFormat')==0,'exported mono48k PCM '+name)
# Verify the exported captions, not just the authoring prefab fixture.
texts=[after.tree(o.path_id).get('m_Text') for o in after.env.objects if o.type.name=='TextMesh']
for caption in ['DRAUGHT FAN','ATOMISER','MAIN FUEL','BURNER','INJECTOR','BRAKE RELEASE','CYLINDER COCKS','AIR REGISTER','BLOWDOWN','SANDER','BOILER WATER','TENDER FUEL']:
    roots={after.pathgo(after.goid(o.path_id)).split('@',1)[0] for o in after.env.objects if o.type.name=='TextMesh' and after.tree(o.path_id).get('m_Text')==caption}
    record(texts.count(caption)==3 and roots=={'PROTO5AT_template','PROTO5AT_interior','PROTO5AT_exploded_interior'},'exported cab LOD normal and exploded interior caption '+caption)
record(not any(t in {'ATOMISING STEAM','START BURNER','FEED PUMP'} for t in texts),'superseded dynamic captions absent')
for name in ['5AT_start_accepted_relay','5AT_ignition_sparks_loop']:
    d=audios.get(name,{})
    record(d.get('m_Channels')==1 and d.get('m_Frequency')==48000 and d.get('m_CompressionFormat')==0,'exported native starter cue PCM '+name)
# Damage appearance reuses the vehicle's physical service components.

script_counts=collections.Counter(after.tree(after.tree(o.path_id)['m_Script']['m_PathID']).get('m_ClassName') for o in after.env.objects if o.type.name=='MonoBehaviour')
record(script_counts['ServiceCollider']==2,'one native service marker on each engine and tender')
receivers=[after.tree(o.path_id) for o in after.env.objects if o.type.name=='MonoBehaviour' and after.tree(after.tree(o.path_id)['m_Script']['m_PathID']).get('m_ClassName')=='LocoResourceReceiverProxy']
record(sum(d.get('resourceType')==20 for d in receivers)==1,'one native water receiver on tender')
report=dict(baseline=str(a.baseline),candidate=str(a.candidate),candidate_sha256=sha(a.candidate.read_bytes()),checks=len(results),failures=sum(not x['passed'] for x in results),results=results,limits='Exported assets only; native station transactions, subjective audio and driving require game acceptance')
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['checks','failures','candidate_sha256']},indent=2))
for row in results:
    if not row['passed']:print(json.dumps(row))
sys.exit(bool(report['failures']))
