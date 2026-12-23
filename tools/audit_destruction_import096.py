"""Read-only exported-data audit of 5AT explosion targets after CCL import.

The runtime regression executes CCL itself. This separate audit establishes that
the exported flattened target table contains the exact corrected source data.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/asset_reader"))
import UnityPy


class Bundle:
    def __init__(self, path):
        self.bundle_path = Path(path)
        self.env = UnityPy.load(str(self.bundle_path))
        self.objects = {o.path_id: o for o in self.env.objects}
        self.cache = {}

    def tree(self, value):
        if isinstance(value, dict):
            assert value["m_FileID"] == 0
            value = value["m_PathID"]
        if value not in self.cache:
            self.cache[value] = self.objects[value].read_typetree()
        return self.cache[value]

    def class_name(self, value):
        if self.objects[value].type.name != "MonoBehaviour":
            return self.objects[value].type.name
        return self.tree(self.tree(value)["m_Script"])["m_ClassName"]

    def components(self, game_object):
        return [row["component"]["m_PathID"] for row in self.tree(game_object)["m_Component"]]

    def path(self, game_object):
        data = self.tree(game_object)
        transform = next(self.tree(c) for c in self.components(game_object) if self.class_name(c) == "Transform")
        parent = transform["m_Father"]["m_PathID"]
        return (self.path(self.tree(parent)["m_GameObject"]) + "/" if parent else "") + data["m_Name"]

    def variants(self):
        result = {}
        for obj in self.env.objects:
            if obj.type.name != "MonoBehaviour" or self.class_name(obj.path_id) != "CustomCarVariant":
                continue
            variant = self.tree(obj.path_id)
            root = variant["prefab"]
            handlers = [c for c in self.components(root) if self.class_name(c) == "ExplosionModelHandlerProxy"]
            assert len(handlers) == 1
            handler = self.tree(handlers[0])
            targets = [self.path(ref).split("/", 1)[1] for ref in handler["affectedGos"]]
            public_targets = [self.path(ref).split("/", 1)[1] for row in handler["materialSwaps"] for ref in row["affectedGameObjects"]]
            assert targets == public_targets, "public and flattened explosion target arrays differ"
            target_ids = [ref["m_PathID"] for ref in handler["affectedGos"]]
            assert len(set(target_ids)) == len(target_ids), "duplicate explosion target reference"
            assert sum(handler["affectedGosLengths"]) == len(targets)
            result[variant["id"]] = {"variant": variant, "targets": targets}
        assert set(result) == {"PROTO5AT", "PROTO5AT_tender"}
        return result


def survives(variant, path):
    parts = path.split("/")
    if parts[0] in ("[car plate anchor1]", "[car plate anchor2]"):
        return len(parts) == 1
    if parts[0] not in ("[coupler_rig_front]", "[coupler_rig_rear]"):
        return True
    front = parts[0] == "[coupler_rig_front]"
    if variant["BufferType"] != 10000 or variant["HideFrontCoupler" if front else "HideBackCoupler"]:
        return False
    return len(parts) > 1 and parts[1] in (("Buffer_FL", "Buffer_FR") if front else ("Buffer_RL", "Buffer_RR"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--expect-old-defect", action="store_true")
    args = parser.parse_args()
    bundle = Bundle(args.bundle)
    variants = bundle.variants()
    baseline = Bundle(args.baseline).variants() if args.baseline else None
    checks = []
    result = {"bundle": str(args.bundle), "sha256": hashlib.sha256(args.bundle.read_bytes()).hexdigest(), "cars": {}}
    for car_id, row in variants.items():
        variant, targets = row["variant"], row["targets"]
        doomed = [path for path in targets if not survives(variant, path)]
        pads = [path for path in targets if path.split("/")[0].startswith("[coupler_rig_") and survives(variant, path)]
        checks.append({"pass": len(doomed) == (10 if args.expect_old_defect else 0), "message": car_id + " expected disposable-reference count"})
        checks.append({"pass": len(pads) == 2, "message": car_id + " retains two real pads moved by CCL"})
        if baseline:
            expected = [path for path in baseline[car_id]["targets"] if survives(baseline[car_id]["variant"], path)]
            checks.append({"pass": targets == expected, "message": car_id + " exact original surviving target order retained"})
        result["cars"][car_id] = {"targets": len(targets), "predicted_destroyed_targets": doomed, "surviving_buffer_targets": pads}
    result["checks"] = checks
    result["failures"] = sum(not row["pass"] for row in checks)
    result["scope"] = "Raw exported serialization only; native CCL processor execution and native handler behavior are verified separately by CheckDestructionImportLifecycle. Zero health is not the native isExploded appearance state."
    output = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)
    return 1 if result["failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
