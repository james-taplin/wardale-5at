// Contributor tools: operate on the saved 1.2 prefabs; no historical generators.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object=UnityEngine.Object;

public static class WardaleSourceTools
{
    public const string PackPath="Assets/Wardale5AT/Content/Configuration/-533440370397742211/PROTO5AT_pack.asset";
    const string ScenePath="Assets/Wardale5AT/Content/Scenes/Wardale 5AT 1.2.unity";
    static string SourceRoot {get{return Path.GetFullPath(Path.Combine(Application.dataPath,"../.."));}}
    [Serializable] public class Uv {public int channel,dimension;public Vector4[] values;}
    [Serializable] public class Indices {public int topology;public int[] values;}
    [Serializable] public class MeshData {public string guid,path,name,file;public int vertices;}
    [Serializable] public class Mat {public string path,name,texture;public Color color;public float metallic,smoothness;}
    [Serializable] public class Node {public string name,mesh;public string[] materials;public int parent,lod;public bool active,render;public Vector3 position,scale;public Quaternion rotation;}
    [Serializable] public class Model {public List<Node> nodes=new List<Node>();public List<MeshData> meshes=new List<MeshData>();public List<Mat> materials=new List<Mat>();}
    [MenuItem("Wardale 5AT/Open assembled model")]
    public static void OpenModel(){EditorSceneManager.OpenScene(ScenePath);}
    [MenuItem("Wardale 5AT/Select car pack configuration")]
    public static void SelectPack(){Selection.activeObject=AssetDatabase.LoadAssetAtPath<CCL.Types.CustomCarPack>(PackPath);}
    public static CCL.Types.CustomCarPack Validate()
    {
        var pack=AssetDatabase.LoadAssetAtPath<CCL.Types.CustomCarPack>(PackPath);if(!pack)throw new Exception("Car pack missing");
        if(pack.Cars.Length!=2)throw new Exception("Expected locomotive and tender");
        foreach(var c in pack.Cars){c.ForceValidation();
            foreach(var v in c.liveries)foreach(var p in v.AllPrefabs.Where(p=>p)){
                if(p.GetComponentsInChildren<MonoBehaviour>(true).Any(x=>!x))throw new Exception("Missing script "+p.name);
                foreach(var e in p.GetComponentsInChildren<CCL.Types.Proxies.ExplosionModelHandlerProxy>(true)){
                    e.OnValidate();e.AfterImport();if(e.materialSwaps.Any(m=>!m.swapMaterial||m.affectedGameObjects.Any(g=>!g)))throw new Exception("Missing destruction reference "+p.name);
                }
            }
        }
        AssetDatabase.SaveAssets();return pack;
    }
    [MenuItem("Wardale 5AT/Export model data for Blender")]
    public static void ExportModelMenu(){ExportModel(Path.Combine(SourceRoot,"Model","Exchange"));}
    public static void ExportModel(string dir)
    {
        var pack=Validate();Directory.CreateDirectory(dir);var model=new Model();var meshLookup=new Dictionary<Mesh,string>();var matLookup=new Dictionary<Material,string>();
        var usedLod=new Dictionary<Renderer,int>();
        foreach(var v in pack.Cars.SelectMany(c=>c.liveries))foreach(var p in new[]{v.prefab,v.interiorPrefab,v.externalInteractablesPrefab}.Where(x=>x))
            foreach(var lod in p.GetComponentsInChildren<LODGroup>(true)){var ls=lod.GetLODs();for(int i=0;i<ls.Length;i++)foreach(var renderer in ls[i].renderers)if(renderer)usedLod[renderer]=i;}
        Action<Transform,int,Vector3> add=null;
        add=(tr,parent,offset)=>{
            int index=model.nodes.Count;var filter=tr.GetComponent<MeshFilter>();var renderer=tr.GetComponent<MeshRenderer>();var mesh=filter?filter.sharedMesh:null;
            string key=null;var mats=new List<string>();
            if(mesh){if(!meshLookup.TryGetValue(mesh,out key)){
                string path=AssetDatabase.GetAssetPath(mesh);key=AssetDatabase.AssetPathToGUID(path);if(string.IsNullOrEmpty(key))key="builtin_"+mesh.name;
                meshLookup[mesh]=key;string file=key+".bin";
                using(var w=new BinaryWriter(File.Open(Path.Combine(dir,file),FileMode.Create))){
                    var vv=mesh.vertices;var nn=mesh.normals;var tt=mesh.tangents;w.Write(vv.Length);
                    foreach(var x in vv){w.Write(x.x);w.Write(x.y);w.Write(x.z);}foreach(var x in nn){w.Write(x.x);w.Write(x.y);w.Write(x.z);}
                    w.Write(tt.Length);foreach(var x in tt){w.Write(x.x);w.Write(x.y);w.Write(x.z);w.Write(x.w);}
                    var uvs=new List<Uv>();for(int i=0;i<8;i++){var values=new List<Vector4>();mesh.GetUVs(i,values);if(values.Count>0)uvs.Add(new Uv{channel=i,dimension=mesh.GetVertexAttributeDimension((VertexAttribute)((int)VertexAttribute.TexCoord0+i)),values=values.ToArray()});}
                    w.Write(uvs.Count);foreach(var uv in uvs){w.Write(uv.channel);w.Write(uv.dimension);foreach(var x in uv.values){w.Write(x.x);w.Write(x.y);w.Write(x.z);w.Write(x.w);}}
                    w.Write(mesh.subMeshCount);for(int i=0;i<mesh.subMeshCount;i++){var ids=mesh.GetIndices(i);w.Write((int)mesh.GetTopology(i));w.Write(ids.Length);foreach(var id in ids)w.Write(id);}
                }
                model.meshes.Add(new MeshData{guid=key,path=path,name=mesh.name,file=file,vertices=mesh.vertexCount});
            }}
            if(renderer)foreach(var mat in renderer.sharedMaterials){
                if(!mat){mats.Add(null);continue;}string path=AssetDatabase.GetAssetPath(mat);mats.Add(path);
                if(!matLookup.ContainsKey(mat)){matLookup[mat]=path;model.materials.Add(new Mat{path=path,name=mat.name,texture=mat.HasProperty("_MainTex")&&mat.GetTexture("_MainTex")?AssetDatabase.GetAssetPath(mat.GetTexture("_MainTex")):null,color=mat.HasProperty("_Color")?mat.GetColor("_Color"):Color.white,metallic=mat.HasProperty("_Metallic")?mat.GetFloat("_Metallic"):0,smoothness=mat.HasProperty("_Glossiness")?mat.GetFloat("_Glossiness"):0});}
            }
            int level=0;if(renderer)usedLod.TryGetValue(renderer,out level);
            model.nodes.Add(new Node{name=tr.name,parent=parent,mesh=key,materials=mats.ToArray(),lod=level,active=tr.gameObject.activeSelf,render=renderer&&renderer.enabled,position=tr.localPosition+offset,scale=tr.localScale,rotation=tr.localRotation});
            foreach(Transform child in tr)add(child,index,Vector3.zero);
        };
        foreach(var c in pack.Cars)foreach(var v in c.liveries)foreach(var p in new[]{v.prefab,v.interiorPrefab,v.externalInteractablesPrefab}.Where(x=>x))add(p.transform,-1,c.id=="PROTO5AT_tender"?new Vector3(0,0,-9.8f):Vector3.zero);
        File.WriteAllText(Path.Combine(dir,"model.json"),JsonUtility.ToJson(model));
    }
    [MenuItem("Wardale 5AT/Import Blender mesh edits")]
    public static void ImportModel()
    {
        string json=EditorUtility.OpenFilePanel("Mesh edits from export_mesh_edits.py",Path.Combine(SourceRoot,"Model"),"json");if(string.IsNullOrEmpty(json))return;
        ImportModelAt(json);
    }
    [Serializable] public class Edit {public string guid,file;}
    [Serializable] public class Edits {public Edit[] meshes;}
    public static void ImportModelAt(string json)
    {
        foreach(var edit in JsonUtility.FromJson<Edits>(File.ReadAllText(json)).meshes){
            var path=AssetDatabase.GUIDToAssetPath(edit.guid);var mesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);if(!mesh)throw new Exception("Mesh GUID missing "+edit.guid);
            Undo.RecordObject(mesh,"Import Blender mesh edit");using(var r=new BinaryReader(File.OpenRead(Path.Combine(Path.GetDirectoryName(json),edit.file)))){
                int n=r.ReadInt32();if(n<3||n>10000000)throw new Exception("Invalid vertex count");var v=new Vector3[n];var normals=new Vector3[n];
                for(int i=0;i<n;i++)v[i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());for(int i=0;i<n;i++)normals[i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                int nt=r.ReadInt32();var tangents=new Vector4[nt];for(int i=0;i<nt;i++)tangents[i]=new Vector4(r.ReadSingle(),r.ReadSingle(),r.ReadSingle(),r.ReadSingle());
                int nu=r.ReadInt32();var uvs=new List<Uv>();for(int i=0;i<nu;i++){int channel=r.ReadInt32(),dim=r.ReadInt32();var vals=new Vector4[n];for(int j=0;j<n;j++)vals[j]=new Vector4(r.ReadSingle(),r.ReadSingle(),r.ReadSingle(),r.ReadSingle());uvs.Add(new Uv{channel=channel,dimension=dim,values=vals});}
                int ns=r.ReadInt32();var sub=new List<Indices>();for(int i=0;i<ns;i++){int topology=r.ReadInt32(),count=r.ReadInt32();var ids=new int[count];for(int j=0;j<count;j++)ids[j]=r.ReadInt32();sub.Add(new Indices{topology=topology,values=ids});}
                mesh.Clear();mesh.indexFormat=n>65535?IndexFormat.UInt32:IndexFormat.UInt16;mesh.vertices=v;mesh.normals=normals;
                foreach(var uv in uvs){if(uv.dimension==2)mesh.SetUVs(uv.channel,uv.values.Select(x=>new Vector2(x.x,x.y)).ToList());else if(uv.dimension==3)mesh.SetUVs(uv.channel,uv.values.Select(x=>new Vector3(x.x,x.y,x.z)).ToList());else mesh.SetUVs(uv.channel,uv.values.ToList());}
                mesh.subMeshCount=ns;for(int i=0;i<ns;i++)mesh.SetIndices(sub[i].values,(MeshTopology)sub[i].topology,i);mesh.RecalculateBounds();mesh.RecalculateTangents();EditorUtility.SetDirty(mesh);
            }
        }
        AssetDatabase.SaveAssets();
    }
    public static void BuildFromCommandLine()
    {
        int code=0;try{
            var pack=Validate();var dir=Environment.GetEnvironmentVariable("WARDALE_OUT");if(string.IsNullOrEmpty(dir))throw new Exception("Set WARDALE_OUT to a new output folder");Directory.CreateDirectory(dir);
            string mod=Path.Combine(dir,"Wardale 5AT");Directory.CreateDirectory(mod);
            foreach(var p in Directory.GetFiles(Path.Combine(SourceRoot,"ModData"),"*",SearchOption.AllDirectories)){string to=Path.Combine(mod,p.Substring(Path.Combine(SourceRoot,"ModData").Length+1));Directory.CreateDirectory(Path.GetDirectoryName(to));File.Copy(p,to,true);}
            var assets=new List<string>{PackPath};
            // Keep the same Standard AO keyword coverage used by the release.
            string variantDir="Assets/Wardale5AT/BuildSupport";Directory.CreateDirectory(variantDir);AssetDatabase.Refresh();
            var shader=Shader.Find("5AT/Standard Geometry AO");var keywords=new[]{"_NORMALMAP","_METALLICGLOSSMAP","_EMISSION","_DETAIL_MULX2","_SPECULARHIGHLIGHTS_OFF","_GLOSSYREFLECTIONS_OFF"};
            for(int bits=0;bits<64;bits++){string path=variantDir+"/Standard AO "+bits+".mat";var mat=AssetDatabase.LoadAssetAtPath<Material>(path);if(!mat){mat=new Material(shader);AssetDatabase.CreateAsset(mat,path);}mat.shaderKeywords=keywords.Where((key,index)=>(bits&(1<<index))!=0).ToArray();mat.enableInstancing=true;EditorUtility.SetDirty(mat);assets.Add(path);}
            AssetDatabase.SaveAssets();
            var build=new AssetBundleBuild{assetBundleName="ccl_bundle",assetNames=assets.ToArray()};
#pragma warning disable 0618 // Unity 2019's supported legacy VR build configuration.
            bool oldVR=PlayerSettings.virtualRealitySupported;var oldStereo=PlayerSettings.stereoRenderingPath;var oldSDK=PlayerSettings.GetVirtualRealitySDKs(BuildTargetGroup.Standalone);
            try{
                PlayerSettings.virtualRealitySupported=true;PlayerSettings.stereoRenderingPath=StereoRenderingPath.SinglePass;PlayerSettings.SetVirtualRealitySDKs(BuildTargetGroup.Standalone,new[]{"None","OpenVR","Oculus"});
                if(!BuildPipeline.BuildAssetBundles(mod,new[]{build},BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.StandaloneWindows64))throw new Exception("Bundle build failed");
            }finally{PlayerSettings.virtualRealitySupported=oldVR;PlayerSettings.stereoRenderingPath=oldStereo;PlayerSettings.SetVirtualRealitySDKs(BuildTargetGroup.Standalone,oldSDK);}
#pragma warning restore 0618
            string runtime=Path.Combine(SourceRoot,"Runtime","bin","Wardale5ATPaints.dll");if(!File.Exists(runtime))throw new Exception("Build Runtime/Build.ps1 first");File.Copy(runtime,Path.Combine(mod,"Wardale5ATPaints.dll"),true);
            uint crc;if(!BuildPipeline.GetCRCForAssetBundle(Path.Combine(mod,"ccl_bundle"),out crc))throw new Exception("CRC read failed");File.WriteAllText(Path.Combine(dir,"source-build.txt"),"Unity "+Application.unityVersion+"\nBundle CRC "+crc+"\n");
        }catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);
    }
    public static void CheckFromCommandLine()
    {
        int code=0;try{var pack=Validate();var dir=Environment.GetEnvironmentVariable("SOURCE_WORK");
            ExportModel(Path.Combine(dir,"model-exchange"));
            var paths=AssetDatabase.GetDependencies(new[]{PackPath,ScenePath},true).Where(p=>p.StartsWith("Assets/")).ToList();
            paths.AddRange(Directory.GetFiles("Assets/CarCreator","*",SearchOption.AllDirectories).Where(p=>!p.EndsWith(".meta")).Select(p=>p.Replace('\\','/')));
            paths.AddRange(Directory.GetFiles("Assets/Wardale5AT/Shaders","*",SearchOption.AllDirectories).Where(p=>!p.EndsWith(".meta")).Select(p=>p.Replace('\\','/')));
            File.WriteAllLines(Path.Combine(dir,"source-assets.txt"),paths.Distinct().OrderBy(p=>p));
            File.WriteAllText(Path.Combine(dir,"source-check.txt"),"PASS editable 1.2 project\n"+pack.Cars.Length+" car types\n"+paths.Distinct().Count()+" project dependencies\n");
        }catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);
    }
}
