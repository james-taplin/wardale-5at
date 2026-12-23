// UV layout 2: dump every final atlas mesh (all prefabs and LODs), then apply the
// offline repack (translate + uniform scale per island, no rotation, tangents kept).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static readonly string[] Uv2Atlases = { "engine", "tender", "cab" };
    // Built-in DVRT / DVRT New and cab maps ship at 2K; the optional skin pack carries 4K.
    const int BuiltInSize = 2048;

    static int Uv2Atlas(Material m)
    {
        if (!m || !m.HasProperty("_MainTex") || !m.mainTexture) return -1;
        string n = m.mainTexture.name;
        for (int i = 0; i < Uv2Atlases.Length; i++) if (n == "5AT_" + Uv2Atlases[i] + "_albedo") return i;
        return -1;
    }

    static string Uv2Key(Mesh mesh)
    {
        ulong h = 1469598103934665603UL;
        void Mix(float f) { h ^= (ulong)BitConverter.ToUInt32(BitConverter.GetBytes(f), 0); h *= 1099511628211UL; }
        foreach (var v in mesh.vertices) { Mix(v.x); Mix(v.y); Mix(v.z); }
        foreach (var u in mesh.uv) { Mix(u.x); Mix(u.y); }
        return mesh.name + "#" + mesh.vertexCount + "#" + h.ToString("x16");
    }

    static string[] Uv2Prefabs() => AssetDatabase.FindAssets("t:Prefab", new[] { Loco.Folder, Tender.Folder, Work })
        .Select(AssetDatabase.GUIDToAssetPath).Distinct().OrderBy(p => p).ToArray();

    static void Uv2Dump(string file)
    {
        var meshes = new Dictionary<Mesh, List<(string prefab, string path, Matrix4x4 m)>>();
        var atlasOf = new Dictionary<Mesh, int[]>();
        foreach (var path in Uv2Prefabs())
        {
            var root = PrefabUtility.LoadPrefabContents(path);
            try
            {
                foreach (var smr in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                    if (smr.sharedMaterials.Any(m => Uv2Atlas(m) >= 0)) throw new Exception("Skinned atlas renderer not supported: " + smr.name);
                foreach (var f in root.GetComponentsInChildren<MeshFilter>(true))
                {
                    var r = f.GetComponent<MeshRenderer>(); var mesh = f.sharedMesh;
                    if (!r || !mesh) continue;
                    var atl = r.sharedMaterials.Select(Uv2Atlas).ToArray();
                    if (atl.All(a => a < 0)) continue;
                    var subs = new int[mesh.subMeshCount];
                    for (int s = 0; s < subs.Length; s++) subs[s] = s < atl.Length ? atl[s] : -1;
                    if (atlasOf.TryGetValue(mesh, out var prev))
                    {
                        for (int s = 0; s < subs.Length; s++)
                            if (prev[s] != subs[s] && prev[s] >= 0 && subs[s] >= 0) throw new Exception("Mesh used with two atlases: " + mesh.name);
                            else if (prev[s] < 0) prev[s] = subs[s];
                    }
                    else { atlasOf[mesh] = subs; meshes[mesh] = new List<(string, string, Matrix4x4)>(); }
                    meshes[mesh].Add((path, AnimationUtility.CalculateTransformPath(f.transform, root.transform),
                        root.transform.worldToLocalMatrix * f.transform.localToWorldMatrix));
                }
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }
        using (var w = new BinaryWriter(File.Create(file)))
        {
            w.Write("5ATUV2D1"); w.Write(meshes.Count);
            foreach (var pair in meshes)
            {
                var mesh = pair.Key; int vc = mesh.vertexCount;
                w.Write(Uv2Key(mesh)); w.Write(mesh.name); w.Write(vc);
                var v = mesh.vertices; var n = mesh.normals; var t = mesh.tangents; var uv = mesh.uv;
                if (n.Length != vc) n = new Vector3[vc];
                if (t.Length != vc) t = new Vector4[vc];
                if (uv.Length != vc) throw new Exception("Atlas mesh without UV0: " + mesh.name);
                foreach (var x in v) { w.Write(x.x); w.Write(x.y); w.Write(x.z); }
                foreach (var x in n) { w.Write(x.x); w.Write(x.y); w.Write(x.z); }
                foreach (var x in t) { w.Write(x.x); w.Write(x.y); w.Write(x.z); w.Write(x.w); }
                foreach (var x in uv) { w.Write(x.x); w.Write(x.y); }
                var subs = atlasOf[mesh]; w.Write(subs.Length);
                for (int s = 0; s < subs.Length; s++)
                {
                    var idx = mesh.GetTriangles(s); w.Write(subs[s]); w.Write(idx.Length);
                    foreach (var i in idx) w.Write(i);
                }
                w.Write(pair.Value.Count);
                foreach (var (prefab, tpath, m) in pair.Value)
                {
                    w.Write(prefab); w.Write(tpath);
                    for (int i = 0; i < 16; i++) w.Write(m[i]);
                }
            }
        }
        Line($"UV2 dump: {meshes.Count} atlas meshes, {meshes.Values.Sum(l => l.Count)} renderers -> {file}");
    }

    static void ApplyUvLayout2()
    {
        Section("UV layout 2");
        Uv2Dump(Path.Combine(outDir, "uv2_dump_source.bin"));
        string mapFile = OutPath("textures/uv_layout2/uv2_map.bin");
        if (!File.Exists(mapFile))
        {
            if (Environment.GetEnvironmentVariable("PROTO_UV2_REQUIRED") == "1") throw new Exception("UV layout 2 map missing: " + mapFile);
            Warn("UV layout 2 map absent; layout 1 UVs retained (dump-only build).");
            return;
        }
        var map = new Dictionary<string, Vector2[]>();
        using (var r = new BinaryReader(File.OpenRead(mapFile)))
        {
            if (r.ReadString() != "5ATUV2M1") throw new Exception("Bad UV2 map header");
            int count = r.ReadInt32();
            for (int i = 0; i < count; i++)
            {
                string key = r.ReadString(); int vc = r.ReadInt32(); var uv = new Vector2[vc];
                for (int k = 0; k < vc; k++) uv[k] = new Vector2(r.ReadSingle(), r.ReadSingle());
                map[key] = uv;
            }
        }
        Folder(Work + "/UV2");
        var remapped = new Dictionary<Mesh, Mesh>(); int renderers = 0;
        foreach (var path in Uv2Prefabs())
        {
            var root = PrefabUtility.LoadPrefabContents(path); bool dirty = false;
            try
            {
                foreach (var f in root.GetComponentsInChildren<MeshFilter>(true))
                {
                    var r = f.GetComponent<MeshRenderer>(); var mesh = f.sharedMesh;
                    if (!r || !mesh || r.sharedMaterials.All(m => Uv2Atlas(m) < 0)) continue;
                    if (!remapped.TryGetValue(mesh, out var copy))
                    {
                        string key = Uv2Key(mesh);
                        if (!map.TryGetValue(key, out var uv)) throw new Exception("No UV2 entry for atlas mesh " + key + " in " + path);
                        copy = Object.Instantiate(mesh); copy.name = mesh.name;
                        var tangents = mesh.tangents; copy.uv = uv; if (tangents.Length == uv.Length) copy.tangents = tangents;
                        AssetDatabase.CreateAsset(copy, AssetDatabase.GenerateUniqueAssetPath(Work + "/UV2/" + mesh.name.Replace('/', '_') + ".asset"));
                        remapped[mesh] = copy;
                    }
                    f.sharedMesh = copy; dirty = true; renderers++;
                }
                if (dirty) PrefabUtility.SaveAsPrefabAsset(root, path);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }
        AssetDatabase.SaveAssets();
        if (remapped.Count != map.Count) Warn($"UV2 map has {map.Count} entries; {remapped.Count} meshes used");
        Uv2Dump(Path.Combine(outDir, "uv2_dump_applied.bin"));
        Line($"UV layout 2 applied: {remapped.Count} meshes, {renderers} renderers");
    }

    // Tiled close-range surface detail on the Standard exterior atlases.
    static void ConfigureSurfaceDetail(Material mat, string group)
    {
        string albedo = "Assets/5AT/Textures/5AT_detail_albedo.png", normal = "Assets/5AT/Textures/5AT_detail_normal.png",
            mask = "Assets/5AT/Textures/5AT_" + group + "_detailmask.png", tiling = OutPath("textures/uv_layout2/detail/detail_tiling_" + group + ".txt");
        if (!File.Exists(albedo) || !File.Exists(normal) || !File.Exists(mask) || !File.Exists(tiling)) { Line("  no surface detail for " + group); return; }
        float tile = float.Parse(File.ReadAllText(tiling).Trim(), System.Globalization.CultureInfo.InvariantCulture);
        mat.SetTexture("_DetailAlbedoMap", SurfaceTexture("5AT_detail_albedo", true, false, 1024, true));
        mat.SetTexture("_DetailNormalMap", SurfaceTexture("5AT_detail_normal", false, true, 1024, true));
        mat.SetTexture("_DetailMask", SurfaceTexture("5AT_" + group + "_detailmask", false, false, 2048));
        mat.SetTextureScale("_DetailAlbedoMap", new Vector2(tile, tile));
        mat.SetFloat("_DetailNormalMapScale", 1f); mat.SetFloat("_UVSec", 0);
        mat.EnableKeyword("_DETAIL_MULX2");
        Line($"  surface detail on {group}: tiling {tile:F1}");
    }
}
