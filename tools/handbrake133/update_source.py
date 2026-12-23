from pathlib import Path
import re,hashlib,json
R=Path(__file__).resolve().parents[2];F=Path('B:/GitHub repo/ccl_5AT/source-release-1.2/Wardale 5AT Source 1.2');P=R/'reference/cp133_handbrake'
def fields(block):
 starts=list(re.finditer(r'^  ([^ :\n]+):',block,re.M));return {m[1]:block[m.start():starts[i+1].start() if i+1<len(starts) else len(block)] for i,m in enumerate(starts)}
def main():
 seed=(R/'PROTO 5AT/Assets/5AT/Handbrake133Support/wheel.prefab').read_text();seed=next(b for b in re.split(r'(?=^--- !u!)',seed,flags=re.M) if b.startswith('--- !u!114'))
 sf=fields(seed);rows=[]
 for name in ['PROTO5AT_interactables','PROTO5AT_exploded_interactables','PROTO5AT_tender_interactables','PROTO5AT_tender_exploded_interactables']:
  file=F/'UnityProject/Assets/Wardale5AT/Content/Prefabs'/(name+'.prefab');text=file.read_text();blocks=re.split(r'(?=^--- !u!)',text,flags=re.M);gos={}
  for block in blocks:
   m=re.match(r'--- !u!1 &(-?\d+)',block)
   if m:gos[int(m[1])]=re.search(r'^  m_Name: (.*)$',block,re.M)[1]
  count=0
  for i,block in enumerate(blocks):
   if not block.startswith('--- !u!114') or '  useSteppedJoint:' not in block:continue
   old=fields(block);go=int(re.search(r'fileID: (-?\d+)',old['m_GameObject'])[1])
   if gos[go] not in ['Control handbrake','Control tender_handbrake']:continue
   values={}
   for key,value in sf.items():
    values[key]=old.get(key,value)
   values['m_Script']=sf['m_Script']
   for key,value in dict(mass=1,angularDrag=1,useSpring=0,jointSpring=5,springDamper=2,useHaptics=0,rotatorMaxForceMagnitude=.1).items():values[key]=f'  {key}: {value}\n'
   header=block[:block.index('  m_ObjectHideFlags:')];blocks[i]=header+''.join(values.values());count+=1
  assert count==1,(name,count)
  file.write_text(''.join(blocks),encoding='utf-8');rows.append(dict(file=str(file.relative_to(F)),sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
 note=F/'Documentation/Validation.txt';text=note.read_text();text+='''
1.2 VR HANDBRAKE CORRECTION
The four normal/destroyed handbrake control specs use CCL WheelProxy, matching
the corrected Nexus 1.2 bundle. The native continuous wheel removes the old
21-position lever detents and return spring. Original 340-degree travel, grip
objects, feeder components and vehicle brake forces are retained. Native code
checks cover the control/value contract; headset ergonomics require VR testing.
''';note.write_text(text,encoding='utf-8')
 (P/'source-update.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('Updated four source handbrake components')
if __name__=='__main__':main()
