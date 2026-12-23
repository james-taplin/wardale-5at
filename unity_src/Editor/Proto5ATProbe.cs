// PROTO 5AT probe: run CCL's Car Wizard for the loco (S282 base) and the tender (S282 tender base) into a scratch folder
// and dump what it creates, so the real build can target the actual template structure.
//   Unity -projectPath "<PROTO 5AT>" -executeMethod Proto5ATBuild.Probe
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static partial class Proto5ATBuild
{
    public static void Probe()
    {
        int code = 0;
        Report.Clear();
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            foreach (var (kind, id, name, baseType) in new[] { (2, "probe_loco", "PROBE LOCO", 7), (3, "probe_tender", "PROBE TENDER", 8) })
            {
                Section($"wizard {name} kind {kind} base {baseType}");
                foreach (var old in new[] { "Assets/_CCL_CARS/" + name, "Assets/_CCL_CARS/" + id })
                    if (AssetDatabase.IsValidFolder(old)) AssetDatabase.DeleteAsset(old);
                var wiz = T("CCL.Creator.Wizards.CarWizard");
                var cs = Activator.CreateInstance(T("CCL.Creator.Wizards.CarWizard+CarSettings"));
                SetField(cs, "Kind", kind);
                SetField(cs, "ID", id);
                SetField(cs, "Name", name);
                SetField(cs, "BaseCarType", baseType);
                SetField(cs, "Role", 0);
                object ps = null;
                if (kind == 2) { ps = Activator.CreateInstance(T("CCL.Creator.Wizards.CarWizard+PackSettings")); SetField(ps, "Author", "probe"); }
                wiz.GetMethod("CreateNewCar", BF).Invoke(null, new[] { cs, ps });
                AssetDatabase.Refresh();
                var typeGuid = AssetDatabase.FindAssets("t:CustomCarType", new[] { "Assets/_CCL_CARS" })
                    .Select(AssetDatabase.GUIDToAssetPath).First(p => p.Contains(name) || p.Contains(id));
                carFolder = Path.GetDirectoryName(typeGuid).Replace('\\', '/');
                Line("car folder " + carFolder);
                foreach (var g in AssetDatabase.FindAssets("", new[] { carFolder }))
                {
                    var p = AssetDatabase.GUIDToAssetPath(g);
                    var a = AssetDatabase.LoadMainAssetAtPath(p);
                    Line($"  asset {p} ({(a ? a.GetType().Name : "?")})");
                }
                foreach (var so in new[] { "CustomCarType", "CustomCarVariant" })
                {
                    var a = FindAsset(so);
                    var it = new SerializedObject(a).GetIterator();
                    var vals = new System.Collections.Generic.List<string>();
                    if (it.NextVisible(true)) do { vals.Add(it.name + "=" + Val(it)); } while (it.NextVisible(false));
                    Line($"  {so}: {string.Join("; ", vals)}");
                }
                foreach (var g in AssetDatabase.FindAssets("t:Prefab", new[] { carFolder }))
                {
                    var p = AssetDatabase.GUIDToAssetPath(g);
                    var root = PrefabUtility.LoadPrefabContents(p);
                    Dump(root, p, 6, true);
                    PrefabUtility.UnloadPrefabContents(root);
                }
            }
        }
        catch (Exception e) { code = 1; Line("EXCEPTION " + e); }
        File.WriteAllText(OutPath("unity_probe.txt"), Report.ToString());
        EditorApplication.Exit(code);
    }
}
