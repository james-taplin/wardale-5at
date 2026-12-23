using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Diagnostic only. Native linear-force key input and passive spring motion are
    // exercised in CheckWhistleMomentary098; this checks authored settings and
    // native setter/mouse-scroll release boundaries without a runtime patch.
    public static void CheckWhistleReturn098()
    {
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        string importer = @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve = (sender, e) => {
            foreach (string assemblyDirectory in new[] { managed, importer }) {
                string path = Path.Combine(assemblyDirectory, new AssemblyName(e.Name).Name + ".dll");
                if (File.Exists(path)) return Assembly.LoadFrom(path);
            }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += resolve;
        int code = 0, count = 0;
        var report = new StringBuilder();
        Action<bool, string> check = (ok, message) => {
            report.AppendLine((ok ? "PASS " : "FAIL ") + message);
            count++;
            if (!ok) code = 1;
        };
        GameObject bench = null;
        try {
            foreach (string name in new[] { "DV.CabControls.Spec.dll", "DV.Utils.dll", "DV.Simulation.dll", "Assembly-CSharp.dll" })
                Assembly.LoadFrom(Path.Combine(managed, name));
            const string authoringFolder = "Assets/_CCL_CARS/PROTO 5AT";
            var exterior = AssetDatabase.LoadAssetAtPath<GameObject>(authoringFolder + "/" + Loco.Id + "_template.prefab");
            var interior = AssetDatabase.LoadAssetAtPath<GameObject>(authoringFolder + "/" + Loco.Id + "_interior.prefab");
            if (!exterior || !interior) throw new InvalidOperationException("Missing generated 5AT prefabs");
            var horns = exterior.GetComponentsInChildren(T("CCL.Types.Proxies.Controls.HornControlProxy"), true).Cast<Component>().ToArray();
            check(horns.Length == 1, "authoring contains one explicit native HornControl proxy");
            var horn = horns.Single();
            check(Get<string>(horn, "portId") == "whistle.EXT_IN" && Get<bool>(horn, "neutralAt0"),
                "whistle is explicitly zero-neutral, not the two-direction horn midpoint mode");
            var control = interior.transform.Find("Controls/Control whistle");
            if (!control) throw new InvalidOperationException("Missing physical whistle control");
            var authored = control.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
            check(authored && Get<float>(authored, "jointLimitMin") == 0f && Get<float>(authored, "jointLimitMax") == 30f && !Get<bool>(authored, "invertDirection"),
                "physical closed position is zero degrees and zero percent, with unchanged 30-degree throw");
            check(!Get<bool>(authored, "useSteppedJoint") && !Get<bool>(authored, "steppedValueUpdate") && Get<bool>(authored, "useSpring"),
                "physical whistle remains continuously adjustable with a spring return");
            var keys = control.GetComponents(T("CCL.Types.Proxies.Controls.PhysicsForceKeyboardInputProxy"));
            check(keys.Length == 1 && control.GetComponents(T("CCL.Types.Proxies.Controls.MouseScrollKeyboardInputProxy")).Length == 0 && control.GetComponents(T("CCL.Types.Proxies.Controls.PhysicsTorqueKeyboardInputProxy")).Length == 0,
                "one native momentary linear-force listener; no torque or latched scroll listener");
            var physicalGrip = control.Find("collider").GetComponent<BoxCollider>();
            var gripArm = control.InverseTransformPoint(physicalGrip.transform.TransformPoint(physicalGrip.center));
            var openingForce = WhistleKeyForceVector095(Get<Vector3>(authored, "jointAxis"), gripArm);
            check(Vector3.Distance(Get<Vector3>(keys.Single(), "forceVector"), openingForce) < .0001f &&
                  Get<float>(authored,"rigidbodyMass") == WhistleBodyMass095 &&
                  Get<float>(authored,"jointSpring") == WhistleReturnSpring098 && Get<float>(authored,"jointDamper") == WhistleReturnDamper098,
                "exported whistle uses the measured native full-travel and zero-return calibration");
            var action = new SerializedObject(keys.Single()).FindProperty("applyAction");
            check(action.FindPropertyRelative("name").stringValue == "HornIncremental" && !action.FindPropertyRelative("flip").boolValue,
                "authored keyboard action and direction are unchanged");

            bench = new GameObject("Whistle native return diagnostic");
            bench.SetActive(false);
            var nativeHorn = Add(bench, "DV.Simulation.Controllers.HornControl");
            var externalPort = NativePort("whistle.EXT_IN", 0f, "EXTERNAL_IN");
            T("DV.Simulation.Controllers.OverridableBaseControl").GetField("controlPort", BF).SetValue(nativeHorn, externalPort);
            var setHorn = nativeHorn.GetType().GetMethod("Set");
            foreach (bool zeroNeutral in new[] { false, true }) {
                SetField(nativeHorn, "neutralAt0", zeroNeutral);
                setHorn.Invoke(nativeHorn, new object[] { 0f });
                check(Mathf.Approximately(NativeValue(externalPort), zeroNeutral ? 0f : .5f),
                    "actual native HornControl.Set(0) gives " + (zeroNeutral ? "zero" : "50 percent") + " when neutralAt0=" + zeroNeutral);
            }
            check(Get<bool>(horn, "neutralAt0"), "the midpoint-producing native mode is absent from authored 5AT configuration");

            var leverObject = new GameObject("Inactive native return boundary");
            leverObject.transform.SetParent(bench.transform, false);
            var spec = Add(leverObject, "DV.CabControls.Spec.Lever");
            foreach (string field in new[] { "jointLimitMin", "jointLimitMax", "jointSpring", "jointDamper", "scrollWheelHoverScroll", "scrollWheelSpring" })
                SetField(spec, field, Get<float>(authored, field));
            foreach (string field in new[] { "useSpring", "useLimits", "useSteppedJoint", "steppedValueUpdate", "invertDirection" })
                SetField(spec, field, Get<bool>(authored, field));
            SetField(spec, "jointAxis", Get<Vector3>(authored, "jointAxis"));
            leverObject.AddComponent<Rigidbody>().useGravity = false;
            var joint = leverObject.AddComponent<HingeJoint>();
            joint.axis = Get<Vector3>(authored, "jointAxis");
            joint.useLimits = true;
            joint.limits = new JointLimits { min = 0, max = 30 };
            joint.useSpring = true;
            joint.spring = new JointSpring { spring = Get<float>(authored, "jointSpring"), damper = Get<float>(authored, "jointDamper") };
            var angle = Add(leverObject, "HingeJointAngleFix");
            SetField(angle, "joint", joint);
            angle.GetType().GetMethod("Awake", BF).Invoke(angle, null);
            var lever = Add(leverObject, "DV.CabControls.NonVR.LeverNonVR");
            var baseType = T("DV.CabControls.LeverBase");
            foreach (var field in new[] { "spec", "hj", "hjaf", "isInitialized", "initialLocalRotation" }) {
                object value = field == "spec" ? (object)spec : field == "hj" ? joint : field == "hjaf" ? angle : field == "isInitialized" ? (object)true : Quaternion.identity;
                baseType.GetField(field, BF).SetValue(lever, value);
            }
            var setValue = T("DV.CabControls.ControlImplBase").GetMethod("SetValue");
            var setParameters = setValue.GetParameters();
            var scroll = baseType.GetMethod("Scroll");
            var scrollParameters = scroll.GetParameters();
            foreach (float value in new[] { .25f, .5f, 1f }) {
                setValue.Invoke(lever, new[] { (object)value, Enum.ToObject(setParameters[1].ParameterType, 0) });
                check(Mathf.Abs(joint.spring.targetPosition - 30f * value) < .0001f,
                    "native SetValue preserves feathered position " + value + " before release");
                scroll.Invoke(lever, new[] { Enum.Parse(scrollParameters[0].ParameterType, "Release"), Enum.ToObject(scrollParameters[1].ParameterType, 0) });
                check(Mathf.Abs(joint.spring.targetPosition) < .0001f && Mathf.Abs(joint.spring.spring - Get<float>(authored, "jointSpring")) < .0001f,
                    "actual native Scroll.Release returns spring target to zero from " + value);
            }
            report.AppendLine("Scope: uses actual installed native Set/SetValue/Scroll.Release on inactive components, with explicitly assigned authored fields. It does not run CCL.Mapper, Rewired keyboard scheduling, joint physics settling, the full loader, or prove the user's live stuck-whistle failure is fixed.");
            report.AppendLine("The momentary native keyboard input applies force at the existing grip centre of mass and does not retarget the spring. Its actual physical grab/key press/release return is measured separately by CheckWhistleMomentary098. Full game keyboard, grab and F4 acceptance remains required.");
        }
        catch (Exception e) { code = 1; report.AppendLine(e.ToString()); }
        finally {
            if (bench) Object.DestroyImmediate(bench);
            AppDomain.CurrentDomain.AssemblyResolve -= resolve;
        }
        report.AppendLine("Checks: " + count + "; exit code: " + code);
        string directory = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");
        if (string.IsNullOrEmpty(directory)) directory = OutPath("build_out/whistle-return098");
        Directory.CreateDirectory(directory);
        File.WriteAllText(Path.Combine(directory, "native-whistle-return098.txt"), report.ToString());
        EditorApplication.Exit(code);
    }
}


