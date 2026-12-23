"""Count complete serialized resources and native active renderer costs separately."""
from pathlib import Path
import sys,json,hashlib
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/asset_reader'))
import UnityPy
P=R/'reference/cp129_polish';D=R/'build_out/polish129_ao_final'
def count(path):
 e=UnityPy.load(str(path));totals=dict(meshes=0,vertices=0,triangles=0,vertex_buffer_bytes=0,index_buffer_bytes=0,renderers=0,materials=0,textures=0,texture_payload_bytes=0)
 for o in e.objects:
  kind=o.type.name
  if kind=='Mesh':
   t=o.read_typetree();totals['meshes']+=1;totals['vertices']+=t['m_VertexData']['m_VertexCount'];totals['vertex_buffer_bytes']+=len(t['m_VertexData']['m_DataSize']);totals['index_buffer_bytes']+=len(t['m_IndexBuffer'])
   totals['triangles']+=sum(s['indexCount']//3 for s in t['m_SubMeshes']if s['topology']==0)
  elif kind=='MeshRenderer':totals['renderers']+=1
  elif kind=='Material':totals['materials']+=1
  elif kind=='Texture2D':totals['textures']+=1;totals['texture_payload_bytes']+=o.read_typetree()['m_CompleteImageSize']
 return totals
receipt=json.loads((D/'candidate-receipt.json').read_text());base=count(R/'build_out/artwork128_ao_full_review/Wardale 5AT/ccl_bundle');final=count(Path(receipt['candidate']))
native=P/'native_final_DVRT_New';a=json.loads((native/'geometry-costs-baseline.json').read_text())['rows'];b=json.loads((native/'geometry-costs-ao_on.json').read_text())['rows']
report=dict(candidate_sha256=receipt['candidate_sha256'],serialized=dict(baseline=base,candidate=final,delta={k:final[k]-base[k]for k in base}),native_lods=[dict(lod=x['lod'],baseline=x,candidate=y,delta={k:y[k]-x[k]for k in x if k!='lod'})for x,y in zip(a,b)],notes=['Serialized totals include retained source meshes, visual AO clones, all fallback and damage states. They are not simultaneously drawn costs.','Native LOD costs include active normal opaque and optical renderers; vertices are submitted renderer instances.','No measured frame-time, VR or gameplay performance claim.'])
(D/'final-costs.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
