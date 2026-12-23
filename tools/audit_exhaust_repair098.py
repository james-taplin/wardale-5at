"""Strict loop-data-only audit against the frozen 5AT 0.9.8 release payload.

Usage: python audit_exhaust_repair098.py OLD/ccl_bundle NEW/ccl_bundle --out report.json

No Sound subtree exemption. Exactly nine existing AudioClip payloads may change;
their import metadata and all other serialized objects/resources stay exact.
Generated damage GUIDs and physical resource/preload relocation are normalized
only after their referenced content/payload has been checked. Nonbundle payload
paths/bytes stay exact apart from generated manifest integrity hash/CRC fields.
This reads artifacts only; it does not edit, rebuild, install or play anything.
"""
from pathlib import Path
import collections
import copy
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
helper = (ROOT / "tools/audit_builtin094.py").read_text()
exec(compile(helper[:helper.index("b=Bundle(a.baseline)")], "bundle_helpers", "exec"))
from UnityPy.helpers.ResourceReader import get_resource_data

EXPECTED = {f"5at_{pressure}_{hz}chuffs_loop" for pressure in ("low", "medium", "high") for hz in (12, 24, 36)}
results = []
details = {
    "scope": "Frozen release versus development repair; only nine existing running-loop payloads may differ. No Sound, gameplay, shader, collision or data/configuration exclusions.",
    "normalization": "Local PPtrs use referenced identities. Exact streamed bytes replace physical offsets/archive paths. Only random generated damage_mesh GUID names normalize. AssetBundle preload indices normalize with referenced dependency multisets protected. Generated build manifests permit derived CRC/hash fields only, with text/binary bundle hashes cross-checked.",
    "limits": "Exported content protection only, not native playback, live movement or human listening acceptance.",
}


def record(good, label, **values):
    results.append({"passed": bool(good), "check": label, **values})


def raw_stable(bundle, obj, include_audio_payload=True):
    data = copy.deepcopy(bundle.tree(obj.path_id))
    if obj.type.name == "Mesh":
        if re.fullmatch(r"damage_mesh_[0-9a-f]{32}", data.get("m_Name", "")):
            data["m_Name"] = "damage_mesh_generated_GUID"
        if "m_StreamData" in data:
            resource = data["m_StreamData"]
            payload = get_resource_data(resource["path"], obj.assets_file, resource["offset"], resource["size"]) if resource["size"] else b""
            # Keep the stream byte count and every other mesh/channel property.
            data["m_StreamData"] = {k: v for k, v in resource.items() if k not in {"path", "offset"}}
            data["exact_mesh_stream_sha256"] = sha(payload)
    elif obj.type.name == "Texture2D":
        resource = data.get("m_StreamData")
        if resource is not None:
            data["m_StreamData"] = {k: v for k, v in resource.items() if k not in {"path", "offset"}}
        data["exact_image_sha256"] = sha(obj.read().get_image_data())
    elif obj.type.name == "AudioClip":
        resource = data["m_Resource"]
        payload = get_resource_data(resource["m_Source"], obj.assets_file, resource["m_Offset"], resource["m_Size"])
        data["m_Resource"] = {k: v for k, v in resource.items() if k not in {"m_Source", "m_Offset"}}
        if include_audio_payload:
            data["exact_audio_payload_sha256"] = sha(payload)
    return data


class StrictBundle(Bundle):
    def identity(self, path_id):
        if path_id and path_id not in self.names:
            obj = self.objects[path_id]
            if obj.type.name == "Mesh" and re.fullmatch(r"damage_mesh_[0-9a-f]{32}", self.tree(path_id).get("m_Name", "")):
                self.names[path_id] = "Mesh:damage_mesh_geometry@" + digest(self.norm(raw_stable(self, obj)))
                return self.names[path_id]
        return super().identity(path_id)


before, after = StrictBundle(a.baseline), StrictBundle(a.candidate)


def stable(bundle, obj, include_audio_payload=True):
    return bundle.norm(raw_stable(bundle, obj, include_audio_payload))


def inventory(bundle, kind):
    return collections.Counter(digest(stable(bundle, obj)) for obj in bundle.env.objects if obj.type.name == kind)


kinds = {obj.type.name for obj in before.env.objects} | {obj.type.name for obj in after.env.objects}
record(collections.Counter(o.type.name for o in before.env.objects) == collections.Counter(o.type.name for o in after.env.objects),
       "All serialized object type counts exact; no new or removed objects")
for kind in sorted(kinds - {"AssetBundle", "AudioClip"}):
    old, new = inventory(before, kind), inventory(after, kind)
    record(old == new, "Complete normalized serialized content exact: " + kind,
           baseline=sum(old.values()), candidate=sum(new.values()),
           removed=sum((old-new).values()), added=sum((new-old).values()))
    if old != new:
        details[kind + "_difference_samples"] = {
            "baseline": [{"identity": before.identity(o.path_id), "normalized_sha256": digest(stable(before,o))}
                         for o in before.env.objects if o.type.name == kind and digest(stable(before,o)) in old-new][:8],
            "candidate": [{"identity": after.identity(o.path_id), "normalized_sha256": digest(stable(after,o))}
                          for o in after.env.objects if o.type.name == kind and digest(stable(after,o)) in new-old][:8],
        }

# Make mesh/texture/collider/control differences individually discoverable,
# rather than relying on an aggregate pass that obscures the protected domain.
for kind in ("Mesh", "Texture2D", "Material", "MonoBehaviour", "AudioSource", "BoxCollider", "MeshCollider", "CapsuleCollider"):
    def named_rows(bundle):
        groups = collections.defaultdict(collections.Counter)
        for obj in bundle.env.objects:
            if obj.type.name != kind:
                continue
            data = stable(bundle,obj)
            if kind == "Mesh" and data.get("m_Name") == "damage_mesh_generated_GUID":
                name = "damage_mesh_generated_GUID"
            else:
                name = bundle.identity(obj.path_id)
            groups[name][digest(data)] += 1
        return groups
    left,right = named_rows(before),named_rows(after)
    for name in sorted(set(left) | set(right)):
        record(left.get(name,{}) == right.get(name,{}), kind + " protected asset exact: " + name)


def audio_rows(bundle, include_payload=True):
    found = {}
    for obj in bundle.env.objects:
        if obj.type.name != "AudioClip":
            continue
        data = stable(bundle,obj,include_payload)
        name = data["m_Name"]
        if name in found:
            raise ValueError("Duplicate AudioClip name prevents strict targeted comparison: " + name)
        found[name] = data
    return found


old_audio,new_audio = audio_rows(before),audio_rows(after)
record(set(old_audio) == set(new_audio), "Exact existing AudioClip name set; no added or removed clip")
record(EXPECTED <= set(old_audio) and EXPECTED <= set(new_audio), "All nine intended existing running loops are present")
changed = set()
for name in sorted(set(old_audio) & set(new_audio)):
    old,new = old_audio[name],new_audio[name]
    old_meta,new_meta = dict(old),dict(new)
    old_payload = old_meta.pop("exact_audio_payload_sha256")
    new_payload = new_meta.pop("exact_audio_payload_sha256")
    record(old_meta == new_meta, "All AudioClip import/format metadata exact: " + name)
    if old_payload != new_payload:
        changed.add(name)
    if name not in EXPECTED:
        record(old_payload == new_payload, "Exact unchanged audio payload: " + name)
    else:
        record(old_payload != new_payload, "Intended running loop payload replaced: " + name,
               baseline_sha256=old_payload,candidate_sha256=new_payload)
        record(new["m_Channels"] == 1 and new["m_Frequency"] == 48000 and abs(new["m_Length"]-4) < 1e-6 and
               new["m_LoadType"] == 0 and new["m_PreloadAudioData"] and not new["m_LoadInBackground"],
               "Existing four-second mono48k preloaded loop contract retained: " + name)
record(changed == EXPECTED, "Exactly nine declared existing PCM loop payloads changed", actual_changed=sorted(changed),
       unexpected=sorted(changed-EXPECTED),missing=sorted(EXPECTED-changed))


def asset_bundle_metadata(bundle):
    objects = [obj for obj in bundle.env.objects if obj.type.name == "AssetBundle"]
    if len(objects) != 1:
        raise ValueError("Expected one AssetBundle metadata object")
    data = copy.deepcopy(bundle.tree(objects[0].path_id))
    preload = data.pop("m_PreloadTable")
    normalized_preload = [bundle.norm(pointer) for pointer in preload]
    def entry(value):
        result = dict(value)
        first,size = result.pop("preloadIndex"),result.pop("preloadSize")
        result["exact_preload_dependencies"] = sorted(collections.Counter(digest(value) for value in normalized_preload[first:first+size]).items())
        return bundle.norm(result)
    data["m_Container"] = sorted([(name,entry(value)) for name,value in data["m_Container"]],key=lambda row:row[0])
    data["m_MainAsset"] = entry(data["m_MainAsset"])
    data["exact_preload_reference_multiset"] = sorted(collections.Counter(digest(value) for value in normalized_preload).items())
    return bundle.norm(data)


record(asset_bundle_metadata(before) == asset_bundle_metadata(after),
       "Complete named asset container and preload dependency identities exact after physical index relocation")

baseline_pack,candidate_pack = a.baseline.parent,a.candidate.parent
old_files = {p.relative_to(baseline_pack).as_posix():p for p in baseline_pack.rglob("*") if p.is_file()}
new_files = {p.relative_to(candidate_pack).as_posix():p for p in candidate_pack.rglob("*") if p.is_file()}
record(set(old_files) == set(new_files), "Complete payload relative path set exact", missing=sorted(set(old_files)-set(new_files)),added=sorted(set(new_files)-set(old_files)))


def text_manifest(path, main):
    text = path.read_text()
    if main:
        found = re.search(r"AssetFileHash:\s*serializedVersion: 2\s*Hash: ([0-9a-f]{32})",text)
        if not found:
            raise ValueError("Expected generated asset-file hash in " + str(path))
        asset_hash = found[1]
        text = text[:found.start(1)] + "<derived asset hash>" + text[found.end(1):]
    else:
        asset_hash = None
    text,count = re.subn(r"(?m)^CRC: [0-9]+$", "CRC: <derived CRC>",text)
    if count != 1:
        raise ValueError("Expected one derived CRC in " + str(path))
    return text,asset_hash


for side,pack in (("baseline",baseline_pack),("candidate",candidate_pack)):
    text,asset_hash = text_manifest(pack/"ccl_bundle.manifest",True)
    manifest = UnityPy.load(str(pack/"Wardale 5AT"))
    objs = list(manifest.objects)
    record(collections.Counter(obj.type.name for obj in objs) == {"AssetBundle":1,"AssetBundleManifest":1},
           side + ": generated binary manifest contains only its two expected objects")
    normalized = {}
    for obj in objs:
        data = copy.deepcopy(obj.read_typetree())
        if obj.type.name == "AssetBundleManifest":
            record(data["AssetBundleNames"] == [(0,"ccl_bundle")] and len(data["AssetBundleInfos"]) == 1,
                   side + ": binary manifest declares only ccl_bundle")
            for identifier,info in data["AssetBundleInfos"]:
                value = bytes(info["AssetBundleHash"][f"bytes[{i}]"] for i in range(16)).hex()
                record(value == asset_hash, side + ": generated binary/text content hash agrees",hash=value)
                info["AssetBundleHash"] = "<derived asset hash>"
        normalized[obj.type.name] = data
    details[side + "_generated_manifest"] = normalized
record(details["baseline_generated_manifest"] == details["candidate_generated_manifest"],
       "Binary build manifest exact except cross-checked derived bundle content hash")

for name in sorted(set(old_files) & set(new_files)):
    old,new = old_files[name],new_files[name]
    if name == "ccl_bundle":
        continue
    if name in {"ccl_bundle.manifest","Wardale 5AT.manifest"}:
        record(text_manifest(old,name=="ccl_bundle.manifest")[0] == text_manifest(new,name=="ccl_bundle.manifest")[0],
               "Generated manifest exact except derived CRC/content hash: " + name)
    elif name == "Wardale 5AT":
        # Its sole content change is checked above against the corresponding
        # text hash; names, variant list, dependencies and all metadata exact.
        pass
    else:
        record(old.read_bytes() == new.read_bytes(), "Exact nonbundle payload file: " + name,
               baseline_sha256=sha(old.read_bytes()),candidate_sha256=sha(new.read_bytes()))

record((baseline_pack/"Wardale5ATPaints.dll").read_bytes() == (candidate_pack/"Wardale5ATPaints.dll").read_bytes(),
       "Compiled runtime byte-identical to frozen release; no decompilation exemption needed")
record((baseline_pack/"Info.json").read_bytes() == (candidate_pack/"Info.json").read_bytes(), "UMM Info.json byte-identical")
info = json.loads((candidate_pack/"Info.json").read_text())
record(info["Id"] == "PROTO5AT" and info["Version"] == "0.9.8" and info["Requirements"] == ["DVCustomCarLoader","DVCustomLicenses"],
       "Canonical 0.9.8 identity and existing dependency list retained")
details["audio_payload_changes"] = sorted(changed)
details["object_counts"] = dict(collections.Counter(obj.type.name for obj in after.env.objects))
details["payload_files"] = len(new_files)
report = {"baseline":str(a.baseline),"candidate":str(a.candidate),
          "baseline_sha256":sha(a.baseline.read_bytes()),"candidate_sha256":sha(a.candidate.read_bytes()),
          "checks":len(results),"failures":sum(not row["passed"] for row in results),"details":details,"results":results}
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
print(json.dumps({key:report[key] for key in ("checks","failures","baseline_sha256","candidate_sha256")},indent=2))
for row in results:
    if not row["passed"]:
        print(json.dumps(row))
sys.exit(bool(report["failures"]))
