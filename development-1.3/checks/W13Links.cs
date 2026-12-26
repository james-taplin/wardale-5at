using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEngine;

/// <summary>Faults that no drive shows: names that lead nowhere, lost scripts, meshes, materials and sounds, and what the package holds.</summary>
public static partial class W13Rehearsal
{
    static string Way(Transform t) => t.parent ? Way(t.parent) + "/" + t.name : t.name;
    static void Links()
    {
        errors.Clear();
        foreach (var v in vehicles)
        {
            string who = v == Loco ? "engine" : "tender"; Begin(); object f = flow; if (v != Loco) f = Flow((Component)Get(v.Body.GetComponentInChildren(T(game, "DV.Simulation.Cars.SimController"), true), "connectionsDefinition"));
            var known = new HashSet<string>(((IEnumerable)Get(f, "AllPorts")).Cast<object>().Select(p => (string)Get(p, "id")).Concat(((IEnumerable)Get(f, "AllFuses")).Cast<object>().Select(p => (string)Get(p, "id")))); var parts = new HashSet<string>(known.Select(k => k.Split('.')[0]));
            var lost = new List<string>(); int looked = 0; var blank = new List<string>(); var empty = new List<string>();
            foreach (var g in v.Made.Where(g => g).Distinct())
            {
                foreach (var t in g.GetComponentsInChildren<Transform>(true)) if (t.GetComponents<Component>().Any(c => !c)) blank.Add("lost script on " + Way(t));
                bool Lent(Component c) => c.transform.parent && c.transform.parent.name == "CabHighlightGlow";   // CCL takes this one from the game; here it is an empty stand-in
                foreach (var m in g.GetComponentsInChildren<MeshFilter>(true)) if (!Lent(m) && !m.sharedMesh && m.GetComponent<MeshRenderer>()) empty.Add("no mesh: " + Way(m.transform));
                foreach (var r in g.GetComponentsInChildren<Renderer>(true)) if (!Lent(r) && !(r is ParticleSystemRenderer) && r.enabled && (r.sharedMaterials.Length == 0 || r.sharedMaterials.Any(m => !m || !m.shader || m.shader.name.Contains("InternalError")))) empty.Add("no material: " + Way(r.transform));
                foreach (var c in g.GetComponentsInChildren<MeshCollider>(true)) if (!c.sharedMesh) empty.Add("no collider mesh: " + Way(c.transform));
                foreach (var l in g.GetComponentsInChildren<LODGroup>(true)) if (l.GetLODs().Any(x => x.renderers.Any(r => !r))) empty.Add("hole in detail levels: " + Way(l.transform));
                foreach (var c in g.GetComponentsInChildren<MonoBehaviour>(true)) { if (!c) continue; for (var t = c.GetType(); t != null && t != typeof(MonoBehaviour); t = t.BaseType) foreach (var x in t.GetFields(All | System.Reflection.BindingFlags.DeclaredOnly)) { if (x.IsStatic || !Regex.IsMatch(x.Name, "(port|fuse)", RegexOptions.IgnoreCase)) continue; var value = x.GetValue(c); foreach (string s in value is string one ? new[] { one } : value as string[] ?? new string[0]) { if (string.IsNullOrEmpty(s) || !s.Contains(".")) continue; looked++; if (!known.Contains(s)) lost.Add(c.GetType().Name + "." + x.Name + " = " + s + " on " + Way(c.transform)); } } }
            }
            Test(lost.Count == 0, "every port and breaker named on the " + who + " exists", looked + " names" + (lost.Count > 0 ? ": " + string.Join("; ", lost.Distinct().Take(14).ToArray()) : "")); Test(blank.Count == 0, "no lost scripts on the " + who, string.Join("; ", blank.Take(8).ToArray())); Test(empty.Count == 0, "no lost meshes, materials or detail levels on the " + who, empty.Count + (empty.Count > 0 ? ": " + string.Join("; ", empty.Take(14).ToArray()) : ""));
        }
        // the game's number boards: low on the cab side, and over the tender's rear bogie, flat against the side and facing out
        foreach (var (v, y, z) in new[] { (Loco, 1.58f, -3f), (vehicles.First(x => x != Loco), 1.42f, -2.85f) }) { var at = new[] { "[car plate anchor1]", "[car plate anchor2]" }.Select(n => v.Body.transform.Find(n)).ToArray(); Test(at.All(q => q) && at.All(q => { var p = v.Body.transform.InverseTransformPoint(q.position); return Mathf.Abs(p.y - y) < .02f && Mathf.Abs(p.z - z) < .02f && Mathf.Abs(p.x) > 1.303f && Mathf.Abs(p.x) < 1.33f; }) && at[0].position.x * at[1].position.x < 0, "both number boards of the " + (v == Loco ? "engine" : "tender") + " hang where they belong", string.Join(" ", at.Select(q => q ? v.Body.transform.InverseTransformPoint(q.position).ToString("F2") : "none").ToArray())); }
        // the package
        string info = System.IO.File.ReadAllText(System.IO.Path.Combine(Mod, "Info.json")), text = System.IO.File.ReadAllText(System.IO.Path.Combine(Mod, "README.txt")); string needs = Regex.Match(info, "\"Requirements\"\\s*:\\s*\\[(.*?)\\]", RegexOptions.Singleline).Groups[1].Value;
        Test(!needs.Contains("SkinManager"), "the package does not require Skin Manager", Regex.Replace(needs, "\\s+", " ").Trim()); var paints = pack.PaintSubstitutions.Select(p => p.Paint).OrderBy(x => x).ToArray(); Test(string.Join(",", paints) == "DVRT,DVRT_New,Null,Relic,Relic_Rusty", "the vehicle file holds exactly the game's five paints", string.Join(", ", paints));
        var copies = Embedded.Select(System.IO.Path.GetFileName).OrderBy(x => x, StringComparer.Ordinal).ToArray(); Test(copies.All(c => Regex.IsMatch(c, "^(DVRT|DVRT_New|Null|Relic|Relic_Rusty)_(engine|tender)$")), "the picture folder holds nothing but the same five", string.Join(", ", copies));
        var odd = System.IO.Directory.GetFiles(Mod, "*", System.IO.SearchOption.AllDirectories).Select(x => x.Substring(Mod.Length + 1).Replace('\\', '/')).Where(x => !Regex.IsMatch(x, "^(ccl_bundle|Info\\.json|Wardale5ATPaints\\.dll|(README|CHANGELOG|AUDIO_CREDITS|PERMISSIONS|SHADER_NOTICES)\\.txt|UNLICENSE|License/(icon\\.png|license\\.json)|Startup Visual Guide/([a-i]\\.png|README\\.txt)|BuiltinPaints/(DVRT|DVRT_New|Null|Relic|Relic_Rusty)_(engine|tender)/(skin\\.json|5AT_(engine|tender)_(albedo|metallic|normal)\\.png))$")).ToArray(); Test(odd.Length == 0, "nothing else is in the package", string.Join(", ", odd));
        Test(!Regex.IsMatch(text, "4K pack|Artwork Concept", RegexOptions.IgnoreCase), "the readme does not offer skins that are being held back"); Errors("nothing complains while looking through the links");
    }
}
