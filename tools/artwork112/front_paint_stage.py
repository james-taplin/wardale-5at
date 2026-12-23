"""Patch the built-in blue livery's front colour, preserving native BC7 blocks.

Both native paint and integrated Skin Manager PNG updated. Unaffected compressed
blocks, all other texture streams, shaders, materials, controls and AO exact.
"""
from pathlib import Path
import sys,json,hashlib,shutil,zlib
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];P=R/'reference/cp115_front_paint'
sys.path.insert(0,str(R/'tools/asset_reader'));import UnityPy
from UnityPy.export.Texture2DConverter import image_to_texture2d
from UnityPy.streams import EndianBinaryReader

def linear(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def srgb(a):return np.where(a<=.0031308,a*12.92,1.055*np.maximum(a,0)**(1/2.4)-.055)
def recolor(image,mask,force=None):
 rgb=np.asarray(image).copy();color=rgb[:,:,:3].astype('f4')/255;lin=linear(color);luma=lin@np.array([.2126,.7152,.0722]);paint=(color[...,2]>color[...,0]*1.25)&(color[...,2]>color[...,1]*1.10)|(color[...,0]>color[...,2]*2)&(color[...,1]>color[...,2]*2)
 sample=(color[...,0]>.5)&(color[...,1]>.25)&(color[...,2]<.18);target=np.median(color[sample],axis=0);assert target[0]>.6 and target[1]>.3 and target[2]<.2
 blue=(color[...,2]>color[...,0]*1.25)&(color[...,2]>color[...,1]*1.1);selected=blue&(mask>0);median=np.median(luma[selected if selected.sum()>100 else blue]);variation=np.clip(luma/max(median,1e-5),.80,1.20)**.35
 already=sample&(abs(color[...,1]/np.maximum(color[...,0],1e-5)-target[1]/target[0])<.08);alpha=mask.astype('f4')/255*paint
 if force is not None:alpha=np.maximum(alpha,force.astype('f4')/255)
 alpha*=~already
 if force is not None:
  forced=force.astype('f4')/255;alpha=np.maximum(alpha,forced);variation=np.where(forced>0,np.clip(variation,.992,1.008),variation)
 destination=linear(target)*variation[...,None];new=srgb(lin*(1-alpha[...,None])+destination*alpha[...,None]);rgb[:,:,:3]=np.round(np.clip(new,0,1)*255).astype('u1');return Image.fromarray(rgb),alpha>0,dict(target_srgb=(target*255).tolist(),edited_pixels=int((alpha>0).sum()))

def main():
 source=R/'build_out/artwork116_flush_lenses/Wardale 5AT';assert hashlib.sha256((source/'ccl_bundle').read_bytes()).hexdigest()=='55eed00b9d292bfa3136c0451ce558f643395ed4f09bda895275641ae4fa2ff4';out=R/'build_out/artwork118_front_paint';assert not out.exists()
 E=UnityPy.load(str(source/'ccl_bundle'));O={x.path_id:x for x in E.objects};before={i:x.get_raw_data()for i,x in O.items()};tex=O[1784883693093681170].read();assert tex.m_Width==2048 and tex.m_TextureFormat==25 and tex.m_MipCount==12;mask=np.asarray(Image.open(P/'front_mask_2048.png'));force=np.asarray(Image.open(P/'front_new_surface_2048.png'));original=tex.image.convert('RGBA');image,changed,meta=recolor(original,mask,force);image.save(P/'native_DVRT_New_engine_albedo_2K.png')
 old=tex.get_image_data();new=bytearray(old);offset=0;counts=[];pixels=linear(np.asarray(image).astype('f4')[:,:,:3]/255);alpha=np.asarray(image)[:,:,3];active=changed.copy();size=2048
 for level in range(12):
  rgba=np.dstack([np.round(np.clip(srgb(pixels),0,1)*255).astype('u1'),alpha]);encoded,fmt=image_to_texture2d(Image.fromarray(rgba),25);bw=max(1,(size+3)//4);count=bw*bw;length=count*16;assert len(encoded)==length
  blockmask=np.flipud(active);padded=np.pad(blockmask,((0,bw*4-size),(0,bw*4-size)),mode='edge');blocks=padded.reshape(bw,4,bw,4).any(axis=(1,3)).ravel();a=np.frombuffer(new,dtype='u1',count=length,offset=offset).reshape(count,16);b=np.frombuffer(encoded,dtype='u1').reshape(count,16);a[blocks]=b[blocks];assert np.array_equal(a[~blocks],np.frombuffer(old,dtype='u1',count=length,offset=offset).reshape(count,16)[~blocks]);counts.append(dict(mip=level,size=size,changed_blocks=int(blocks.sum()),blocks=count));offset+=length
  if size>1:pixels=pixels.reshape(size//2,2,size//2,2,3).mean((1,3));alpha=np.round(alpha.reshape(size//2,2,size//2,2).mean((1,3))).astype('u1');active=active.reshape(size//2,2,size//2,2).any((1,3));size//=2
 assert offset==len(old);bundle=next(iter(E.files.values()));stream=tex.m_StreamData;name=Path(stream.path.replace('archive:/','')).name;reader=bundle.files[name];raw=bytearray(reader.bytes);assert raw[stream.offset:stream.offset+stream.size]==old;raw[stream.offset:stream.offset+stream.size]=new;replacement=EndianBinaryReader(bytes(raw),reader.endian);replacement.flags=reader.flags;bundle.files[name]=replacement
 package=out/'Wardale 5AT';shutil.copytree(source,package);file=package/'ccl_bundle';file.write_bytes(bundle.save(packer=(67,65)))
 # The integrated paint loader supplies this external map when Skin Manager is
 # enabled. Its counterpart must change together with the native bundled map.
 external=Image.open(source/'BuiltinPaints/DVRT_New_engine/5AT_engine_albedo.png').convert('RGBA');updated,_,external_meta=recolor(external,mask,force);updated.save(package/'BuiltinPaints/DVRT_New_engine/5AT_engine_albedo.png')
 V=UnityPy.load(str(file));VO={x.path_id:x for x in V.objects};assert all(VO[i].get_raw_data()==b for i,b in before.items()),'Unexpected serialized-object changes';after=VO[1784883693093681170].read();assert after.m_ColorSpace==tex.m_ColorSpace and after.m_MipCount==12 and after.m_TextureFormat==25;assert after.get_image_data()==new;after.image.save(P/'native_reloaded_albedo.png')
 resources=next(iter(V.files.values())).files;actual=resources[name].bytes;assert actual[:stream.offset]==reader.bytes[:stream.offset]and actual[stream.offset+stream.size:]==reader.bytes[stream.offset+stream.size:]
 crc=0
 for f in resources.values():crc=zlib.crc32(f.reader.bytes if hasattr(f,'reader')else f.bytes,crc)
 report=dict(status='front_albedo_patched_requires_native_visual_and_skinmanager_review',candidate=str(file),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),crc=crc,all_serialized_objects_exact=True,all_other_texture_streams_and_AO_exact=True,original_dimensions_format_colourspace_mips_retained=True,main_map=meta,external_map=external_meta,BC7_mips=counts)
 (out/'paint-receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='BC7_mips'}),flush=True)
if __name__=='__main__':main()
