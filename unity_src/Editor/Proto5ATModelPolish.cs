using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const float SightCoverLift=.43f;
    // Model-only derived meshes: retain original UVs, material slots, pivots
    // and animation bindings. Redundant roof-rim faces are replaced explicitly.
    // Apply the same corrections to reduced meshes.
    static void PolishMesh(MeshFilter mf,string part)
    {
        if(!new[]{"fairing_valance","cab_shell","roof_hatch","cab_fittings","cab_fittings_extra","cab_instrument_art","coupling_rod_rear_R","coupling_rod_rear_L","crosshead_piston_R","crosshead_piston_L","connecting_rod_R","connecting_rod_L","expansion_link_R","expansion_link_L","boiler","chassis_R","chassis_L"}.Contains(part))return;
        var original=mf.sharedMesh;var mesh=Object.Instantiate(original);var vertices=mesh.vertices;int changed=0;
        for(int i=0;i<vertices.Length;i++)
        {
            Vector3 p=mf.transform.TransformPoint(vertices[i]),q=p;
            // Measured 20 mm rear frame/floor gap. Extend only the seating edge
            // to 5 mm inside the existing floor underside, retaining brake gear.
            if((part=="chassis_R"||part=="chassis_L") && p.z>=-5.001f && p.z<=-2.699f &&
                Mathf.Abs(p.x)>=.559f && Mathf.Abs(p.x)<=.596f && Mathf.Abs(p.y-1.340f)<.0002f)
                q.y=1.365f;
            // The backhead was 50 mm above the floor and 45 mm inside the
            // wheelwell lining. Close its bottom and lower sides; preserve the
            // upper boiler, front nose, all UVs and existing material slots.
            if(part=="boiler" && p.z>=-2.731f && p.z<=-2.698f)
            {
                if(Mathf.Abs(p.y-1.450f)<.0002f)q.y=1.395f;
                if(p.y<=2.0501f && Mathf.Abs(Mathf.Abs(p.x)-.580f)<.0002f)
                    q.x=Mathf.Sign(p.x)*.635f;
            }
            if(part=="fairing_valance")
            {
                // Yellow front panel was behind the curved shell's 6.748 m nose.
                if(p.z>6.7423f&&p.z<6.7442f&&Mathf.Abs(p.x)<.941f&&p.y>.739f)q.z+=.010f;
                // The coloured corner skins ended on the front-panel seam.
                if(p.z>=6.4699f&&p.z<=6.7401f&&Mathf.Abs(p.x)>.9414f&&p.y>.8199f&&p.y<1.555f)
                {
                    q.x+=Mathf.Sign(p.x)*.006f;
                    if(p.z>6.7399f){q.x=Mathf.Sign(p.x)*.940f;q.z=6.754f;}
                }
            }
            if(part=="roof_hatch")
            {
                // Raise only the panel underside, leaving hinge axis/barrels fixed.
                if(p.z<=-3.1599f&&p.z>=-4.0901f&&Mathf.Abs(p.x)<=.4701f)
                {
                    float radius=(1.3f*1.3f+.22f*.22f)/(.44f), roof=3.79f-radius+Mathf.Sqrt(radius*radius-p.x*p.x);
                    if(Mathf.Abs(p.y-(roof+.026f))<.0015f)q.y+=.004f;
                }
            }
            if(part=="cab_fittings" && p.z>=-2.805f && p.z<=-2.720f)
            {
                if(Mathf.Abs(p.x-.430f)<.043f && Mathf.Abs(p.y-2.060f)<.043f)q+=FiringOffset("ctl_oil_burner");
                if(Mathf.Abs(p.x-.700f)<.043f && Mathf.Abs(p.y-2.060f)<.043f)q+=FiringOffset("ctl_atomiser");
            }
            if(part=="cab_fittings_extra")q+=FiringOffset("ctl_ignition_spray");
            if(part=="cab_instrument_art" && Mathf.Abs(p.z+2.747f)<.001f && Mathf.Abs(p.y-1.900f)<.018f)
            {
                if(Mathf.Abs(p.x-.430f)<.078f)q+=new Vector3(-.600f,.620f,0);
                if(Mathf.Abs(p.x-.700f)<.078f)q+=new Vector3(-.530f,.620f,0);
                if(Mathf.Abs(p.x-.215f)<.078f)q+=new Vector3(-.215f,.080f,0);
            }
            // Front and rear coupling-rod big-end bosses occupied the same plane.
            // Offset the rear bearing face 20 mm outboard, between the wheel
            // and connecting rod. The larger inboard offset fouled oil cups.
            if(part.StartsWith("coupling_rod_rear_"))q.x+=Mathf.Sign(p.x)*.020f;
            // Keep the big end in its existing wheel-pin plane. The forged rod
            // tapers laterally to a small end 90 mm outboard, clearing the
            // crosshead body/slippers without moving either animated pivot.
            if(part.StartsWith("connecting_rod_"))
            {
                float along=vertices[i].y; // imported FBX +Y runs from small to big end
                float t=Mathf.Clamp01((along-.250f)/(3.195f-.500f));
                q.x+=Mathf.Sign(p.x)*.090f*(1-t*t*(3-2*t));
            }
            // Extend the same gunmetal gudgeon pin through the new small end.
            if(part.StartsWith("crosshead_piston_"))
            {
                if(Mathf.Abs(p.x)>=1.040f && vertices[i].y*vertices[i].y+vertices[i].z*vertices[i].z<.070f*.070f)
                    q.x+=Mathf.Sign(p.x)*.092f;
            }
            // The expansion-link foot pin ended at 1.240 m, exactly on the
            // eccentric rod eye's outer face. Move its cap and bevel 16 mm
            // proud; leave the pin centre, trunnions and motion unchanged.
            if(part.StartsWith("expansion_link_")&&Mathf.Abs(p.x)>=1.235f)
                q.x+=Mathf.Sign(p.x)*.016f;
            if((q-p).sqrMagnitude>1e-12f){vertices[i]=mf.transform.InverseTransformPoint(q);changed++;}
        }
        int removed=0;
        // Remove only the two requested ignition plaque faces. Its unused atlas
        // cell stays intact so every other instrument/label keeps the same UVs.
        if(part=="cab_instrument_art")for(int sub=0;sub<mesh.subMeshCount;sub++)
        {
            var input=mesh.GetTriangles(sub);var keep=new List<int>();
            for(int i=0;i<input.Length;i+=3)
            {
                bool ignition=true;
                for(int j=0;j<3;j++)
                {
                    var p=mf.transform.TransformPoint(original.vertices[input[i+j]]);
                    ignition &= Mathf.Abs(p.x-.215f)<.0781f && Mathf.Abs(p.y-1.900f)<.0181f && Mathf.Abs(p.z+2.747f)<.001f;
                }
                if(ignition)removed++;else keep.AddRange(new[]{input[i],input[i+1],input[i+2]});
            }
            mesh.SetTriangles(keep,sub);
        }
        if(part=="cab_shell")for(int sub=0;sub<mesh.subMeshCount;sub++)
        {
            var input=mesh.GetTriangles(sub);var keep=new List<int>();
            for(int i=0;i<input.Length;i+=3)
            {
                bool rim=true;
                for(int j=0;j<3;j++){var p=mf.transform.TransformPoint(vertices[input[i+j]]);rim&=Mathf.Abs(p.x)<=.4471f&&p.z>=-4.0671f&&p.z<=-3.1829f&&p.y>=3.740f;}
                if(rim)removed++;else keep.AddRange(new[]{input[i],input[i+1],input[i+2]});
            }
            mesh.SetTriangles(keep,sub);
        }
        // Delete only the obsolete sight-ring/glowing-disc faces from the joined
        // fittings mesh. Retain all other vertices and UVs, including new controls.
        if(part=="cab_fittings")for(int sub=0;sub<mesh.subMeshCount;sub++)
        {
            var input=mesh.GetTriangles(sub);var keep=new List<int>();
            for(int i=0;i<input.Length;i+=3)
            {
                bool obsolete=true,seat=true,footrest=true,oldWaterFrame=true;
                for(int j=0;j<3;j++){
                    var p=mf.transform.TransformPoint(original.vertices[input[i+j]]);
                    obsolete &= Mathf.Abs(p.x)<=.1201f && p.y>=1.6799f && p.y<=1.9201f && p.z>=-2.7701f && p.z<=-2.7249f;
                    seat &= Mathf.Abs(p.x)>=.7899f && Mathf.Abs(p.x)<=1.2751f && p.y>=1.6999f && p.y<=2.4501f && p.z>=-3.5601f && p.z<=-3.1799f;
                    footrest &= Mathf.Abs(p.x)>=.8999f && Mathf.Abs(p.x)<=1.1001f && p.y>=1.6499f && p.y<=1.6701f && p.z>=-3.1001f && p.z<=-2.8999f;
                    oldWaterFrame &= IsOldWaterEnclosure100(p);
                }
                if(obsolete||seat||footrest||oldWaterFrame)removed++;else keep.AddRange(new[]{input[i],input[i+1],input[i+2]});
            }
            mesh.SetTriangles(keep,sub);
        }
        int smoothed=part=="boiler"?PolishNoseNormals(mesh,mf):0;
        if(part.StartsWith("connecting_rod_"))
        {
            var normals=mesh.normals;
            for(int i=0;i<normals.Length;i++)
            {
                float t=Mathf.Clamp01((original.vertices[i].y-.250f)/(3.195f-.500f));
                float slope=-Mathf.Sign(original.vertices[i].x)*.090f*6*t*(1-t)/(3.195f-.500f);
                var n=normals[i];n.y-=slope*n.x;normals[i]=n.normalized;
            }
            mesh.normals=normals;
        }
        if(changed==0&&removed==0&&smoothed==0){Object.DestroyImmediate(mesh);return;}
        mesh.vertices=vertices;mesh.RecalculateBounds();mesh.RecalculateTangents();
        mesh.name=original.name+"_model_polish";
        AssetDatabase.CreateAsset(mesh,AssetDatabase.GenerateUniqueAssetPath(Work+"/"+mesh.name+".asset"));mf.sharedMesh=mesh;
        Line("Model polish "+part+": "+changed+" vertices; "+removed+" redundant triangles removed; "+smoothed+" analytic nose normals; original UV coordinates retained");
    }
    static int PolishNoseNormals(Mesh mesh,MeshFilter mf)
    {
        // Analytic normals on the existing 300 x 725 mm elliptical door.
        // Averaging triangles around its 0.1 mm pole produced a radial pucker.
        // Preserve the silhouette, texture UVs, bands and backhead normals.
        var vertices=mesh.vertices;var normals=mesh.normals;int count=0;
        for(int i=0;i<vertices.Length;i++)
        {
            var p=mf.transform.TransformPoint(vertices[i]);float z=p.z-6.490f,y=p.y-2.617f;
            float surface=(p.x*p.x+y*y)/(.725f*.725f)+z*z/(.300f*.300f);
            if(z<=.0001f||Mathf.Abs(surface-1)>.002f)continue;
            var n=new Vector3(p.x/(.725f*.725f),y/(.725f*.725f),z/(.300f*.300f)).normalized;
            normals[i]=mf.transform.InverseTransformDirection(n).normalized;count++;
        }
        mesh.normals=normals;return count;
    }
    static Material PolishMaterial(string name)
    {
        string path=Work+"/Polish_"+name+".mat";var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
        if(!mat){mat=Object.Instantiate(FittingMaterial(name));mat.name="Polish_"+name;AssetDatabase.CreateAsset(mat,path);}return mat;
    }
    static Transform PolishBox(Transform parent,string name,Vector3 p,Vector3 size,string material="steel_dark")
    {
        var t=FittingBox(parent,name,p,size,material);t.GetComponent<Renderer>().sharedMaterial=PolishMaterial(material);return t;
    }
    static void PolishShaft(Transform parent,string name,Vector3 a,Vector3 b,float radius,string material="steel_dark")
    {
        var go=GameObject.CreatePrimitive(PrimitiveType.Cylinder);go.name=name;go.transform.SetParent(parent,false);
        go.transform.localPosition=(a+b)*.5f;go.transform.localRotation=Quaternion.FromToRotation(Vector3.up,(b-a).normalized);
        go.transform.localScale=new Vector3(radius*2,(b-a).magnitude*.5f,radius*2);
        Object.DestroyImmediate(go.GetComponent<Collider>());go.GetComponent<Renderer>().sharedMaterial=PolishMaterial(material);
    }
    static void DoorStop(Transform parent,string name,Vector3 center,Vector3 right,Vector3 up,float width,float height,float radius)
    {
        // Continuous rounded rebate follows all four corners; no corner light leaks.
        // A closed, single-sided rectangular section: each of its four faces has its own
        // vertices and explicit normals (flat across the face, smooth around the corners).
        // Sharing vertices between opposite windings made the normals cancel at the corners.
        const int arc=12; int n=4*(arc+1);
        Vector3 normal=Vector3.Cross(right,up);
        var loops=new Vector3[4][];var radial=new Vector3[n];
        for(int ring=0;ring<4;ring++)
        {
            loops[ring]=new Vector3[n];
            float inset=(ring%2==0?-.020f:.024f),r=radius-inset,hw=width*.5f-inset,hh=height*.5f-inset;
            for(int corner=0,k=0;corner<4;corner++)for(int j=0;j<=arc;j++,k++)
            {
                float a=(corner*90+j*90f/arc)*Mathf.Deg2Rad;
                float x=(corner==0||corner==3?1:-1)*(hw-r)+r*Mathf.Cos(a);
                float y=(corner<2?1:-1)*(hh-r)+r*Mathf.Sin(a);
                loops[ring][k]=center+right*x+up*y+normal*(ring<2?-.004f:.004f);
                radial[k]=(right*Mathf.Cos(a)+up*Mathf.Sin(a)).normalized;
            }
        }
        var vertices=new List<Vector3>();var normals=new List<Vector3>();var triangles=new List<int>();
        // rings: 0 outer/back, 1 inner/back, 2 outer/front, 3 inner/front
        foreach(var face in new[]{(0,1,-1),(2,3,1),(0,2,2),(1,3,-2)})
        {
            int start=vertices.Count;
            for(int s=0;s<2;s++)for(int k=0;k<n;k++)
            {
                vertices.Add(loops[s==0?face.Item1:face.Item2][k]);
                normals.Add(Mathf.Abs(face.Item3)==1?normal*face.Item3:radial[k]*Mathf.Sign(face.Item3));
            }
            for(int k=0;k<n;k++)
            {
                int k1=(k+1)%n,a=start+k,b=start+k1,c=start+n+k,d=start+n+k1;
                Vector3 want=normals[a];
                // Unity front faces: Cross(b-a,c-a) points along the face normal.
                bool flip=Vector3.Dot(Vector3.Cross(vertices[b]-vertices[a],vertices[c]-vertices[a]),want)<0;
                triangles.AddRange(flip?new[]{a,c,b,b,c,d}:new[]{a,b,c,b,d,c});
            }
        }
        var mesh=new Mesh{name=name};mesh.SetVertices(vertices);mesh.SetNormals(normals);mesh.SetTriangles(triangles,0);mesh.RecalculateBounds();
        AssetDatabase.CreateAsset(mesh,Work+"/"+name+".asset");var go=Child(parent,name,Vector3.zero).gameObject;
        go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterial=PolishMaterial("rubber");
    }
    static void BuildModelPolish(CarDef car,GameObject root,Transform body)
    {
        if(car.Tender)return;
        foreach(var mf in body.GetComponentsInChildren<MeshFilter>(true))PolishMesh(mf,mf.name);
        var detail=Child(root.transform,"5AT model polish",Vector3.zero);
        foreach(int side in new[]{-1,1})DoorStop(detail,"Side door rebate "+side,new Vector3(side*1.267f,2.1615f,-4.435f),Vector3.forward,Vector3.up,.610f,1.877f,.080f);
        DoorStop(detail,"Rear door rebate",new Vector3(0,2.349f,-5.006f),Vector3.right,Vector3.up,.660f,1.902f,.090f);
        BuildRoofGasket(detail);
        // A fixed mounting flange and two bearing cheeks join the backhead
        // to the existing whistle pivot. Cylinders retain the established
        // plain fitting material; no new atlas cells or control motion.
        var whistle=new Vector3(-.640f,3.420f,-2.790f);
        PolishShaft(detail,"Whistle backhead flange",new Vector3(-.640f,3.420f,-2.726f),new Vector3(-.640f,3.420f,-2.751f),.050f);
        foreach(int side in new[]{-1,1})
            PolishShaft(detail,"Whistle bearing cheek "+side,whistle+new Vector3(side*.041f,0,.047f),whistle+new Vector3(side*.041f,0,-.003f),.015f);
        PolishShaft(detail,"Whistle fixed pivot spindle",whistle-Vector3.right*.049f,whistle+Vector3.right*.049f,.014f);
        foreach(var row in new[]{("damper",.300f,1.640f),("blowdown",.560f,1.600f),("cylinder cocks",-.480f,1.760f)})
        {
            var p=new Vector3(row.Item2,row.Item3,-2.770f);
            PolishBox(detail,row.Item1+" mounting foot",p+new Vector3(0,0,.035f),new Vector3(.095f,.10f,.014f));
            foreach(int side in new[]{-1,1})PolishBox(detail,row.Item1+" bearing cheek "+side,p+new Vector3(side*.032f,0,.010f),new Vector3(.018f,.066f,.055f));
            PolishShaft(detail,row.Item1+" pivot spindle",p-Vector3.right*.050f,p+Vector3.right*.050f,.014f);
        }
        foreach(var row in new[]{("oil feed",-.170f,2.360f),("atomiser",.170f,2.360f),("feed pump",.650f,2.720f),("blower",.470f,3.080f)})
            PolishShaft(detail,row.Item1+" valve spindle",new Vector3(row.Item2,row.Item3,-2.795f),new Vector3(row.Item2,row.Item3,-2.825f),.013f,"brass");
        foreach(var row in new[]{("lubricator",0f),("generator",.260f),("compressor",-.260f)})
            PolishShaft(detail,row.Item1+" valve spindle",new Vector3(row.Item2,3.495f,-2.810f),new Vector3(row.Item2,3.530f,-2.810f),.013f,"brass");
        Line("Model polish: continuous door rebates, fixed lever bearings and connected valve spindles; textures paused");
    }
    static void BuildRoofGasket(Transform parent)
    {
        var v=new List<Vector3>();var tris=new List<int>();
        Action<float,float,float,float> strip=(x0,x1,z0,z1)=>
        {
            int steps=Mathf.Max(1,Mathf.CeilToInt((x1-x0)/.025f));
            for(int s=0;s<steps;s++)
            {
                float a=Mathf.Lerp(x0,x1,(float)s/steps),b=Mathf.Lerp(x0,x1,(float)(s+1)/steps);
                float radius=(1.3f*1.3f+.22f*.22f)/.44f;
                Func<float,float> roof=x=>3.79f-radius+Mathf.Sqrt(radius*radius-x*x);
                int n=v.Count;
                foreach(float h in new[]{-.018f,.029f})v.AddRange(new[]{new Vector3(a,roof(a)+h,z0),new Vector3(b,roof(b)+h,z0),new Vector3(b,roof(b)+h,z1),new Vector3(a,roof(a)+h,z1)});
                var faces=new List<int>{0,1,2,0,2,3,4,6,5,4,7,6,0,5,1,0,4,5,3,6,7,3,2,6};
                if(s==0)faces.AddRange(new[]{0,7,4,0,3,7});
                if(s==steps-1)faces.AddRange(new[]{1,6,2,1,5,6});
                foreach(var t in faces)tris.Add(n+t);
            }
        };
        strip(-.444f,.444f,-4.064f,-4.048f);strip(-.444f,.444f,-3.202f,-3.186f);
        strip(-.444f,-.428f,-4.048f,-3.202f);strip(.428f,.444f,-4.048f,-3.202f);
        var mesh=new Mesh{name="Roof hatch gasket"};mesh.SetVertices(v);mesh.SetTriangles(tris,0);mesh.RecalculateNormals();mesh.RecalculateBounds();
        AssetDatabase.CreateAsset(mesh,Work+"/Roof_hatch_gasket.asset");var go=Child(parent,mesh.name,Vector3.zero).gameObject;
        go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterial=PolishMaterial("rubber");
    }
    static void BuildModelPolishColliders(CarDef car,Transform root)
    {
        if(car.Tender)return;
        // Broad stationary envelopes protect the swept motion without per-frame
        // concave mesh cooking or creating a solid box across the cab aisle.
        foreach(string category in new[]{"[walkable]","[items]"})
        {
            var parent=root.Find("[colliders]/"+category);
            foreach(int side in new[]{-1,1})
            {
                // The former envelope extended back to z=-3.71 at y=1.76,
                // 360 mm ABOVE the cab deck. Split at the cab/backhead front:
                // retain the original front protection, keep the rear part
                // below the real floor. Actual wheelwell collision stays intact.
                var g=Child(parent,"Running gear guard "+side,new Vector3(side*.975f,.90f,1.735f));
                var c=g.gameObject.AddComponent<BoxCollider>();c.size=new Vector3(.760f,1.72f,8.93f);
                var rear=Child(parent,"Running gear guard "+side+" under cab",new Vector3(side*.975f,.70f,-3.22f));
                rear.gameObject.AddComponent<BoxCollider>().size=new Vector3(.760f,1.32f,.98f);
                // These broad invisible envelopes stop walking into moving rods,
                // but must not intercept the native cap-opening grab ray. The
                // oil-can refill ray independently targets Interactable only.
                if(category=="[items]"){
                    Add(g.gameObject,"CCL.Types.Proxies.GrabberRaycastPassThroughProxy");
                    Add(rear.gameObject,"CCL.Types.Proxies.GrabberRaycastPassThroughProxy");
                }
            }
        }
    }
}
