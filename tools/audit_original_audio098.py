"""Strict exported-content protection audit for the original 5AT audio candidate.

Run with baseline and candidate ccl_bundle paths and --out JSON. Reuses the
established bundle pointer/geometry normalization, but narrows permitted changes
to the locomotive sound prefab and new audio assets. No source/game files edited.
"""
from pathlib import Path
import collections
import json
import sys
import struct
import subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parents[1]
helper=(ROOT/"tools/audit_builtin094.py").read_text()
exec(compile(helper[:helper.index("b=Bundle(a.baseline)")],"bundle_helpers","exec"))
from UnityPy.helpers.ResourceReader import get_resource_data

before,after=Bundle(a.baseline),Bundle(a.candidate)
results=[]
details={"normalization": "Local PPtrs normalize to referenced content/path identities. Random generated damage_mesh GUID suffixes normalize, with all mesh/channel data compared. Stream offsets/archive filenames normalize only after comparing exact streamed payload bytes. AssetBundle preload indexing is packaging metadata."}
def record(ok,label,**data):results.append(dict(passed=bool(ok),check=label,**data))

def sound_object(bundle,obj):
    go=obj.path_id if obj.type.name=="GameObject" else bundle.goid(obj.path_id)
    if not go:return False
    return bundle.pathgo(go).split("/",1)[0].startswith("PROTO5AT_Sound@")

def script_class(bundle,tree):
    return bundle.tree(tree["m_Script"]["m_PathID"])["m_ClassName"]

def stable_tree(bundle,obj):
    tree=dict(bundle.tree(obj.path_id))
    if obj.type.name=="Mesh" and tree.get("m_Name","").startswith("damage_mesh_"):
        tree["m_Name"]="damage_mesh_generated_GUID"
    if obj.type.name=="Texture2D":
        # Archive names and stream offsets change after adding audio. Preserve
        # every texture import/format property and the compressed image bytes.
        tree.pop("m_StreamData",None)
        tree["exact_streamed_image_sha256"]=sha(obj.read().get_image_data())
    if obj.type.name=="AudioClip":
        resource=tree.pop("m_Resource")
        raw=get_resource_data(resource["m_Source"],obj.assets_file,
                              resource["m_Offset"],resource["m_Size"])
        tree["exact_streamed_audio_sha256"]=sha(raw)
    return bundle.norm(tree)

def inventory(bundle,kind,exclude_sound=False):
    rows=collections.Counter()
    for obj in bundle.env.objects:
        if obj.type.name!=kind:continue
        if exclude_sound and sound_object(bundle,obj):continue
        rows[digest(stable_tree(bundle,obj))]+=1
    return rows

kinds=set(obj.type.name for obj in before.env.objects)|set(obj.type.name for obj in after.env.objects)
for kind in sorted(kinds-{"AssetBundle","AudioClip"}):
    # Only these component classes may legitimately differ below Sound. Every
    # mesh, texture, material, shader, collider, light, animation and script asset
    # is still compared even if referenced by that subtree.
    filtered=kind in {"GameObject","Transform","RectTransform","AudioSource","MonoBehaviour"}
    left,right=inventory(before,kind,filtered),inventory(after,kind,filtered)
    removed,added=sum((left-right).values()),sum((right-left).values())
    record(left==right,kind+" full normalized protected content preserved",
           baseline=sum(left.values()),candidate=sum(right.values()),removed=removed,added=added,
           scope="outside locomotive Sound subtree" if filtered else "all assets, including generated damage geometry")
    details[kind]={"baseline":sum(left.values()),"candidate":sum(right.values()),"removed":removed,"added":added}

# Additional named per-mesh checks make failures useful rather than hiding them
# behind one aggregate equality. Damage names are deliberately content-derived.
def mesh_rows(bundle):
    rows=collections.defaultdict(collections.Counter)
    for obj in bundle.env.objects:
        if obj.type.name!="Mesh":continue
        tree=stable_tree(bundle,obj)
        name=tree.get("m_Name","")
        rows[name][digest(tree)]+=1
    return rows
old_mesh,new_mesh=mesh_rows(before),mesh_rows(after)
for name in sorted(set(old_mesh)|set(new_mesh)):
    record(old_mesh.get(name,{})==new_mesh.get(name,{}),"exact mesh channels and topology: "+name)

# This Sound subtree exception must not shelter a gameplay component or collider.
permitted_sound_classes={"CopyChuffSystem","CopyVanillaAudioSystem","LayeredAudioProxy",
    "AudioLayerProxy","LayeredAudioPortReaderProxy","DopplerProxy"}
for obj in after.env.objects:
    if not sound_object(after,obj):continue
    if obj.type.name=="MonoBehaviour":
        cls=script_class(after,after.tree(obj.path_id))
        record(cls in permitted_sound_classes,"declared audio-only Sound component: "+cls,
               path=after.pathgo(after.goid(obj.path_id)))
    else:
        record(obj.type.name in {"GameObject","Transform","AudioSource"},
               "Sound contains only declared audio objects: "+obj.type.name)

# Preserve all pre-existing auxiliary sound setup and the native chuff donor.
# Only the old five-chime Whistle subtree is intentionally replaced. Parent
# transform child lists legitimately gain the new hooter/exhaust data nodes.
def protected_sound(bundle):
    rows=collections.Counter()
    for obj in bundle.env.objects:
        if not sound_object(bundle,obj):continue
        go=obj.path_id if obj.type.name=="GameObject" else bundle.goid(obj.path_id)
        path=bundle.pathgo(go)
        if "/Whistle@" in path:continue
        if "/5AT Original Exhaust Data@" in path or "/Original 5AT single bell hooter@" in path:continue
        tree=stable_tree(bundle,obj)
        if obj.type.name=="Transform":tree.pop("m_Children",None)
        rows[(obj.type.name,digest(tree))]+=1
    return rows
left,right=protected_sound(before),protected_sound(after)
record(left==right,"pre-existing auxiliary audio and six-port native chuff donor preserved",
       removed=sum((left-right).values()),added=sum((right-left).values()))

def audio_rows(bundle):
    rows={}
    for obj in bundle.env.objects:
        if obj.type.name!="AudioClip":continue
        tree=stable_tree(bundle,obj);name=tree["m_Name"]
        if name in rows:raise ValueError("Duplicate AudioClip name: "+name)
        rows[name]=tree
    return rows
old_audio,new_audio=audio_rows(before),audio_rows(after)
for name,tree in old_audio.items():
    record(new_audio.get(name)==tree,"existing audio metadata and exact payload preserved: "+name)
expected_shots={f"5at_{pressure}_phase{phase}_take{take}" for pressure in ["low","medium","high"] for phase in range(4) for take in range(3)}
expected_loops={f"5at_{pressure}_{hz}chuffs_loop" for pressure in ["low","medium","high"] for hz in [12,24,36]}
expected_whistle={"5at_hooter_bright_loop"}
expected_new=expected_shots|expected_loops|expected_whistle
record(set(new_audio)-set(old_audio)==expected_new,"exactly 46 declared original audio clips added",
       unexpected=sorted(set(new_audio)-set(old_audio)-expected_new),missing=sorted(expected_new-set(new_audio)))
for name in sorted(expected_new & set(new_audio)):
    tree=new_audio[name];length=.480 if name in expected_shots else 4 if name in expected_loops else 6
    record(tree["m_Channels"]==1 and tree["m_Frequency"]==48000 and abs(tree["m_Length"]-length)<1e-6
           and tree["m_LoadType"]==0 and tree["m_PreloadAudioData"] and not tree["m_LoadInBackground"],
           "native audio format and preload contract: "+name)

def bundle_container(bundle):
    obj=next(o for o in bundle.env.objects if o.type.name=="AssetBundle")
    tree=bundle.tree(obj.path_id)
    # Each container pair includes preloadIndex/preloadSize (relocation data).
    # The named asset pointer and all dependency names remain protected.
    return {k:bundle.norm(v["asset"]) for k,v in tree["m_Container"]},tree
old_container,old_bundle=bundle_container(before);new_container,new_bundle=bundle_container(after)
record(all(new_container.get(k)==v for k,v in old_container.items()),"existing exported named asset container identities preserved")
extra_container={k:v for k,v in new_container.items() if k not in old_container}
record(all(v.startswith("AudioClip:") and v.split(":",1)[1] in expected_new for v in extra_container.values()),
       "any new named container entries are declared original audio clips",new_entries=extra_container)
record(old_bundle["m_Dependencies"]==new_bundle["m_Dependencies"],"bundle dependency names preserved")

pack=a.candidate.parent;baseline_pack=a.baseline.parent
old_info=json.loads((baseline_pack/"Info.json").read_text());info=json.loads((pack/"Info.json").read_text())
record(info==old_info,"UMM manifest unchanged")
record(info["Id"]=="PROTO5AT" and info["Version"]=="0.9.8","canonical local 0.9.8 identity retained")
record(info["Requirements"]==["DVCustomCarLoader","DVCustomLicenses"],"existing dependencies retained")
paint_left={p.relative_to(baseline_pack/"BuiltinPaints").as_posix():sha(p.read_bytes()) for p in (baseline_pack/"BuiltinPaints").rglob("*") if p.is_file()}
paint_right={p.relative_to(pack/"BuiltinPaints").as_posix():sha(p.read_bytes()) for p in (pack/"BuiltinPaints").rglob("*") if p.is_file()}
record(paint_left==paint_right,"all built-in paint configuration and PNG bytes preserved")
configs=list((pack/"BuiltinPaints").rglob("skin.json"));pngs=list((pack/"BuiltinPaints").rglob("*.png"))
record(len(configs)==6 and len(pngs)==18,"six paint definitions and eighteen PNGs retained")
for png in pngs:
    record(struct.unpack(">II",png.read_bytes()[16:24])==(2048,2048),"2K paint dimensions: "+png.parent.name+"/"+png.name)
runtime=pack/"Wardale5ATPaints.dll";compiled=ROOT/"runtime/build098/Wardale5ATPaints.dll"
record(runtime.read_bytes()==compiled.read_bytes(),"candidate contains current compiled paint/burner/audio runtime")
ilspy=Path(r"C:\Users\USER\.dotnet\tools\ilspycmd.exe")
record(ilspy.is_file(),"local decompiler available for retained burner-code protection")
protected_runtime_types=["Burner","BurnerDefinition","BurnerPhase","BurnerLogic","BurnerSimulation"]
runtime_code={}
if ilspy.is_file():
    def decompile(job):
        side,path,cls=job
        process=subprocess.run([str(ilspy),"-t","Wardale5AT."+cls,str(path)],capture_output=True,text=True,timeout=60)
        if process.returncode:
            raise RuntimeError("Decompiler failed for "+str(path)+" "+cls+": "+process.stderr)
        return (side,cls),process.stdout.replace("\r\n","\n")
    jobs=[(side,path,cls) for side,path in [("baseline",baseline_pack/"Wardale5ATPaints.dll"),("candidate",runtime)] for cls in protected_runtime_types]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for key,code in pool.map(decompile,jobs):runtime_code[key]=code
    for cls in protected_runtime_types:
        old_code,new_code=runtime_code[("baseline",cls)],runtime_code[("candidate",cls)]
        record(old_code==new_code,"compiled burner controller type unchanged: "+cls,
               baseline_decompiled_sha256=sha(old_code.encode()),candidate_decompiled_sha256=sha(new_code.encode()))
record(not list(pack.rglob("*.zip")),"test payload contains no nested or final ZIP")
details["audio"]={"retained_names":sorted(old_audio),"added_names":sorted(set(new_audio)-set(old_audio))}
details["runtime"]={"candidate_sha256":sha(runtime.read_bytes()),"compiled_sha256":sha(compiled.read_bytes())}
report={"baseline":str(a.baseline),"candidate":str(a.candidate),"baseline_sha256":sha(a.baseline.read_bytes()),
    "candidate_sha256":sha(a.candidate.read_bytes()),"checks":len(results),"failures":sum(not r["passed"] for r in results),
    "details":details,"results":results}
a.out.parent.mkdir(exist_ok=True,parents=True);a.out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
print(json.dumps({k:report[k] for k in ["checks","failures","baseline_sha256","candidate_sha256"]},indent=2))
for row in results:
    if not row["passed"]:print(json.dumps(row))
sys.exit(bool(report["failures"]))
