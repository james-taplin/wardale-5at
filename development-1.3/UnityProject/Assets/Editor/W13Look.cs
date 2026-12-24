// Pictures and an inventory of the saved prefabs. Reads only; never changes or saves an asset.
using System;using System.Collections.Generic;using System.Globalization;using System.IO;using System.Linq;using System.Text;
using UnityEditor;using UnityEditor.SceneManagement;using UnityEngine;using UnityEngine.Rendering;using Object=UnityEngine.Object;

public static class W13Look
{
    static string Env(string n,string d=null){var v=Environment.GetEnvironmentVariable(n);return string.IsNullOrEmpty(v)?d:v;}
    static float F(string s)=>float.Parse(s,CultureInfo.InvariantCulture);
    static Vector3 V(string s){var p=s.Split(',');return new Vector3(F(p[0]),F(p[1]),F(p[2]));}
    static CCL.Types.CustomCarPack built;
    /// The project's pack or, with W13_MOD, the one inside a built mod folder: shows what a build really contains.
    public static CCL.Types.CustomCarPack Pack{get{var mod=Env("W13_MOD");if(mod==null)return AssetDatabase.LoadAssetAtPath<CCL.Types.CustomCarPack>(WardaleSourceTools.PackPath);if(!built)built=AssetBundle.LoadFromFile(Path.Combine(mod,"ccl_bundle")).LoadAllAssets<CCL.Types.CustomCarPack>().Single();return built;}}
    static string PathOf(Transform t){string s=t.name;while(t.parent){t=t.parent;s=t.name+"/"+s;}return s;}

    /// Every object of every prefab: path, active, mesh, triangles, materials, distance level, other parts.
    public static void Inventory()
    {
        int code=0;try{
            string dir=Env("W13_OUT");Directory.CreateDirectory(dir);var pack=Pack;
            foreach(var c in pack.Cars)foreach(var v in c.liveries){
                foreach(var p in v.AllPrefabs.Concat(new[]{c.SimAudioPrefab,v.CatalogPage?v.CatalogPage.DiagramLayout:null}).Where(x=>x).Distinct()){
                    var s=new StringBuilder();var lods=new Dictionary<Renderer,string>();
                    foreach(var g in p.GetComponentsInChildren<LODGroup>(true)){var ls=g.GetLODs();for(int i=0;i<ls.Length;i++)foreach(var r in ls[i].renderers)if(r)lods[r]=(lods.ContainsKey(r)?lods[r]+"+":"")+i;}
                    foreach(var t in p.GetComponentsInChildren<Transform>(true)){
                        var mf=t.GetComponent<MeshFilter>();var r=t.GetComponent<Renderer>();var o=t.GetComponents<Component>().Where(x=>!x||!(x is Transform||x is MeshFilter||x is Renderer)).Select(x=>x?x.GetType().Name:"MISSING");
                        string l="";if(r&&lods.ContainsKey(r))l=lods[r];var m=mf?mf.sharedMesh:null;var b=r?r.bounds:new Bounds();
                        s.Append(PathOf(t)).Append('\t').Append(t.gameObject.activeSelf?1:0).Append('\t').Append(t.gameObject.layer).Append('\t').Append(m?m.name:"").Append('\t').Append(m?(m.triangles.Length/3).ToString():"").Append('\t').Append(l).Append('\t')
                         .Append(r?string.Join("|",r.sharedMaterials.Select(x=>x?x.name:"none").ToArray()):"").Append('\t').Append(r&&!r.enabled?"off":"").Append('\t').Append(r?string.Format(CultureInfo.InvariantCulture,"{0:F2},{1:F2},{2:F2}/{3:F2},{4:F2},{5:F2}",b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z):"").Append('\t').Append(string.Join("|",o.ToArray())).Append('\t').Append(string.Format(CultureInfo.InvariantCulture,"{0:F3},{1:F3},{2:F3}",t.position.x,t.position.y,t.position.z)).Append('\n');
                    }
                    File.WriteAllText(Path.Combine(dir,p.name+".tsv"),s.ToString());
                }
            }
            var ms=new StringBuilder();foreach(var g in AssetDatabase.FindAssets("t:Material",new[]{"Assets/Wardale5AT/Content"})){var p=AssetDatabase.GUIDToAssetPath(g);var m=AssetDatabase.LoadAssetAtPath<Material>(p);ms.Append(m.name).Append('\t').Append(p).Append('\t').Append(m.shader.name).Append('\t').Append(string.Join(",",m.shaderKeywords)).Append('\t');
                foreach(var n in new[]{"_Color","_EmissionColor"})if(m.HasProperty(n))ms.Append(n+"="+ColorUtility.ToHtmlStringRGBA(m.GetColor(n))+" ");foreach(var n in new[]{"_Metallic","_Glossiness","_GlossMapScale","_BumpScale","_OcclusionStrength","_GeometryAOStrength","_Mode","_DetailNormalMapScale"})if(m.HasProperty(n))ms.Append(n+"="+m.GetFloat(n).ToString("0.###",CultureInfo.InvariantCulture)+" ");
                foreach(var n in m.GetTexturePropertyNames()){var t=m.GetTexture(n);if(t)ms.Append(n+"="+t.name+"("+t.width+") ");}ms.Append('\n');}
            File.WriteAllText(Path.Combine(dir,"materials.tsv"),ms.ToString());Debug.Log("W13LOOK inventory done");
        }catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);
    }

    static GameObject stage;
    /// Puts loco, cab, controls and tender together as they stand in the game. Which: "loco", "tender", "cab" (any mix).
    public static GameObject Assemble(CCL.Types.CustomCarPack pack,string which="loco cab tender",bool exploded=false)
    {
        var root=new GameObject("assembled");foreach(var c in pack.Cars)foreach(var v in c.liveries){
            bool tender=c.id.EndsWith("tender");if(!which.Contains(tender?"tender":"loco"))continue;
            foreach(var p in new[]{v.prefab,which.Contains("cab")?(exploded?v.explodedInteriorPrefab:v.interiorPrefab):null,exploded?v.explodedExternalInteractablesPrefab:v.externalInteractablesPrefab}.Where(x=>x)){
                var g=(GameObject)Object.Instantiate(p,root.transform);g.name=p.name;g.SetActive(true);g.transform.localPosition=tender?new Vector3(0,0,-9.8f):Vector3.zero;
                foreach(var l in g.GetComponentsInChildren<LODGroup>(true))l.ForceLOD(0);
            }
        }return root;
    }
    public static void Light(float exposure=1)
    {
        RenderSettings.ambientMode=AmbientMode.Trilight;RenderSettings.ambientSkyColor=new Color(.62f,.70f,.80f)*exposure;RenderSettings.ambientEquatorColor=new Color(.50f,.52f,.52f)*exposure;RenderSettings.ambientGroundColor=new Color(.24f,.22f,.20f)*exposure;
        var sky=new Material(Shader.Find("Skybox/Procedural"));sky.SetFloat("_AtmosphereThickness",.9f);sky.SetFloat("_Exposure",1.1f);RenderSettings.skybox=sky;RenderSettings.defaultReflectionMode=DefaultReflectionMode.Skybox;
        var s=new GameObject("sun").AddComponent<Light>();s.type=LightType.Directional;s.intensity=1.25f*exposure;s.color=new Color(1,.96f,.88f);s.transform.rotation=Quaternion.Euler(42,V("0,"+Env("W13_SUN","215")+",0").y,0);s.shadows=LightShadows.Soft;s.shadowStrength=.85f;s.shadowBias=.02f;s.shadowNormalBias=.1f;RenderSettings.sun=s;
        QualitySettings.shadowDistance=60;QualitySettings.shadowResolution=ShadowResolution.VeryHigh;QualitySettings.shadowCascades=4;QualitySettings.antiAliasing=8;QualitySettings.pixelLightCount=6;QualitySettings.anisotropicFiltering=AnisotropicFiltering.ForceEnable;
        if(Env("W13_GROUND","1")=="1"){var gr=GameObject.CreatePrimitive(PrimitiveType.Plane);gr.name="ground";gr.transform.localScale=new Vector3(20,1,20);gr.transform.position=new Vector3(0,-.18f,0);var m=new Material(Shader.Find("Standard"));m.color=new Color(.33f,.31f,.28f);m.SetFloat("_Glossiness",.05f);gr.GetComponent<Renderer>().sharedMaterial=m;
            foreach(float x in new[]{-.7525f,.7525f}){var rail=GameObject.CreatePrimitive(PrimitiveType.Cube);rail.transform.localScale=new Vector3(.07f,.16f,80);rail.transform.position=new Vector3(x,-.08f,0);var rm=new Material(Shader.Find("Standard"));rm.color=new Color(.30f,.25f,.21f);rail.GetComponent<Renderer>().sharedMaterial=rm;}}
        DynamicGI.UpdateEnvironment();
        var probe=new GameObject("probe").AddComponent<ReflectionProbe>();probe.mode=ReflectionProbeMode.Realtime;probe.refreshMode=ReflectionProbeRefreshMode.ViaScripting;probe.timeSlicingMode=ReflectionProbeTimeSlicingMode.NoTimeSlicing;probe.size=Vector3.one*400;probe.transform.position=new Vector3(0,8,0);probe.resolution=256;probe.cullingMask=0;probe.RenderProbe();
    }
    /// W13_VIEWS: name|camera|target|field of view (negative: a flat view, half its height in metres)|width|height[|near]; separated by ';'
    public static void Shoot(string dir,string views)
    {
        Directory.CreateDirectory(dir);var cam=new GameObject("cam").AddComponent<Camera>();cam.allowHDR=true;cam.allowMSAA=true;cam.farClipPlane=500;cam.clearFlags=CameraClearFlags.Skybox;cam.renderingPath=RenderingPath.Forward;
        foreach(var view in views.Split(new[]{';'},StringSplitOptions.RemoveEmptyEntries)){
            var a=view.Split('|');int w=int.Parse(a[4]),h=int.Parse(a[5]);cam.transform.position=V(a[1]);cam.transform.LookAt(V(a[2]));cam.orthographic=F(a[3])<0;if(cam.orthographic)cam.orthographicSize=-F(a[3]);else cam.fieldOfView=F(a[3]);cam.nearClipPlane=a.Length>6?F(a[6]):.05f;
            var rt=new RenderTexture(w,h,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=8};cam.targetTexture=rt;cam.Render();cam.Render();RenderTexture.active=rt;var t=new Texture2D(w,h,TextureFormat.RGB24,false);t.ReadPixels(new Rect(0,0,w,h),0,0);t.Apply();File.WriteAllBytes(Path.Combine(dir,a[0]+".png"),t.EncodeToPNG());cam.targetTexture=null;RenderTexture.active=null;Object.DestroyImmediate(rt);Object.DestroyImmediate(t);
        }Object.DestroyImmediate(cam.gameObject);
    }
    public static void Render()
    {
        int code=0;try{string parts=Env("W13_PARTS");if(parts!=null)W13Parts.Import(parts);string sheets=Env("W13_PAINTS");if(sheets!=null){W13Paint.Report();W13Paint.Apply(sheets);}EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);Light(F(Env("W13_EXPOSURE","1")));if(Env("W13_NATIVE")!=null)W13Native.Place(Env("W13_NATIVE"));
            foreach(string paint in Env("W13_PAINT","").Split(',')){
                if(stage)Object.DestroyImmediate(stage);stage=Assemble(Pack,Env("W13_WHAT","loco cab tender"),Env("W13_EXPLODED")=="1");if(paint.StartsWith("skin:"))Skin(stage,paint.Substring(5));else if(paint!="")Wear(stage,Pack,paint);
                foreach(var hide in (Env("W13_HIDE","")).Split(new[]{';'},StringSplitOptions.RemoveEmptyEntries))foreach(var t in stage.GetComponentsInChildren<Transform>(true))if(System.Text.RegularExpressions.Regex.IsMatch(PathOf(t),hide))t.gameObject.SetActive(false);
                Shoot(Env("W13_PAINT","").Contains(",")?Path.Combine(Env("W13_OUT"),Path.GetFileName(paint.Replace("skin:",""))):Env("W13_OUT"),Env("W13_VIEWS"));}
            Debug.Log("W13LOOK rendered");
        }catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);
    }
    /// A Skin Manager skin on its DVRT base: <folder>_engine and <folder>_tender hold sheets named like the ones they replace.
    static void Skin(GameObject root,string folder)
    {
        Wear(root,Pack,"DVRT");var done=new Dictionary<Material,Material>();foreach(var r in root.GetComponentsInChildren<Renderer>(true)){var m=r.sharedMaterials;for(int i=0;i<m.Length;i++){if(!m[i]||!m[i].name.EndsWith("_surface"))continue;Material to;if(!done.TryGetValue(m[i],out to)){to=new Material(m[i]);foreach(var slot in new[]{"_MainTex","_MetallicGlossMap","_BumpMap"}){var t=m[i].GetTexture(slot);if(!t)continue;foreach(var half in new[]{"_engine/","_tender/"}){var f=folder+half+t.name+".png";if(File.Exists(f)){var n=new Texture2D(2,2,TextureFormat.RGBA32,true,slot!="_MainTex");n.LoadImage(File.ReadAllBytes(f));to.SetTexture(slot,n);Debug.Log("W13LOOK skin "+Path.GetFileName(folder)+" "+t.name);}}}done[m[i]]=to;}m[i]=to;}r.sharedMaterials=m;}
    }
    /// The same swap the game makes: only what stands on a paint list changes.
    public static int Wear(GameObject root,CCL.Types.CustomCarPack pack,string paint)
    {
        var list=pack.PaintSubstitutions.Single(p=>p.Paint.ToString()==paint);var map=new Dictionary<Material,Material>();foreach(var s in list.Substitutions)map[s.Original]=s.Substitute;int n=0;
        foreach(var p in root.GetComponentsInChildren<CCL.Types.Proxies.Customization.TrainCarPaintProxy>(true))foreach(var s in p.Sets){s.AfterImport();Material to;if(!map.TryGetValue(s.OriginalMaterial,out to))continue;foreach(var q in s.Replacements)if(q.Renderer){var m=q.Renderer.sharedMaterials;m[q.MaterialIndex]=to;q.Renderer.sharedMaterials=m;n++;}}return n;
    }
}
