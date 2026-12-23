"""Replace exactly three fixed hardware meshes in the current staged UV pilot."""
from pathlib import Path
import sys,json,hashlib,shutil,zlib,argparse
import numpy as np
R=Path(__file__).resolve().parents[2];P=R/'reference/cp113_fittings'
sys.path[:0]=[str(R/'tools/asset_reader'),str(R/'tools/artwork106'),str(R/'tools/artwork112')]
import UnityPy
from stage_geometry import mesh_tree
from paint_export import extract

def main():
 global P
 parser=argparse.ArgumentParser();parser.add_argument('--reference',default='cp113_fittings');parser.add_argument('--output',default='artwork113_fittings');parser.add_argument('--source',type=Path);parser.add_argument('--source-sha');args=parser.parse_args();P=R/'reference'/args.reference
 source=args.source or R/'build_out/artwork112_casing_param_v2/Wardale 5AT/ccl_bundle';assert not args.source or args.source_sha;assert hashlib.sha256(source.read_bytes()).hexdigest()==(args.source_sha or '41ebb44a3483ed6dc2e66e8b040cd4a43bf82ece3db93b671b2a066c7fb584c6')
 plan=json.loads((P/'fittings-manifest.json').read_text());assert plan['status'].startswith('fittings_exported')
 support=UnityPy.load(str(P/'fittings113_support'));meshes={x.read_typetree()['m_Name']:x for x in support.objects if x.type.name=='Mesh'}
 E,O,T,tr,w,filters,mesh=extract(source);before={i:x.get_raw_data()for i,x in O.items()};changed=set();rows=[]
 for row in plan['hardware_meshes']:
  lod=row['lod'];name='Artwork106_heater_hardware_LOD'+str(lod);mid=next(i for i,x in O.items()if x.type.name=='Mesh'and T(i)['m_Name']==name);replacement,h=mesh_tree(meshes[row['support_mesh_name']]);replacement['m_Name']=name;O[mid].save_typetree(replacement);changed.add(mid)
  assert not h.m_UV0 and not h.m_UV1,'Hardware must retain material-only finish'
  rows.append(dict(lod=lod,mesh=mid,vertices=len(h.m_Vertices),triangles=sum(np.asarray(p).size//3 for p in h.get_triangles()),features=row['feature_ranges']))
 out=R/'build_out'/args.output;assert out.parent==R/'build_out'and not out.exists();package=out/'Wardale 5AT';shutil.copytree(source.parent,package);file=package/'ccl_bundle';file.write_bytes(next(iter(E.files.values())).save(packer=(67,65)))
 F,FO,FT,Ftr,Fw,Ffilters,Fmesh=extract(file)
 for i,raw in before.items():
  if i not in changed:assert FO[i].get_raw_data()==raw,('Unrelated object changed',i)
 for row in rows:
  lod=row['lod'];go=next(g for g,(_,m)in Ffilters.items()if m==row['mesh']);data=Fmesh(row['mesh'],Fw(Ftr[go]));np.savez_compressed(P/('hardware_LOD'+str(lod)+'.npz'),**data)
  cgo=next(g for g in Ffilters if FT(g)['m_Name']=='Artwork106 heater casings LOD'+str(lod));bmid=[8580278482493685470,-356259018868930265,-3115178299965826250][lod];bgo=next(g for g,(_,m)in Ffilters.items()if m==bmid)
  for kind,g,m in [('casing',cgo,Ffilters[cgo][1]),('boiler',bgo,bmid)]:np.savez_compressed(P/(kind+'_LOD'+str(lod)+'.npz'),**Fmesh(m,Fw(Ftr[g])))
 crc=0
 for f in next(iter(F.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
 report=dict(status='three_hardware_meshes_replaced_requires_geometry_and_native_review',source=str(source),candidate=str(file),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),crc=crc,changed_ids=sorted(changed),all_other_objects_exact=True,rows=rows)
 (out/'fittings-receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='rows'}))
if __name__=='__main__':main()
