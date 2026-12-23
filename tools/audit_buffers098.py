"""Bounded exported-bundle protection audit for the native moving-buffer change.

Usage: python audit_buffers098.py BASELINE/ccl_bundle CANDIDATE/ccl_bundle --out report.json

The allowlist is structural: four existing exposed pads may become visible;
exactly two fixed template housings per vehicle may be added; only buffer
triangles may be removed from chassis_R/tender_body and the two named tender
collision copies. All existing vertex/channel bytes remain protected. This is
an export regression audit, not proof of live coupling physics.
"""
from pathlib import Path
import collections
import copy
import json
import re
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
helper = (ROOT / "tools/audit_builtin094.py").read_text()
exec(compile(helper[:helper.index("b=Bundle(a.baseline)")], "bundle_helpers", "exec"))
from UnityPy.helpers.MeshHelper import MeshHandler
from UnityPy.helpers.ResourceReader import get_resource_data

results = []
details = {"scope": "Exact exported protection except the explicit native buffer changes; no live game claim.",
           "normalization": "Pointers use stable referenced identities. Generated glass damage mesh GUIDs, resource relocation offsets and AssetBundle preload indexing are packaging metadata; exact payload bytes remain compared."}


def record(ok, label, **data):
    results.append(dict(passed=bool(ok), check=label, **data))


def plain(path):
    return re.sub(r"@[0-9a-f]{12}(?=/|$)", "", path)


class ProtectedBundle(Bundle):
    def __init__(self, path):
        super().__init__(path)
        self.mesh_aliases = {}
        self.mesh_refs = collections.defaultdict(list)
        self.matrix_cache = {}
        self.stems = set()
        for obj in self.env.objects:
            if obj.type.name == "GameObject" and "/[BufferStems]" in plain(self.pathgo(obj.path_id)):
                self.stems.add(obj.path_id)
            if obj.type.name not in {"MeshFilter", "MeshCollider"}:
                continue
            tree = self.tree(obj.path_id)
            pointer = tree.get("m_Mesh", {})
            if not pointer.get("m_PathID") or pointer.get("m_FileID"):
                continue
            go = self.goid(obj.path_id)
            self.mesh_refs[pointer["m_PathID"]].append((obj.type.name, go, obj.path_id))
        for mesh, refs in self.mesh_refs.items():
            if refs and all(self.geometry_scope(kind, go) for kind, go, _ in refs):
                # The two tender collision copies shared one source mesh;
                # deliberate per-copy clones may no longer share asset IDs.
                # Their exact geometry is checked separately per reference.
                self.mesh_aliases[mesh] = ("buffer-index-edit@tender-collision" if all(kind == "MeshCollider" for kind, _, _ in refs)
                                          else "buffer-index-edit@" + digest(sorted((kind, self.pathgo(go)) for kind, go, _ in refs)))
        self.names.clear()

    def identity(self, i):
        if i in self.mesh_aliases:
            return "Mesh:" + self.mesh_aliases[i]
        return super().identity(i)

    def geometry_scope(self, kind, go):
        path = plain(self.pathgo(go))
        if kind == "MeshFilter":
            return ((path.startswith("PROTO5AT_template/") and "/chassis_R/" in path) or
                    (path.startswith("PROTO5AT_tender_template/") and "/tender_body/" in path))
        return path in {"PROTO5AT_tender_template/[colliders]/[walkable]/mc_tender_body",
                        "PROTO5AT_tender_template/[colliders]/[items]/mc_tender_body"}

    def transform(self, go):
        return next(c for c in self.comps(go) if self.objects[c].type.name in {"Transform", "RectTransform"})

    def matrix(self, t):
        if t not in self.matrix_cache:
            tree = self.tree(t)
            x, y, z, w = (tree["m_LocalRotation"][k] for k in "xyzw")
            rotation = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                                 [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                                 [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
            m = np.eye(4)
            m[:3, :3] = rotation @ np.diag([tree["m_LocalScale"][k] for k in "xyz"])
            m[:3, 3] = [tree["m_LocalPosition"][k] for k in "xyz"]
            parent = tree["m_Father"]["m_PathID"]
            self.matrix_cache[t] = self.matrix(parent) @ m if parent else m
        return self.matrix_cache[t]

    def stem_object(self, obj):
        go = obj.path_id if obj.type.name == "GameObject" else self.goid(obj.path_id)
        return go in self.stems


before, after = ProtectedBundle(a.baseline), ProtectedBundle(a.candidate)
PAD_PATHS = {"PROTO5AT_template/[coupler_rig_front]/Buffer_FL",
             "PROTO5AT_template/[coupler_rig_front]/Buffer_FR",
             "PROTO5AT_tender_template/[coupler_rig_rear]/Buffer_RL",
             "PROTO5AT_tender_template/[coupler_rig_rear]/Buffer_RR"}


def script_class(bundle, tree):
    return bundle.tree(tree["m_Script"]["m_PathID"])["m_ClassName"]


def explosion_rows(bundle, tree):
    rows = [(bundle.norm(row["swapMaterial"]), bundle.norm(row["affectedGameObjects"]))
            for row in tree["materialSwaps"]]
    flat = []
    offset = 0
    lengths = tree["affectedGosLengths"]
    valid = len(tree["mats"]) == len(lengths) and sum(lengths) == len(tree["affectedGos"])
    if valid:
        for material, length in zip(tree["mats"], lengths):
            flat.append((bundle.norm(material), bundle.norm(tree["affectedGos"][offset:offset+length])))
            offset += length
    record(valid and rows == flat, "native damage serialized backing arrays agree with explicit rows: " + bundle.pathgo(tree["m_GameObject"]["m_PathID"]))
    return rows


def stem_target(pointer):
    return isinstance(pointer, str) and "/[BufferStems]@" in pointer


def stable_tree(bundle, obj):
    tree = copy.deepcopy(bundle.tree(obj.path_id))
    kind = obj.type.name
    if kind == "Mesh" and tree.get("m_Name", "").startswith("damage_mesh_"):
        tree["m_Name"] = "damage_mesh_generated_GUID"
    if kind == "Texture2D":
        tree.pop("m_StreamData", None)
        tree["exact_image_sha256"] = sha(obj.read().get_image_data())
    elif kind == "AudioClip":
        resource = tree.pop("m_Resource")
        tree["exact_audio_sha256"] = sha(get_resource_data(resource["m_Source"], obj.assets_file,
                                                        resource["m_Offset"], resource["m_Size"]))
    elif kind in {"Transform", "RectTransform"}:
        # Only the two exterior roots gain a [BufferStems] child. Every existing
        # child, sibling order, parent reference and transform remains exact.
        go = bundle.goid(obj.path_id)
        if plain(bundle.pathgo(go)) in {"PROTO5AT_template", "PROTO5AT_tender_template"}:
            tree["m_Children"] = [p for p in tree["m_Children"] if bundle.goid(p["m_PathID"]) not in bundle.stems]
    elif kind == "MeshRenderer" and plain(bundle.pathgo(bundle.goid(obj.path_id))) in PAD_PATHS:
        tree["m_Enabled"] = 0
    elif kind == "MonoBehaviour" and script_class(bundle, tree) == "ExplosionModelHandlerProxy":
        rows = explosion_rows(bundle, tree)
        for key in ("materialSwaps", "mats", "affectedGos", "affectedGosLengths"):
            tree.pop(key)
        protected = [(mat, [go for go in targets if not stem_target(go)]) for mat, targets in rows]
        tree["exact_protected_material_target_pairs"] = sorted((mat, go) for mat, targets in protected for go in targets)
    return bundle.norm(tree)


def object_inventory(bundle, kind):
    rows = collections.Counter()
    for obj in bundle.env.objects:
        if obj.type.name != kind or bundle.stem_object(obj):
            continue
        rows[digest(stable_tree(bundle, obj))] += 1
    return rows


for side, bundle in (("baseline", before), ("candidate", after)):
    heads = {}
    for obj in bundle.env.objects:
        if obj.type.name == "MeshRenderer":
            path = plain(bundle.pathgo(bundle.goid(obj.path_id)))
            if path in PAD_PATHS:
                heads[path] = bundle.tree(obj.path_id)["m_Enabled"]
    record(set(heads) == PAD_PATHS and all(value == (side == "candidate") for value in heads.values()),
           side + ": exactly the four exposed-end native pads have expected visibility", values=heads)

# New holder trees are deliberately restricted to four single-renderer template
# housings and two empty roots. No new colliders, scripts or invisible helpers.
record(not before.stems, "baseline has no retained native BufferStems tree")
stem_paths = {plain(after.pathgo(go)): go for go in after.stems}
# The donor's positive-z pair is (2)/(3); its negative-z pair is
# Cylinder/(1). Names are incidental but checking them catches extra copies.
expected_stems = {"PROTO5AT_template/[BufferStems]", "PROTO5AT_template/[BufferStems]/Cylinder (2)",
                  "PROTO5AT_template/[BufferStems]/Cylinder (3)",
                  "PROTO5AT_tender_template/[BufferStems]", "PROTO5AT_tender_template/[BufferStems]/Cylinder",
                  "PROTO5AT_tender_template/[BufferStems]/Cylinder (1)"}
record(set(stem_paths) == expected_stems, "exactly two expected fixed template housings per exterior", paths=sorted(stem_paths))
stem_meshes, stem_materials = set(), set()
for path, go in sorted(stem_paths.items()):
    components = [after.objects[c].type.name for c in after.comps(go)]
    expected = ["Transform"] if path.endswith("/[BufferStems]") else ["Transform", "MeshFilter", "MeshRenderer"]
    record(collections.Counter(components) == collections.Counter(expected), "new native housing has only declared components: " + path, components=components)
    for component in after.comps(go):
        obj = after.objects[component]
        tree = after.tree(component)
        if obj.type.name == "MeshFilter" and not tree["m_Mesh"]["m_FileID"]:
            stem_meshes.add(tree["m_Mesh"]["m_PathID"])
        if obj.type.name == "MeshRenderer":
            record(bool(tree["m_Enabled"]), "fixed native housing renderer enabled: " + path)
            stem_materials.update(p["m_PathID"] for p in tree["m_Materials"] if not p["m_FileID"])

# Only the four new housing targets may extend native damage tables. Every old
# target/material pair is compared in the complete protected inventory below.
for obj in after.env.objects:
    if obj.type.name != "MonoBehaviour":
        continue
    tree = after.tree(obj.path_id)
    if script_class(after, tree) != "ExplosionModelHandlerProxy":
        continue
    stem_rows = [row for row in tree["materialSwaps"] if any(p["m_PathID"] in after.stems for p in row["affectedGameObjects"])]
    for row in stem_rows:
        targets = row["affectedGameObjects"]
        if all(p["m_PathID"] in after.stems for p in targets):
            stem_materials.add(row["swapMaterial"]["m_PathID"])
    targets = [p["m_PathID"] for row in stem_rows for p in row["affectedGameObjects"] if p["m_PathID"] in after.stems]
    root = plain(after.pathgo(tree["m_GameObject"]["m_PathID"]))
    expected = {go for path, go in stem_paths.items() if path.startswith(root + "/[BufferStems]/")}
    record(collections.Counter(targets) == collections.Counter(expected), "new fixed housings have exact native scorch coverage: " + root)


def resource_inventory(bundle, kind, excluded=()):
    return collections.Counter(digest(stable_tree(bundle, obj)) for obj in bundle.env.objects
                               if obj.type.name == kind and obj.path_id not in excluded)


def additions_only_in_stems(kind, permitted):
    old = resource_inventory(before, kind)
    new = resource_inventory(after, kind)
    missing = old - new
    extras = new - old
    permitted_rows = resource_inventory(after, kind, {o.path_id for o in after.env.objects
                                                    if o.type.name == kind and o.path_id not in permitted})
    record(not missing and not (extras - permitted_rows), kind + ": all existing assets exact; additions only referenced by the four native housings",
           removed=sum(missing.values()), added=sum(extras.values()))
    details[kind + "_new_assets"] = [{"name": after.tree(i).get("m_Name", ""), "sha256": digest(stable_tree(after, after.objects[i]))}
                                       for i in permitted if after.objects[i].type.name == kind and digest(stable_tree(after, after.objects[i])) in extras]


additions_only_in_stems("Material", stem_materials)

def target_references(bundle):
    return {(kind, bundle.pathgo(go)): (mesh, go) for mesh in bundle.mesh_aliases
            for kind, go, _ in bundle.mesh_refs[mesh]}


old_targets, new_targets = target_references(before), target_references(after)
record(set(old_targets) == set(new_targets), "exact authored render/collision mesh reference scopes retained")
removed_by_path = []
for reference in sorted(set(old_targets) & set(new_targets)):
    (old_id, go), (new_id, _) = old_targets[reference], new_targets[reference]
    old, new = before.tree(old_id), after.tree(new_id)
    path = plain(before.pathgo(go))
    # VertexData contains the complete interleaved positions, normals, tangents,
    # colours and UV0..7; compare raw bytes and the complete channel descriptor.
    record(old["m_VertexData"] == new["m_VertexData"], "exact complete vertex/channel bytes, including all UVs: " + path)
    mutable = {"m_Name", "m_IndexBuffer", "m_SubMeshes", "m_LocalAABB", "m_MeshMetrics[0]", "m_MeshMetrics[1]",
               "m_BakedConvexCollisionMesh", "m_BakedTriangleCollisionMesh"}
    record({k: v for k, v in old.items() if k not in mutable} == {k: v for k, v in new.items() if k not in mutable},
           "all other mesh data retained outside indices and derived bounds/cooking/metrics: " + path)
    old_mesh, new_mesh = MeshHandler(before.objects[old_id].read()), MeshHandler(after.objects[new_id].read())
    old_mesh.process(); new_mesh.process()
    old_triangles, new_triangles = old_mesh.get_triangles(), new_mesh.get_triangles()
    record(len(old_triangles) == len(new_triangles), "submesh count retained: " + path)
    record([(s["topology"], s.get("baseVertex", 0)) for s in old["m_SubMeshes"]] ==
           [(s["topology"], s.get("baseVertex", 0)) for s in new["m_SubMeshes"]],
           "submesh topology and base vertices retained: " + path)
    names = {old["m_Name"], old["m_Name"] + "_buffers098"}
    if reference[0] == "MeshCollider":
        # CreateAsset assigns the explicit persistent asset basename in
        # ApplyMovingBuffers098, after the three render-LOD clone assets.
        names.add("PROTO5AT_tender_buffer_collision_" + ("3" if "/[walkable]/" in path else "4"))
    record(new["m_Name"] in names,
           "mesh keeps authored identity or explicit buffer clone suffix: " + path)
    removed = []
    ordered = len(old_triangles) == len(new_triangles)
    for old_sub, new_sub in zip(old_triangles, new_triangles):
        cursor = 0
        for tri in old_sub:
            if cursor < len(new_sub) and tri == new_sub[cursor]:
                cursor += 1
            else:
                removed.append(tri)
        ordered = ordered and cursor == len(new_sub)
    record(ordered, "only triangle removal; retained indices/order/material slots preserved: " + path)
    if removed:
        points = np.c_[np.array(old_mesh.m_Vertices), np.ones(len(old_mesh.m_Vertices))] @ before.matrix(before.transform(go)).T
        vertices = points[np.array(removed).reshape(-1), :3]
        tender = path.startswith("PROTO5AT_tender_template/")
        depth = -vertices[:, 2] if tender else vertices[:, 2]
        back, front = (4.8745, 5.4265) if tender else (6.699, 7.251)
        valid = ((np.abs(vertices[:, 0]) >= .600-1e-5) & (np.abs(vertices[:, 0]) <= 1.130+1e-5) &
                 (vertices[:, 1] >= .750-1e-5) & (vertices[:, 1] <= 1.270+1e-5) &
                 (depth >= back-1e-5) & (depth <= front+1e-5))
        triangle_x = vertices[:, 0].reshape(-1, 3)
        single_side = ((triangle_x > 0).all(axis=1) | (triangle_x < 0).all(axis=1)).all()
        record(valid.all() and single_side, "every removed triangle is wholly inside one explicit buffer volume: " + path,
               triangles=len(removed), bounds_min=vertices.min(axis=0).tolist(), bounds_max=vertices.max(axis=0).tolist())
        record((triangle_x < 0).any() and (triangle_x > 0).any(), "both baked buffer sides removed: " + path)
        removed_by_path.append(dict(path=path, triangles=len(removed), mesh_name=old["m_Name"]))
record(sum("/chassis_R/" in row["path"] for row in removed_by_path) == 3,
       "baked locomotive buffer pair removed from all three LODs")
record(sum("/tender_body/" in row["path"] for row in removed_by_path) == 3,
       "baked tender buffer pair removed from all three LODs")
record(sum("/mc_tender_body" in row["path"] for row in removed_by_path) == 2,
       "exactly two tender collision copies lose only rigid buffer triangles")
details["index_only_edits"] = removed_by_path

old_mesh = resource_inventory(before, "Mesh", before.mesh_aliases)
new_mesh = resource_inventory(after, "Mesh", after.mesh_aliases)
allowed_new = resource_inventory(after, "Mesh", set(after.objects)-stem_meshes)
record(not (old_mesh-new_mesh) and not ((new_mesh-old_mesh)-allowed_new),
       "every other mesh exact, including running gear, windows, gadgets and generated glass damage geometry",
       removed=sum((old_mesh-new_mesh).values()), added=sum((new_mesh-old_mesh).values()))

kinds = {o.type.name for o in before.env.objects} | {o.type.name for o in after.env.objects}
for kind in sorted(kinds - {"AssetBundle", "Mesh", "Material"}):
    left, right = object_inventory(before, kind), object_inventory(after, kind)
    record(left == right, kind + ": full protected content retained outside declared housing additions and four visibility flags",
           baseline=sum(left.values()), candidate=sum(right.values()), removed=sum((left-right).values()), added=sum((right-left).values()))
    if left != right:
        details[kind + "_changed_identities"] = []
        for side, bundle, differing in (("baseline", before, left-right), ("candidate", after, right-left)):
            for obj in bundle.env.objects:
                if obj.type.name == kind and not bundle.stem_object(obj) and digest(stable_tree(bundle, obj)) in differing:
                    details[kind + "_changed_identities"].append({"side": side, "identity": bundle.identity(obj.path_id)})


def container(bundle):
    tree = bundle.tree(next(o.path_id for o in bundle.env.objects if o.type.name == "AssetBundle"))
    return {key: bundle.norm(value["asset"]) for key, value in tree["m_Container"]}, tree["m_Dependencies"]


old_container, old_deps = container(before)
new_container, new_deps = container(after)
record(old_container == new_container, "all exported named container identities retained")
record(old_deps == new_deps, "bundle dependency names retained")
baseline_pack, candidate_pack = a.baseline.parent, a.candidate.parent
old_info, new_info = (json.loads((pack / "Info.json").read_text()) for pack in (baseline_pack, candidate_pack))
record(old_info == new_info, "UMM manifest exact")
record(new_info["Id"] == "PROTO5AT" and new_info["Version"] == "0.9.8", "local 0.9.8 canonical identity retained")
record(new_info["Requirements"] == ["DVCustomCarLoader", "DVCustomLicenses"], "existing dependency set retained")
for name in ("Wardale5ATPaints.dll",):
    record((baseline_pack / name).read_bytes() == (candidate_pack / name).read_bytes(), "exact runtime DLL retained; burner/audio/paint implementation unchanged: " + name)
paints = [{p.relative_to(pack / "BuiltinPaints").as_posix(): sha(p.read_bytes())
           for p in (pack / "BuiltinPaints").rglob("*") if p.is_file()} for pack in (baseline_pack, candidate_pack)]
record(paints[0] == paints[1], "every built-in paint configuration and texture file exact")
record(not list(candidate_pack.rglob("*.zip")), "candidate payload contains no ZIP")
report = {"baseline": str(a.baseline), "candidate": str(a.candidate),
          "baseline_sha256": sha(a.baseline.read_bytes()), "candidate_sha256": sha(a.candidate.read_bytes()),
          "checks": len(results), "failures": sum(not row["passed"] for row in results), "details": details, "results": results}
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
print(json.dumps({key: report[key] for key in ("checks", "failures", "baseline_sha256", "candidate_sha256")}, indent=2))
for row in results:
    if not row["passed"]:
        print(json.dumps(row))
sys.exit(bool(report["failures"]))
