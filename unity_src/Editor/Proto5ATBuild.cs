// PROTO 5AT CCL build: engine + tender as one CCL pack, from the Blender FBX exports (Assets/5AT/Models).
// Flow follows the LLW CclLocoBuild core (CCL Car Wizard -> template -> model, colliders, bogies, couplers, sim, export),
// but every measurement comes from the 5AT build data (DIMENSION_SHEET.md, controls.json, tender.json), not from probes.
// Car frame = Unity: x right, y up, z forward; the engine origin is the driving axle on the rail (Blender u = Unity z).
// Run windowed (the Personal licence refuses -batchmode):
//   Unity.exe -projectPath "<PROTO 5AT>" -executeMethod Proto5ATBuild.Build      (env PROTO_OUT = output folder)
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string Version = "1.0-pre5";
    const string Work = "Assets/5AT/Generated";
    static string outDir;

    class CarDef
    {
        public bool Tender;
        public string Id, Name, Fbx, Folder;
        public float Mass, WheelRadius;
        public Vector3 Origin;                    // car origin in the engine frame (tender: midway between bogie pivots)
        public float FrontFace, RearFace;          // coupling planes (car frame, z): buffer faces or drawbar plane
        public bool DrawbarFront, DrawbarRear;
        public (string bogie, float pivot, float[] axles, float[] radii)[] Bogies;
        public (string name, Vector3 c, Vector3 s)[] Boxes;
        public string[] Walkable;
    }

    // ---- engine (Blender data in mm -> car metres)
    static readonly CarDef Loco = new CarDef
    {
        Id = "PROTO5AT", Name = "Wardale 5AT", Fbx = "Assets/5AT/Models/5AT_loco.fbx",
        Mass = LocoDryMass, WheelRadius = 0.94f, Origin = Vector3.zero,
        FrontFace = 7.250f,                                         // front buffer heads (u 7250)
        RearFace = -5.116f, DrawbarRear = true,                     // midway between drag beam (-5060) and tender beam (-5172)
        Bogies = new[] {
            ("BogieF", 4.763f, new[] { 0.9525f, -0.9525f }, new[] { 0.457f, 0.457f }),          // leading bogie (pivot P §22)
            ("BogieR", -0.148f, new[] { 2.282f, 0.148f, -2.430f }, new[] { 0.94f, 0.94f, 0.94f }) },   // coupled group
        Boxes = new[] { ("body", new Vector3(0, 2.2f, 0.85f), new Vector3(2.7f, 3.6f, 11.7f)) },
        Walkable = new[] { "cab_shell", "fairing_valance", "front_lamps", "boiler", "cab_fittings" },
    };

    // ---- tender (tender.json): origin = midway between the bogie pivots (u -9462.5)
    static readonly CarDef Tender = new CarDef
    {
        Tender = true, Id = "PROTO5AT_tender", Name = "Wardale 5AT Tender", Fbx = "Assets/5AT/Models/5AT_tender.fbx",
        Mass = 27000f, WheelRadius = 0.525f, Origin = new Vector3(0, 0, -9.4625f),
        FrontFace = -5.116f + 9.4625f + TenderStandOff, DrawbarFront = true, // 200 mm additional cab/tender clearance
        RearFace = -14.888f + 9.4625f,                               // rear buffer heads
        Bogies = new[] {
            ("BogieF", 2.6965f, new[] { 0.9225f, -0.9225f }, new[] { 0.525f, 0.525f }),
            ("BogieR", -2.6965f, new[] { 0.9225f, -0.9225f }, new[] { 0.525f, 0.525f }) },
        Boxes = new[] { ("body", new Vector3(0, 2.0f, -0.29f), new Vector3(2.7f, 3.5f, 9.17f)) },
        Walkable = new[] { "tender_body", "tender_vestibule_fittings" },
    };

    // reverser linkage: driven by reverser.REVERSER through the 'reverser' clip (frames 1000..1100 = -1..+1)
    static readonly string[] ReverserObjects = { "reverse_arm_R", "reverse_arm_L", "reach_rod", "ctl_reverser_pointer" };
    // wheel clips (Proto5ATImport.Clips) and their reverser setting (blend-tree thresholds)
    static readonly (string clip, float rev)[] WheelClips =
    {
        ("wheel_rev100", -1f), ("wheel_rev75", -0.75f), ("wheel_rev50", -0.5f), ("wheel_rev25", -0.25f), ("wheel_mid", 0f),
        ("wheel_fwd25", 0.25f), ("wheel_fwd50", 0.5f), ("wheel_fwd75", 0.75f), ("wheel_fwd100", 1f),
    };

    public static void Build()
    {
        int code = 0;
        Report.Clear(); warnings = 0;
        outDir = Environment.GetEnvironmentVariable("PROTO_OUT") ?? OutPath("build_out/latest");
        Directory.CreateDirectory(outDir);
        Line($"PROTO 5AT build v{Version} -> {outDir}");
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            if (AssetDatabase.IsValidFolder(Work)) AssetDatabase.DeleteAsset(Work);
            Folder(Work);
            ConfigureSurfaceMaterials();
            foreach (var c in new[] { Loco, Tender })
            {
                CreateCar(c);
                BuildExterior(c);
                BuildCabFoundation(c);
                ConfigureAssets(c);
                BuildVisualLods(c);
            }
            BuildPaintSupport();
            LinkTender();
            ConfigureCareerIntegration();
            ConfigureCatalogue();
            AssetDatabase.SaveAssets();
            ValidatePrototype();
            BuildBaseLiveries();
            AssetDatabase.SaveAssets();
            ApplyUvLayout2();
            ApplyDeflectorCurve();
            FixLadderTops();
            FixValveChestCasings();
            ApplyMovingBuffers098();
            ApplyVisualFinish098();
            ConfigureControlSounds();
            ConfigureBurnerStartFeedback100();
            ConfigureBurnerLabels();
            ConfigureCabPolish102();
            BuildGadgetSupport();
            BuildExteriorGadgetSupport();
            BuildNativeStates();
            Export();
            ExportBuiltinSkinData();
            CheckExportedCatalogue(Path.Combine(outDir, Loco.Name, "ccl_bundle"));
            CheckExportedBaseLiveries(Path.Combine(outDir, Loco.Name, "ccl_bundle"));
            CheckExportedCareer(Path.Combine(outDir, Loco.Name, "ccl_bundle"));
            CheckExportedNativeStates(Path.Combine(outDir, Loco.Name, "ccl_bundle"));
        }
        catch (Exception e) { code = 1; Line("EXCEPTION " + (e is System.Reflection.TargetInvocationException t && t.InnerException != null ? t.InnerException : e)); }
        Line($"\nwarnings: {warnings}");
        File.WriteAllText(Path.Combine(outDir, "build_report.txt"), Report.ToString());
        EditorApplication.Exit(code);
    }

    // ------------------------------------------------------------------ CCL car wizard
    static void CreateCar(CarDef c)
    {
        Section($"######## {c.Name}: car wizard");
        // Keep editor paths stable for the existing physics and import checks. These
        // internal authoring names are overridden by the translated in-game names.
        string editorName = c.Tender ? "PROTO 5AT tender" : "PROTO 5AT";
        foreach (var old in new[] { "Assets/_CCL_CARS/" + editorName, "Assets/_CCL_CARS/" + c.Id })
            if (AssetDatabase.IsValidFolder(old)) { AssetDatabase.DeleteAsset(old); Line("deleted previous " + old); }
        var wiz = T("CCL.Creator.Wizards.CarWizard");
        var cs = Activator.CreateInstance(T("CCL.Creator.Wizards.CarWizard+CarSettings"));
        SetField(cs, "Kind", c.Tender ? 3 : 2);                  // DVTrainCarKind: Loco 2, Tender 3
        SetField(cs, "ID", c.Id);
        SetField(cs, "Name", editorName);
        SetField(cs, "BaseCarType", c.Tender ? 8 : 7);           // S282Tender / LocoS282
        SetField(cs, "Role", 0);
        object ps = null;
        if (!c.Tender) { ps = Activator.CreateInstance(T("CCL.Creator.Wizards.CarWizard+PackSettings")); SetField(ps, "Author", "james-taplin & Claude"); }
        wiz.GetMethod("CreateNewCar", BF).Invoke(null, new[] { cs, ps });
        AssetDatabase.Refresh();
        c.Folder = AssetDatabase.IsValidFolder("Assets/_CCL_CARS/" + editorName) ? "Assets/_CCL_CARS/" + editorName
            : Path.GetDirectoryName(AssetDatabase.FindAssets("t:CustomCarType", new[] { "Assets/_CCL_CARS" }).Select(AssetDatabase.GUIDToAssetPath)
                .First(p => p.Contains(c.Id))).Replace('\\', '/');
        carFolder = c.Folder;
        Line("car folder " + c.Folder);
    }

    // ------------------------------------------------------------------ exterior prefab
    static void BuildExterior(CarDef c)
    {
        Section($"{c.Name}: exterior");
        carFolder = c.Folder;
        string path = $"{c.Folder}/{c.Id}_template.prefab";
        var root = PrefabUtility.LoadPrefabContents(path);
        var R = root.transform;
        var model = R.Find("Model");
        Kill(R.Find("[BufferStems]"));
        foreach (Transform t in model.Cast<Transform>().ToList()) Kill(t);

        // model: the Blender -> FBX -> Unity chain arrives turned 180 deg about y (Proto5ATImport check); a yawed node fixes it
        var turn = new GameObject("5AT").transform;
        turn.SetParent(model, false);
        turn.localRotation = Quaternion.Euler(0, 180, 0);
        var body = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(c.Fbx), root.scene);
        PrefabUtility.UnpackPrefabInstance(body, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
        body.transform.SetParent(turn, false);
        body.name = c.Tender ? "tender" : "engine";
        var B = body.transform;
        Kill(B.Find("cab_dummy_valves")); // also removes it when reusing an older exported FBX
        foreach (var helper in B.GetComponentsInChildren<Transform>(true).Where(t => t.name.EndsWith("_LOD1") || t.name.EndsWith("_LOD2")).ToArray())
            Object.DestroyImmediate(helper.gameObject);
        foreach (var t in B.Cast<Transform>().Where(t => t.name.StartsWith("proxy_")).ToList()) { Line("  removed hidden proxy lever " + t.name + " (cab controls come in a later test)"); Kill(t); }
        var an = body.GetComponent<Animator>(); if (an) Object.DestroyImmediate(an);
        var rb = BoundsOf(body);
        Line($"model '{c.Fbx}': {B.childCount} parts, bounds centre {V(rb.center)} size {V(rb.size)}");

        BuildModelPolish(c, root, B);
        if(!c.Tender)RelocateFiringControls(B);
        BuildFitCorrections(c, root, B);
        BuildColliders(c, R, body);
        BuildNativeServiceAccess(c, root);
        BuildModelPolishColliders(c,R);
        BuildCabFallSafety(c,R);
        BuildGangwayColliders(c,root);
        BuildClimbing(c, root);
        var bogieCars = new Dictionary<string, Transform>();
        foreach (var (bn, pivot, axles, radii) in c.Bogies) bogieCars[bn] = SetupBogie(R.Find(bn), pivot, axles, radii);
        foreach (var (bn, pivot, _, _) in c.Bogies)
        {
            var support = R.Find("[colliders]/[bogies]/" + (bn == "BogieF" ? "front" : "rear"));
            if (support) support.localPosition = new Vector3(0, 0, pivot);
        }
        if (c.Tender) HangTenderBogies(R, B, bogieCars);
        else { HangLeadingBogie(B, bogieCars["BogieF"]); BuildRunningGear(R, B); }

        // couplers: DV rigs 0.30 m inboard of the buffer face; drawbar ends: rig so the DV coupler point sits on the plane
        foreach (int dir in new[] { 1, -1 })
        {
            var rig = R.Find(dir > 0 ? "[coupler_rig_front]" : "[coupler_rig_rear]");
            bool draw = dir > 0 ? c.DrawbarFront : c.DrawbarRear;
            float face = dir > 0 ? c.FrontFace : c.RearFace;
            float z = draw ? face - dir * 0.25f : face - dir * 0.30f;
            rig.localPosition = new Vector3(0, 1.05f, z);
            foreach (var r in rig.GetComponentsInChildren<MeshRenderer>(true))
                if (r.name.StartsWith("Buffer_") || r.name.StartsWith("HookPlate")) r.enabled = false;
            Line($"{rig.name} z {z:F3} ({(draw ? "drawbar plane" : "buffer face")} {face:F3}); template pads hidden during initial assembly; moving-buffer pass restores the exposed pair after UV layout");
        }

        // number plates on the cab / tender sides
        foreach (var (an_, x, yaw) in new[] { ("[car plate anchor1]", 1.315f, 0f), ("[car plate anchor2]", -1.315f, 180f) })
        {
            var a = R.Find(an_);
            a.localPosition = c.Tender ? new Vector3(x, 2.75f, 0.5f) : new Vector3(x, 1.95f, -3.0f);
            a.localRotation = Quaternion.Euler(0, yaw, 0);
        }

        if (!c.Tender)
        {
            // cab teleport onto the cab floor (z 1.40) between the seats
            var cab = Child(R, "[cab]", new Vector3(0, 1.40f, -3.55f));
            var glow = Child(cab, "CabHighlightGlow", new Vector3(0, 1.0f, 0));
            var room = Child(cab, "RoomscalePosition", Vector3.zero);
            var ind = Child(cab, "teleport_indicator", new Vector3(0, 1.1f, 0));
            // The pointer must hit this before the cab-shell walkable collider.
            ind.localScale = new Vector3(2.9f, 2.2f, 3.0f);
            ind.gameObject.AddComponent<BoxCollider>().isTrigger = true;
            Add(ind.gameObject, "CCL.Types.Proxies.GrabberRaycastPassThroughProxy");
            var ctd = Add(cab.gameObject, "CCL.Types.Proxies.CabTeleportDestinationProxy");
            Set(ctd, "hoverGlow", Add(glow.gameObject, "CCL.Types.Proxies.TeleportHoverGlowProxy"));
            Set(ctd, "roomscaleTeleportPosition", room);
            Add(root, "CCL.Types.Proxies.Controllers.MagicShovellingProxy");
            Line($"[cab] at {V(cab.localPosition)}; native shovelling helper retained, obsolete fuel charge disabled by oil-firing configuration");
        }

        // simulation: S282 basis for the engine (water and fuel on the tender), tender sim on the tender
        string creatorType = c.Tender ? "TenderSimCreator" : "SteamerSimCreator";
        var creator = Activator.CreateInstance(T("CCL.Creator.Wizards.SimSetup." + creatorType), BF, null, new object[] { root }, null);
        creator.GetType().GetMethod("CreateSimForBasis", BF).Invoke(creator, new object[] { c.Tender ? 0 : 1 });
        var sim = R.Find("[sim]");
        if(!c.Tender)
        {
            var sand=sim.Find("sand").GetComponents<Component>().Single(x=>x.GetType().Name=="ResourceContainerProxy");
            float capacity=Get<float>(sand,"capacity")*1.5f;
            Set(sand,"capacity",capacity);Set(sand,"defaultValue",capacity);
            Line($"Sand capacity increased 50% to {capacity}; fresh spawn starts full.");
        }
        Line("sim components: " + string.Join(", ", sim.Cast<Transform>().Select(t => t.name)));
        if (c.Tender)
        {
            FixTenderWizardRef(sim);
            foreach (var (n, cap) in new[] { ("water", 46000f), ("coal", 7000f) })
            {
                var rc = sim.Find(n)?.GetComponents<Component>().FirstOrDefault(x => x.GetType().Name == "ResourceContainerProxy");
                if (rc == null) { Warn("no resource container " + n); continue; }
                Set(rc, "capacity", cap); Set(rc, "defaultValue", cap);
                Line($"  {n}: initial wizard capacity {cap:F0}; fuel conversion follows");
            }
            Set(Add(root, "CCL.Types.Components.KeepCoupledInteriorLoaded"), "KeepFrontCoupledLoaded", true);
        }
        else
        {
            FixHeadlightDecoder(sim);
            foreach (var (type, auto) in new[] { ("CCL.Types.Components.CarAutoCoupler", true), ("CCL.Types.Components.RigidCoupler", false) })
            {
                var cpl = Add(root, type);
                Set(cpl, "Direction", 1);
                if (auto) Set(cpl, "OtherDirection", 0);
                Set(cpl, "CarKinds", new List<string> { "Tender" });
            }
            Line("tender coupling: CarAutoCoupler + RigidCoupler (rear, kind Tender)");
            var anchor = Child(model, "[explosion anchor]", new Vector3(0, 2.6f, -1.0f));
            foreach (var ex in root.GetComponentsInChildren(T("CCL.Types.Proxies.Controllers.ExplosionActivationOnSignalProxy"), true))
                Set(ex, "explosionAnchor", anchor);
            T("CCL.Creator.Wizards.ParticleWizards").GetMethod("CreateSteamParticles", BF).Invoke(null, new object[] { new MenuCommand(root) });
            PlaceParticles(R.Find("[particles]"));
            new GameObject("[interior LOD]").transform.SetParent(R, false);
        }

        BuildOilFiring(c, root, sim);
        BuildElectrics(c, root, sim);
        BuildChargeSockets(c, root);
        BuildLighting(c, root, sim);
        BuildWipers(c, root);
        if (!c.Tender) BuildEnclosedCabAudio(root);
        BuildPhysics(c, root, sim);
        if (!c.Tender) BuildPhysicalPrimer(sim);
        if(!c.Tender)ConfigureBoilerCrashRisk(root,sim);
        var aos = R.Find("AOShadow");
        if (aos)
        {
            float zF = R.Find("[coupler_rig_front]").localPosition.z, zR = R.Find("[coupler_rig_rear]").localPosition.z;
            aos.localPosition = new Vector3(0, aos.localPosition.y, (zF + zR) / 2f);
            aos.localScale = new Vector3(3.2f, aos.localScale.y, (zF - zR) + 1.0f);
        }
        BuildUndercarriage(c,root);
        PrefabUtility.SaveAsPrefabAsset(root, path);
        Dump(root, c.Name + " exterior", 2, false);
        PrefabUtility.UnloadPrefabContents(root);
    }

    static void BuildColliders(CarDef c, Transform R, GameObject body)
    {
        var cols = R.Find("[colliders]");
        foreach (var n in new[] { "[collision]", "[walkable]", "[items]", "[camera dampening]" })
            foreach (Transform t in cols.Find(n).Cast<Transform>().ToList()) Kill(t);
        foreach (var n in new[] { "[walkable]", "[items]" })
        {
            cols.Find(n).gameObject.SetActive(true);
            foreach (var part in c.Walkable)
            {
                var src = body.transform.Find(part);
                if (!src) { Warn("walkable part not found " + part); continue; }
                var g = new GameObject("mc_" + part).transform;
                g.SetParent(cols.Find(n), false);
                g.SetPositionAndRotation(src.position, src.rotation);
                g.localScale = src.lossyScale;
                g.gameObject.AddComponent<MeshCollider>().sharedMesh = src.GetComponent<MeshFilter>().sharedMesh;
            }
        }
        cols.Find("[camera dampening]").gameObject.SetActive(true);
        foreach (var (name, ctr, size) in c.Boxes)
            foreach (var n in new[] { "[collision]", "[camera dampening]" })
            {
                var g = new GameObject(name).transform; g.SetParent(cols.Find(n), false);
                var bc = g.gameObject.AddComponent<BoxCollider>(); bc.center = ctr; bc.size = size;
            }
        foreach (var col in body.GetComponentsInChildren<Collider>(true).ToList()) Object.DestroyImmediate(col);
        Line($"colliders: walkable/items MeshColliders from {string.Join(", ", c.Walkable)}; collision boxes {string.Join(", ", c.Boxes.Select(b => $"{b.name} c{V(b.c)} s{V(b.s)}"))}");
    }

    static Transform SetupBogie(Transform bogie, float z, float[] axleZ, float[] radii)
    {
        bogie.localPosition = new Vector3(0, 0, z);
        var car = bogie.Find("bogie_car");
        Kill(car.Find("bogie2"));
        Kill(car.Find("bogie2brakes"));
        var axles = car.Cast<Transform>().Where(t => t.name == "[axle]").ToList();
        while (axles.Count < axleZ.Length) axles.Add(Object.Instantiate(axles[0].gameObject, car).transform);
        foreach (var a in axles) a.name = "[axle]";
        for (int i = 0; i < axles.Count; i++)
        {
            foreach (Transform ch in axles[i].Cast<Transform>().ToList()) Kill(ch);
            if (i >= axleZ.Length) { Kill(axles[i]); continue; }
            axles[i].localPosition = new Vector3(0, radii[i], axleZ[i]);
        }
        foreach (Transform cp in car.Find("ContactPoints"))
        {
            var p = cp.localPosition;
            cp.localPosition = new Vector3(p.x, p.y, cp.name.StartsWith("F") ? axleZ.Max() : axleZ.Min());
        }
        Line($"{bogie.name} pivot z {z:F3}, axles {string.Join(", ", axleZ.Select((a, i) => $"{a:F3}@r{radii[i]:F3}"))}");
        return car;
    }

    // tender: our bogie frames swivel with the DV bogies; each wheelset goes under the nearest DV [axle] (DV spins it)
    static void HangTenderBogies(Transform R, Transform B, Dictionary<string, Transform> cars)
    {
        foreach (var (bn, part) in new[] { ("BogieF", "tender_bogie_F"), ("BogieR", "tender_bogie_R") })
        {
            var frame = B.Find(part);
            if (!frame) { Warn("tender bogie part missing " + part); continue; }
            var wheelsets = frame.Cast<Transform>().Where(t => t.name.StartsWith("tender_wheelset")).ToList();
            frame.SetParent(cars[bn], true);
            var axles = cars[bn].Cast<Transform>().Where(t => t.name == "[axle]").ToList();
            foreach (var w in wheelsets)
            {
                var ax = axles.OrderBy(a => Vector3.Distance(a.position, w.position)).First();
                w.SetParent(ax, true);
                Line($"  {w.name} -> {bn}/[axle] at z {ax.localPosition.z:F3} (offset {Vector3.Distance(ax.position, w.position) * 1000:F1} mm)");
            }
        }
    }

    // ------------------------------------------------------------------ engine running gear: wheel blend tree + reverser linkage
    static void HangLeadingBogie(Transform model, Transform car)
    {
        foreach (string name in new[] { "leading_bogie_frame_L", "leading_bogie_frame_R", "leading_bogie_centre" })
        {
            var part = model.Find(name);
            if (!part) throw new InvalidOperationException("Missing leading bogie part " + name);
            part.SetParent(car, true);
        }
        var axles = car.Cast<Transform>().Where(t => t.name == "[axle]").ToArray();
        foreach (var wheel in model.Cast<Transform>().Where(t => t.name.StartsWith("bogie_wheelset_")).ToArray())
        {
            var axle = axles.OrderBy(a => Vector3.Distance(a.position, wheel.position)).First();
            wheel.SetParent(axle, true);
            Line("Leading wheel " + wheel.name + " uses native axle spin and bogie swivel");
        }
    }

    static void BuildRunningGear(Transform R, Transform B)
    {
        Section("Running gear animation");
        var clips = AssetDatabase.LoadAllAssetsAtPath(Loco.Fbx).OfType<AnimationClip>().Where(x => !x.name.StartsWith("__preview")).ToDictionary(x => x.name);
        // objects that really move within the wheel clips (the FBX take bakes every animated object into every clip)
        var moving = new HashSet<string>();
        foreach (var (cn, _) in WheelClips)
            foreach (var b in AnimationUtility.GetCurveBindings(clips[cn]))
            {
                var cv = AnimationUtility.GetEditorCurve(clips[cn], b);
                if (cv.keys.Length > 1 && cv.keys.Max(k => k.value) - cv.keys.Min(k => k.value) > 1e-5f) moving.Add(b.path.Split('/')[0]);
            }
        moving.ExceptWith(ReverserObjects);
        moving.Remove("ctl_reverser"); // physical CCL screw owns the visible cab wheel
        moving.RemoveWhere(n => n.StartsWith("bogie_wheelset_")); // native axles now own these
        Line($"wheel-clip objects ({moving.Count}): {string.Join(", ", moving.OrderBy(x => x))}");

        Folder(Work + "/Clips"); Folder(Work + "/Animators");
        var wheelGroup = Group(B, "[anim] wheels", moving);
        var wheelClips = WheelClips.Select(w => (Filter(clips[w.clip], moving, w.clip, true), w.rev)).ToList();
        var ac = AnimatorController.CreateAnimatorControllerAtPath($"{Work}/Animators/wheels.controller");
        ac.AddParameter("SpeedMultiplier", AnimatorControllerParameterType.Float);
        ac.AddParameter("reverser", AnimatorControllerParameterType.Float);
        var bt = new BlendTree { name = "valve gear by reverser", blendType = BlendTreeType.Simple1D, blendParameter = "reverser", useAutomaticThresholds = false };
        AssetDatabase.AddObjectToAsset(bt, ac);
        foreach (var (clip, rev) in wheelClips) bt.AddChild(clip, rev);
        var sm = ac.layers[0].stateMachine;
        var st = sm.AddState("wheels");
        st.motion = bt;
        st.speed = wheelClips[0].Item1.length;                     // SpeedMultiplier = wheel revs/s; one revolution per clip
        st.speedParameterActive = true; st.speedParameter = "SpeedMultiplier";
        sm.defaultState = st;
        var anim = wheelGroup.gameObject.AddComponent<Animator>();
        anim.runtimeAnimatorController = ac; anim.cullingMode = AnimatorCullingMode.AlwaysAnimate; anim.applyRootMotion = false;
        var apr = Add(wheelGroup.gameObject, "CCL.Types.Proxies.Ports.AnimatorPortReaderProxy");
        Set(apr, "updateType", 1); Set(apr, "portId", "reverser.REVERSER"); Set(apr, "parameterName", "reverser");
        Set(apr, "valueMultiplier", 1f); Set(apr, "valueOffset", 0f);
        Line($"[anim] wheels: 1D blend tree of {wheelClips.Count} one-revolution clips on 'reverser' (-1..+1), state speed {st.speed:F3} x SpeedMultiplier; reverser.REVERSER -> parameter");

        // powered wheels: the three coupled axles, turned by the animation at the driving-wheel radius
        var powered = new List<Component>(); var lefts = new List<Transform>(); var rights = new List<Transform>();
        foreach (var z in new[] { 2.134f, 0f, -2.578f })
        {
            var ax = Child(R.Find("Model"), "[axle]", new Vector3(0, Loco.WheelRadius, z));
            var pw = Add(ax.gameObject, "CCL.Types.Proxies.Wheels.PoweredWheelProxy");
            Set(pw, "wheelTransform", ax); Set(pw, "localRotationAxis", Vector3.right);
            powered.Add(pw);
            lefts.Add(Child(ax, "sparksL", new Vector3(-0.72f, -Loco.WheelRadius, 0)));
            rights.Add(Child(ax, "sparksR", new Vector3(0.72f, -Loco.WheelRadius, 0)));
        }
        var pwGo = Child(R, "[powered wheels]", Vector3.zero).gameObject;
        var mgr = Add(pwGo, "CCL.Types.Proxies.Wheels.PoweredWheelsManagerProxy");
        Set(mgr, "poweredWheels", powered); Set(mgr, "GetWheelsFromDefaultBogies", false);
        var via = Add(pwGo, "CCL.Types.Proxies.Wheels.PoweredWheelRotationViaAnimationProxy");
        Set(via, "wheelRadius", Loco.WheelRadius); Set(via, "affectedByWheelSlide", true);
        SetArraySize(via, "animatorSetups", 1);
        Set(via, "animatorSetups.Array.data[0].animator", anim);
        Set(via, "animatorSetups.Array.data[0].startTimeOffset", 0f);
        Set(via, "_animators", new List<Object> { anim });
        Set(via, "_offsets", new List<float> { 0f });
        var ws = Child(R, "[wheelsparks]", Vector3.zero).gameObject;
        var contact = R.Find("BogieF/bogie_car/ContactPoints").Cast<Transform>().Concat(R.Find("BogieR/bogie_car/ContactPoints").Cast<Transform>()).ToList();
        Set(Add(ws, "CCL.Types.Components.CustomWheelSlideSparks"), "sparkAnchors", contact);
        var wsc = Add(ws, "CCL.Types.Proxies.Wheels.WheelslipSparksControllerProxy");
        SetArraySize(wsc, "wheelSparks", powered.Count);
        for (int i = 0; i < powered.Count; i++)
        {
            Set(wsc, $"wheelSparks.Array.data[{i}].poweredWheel", powered[i]);
            Set(wsc, $"wheelSparks.Array.data[{i}].sparksLeftAnchor", lefts[i]);
            Set(wsc, $"wheelSparks.Array.data[{i}].sparksRightAnchor", rights[i]);
        }
        Line($"powered wheels: 3 coupled axles (z 2.134, 0, -2.578), r {Loco.WheelRadius}, PoweredWheelRotationViaAnimation");

        // reverser linkage: reverse arms, reach rod, reverser wheel + pointer follow reverser.REVERSER (normalized time)
        var revSet = new HashSet<string>(ReverserObjects.Where(n => B.Find(n)));
        var revGroup = Group(B, "[anim] reverser", revSet);
        var rc = Filter(clips["reverser"], revSet, "reverser", false);
        var rac = AnimatorController.CreateAnimatorControllerAtPath($"{Work}/Animators/reverser.controller");
        var rst = rac.layers[0].stateMachine.AddState("reverser");
        rst.motion = rc; rst.speed = 0f;
        rac.layers[0].stateMachine.defaultState = rst;
        var ran = revGroup.gameObject.AddComponent<Animator>();
        ran.runtimeAnimatorController = rac; ran.cullingMode = AnimatorCullingMode.AlwaysAnimate; ran.applyRootMotion = false;
        var rpr = Add(revGroup.gameObject, "CCL.Types.Proxies.Ports.AnimatorPortReaderProxy");
        Set(rpr, "updateType", 0); Set(rpr, "portId", "reverser.REVERSER"); Set(rpr, "valueMultiplier", 0.4995f); Set(rpr, "valueOffset", 0.4995f);
        Line($"[anim] reverser: {string.Join(", ", revSet)}; reverser.REVERSER -> normalized time x0.4995 + 0.4995");
    }

    // a node under the model holding the named top-level parts, so an Animator there plays clips with unchanged paths
    static Transform Group(Transform B, string name, HashSet<string> parts)
    {
        var g = new GameObject(name).transform;
        g.SetParent(B, false);
        foreach (var n in parts)
        {
            var t = B.Find(n);
            if (!t) { Warn($"{name}: part {n} not found"); continue; }
            t.SetParent(g, true);
        }
        return g;
    }

    // a saved copy of an FBX clip with only the curves of the given top-level parts
    static AnimationClip Filter(AnimationClip src, HashSet<string> parts, string name, bool loop)
    {
        var c = new AnimationClip { name = name, frameRate = src.frameRate };
        int n = 0;
        foreach (var b in AnimationUtility.GetCurveBindings(src))
        {
            if (!parts.Contains(b.path.Split('/')[0]) || b.path.Split('/').Any(p => p.EndsWith("_LOD1") || p.EndsWith("_LOD2"))) continue;
            AnimationUtility.SetEditorCurve(c, b, AnimationUtility.GetEditorCurve(src, b));
            n++;
        }
        var s = AnimationUtility.GetAnimationClipSettings(src);
        if(name=="reverser")FixReachRodRotation(c);
        s.loopTime = loop;
        AnimationUtility.SetAnimationClipSettings(c, s);
        AssetDatabase.CreateAsset(c, $"{Work}/Clips/{name}.anim");
        Line($"  clip {name}: {n} curves, {c.length:F3} s");
        return c;
    }

    static void PlaceParticles(Transform particles)
    {
        if (!particles) { Warn("no [particles] created"); return; }
        var chimney = new Vector3(0, 3.96f, 5.118f);
        var whistle = new Vector3(0, 4.07f, -1.72f);
        var safety = new Vector3(0, 4.08f, -1.48f);
        var blowdown = new Vector3(1.0f, 1.3f, -1.5f);
        // Turbine exhaust is returned to the tender, never vented above the casing.
        foreach(var emitter in particles.Cast<Transform>().Where(t=>t.name.Contains("Dynamo")).ToArray())RemoveParticleEmitter(particles,emitter);
        // Concealed cylinder and piston shifted 320 mm along the 1:23 axis
        // for the leading bogie's swept clearance; drains follow the casing.
        var ccF = new Vector3(1.292f, 0.8735f, 5.1697f); var ccR = new Vector3(1.292f, 0.8385f, 4.2697f);
        var drips = particles.Find("CylCockWaterDrip");
        foreach (Transform drip in drips.Cast<Transform>().ToArray())
        {
            string side = drip.name.EndsWith("L") ? "L" : "R";
            drip.name = "CylCockWaterDrip F" + side;
            Object.Instantiate(drip.gameObject, drips).name = "CylCockWaterDrip R" + side;
        }
        foreach (var t in particles.GetComponentsInChildren<Transform>(true))
        {
            if (t == particles) continue;
            bool placeable = t.parent == particles || (t.parent.parent == particles && t.parent.name.StartsWith("CylCock"));
            if (!placeable) continue;
            string n = t.name;
            Vector3? p = null; Quaternion? rot = null;
            if (n.Contains("Smoke") || n.Contains("Ember") || n.StartsWith("SteamExhaust") || n.Contains("Blowback")) p = chimney;
            else if (n.Contains("CylCock") && t.parent == particles)
            {
                // Containers are not emitters. Moving both applies the offset twice.
                t.localPosition = Vector3.zero; t.localRotation = Quaternion.identity;
                t.localScale = Vector3.one;
                continue;
            }
            else if (n.Contains("CylCock"))
            {
                bool rear = n.EndsWith("RL") || n.EndsWith("RR");
                var src = rear ? ccR : ccF; bool left = n.EndsWith("L");
                p = new Vector3(left ? -src.x : src.x, src.y, src.z);
                // Native cone is +Z; the authored outlet points outboard, clear of wheels.
                rot = Quaternion.LookRotation(n.Contains("WaterDrip") ? Vector3.down : new Vector3(left ? -1 : 1, -.30f, 0));
                foreach (var copy in t.GetComponentsInChildren(T("CCL.Types.Components.CopyVanillaParticleSystem"), true))
                {
                    Set(copy,"UseCustomShapeSize",true);
                    Set(copy,"ShapeSizeMultiplier",n.Contains("WaterDrip") ? new Vector3(1,.02f,1) : Vector3.one*.65f);
                    Set(copy,"UseCustomStartSize",true); Set(copy,"StartSizeMultiplier",.65f);
                }
            }
            else if (n == "Whistle") { p = whistle; rot = Quaternion.Euler(-90, 0, 0); }
            else if (n.Contains("Safety")) { p = safety; rot = Quaternion.Euler(-90, 0, 0); }
            else if (n == "Blowdown") { p = blowdown; rot = Quaternion.Euler(90, 0, 0); }
            
            else if (n.Contains("Crack") || n.Contains("Leak")) p = new Vector3(0, 1.0f, 4.4f);
            if (p.HasValue) { t.localPosition = p.Value; if (rot.HasValue) t.localRotation = rot.Value; }
            Line($"  particle {t.name} -> {V(t.localPosition)}");
        }
    }

    static void FixHeadlightDecoder(Transform sim)
    {
        // One seven-position native decoder: rear full/dip/markers, off, front markers/dip/full.
        // Lamp settings are normalized off=0, red=.25, markers=.5, dipped=.75, full=1.
        var old=sim.Find("headlightDecoder");
        var conn=sim.GetComponent(T(SimPrefix+"SimConnectionsDefinitionProxy"));
        var def=old.GetComponent(T(SimPrefix+"SimComponentDefinitionProxy"));
        var order=(System.Collections.IList)conn.GetType().GetField("executionOrder").GetValue(conn);
        order.Remove(def);
        Object.DestroyImmediate(old.gameObject);
        var decoder=NewDefinition(sim,"fiveATLightSelector",SimPrefix+"MultiplePortDecoderEncoderDefinitionProxy");
        decoder.GetType().GetMethod("ApplyS282Defaults").Invoke(decoder,null);
        Set(decoder,"combinations",7); Set(decoder,"defaultOutputValue",.5f);
        Set(decoder,"matchClosestOutputValue",true); Set(decoder,"saveState",true);
        SetArraySize(decoder,"values",7);
        float[,] modes={{.25f,1f},{.25f,.75f},{.25f,.5f},{0f,0f},{.5f,.25f},{.75f,.25f},{1f,.25f}};
        for(int i=0;i<7;i++) {
            string row="values.Array.data["+i+"].array"; SetArraySize(decoder,row,3);
            Set(decoder,row+".Array.data[0]",modes[i,0]); Set(decoder,row+".Array.data[1]",modes[i,1]);
            Set(decoder,row+".Array.data[2]",i/6f);
        }
        SerializeDefinition(decoder);
        var oc=Add(decoder.gameObject,"CCL.Types.Proxies.Controls.OverridableControlProxy");
        Set(oc,"ControlType",8); Set(oc,"portId","fiveATLightSelector.HEADLIGHTS_EXT_IN");
        EditorUtility.SetDirty(conn);
    }

    // CCL 3.1.9's tender wizard serializes the dynamo -> electronics reference with its endpoints reversed (LLW finding)
    static void FixTenderWizardRef(Transform sim)
    {
        var so = new SerializedObject(sim.GetComponent(T("CCL.Types.Proxies.Ports.SimConnectionsDefinitionProxy")));
        var refs = so.FindProperty("portReferenceConnections");
        for (int i = 0; i < refs.arraySize; i++)
        {
            var l = refs.GetArrayElementAtIndex(i);
            if (l.FindPropertyRelative("portReferenceId").stringValue == "dynamoFlowDummy.DYNAMO_FLOW_NORMALIZED" &&
                l.FindPropertyRelative("portId").stringValue == "electronicsFuseControllerDummy.CONTROLLING_PORT")
            {
                l.FindPropertyRelative("portReferenceId").stringValue = "electronicsFuseControllerDummy.CONTROLLING_PORT";
                l.FindPropertyRelative("portId").stringValue = "dynamoFlowDummy.DYNAMO_FLOW_NORMALIZED";
                Line("  corrected tender wizard dynamo -> electronics reference");
            }
        }
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    // ------------------------------------------------------------------ sound: native DV systems + original 5AT exhaust/hooter
    static GameObject BuildSound()
    {
        var root = new GameObject(Loco.Id + "_Sound");
        var eng = Child(root.transform, "[sim] Engine", Vector3.zero);
        var chuff = Add(Child(eng, "SteamChuffMain", new Vector3(0, 3.9f, 5.118f)).gameObject, "CCL.Types.Components.CopyChuffSystem");
        Set(chuff, "LocomotiveType", 1);
        Set(chuff, "chuffEventPortId", "steamEngine.CHUFF_EVENT");
        Set(chuff, "exhaustPressurePortId", "steamEngine.EXHAUST_PRESSURE");
        Set(chuff, "chuffFrequencyPortId", "steamEngine.CHUFF_FREQUENCY");
        Set(chuff, "cylinderWaterNormalizedPortId", "steamEngine.WATER_IN_CYLINDERS_NORMALIZED");
        Set(chuff, "cylinderCockControlPortId", "cylinderCock.EXT_IN");
        Set(chuff, "ashesInPipesPortId", "steamEngine.ASHES_IN_PIPES");
        Vector3 cab = new Vector3(0, 2.6f, -3.4f), cyl = new Vector3(0, 1.1f, 4.4f), wheels = new Vector3(0, 0.9f, 0f), fire = new Vector3(0, 2.0f, -1.8f);
        var systems = new (string name, int sys, string p1, string p2, Vector3 pos)[]
        {
            ("Steam air pump", 3013, "compressor.PRODUCTION_RATE_NORMALIZED", "", new Vector3(-1.1f, 1.4f, -1.3f)),
            ("Blowdown", 3004, "boiler.BLOWDOWN_FLOW_NORMALIZED", "", new Vector3(1.0f, 1.3f, -1.5f)),
            ("CoalDump", 3000, "firebox.COAL_DUMP_FLOW_NORMALIZED", "", fire),
            ("CrownSheetBoiling", 3012, "boiler.CROWN_SHEET_TEMPERATURE_NORMALIZED", "boiler.IS_BROKEN", fire),
            ("CylinderCock L", 3007, "steamEngine.CYLINDER_COCK_FLOW_NORMALIZED", "", new Vector3(-1.05f, 0.95f, 4.4f)),
            ("CylinderCock R", 3007, "steamEngine.CYLINDER_COCK_FLOW_NORMALIZED", "", new Vector3(1.05f, 0.95f, 4.4f)),
            ("CylinderCrack", 3006, "steamEngine.CYLINDER_CRACK_FLOW_NORMALIZED", "", cyl),
            ("Dynamo", 3014, "dynamo.DYNAMO_FLOW_NORMALIZED", "", new Vector3(0.94f, 2.3f, 4.75f)),
            ("Fire", 3001, "firebox.COMBUSTION_RATE_NORMALIZED", "", fire),
            ("FireboxWind", 3002, ActualCombustionAirPort100, "", fire),
            ("Injector", 3008, "boiler.INJECTOR_FLOW_NORMALIZED", "", cab),
            // Mechanical lubrication stays simulated; omit its repetitive squeak
            // and legacy hand-priming loop for the 5AT on/off lubricator control.
            ("Sand", 0, "sander.SAND_FLOW", "", new Vector3(0, 0.6f, 1.0f)),
            ("SteamChestAdmissionMain", 3005, "steamEngine.INTAKE_FLOW_NORMALIZED", "", cyl),
            ("SteamSafetyRelease", 3003, "boiler.SAFETY_VALVE_NORMALIZED", "", new Vector3(0, 4.0f, -1.48f)),
            ("ValveGearNoOil", 3011, "oilingPoints.LOWEST_OIL_LEVEL_AUDIO", "traction.WHEEL_RPM_EXT_IN", wheels),
            ("ValveGear", 3009, "steamEngine.CHUFF_FREQUENCY", "", wheels),
            ("ValveGearDamaged", 3010, "lubricator.LUBRICATION_AUDIO_NORMALIZED", "traction.WHEEL_RPM_EXT_IN", wheels),
        };
        foreach (var s in systems)
        {
            var c = Add(Child(eng, s.name, s.pos).gameObject, "CCL.Types.Components.CopyVanillaAudioSystem");
            Set(c, "AudioSystem", s.sys); Set(c, "PortId1", s.p1); Set(c, "PortId2", s.p2);
        }
        BuildBuzzer(eng);
        BuildFanAudio(eng);
        BuildStarterAudio(eng);
        BuildOriginalExhaust098(eng);
        BuildOriginalWhistle098(eng);
        string path = $"{Loco.Folder}/{Loco.Id}_Sound.prefab";
        var prefab = PrefabUtility.SaveAsPrefabAsset(root, path);
        Object.DestroyImmediate(root);
        Line($"sound: native S282 wet/ash donor + original 5AT pressure-aware exhaust and single-bell hooter + {systems.Length} retained auxiliary systems");
        return prefab;
    }

    // ------------------------------------------------------------------ car type, livery, pack, HUD
    static void ConfigureAssets(CarDef c)
    {
        Section($"{c.Name}: assets");
        carFolder = c.Folder;
        var type = FindAsset("CustomCarType");
        var livery = FindAsset("CustomCarVariant");
        Set(type, "mass", c.Mass);
        Set(type, "wheelRadius", c.WheelRadius);
        ConfigurePhysicsAsset(c, type);
        Set(type, "IsSteamLocomotive", !c.Tender);
        Set(livery, "FrontBogie", 10000);
        Set(livery, "RearBogie", 10000);
        Set(livery, "BufferType", 10000);
        Set(livery, "UseCustomHosePositions", false);
        Set(livery, "HideHookPlates", true);
        Set(livery, "HideFrontCoupler", c.DrawbarFront);
        Set(livery, "HideBackCoupler", c.DrawbarRear);
        var dirty = new List<Object> { type, livery };
        if (!c.Tender)
        {
            var pack = FindAsset("CustomCarPack");
            var hud = ScriptableObject.CreateInstance(T("CCL.Types.HUD.VanillaHUDLayout"));
            AssetDatabase.CreateAsset(hud, $"{c.Folder}/{c.Id}_hud.asset");
            ConfigureOilHUD(hud);
            Set(type, "GeneralLicense", "SH282");
            Set(type, "HUDLayout", hud);
            Set(type, "SimAudioPrefab", BuildSound());
            Set(pack, "PackName", c.Name);
            Set(pack, "Version", Version);
            Set(pack, "Author", "james-taplin & Claude");
            dirty.Add(pack); dirty.Add(hud);
        }
        foreach (var o in dirty) EditorUtility.SetDirty(o);
        type.GetType().GetMethod("ForceValidation", BF)?.Invoke(type, null);
        livery.GetType().GetMethod("ForceValidation", BF)?.Invoke(livery, null);
        AssetDatabase.SaveAssets();
        Line($"mass {c.Mass:F0} kg, wheel radius {c.WheelRadius}, couplers hidden front {c.DrawbarFront} back {c.DrawbarRear}");
    }

    static void LinkTender()
    {
        Section("Engine + tender pack");
        carFolder = Loco.Folder;
        var pack = FindAsset("CustomCarPack");
        var locoType = FindAsset("CustomCarType");
        var locoLivery = FindAsset("CustomCarVariant");
        carFolder = Tender.Folder;
        var tenderType = FindAsset("CustomCarType");
        var tenderLivery = FindAsset("CustomCarVariant");
        carFolder = Loco.Folder;
        Set(pack, "Cars", new List<Object> { locoType, tenderType });
        string lid = Get<string>(locoLivery, "id"), tid = Get<string>(tenderLivery, "id");
        Set(locoLivery, "TrainsetLiveries", new List<string> { lid, tid });
        locoLivery.GetType().GetMethod("ForceValidation", BF)?.Invoke(locoLivery, null);
        foreach (var o in new[] { pack, locoLivery }) EditorUtility.SetDirty(o);
        AssetDatabase.SaveAssets();
        Line($"pack cars: {lid} + {tid}; trainset [{lid}, {tid}]");
    }

    static void Export()
    {
        Section("Export");
        carFolder = Loco.Folder;
        var pack = FindAsset("CustomCarPack");
        string dir = Path.Combine(outDir, Loco.Name);
        if (Directory.Exists(dir)) foreach (var f in Directory.GetFiles(dir)) File.Delete(f);
        Directory.CreateDirectory(dir);
        var wiz = T("CCL.Creator.Wizards.ExportPackWizard");
        var reqs = (Array)wiz.GetMethod("GetRequirements", BF).Invoke(null,new object[]{pack});
        wiz.GetMethod("Export", BF).Invoke(null, new object[] { pack, dir, reqs });
        if (!File.Exists(Path.Combine(dir, "ccl_bundle"))) throw new InvalidOperationException("CCL export produced no bundle; inspect the Unity compilation/build log.");
        string info = Path.Combine(dir, "Info.json");
        if (File.Exists(info)) File.WriteAllText(info, File.ReadAllText(info).Replace("\"Requirements\":[]", "\"Requirements\":[\"DVCustomCarLoader\"]"));
        ExportCareerLicense(dir);
        ExportBurnerRuntime(dir);
        foreach (var f in Directory.GetFiles(dir, "*", SearchOption.AllDirectories)) Line($"  {f.Substring(dir.Length + 1)} {new FileInfo(f).Length:N0} bytes");
    }

    static Bounds BoundsOf(GameObject go)
    {
        var rs = go.GetComponentsInChildren<Renderer>();
        var b = rs[0].bounds;
        foreach (var r in rs) b.Encapsulate(r.bounds);
        return b;
    }
}
