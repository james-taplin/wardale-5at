// Read-only geometry snapshot from the exact exported CCL prefabs for templates.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;

public static partial class Proto5ATBuild
{
    class KitLeaf114{public string name,atlas;public Vector3[] v,n;public Vector2[] uv;public int[] indices;}
    static void ExportPaintKit114(GameObject root,string file)
    {
        var lod0=new HashSet<Renderer>();var higher=new HashSet<Renderer>();
        foreach(var group in root.GetComponentsInChildren<LODGroup>(true)){var levels=group.GetLODs();for(int i=0;i<levels.Length;i++)foreach(var r in levels[i].renderers)if(r){if(i==0)lod0.Add(r);else higher.Add(r);}}
        var rows=new List<KitLeaf114>();var omitted=new List<string>();
        foreach(var r in root.GetComponentsInChildren<MeshRenderer>(true))
        {
            if(!r.enabled||!r.gameObject.activeInHierarchy||higher.Contains(r)&&!lod0.Contains(r))continue;
            var filter=r.GetComponent<MeshFilter>();if(!filter||!filter.sharedMesh)continue;var mesh=filter.sharedMesh;var materials=r.sharedMaterials;
            for(int sub=0;sub<Math.Min(mesh.subMeshCount,materials.Length);sub++)
            {
                var material=materials[sub];var texture=material?material.mainTexture:null;if(!texture)continue;string atlas=null;
                foreach(string a in new[]{"engine","tender","cab"})if(texture.name=="5AT_"+a+"_albedo")atlas=a;if(atlas==null)continue;
                if(material.mainTextureScale!=Vector2.one||material.mainTextureOffset!=Vector2.zero)throw new Exception("Unexpected base UV transform "+r.name);
                if(mesh.uv.Length!=mesh.vertexCount){omitted.Add(r.name+": material uses base atlas but has no paint UV channel");continue;}
                var matrix=root.transform.worldToLocalMatrix*r.transform.localToWorldMatrix;var v=mesh.vertices.Select(matrix.MultiplyPoint3x4).ToArray();var n=mesh.normals.Select(p=>matrix.inverse.transpose.MultiplyVector(p).normalized).ToArray();var uv=mesh.uv;
                if(v.Any(p=>float.IsNaN(p.x)||float.IsInfinity(p.x)||float.IsNaN(p.y)||float.IsInfinity(p.y)||float.IsNaN(p.z)||float.IsInfinity(p.z))||uv.Any(p=>float.IsNaN(p.x)||float.IsInfinity(p.x)||float.IsNaN(p.y)||float.IsInfinity(p.y)))throw new Exception("Nonfinite paint geometry "+r.name);
                rows.Add(new KitLeaf114{name=UnityEditor.AnimationUtility.CalculateTransformPath(r.transform,root.transform)+" sub"+sub,atlas=atlas,v=v,n=n,uv=uv,indices=mesh.GetTriangles(sub)});
            }
        }
        Directory.CreateDirectory(Path.GetDirectoryName(file));using(var writer=new BinaryWriter(File.Create(file)))
        {
            writer.Write("5ATPAINT114");writer.Write(rows.Count);
            foreach(var row in rows){writer.Write(row.name);writer.Write(row.atlas);writer.Write(row.v.Length);for(int i=0;i<row.v.Length;i++){writer.Write(row.v[i].x);writer.Write(row.v[i].y);writer.Write(row.v[i].z);writer.Write(row.n[i].x);writer.Write(row.n[i].y);writer.Write(row.n[i].z);writer.Write(row.uv[i].x);writer.Write(row.uv[i].y);}writer.Write(row.indices.Length);foreach(int index in row.indices)writer.Write(index);}
        }
        File.WriteAllLines(file+".notes.txt",new[]{"Exact exported CCL normal-prefab snapshot, LOD0 only; engine/cab/tender kept separate; no UV edits", "Rows="+rows.Count,"Source bundle is the companion native paint review input; omitted material-only surfaces below"}.Concat(omitted));
    }
}
