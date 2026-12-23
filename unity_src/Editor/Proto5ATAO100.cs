// Editor-only staged AO support. Never calls the production builder/installer.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string AO100Dir="reference/cp100_geometry_ao";
    [Serializable] class AO100PrimitiveRecord{public long builtin_id;public string name,asset;}
    [Serializable] class AO100PrimitiveList{public List<AO100PrimitiveRecord> meshes=new List<AO100PrimitiveRecord>();}
    public static void ExportAO100Primitives()
    {
        string dir=OutPath(AO100Dir+"/primitives");Directory.CreateDirectory(dir);int code=0;AssetBundle bundle=null;var result=new AO100PrimitiveList();
        try
        {
            string target="Assets/5AT/AO100/Primitives";Directory.CreateDirectory(target);
            bundle=AssetBundle.LoadFromFile(@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT\ccl_bundle");
            var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();var objects=new List<GameObject>();
            foreach(var variant in pack.Cars.SelectMany(c=>c.liveries)){variant.AfterImport();objects.Add(variant.prefab);objects.Add(variant.interiorPrefab);objects.Add(variant.externalInteractablesPrefab);}
            var filters=objects.Where(x=>x).Distinct().SelectMany(x=>x.GetComponentsInChildren<MeshFilter>(true));
            foreach(var mesh in filters.Select(x=>x.sharedMesh).Where(m=>m).Distinct())
            {
                string guid;long id;if(!AssetDatabase.TryGetGUIDAndLocalFileIdentifier(mesh,out guid,out id)||guid!="0000000000000000e000000000000000")continue;
                string path=target+"/builtin_"+id+"_"+mesh.name+".asset";
                if(!AssetDatabase.LoadAssetAtPath<Mesh>(path)){var copy=Object.Instantiate(mesh);copy.name="AO_source_builtin_"+id+"_"+mesh.name;AssetDatabase.CreateAsset(copy,path);}
                result.meshes.Add(new AO100PrimitiveRecord{builtin_id=id,name=mesh.name,asset=path});
            }
            if(result.meshes.Count==0)throw new Exception("No native primitive references resolved; do not assume neutral AO");
            AssetDatabase.SaveAssets();var build=new AssetBundleBuild{assetBundleName="ao100_primitives",assetNames=result.meshes.Select(x=>x.asset).ToArray()};
            if(!BuildPipeline.BuildAssetBundles(dir,new[]{build},BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.StandaloneWindows64))throw new Exception("Primitive source build failed");
        }
        catch(Exception e){code=1;File.WriteAllText(Path.Combine(dir,"ERROR.txt"),e.ToString());Debug.LogException(e);}
        finally{if(bundle)bundle.Unload(true);File.WriteAllText(Path.Combine(dir,"sources.json"),JsonUtility.ToJson(result,true));EditorApplication.Exit(code);}
    }
    public static void ExportAO100Support()
    {
        string dir=OutPath(AO100Dir+"/support");Directory.CreateDirectory(dir);int code=0;
        var log=new List<string>();
        try
        {
            var assets=new List<string>();
            foreach(string file in new[]{"5ATStandardGeometryAO","5ATDryGeometryAO","5ATMatteGeometryAO"})
            {
                string path="Assets/5AT/AO100/"+file+".shader";AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
                var shader=AssetDatabase.LoadAssetAtPath<Shader>(path);
                if(!shader||!shader.isSupported)throw new Exception("Unsupported shader "+path);
                foreach(var message in ShaderUtil.GetShaderMessages(shader))
                    if(message.severity.ToString()=="Error")throw new Exception(message.message);
                assets.Add(path);log.Add("Compiled "+shader.name);
                if(file!="5ATStandardGeometryAO")continue;
                string variantDir="Assets/5AT/AO100/Variants";Directory.CreateDirectory(variantDir);
                for(int bits=0;bits<64;bits++)
                {
                    string mp=variantDir+"/v"+bits+".mat";var m=AssetDatabase.LoadAssetAtPath<Material>(mp);
                    if(!m){m=new Material(shader);AssetDatabase.CreateAsset(m,mp);}
                    var keys=new[]{"_NORMALMAP","_METALLICGLOSSMAP","_EMISSION","_DETAIL_MULX2","_SPECULARHIGHLIGHTS_OFF","_GLOSSYREFLECTIONS_OFF"};
                    m.shaderKeywords=keys.Where((k,i)=>(bits&(1<<i))!=0).ToArray();m.enableInstancing=true;EditorUtility.SetDirty(m);assets.Add(mp);
                }
            }
            AssetDatabase.SaveAssets();
            bool oldVR=PlayerSettings.virtualRealitySupported;var oldStereo=PlayerSettings.stereoRenderingPath;var oldSDK=PlayerSettings.GetVirtualRealitySDKs(BuildTargetGroup.Standalone);
            try
            {
                PlayerSettings.virtualRealitySupported=true;PlayerSettings.stereoRenderingPath=StereoRenderingPath.SinglePass;
                PlayerSettings.SetVirtualRealitySDKs(BuildTargetGroup.Standalone,new[]{"None","OpenVR","Oculus"});
                var build=new AssetBundleBuild{assetBundleName="ao100_support",assetNames=assets.ToArray()};
                if(!BuildPipeline.BuildAssetBundles(dir,new[]{build},BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.StandaloneWindows64))throw new Exception("Support build failed");
                log.Add("StandaloneWindows64 D3D,64 real material keyword combinations, instancing; temporary SinglePass VR build setting");
            }
            finally{PlayerSettings.virtualRealitySupported=oldVR;PlayerSettings.stereoRenderingPath=oldStereo;PlayerSettings.SetVirtualRealitySDKs(BuildTargetGroup.Standalone,oldSDK);}
            log.Add("PASS support bundle; no game execution/VR device acceptance implied");
        }
        catch(Exception e){code=1;log.Add(e.ToString());Debug.LogException(e);}
        finally{File.WriteAllLines(Path.Combine(dir,"checks.txt"),log);EditorApplication.Exit(code);}
    }
}
