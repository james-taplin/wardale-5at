using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Replays the native ladder-entry ownership transition, not a complete
    // controller/input bootstrap. The source bundle is the failing live build.
    public static void CheckLadderOwnership098()
    {
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        var output = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("reference/cp85_live_probe_20261019/ladder-native");
        Directory.CreateDirectory(output);
        var report = new StringBuilder(); int checks = 0, failures = 0;
        Action<bool, string> check = (ok, label) => { checks++; if (!ok) failures++; report.AppendLine((ok ? "PASS " : "FAIL ") + label); };
        ResolveEventHandler resolver = (sender, args) => {
            string file = new AssemblyName(args.Name).Name + ".dll";
            foreach (string dir in new[] { managed, @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader" })
                if (File.Exists(Path.Combine(dir, file))) return Assembly.LoadFrom(Path.Combine(dir, file));
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        AssetBundle bundle = null;
        try {
            Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
            Assembly.LoadFrom(Path.Combine(managed, "DV.CharacterController.dll"));
            string path = Environment.GetEnvironmentVariable("PROTO_MOTION_BUNDLE") ?? OutPath("build_out/release098/Wardale 5AT/ccl_bundle");
            bundle = AssetBundle.LoadFromFile(path);
            var pack = bundle.LoadAllAssets<CustomCarPack>().Single(); pack.AfterImport();
            bool expectFixed = Environment.GetEnvironmentVariable("PROTO_LADDER_EXPECT_FIXED") == "1";
            foreach (var variant in pack.Cars.SelectMany(c => c.liveries).Where(v => v.id == "PROTO5AT" || v.id == "PROTO5AT_tender")) {
                variant.AfterImport();
                foreach (bool repairClone in expectFixed ? new[] { false } : new[] { false, true }) {
                    GameObject car = null, interior = null, player = null, camera = null;
                    string label = variant.id + (repairClone ? " corrected clone" : " exact bundle");
                    try {
                        car = Object.Instantiate(variant.prefab); car.SetActive(false);
                        var walk = car.transform.Find("[colliders]/[walkable]");
                        var ladders = car.transform.Find("[5AT ladders]") ?? walk.Find("[5AT ladders]");
                        if (!ladders) throw new InvalidOperationException("Missing ladder routes " + label);
                        var poses = ladders.Cast<Transform>().ToDictionary(t => t.name, t => Tuple.Create(t.position, t.rotation, t.GetComponent<BoxCollider>().size));
                        if (repairClone) ladders.SetParent(walk, true);
                        interior = new GameObject("Native independent interior " + label);
                        var nativeCols = car.AddComponent(T("TrainCarColliders"));
                        Walking098Set(nativeCols, "interior", interior.transform);
                        Walking098Set(nativeCols, "carColliderRoot", car.transform.Find("[colliders]"));
                        T("TrainCarColliders").GetMethod("Setup_Walkable", BF).Invoke(nativeCols, null);
                        player = new GameObject("Native ladder transition player"); player.SetActive(false);
                        var capsule = player.AddComponent<CharacterController>();
                        var provider = player.AddComponent(MovingCabProviderType());
                        var fpc = player.AddComponent(Walking098Suppress(T("CustomFirstPersonController")));
                        Walking098Set(fpc, "provider", provider);
                        var carry = player.AddComponent(Walking098Suppress(T("CharacterReparenting")));
                        Walking098Set(carry, "charController", capsule); Walking098Set(carry, "fpsController", fpc);
                        camera = new GameObject("Native ladder transition camera");
                        Walking098Set(carry, "cameraHolder", camera.transform);
                        bool corrected = expectFixed || repairClone;
                        check(ladders.childCount == (variant.id == "PROTO5AT" ? 4 : 3), label + " every boarding route retained");
                        foreach (Transform ladder in ladders) {
                            player.transform.SetParent(interior.transform); camera.transform.SetParent(interior.transform);
                            var owner = ladder.GetComponentInParent(T("DV.CharacterReparentTarget"));
                            check((bool)owner == corrected, label + " " + ladder.name + " native ladder owner " + (owner ? "present" : "missing"));
                            var pose = poses[ladder.name];
                            check((pose.Item1 - ladder.position).sqrMagnitude < 1e-10f && Quaternion.Angle(pose.Item2, ladder.rotation) < .001f &&
                                  pose.Item3 == ladder.GetComponent<BoxCollider>().size,
                                  label + " " + ladder.name + " trigger pose and size preserved");
                            T("CharacterReparenting").GetMethod("OnClimbingLaddersChanged", BF).Invoke(carry, new object[] { true, ladder });
                            check(corrected ? player.transform.parent == interior.transform : !player.transform.parent,
                                  label + " " + ladder.name + (corrected ? " native entry retains interior parent" : " reproduces native entry clearing parent"));
                        }
                    }
                    finally {
                        if (player) Object.DestroyImmediate(player); if (camera) Object.DestroyImmediate(camera);
                        if (interior) Object.DestroyImmediate(interior); if (car) Object.DestroyImmediate(car);
                    }
                }
            }
            report.AppendLine("BOUNDARY: exact bundle ladder transforms and actual native Setup_Walkable/OnClimbingLaddersChanged/ReparentTo methods. Player starts with an interior parent to isolate entry, with inactive controller and dummy provider. This does not exercise physical trigger dispatch, full PlayerManager/HUD, input scheduling, track motion or prove live high-speed acceptance.");
        }
        catch (Exception e) { failures++; report.AppendLine("EXCEPTION " + e); }
        finally { if (bundle) bundle.Unload(true); AppDomain.CurrentDomain.AssemblyResolve -= resolver; }
        report.AppendLine("Checks: " + checks + "; failures: " + failures);
        File.WriteAllText(Path.Combine(output, "ladder-ownership098.txt"), report.ToString());
        EditorApplication.Exit(failures == 0 ? 0 : 1);
    }
}
