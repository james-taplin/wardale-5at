using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using CCL.Types.Proxies.Customization;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckPaintAndRender()
    {
        string dir=OutPath("renders/cp28_paint_uv");Directory.CreateDirectory(dir);
        var report=new StringBuilder();int code=0,checks=0;
        Action<bool,string> check=(ok,msg)=>{checks++;report.AppendLine((ok?"PASS ":"FAIL ")+msg);if(!ok)throw new Exception(msg);};
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
            ResolveEventHandler resolver=(s,e)=>{string path=Path.Combine(managed,new AssemblyName(e.Name).Name+".dll");return File.Exists(path)?Assembly.LoadFrom(path):null;};
            AppDomain.CurrentDomain.AssemblyResolve+=resolver;
            var native=Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            var setType=native.GetType("DV.Customization.Paint.TrainCarPaint+MaterialSet",true);
            var refType=native.GetType("DV.Customization.Paint.TrainCarPaint+RendererMaterialReplacement",true);
            var test=new Material(Shader.Find("Standard")){color=Color.magenta};
            var fittingPaths=new Dictionary<string,string>();
            foreach(var car in new[]{Loco,Tender})
            foreach(string suffix in new[]{"_template","_interior","_interactables"})
            {
                string path="Assets/_CCL_CARS/"+car.Name+"/"+car.Id+suffix+".prefab";
                var asset=AssetDatabase.LoadAssetAtPath<GameObject>(path);if(!asset)continue;
                var root=Object.Instantiate(asset);root.transform.position=car.Origin+(car.Tender?Vector3.back*TenderStandOff:Vector3.zero);
                foreach(var f in root.GetComponentsInChildren<MeshFilter>(true))if(f.sharedMesh&&f.sharedMesh.name.StartsWith("PaintUV_"))
                    fittingPaths[f.sharedMesh.name]=car.Id+"/"+AnimationUtility.CalculateTransformPath(f.transform,root.transform);
                foreach(var paint in root.GetComponents<TrainCarPaintProxy>())
                {
                    check(paint.CurrentTheme=="DVRT_New",root.name+" initial clean blue theme");
                    foreach(var set in paint.Sets)
                    {
                        // Round-trip the custom CCL serialization arrays.
                        var before=set.Replacements.ToArray();set.AfterImport();
                        check(set.Replacements.Length==before.Length,root.name+" serialized paint slot count");
                        var snapshots=root.GetComponentsInChildren<Renderer>(true).ToDictionary(r=>r,r=>r.sharedMaterials);
                        var instance=Activator.CreateInstance(setType);
                        var references=Array.CreateInstance(refType,set.Replacements.Length);
                        for(int i=0;i<references.Length;i++)references.SetValue(Activator.CreateInstance(refType,new object[]{set.Replacements[i].Renderer,set.Replacements[i].MaterialIndex}),i);
                        setType.GetField("renderers").SetValue(instance,references);
                        setType.GetMethod("ApplyMaterial").Invoke(instance,new object[]{test});
                        check(set.Replacements.All(r=>r.Renderer.sharedMaterials[r.MaterialIndex]==test),root.name+" native replacement reaches every "+paint.targetArea+" LOD/material slot");
                        foreach(var entry in snapshots)
                        {
                            for(int i=0;i<entry.Value.Length;i++)
                                if(!set.Replacements.Any(r=>r.Renderer==entry.Key&&r.MaterialIndex==i))
                                    check(entry.Key.sharedMaterials[i]==entry.Value[i],entry.Key.name+" other material slot unchanged");
                            entry.Key.sharedMaterials=entry.Value;
                        }
                    }
                }
                if(suffix=="_template"&&!car.Tender){var dummy=root.transform.Find("[interior LOD]");if(dummy)dummy.gameObject.SetActive(false);}
            }
            // Use full hierarchy paths in the painter's legend: left and right
            // brackets may share a short name while occupying distinct UV cells.
            string layoutPath=OutPath("build_out/test19_paint_uv/fitting_uv_layout.json");
            var fittingLayout=JsonUtility.FromJson<FittingUVManifest>(File.ReadAllText(layoutPath));
            foreach(var face in fittingLayout.faces)face.part=fittingPaths["PaintUV_"+face.group+"_"+Mathf.FloorToInt(face.uv[0].x*16)];
            string layoutJson=JsonUtility.ToJson(fittingLayout,true);File.WriteAllText(layoutPath,layoutJson);File.WriteAllText(OutPath("textures/fitting_uv_stamp.json"),layoutJson);
            foreach(var name in new[]{"cab_shell","cab_door_L","cab_door_R","cab_rear_door","roof_hatch"})
            {
                var renderer=Object.FindObjectsOfType<MeshRenderer>().First(r=>r.name==name);
                var names=renderer.sharedMaterials.Select(m=>m.name.Replace(" (Instance)","")).ToArray();
                check(names.Contains("5AT_engine_surface")&&names.Contains("5AT_cab_surface"),name+" independently painted outside and dry inside");
            }
            foreach(var group in Object.FindObjectsOfType<LODGroup>())group.ForceLOD(0);
            foreach(var ps in Object.FindObjectsOfType<ParticleSystem>())ps.gameObject.SetActive(false);
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.6f,.62f,.66f);
            var light=new GameObject("UV review key").AddComponent<Light>();light.type=LightType.Directional;light.intensity=1.3f;light.transform.rotation=Quaternion.Euler(45,-35,0);
            Action<string> render=(prefix)=>{
                Capture(Path.Combine(dir,prefix+"_exterior.png"),new Vector3(20,10,22),new Vector3(0,1.7f,-3.5f),8);
                Capture(Path.Combine(dir,prefix+"_cab.png"),new Vector3(0,3.1f,-4.65f),new Vector3(0,2.6f,-2.9f),1.25f);
            };
            render("base");
            ExportPaintPreviewObj(dir);
            var checker=new Texture2D(1024,1024,TextureFormat.RGB24,false);
            var pixels=new Color[1024*1024];for(int y=0;y<1024;y++)for(int x=0;x<1024;x++)pixels[y*1024+x]=((x/32+y/32)%2==0)?new Color(.9f,.9f,.9f):new Color(.15f,.3f,.55f);
            checker.SetPixels(pixels);checker.Apply();
            var temporary=new Dictionary<Material,Material>();
            foreach(var renderer in Object.FindObjectsOfType<MeshRenderer>())
            {
                var materials=renderer.sharedMaterials;
                for(int i=0;i<materials.Length;i++)if(new[]{"5AT_engine_surface","5AT_tender_surface","5AT_cab_surface"}.Contains(materials[i].name))
                {
                    Material replacement;if(!temporary.TryGetValue(materials[i],out replacement)){replacement=new Material(materials[i]);replacement.mainTexture=checker;temporary.Add(materials[i],replacement);}materials[i]=replacement;
                }
                renderer.sharedMaterials=materials;
            }
            render("checker");
            report.AppendLine("Checks: "+checks+"; native MaterialSet.ApplyMaterial executed from installed DV DLL; no game acceptance claimed.");
        }
        catch(Exception e){code=1;report.AppendLine(e.ToString());}
        File.WriteAllText(Path.Combine(dir,"paint_checks.txt"),report.ToString());EditorApplication.Exit(code);
    }

    static void ExportPaintPreviewObj(string dir)
    {
        string folder=OutPath("Paint Kit/3D Preview");Directory.CreateDirectory(folder);
        var obj=new StringBuilder("# Static assembled 5AT paint reference. Not an authoring replacement.\nmtllib 5AT_paint_reference.mtl\n");
        var mtl=new StringBuilder();var names=new Dictionary<Material,string>();int offset=1;
        Func<float,string> num=v=>v.ToString("G9",System.Globalization.CultureInfo.InvariantCulture);
        foreach(var r in Object.FindObjectsOfType<MeshRenderer>().Where(r=>r.enabled&&r.gameObject.activeInHierarchy&&r.GetComponent<MeshFilter>()&&!r.name.StartsWith("Visual LOD")))
        {
            var mesh=r.GetComponent<MeshFilter>().sharedMesh;if(!mesh)continue;
            obj.AppendLine("o "+r.name.Replace(' ','_'));var vertices=mesh.vertices;var uv=mesh.uv;var normals=mesh.normals;
            foreach(var v in vertices){var p=r.transform.TransformPoint(v);obj.AppendLine("v "+num(p.x)+" "+num(p.y)+" "+num(-p.z));}
            for(int i=0;i<vertices.Length;i++){var p=i<uv.Length?uv[i]:Vector2.zero;obj.AppendLine("vt "+num(p.x)+" "+num(p.y));}
            for(int i=0;i<vertices.Length;i++){var n=i<normals.Length?r.transform.localToWorldMatrix.inverse.transpose.MultiplyVector(normals[i]).normalized:Vector3.up;obj.AppendLine("vn "+num(n.x)+" "+num(n.y)+" "+num(-n.z));}
            for(int sub=0;sub<mesh.subMeshCount;sub++)
            {
                var material=r.sharedMaterials[Math.Min(sub,r.sharedMaterials.Length-1)];string name;
                if(!names.TryGetValue(material,out name))
                {
                    name="m"+names.Count+"_"+material.name.Replace(' ','_');names.Add(material,name);var colour=material.HasProperty("_Color")?material.color:Color.white;
                    mtl.AppendLine("newmtl "+name+"\nKd "+num(colour.r)+" "+num(colour.g)+" "+num(colour.b)+"\nd "+num(colour.a));
                    string path=AssetDatabase.GetAssetPath(material.mainTexture);
                    if(!string.IsNullOrEmpty(path)&&File.Exists(path)&&Path.GetExtension(path).ToLower()==".png")
                    {string filename=Path.GetFileName(path);File.Copy(path,Path.Combine(folder,filename),true);mtl.AppendLine("map_Kd "+filename);}
                }
                obj.AppendLine("usemtl "+name);var triangles=mesh.GetTriangles(sub);
                for(int i=0;i<triangles.Length;i+=3)
                {var ids=new[]{triangles[i]+offset,triangles[i+2]+offset,triangles[i+1]+offset};obj.AppendLine("f "+string.Join(" ",ids.Select(id=>id+"/"+id+"/"+id)));}
            }
            offset+=vertices.Length;
        }
        File.WriteAllText(Path.Combine(folder,"5AT_paint_reference.obj"),obj.ToString());
        File.WriteAllText(Path.Combine(folder,"5AT_paint_reference.mtl"),mtl.ToString());
    }
}
