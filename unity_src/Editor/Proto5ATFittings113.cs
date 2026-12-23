// Editor-only targeted hardware export. Does not rebuild or install the pack.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;

public static partial class Proto5ATArtwork106
{
    class ReceiverNormals113{public Mesh mesh;public Vector3[] normals;public int[] triangles;}
    static Dictionary<MeshCollider,ReceiverNormals113> receiverNormals113=new Dictionary<MeshCollider,ReceiverNormals113>();
    static Vector3 SurfaceNormal113(float x,float z,bool casingOnly)
    {
        Ray ray=new Ray(new Vector3(x,6,z),Vector3.down);RaycastHit c=default(RaycastHit),b=default(RaycastHit);bool hc=CasingReceiver106&&CasingReceiver106.Raycast(ray,out c,5),hb=BoilerReceiver106&&BoilerReceiver106.Raycast(ray,out b,5);
        var receiver=casingOnly||hc&&(!hb||c.point.y>b.point.y)?CasingReceiver106:BoilerReceiver106;var hit=receiver==CasingReceiver106?c:b;
        if(!(receiver==CasingReceiver106?hc:hb))throw new Exception("Shading normal missed receiver");
        ReceiverNormals113 cache;if(!receiverNormals113.TryGetValue(receiver,out cache)||cache.mesh!=receiver.sharedMesh){cache=new ReceiverNormals113{mesh=receiver.sharedMesh,normals=receiver.sharedMesh.normals,triangles=receiver.sharedMesh.triangles};receiverNormals113[receiver]=cache;}
        int i=hit.triangleIndex*3;var w=hit.barycentricCoordinate;var n=(cache.normals[cache.triangles[i]]*w.x+cache.normals[cache.triangles[i+1]]*w.y+cache.normals[cache.triangles[i+2]]*w.z).normalized;return Vector3.Dot(n,hit.normal)<0?-n:n;
    }
    static MeshCollider Receiver113(MeshFilter filter,Transform root,string name)
    {
        var mesh=Object.Instantiate(filter.sharedMesh);var matrix=root.worldToLocalMatrix*filter.transform.localToWorldMatrix;
        mesh.vertices=mesh.vertices.Select(matrix.MultiplyPoint3x4).ToArray();mesh.normals=mesh.normals.Select(n=>matrix.inverse.transpose.MultiplyVector(n).normalized).ToArray();mesh.RecalculateBounds();
        var go=new GameObject(name);var collider=go.AddComponent<MeshCollider>();collider.sharedMesh=mesh;return collider;
    }
    public static void ExportFittings113()
    {
        string dir=Path.Combine(Root106,"reference/cp113_fittings_v3");string assets="Assets/5AT/Fittings113_v3";Directory.CreateDirectory(dir);Directory.CreateDirectory(assets);
        var result=new Result();AssetBundle bundle=null;GameObject root=null;int code=0;
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            string source=Path.Combine(Root106,"build_out/artwork112_casing_param_v2/Wardale 5AT/ccl_bundle");result.baseline_sha256=BytesHash106(File.ReadAllBytes(source));
            if(result.baseline_sha256!="41ebb44a3483ed6dc2e66e8b040cd4a43bf82ece3db93b671b2a066c7fb584c6")throw new Exception("Wrong UV pilot input");
            bundle=AssetBundle.LoadFromFile(source);var pack=bundle.LoadAllAssets<CCL.Types.CustomCarPack>().Single();pack.AfterImport();var variant=pack.Cars.SelectMany(c=>c.liveries).Single(c=>c.id=="PROTO5AT");variant.AfterImport();root=Object.Instantiate(variant.prefab);root.SetActive(false);
            var filters=root.GetComponentsInChildren<MeshFilter>(true);var names=new List<string>();
            for(int lod=0;lod<3;lod++)
            {
                var casing=filters.Single(f=>f.name=="Artwork106 heater casings LOD"+lod);
                var boiler=filters.Single(f=>f.transform.parent&&f.transform.parent.name=="boiler"&&(lod==0?f.name.StartsWith("native_state_slot_0_"):f.name=="Visual LOD"+lod));
                CasingReceiver106=Receiver113(casing,root.transform,"Fittings113 casing receiver");BoilerReceiver106=Receiver113(boiler,root.transform,"Fittings113 boiler receiver");Physics.SyncTransforms();
                var mesh=FullHardware106(lod,result);mesh.name="Fittings113_hardware_LOD"+lod;
                string file=assets+"/"+mesh.name+".asset";if(File.Exists(file))AssetDatabase.DeleteAsset(file);AssetDatabase.CreateAsset(mesh,file);names.Add(file);
                result.hardware_meshes.Last().support_mesh_name=mesh.name;
                result.checks.Add("LOD"+lod+": exact exported casing and boiler used for cover / visible saddle seating; no control, collider or running gear changes");
                receiverNormals113.Clear();Object.DestroyImmediate(CasingReceiver106.sharedMesh);Object.DestroyImmediate(CasingReceiver106.gameObject);CasingReceiver106=null;
                Object.DestroyImmediate(BoilerReceiver106.sharedMesh);Object.DestroyImmediate(BoilerReceiver106.gameObject);BoilerReceiver106=null;
            }
            AssetDatabase.SaveAssets();if(!BuildPipeline.BuildAssetBundles(dir,new[]{new AssetBundleBuild{assetBundleName="fittings113_support",assetNames=names.ToArray()}},BuildAssetBundleOptions.ChunkBasedCompression,BuildTarget.StandaloneWindows64))throw new Exception("Fittings mesh export failed");
            if(BytesHash106(File.ReadAllBytes(source))!=result.baseline_sha256)throw new Exception("Source pilot changed");result.status="fittings_exported_requires_clearance_and_visual_review";
        }
        catch(Exception e){code=1;result.status="failed";result.exception=e.ToString();Debug.LogException(e);}
        finally
        {
            File.WriteAllText(Path.Combine(dir,"fittings-manifest.json"),JsonUtility.ToJson(result,true));
            if(CasingReceiver106)Object.DestroyImmediate(CasingReceiver106.gameObject);CasingReceiver106=null;if(BoilerReceiver106)Object.DestroyImmediate(BoilerReceiver106.gameObject);BoilerReceiver106=null;
            if(root)Object.DestroyImmediate(root);if(bundle)bundle.Unload(true);EditorApplication.Exit(code);
        }
    }
}
