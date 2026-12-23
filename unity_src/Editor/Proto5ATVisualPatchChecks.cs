using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    public static void CheckVisualPatch()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");Directory.CreateDirectory(dir);
        var report=new List<string>();int code=0,count=0;
        Action<bool,string> check=(ok,label)=>{report.Add((ok?"PASS ":"FAIL ")+label);count++;if(!ok)throw new Exception(label);};
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            var bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE"));
            var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();
            foreach(var type in pack.Cars)
            foreach(var v in type.liveries)
            {
                string name=(type.id=="PROTO5AT"?"Wardale 5AT":"Wardale 5AT Tender")+(v.id.EndsWith("_DVRT")?" (DVRT)":"");
                check(v.NameTranslations.Items.Any(i=>i.Value==name),v.id+" radio vehicle identity: "+name);
            }
            foreach(var variant in pack.Cars.Single(t=>t.id=="PROTO5AT").liveries)
            {
                var root=Object.Instantiate(variant.interiorPrefab);var labels=root.GetComponentsInChildren<TextMesh>(true);
                check(labels.Length==3,variant.id+" three ancillary labels");
                foreach(var label in labels)
                {
                    var r=label.GetComponent<Renderer>();
                    check(r.sharedMaterial.shader.name=="5AT/Depth Tested Label",variant.id+" "+label.text+" depth material exported");
                    check(r.shadowCastingMode==ShadowCastingMode.Off && !r.receiveShadows,variant.id+" "+label.text+" text has no shadow artifacts");
                    label.font.RequestCharactersInTexture(label.text,label.fontSize,FontStyle.Normal);
                }
                foreach(var r in root.GetComponentsInChildren<Renderer>(true))r.enabled=r.GetComponent<TextMesh>()!=null;
                Vector3 target=labels.Select(t=>t.transform.position).Aggregate(Vector3.zero,(a,b)=>a+b)/3;
                int front=LabelCapture(Path.Combine(dir,variant.id+"-labels-front.png"),target+Vector3.back*.75f,target);
                check(front>400,variant.id+" labels readable from crew side ("+front+" pixels)");
                int back=LabelCapture(Path.Combine(dir,variant.id+"-labels-back.png"),target+Vector3.forward*.75f,target);
                check(back==0,variant.id+" no backwards labels from the far side");
                var shield=GameObject.CreatePrimitive(PrimitiveType.Cube);shield.transform.position=target+Vector3.back*.35f;
                shield.transform.localScale=new Vector3(1,1,.03f);var shieldMat=new Material(Shader.Find("Unlit/Color"));shieldMat.color=Color.black;
                shield.GetComponent<Renderer>().sharedMaterial=shieldMat;
                int occluded=LabelCapture(Path.Combine(dir,variant.id+"-labels-occluded.png"),target+Vector3.back*.75f,target);
                check(occluded==0,variant.id+" opaque body blocks text completely");
                Object.DestroyImmediate(shield);Object.DestroyImmediate(shieldMat);
                // Exercise a shared font atlas rebuild as other game text requests glyphs.
                labels[0].font.RequestCharactersInTexture(new string(Enumerable.Range(32,1500).Select(i=>(char)i).ToArray()),64,FontStyle.Normal);
                int rebuilt=LabelCapture(Path.Combine(dir,variant.id+"-labels-atlas-rebuilt.png"),target+Vector3.back*.75f,target);
                check(rebuilt>400,variant.id+" labels remain readable after shared font requests");
                Object.DestroyImmediate(root);
            }
            var primary=pack.Cars.Single(t=>t.id=="PROTO5AT").liveries.Single(v=>v.id=="PROTO5AT");
            var loco=Object.Instantiate(primary.prefab);
            foreach(var ps in loco.GetComponentsInChildren<ParticleSystem>(true))ps.gameObject.SetActive(false);
            foreach(var l in loco.GetComponentsInChildren<Light>(true))l.enabled=false;
            var key=new GameObject("Nose key").AddComponent<Light>();key.type=LightType.Directional;key.intensity=1.15f;key.transform.rotation=Quaternion.Euler(25,145,0);
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.4f,.4f,.4f);
            for(int lod=0;lod<3;lod++)
            {
                foreach(var group in loco.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(lod);
                Capture(Path.Combine(dir,"nose-LOD"+lod+".png"),new Vector3(.65f,1.55f,9.7f),new Vector3(0,2.617f,6.55f),.92f);
            }
            foreach(var group in loco.GetComponentsInChildren<LODGroup>(true))group.ForceLOD(0);
            QualitySettings.shadows=ShadowQuality.All;QualitySettings.shadowDistance=60;QualitySettings.shadowCascades=4;
            key.shadows=LightShadows.Hard;key.shadowBias=.05f;key.shadowNormalBias=.2f;
            var roof=GameObject.CreatePrimitive(PrimitiveType.Cube);roof.name="Diagnostic shed roof";
            roof.transform.position=new Vector3(-1,4,10);roof.transform.localScale=new Vector3(8,.08f,2.5f);
            Capture(Path.Combine(dir,"nose-shed-shadow.png"),new Vector3(.65f,1.55f,9.7f),new Vector3(0,2.617f,6.55f),.92f);
            Object.DestroyImmediate(roof);Object.DestroyImmediate(loco);bundle.Unload(true);
        }
        catch(Exception e){code=1;report.Add(e.ToString());}
        report.Add("Checks: "+count+"; exit code: "+code+". Render checks are Editor evidence; in-game acceptance remains pending.");
        File.WriteAllLines(Path.Combine(dir,"checks.txt"),report);EditorApplication.Exit(code);
    }
    static int LabelCapture(string path,Vector3 position,Vector3 target)
    {
        var camera=new GameObject("Label test camera").AddComponent<Camera>();camera.transform.position=position;camera.transform.LookAt(target);
        camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;camera.nearClipPlane=.01f;camera.farClipPlane=3;
        camera.orthographic=true;camera.orthographicSize=.09f;
        var rt=new RenderTexture(1000,300,24);camera.targetTexture=rt;camera.Render();RenderTexture.active=rt;
        var texture=new Texture2D(1000,300,TextureFormat.RGB24,false);texture.ReadPixels(new Rect(0,0,1000,300),0,0);texture.Apply();
        File.WriteAllBytes(path,texture.EncodeToPNG());int pixels=texture.GetPixels32().Count(c=>c.r>70 || c.g>70 || c.b>70);
        RenderTexture.active=null;camera.targetTexture=null;Object.DestroyImmediate(texture);rt.Release();Object.DestroyImmediate(rt);Object.DestroyImmediate(camera.gameObject);
        return pixels;
    }
}
