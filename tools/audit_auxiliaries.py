"""Read the actual exported CCL bundle; no game or authoring mutations."""
from pathlib import Path
import hashlib,json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/asset_reader'))
import UnityPy
out=root/(sys.argv[1] if len(sys.argv)>1 else 'build_out/test15_auxiliaries')
expected_version=sys.argv[2] if len(sys.argv)>2 else '0.1.14'
pack=out/'PROTO 5AT'
env=UnityPy.load(str(pack/'ccl_bundle'))
records=[]
for obj in env.objects:
    if obj.type.name!='MonoBehaviour':continue
    data=obj.read()
    try: name=data.m_Script.read().m_ClassName
    except Exception:continue
    records.append((name,obj.read_typetree()))
checks=[]
def check(ok,msg):
    checks.append({'pass':bool(ok),'check':msg})
def get(name,id=None):
    return [d for n,d in records if n==name and (id is None or d.get('ID')==id)]
def close(a,b):return abs(a-b)<1e-5
comp=get('SteamCompressorDefinitionProxy','compressor')
check(len(comp)==1,'Exactly one native steam compressor')
check(not get('ElectricCompressorDefinitionProxy'),'No electric compressor in bundle')
c=comp[0]
check(close(c['maxProductionRate'],20) and close(c['maxSteamConsumption'],.12) and c['pressureForMaxProduction']==22,'Calibrated air and steam rates')
check(c['mainReservoirVolume']==1000 and close(c['activationPressureThreshold'],8.3),'Native reservoir and cut-in retained')
d=get('DynamoDefinitionProxy','dynamo')[0]
check(close(d['steamConsumption'],.1) and d['minOperatingPressure']==2 and d['smoothTime']==0,'On/off steam turbine settings')
f=get('IndependentFusesDefinitionProxy','fiveATFuse')[0]
check([x['id'] for x in f['fuses']]==['MAIN','LIGHTS','AUX','BUZZER','RESERVED'],'Four physical fuses plus inert compatibility slot')
check([x['id'] for x in json.loads(f['fusesJson'])]==[x['id'] for x in f['fuses']],'Fuse import JSON matches authored array')
connections=[d for n,d in records if n=='SimConnectionsDefinitionProxy']
refs={r['portReferenceId']:r['portId'] for d in connections for r in d['portReferenceConnections']}
for reference,port in [('compressor.COMPRESSOR_CONTROL','compressorControl.EXT_IN'),('compressor.STEAM_PRESSURE','boiler.PRESSURE'),
    ('steamConsumptionCalculator.COMPRESSOR','compressor.STEAM_CONSUMPTION'),('steamConsumptionCalculator.DYNAMO','dynamo.STEAM_CONSUMPTION'),
    ('boiler.STEAM_CONSUMPTION','steamConsumptionCalculator.OUT'),('fiveATDynamoCharger.CONTROL','dynamo.DYNAMO_FLOW_NORMALIZED')]:
    check(refs.get(reference)==port,reference+' <- '+port)
check(not any('compressor.POWER' in p or 'compressor.VOLTAGE' in r for r,p in refs.items()),'No hidden compressor electrical demand or battery reference')
check(not any('REFILL_EXT_IN' in p and p.startswith(('water.','tenderWater.')) for r,p in refs.items()),'Rejected direct water-return prototype is not exported')
for n,d in records:
    if 'Wiper' in n and 'powerFuseId' in d:check(d['powerFuseId']=='fiveATAux.OUT','Wiper controller uses AUX')
audio=get('CopyVanillaAudioSystem')
check(sum(d.get('AudioSystem')==3013 for d in audio)==1 and not any(d.get('AudioSystem')==5002 for d in audio),'Steam air-pump sound replaces BE2 compressor sound')
charger=get('SteamMechanicalStokerDefinition','fiveATDynamoCharger')[0]
check(close(charger['MaxTransferRate'],.005) and charger['MaxSteamConsumption']==0,'Bounded 5 kW charge transfer without double steam debit')
caps=sorted(d['capacity'] for d in get('ResourceContainerProxy','fiveATCharge'))
check(caps==[10,30],'10 MJ + 30 MJ battery capacities preserved')
info=json.loads((pack/'Info.json').read_text(encoding='utf-8-sig'))
check(info['Version']==expected_version and info['Requirements']==['DVCustomCarLoader'],'Only CCL dependency; correct candidate version')
check(not list(pack.rglob('*.dll')) and not info.get('EntryMethod'),'No runtime DLL/entry method')
result={'bundle_sha256':hashlib.sha256((pack/'ccl_bundle').read_bytes()).hexdigest(),'checks':checks,'failures':sum(not c['pass'] for c in checks)}
(out/'export_audit.json').write_text(json.dumps(result,indent=2))
print(f"Export audit: {len(checks)} checks, {result['failures']} failures")
for c in checks:
    if not c['pass']:print('FAIL',c['check'])
sys.exit(bool(result['failures']))
