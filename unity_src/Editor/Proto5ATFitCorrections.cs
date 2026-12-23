using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Assembly clearance, not a change to the tender wheelbase or authored dimensions.
    const float TenderStandOff = .20f;
    static Material FittingMaterial(string name) => AssetDatabase.LoadAssetAtPath<Material>("Assets/5AT/Models/Materials/"+name+".mat");
    static Transform FittingBox(Transform parent,string name,Vector3 position,Vector3 size,string material="paint_black",bool solid=false)
    {
        var go=GameObject.CreatePrimitive(PrimitiveType.Cube);go.name=name;
        go.transform.SetParent(parent,false);go.transform.localPosition=position;go.transform.localScale=size;
        go.GetComponent<MeshRenderer>().sharedMaterial=FittingMaterial(material);
        if(!solid)Object.DestroyImmediate(go.GetComponent<Collider>());
        return go.transform;
    }

    static void BuildFitCorrections(CarDef car,GameObject root,Transform body)
    {
        if(car.Tender)
        {
            // Remove just the old baked centre bar/pin/fallplate, including the
            // collider source. Their separate moving replacements are below.
            RemoveBakedTenderLink(body.GetComponentsInChildren<MeshFilter>().Single(x=>x.name=="tender_body"),car.Origin);
            PolishTenderSides(body.GetComponentsInChildren<MeshFilter>().Single(x=>x.name=="tender_body"));
        }
        else
        {
            var seals=Child(root.transform,"5AT side window seals",Vector3.zero);
            foreach(int side in new[]{-1,1})
            {
                float x=side*1.287f;
                // Deep fixed channels overlap both the wall and the inset moving
                // sash. The original 9 mm reveal was open to the outside.
                FittingBox(seals,"Rear jamb "+side,new Vector3(x,2.8135f,-4.059f),new Vector3(.064f,.705f,.050f),"rubber");
                FittingBox(seals,"Meeting stile "+side,new Vector3(x,2.8135f,-3.464f),new Vector3(.064f,.705f,.044f),"rubber");
                foreach(float y in new[]{2.476f,3.151f})
                    FittingBox(seals,"Sash channel "+side+" "+y,new Vector3(x,y,-3.413f),new Vector3(.060f,.034f,1.328f),"rubber");
            }
        }
        BuildArticulatedLink(car,root);
    }

    static void RemoveBakedTenderLink(MeshFilter mf,Vector3 origin)
    {
        var original=mf.sharedMesh;var mesh=Object.Instantiate(original);mesh.name=original.name+"_clear_link";
        var vertices=mesh.vertices.Select(v=>mf.transform.TransformPoint(v)+origin).ToArray();
        int removed=0;
        for(int sub=0;sub<mesh.subMeshCount;sub++)
        {
            var triangles=mesh.GetTriangles(sub);var keep=new List<int>();
            for(int i=0;i<triangles.Length;i+=3)
            {
                var face=new[]{vertices[triangles[i]],vertices[triangles[i+1]],vertices[triangles[i+2]]};
                // Whole-triangle containment prevents a large body/beam face
                // being removed merely because its centroid lies near the bar.
                bool bar=face.All(p=>Mathf.Abs(p.x)<.065f && p.y>.93f && p.y<1.08f && p.z> -5.173f && p.z< -5.060f);
                bool plate=face.All(p=>Mathf.Abs(p.x)<.341f && p.y>1.36f && p.y<1.401f && p.z> -5.184f && p.z< -5.010f);
                if(bar||plate)removed++;else{keep.Add(triangles[i]);keep.Add(triangles[i+1]);keep.Add(triangles[i+2]);}
            }
            mesh.SetTriangles(keep,sub);
        }
        mesh.RecalculateBounds();string path=Work+"/"+mesh.name+".asset";
        AssetDatabase.CreateAsset(mesh,path);mf.sharedMesh=mesh;
        Line("Removed "+removed+" baked tender link triangles from "+original.name);
    }

    static void BuildArticulatedLink(CarDef car,GameObject root)
    {
        var group=Child(root.transform,"5AT articulated connection",Vector3.zero);
        var anchor=Child(group,"Drawbar pivot",new Vector3(0,1.004f,car.Tender ? -5.22f : -5.01f)-car.Origin);
        Set(Add(anchor.gameObject,"CCL.Types.Components.CoupledAttachmentTag"),"Tag",car.Tender?"5AT_DRAWBAR_TENDER":"5AT_DRAWBAR_ENGINE");
        var moving=Child(anchor,"Drawbar moving sleeve",Vector3.zero);
        moving.localRotation=Quaternion.Euler(0,car.Tender?0:180,0);
        FittingBox(moving,"Drawbar",new Vector3(0,0,.145f),new Vector3(car.Tender?.10f:.14f,car.Tender?.07f:.11f,.29f),car.Tender?"steel_dark":"paint_black");
        var attach=Add(anchor.gameObject,"CCL.Types.Components.CoupledAttachment");
        Set(attach,"MovedObject",moving);Set(attach,"ConnectionTag",car.Tender?"5AT_DRAWBAR_ENGINE":"5AT_DRAWBAR_TENDER");
        Set(attach,"Direction",car.Tender?0:1);Set(attach,"OtherDirection",car.Tender?1:0);Set(attach,"Mode",0);Set(attach,"HideWhenUncoupled",true);
        // A hinged gangway plate follows the opposite landing; the floor collider
        // remains in the walkable group and extends over the 200 mm extra gap.
        if(!car.Tender)
        {
            var landing=Child(group,"Gangway landing",new Vector3(0,1.40f,-4.96f));
            Set(Add(landing.gameObject,"CCL.Types.Components.CoupledAttachmentTag"),"Tag","5AT_GANGWAY_ENGINE");
        }
        else
        {
            var hinge=Child(group,"Gangway hinge",new Vector3(0,1.40f,-5.18f)-car.Origin);
            var plate=Child(hinge,"Moving fall plate",Vector3.zero);
            FittingBox(plate,"Tread plate",new Vector3(0,-.012f,.24f),new Vector3(.68f,.024f,.48f),"steel_dark");
            var a=Add(hinge.gameObject,"CCL.Types.Components.CoupledAttachment");
            Set(a,"MovedObject",plate);Set(a,"ConnectionTag","5AT_GANGWAY_ENGINE");Set(a,"Direction",0);Set(a,"OtherDirection",1);Set(a,"Mode",0);
        }
    }

    static void BuildGangwayColliders(CarDef car,GameObject root)
    {
        if(!car.Tender)return;
        foreach(string category in new[]{"[walkable]","[items]"})
        {
            var hinge=Child(root.transform.Find("[colliders]/"+category),"Gangway hinge",new Vector3(0,1.40f,-5.18f)-car.Origin);
            var moved=Child(hinge,"Moving fall plate collider",Vector3.zero);
            var col=moved.gameObject.AddComponent<BoxCollider>();col.center=new Vector3(0,-.012f,.24f);col.size=new Vector3(.68f,.024f,.48f);
            var a=Add(hinge.gameObject,"CCL.Types.Components.CoupledAttachment");
            Set(a,"MovedObject",moved);Set(a,"ConnectionTag","5AT_GANGWAY_ENGINE");Set(a,"Direction",0);Set(a,"OtherDirection",1);Set(a,"Mode",0);
        }
    }
}
