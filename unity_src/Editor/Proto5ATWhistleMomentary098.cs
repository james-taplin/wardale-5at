using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using CCL.Types;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckWhistleMomentary098()
    {
        SessionState.SetBool("PROTO5AT.WhistleMomentary098", true);
        CheckWalkingCab098();
    }

    static IEnumerator WhistleMomentaryRoutine098()
    {
        Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\DV.Utils.dll");
        Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed\DV.Interaction.dll");
        AssetBundle bundle = null;
        GameObject bench = null;
        float oldFixed = Time.fixedDeltaTime;
        const float dt = 1f / 60f; // Current native FrameLimiter sets and enforces this in DV.
        try {
            GameObject prefab;
            string bundlePath = Environment.GetEnvironmentVariable("PROTO_MOTION_BUNDLE");
            if (!string.IsNullOrEmpty(bundlePath)) {
                bundle = AssetBundle.LoadFromFile(bundlePath);
                if (!bundle) throw new InvalidOperationException("Cannot load selected whistle bundle " + bundlePath);
                var pack = bundle.LoadAllAssets<CustomCarPack>().Single(); pack.AfterImport();
                var variant = pack.Cars.SelectMany(c => c.liveries).Single(c => c.id == "PROTO5AT"); variant.AfterImport();
                prefab = variant.interiorPrefab;
                walking098Report.AppendLine("WHISTLE SOURCE exact selected export " + bundlePath);
            } else {
                prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_interior.prefab");
                walking098Report.AppendLine("WHISTLE SOURCE generated authoring prefab; PROTO_MOTION_BUNDLE was not supplied");
            }
            var authored = prefab.transform.Find("Controls/Control whistle");
            var spec = authored.GetComponent(T("CCL.Types.Proxies.Controls.LeverProxy"));
            var input = authored.GetComponent(T("CCL.Types.Proxies.Controls.PhysicsForceKeyboardInputProxy"));
            if (!input) throw new InvalidOperationException("Whistle must use the native linear-force input proxy");
            Vector3 inputVector = Get<Vector3>(input, "forceVector");
            Time.fixedDeltaTime = dt;
            bench = new GameObject("Momentary native whistle physics bench"); bench.SetActive(false);
            bench.transform.position = new Vector3(0, 30, 0);
            var parentBody = bench.AddComponent<Rigidbody>(); parentBody.isKinematic = true;
            var lever = Object.Instantiate(authored.gameObject, bench.transform);
            foreach (var component in lever.GetComponentsInChildren<Component>(true))
                if (component && component.GetType().Namespace != null && component.GetType().Namespace.StartsWith("CCL.")) Object.DestroyImmediate(component);
            var body = lever.AddComponent<Rigidbody>(); body.mass = Get<float>(spec, "rigidbodyMass"); body.useGravity = false;
            body.drag = Get<float>(spec, "rigidbodyDrag"); body.angularDrag = Get<float>(spec, "rigidbodyAngularDrag");
            var joint = lever.AddComponent<HingeJoint>(); joint.connectedBody = parentBody;
            joint.axis = Get<Vector3>(spec, "jointAxis"); joint.useLimits = true; joint.useSpring = true;
            joint.limits = new JointLimits { min = Get<float>(spec,"jointLimitMin"), max = Get<float>(spec,"jointLimitMax") };
            joint.spring = new JointSpring { spring = Get<float>(spec,"jointSpring"), damper = Get<float>(spec,"jointDamper"), targetPosition = 0 };
            var angleReader = lever.AddComponent(T("HingeJointAngleFix")); SetField(angleReader,"joint",joint);
            Func<float> nativeAngle = () => (float)angleReader.GetType().GetProperty("Angle").GetValue(angleReader,null);
            var keyboard = lever.AddComponent(T("DV.KeyboardInput.PhysicsForceKeyboardInput"));
            ((Behaviour)keyboard).enabled = false; // No global Rewired bootstrap: actual native Apply is invoked below.
            SetField(keyboard,"forceVector",inputVector);
            var action = Activator.CreateInstance(T("DV.KeyboardInput.AKeyboardInput+ActionReference"));
            SetField(action,"name","HornIncremental"); SetField(action,"flip",false); SetField(keyboard,"applyAction",action);
            var apply = keyboard.GetType().GetMethod("Apply", BF);
            var grab = lever.AddComponent(T("DV.Interaction.GrabHandlerHingeJoint")); SetField(grab,"resetTargetPositionOnUngrab",true);
            bench.SetActive(true); Physics.SyncTransforms(); yield return null;
            grab.GetType().GetMethod("Start",BF).Invoke(grab,null); ((Behaviour)grab).enabled=false;
            var nativeFixed = grab.GetType().GetMethod("FixedUpdate",BF);
            var feed = grab.GetType().GetMethod("FeedValue");
            var start = grab.GetType().GetMethod("StartInteraction");
            var end = grab.GetType().GetMethod("EndInteraction");
            var leverArm = body.centerOfMass - joint.anchor;
            var expectedForce = WhistleKeyForceVector095(joint.axis,leverArm);
            Walking098Check(Vector3.Distance(inputVector,expectedForce)<.0001f,
                "native key force is tangential at the existing grip CoM with the opening direction and unchanged HornIncremental binding");
            walking098Report.AppendLine("WHISTLE PHYSICS dt="+dt+" spring="+joint.spring.spring+" damper="+joint.spring.damper+" mass="+body.mass+" inertia="+body.inertiaTensor+" CoM="+body.centerOfMass+" force="+inputVector+" maxAngularVelocity="+body.maxAngularVelocity);
            float maximum=0;string maximumPhase="settle";
            Action<string> simulate = phase => {
                Physics.Simulate(dt);
                if(Mathf.Abs(joint.angle)>maximum){maximum=Mathf.Abs(joint.angle);maximumPhase=phase;}
            };
            for(int step=0;step<12;step++){simulate("settle");yield return null;}
            start.Invoke(grab,new object[]{lever.transform.TransformPoint(new Vector3(0,.1f,0)),null}); ((Behaviour)grab).enabled=false;
            float previous=0;
            Action<float> target = value => {feed.Invoke(grab,new object[]{(value-previous)*90f/30f});previous=value;nativeFixed.Invoke(grab,null);};
            target(30);
            for(int step=0;step<9;step++){nativeFixed.Invoke(grab,null);simulate("desktop full pull");yield return null;}
            Walking098Check(joint.angle>=27f,"native desktop pull reaches at least 90 percent in 150 ms; angle="+joint.angle);
            float gestureError=0;
            for(int cycle=0;cycle<8;cycle++){
                float desired=cycle%2==0?3f:27f;target(desired);
                for(int step=0;step<12;step++){nativeFixed.Invoke(grab,null);simulate("desktop gesture "+cycle);yield return null;}
                gestureError=Mathf.Max(gestureError,Mathf.Abs(joint.angle-desired));
            }
            Walking098Check(gestureError<=5f,"native desktop 200 ms up/down pulls track within five degrees; max error="+gestureError);
            end.Invoke(grab,null);((Behaviour)grab).enabled=false;
            Walking098Check(joint.spring.targetPosition==0f,"native desktop ungrab immediately restores zero spring target");
            float grabZeroTime=-1,grabRebound=0;
            for(int step=0;step<36;step++){
                simulate("desktop release");yield return null;
                if(grabZeroTime<0&&nativeAngle()==0f)grabZeroTime=(step+1)*dt;
                if(step>=11)grabRebound=Mathf.Max(grabRebound,Mathf.Abs(joint.angle));
            }
            Walking098Check(grabZeroTime>=0&&grabZeroTime<=.20001f,"native desktop release reaches exact zero within 200 ms; seconds="+grabZeroTime);
            Walking098Check(grabRebound<=.15f,"native desktop return has no significant reopening from 200 ms onward; maximum="+grabRebound);
            // Six independent presses check full held travel and passive exact
            // zero without ever retaining a positive spring target.
            for(int cycle=0;cycle<6;cycle++){
                float heldTailMin=30f,keyReach90=-1;
                for(int step=0;step<22;step++){
                    apply.Invoke(keyboard,new object[]{inputVector});simulate("keyboard held "+cycle);
                    if(keyReach90<0&&joint.angle>=27f)keyReach90=(step+1)*dt;
                    if(step>=16)heldTailMin=Mathf.Min(heldTailMin,joint.angle);
                    yield return null;
                }
                Walking098Check(keyReach90>0&&keyReach90<=.15001f,"native keyboard whistle reaches at least 90 percent within 150 ms "+cycle+"; seconds="+keyReach90);
                Walking098Check(heldTailMin>28f&&joint.spring.targetPosition==0f,"native linear-force whistle stays fully open only while pressed "+cycle+"; tail min="+heldTailMin);
                float keyZeroTime=-1,keyRebound=0;
                for(int step=0;step<72;step++){
                    simulate("keyboard release "+cycle);yield return null;
                    if(keyZeroTime<0&&nativeAngle()==0f)keyZeroTime=(step+1)*dt;
                    if(step>=14)keyRebound=Mathf.Max(keyRebound,Mathf.Abs(joint.angle));
                }
                Walking098Check(Mathf.Abs(joint.angle)<.15f&&joint.spring.targetPosition==0f,
                    "native whistle passively returns to displayed zero after key release "+cycle+"; angle="+joint.angle);
                Walking098Check(nativeAngle()==0f,"native angle reader reaches exact zero endpoint after key release "+cycle);
                Walking098Check(keyZeroTime>=0&&keyZeroTime<=.25001f&&keyRebound<=.15f,
                    "native key return closes promptly and stays shut "+cycle+"; exact-zero seconds="+keyZeroTime+" later rebound="+keyRebound);
            }
            Walking098Check(maximum<=31f,"native hinge limits bound absolute travel at every grab, release and key tick; maximum="+maximum+" phase="+maximumPhase);
            walking098Report.AppendLine("WHISTLE BOUNDARY: source selection is explicit above. Actual authored collider/mass/axis/limits/spring/damper/force vector, installed native GrabHandlerHingeJoint, PhysicsForceKeyboardInput.Apply and HingeJointAngleFix.Angle, and real PlayMode PhysX at native DV 60 Hz. One physics step per player-loop frame. Controlled grab deltas and explicit held/released calls replace global pointer/Rewired/player/scheduler bootstrap. Native input Tick's no-key branch applies no force. A separate cp95 comparison records the deliberately stricter 120 ms reversal stress test, which this production calibration does not meet. Full game keyboard/grab/F4 and subjective comfort remain acceptance checks.");
        }
        finally {if(bench)Object.DestroyImmediate(bench);if(bundle)bundle.Unload(true);Time.fixedDeltaTime=oldFixed;}
    }
}



