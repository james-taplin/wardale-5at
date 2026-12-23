"""Audit the serialized candidate's firing air and full-height water columns."""
from pathlib import Path
import sys,json,hashlib
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/asset_reader'))
import UnityPy
out=root/(sys.argv[1] if len(sys.argv)>1 else 'build_out/test17_firing_water')
bundle=out/'PROTO 5AT/ccl_bundle'
env=UnityPy.load(str(bundle))
records=[]
for obj in env.objects:
    if obj.type.name!='MonoBehaviour':continue
    data=obj.read()
    try:name=data.m_Script.read().m_ClassName
    except Exception:continue
    records.append((name,obj.read_typetree()))
checks=[]
def check(ok,msg):checks.append({'pass':bool(ok),'check':msg})
def get(name,id=None):return [d for n,d in records if n==name and (id is None or d.get('ID')==id)]
refs={r['portReferenceId']:r['portId'] for d in get('SimConnectionsDefinitionProxy') for r in d['portReferenceConnections']}
for ref,port in [('firebox.AIR_FLOW','fiveATCombustionAir.OUT'),('fiveATBurnerAir.IN','oilBurner.STOKING_NORMALIZED'),
    ('fiveATBurnerDamper.IN','damper.EXT_IN'),('fiveATCombustionAir.P0','exhaust.AIR_FLOW'),('fiveATCombustionAir.P1','fiveATDampedBurnerAir.MUL_OUT')]:
    check(refs.get(ref)==port,ref+' <- '+port)
air=get('ConstantMultiplierOffsetDefinition','fiveATBurnerAir')[0]
check(abs(air['Multiplier']-(2380000/.143/32000000*13.899433))<1e-5 and air['Offset']==0,'Derived full-admission combustion-air allowance')
damper=get('ConstantMultiplierOffsetDefinition','fiveATBurnerDamper')[0]
check(abs(damper['Multiplier']-.9)<1e-5 and abs(damper['Offset']-.1)<1e-5,'Native damper factor retained')
check(get('ConfigurableFunctionDefinitionProxy','fiveATCombustionAir')[0]['type']==0,'Greater of native exhaust and burner air')
fire=get('FireboxDefinitionProxy','firebox')[0]
check(fire['startupMaxPressure']==1 and abs(fire['efficiencyAtMaxCombustion']-.82)<1e-5,'No startup boost or heat-efficiency uplift')
burner=get('SteamMechanicalStokerDefinition','oilBurner')[0]
check(abs(burner['MaxTransferRate']-2380000/.143/(43000000*.85))<1e-6,'Rated diesel transfer unchanged')
boiler=get('BoilerDefinitionProxy','boiler')[0]
check(boiler['spawnPressure']==1 and boiler['waterConsumptionMultiplier']==1 and boiler['defaultFeedwaterTemperature']==105,'Cold spawn, real water debit and feedwater heat retained')
columns=0
for d in get('IndicatorPortReaderProxy'):
    if d.get('portId')!='boiler.WATER_LEVEL_NORMALIZED':continue
    source=next(o for o in env.objects if o.type.name=='MonoBehaviour' and o.read_typetree()==d)
    obj=source.read().m_GameObject.read()
    for ptr in obj.m_Components:
        p=getattr(ptr,'component',ptr)
        if p.type.name!='MonoBehaviour':continue
        component=p.read()
        if component.m_Script.read().m_ClassName!='IndicatorScalerProxy':continue
        scaler=p.read_typetree(); target=p.assetsfile.objects[scaler['indicatorToScale']['m_PathID']].read()
        liquid=target.m_Children[0].read()
        check(abs(liquid.m_LocalScale.z-1)<1e-5,obj.m_Name+' removes 60% preview scale')
        check(scaler['startScale']=={'x':1.0,'y':0.0,'z':1.0} and scaler['endScale']=={'x':1.0,'y':1.0,'z':1.0},obj.m_Name+' retains bottom-pivot empty/full scale')
        columns+=1
check(columns==2,'Two live boiler-level columns exported')
result={'bundle_sha256':hashlib.sha256(bundle.read_bytes()).hexdigest(),'checks':checks,'failures':sum(not c['pass'] for c in checks)}
(out/'firing_water_export_audit.json').write_text(json.dumps(result,indent=2))
print(f"Firing/water export audit: {len(checks)} checks, {result['failures']} failures")
for c in checks:
    if not c['pass']:print('FAIL',c['check'])
sys.exit(bool(result['failures']))
