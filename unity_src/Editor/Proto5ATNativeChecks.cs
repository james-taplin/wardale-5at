using System;
using System.IO;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Editor-only checks against the installed simulation assemblies. Never shipped in the pack.
    public static void CheckNativePower()
    {
        var report = new StringBuilder(); int code = 0, checks = 0;
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string ccl = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolver = (sender, e) => {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (string dir in new[] { managed, ccl })
                if (File.Exists(Path.Combine(dir, name))) return Assembly.LoadFrom(Path.Combine(dir, name));
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolver;
        try
        {
            Assembly.LoadFrom(Path.Combine(managed, "DV.Simulation.dll"));
            Assembly.LoadFrom(Path.Combine(ccl, "CCL.Importer.dll"));
            Action<bool, string> check = (ok, message) => { report.AppendLine((ok ? "PASS " : "FAIL ") + message); checks++; if (!ok) code = 1; };
            foreach (float step in new[] { .02f, .1f, .5f, 1f, 3f })
            foreach (float difficulty in new[] { 0f, 1f, 2f })
            {
                var sample = NativeChargeRun(0, 10, 1, 600, step, difficulty);
                check(Mathf.Abs(sample - 3) < .002f, "flat battery: 600 s at 5 kW; step=" + step + ", difficulty=" + difficulty + ", actual MJ=" + sample);
            }
            check(Mathf.Abs(NativeChargeRun(9.99f, 10, 1, 60, .1f, 1) - 10) < .00001f, "charge is capped at capacity");
            check(Mathf.Abs(NativeChargeRun(2, 10, 0, 60, .1f, 1) - 2) < .00001f, "dynamo off adds no charge");
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab");
            using(var graph = new PhysicsGraph(prefab,new[]{"fiveATLightSelector","fiveATGatedOilFeed"},new System.Collections.Generic.Dictionary<string,float>{{"oilValve.EXT_IN",.6f},{"fiveATOilSupply.MASTER",1f}}))
            {
                const string select="fiveATLightSelector.HEADLIGHTS_EXT_IN";
                const string front="fiveATLightSelector.FRONT_HEADLIGHTS_EXT_IN";
                const string rear="fiveATLightSelector.REAR_HEADLIGHTS_EXT_IN";
                check(graph.Read(select)==.5f && graph.Read(front)==0 && graph.Read(rear)==0,"new lamp selector starts centre-off at both ends");
                // Expected visible lamp states, independent of the builder's table.
                float[] expectedFront={.25f,.25f,.25f,0f,.5f,.75f,1f};
                float[] expectedRear={1f,.75f,.5f,0f,.25f,.25f,.25f};
                for(int i=0;i<7;i++) {
                    NativeSet(graph.ports[select],i/6f); graph.Tick(.1f);
                    check(Mathf.Approximately(graph.Read(front),expectedFront[i]) && Mathf.Approximately(graph.Read(rear),expectedRear[i]),"seven-position lighting mode "+i+" gives expected front/rear colours and levels");
                    var decoder=graph.sims["fiveATLightSelector"];
                    var saved=decoder.GetType().GetMethod("GetSaveStateData").Invoke(decoder,null);
                    NativeSet(graph.ports[select],i==3?1f:.5f);
                    decoder.GetType().GetMethod("SetSaveStateData").Invoke(decoder,new[]{saved});
                    check(Mathf.Approximately(graph.Read(select),i/6f) && Mathf.Approximately(graph.Read(front),expectedFront[i]) && Mathf.Approximately(graph.Read(rear),expectedRear[i]),"lamp selector save/load restores mode "+i);
                }
                NativeSet(graph.ports[select],.49f);
                check(graph.Read(front)==0 && graph.Read(rear)==0,"near-centre analogue input selects all-off");
                NativeSet(graph.ports[select],.84f);
                check(graph.Read(front)==.75f && graph.Read(rear)==.25f,"between-notch input selects nearest forward dipped with single red rear");
                check(Mathf.Abs(graph.Read("fiveATGatedOilFeed.MUL_OUT")-.6f)<.0001f,"open tender master passes adjustable cab oil feed");
                NativeSet(graph.ports["fiveATOilSupply.MASTER"],0);graph.Tick(.1f);
                check(graph.Read("fiveATGatedOilFeed.MUL_OUT")==0,"closed/disconnected tender master blocks burner command");
            }
            check(Mathf.Abs(NativeChargeRun(0, 10, .5f, 600, .1f, 1) - 1.5f) < .002f, "half dynamo flow produces 2.5 kW");
            check(Mathf.Abs(NativeChargeRun(0, 10, 1, 600, .1f, 1, true) - 3) < .002f, "native container save/load preserves charge");
        }
        catch (Exception e) { code = 1; report.AppendLine(e.ToString()); }
        finally { AppDomain.CurrentDomain.AssemblyResolve -= resolver; }
        report.AppendLine("Checks: " + checks + "; exit code: " + code);
        File.WriteAllText(OutPath("build_out/native-power-checks.txt"), report.ToString());
        EditorApplication.Exit(code);
    }

    static object NativePortDef(string id, string kind) => Activator.CreateInstance(T("LocoSim.Definitions.PortDefinition"),
        Enum.Parse(T("LocoSim.Definitions.PortType"), kind), Enum.ToObject(T("LocoSim.Definitions.PortValueType"), 100), id);
    static object NativePort(string id, float value, string kind = "READONLY_OUT") => Activator.CreateInstance(T("LocoSim.Implementations.Port"), "test", NativePortDef(id, kind), value);
    static object NativeField(object o, string name) => o.GetType().GetField(name, BF).GetValue(o);
    static float NativeValue(object port) => (float)port.GetType().GetProperty("Value").GetValue(port);
    static object NativeContainer(float initial, float capacity) => Activator.CreateInstance(T("LocoSim.Implementations.ResourceContainer"),
        "testCharge", Enum.ToObject(T("LocoSim.Resources.ResourceContainerType"), 5), initial, capacity,
        NativePortDef("REFILL_EXT_IN", "EXTERNAL_IN"), NativePortDef("CONSUME_EXT_IN", "EXTERNAL_IN"),
        NativePortDef("AMOUNT", "READONLY_OUT"), NativePortDef("NORMALIZED", "READONLY_OUT"), NativePortDef("CAPACITY", "READONLY_OUT"));
    static float NativeChargeRun(float initial, float capacity, float flow, float seconds, float step, float difficulty, bool roundTrip = false)
    {
        var holder = new GameObject("Native simulation check");
        try
        {
            var def = holder.AddComponent(T("CCL.Importer.Components.Simulation.SteamMechanicalStokerDefinitionInternal"));
            SetField(def, "ID", "testCharger"); SetField(def, "MaxTransferRate", .005f);
            SetField(def, "MaxSteamConsumption", 0f); SetField(def, "MaxWorkingPressure", 10f);
            SetField(def, "SmoothTime", 0f); SetField(def, "FireboxCoalConsumptionMultiplier", 1f);
            var transfer = def.GetType().GetMethod("InstantiateImplementation").Invoke(def, null);
            var container = NativeContainer(initial, capacity);
            foreach (var pair in new[] {
                ("Control", NativePort("control", flow)), ("SteamPressure", NativePort("pressure", 10)),
                ("FireboxCoalLevel", NativeField(container, "amountReadOut")), ("FireboxCoalCapacity", NativeField(container, "capacityReadOutPort")),
                ("FireboxCoalControl", NativeField(container, "refillExtIn")), ("CoalAmount", NativeField(container, "capacityReadOutPort")),
                ("CoalConsumeExtIn", NativePort("sink", 0, "EXTERNAL_IN")) })
            {
                var reference = NativeField(transfer, pair.Item1);
                reference.GetType().GetMethod("SetPortReference").Invoke(reference, new[] { pair.Item2 });
            }
            var gameParams = Activator.CreateInstance(T("LocoSim.Implementations.SimGameParams"), false, false, false, difficulty, 1f);
            transfer.GetType().GetMethod("SetGameParams", BF).Invoke(transfer, new[] { gameParams });
            var tick = transfer.GetType().GetMethod("Tick");
            int count = Mathf.RoundToInt(seconds / step);
            for (int i = 0; i < count; i++) tick.Invoke(transfer, new object[] { step });
            if (roundTrip)
            {
                var state = container.GetType().GetMethod("GetSaveStateData").Invoke(container, null);
                var loaded = NativeContainer(0, capacity);
                loaded.GetType().GetMethod("SetSaveStateData").Invoke(loaded, new[] { state });
                container = loaded;
            }
            return NativeValue(NativeField(container, "amountReadOut"));
        }
        finally { Object.DestroyImmediate(holder); }
    }
}
