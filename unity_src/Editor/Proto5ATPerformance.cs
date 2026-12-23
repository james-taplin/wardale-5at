using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Profiling;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static void ReviewPerformance(string dir)
    {
        var report = new StringBuilder("5AT editor assembly geometry audit\nLocomotive + tender + loaded cab. Duplicate unloaded-cab proxy disabled.\nNative fittings injected in game are not included. Counts are geometry/submesh submissions, NOT measured game draw calls or frame time.\n\n");
        var renderers = Object.FindObjectsOfType<MeshRenderer>().Where(r => r.enabled && r.gameObject.activeInHierarchy).ToArray();
        var groups = Object.FindObjectsOfType<LODGroup>();
        var managed = new HashSet<Renderer>(groups.SelectMany(g => g.GetLODs()).SelectMany(l => l.renderers));
        report.AppendLine("LOD,renderers,vertices,triangles,submesh_material_slots,unique_materials,shadow_casting_renderers");
        for (int i = 0; i < 3; i++)
        {
            var selected = new HashSet<Renderer>(groups.SelectMany(g => g.GetLODs()[i].renderers));
            var active = renderers.Where(r => !managed.Contains(r) || selected.Contains(r)).ToArray();
            var meshes = active.Select(r => r.GetComponent<MeshFilter>()).Where(f => f && f.sharedMesh).Select(f => f.sharedMesh).ToArray();
            report.AppendLine(i + "," + active.Length + "," + meshes.Sum(m => m.vertexCount) + "," + meshes.Sum(m => m.triangles.Length / 3) + "," + active.Sum(r => r.sharedMaterials.Length) + "," + active.SelectMany(r => r.sharedMaterials).Where(m => m).Distinct().Count() + "," + active.Count(r => r.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off));
        }
        var colliders = Object.FindObjectsOfType<Collider>().Where(c => c.enabled && c.gameObject.activeInHierarchy).ToArray();
        report.AppendLine("\nColliders by type: " + string.Join(", ", colliders.GroupBy(c => c.GetType().Name).Select(g => g.Key + "=" + g.Count())));
        report.AppendLine("Triggers=" + colliders.Count(c => c.isTrigger));
        var meshColliders = colliders.OfType<MeshCollider>().Where(c => c.sharedMesh).ToArray();
        report.AppendLine("MeshCollider triangles (instances)=" + meshColliders.Sum(c => c.sharedMesh.triangles.Length / 3));
        report.AppendLine("Convex MeshColliders=" + meshColliders.Count(c => c.convex));
        var textures = renderers.SelectMany(r => r.sharedMaterials).Where(m => m).Distinct().SelectMany(m => m.GetTexturePropertyNames().Select(m.GetTexture)).Where(t => t).Distinct().ToArray();
        report.AppendLine("\nReferenced textures (editor memory includes engine overhead; not a standalone VRAM measurement):");
        foreach (var t in textures.OrderBy(t => t.name)) report.AppendLine(t.name + ": " + t.width + "x" + t.height + ", " + (t is Texture2D ? ((Texture2D)t).format.ToString() : t.GetType().Name) + ", " + Profiler.GetRuntimeMemorySizeLong(t) + " bytes");
        report.AppendLine("\nLargest detailed render meshes:");
        foreach (var r in renderers.Where(r => !managed.Contains(r) || groups.Any(g => g.GetLODs()[0].renderers.Contains(r))).OrderByDescending(MeshTriangles).Take(15))
            report.AppendLine(r.name + ": " + MeshTriangles(r) + " triangles; " + r.sharedMaterials.Length + " material slots");
        File.WriteAllText(Path.Combine(dir,"performance.txt"),report.ToString());
    }
}
