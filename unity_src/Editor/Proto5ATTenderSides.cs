// Derived tender meshes retain the published vertex/UV layout and gold lining.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static bool TenderBeadFace(Vector3[] face)
    {
        return new[]{2.038f,2.223f,2.532f}.Any(y=>face.All(p=>Mathf.Abs(p.x)>=1.2988f && Mathf.Abs(p.x)<=1.3062f && Mathf.Abs(p.y-y)<.0082f));
    }
    static bool TenderFlatSideFace(Vector3[] face)
    {
        if(!face.All(p=>Mathf.Abs(Mathf.Abs(p.x)-1.300f)<.00002f && p.x*face[0].x>0))return false;
        var n=Vector3.Cross(face[1]-face[0],face[2]-face[0]);
        return n.sqrMagnitude>1e-12f && Mathf.Abs(n.normalized.x)>.99999f;
    }
    static Mesh CleanTenderSides(Mesh original,Transform pose,bool removeBeads,bool flattenNormals,out int removed,out int corrected)
    {
        var mesh=Object.Instantiate(original);mesh.name=original.name;
        var vertices=mesh.vertices.Select(pose.TransformPoint).ToArray();
        var normals=mesh.normals;var tangents=mesh.tangents;var side=new HashSet<int>();removed=0;corrected=0;
        for(int sub=0;sub<mesh.subMeshCount;sub++)
        {
            var input=mesh.GetTriangles(sub);var keep=new List<int>();
            for(int i=0;i<input.Length;i+=3)
            {
                var ids=new[]{input[i],input[i+1],input[i+2]};var face=ids.Select(j=>vertices[j]).ToArray();
                if(removeBeads && TenderBeadFace(face)){removed++;continue;}
                keep.AddRange(ids);
                if(flattenNormals && TenderFlatSideFace(face))foreach(var id in ids)side.Add(id);
            }
            mesh.SetTriangles(keep,sub);
        }
        foreach(int id in side)
        {
            var n=pose.InverseTransformDirection(Vector3.right*Mathf.Sign(vertices[id].x)).normalized;
            if((normals[id]-n).sqrMagnitude>1e-10f)corrected++;
            normals[id]=n;
            if(tangents.Length==normals.Length)
            {
                var old=tangents[id];var tangent=Vector3.ProjectOnPlane(new Vector3(old.x,old.y,old.z),n).normalized;
                if(tangent.sqrMagnitude<.5f)tangent=Vector3.Cross(n,Vector3.up).normalized;
                tangents[id]=new Vector4(tangent.x,tangent.y,tangent.z,old.w);
            }
        }
        mesh.normals=normals;if(tangents.Length==normals.Length)mesh.tangents=tangents;
        // Unused bead vertices and every UV remain for atlas compatibility.
        mesh.RecalculateBounds();return mesh;
    }
    static void PolishTenderSides(MeshFilter mf)
    {
        int removed,corrected;var mesh=CleanTenderSides(mf.sharedMesh,mf.transform,true,true,out removed,out corrected);
        if(removed==0 && corrected==0){Object.DestroyImmediate(mesh);return;}
        AssetDatabase.CreateAsset(mesh,AssetDatabase.GenerateUniqueAssetPath(Work+"/"+mesh.name+"_tender_sides.asset"));
        mf.sharedMesh=mesh;
        Line("Tender side polish "+mf.name+": removed "+removed+" decorative bead triangles; corrected "+corrected+" flat-panel normals; gold lining and UVs retained");
    }
}
