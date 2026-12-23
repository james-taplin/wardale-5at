"""Independent accounting of the exact staged control meshes; no bundle edits."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
receipt=Path(sys.argv[1]);j=json.loads(receipt.read_text());e=UnityPy.load(j['candidate']);o={v.path_id:v for v in e.objects};geom=j['geometry']
def count(ids):
 result=dict(meshes=len(ids),vertices=0,triangles=0,vertex_index_buffer_bytes=0)
 for i in ids:
  m=o[i].read_typetree();ib=len(m['m_IndexBuffer']);vb=len(m['m_VertexData']['m_DataSize'])+m.get('m_StreamData',{}).get('size',0)
  result['vertices']+=m['m_VertexData']['m_VertexCount'];result['triangles']+=ib//(4 if m['m_IndexFormat']else 2)//3;result['vertex_index_buffer_bytes']+=ib+vb
 return result
old=count({x['source']for x in geom['control_meshes']});new=count({x['target']for x in geom['control_meshes']})
j['control_visual_cost']=dict(scope='unique control mesh variants across all LODs and normal/exploded states, not simultaneous draw count',baseline=old,candidate=new,added_triangle_count=new['triangles']-old['triangles'],new_buffers_additive_bytes_if_old_meshes_remain_loaded=new['vertex_index_buffer_bytes'],readable_cpu_copy_may_add_same_bytes_again=True,compressed_bundle_delta_bytes=Path(j['candidate']).stat().st_size-(Path(j['source'])/'ccl_bundle').stat().st_size,live_performance_measured=False)
j['analytic_rim_count']=sum(bool(x.get('analytic_rim'))for x in geom['control_meshes']);receipt.write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j['control_visual_cost'],indent=2));print('ANALYTIC_RIMS',j['analytic_rim_count'])
