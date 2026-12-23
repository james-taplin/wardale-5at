"""Compare exported 0.9.2/0.9.3 simulation and lamp data without Editor callbacks.

Only the cold tender-master default and the cab-light distance ancestor may
change. Static casing meshes are deliberately outside this audit's scope.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/asset_reader"))
import UnityPy


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


class Bundle:
    def __init__(self, path):
        self.path = Path(path)
        self.env = UnityPy.load(str(self.path))
        self.objects = {o.path_id: o for o in self.env.objects}
        self.trees = {}
        self.classes = collections.defaultdict(list)
        self.gate_ids = set()
        for obj in self.objects.values():
            if obj.type.name == "MonoBehaviour":
                self.classes[self.class_of(obj.path_id)].append(obj.path_id)
        self.transforms = {}
        for obj in self.objects.values():
            if obj.type.name in ("Transform", "RectTransform"):
                self.transforms[self.pid(self.tree(obj.path_id)["m_GameObject"])] = obj.path_id

    def tree(self, pid):
        if pid not in self.trees:
            self.trees[pid] = self.objects[pid].read_typetree()
        return self.trees[pid]

    @staticmethod
    def pid(ref):
        if ref["m_FileID"]:
            raise ValueError("Unexpected external prefab reference: " + str(ref))
        return ref["m_PathID"]

    def class_of(self, pid):
        obj = self.objects[pid]
        if obj.type.name != "MonoBehaviour":
            return obj.type.name
        return self.tree(self.pid(self.tree(pid)["m_Script"]))["m_ClassName"]

    def go(self, component):
        return self.pid(self.tree(component)["m_GameObject"])

    def parent(self, go):
        tf = self.tree(self.transforms[go])
        father = self.pid(tf["m_Father"])
        return self.go(father) if father else 0

    def path_of(self, go, canonical=True):
        names = []
        visited = set()
        while go:
            if go in visited:
                raise ValueError("Cyclic transform ancestry")
            visited.add(go)
            if not canonical or go not in self.gate_ids:
                names.append(self.tree(go)["m_Name"])
            go = self.parent(go)
        return "/".join(reversed(names))

    def ancestor(self, ancestor, child):
        while child:
            child = self.parent(child)
            if child == ancestor:
                return True
        return False

    def identity(self, pid):
        if not pid:
            return None
        obj = self.objects[pid]
        d = self.tree(pid)
        identity = {"type": self.class_of(pid)}
        if obj.type.name == "GameObject":
            identity["path"] = self.path_of(pid)
        elif "m_GameObject" in d and self.pid(d["m_GameObject"]):
            identity["path"] = self.path_of(self.pid(d["m_GameObject"]))
            for field in ("ID", "id", "portId", "controlId", "connectionTag"):
                if field in d:
                    identity[field] = d[field]
        else:
            identity["name"] = (d.get("ID") or d.get("id") or d.get("m_Name")
                                or d.get("m_ParsedForm", {}).get("m_Name", ""))
        return identity

    def normalize(self, value):
        if isinstance(value, dict):
            if set(value) == {"m_FileID", "m_PathID"}:
                return self.identity(self.pid(value))
            return {k: self.normalize(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [self.normalize(v) for v in value]
        if isinstance(value, (bytes, bytearray)):
            return {"bytes_sha256": hashlib.sha256(value).hexdigest()}
        return value

    def inventory(self, classes, expected_cold_master=False, omit=None):
        rows = collections.defaultdict(list)
        for cls in sorted(classes):
            for pid in self.classes.get(cls, []):
                d = dict(self.tree(pid))
                if expected_cold_master and cls == "ExternalControlDefinitionProxy" and d.get("ID") == "fiveATOilMaster":
                    d["defaultValue"] = 0.0
                if omit:
                    for key in omit.get(cls, ()):
                        d.pop(key, None)
                # These two references are represented in the identity key;
                # a differing serialized Script PathID is not a semantic change.
                d.pop("m_Script", None)
                d.pop("m_GameObject", None)
                normalized = self.normalize(d)
                for key, val in tuple(normalized.items()):
                    if key.lower().endswith("json") and isinstance(val, str) and val:
                        normalized[key] = json.loads(val)
                key = json.dumps(self.identity(pid), sort_keys=True)
                rows[key].append(normalized)
        return {k: sorted(v, key=digest) for k, v in rows.items()}

    def raw_type_inventory(self, kind):
        rows = collections.defaultdict(list)
        for obj in self.objects.values():
            if obj.type.name != kind:
                continue
            d = dict(self.tree(obj.path_id))
            d.pop("m_GameObject", None)
            rows[json.dumps(self.identity(obj.path_id), sort_keys=True)].append(self.normalize(d))
        return {k: sorted(v, key=digest) for k, v in rows.items()}

    def warning_materials(self):
        ids = set()
        for host in self.classes["IndicatorModelChangerProxy"]:
            d = self.tree(host)
            go = self.go(host)
            if "Fuel cut warning" not in self.path_of(go):
                continue
            gos = [go] + [self.pid(x) for x in d["indicatorModels"]]
            for target in gos:
                for ref in self.tree(target)["m_Component"]:
                    component = self.pid(ref["component"])
                    if self.class_of(component) == "MeshRenderer":
                        ids.update(self.pid(x) for x in self.tree(component)["m_Materials"])
        return sorted((self.normalize(self.tree(pid)) for pid in ids), key=digest)

    def warning_presentation(self):
        rows = {}
        for host in self.classes["IndicatorModelChangerProxy"]:
            d = self.tree(host)
            go = self.go(host)
            if "Fuel cut warning" not in self.path_of(go):
                continue
            for target in [go] + [self.pid(x) for x in d["indicatorModels"]]:
                gd = self.tree(target)
                row = {key: gd[key] for key in ("m_IsActive", "m_Layer")}
                row["components"] = []
                for ref in gd["m_Component"]:
                    component = self.pid(ref["component"])
                    if self.class_of(component) in ("Transform", "MeshRenderer", "MeshFilter"):
                        cd = dict(self.tree(component))
                        cd.pop("m_GameObject", None)
                        row["components"].append(self.normalize(cd))
                rows[self.path_of(target)] = row
        return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    results = []

    def check(ok, message, detail=None):
        row = {"passed": bool(ok), "check": message}
        if detail is not None:
            row["detail"] = detail
        results.append(row)

    def compare(before, after, message):
        changes = []
        for key in sorted(set(before) | set(after)):
            if before.get(key) != after.get(key):
                changes.append({"identity": key, "baseline": before.get(key), "candidate": after.get(key)})
        check(not changes, message, changes if changes else None)

    try:
        old, new = Bundle(args.baseline), Bundle(args.candidate)
        for b, version in ((old, "0.9.2"), (new, "0.9.3")):
            packs = b.classes["CustomCarPack"]
            check(len(packs) == 1 and b.tree(packs[0])["Version"] == version,
                  "Explicit " + version + " exported baseline/candidate identity")
        masters = []
        for b, expected in ((old, 1.0), (new, 0.0)):
            matches = [b.tree(p) for p in b.classes["ExternalControlDefinitionProxy"]
                       if b.tree(p).get("ID") == "fiveATOilMaster"]
            check(len(matches) == 1 and matches[0]["defaultValue"] == expected,
                  "Tender cold master default is " + str(expected))
            check(len(matches) == 1 and bool(matches[0]["saveState"]),
                  "Tender retains native saved-state restoration in " + str(expected) + " baseline")
            masters.append(matches)

        old_cabs = old.classes["CabLightsControllerProxy"]
        new_cabs = new.classes["CabLightsControllerProxy"]
        check(len(old_cabs) == len(new_cabs) == 1, "One normal cab power controller in each export")
        if len(old_cabs) == len(new_cabs) == 1:
            old_lights = [old.pid(x) for x in old.tree(old_cabs[0])["lights"]]
            new_lights = [new.pid(x) for x in new.tree(new_cabs[0])["lights"]]
            old_opt = [p for p in old.classes["CarLightsOptimizerProxy"] if old.tree(p)["cabLights"]]
            new_opt = [p for p in new.classes["CarLightsOptimizerProxy"] if new.tree(p)["cabLights"]]
            check(len(old_opt) == len(new_opt) == 1 and len(old_lights) == len(new_lights) == 1,
                  "Exactly one engine cab optimizer and switched point-light target")
            if len(old_opt) == len(new_opt) == len(old_lights) == len(new_lights) == 1:
                before = [old.pid(x) for x in old.tree(old_opt[0])["cabLights"]]
                after = [new.pid(x) for x in new.tree(new_opt[0])["cabLights"]]
                check(before == old_lights, "0.9.2 exhibits the same-object distance/power conflict")
                check(len(after) == 1 and after[0] != new_lights[0] and new.ancestor(after[0], new_lights[0]),
                      "0.9.3 uses a separate distance ancestor, matching native DE2/S060")
                if len(after) == 1 and after[0] != new_lights[0] and new.ancestor(after[0], new_lights[0]):
                    gate = after[0]
                    new.gate_ids.add(gate)
                    transform = new.tree(new.transforms[gate])
                    check(transform["m_LocalPosition"] == {"x": 0.0, "y": 0.0, "z": 0.0}
                          and transform["m_LocalRotation"] == {"x": 0.0, "y": 0.0, "z": 0.0, "w": 1.0}
                          and transform["m_LocalScale"] == {"x": 1.0, "y": 1.0, "z": 1.0},
                          "Distance ancestor has identity pose and cannot relocate the lamp")
                    gate_components = [new.class_of(new.pid(x["component"])) for x in new.tree(gate)["m_Component"]]
                    check(gate_components == ["Transform"], "Distance gate introduces no light, controller or runtime component")

        all_classes = set(old.classes) | set(new.classes)
        definitions = {cls for cls in all_classes if cls.endswith(("Definition", "DefinitionProxy"))}
        compare(old.inventory(definitions, expected_cold_master=True), new.inventory(definitions),
                "All other simulation data, fuses, serialized JSON, execution order and port connections are unchanged")
        controls = {cls for cls in all_classes if any(x in cls for x in ("PortFeeder", "FuseFeeder", "KeyboardInput", "ControlProxy", "ControlsReader", "ControlsOverrider", "PortsOverrider"))}
        controls.update({"LeverProxy", "ToggleSwitchProxy", "PullerProxy", "ButtonProxy", "Screw", "HandbrakeFeederProxy",
                         "BroadcastPortValueProviderProxy", "BroadcastPortValueConsumerProxy", "ResourceContainerProxy",
                         "InteriorControlsManagerProxy", "LocoIndicatorReaderProxy", "ParticlesPortReadersControllerProxy"})
        compare(old.inventory(controls), new.inventory(controls),
                "All existing control/feeders, broadcast wiring, resource containers and control-reader bindings are unchanged")
        indicators = {cls for cls in all_classes if cls.startswith("Indicator") or cls.startswith("Lamp")}
        compare(old.inventory(indicators), new.inventory(indicators),
                "All indicator/emission/FUEL CUT ports, fuse gates, models and ranges are unchanged")
        compare({"materials": old.warning_materials()}, {"materials": new.warning_materials()},
                "FUEL CUT physical/lit material properties, shader and emission are unchanged")
        compare(old.warning_presentation(), new.warning_presentation(),
                "FUEL CUT model activation, lens mesh/pose and renderer visibility/material references are unchanged")
        headlights = {cls for cls in all_classes if cls.startswith("Headlight")}
        compare(old.inventory(headlights), new.inventory(headlights),
                "All native headlight selectors, settings, optics, fuse and beam bindings are unchanged")
        compare(old.inventory({"CabLightsControllerProxy"}), new.inventory({"CabLightsControllerProxy"}),
                "Cab power controller retains its controls, fuses, light/material references and thresholds")
        compare(old.inventory({"CarLightsOptimizerProxy"}, omit={"CarLightsOptimizerProxy": ("cabLights",)}),
                new.inventory({"CarLightsOptimizerProxy"}, omit={"CarLightsOptimizerProxy": ("cabLights",)}),
                "Cab/headlight optimizer keeps all existing distance/beam settings")
        compare(old.raw_type_inventory("Light"), new.raw_type_inventory("Light"),
                "All point-light/beam component properties and bindings are unchanged")
        compare(old.inventory({"ItemLightProxy"}), new.inventory({"ItemLightProxy"}),
                "Cab light ItemLight binding is unchanged")

        # Explicitly retain each switched lamp/lens local pose after aliasing the
        # sole new identity ancestor, rather than allowing arbitrary pose changes.
        def cab_poses(bundle):
            rows = {}
            for go, tf in bundle.transforms.items():
                if bundle.tree(go)["m_Name"] in ("Cab light", "Cab lamp live lens"):
                    d = bundle.tree(tf)
                    rows[bundle.path_of(go)] = {k: d[k] for k in ("m_LocalPosition", "m_LocalRotation", "m_LocalScale")}
            return rows
        compare(cab_poses(old), cab_poses(new), "Existing switched light/lens positions, rotations and scales are unchanged")
    except Exception as exc:
        check(False, "Audit could not complete", {"exception": type(exc).__name__, "message": str(exc)})

    report = {
        "baseline": str(args.baseline), "candidate": str(args.candidate),
        "baseline_sha256": hashlib.sha256(args.baseline.read_bytes()).hexdigest() if args.baseline.is_file() else None,
        "candidate_sha256": hashlib.sha256(args.candidate.read_bytes()).hexdigest() if args.candidate.is_file() else None,
        "scope": "Serialized exported data only; static casing geometry is audited separately. No game startup, saved-game or rain/light visual acceptance claim.",
        "checks": len(results), "failures": sum(not r["passed"] for r in results), "results": results,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, indent=2))
    return 1 if report["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
