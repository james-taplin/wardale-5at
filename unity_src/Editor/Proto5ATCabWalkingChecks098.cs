// Diagnostic only. Actual active PhysX capsule walking against the exact bundle,
// with installed DV movement/contact/reparent/sync methods. This is deliberately
// stronger than the old idle carry fixture, and deliberately not a game bootstrap.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Security.Cryptography;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string Walking098Pending = "PROTO5AT.Walking098Pending";
    static IEnumerator walking098Routine;
    static int walking098LastFrame = -1;
    static StringBuilder walking098Report, walking098Csv;
    static string walking098Output;
    static int walking098Checks, walking098Failures;
    static ResolveEventHandler walking098Resolver;
    static bool walking098Stationary;
    static bool walking098Whistle;
    static readonly Dictionary<Type, Type> walking098SuppressedTypes = new Dictionary<Type, Type>();

    public static void CheckWalkingCab098()
    {
        EditorApplication.update -= Walking098Start;
        EditorApplication.update += Walking098Start;
    }

    public static void CheckStationaryCab098()
    {
        SessionState.SetBool("PROTO5AT.StationaryCab098", true);
        CheckWalkingCab098();
    }

    static void Walking098Start()
    {
        if (EditorApplication.isCompiling || EditorApplication.isUpdating) return;
        EditorApplication.update -= Walking098Start;
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        SessionState.SetBool(Walking098Pending, true);
        Walking098Schedule();
        EditorApplication.isPlaying = true;
    }

    [InitializeOnLoadMethod]
    static void Walking098Schedule()
    {
        if (!SessionState.GetBool(Walking098Pending, false)) return;
        EditorApplication.update -= Walking098Resume;
        EditorApplication.update += Walking098Resume;
    }

    static void Walking098Resume()
    {
        if (!EditorApplication.isPlaying || EditorApplication.isCompiling) return;
        EditorApplication.update -= Walking098Resume;
        SessionState.EraseBool(Walking098Pending);
        walking098Output = Environment.GetEnvironmentVariable("PROTO_CHECK_OUT") ?? OutPath("reference/cp84_cab_repair/walking-fixture");
        Directory.CreateDirectory(walking098Output);
        walking098Report = new StringBuilder();
        walking098Csv = new StringBuilder("case,target_z,frame,dt,requested_dt,stage,parent,grounded,enabled,flags,input_x,input_y,local_x,local_y,local_z,body_interior_gap,interior_rb_gap,window,contacts\n");
        walking098Checks = walking098Failures = 0;
        walking098Stationary = SessionState.GetBool("PROTO5AT.StationaryCab098", false);
        SessionState.EraseBool("PROTO5AT.StationaryCab098");
        walking098Whistle = SessionState.GetBool("PROTO5AT.WhistleMomentary098", false);
        SessionState.EraseBool("PROTO5AT.WhistleMomentary098");
        walking098Report.AppendLine(walking098Whistle ? "MODE native momentary whistle force and passive spring return" : walking098Stationary ? "MODE stationary STOP/idle/restart; both contact-processing orders" : "MODE active walking/window approaches at speed");
        walking098Resolver = (sender, args) => {
            string name = new AssemblyName(args.Name).Name + ".dll";
            foreach (string dir in new[] {
                @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",
                @"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader" }) {
                string file = Path.Combine(dir, name);
                if (File.Exists(file)) return Assembly.LoadFrom(file);
            }
            return null;
        };
        AppDomain.CurrentDomain.AssemblyResolve += walking098Resolver;
        walking098Routine = Walking098Run();
        walking098LastFrame = -1;
        EditorApplication.update -= Walking098Advance;
        EditorApplication.update += Walking098Advance;
    }

    static void Walking098Advance()
    {
        // Hidden diagnostic editors may stop producing player frames without a
        // visible Game view. Request a loop explicitly; never advance twice in
        // the same frame just because EditorApplication.update ran again.
        if (EditorApplication.isPlaying) EditorApplication.QueuePlayerLoopUpdate();
        if (walking098LastFrame == Time.frameCount) return;
        walking098LastFrame = Time.frameCount;
        try {
            if (walking098Routine.MoveNext()) return;
        }
        catch (Exception ex) {
            walking098Failures++;
            walking098Report.AppendLine("EXCEPTION " + ex);
        }
        finally {
            if (walking098Routine == null) EditorApplication.update -= Walking098Advance;
        }
        EditorApplication.update -= Walking098Advance;
        var disposable = walking098Routine as IDisposable;
        if (disposable != null) disposable.Dispose();
        walking098Routine = null;
        AppDomain.CurrentDomain.AssemblyResolve -= walking098Resolver;
        walking098Report.AppendLine("Checks: " + walking098Checks + "; failures: " + walking098Failures);
        walking098Report.AppendLine("BOUNDARY: real PlayMode CharacterController.Move, native DV walking/gravity/contact sorting/reparent/sync and exact bundle solids. Controlled analytic car poses and direct walking axes; suppressed automatic FPC/input/reparent lifecycle; manually invoked contact delivery once via relay; manually stepped PhysX. Includes plane/yaw curves and measured irregular frame times. No native bogie/track simulation, banking/grades, origin shifts, streaming/physics-LOD changes, UI interaction, real door/window joints, rendering load, VR or full game bootstrap. Window slider is posed directly; this does not prove its physical joint lifecycle. A pass is not a live-game fix claim.");
        File.WriteAllText(Path.Combine(walking098Output, "walking-cab098.txt"), walking098Report.ToString());
        File.WriteAllText(Path.Combine(walking098Output, "walking-cab098.csv"), walking098Csv.ToString());
        EditorApplication.Exit(walking098Failures == 0 ? 0 : 1);
    }

    static void Walking098Check(bool ok, string label)
    {
        walking098Checks++;
        if (!ok) walking098Failures++;
        walking098Report.AppendLine((ok ? "PASS " : "FAIL ") + label);
    }

    static void Walking098Progress(string state)
    {
        walking098Report.AppendLine("PROGRESS " + DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture) + " " + state + " frame=" + Time.frameCount);
        File.WriteAllText(Path.Combine(walking098Output, "walking-cab098-progress.txt"), walking098Report.ToString());
    }

    static IEnumerator Walking098Run()
    {
        string managed = @"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        Assembly.LoadFrom(Path.Combine(managed, "Assembly-CSharp.dll"));
        Assembly.LoadFrom(Path.Combine(managed, "DV.CharacterController.dll"));
        string bundlePath = Environment.GetEnvironmentVariable("PROTO_MOTION_BUNDLE") ?? OutPath("build_out/release098/Wardale 5AT/ccl_bundle");
        using (var stream = File.OpenRead(bundlePath))
        using (var sha = SHA256.Create()) walking098Report.AppendLine("BUNDLE " + bundlePath + " SHA256=" + BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant());
        var oldAuto = Physics.autoSimulation;
        var oldSync = Physics.autoSyncTransforms;
        var oldCapture = Time.captureFramerate;
        var oldMaximum = Time.maximumDeltaTime;
        var oldFixed = Time.fixedDeltaTime;
        var oldTimeScale = Time.timeScale;
        var oldBackground = Application.runInBackground;
        var layerPairs = Enumerable.Range(0, 32).Select(i => Physics.GetIgnoreLayerCollision(9, i)).ToArray();
        AssetBundle bundle = null;
        GameObject world = null;
        try {
            Application.runInBackground = true;
            EditorApplication.QueuePlayerLoopUpdate();
            Physics.autoSimulation = false;
            Physics.autoSyncTransforms = false;
            Time.timeScale = 1;
            Time.fixedDeltaTime = .02f;
            // Allows the deliberate 500 ms synthetic case. The actual accepted
            // Time.deltaTime is recorded rather than assumed from this request.
            Time.maximumDeltaTime = .55f;
            Time.captureFramerate = 60;
            for (int i = 0; i < 32; i++) Physics.IgnoreLayerCollision(9, i, i != 0 && i != 11);
            walking098Report.AppendLine("COLLISION MASK: player layer9 collides with world0 and Train_Walkable11; Interactable13 ignored, matching relevant native pair behavior. Other player pairs isolated to avoid editor assets.");
            if (walking098Whistle) {
                var whistleRoutine = WhistleMomentaryRoutine098();
                try { while (whistleRoutine.MoveNext()) yield return whistleRoutine.Current; }
                finally { var disposable = whistleRoutine as IDisposable; if (disposable != null) disposable.Dispose(); }
                Walking098Check(walking098Checks >= 13, "all native whistle press/release cycles executed");
                yield break;
            }
            world = GameObject.CreatePrimitive(PrimitiveType.Cube);
            world.name = "Controlled ballast-level ground";
            world.transform.position = new Vector3(0, -.2f, 0);
            world.transform.localScale = new Vector3(300, .4f, 400);
            world.layer = 0;
            Object.DestroyImmediate(world.GetComponent<Renderer>());
            bundle = AssetBundle.LoadFromFile(bundlePath);
            if (!bundle) throw new InvalidOperationException("Cannot load walking fixture bundle");
            var pack = bundle.LoadAllAssets<CustomCarPack>().Single();
            pack.AfterImport();
            var variant = pack.Cars.SelectMany(c => c.liveries).Single(c => c.id == "PROTO5AT");
            variant.AfterImport();
            Walking098CheckCclLayers(variant);
            if (walking098Stationary) {
                foreach (int side in new[] { 1, -1 })
                foreach (float targetZ in new[] { -4.70f, -4.35f, -3.80f, -3.35f, -2.95f })
                foreach (bool carryFirst in new[] { false, true }) {
                    var test = new Walking098Case(variant, side, 0, 0, targetZ, true, carryFirst);
                    try {
                        Walking098Progress("stationary begin side=" + side + " targetZ=" + targetZ + " carryFirst=" + carryFirst);
                        test.Setup();
                        yield return null;
                        test.EstablishFloorContact();
                        for (int frame = 0; frame < 90; frame++) {
                            Time.captureFramerate = frame == 35 ? 7 : frame == 65 ? 5 : 60;
                            yield return null;
                            test.Step(frame, Time.deltaTime, 1f / Time.captureFramerate);
                            if (test.Escaped) break;
                        }
                        test.Finish();
                        Walking098Progress("stationary complete side=" + side + " targetZ=" + targetZ + " carryFirst=" + carryFirst);
                    }
                    finally { test.Dispose(); }
                }
                yield break;
            }
            foreach (int side in new[] { 1, -1 })
            foreach (float speed in new[] { 100f, 120f })
            foreach (float radius in new[] { 0f, 1000f, 150f })
            foreach (float targetZ in new[] { -4.35f, -3.80f, -3.35f }) {
                var test = new Walking098Case(variant, side, speed, radius, targetZ);
                try {
                    Walking098Progress("begin side=" + side + " speed=" + speed + " radius=" + radius + " targetZ=" + targetZ);
                    test.Setup();
                    Walking098Progress("setup complete side=" + side + " speed=" + speed + " radius=" + radius + " targetZ=" + targetZ);
                    yield return null;
                    test.EstablishFloorContact();
                    for (int frame = 0; frame < 180; frame++) {
                        int capture = frame == 35 ? 7 : frame == 65 ? 5 : frame == 95 ? 3 : frame == 125 ? 2 : 60;
                        Time.captureFramerate = capture;
                        yield return null;
                        float dt = Time.deltaTime;
                        test.Step(frame, dt, 1f / capture);
                        if (test.Escaped) break;
                    }
                    test.Finish();
                    Walking098Progress("case complete side=" + side + " speed=" + speed + " radius=" + radius + " targetZ=" + targetZ);
                }
                finally { test.Dispose(); }
            }
        }
        finally {
            if (world) Object.DestroyImmediate(world);
            if (bundle) bundle.Unload(true);
            Physics.autoSimulation = oldAuto;
            Physics.autoSyncTransforms = oldSync;
            Time.captureFramerate = oldCapture;
            Time.maximumDeltaTime = oldMaximum;
            Time.fixedDeltaTime = oldFixed;
            Time.timeScale = oldTimeScale;
            Application.runInBackground = oldBackground;
            for (int i = 0; i < 32; i++) Physics.IgnoreLayerCollision(9, i, layerPairs[i]);
        }
    }

    static void Walking098CheckCclLayers(CustomCarVariant variant)
    {
        // Exercise the actual installed layer processor under the same inactive
        // ancestor arrangement used by CCL.ObjectHelper.RemakePrefabs. Do not
        // infer a bug merely from raw bundle layers or editor activeInHierarchy.
        var importer = Assembly.LoadFrom(@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader\CCL.Importer.dll");
        var processor = importer.GetType("CCL.Importer.Processing.ColliderProcessor", true);
        var holder = new GameObject("Controlled inactive CCL-style import holder");
        holder.SetActive(false);
        try {
            var clone = Object.Instantiate(variant.prefab, holder.transform);
            var root = clone.transform.Find("[colliders]");
            foreach (string name in new[] { "[walkable]", "[items]" }) {
                var branch = root.Find(name);
                walking098Report.AppendLine("CCL LAYER BEFORE " + name + " activeSelf=" + branch.gameObject.activeSelf + " activeInHierarchy=" + branch.gameObject.activeInHierarchy + " layers=" + string.Join(";", branch.GetComponentsInChildren<Collider>(true).Select(c => c.name + "=" + c.gameObject.layer).ToArray()));
            }
            processor.GetMethod("FixLayers", BindingFlags.Public | BindingFlags.Static).Invoke(null, new object[] { root });
            foreach (string name in new[] { "[walkable]", "[items]" }) {
                var cols = root.Find(name).GetComponentsInChildren<Collider>(true);
                int expected = name == "[walkable]" ? 11 : 12;
                Walking098Check(cols.Length > 0 && cols.All(c => c.gameObject.layer == expected),
                    "installed CCL FixLayers under inactive holder gives all " + name + " colliders native layer " + expected + "; measured=" + string.Join(";", cols.Select(c => c.name + "=" + c.gameObject.layer).ToArray()));
            }
        }
        finally { Object.DestroyImmediate(holder); }
    }

    sealed class Walking098Case : IDisposable
    {
        readonly CustomCarVariant variant;
        readonly int side;
        readonly float speed, radius, targetZ;
        readonly bool stationary, carryBeforeWalk;
        readonly string label;
        GameObject body, interior, external, player, camera;
        Rigidbody interiorRb;
        CharacterController capsule;
        Component nativeSync, carry, fpc, input;
        MethodInfo nativeMovement, nativeCarryUpdate, nativeSyncPosition;
        Proto5ATCabWalkingContact098 relay;
        Transform window;
        float elapsed, maxX, minY = float.MaxValue, maxRbGap;
        float sideMinZ = float.MaxValue, sideMaxZ = float.MinValue;
        int movingFrames, longFrames, sideFrames, idleDisabledFrames, restartEnabledFrames;
        bool firstFailure;
        public bool Escaped { get; private set; }

        public Walking098Case(CustomCarVariant variant, int side, float speed, float radius, float targetZ, bool stationary = false, bool carryBeforeWalk = false)
        {
            this.variant = variant; this.side = side; this.speed = speed; this.radius = radius; this.targetZ = targetZ;
            this.stationary = stationary; this.carryBeforeWalk = carryBeforeWalk;
            label = "side" + side + "_" + speed + "kmh_R" + radius + (targetZ < -4 ? "_doorControlZ" : "_windowZ") + targetZ;
            if (stationary) label = "stationary_side" + side + "_z" + targetZ + (carryBeforeWalk ? "_carryBeforeWalk" : "_carryAfterWalk");
        }

        public void Setup()
        {
            body = Object.Instantiate(variant.prefab); body.name = "Controlled car " + label; body.SetActive(false);
            interior = new GameObject("Controlled independent interior " + label);
            interiorRb = interior.AddComponent<Rigidbody>(); interiorRb.isKinematic = true; interiorRb.useGravity = false;
            var nativeCols = body.AddComponent(T("TrainCarColliders"));
            Walking098Set(nativeCols, "interior", interior.transform);
            Walking098Set(nativeCols, "carColliderRoot", body.transform.Find("[colliders]"));
            T("TrainCarColliders").GetMethod("Setup_Walkable", BF).Invoke(nativeCols, null);
            var walk = interior.transform.Find("[walkable]"); walk.gameObject.SetActive(true);
            foreach (var tr in walk.GetComponentsInChildren<Transform>(true)) tr.gameObject.layer = 11;
            // Only persistent walkable geometry is active; item and large-car
            // collision branches remain under the inactive source body.
            external = Object.Instantiate(variant.externalInteractablesPrefab, interior.transform);
            external.name = "Exact external panel geometry " + label;
            foreach (var ps in external.GetComponentsInChildren<ParticleSystem>(true)) ps.gameObject.SetActive(false);
            foreach (var col in external.GetComponentsInChildren<Collider>(true)) col.gameObject.layer = 13;
            foreach (var proxy in external.GetComponentsInChildren(T("CCL.Types.Proxies.InteriorNonStandardLayerProxy"), true))
                foreach (var col in proxy.GetComponents<Collider>()) col.gameObject.layer = Get<int>(proxy, "Layer");
            window = external.transform.Find(side > 0 ? "Openable side_window_R/Slider" : "Openable side_window_L/Slider");
            if (!window) throw new InvalidOperationException("Missing authored sliding window " + label);
            nativeSync = body.AddComponent(T("TrainCarInteriorPhysics"));
            Walking098Set(nativeSync, "interior", interior.transform);
            Walking098Set(nativeSync, "interiorRb", interiorRb);
            Walking098Set(nativeSync, "syncColliders", true);
            nativeSyncPosition = T("TrainCarInteriorPhysics").GetMethod("SyncPosition", BF);
            nativeSyncPosition.Invoke(nativeSync, null);
            player = new GameObject("Real walking capsule " + label); player.layer = 9;
            // Door control starts beside the closed door. Window cases begin
            // 550 mm aft and must genuinely walk forward to their target before
            // pressing sideways. Initial contact is not the tested side location.
            player.transform.position = new Vector3(side * (stationary ? .95f : .78f), 1.415f, stationary || targetZ < -4 ? targetZ : targetZ - .55f);
            if (stationary) {
                // Natural support may be a wheelwell in the front corner. Use
                // the actual solid below the declared position, not a forced
                // common cab-floor height or an injected parenting result.
                Physics.SyncTransforms();
                var floor = Physics.RaycastAll(new Vector3(player.transform.position.x, 2.10f, targetZ), Vector3.down, 1.1f, 1 << 11, QueryTriggerInteraction.Ignore)
                    .Where(h => h.normal.y > .3f).OrderByDescending(h => h.point.y).FirstOrDefault();
                if (floor.collider) player.transform.position = floor.point + Vector3.up * .015f;
                walking098Report.AppendLine("STATIONARY SUPPORT " + label + " chosen=" + (floor.collider ? floor.collider.name : "NONE") + " foot=" + player.transform.position);
            }
            capsule = player.AddComponent<CharacterController>();
            capsule.radius = .15f; capsule.skinWidth = .08f; capsule.height = 1.46f; capsule.center = Vector3.up * .81f;
            capsule.stepOffset = .4f; capsule.slopeLimit = 60; capsule.minMoveDistance = 1e-7f; capsule.detectCollisions = false;
            var rb = player.AddComponent<Rigidbody>(); rb.isKinematic = true; rb.useGravity = false; rb.mass = 1; rb.interpolation = RigidbodyInterpolation.Extrapolate;
            var provider = player.AddComponent(MovingCabProviderType());
            input = player.AddComponent(Walking098Suppress(T("LocomotionInputWrapper")));
            Walking098Set(input, "provider", provider); Walking098Set(input, "inputEnabled", true);
            fpc = player.AddComponent(Walking098Suppress(T("CustomFirstPersonController")));
            Walking098Set(fpc, "provider", provider); Walking098Set(fpc, "capsule", capsule);
            Walking098Set(fpc, "directionDevice", player.transform); Walking098Set(fpc, "playerInput", input);
            Walking098Set(fpc, "traversableLayers", (LayerMask)((1 << 0) | (1 << 11)));
            Walking098Set(fpc, "CapsuleHeight", 1.62f);
            carry = player.AddComponent(Walking098Suppress(T("CharacterReparenting")));
            Walking098Set(carry, "input", input); Walking098Set(carry, "charController", capsule);
            Walking098Set(carry, "fpsController", fpc); Walking098Set(carry, "walkableLayer", 11);
            camera = new GameObject("Controlled camera holder " + label); camera.transform.position = player.transform.position + Vector3.up * 1.62f;
            Walking098Set(carry, "cameraHolder", camera.transform);
            relay = player.AddComponent<Proto5ATCabWalkingContact098>();
            relay.NativeCarry = carry;
            relay.NativeContact = T("CharacterReparenting").GetMethod("OnControllerColliderHit", BF);
            nativeMovement = T("CustomFirstPersonController").GetMethod("CharacterMovement", BF);
            nativeCarryUpdate = T("CharacterReparenting").GetMethod("Update", BF);
            Physics.SyncTransforms();
            walking098Report.AppendLine("CASE " + label + " exact walkable colliders=" + walk.GetComponentsInChildren<Collider>(true).Length + " external colliders=" + external.GetComponentsInChildren<Collider>(true).Length + " starting-parent=" + Walking098Parent(player.transform));
        }

        public void EstablishFloorContact()
        {
            // Unlike the previous fixture, do not inject a floor or force the
            // player parent. The real capsule emits the floor collision and
            // native ordered-hit/reparent logic selects its owner.
            relay.Contacts.Clear();
            capsule.Move(Vector3.down * .06f);
            nativeCarryUpdate.Invoke(carry, null);
            Walking098Check(capsule.isGrounded && player.transform.parent == interior.transform,
                label + " actual capsule floor contact acquires native interior without supplied hit/parent; contacts=" + relay.ContactText());
            Trace(-1, 0, 0, "initial-contact", Vector2.zero);
        }

        public void Step(int frame, float dt, float requested)
        {
            relay.Contacts.Clear(); elapsed += dt;
            float distance = speed / 3.6f * elapsed;
            float angle = radius == 0 ? 0 : distance / radius;
            body.transform.SetPositionAndRotation(radius == 0 ? new Vector3(0, 0, distance) : new Vector3(radius * (1 - Mathf.Cos(angle)), 0, radius * Mathf.Sin(angle)), Quaternion.Euler(0, angle * Mathf.Rad2Deg, 0));
            float remaining = dt;
            while (remaining > .00001f) { float step = Mathf.Min(.02f, remaining); Physics.Simulate(step); remaining -= step; }
            Vector3 local = interior.transform.InverseTransformPoint(player.transform.position);
            // Walk forward along the driver-side aisle, then continue outward
            // against the real sill/wall while the window is gradually opened.
            Vector2 axis = local.z < targetZ - .0001f ? new Vector2(0, .75f) : new Vector2(side, 0);
            if (stationary) axis = frame < 8 ? new Vector2(side * .05f, 0) : frame < 61 ? Vector2.zero : new Vector2(-side * .10f, 0);
            Walking098Set(input, "speed", axis);
            Walking098Set(fpc, "previouslyGrounded", capsule.isGrounded);
            float opened = stationary ? 0 : Mathf.Clamp01((frame - 75) / 40f);
            window.localPosition = new Vector3(0, -.56f * opened, 0);
            if (stationary && frame == 8)
                walking098Report.AppendLine("IDLE TRANSITION " + label + " preMovementVelocity=" + capsule.velocity + " capsuleEnabled=" + capsule.enabled + " grounded=" + capsule.isGrounded);
            Trace(frame, dt, requested, "before-native-walk", axis);
            if (carryBeforeWalk) {
                nativeCarryUpdate.Invoke(carry, null);
                Trace(frame, dt, requested, "after-native-reparent-before-walk", axis);
            }
            nativeMovement.Invoke(fpc, null);
            if (((Vector3)Walking098Get(fpc, "DesiredMove")).sqrMagnitude > .00001f && capsule.enabled) movingFrames++;
            Trace(frame, dt, requested, "after-native-walk", axis);
            if (!carryBeforeWalk) {
                nativeCarryUpdate.Invoke(carry, null);
                Trace(frame, dt, requested, "after-native-reparent", axis);
            }
            nativeSyncPosition.Invoke(nativeSync, null);
            Trace(frame, dt, requested, "after-native-interior-sync", axis);
            local = interior.transform.InverseTransformPoint(player.transform.position);
            if (Mathf.Abs(axis.x) > .5f) {
                sideFrames++;
                sideMinZ = Mathf.Min(sideMinZ, local.z); sideMaxZ = Mathf.Max(sideMaxZ, local.z);
            }
            maxX = Mathf.Max(maxX, Mathf.Abs(local.x)); minY = Mathf.Min(minY, local.y);
            maxRbGap = Mathf.Max(maxRbGap, (interior.transform.position - interiorRb.position).magnitude);
            if (dt >= .12f) longFrames++;
            if (stationary && frame >= 8 && frame < 61 && !capsule.enabled) idleDisabledFrames++;
            if (stationary && frame >= 61 && capsule.enabled) restartEnabledFrames++;
            Escaped = player.transform.parent != interior.transform || Mathf.Abs(local.x) > 1.42f || local.y < 1.20f;
            if (Escaped && !firstFailure) {
                firstFailure = true;
                walking098Report.AppendLine("FIRST ESCAPE " + label + " frame=" + frame + " dt=" + dt.ToString("R", CultureInfo.InvariantCulture) + " local=" + local + " parent=" + Walking098Parent(player.transform) + " flags=" + capsule.collisionFlags + " contacts=" + relay.ContactText());
            }
        }

        void Trace(int frame, float dt, float requested, string stage, Vector2 axis)
        {
            Vector3 local = interior.transform.InverseTransformPoint(player.transform.position);
            walking098Csv.AppendLine(string.Join(",", new[] { label, Walking098F(targetZ), frame.ToString(), Walking098F(dt), Walking098F(requested), stage, Walking098Parent(player.transform).Replace(",", ";"), capsule.isGrounded ? "1" : "0", capsule.enabled ? "1" : "0", ((int)capsule.collisionFlags).ToString(), Walking098F(axis.x), Walking098F(axis.y), Walking098F(local.x), Walking098F(local.y), Walking098F(local.z), Walking098F((body.transform.position - interior.transform.position).magnitude), Walking098F((interior.transform.position - interiorRb.position).magnitude), Walking098F(-window.localPosition.y / .56f), relay.ContactText().Replace(",", ";") }));
        }

        public void Finish()
        {
            Walking098Check(movingFrames > 0, label + " native walking ran with active capsule and nonzero desired movement; movingFrames=" + movingFrames);
            if (stationary) {
                Walking098Check(idleDisabledFrames >= 40, label + " actual zero-axis native idle branch disabled capsule; idleDisabledFrames=" + idleDisabledFrames);
                Walking098Check(restartEnabledFrames >= 20, label + " native movement re-enabled capsule after idle; restartEnabledFrames=" + restartEnabledFrames);
                Walking098Check(longFrames >= 2 || Escaped, label + " measured stationary long frames=" + longFrames);
            }
            else {
                Walking098Check(sideFrames >= 100 && sideMinZ >= targetZ - .10f && sideMaxZ <= targetZ + .10f,
                    label + " actually reaches and tests declared side region; sidewaysFrames=" + sideFrames + " measuredZ=" + sideMinZ.ToString("F4") + ".." + sideMaxZ.ToString("F4") + " expected=" + targetZ.ToString("F4"));
                Walking098Check(longFrames >= 4 || Escaped, label + " measured long-frame walking steps=" + longFrames);
            }
            Walking098Check(!Escaped, label + " remains on native interior while walking/window posing/hitches; maxAbsX=" + maxX.ToString("F4") + " minFootY=" + minY.ToString("F4") + " maxInteriorRbGap=" + maxRbGap.ToString("F6"));
        }

        public void Dispose()
        {
            if (player) Object.DestroyImmediate(player);
            if (camera) Object.DestroyImmediate(camera);
            if (interior) Object.DestroyImmediate(interior);
            if (body) Object.DestroyImmediate(body);
        }
    }

    static string Walking098F(float value) { return value.ToString("R", CultureInfo.InvariantCulture); }
    static string Walking098Parent(Transform tr) { return tr.parent ? tr.parent.name : "NONE"; }

    static object Walking098Get(object instance, string name)
    {
        for (Type type = instance.GetType(); type != null; type = type.BaseType) {
            var field = type.GetField(name, BF | BindingFlags.DeclaredOnly);
            if (field != null) return field.GetValue(instance);
            var property = type.GetProperty(name, BF | BindingFlags.DeclaredOnly);
            if (property != null) return property.GetValue(instance, null);
        }
        throw new MissingFieldException(instance.GetType().Name, name);
    }

    static void Walking098Set(object instance, string name, object value)
    {
        for (Type type = instance.GetType(); type != null; type = type.BaseType) {
            var field = type.GetField(name, BF | BindingFlags.DeclaredOnly) ?? type.GetField("<" + name + ">k__BackingField", BF | BindingFlags.DeclaredOnly);
            if (field != null) { field.SetValue(instance, value); return; }
        }
        throw new MissingFieldException(instance.GetType().Name, name);
    }

    static Type Walking098Suppress(Type parent)
    {
        Type result;
        if (walking098SuppressedTypes.TryGetValue(parent, out result)) return result;
        var assembly = AssemblyBuilder.DefineDynamicAssembly(new AssemblyName("FiveATWalking098_" + parent.Name), AssemblyBuilderAccess.Run);
        var type = assembly.DefineDynamicModule("Fixture").DefineType("Walking098Controlled_" + parent.Name, TypeAttributes.Public, parent);
        // These adapters avoid nonexistent game UI/singleton initialization and
        // uncoordinated callbacks in the authoring editor. All relevant walking,
        // contact and reparent methods are invoked explicitly on the real class.
        foreach (string name in new[] { "Awake", "Start", "Update", "OnEnable", "OnDisable", "OnDestroy" })
            type.DefineMethod(name, MethodAttributes.Private | MethodAttributes.HideBySig, typeof(void), Type.EmptyTypes).GetILGenerator().Emit(OpCodes.Ret);
        if (parent.Name == "CharacterReparenting")
            type.DefineMethod("OnControllerColliderHit", MethodAttributes.Private | MethodAttributes.HideBySig, typeof(void), new[] { typeof(ControllerColliderHit) }).GetILGenerator().Emit(OpCodes.Ret);
        result = type.CreateType(); walking098SuppressedTypes.Add(parent, result); return result;
    }
}

// Real CharacterController sends these messages during Move. Relay exactly once
// into native floor-hit collection, retaining contact object/layer/normal for QA.
public sealed class Proto5ATCabWalkingContact098 : MonoBehaviour
{
    public Component NativeCarry;
    public MethodInfo NativeContact;
    public readonly List<string> Contacts = new List<string>();
    void OnControllerColliderHit(ControllerColliderHit hit)
    {
        string path = hit.collider.name + "@layer" + hit.gameObject.layer + " normal=" + hit.normal.ToString("F3") + " point=" + hit.point.ToString("F3");
        if (Contacts.Count < 12 && !Contacts.Contains(path)) Contacts.Add(path);
        if (NativeCarry != null && NativeContact != null) NativeContact.Invoke(NativeCarry, new object[] { hit });
    }
    public string ContactText() { return string.Join(" | ", Contacts.ToArray()); }
}
