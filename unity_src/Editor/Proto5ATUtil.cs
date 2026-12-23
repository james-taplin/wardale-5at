// PROTO 5AT build helpers: reflection access to CCL types (adapted from the LLW CclLocoBuild core).
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const BindingFlags BF = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
    static readonly StringBuilder Report = new StringBuilder();
    static int warnings;
    static string carFolder;

    static Type T(string name)
    {
        foreach (var asm in AppDomain.CurrentDomain.GetAssemblies())
        {
            var t = asm.GetType(name);
            if (t != null) return t;
        }
        throw new Exception("type not found: " + name);
    }

    static Component Add(GameObject go, string typeName) => go.AddComponent(T(typeName));

    static void SetField(object o, string field, object value)
    {
        var f = o.GetType().GetField(field, BF);
        f.SetValue(o, f.FieldType.IsEnum ? Enum.ToObject(f.FieldType, value) : value);
    }

    static void Set(Object o, string prop, object value)
    {
        var so = new SerializedObject(o);
        var p = so.FindProperty(prop);
        if (p == null) { Warn($"no property '{prop}' on {o.GetType().Name}"); return; }
        if (value is IList list && !(value is string))
        {
            if (!p.isArray) { Warn($"'{prop}' is not an array"); return; }
            p.arraySize = list.Count;
            for (int i = 0; i < list.Count; i++) Assign(p.GetArrayElementAtIndex(i), list[i], prop);
        }
        else Assign(p, value, prop);
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    static void SetArraySize(Object o, string prop, int n)
    {
        var so = new SerializedObject(o);
        var p = so.FindProperty(prop);
        if (p == null) { Warn($"no array '{prop}' on {o.GetType().Name}"); return; }
        p.arraySize = n;
        so.ApplyModifiedPropertiesWithoutUndo();
    }

    static void Assign(SerializedProperty p, object v, string prop)
    {
        switch (v)
        {
            case null: p.objectReferenceValue = null; break;
            case Object obj: p.objectReferenceValue = obj; break;
            case bool b: p.boolValue = b; break;
            // Callers supply actual enum values (Custom=10000, S282 audio=3000+), not dropdown indices.
            case int i: if (p.propertyType == SerializedPropertyType.Float) p.floatValue = i; else p.intValue = i; break;
            case float f: p.floatValue = f; break;
            case string s: p.stringValue = s; break;
            case Vector3 vec: p.vector3Value = vec; break;
            case Vector2 v2: p.vector2Value = v2; break;
            case Color c: p.colorValue = c; break;
            case AnimationCurve ac: p.animationCurveValue = ac; break;
            default: Warn($"unsupported value {v.GetType().Name} for '{prop}'"); break;
        }
    }

    static TV Get<TV>(Object o, string prop)
    {
        var p = new SerializedObject(o).FindProperty(prop);
        if (p == null) { Warn($"no property '{prop}' on {o.GetType().Name}"); return default(TV); }
        object v;
        switch (p.propertyType)
        {
            case SerializedPropertyType.Float: v = p.floatValue; break;
            case SerializedPropertyType.Boolean: v = p.boolValue; break;
            case SerializedPropertyType.String: v = p.stringValue; break;
            case SerializedPropertyType.Vector3: return (TV)(object)p.vector3Value;
            default: v = p.intValue; break;
        }
        return (TV)Convert.ChangeType(v, typeof(TV));
    }

    static Transform Child(Transform parent, string name, Vector3 localPos)
    {
        var t = new GameObject(name).transform;
        t.SetParent(parent, false);
        t.localPosition = localPos;
        return t;
    }

    static Object FindAsset(string typeName)
    {
        // Additional paint variants must not make primary authoring/check selection ambiguous.
        if (typeName == "CustomCarVariant" && carFolder != null)
            foreach (var car in new[] { Loco, Tender })
            {
                var primary = AssetDatabase.LoadMainAssetAtPath(carFolder + "/" + car.Id + "_livery.asset");
                if (primary != null) return primary;
            }
        foreach (var guid in AssetDatabase.FindAssets("t:" + typeName, new[] { carFolder ?? "Assets/_CCL_CARS" }))
        {
            string p = AssetDatabase.GUIDToAssetPath(guid);
            if (carFolder != null && Path.GetDirectoryName(p).Replace('\\', '/') != carFolder) continue;
            var a = AssetDatabase.LoadMainAssetAtPath(p);
            if (a != null && a.GetType().Name == typeName) return a;
        }
        throw new Exception("asset not found: " + typeName);
    }

    static void Folder(string path)
    {
        if (AssetDatabase.IsValidFolder(path)) return;
        var parent = Path.GetDirectoryName(path).Replace('\\', '/');
        Folder(parent);
        AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
    }

    static void Kill(Transform t) { if (t) Object.DestroyImmediate(t.gameObject, true); }

    // full dump: every node, its components and (optionally) their serialized fields
    static void Dump(GameObject go, string label, int depth, bool fields)
    {
        Line($"--- {label}");
        void Walk(Transform t, int d)
        {
            var pad = new string(' ', d * 2);
            var comps = t.GetComponents<Component>().Where(c => c != null && !(c is Transform)).ToList();
            Line($"{pad}{t.name}{(t.gameObject.activeSelf ? "" : " [inactive]")}  p{V(t.localPosition)} r{V(t.localEulerAngles)}  [{string.Join(", ", comps.Select(c => c.GetType().Name))}]");
            if (fields)
                foreach (var c in comps.Where(c => c.GetType().Namespace != null && c.GetType().Namespace.StartsWith("CCL")))
                {
                    var it = new SerializedObject(c).GetIterator();
                    var vals = new List<string>();
                    if (it.NextVisible(true))
                        do
                        {
                            if (it.name == "m_Script") continue;
                            vals.Add(it.name + "=" + Val(it));
                        } while (it.NextVisible(false));
                    Line($"{pad}    {c.GetType().Name}: {string.Join("; ", vals)}");
                }
            if (d < depth) foreach (Transform c in t) Walk(c, d + 1);
        }
        Walk(go.transform, 0);
    }

    static string Val(SerializedProperty p)
    {
        switch (p.propertyType)
        {
            case SerializedPropertyType.Float: return p.floatValue.ToString("G4");
            case SerializedPropertyType.Integer: return p.intValue.ToString();
            case SerializedPropertyType.Boolean: return p.boolValue.ToString();
            case SerializedPropertyType.String: return "'" + p.stringValue + "'";
            case SerializedPropertyType.Enum: return p.enumValueIndex >= 0 && p.enumValueIndex < p.enumDisplayNames.Length ? p.enumDisplayNames[p.enumValueIndex] : p.intValue.ToString();
            case SerializedPropertyType.ObjectReference: return p.objectReferenceValue ? p.objectReferenceValue.name + "(" + p.objectReferenceValue.GetType().Name + ")" : "null";
            case SerializedPropertyType.Vector3: return V(p.vector3Value);
            case SerializedPropertyType.Generic: return p.isArray ? $"[{p.arraySize}]" : "{..}";
            default: return p.propertyType.ToString();
        }
    }

    static string V(Vector3 v) => $"({v.x:F3}, {v.y:F3}, {v.z:F3})";
    static void Section(string s) => Line($"\n==== {s}");
    static void Line(string s) { Report.AppendLine(s); Debug.Log("[Proto5AT] " + s); }
    static void Warn(string s) { warnings++; Line("WARN " + s); }
    static string OutPath(string file) => Path.GetFullPath(Path.Combine(Application.dataPath, "../../" + file));
}
