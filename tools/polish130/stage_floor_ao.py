from pathlib import Path
import sys,json,hashlib,shutil,copy,zlib,numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
from UnityPy.enums import TextureFormat
from UnityPy.export.Texture2DConverter import image_to_texture2d
P=R/'reference/cp130_zfight';src=R/'build_out/polish130_zfight';out=R/'build_out/polish130_final';assert not out.exists()
base=np.array(Image.open(R/'reference/cp129_polish/ao_clearance_v2/full/cab_AO_RGB_LODs_linear.png').convert('RGBA'));a=base.copy();affected=np.zeros((4096,4096),bool);receipts=[]
for lod,channel in enumerate([1,0,2]):
 raw=np.load(P/f'floor-ao-{lod}.npy');coverage=np.load(P/f'floor-coverage-{lod}.npy');assert raw.shape==(4096,4096)and np.isfinite(raw).all()and raw.min()>=0 and raw.max()<=1.00001
 meta=json.loads((P/f'floor-bake-{lod}.json').read_text());missing=0;count=0
 for uv in meta['receiver'][0]['uv']:
  t=np.array(uv)*4096;lo=np.maximum(0,np.ceil(t.min(0)-.5).astype(int));hi=np.minimum(4095,np.floor(t.max(0)-.5).astype(int));yy,xx=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];pts=np.c_[xx.ravel()+.5,yy.ravel()+.5];ab=t[1]-t[0];ac=t[2]-t[0];d=pts-t[0];den=ab[0]*ac[1]-ab[1]*ac[0];b=(d[:,0]*ac[1]-d[:,1]*ac[0])/den;c=(ab[0]*d[:,1]-ab[1]*d[:,0])/den;inside=(b>=-1e-8)&(c>=-1e-8)&(b+c<=1+1e-8);y=yy.ravel()[inside];x=xx.ravel()[inside];missing+=int((~coverage[y,x]).sum());count+=len(x)
 assert missing==0
 mask=np.flipud(coverage);values=np.rint(np.clip(np.flipud(raw),0,1)*255).astype('u1');a[:,:,channel][mask]=values[mask];affected|=mask
 receipts.append(dict(lod=lod,channel=channel,receiver_centres=count,missing_centres=missing,dilated_pixels=int(mask.sum()),mean_AO=float(raw[coverage].mean()),sha256=hashlib.sha256((P/f'floor-ao-{lod}.npy').read_bytes()).hexdigest()))
assert np.array_equal(a[~affected],base[~affected]);Image.fromarray(a).save(P/'cab-floor-corrected-AO.png')
e=UnityPy.load(str(src/'Wardale 5AT/ccl_bundle'));o={x.path_id:x for x in e.objects};oldhash={i:hashlib.sha256(x.get_raw_data()).hexdigest()for i,x in o.items()};tex=next(x for x in o.values()if x.type.name=='Texture2D'and x.read_typetree().get('m_Name')=='5AT128_geometry_AO_cab_linear_G_R_B_LODs');tree=tex.read_typetree();old=bytes(tree['image data']);n=4096;offset=0;payload=[];levels=[];mask=affected.copy();mip=a
while True:
 encoded,fmt=image_to_texture2d(Image.fromarray(mip,'RGBA'),TextureFormat.BC7);assert fmt==TextureFormat.BC7
 # Converter flips into Unity's bottom-up BC7 block order.
 blockside=max(1,(n+3)//4);padded=np.zeros((blockside*4,blockside*4),bool);padded[:n,:n]=np.flipud(mask);blocks=padded.reshape(blockside,4,blockside,4).any((1,3)).reshape(-1);enc=np.frombuffer(encoded,dtype='u1').reshape(-1,16);orig=np.frombuffer(old[offset:offset+len(encoded)],dtype='u1').reshape(-1,16);assert len(enc)==len(blocks);merged=orig.copy();merged[blocks]=enc[blocks];assert np.array_equal(merged[~blocks],orig[~blocks]);payload.append(merged.tobytes());levels.append(dict(size=n,changed_blocks=int(blocks.sum()),total_blocks=len(blocks)));offset+=len(encoded)
 if n==1:break
 mip=np.rint(mip.astype('f4').reshape(n//2,2,n//2,2,4).mean((1,3))).astype('u1');mask=mask.reshape(n//2,2,n//2,2).any((1,3));n//=2
assert offset==len(old);tree['image data']=b''.join(payload);tex.save_typetree(tree);shutil.copytree(src,out);dest=out/'Wardale 5AT/ccl_bundle';dest.write_bytes(next(iter(e.files.values())).save(packer=(67,65)))
new=UnityPy.load(str(dest));crc=0
for x in new.objects:
 if x.path_id!=tex.path_id:assert hashlib.sha256(x.get_raw_data()).hexdigest()==oldhash[x.path_id]
for f in next(iter(new.files.values())).files.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
sha=hashlib.sha256(dest.read_bytes()).hexdigest();receipt=json.loads((out/'candidate-receipt.json').read_text());receipt={k:receipt[k] for k in ['baseline','baseline_sha256']};receipt.update(candidate=str(dest),candidate_sha256=sha,candidate_crc=crc,status='targeted_contact_geometry_and_floor_AO_requires_native_visual_validation',strength=1.0,geometry_meshes_changed=5,AO_texture_objects_changed=1,unchanged_context='All other meshes, textures, materials, controls, colliders and explosion serialization are unchanged from test129');(out/'candidate-receipt.json').write_text(json.dumps(receipt,indent=2));snap=json.loads((out/'serialization-snapshot.json').read_text());snap['candidate_sha256']=sha;(out/'serialization-snapshot.json').write_text(json.dumps(snap,indent=2))
report=dict(status='passed_targeted_native_floor_AO_and_exact_unaffected_blocks',candidate_sha256=sha,texture_id=tex.path_id,regions=receipts,mip_blocks=levels,texture_byte_count_unchanged=True,all_other_objects_exact_to_geometry_repair=True,unaffected_base_pixels_exact=True,unaffected_compressed_blocks_exact=True);(P/'floor-AO-receipt.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)

