using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Cab control labels in the style of the game's own label plates: a solid
    // plate on a short standoff pillar, cast onto the real panel behind it, so
    // nothing floats and no face is coplanar with another. All-caps names
    // confirmed with James (checkpoint 92).
    const string BurnerLabelRoot = "Burner control labels";

    struct CabLabelSpec
    {
        public string Caption; public Vector3 At, Into; public bool Small; public float Standoff;
        public CabLabelSpec(string caption, Vector3 at, Vector3 into, bool small = false, float standoff = 0)
        { Caption = caption; At = at; Into = into; Small = small; Standoff = standoff; }
    }
    struct CabLabelPlacement { public CabLabelSpec Spec; public Vector3 Surface; public Quaternion Rotation; public float Distance; }

    static readonly Vector3 IntoBackhead = Vector3.forward, IntoLeftWall = Vector3.left, IntoRearWall = Vector3.back, IntoPedestal = Vector3.right;
    // Engine-frame anchors beside each control (see renders/cp92_label_probe/probe.txt).
    static readonly CabLabelSpec[] CabLabelSpecs = {
        new CabLabelSpec("REGULATOR", new Vector3(-.470f, 2.860f, -3.05f), IntoBackhead),
        new CabLabelSpec("WHISTLE", new Vector3(-.640f, 3.330f, -3.05f), IntoBackhead),
        new CabLabelSpec("REVERSER", new Vector3(-1.10f, 2.300f, -3.120f), IntoLeftWall),
        new CabLabelSpec("OIL FEED", new Vector3(-.170f, 2.505f, -3.05f), IntoBackhead),
        new CabLabelSpec("ATOMISER", new Vector3(.170f, 2.470f, -3.05f), IntoBackhead),
        new CabLabelSpec("BURNER", new Vector3(0f, 2.190f, -3.05f), IntoBackhead),
        new CabLabelSpec("BLOWER FANS", new Vector3(.470f, 3.200f, -3.05f), IntoBackhead),
        new CabLabelSpec("INJECTOR", new Vector3(.650f, 2.845f, -3.05f), IntoBackhead),
        new CabLabelSpec("TENDER FUEL", new Vector3(.260f, 3.080f, -3.05f), IntoBackhead),
        // On the curved manifold: square to the crew, with a longer pillar to clear the curve.
        new CabLabelSpec("LUBRICATOR", new Vector3(0f, 3.465f, -3.05f), IntoBackhead, false, .022f),
        new CabLabelSpec("DYNAMO", new Vector3(.260f, 3.465f, -3.05f), IntoBackhead, false, .022f),
        new CabLabelSpec("COMPRESSOR", new Vector3(-.260f, 3.465f, -3.05f), IntoBackhead, false, .022f),
        new CabLabelSpec("COMP ON", new Vector3(.430f, 2.098f, -3.05f), IntoBackhead),
        new CabLabelSpec("DYNAMO ON", new Vector3(.600f, 2.098f, -3.05f), IntoBackhead),
        new CabLabelSpec("LUBE ON", new Vector3(.770f, 2.098f, -3.05f), IntoBackhead),
        new CabLabelSpec("DAMPER", new Vector3(.300f, 1.700f, -3.05f), IntoBackhead),
        new CabLabelSpec("BLOWDOWN", new Vector3(.560f, 1.700f, -3.05f), IntoBackhead),
        new CabLabelSpec("CYLINDER COCKS", new Vector3(-.480f, 1.860f, -3.05f), IntoBackhead),
        new CabLabelSpec("SANDER", new Vector3(-.470f, 1.650f, -3.430f), Vector3.down),
        new CabLabelSpec("BRAKE CUTOUT", new Vector3(-.60f, 1.900f, -3.075f), IntoPedestal),
        new CabLabelSpec("TRAIN BRAKE", new Vector3(-.60f, 2.085f, -3.070f), IntoPedestal),
        new CabLabelSpec("INDEPENDENT BRAKE", new Vector3(-.60f, 2.085f, -3.205f), IntoPedestal),
        new CabLabelSpec("BRAKE RELEASE", new Vector3(-.60f, 2.050f, -3.230f), IntoPedestal),
        new CabLabelSpec("HEADLIGHTS", new Vector3(-1.10f, 2.285f, -4.030f), IntoLeftWall),
        new CabLabelSpec("CAB LIGHT", new Vector3(-1.10f, 2.285f, -3.910f), IntoLeftWall),
        new CabLabelSpec("BUZZER", new Vector3(-1.10f, 2.285f, -3.790f), IntoLeftWall),
        new CabLabelSpec("WIPERS", new Vector3(-1.10f, 2.285f, -3.670f), IntoLeftWall),
        new CabLabelSpec("MAIN", new Vector3(-.680f, 2.800f, -4.80f), IntoRearWall),
    };
    // Kept for older review scripts that enumerate caption names.
    static readonly string[] Cab100Captions = CabLabelSpecs.Select(s => s.Caption).ToArray();

    // Printed flat label quads in cab_instrument_art replaced by standoff plates
    // (centre and size in the engine frame). The 72 V header and dials remain.
    static readonly (Vector3 centre, Vector3 size)[] PrintedCabLabels = {
        (new Vector3(.260f, 3.650f, -2.747f), new Vector3(.155f, .035f, 0)),   // GENERATOR (floating)
        (new Vector3(0f, 3.650f, -2.747f), new Vector3(.155f, .035f, 0)),      // LUBRICATOR (floating)
        (new Vector3(-.380f, 1.910f, -3.011f), new Vector3(.130f, .026f, 0)),  // BRAKE CUTOUT
        (new Vector3(-1.253f, 2.405f, -4.060f), new Vector3(0, .023f, .074f)), // R-OFF-F
        (new Vector3(-1.253f, 2.405f, -3.980f), new Vector3(0, .023f, .074f)), // CAB
        (new Vector3(-1.253f, 2.405f, -3.900f), new Vector3(0, .023f, .074f)), // BUZZER
        (new Vector3(-1.253f, 2.405f, -3.820f), new Vector3(0, .023f, .074f)), // WIPERS
        (new Vector3(-1.253f, 2.405f, -3.740f), new Vector3(0, .023f, .074f)), // AIR
        (new Vector3(-.680f, 2.740f, -4.940f), new Vector3(.120f, .030f, 0)),  // MAIN
        (new Vector3(-1.130f, 2.923f, -4.909f), new Vector3(.042f, .014f, 0)), // LIGHTS
        (new Vector3(-1.084f, 2.923f, -4.909f), new Vector3(.042f, .014f, 0)), // AUX
        (new Vector3(-1.038f, 2.923f, -4.909f), new Vector3(.042f, .014f, 0)), // BUZZ
    };

    // Runs after UV application and control relocation, before native state
    // generation. The published atlases and their texture originals are intact.
    static void ConfigureBurnerLabels()
    {
        string exteriorPath = Loco.Folder + "/" + Loco.Id + "_template.prefab";
        string interiorPath = Loco.Folder + "/" + Loco.Id + "_interior.prefab";
        var log = new StringBuilder();
        var placements = PlaceCabLabels(AssetDatabase.LoadAssetAtPath<GameObject>(interiorPath), AssetDatabase.LoadAssetAtPath<GameObject>(exteriorPath), log);
        var exterior = PrefabUtility.LoadPrefabContents(exteriorPath);
        var interior = PrefabUtility.LoadPrefabContents(interiorPath);
        try
        {
            var art = exterior.GetComponentsInChildren<MeshFilter>(true).Single(m => m.name == "cab_instrument_art");
            RemoveSupersededBurnerPlaques(art);
            RemovePrintedCabLabels(art, true);
            Kill(interior.transform.Find(BurnerLabelRoot));
            var labels = Child(interior.transform, BurnerLabelRoot, Vector3.zero);
            BuildCabLabels(labels, placements, true);
            // Native CCL substitutes the interior for this render-only preview.
            var lod = exterior.transform.Find("[interior LOD]");
            if (!lod) throw new InvalidOperationException("Cab labels cannot find the native interior LOD");
            Kill(lod.Find(BurnerLabelRoot));
            var lodLabels = Object.Instantiate(labels.gameObject, lod).transform;
            lodLabels.name = BurnerLabelRoot;
            lodLabels.localPosition = labels.localPosition; lodLabels.localRotation = labels.localRotation; lodLabels.localScale = labels.localScale;
            if (labels.GetComponentsInChildren<MeshRenderer>(true).Length != CabLabelSpecs.Length ||
                lodLabels.GetComponentsInChildren<MeshRenderer>(true).Length != CabLabelSpecs.Length ||
                labels.GetComponentsInChildren<Collider>(true).Length != 0)
                throw new InvalidOperationException("Cab labels must provide matching visual-only captions in the interior and its LOD");
            PrefabUtility.SaveAsPrefabAsset(interior, interiorPath);
            PrefabUtility.SaveAsPrefabAsset(exterior, exteriorPath);
            AssetDatabase.SaveAssets();
            Report.Append(log);
            Line($"Cab labels: {CabLabelSpecs.Length} standoff plates cast onto cab surfaces; {PrintedCabLabels.Length} printed flat labels retired; original UVs and textures retained");
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(interior);
            PrefabUtility.UnloadPrefabContents(exterior);
        }
    }

    // Instantiates the prefabs in the open scene, casts each anchor onto the
    // cab surfaces (controls, labels, fittings and LODs excluded) and checks
    // every plate against controls and other plates.
    static List<CabLabelPlacement> PlaceCabLabels(GameObject interiorAsset, GameObject exteriorAsset, StringBuilder log, bool strict = true)
    {
        var interior = Object.Instantiate(interiorAsset); var exterior = Object.Instantiate(exteriorAsset);
        var result = new List<CabLabelPlacement>();
        try
        {
            var lod = exterior.transform.Find("[interior LOD]"); if (lod) lod.gameObject.SetActive(false);
            foreach (var c in interior.GetComponentsInChildren<Collider>(true).Concat(exterior.GetComponentsInChildren<Collider>(true))) c.enabled = false;
            var skip = new[] { "Controls", BurnerLabelRoot, "Ancillary status", "Sealed fire viewing window", "Fuel flow gauge", "Fuel cut warning" };
            foreach (var root in new[] { interior, exterior })
                foreach (var f in root.GetComponentsInChildren<MeshFilter>(false))
                {
                    if (!f.sharedMesh || f.name.Contains("instrument_art") || f.name.Contains("door_art") || f.name.Contains("LOD")) continue;
                    bool excluded = false;
                    for (var t = f.transform; t && !excluded; t = t.parent) excluded = skip.Contains(t.name) || t.name.Contains("LOD");
                    if (excluded) continue;
                    f.gameObject.AddComponent<MeshCollider>().sharedMesh = f.sharedMesh;
                }
            Physics.SyncTransforms();
            var controlBounds = interior.transform.Find("Controls").Cast<Transform>()
                .Select(c => (c.name, c.GetComponentsInChildren<Renderer>(true).Select(r => r.bounds).ToArray())).ToList();
            Font font = null;
            var placed = new List<(string caption, Vector3[] corners)>();
            foreach (var spec in CabLabelSpecs)
            try
            {
                var origin = spec.At - spec.Into * .02f;
                var hits = Physics.RaycastAll(origin, spec.Into, .45f).Where(h => h.collider is MeshCollider).OrderBy(h => h.distance).ToArray();
                if (hits.Length == 0) throw new InvalidOperationException($"Cab label {spec.Caption}: no cab surface behind {V(spec.At)} along {V(spec.Into)}");
                var hit = hits[0];
                // Square to the crew along the authored direction, never tilted to a local surface.
                var into = spec.Into;
                var up = Vector3.ProjectOnPlane(Vector3.up, into).normalized;
                if (up.sqrMagnitude < .5f) up = Vector3.forward; // floor captions read from the crew's approach
                var rotation = Quaternion.LookRotation(into, up);
                var size = CabLabelSize(spec, font, out _, out _);
                float standoff = CabLabelStandoff(spec);
                var corners = new List<Vector3>();
                foreach (float sx in new[] { -.5f, .5f }) foreach (float sy in new[] { -.5f, .5f }) foreach (float sz in new[] { 0f, 1f })
                    corners.Add(hit.point + rotation * new Vector3(size.x * sx, size.y * sy, -standoff * sz));
                var box = new Bounds(corners[0], Vector3.zero); foreach (var c in corners) box.Encapsulate(c);
                foreach (var (name, bounds) in controlBounds)
                    foreach (var b in bounds)
                    {
                        var shrunk = new Bounds(b.center, b.size - Vector3.one * .004f);
                        if (shrunk.Intersects(box)) throw new InvalidOperationException($"Cab label {spec.Caption} at {V(hit.point)} overlaps {name}");
                    }
                foreach (var (other, oc) in placed)
                {
                    var ob = new Bounds(oc[0], Vector3.zero); foreach (var c in oc) ob.Encapsulate(c);
                    if (ob.Intersects(new Bounds(box.center, box.size - Vector3.one * .001f))) throw new InvalidOperationException($"Cab label {spec.Caption} overlaps label {other}");
                }
                placed.Add((spec.Caption, corners.ToArray()));
                result.Add(new CabLabelPlacement { Spec = spec, Surface = hit.point, Rotation = rotation, Distance = hit.distance });
                log.AppendLine($"  label {spec.Caption}: on {hit.collider.name} at {V(hit.point)}, facing {V(-into)}, plate {size.x * 1000:F0}x{size.y * 1000:F0} mm, standoff {standoff * 1000:F0} mm");
            }
            catch (InvalidOperationException e) when (!strict) { log.AppendLine("  SKIPPED " + e.Message); }
        }
        finally { Object.DestroyImmediate(interior); Object.DestroyImmediate(exterior); }
        return result;
    }

    const string CabLabelTexture = "Assets/5AT/CabLabels/5AT_cab_labels.png";
    static Dictionary<string, RectInt> cabLabelCells;

    // Printed plate faces from tools/cab_label_atlas.py: 4 px per mm, 84 px = 21 mm plates.
    static Dictionary<string, RectInt> CabLabelCells()
    {
        if (cabLabelCells != null) return cabLabelCells;
        string layout = OutPath("textures/cab_labels/5AT_cab_labels.txt");
        if (!System.IO.File.Exists(layout)) throw new InvalidOperationException("Run tools/cab_label_atlas.py first: " + layout);
        cabLabelCells = System.IO.File.ReadAllLines(layout).Where(l => l.Contains("|")).Select(l => l.Split('|'))
            .ToDictionary(f => f[0], f => new RectInt(int.Parse(f[1]), int.Parse(f[2]), int.Parse(f[3]), int.Parse(f[4])));
        return cabLabelCells;
    }

    static Texture2D CabLabelAtlas()
    {
        string source = OutPath("textures/cab_labels/5AT_cab_labels.png");
        System.IO.Directory.CreateDirectory(System.IO.Path.Combine(Application.dataPath, "5AT/CabLabels"));
        string target = System.IO.Path.Combine(Application.dataPath, "5AT/CabLabels/5AT_cab_labels.png");
        if (!System.IO.File.Exists(target) || !System.IO.File.ReadAllBytes(target).SequenceEqual(System.IO.File.ReadAllBytes(source)))
            System.IO.File.Copy(source, target, true);
        AssetDatabase.ImportAsset(CabLabelTexture, ImportAssetOptions.ForceSynchronousImport);
        var importer = (TextureImporter)AssetImporter.GetAtPath(CabLabelTexture);
        importer.textureType = TextureImporterType.Default; importer.sRGBTexture = true; importer.mipmapEnabled = true;
        importer.wrapMode = TextureWrapMode.Clamp; importer.filterMode = FilterMode.Trilinear; importer.anisoLevel = 4;
        importer.maxTextureSize = 2048; importer.textureCompression = TextureImporterCompression.CompressedHQ;
        importer.alphaSource = TextureImporterAlphaSource.None;
        importer.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(CabLabelTexture);
    }

    static float CabLabelStandoff(CabLabelSpec spec) => spec.Standoff > 0 ? spec.Standoff : spec.Small ? .008f : .012f;

    static Vector2 CabLabelSize(CabLabelSpec spec, Font font, out float characterSize, out float textWidth)
    {
        if (!CabLabelCells().TryGetValue(spec.Caption, out var cell)) throw new InvalidOperationException("No printed label cell for " + spec.Caption);
        float scale = spec.Small ? .62f : 1f;
        characterSize = 0; textWidth = cell.width / 4000f * scale;
        return new Vector2(cell.width / 4000f, cell.height / 4000f) * scale;
    }

    static void BuildCabLabels(Transform parent, List<CabLabelPlacement> placements, bool persist)
    {
        var atlas = CabLabelAtlas();
        string matPath = Work + "/cab_label_plates.mat";
        var plate = persist ? AssetDatabase.LoadAssetAtPath<Material>(matPath) : null;
        if (!plate)
        {
            var shader = Shader.Find("5AT/Dry Interior");
            if (!shader || ShaderUtil.ShaderHasError(shader)) throw new InvalidOperationException("Cab labels need the established dry interior shader");
            plate = new Material(shader) { name = "cab_label_plates" };
            if (persist) AssetDatabase.CreateAsset(plate, matPath);
        }
        plate.mainTexture = atlas; plate.color = Color.white;
        plate.SetFloat("_Metallic", 0); plate.SetFloat("_Glossiness", .25f);
        plate.SetColor("_EmissionColor", Color.black); plate.DisableKeyword("_EMISSION");
        if (persist) EditorUtility.SetDirty(plate);
        var cells = CabLabelCells(); var edge = cells["__EDGE__"];
        int index = 0;
        foreach (var p in placements)
        {
            var spec = p.Spec;
            var root = Child(parent, spec.Caption + (parent.Find(spec.Caption) ? " " + (++index) : ""), parent.InverseTransformPoint(p.Surface));
            root.rotation = p.Rotation;
            var size = CabLabelSize(spec, null, out _, out _);
            float standoff = CabLabelStandoff(spec), thick = spec.Small ? .002f : .003f;
            string key = "cab_label_" + root.name.Replace(' ', '_').ToLowerInvariant();
            // Local +Z points into the panel; the printed face looks at the crew from -standoff.
            var pillarSize = new Vector2(Mathf.Min(.010f, size.x * .3f), Mathf.Min(.008f, size.y * .5f));
            var mesh = LabelPlateMesh(key, size, pillarSize, standoff, thick, cells[spec.Caption], edge, persist);
            FirePart(root, "Plate", mesh, plate).receiveShadows = true;
        }
    }

    // One closed mesh: printed plate (front face mapped to its atlas cell, other
    // faces to the plain plate cell) and a standoff pillar sunk 2 mm into the panel.
    static Mesh LabelPlateMesh(string name, Vector2 size, Vector2 pillar, float standoff, float thick, RectInt cell, RectInt edge, bool persist)
    {
        const float AtlasW = 2048, AtlasH = 512;
        Vector2 Uv(RectInt r, float u, float w) => new Vector2((r.x + .5f + u * (r.width - 1)) / AtlasW, 1 - (r.y + .5f + (1 - w) * (r.height - 1)) / AtlasH);
        var plain = Uv(edge, .5f, .5f);
        var v = new List<Vector3>(); var n = new List<Vector3>(); var uv = new List<Vector2>(); var t = new List<int>();
        void Box(float bw, float bh, float z0, float z1, bool printed)
        {
            float x = bw * .5f, y = bh * .5f;
            void Face(Vector3 normal, Vector3 a, Vector3 b, Vector3 c, Vector3 d, bool front)
            {
                int s = v.Count; v.AddRange(new[] { a, b, c, d });
                foreach (var q in new[] { a, b, c, d })
                {
                    n.Add(normal);
                    // Viewed from -Z, local +X is to the reader's right.
                    uv.Add(front ? Uv(cell, (q.x + x) / bw, (q.y + y) / bh) : plain);
                }
                bool flip = Vector3.Dot(Vector3.Cross(b - a, c - a), normal) < 0;
                t.AddRange(flip ? new[] { s, s + 2, s + 1, s, s + 3, s + 2 } : new[] { s, s + 1, s + 2, s, s + 2, s + 3 });
            }
            Face(Vector3.back, new Vector3(-x, -y, z0), new Vector3(-x, y, z0), new Vector3(x, y, z0), new Vector3(x, -y, z0), printed);
            Face(Vector3.forward, new Vector3(-x, -y, z1), new Vector3(x, -y, z1), new Vector3(x, y, z1), new Vector3(-x, y, z1), false);
            Face(Vector3.left, new Vector3(-x, -y, z0), new Vector3(-x, -y, z1), new Vector3(-x, y, z1), new Vector3(-x, y, z0), false);
            Face(Vector3.right, new Vector3(x, -y, z0), new Vector3(x, y, z0), new Vector3(x, y, z1), new Vector3(x, -y, z1), false);
            Face(Vector3.up, new Vector3(-x, y, z0), new Vector3(-x, y, z1), new Vector3(x, y, z1), new Vector3(x, y, z0), false);
            Face(Vector3.down, new Vector3(-x, -y, z0), new Vector3(x, -y, z0), new Vector3(x, -y, z1), new Vector3(-x, -y, z1), false);
        }
        Box(size.x, size.y, -standoff, -(standoff - thick), true);
        Box(pillar.x, pillar.y, -(standoff - thick) - .0005f, .002f, false);
        var mesh = new Mesh { name = name }; mesh.SetVertices(v); mesh.SetNormals(n); mesh.SetUVs(0, uv); mesh.SetTriangles(t, 0);
        mesh.RecalculateTangents(); mesh.RecalculateBounds();
        if (persist) AssetDatabase.CreateAsset(mesh, AssetDatabase.GenerateUniqueAssetPath(Work + "/" + name + ".asset"));
        return mesh;
    }

    static void RemovePrintedCabLabels(MeshFilter filter, bool persist)
    {
        var original = filter.sharedMesh; var vertices = original.vertices;
        var counts = new int[PrintedCabLabels.Length];
        var copy = Object.Instantiate(original); copy.name = original.name.Replace("_cab_labels100", "") + "_cab_labels92";
        for (int sub = 0; sub < original.subMeshCount; sub++)
        {
            var tris = original.GetTriangles(sub); var keep = new List<int>();
            for (int i = 0; i < tris.Length; i += 3)
            {
                int matched = -1;
                for (int k = 0; k < PrintedCabLabels.Length && matched < 0; k++)
                {
                    var (centre, size) = PrintedCabLabels[k]; bool inside = true;
                    for (int c = 0; c < 3; c++)
                    {
                        var p = filter.transform.TransformPoint(vertices[tris[i + c]]) - centre;
                        inside &= Mathf.Abs(p.x) <= size.x * .5f + .0015f && Mathf.Abs(p.y) <= size.y * .5f + .0015f && Mathf.Abs(p.z) <= size.z * .5f + .0015f;
                    }
                    if (inside) matched = k;
                }
                if (matched >= 0) counts[matched]++; else keep.AddRange(new[] { tris[i], tris[i + 1], tris[i + 2] });
            }
            copy.SetTriangles(keep, sub);
        }
        if (counts.Any(c => c != 2)) throw new InvalidOperationException("Expected two faces per printed cab label: " + string.Join(",", counts));
        copy.RecalculateBounds();
        if (persist) AssetDatabase.CreateAsset(copy, AssetDatabase.GenerateUniqueAssetPath(Work + "/" + copy.name + ".asset"));
        filter.sharedMesh = copy;
    }

    static void RemoveSupersededBurnerPlaques(MeshFilter filter)
    {
        var original = filter.sharedMesh;
        var centres = new[] {
            new Vector3(-.170f, 2.520f, -2.747f), // Relocated OIL FEED.
            new Vector3(.170f, 2.520f, -2.747f),  // Relocated ATOMISER.
            new Vector3(.470f, 2.940f, -2.747f),  // Original BLOWER.
            new Vector3(.650f, 2.580f, -2.747f)   // FEED PUMP replaced with INJECTOR.
        };
        var counts = new int[centres.Length];
        var vertices = original.vertices;
        var keep = new List<int>[original.subMeshCount];
        for (int sub = 0; sub < original.subMeshCount; sub++)
        {
            keep[sub] = new List<int>();
            var triangles = original.GetTriangles(sub);
            for (int n = 0; n < triangles.Length; n += 3)
            {
                int matched = -1;
                for (int plate = 0; plate < centres.Length; plate++)
                {
                    bool inside = true;
                    for (int corner = 0; corner < 3; corner++)
                    {
                        Vector3 p = filter.transform.TransformPoint(vertices[triangles[n + corner]]) - centres[plate];
                        inside &= Mathf.Abs(p.x) <= .0776f && Mathf.Abs(p.y) <= .0176f && Mathf.Abs(p.z) <= .001f;
                    }
                    if (inside) { matched = plate; break; }
                }
                if (matched >= 0) counts[matched]++;
                else keep[sub].AddRange(new[] { triangles[n], triangles[n + 1], triangles[n + 2] });
            }
        }
        if (counts.All(c => c == 0) && original.name.EndsWith("_cab_labels100")) return;
        bool previousBurnerPass = original.name.EndsWith("_burner_labels");
        if (counts.Where((c, i) => c != (previousBurnerPass && i < 3 ? 0 : 2)).Any())
            throw new InvalidOperationException("Expected exactly two faces for each superseded burner plaque: " + string.Join(",", counts));
        var copy = Object.Instantiate(original);
        copy.name = original.name + "_cab_labels100";
        for (int sub = 0; sub < copy.subMeshCount; sub++) copy.SetTriangles(keep[sub], sub);
        copy.RecalculateBounds();
        if (!copy.vertices.SequenceEqual(original.vertices) || !copy.normals.SequenceEqual(original.normals) ||
            !copy.tangents.SequenceEqual(original.tangents))
            throw new InvalidOperationException("Burner plaque replacement changed other instrument geometry");
        AssetDatabase.CreateAsset(copy, AssetDatabase.GenerateUniqueAssetPath(Work + "/" + copy.name + ".asset"));
        filter.sharedMesh = copy;
    }

    static Material BurnerPlaqueMaterial(string name, Color colour, bool persist = true)
    {
        var shader = Shader.Find("5AT/Dry Interior");
        if (!shader || ShaderUtil.ShaderHasError(shader)) throw new InvalidOperationException("Cab labels need the established dry interior shader");
        string path = Work + "/" + name + ".mat";
        var material = persist ? AssetDatabase.LoadAssetAtPath<Material>(path) : null;
        if (!material)
        {
            material = new Material(shader) { name = name };
            if (persist) AssetDatabase.CreateAsset(material, path);
        }
        material.color = colour;
        material.SetFloat("_Metallic", 0);
        material.SetFloat("_Glossiness", .22f);
        material.SetColor("_EmissionColor", Color.black);
        material.DisableKeyword("_EMISSION");
        if (persist) EditorUtility.SetDirty(material);
        return material;
    }
}
