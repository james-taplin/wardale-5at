// Cosmetic frame/rigging geometry. No UVs, new rigidbodies or physics tuning.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    class UFrameMesh
    {
        readonly List<Vector3> vertices=new List<Vector3>(),normals=new List<Vector3>();
        readonly List<int> indices=new List<int>();
        void Face(Vector3 a,Vector3 b,Vector3 c,Vector3 d,Vector3 outward)
        {
            if(Vector3.Dot(Vector3.Cross(b-a,c-a),outward)<0){var swap=b;b=d;d=swap;}
            int k=vertices.Count;var n=Vector3.Cross(b-a,c-a).normalized;
            vertices.AddRange(new[]{a,b,c,d});normals.AddRange(new[]{n,n,n,n});indices.AddRange(new[]{k,k+1,k+2,k,k+2,k+3});
        }
        void Triangle(Vector3 a,Vector3 b,Vector3 c,Vector3 outward)
        {
            if(Vector3.Dot(Vector3.Cross(b-a,c-a),outward)<0){var swap=b;b=c;c=swap;}
            int k=vertices.Count;vertices.AddRange(new[]{a,b,c});normals.AddRange(new[]{outward.normalized,outward.normalized,outward.normalized});indices.AddRange(new[]{k,k+1,k+2});
        }
        public void Box(Vector3 p,Vector3 size)
        {
            Vector3 a=p-size*.5f,b=p+size*.5f;
            Face(new Vector3(a.x,a.y,a.z),new Vector3(a.x,b.y,a.z),new Vector3(a.x,b.y,b.z),new Vector3(a.x,a.y,b.z),Vector3.left);
            Face(new Vector3(b.x,a.y,a.z),new Vector3(b.x,b.y,a.z),new Vector3(b.x,b.y,b.z),new Vector3(b.x,a.y,b.z),Vector3.right);
            Face(new Vector3(a.x,a.y,a.z),new Vector3(b.x,a.y,a.z),new Vector3(b.x,a.y,b.z),new Vector3(a.x,a.y,b.z),Vector3.down);
            Face(new Vector3(a.x,b.y,a.z),new Vector3(b.x,b.y,a.z),new Vector3(b.x,b.y,b.z),new Vector3(a.x,b.y,b.z),Vector3.up);
            Face(new Vector3(a.x,a.y,a.z),new Vector3(b.x,a.y,a.z),new Vector3(b.x,b.y,a.z),new Vector3(a.x,b.y,a.z),Vector3.back);
            Face(new Vector3(a.x,a.y,b.z),new Vector3(b.x,a.y,b.z),new Vector3(b.x,b.y,b.z),new Vector3(a.x,b.y,b.z),Vector3.forward);
        }
        public void Cylinder(Vector3 a,Vector3 b,float radius,int segments=10)
        {
            var axis=(b-a).normalized;var u=Vector3.Cross(axis,Mathf.Abs(axis.y)>.9f?Vector3.right:Vector3.up).normalized;var v=Vector3.Cross(axis,u);
            for(int i=0;i<segments;i++)
            {
                float t=i*2*Mathf.PI/segments,s=(i+1)*2*Mathf.PI/segments;
                var p=u*Mathf.Cos(t)+v*Mathf.Sin(t);var q=u*Mathf.Cos(s)+v*Mathf.Sin(s);
                Face(a+p*radius,a+q*radius,b+q*radius,b+p*radius,(p+q).normalized);
                Triangle(a,a+p*radius,a+q*radius,-axis);Triangle(b,b+p*radius,b+q*radius,axis);
            }
        }
        public void Strip(Vector3 a,Vector3 b,float width,float thickness)
        {
            var x=Vector3.right*width*.5f;var y=Vector3.up*thickness*.5f;
            Face(a-x-y,a+x-y,b+x-y,b-x-y,Vector3.down);Face(a-x+y,a+x+y,b+x+y,b-x+y,Vector3.up);
            Face(a-x-y,a-x+y,b-x+y,b-x-y,Vector3.left);Face(a+x-y,a+x+y,b+x+y,b+x-y,Vector3.right);
            Face(a-x-y,a+x-y,a+x+y,a-x+y,Vector3.back);Face(b-x-y,b+x-y,b+x+y,b-x+y,Vector3.forward);
        }
        public void ArcShoe(float xCenter,float width,float wheelZ,float wheelY,float rInner,float rOuter,float a0Degrees,float a1Degrees,int segments=8,float outerEdgeRadiusDelta=0)
        {
            float innerEdge=Mathf.Abs(xCenter)-width*.5f;
            Func<float,float,float,Vector3> p=(x,r,a)=>{r+=outerEdgeRadiusDelta*Mathf.Clamp01((Mathf.Abs(x)-innerEdge)/width);return new Vector3(x,wheelY+r*Mathf.Sin(a),wheelZ+r*Mathf.Cos(a));};
            float x0=xCenter-width*.5f,x1=xCenter+width*.5f;
            for(int i=0;i<segments;i++)
            {
                float a=Mathf.Lerp(a0Degrees,a1Degrees,(float)i/segments)*Mathf.Deg2Rad,b=Mathf.Lerp(a0Degrees,a1Degrees,(float)(i+1)/segments)*Mathf.Deg2Rad;
                var radial=new Vector3(0,Mathf.Sin((a+b)*.5f),Mathf.Cos((a+b)*.5f));
                Face(p(x0,rInner,a),p(x1,rInner,a),p(x1,rInner,b),p(x0,rInner,b),-radial);
                Face(p(x0,rOuter,a),p(x1,rOuter,a),p(x1,rOuter,b),p(x0,rOuter,b),radial);
                Face(p(x0,rInner,a),p(x0,rInner,b),p(x0,rOuter,b),p(x0,rOuter,a),Vector3.left);
                Face(p(x1,rInner,a),p(x1,rInner,b),p(x1,rOuter,b),p(x1,rOuter,a),Vector3.right);
                if(i==0)Face(p(x0,rInner,a),p(x0,rOuter,a),p(x1,rOuter,a),p(x1,rInner,a),new Vector3(0,-Mathf.Cos(a),Mathf.Sin(a)));
                if(i==segments-1)Face(p(x0,rInner,b),p(x0,rOuter,b),p(x1,rOuter,b),p(x1,rInner,b),new Vector3(0,Mathf.Cos(b),-Mathf.Sin(b)));
            }
        }
        public Mesh Mesh(string name)
        {
            var m=new Mesh{name=name};m.SetVertices(vertices);m.SetNormals(normals);m.SetTriangles(indices,0);m.RecalculateBounds();return m;
        }
    }
    static Material UndercarriageMaterial()
    {
        string path=Work+"/5AT_underframe_matte.mat";var m=AssetDatabase.LoadAssetAtPath<Material>(path);if(m)return m;
        var shader=Shader.Find("5AT/Matte Underframe");if(!shader)throw new InvalidOperationException("Missing UV-free underframe shader");
        m=new Material(shader){name="5AT_underframe_matte"};m.SetColor("_Color",new Color(.070f,.073f,.069f));m.SetColor("_RustColor",new Color(.150f,.075f,.035f));
        m.SetFloat("_RustAmount",.50f);m.SetFloat("_GrainScale",180);m.SetFloat("_Metallic",.05f);m.SetFloat("_Glossiness",0);AssetDatabase.CreateAsset(m,path);return m;
    }
    static Transform SaveUnderFrameMesh(Transform parent,string name,Mesh mesh,Material material)
    {
        if(string.IsNullOrEmpty(mesh.name))mesh.name=name;
        AssetDatabase.CreateAsset(mesh,AssetDatabase.GenerateUniqueAssetPath(Work+"/"+mesh.name.Replace('/','_')+".asset"));
        var t=Child(parent,name,Vector3.zero);t.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;t.gameObject.AddComponent<MeshRenderer>().sharedMaterial=material;return t;
    }
    static void UnderFrameLods(Transform parent,string name,Func<int,Mesh> make)
    {
        var main=SaveUnderFrameMesh(parent,name,make(0),UndercarriageMaterial());var rows=new List<Renderer>{main.GetComponent<Renderer>()};
        for(int i=1;i<3;i++)rows.Add(SaveUnderFrameMesh(main,"Visual LOD"+i,make(i),UndercarriageMaterial()).GetComponent<Renderer>());
        var group=main.gameObject.AddComponent<LODGroup>();group.SetLODs(new[]{new LOD(.30f,new[]{rows[0]}),new LOD(.10f,new[]{rows[1]}),new LOD(.008f,new[]{rows[2]})});
        group.fadeMode=LODFadeMode.None;group.RecalculateBounds();Line(name+" triangles "+string.Join(" / ",rows.Select(MeshTriangles))+"; shared matte material; no UV channels");
    }
    static void LeafPack(UFrameMesh p,float x,float z,float y,float length,int lod,bool bogie=false)
    {
        int leaves=lod==0?5:lod==1?3:1,segments=lod==0?4:3;
        for(int leaf=0;leaf<leaves;leaf++)
        {
            float len=length-leaf*.105f,cy=y-leaf*.011f;
            for(int j=0;j<segments;j++)
            {
                float a=-len*.5f+len*j/segments,b=-len*.5f+len*(j+1)/segments;
                float ya=cy+.065f*Mathf.Pow(a/(length*.5f),2),yb=cy+.065f*Mathf.Pow(b/(length*.5f),2);
                p.Strip(new Vector3(x,ya,z+a),new Vector3(x,yb,z+b),.105f,.009f);
            }
        }
        // Centre saddle joins the existing axlebox underside; end straps seat
        // in the frame plates. Dimensions are restrained visual estimates.
        p.Box(new Vector3(x,y+(bogie?.025f:.089f),z),new Vector3(bogie?.16f:.11f,bogie?.090f:.17f,.15f));
        foreach(int end in new[]{-1,1})
        {
            p.Cylinder(new Vector3(x,y+.065f,z+end*length*.44f),new Vector3(x,y+.235f,z+end*length*.44f),.017f,lod==2?6:8);
            p.Box(new Vector3(Mathf.Sign(x)*(bogie?.400f:.543f),y+.235f,z+end*length*.44f),new Vector3(bogie?.11f:.08f,bogie?.10f:.07f,.09f));
        }
        if(lod<2)p.Box(new Vector3(x,y-.019f,z),new Vector3(.123f,.032f,.092f));
    }
    static Mesh MainFrameInfill(int lod)
    {
        var p=new UFrameMesh();
        // Retain the existing 35 mm frame plates and stretcher webs; add
        // substantial flanges and end-seat blocks rather than a second frame.
        foreach(float z in new[]{-1.300f,1.150f,3.300f})
        {
            foreach(float y in new[]{.900f,1.500f})p.Box(new Vector3(0,y,z),new Vector3(1.14f,.034f,.22f));
            foreach(int side in new[]{-1,1})p.Box(new Vector3(side*.544f,1.20f,z),new Vector3(.080f,.52f,.12f));
        }
        // The design describes a sliding boiler bearer just ahead of the
        // driving axle, tied to the frames and the barrel's lower surface.
        p.Box(new Vector3(0,1.548f,.450f),new Vector3(1.16f,.180f,.220f));
        p.Box(new Vector3(0,1.445f,.450f),new Vector3(1.12f,.050f,.320f));
        foreach(int side in new[]{-1,1})p.Box(new Vector3(side*.552f,1.51f,.450f),new Vector3(.085f,.23f,.26f));
        // Heavy but compact smokebox/cylinder saddle support above the bogie.
        p.Box(new Vector3(0,1.265f,4.450f),new Vector3(1.15f,.23f,.36f));
        foreach(int side in new[]{-1,1})p.Box(new Vector3(side*.466f,1.470f,4.450f),new Vector3(.15f,.39f,.36f));
        // Rear dragbox and cab bearer are behind the trailing-wheel sweep.
        p.Box(new Vector3(0,1.105f,-4.630f),new Vector3(1.14f,.38f,.67f));
        foreach(float z in new[]{-3.750f,-4.790f})
        {
            p.Box(new Vector3(0,1.349f,z),new Vector3(2.38f,.036f,.18f));
            p.Box(new Vector3(0,1.2685f,z),new Vector3(2.30f,.128f,.036f));
            p.Box(new Vector3(0,1.188f,z),new Vector3(2.30f,.036f,.18f));
        }
        foreach(int side in new[]{-1,1})foreach(float z in new[]{2.134f,0f,-2.578f})
        {
            p.Box(new Vector3(side*.614f,.677f,z),new Vector3(.048f,.065f,.420f));
            p.Box(new Vector3(side*.635f,.91f,z+.174f),new Vector3(.028f,.270f,.042f));
            LeafPack(p,side*.515f,z,.630f,.920f,lod);
            if(lod<2)foreach(int end in new[]{-1,1})p.Cylinder(new Vector3(side*.586f,.677f,z+end*.163f),new Vector3(side*.639f,.677f,z+end*.163f),.018f,8);
        }
        // Short equalising links remain within the plate frames and below
        // the axle/rod sweep; no extra mass or suspension is simulated.
        foreach(int side in new[]{-1,1})foreach(var ends in new[]{new[]{.405f,1.729f},new[]{-2.173f,-.405f}})
            p.Cylinder(new Vector3(side*.515f,.759f,ends[0]),new Vector3(side*.515f,.759f,ends[1]),.025f,lod==2?6:8);
        return p.Mesh("5AT mainframe infill LOD"+lod);
    }
    static Mesh LeadingFrameInfill(int lod)
    {
        var p=new UFrameMesh();
        foreach(float z in new[]{-1.160f,1.160f})foreach(float y in new[]{.595f,.820f})p.Box(new Vector3(0,y,z),new Vector3(.875f,.032f,.14f));
        foreach(int side in new[]{-1,1})foreach(float z in new[]{-.9525f,.9525f})
        {
            p.Box(new Vector3(side*.536f,.337f,z),new Vector3(.210f,.045f,.31f));
            // Shallow inboard packs join the axlebox floor and plate frame.
            LeafPack(p,side*.365f,z,.280f,.630f,lod,true);
        }
        return p.Mesh("5AT leading frame infill LOD"+lod);
    }
    static bool OldBrakeTriangle(string part,Vector3[] p,Transform root,Transform bogie)
    {
        if(part.StartsWith("chassis_"))
        {
            foreach(float axle in new[]{2.134f,0f,-2.578f})foreach(int end in new[]{-1,1})
                if(p.All(v=>Mathf.Abs(v.x)>=.6115f && Mathf.Abs(v.x)<=.819f && v.y>=.560f && v.y<=1.451f && end*(v.z-axle)>=.875f && end*(v.z-axle)<=1.101f))return true;
        }
        if(part.StartsWith("leading_bogie_frame_"))return p.All(v=>Mathf.Abs(v.x)>=.688f && Mathf.Abs(v.x)<=.816f);
        if(part.StartsWith("tender_bogie_"))
        {
            var q=p.Select(v=>bogie.InverseTransformPoint(root.TransformPoint(v))).ToArray();
            foreach(int end in new[]{-1,1})
            {
                float z=end*(.9225f-.600f);
                if(q.All(v=>Mathf.Abs(v.x)>=.699f && Mathf.Abs(v.x)<=.813f && v.y>=.400f && v.y<=.862f && Mathf.Abs(v.z-z)<.100f))return true;
                float tie=end*(.9225f-.585f);
                if(q.All(v=>Mathf.Abs(v.x)<=.802f && v.y>=.453f && v.y<=.517f && Mathf.Abs(v.z-tie)<.033f))return true;
            }
        }
        return false;
    }
    static void ApplyUnderFrameVisualMesh(MeshFilter mf,string part,Transform root)
    {
        bool bogie=part.StartsWith("leading_bogie_frame_")||part=="leading_bogie_centre"||part.StartsWith("tender_bogie_");
        if(!bogie && part!="chassis_R"&&part!="chassis_L")return;
        var original=mf.sharedMesh;var mesh=Object.Instantiate(original);mesh.name=original.name+"_underframe";
        var bogieFrame=part.StartsWith("tender_bogie_")?root.GetComponentsInChildren<MeshFilter>(true).First(m=>m.name==part).transform.parent:null;
        var world=original.vertices.Select(v=>root.InverseTransformPoint(mf.transform.TransformPoint(v))).ToArray();
        var structure=new List<int>();int removed=0;var keep=new List<int[]>();
        for(int sub=0;sub<mesh.subMeshCount;sub++)
        {
            var ts=mesh.GetTriangles(sub);var remain=new List<int>();
            for(int i=0;i<ts.Length;i+=3)
            {
                var face=new[]{world[ts[i]],world[ts[i+1]],world[ts[i+2]]};
                if(OldBrakeTriangle(part,face,root,bogieFrame)){removed++;continue;}
                bool dark=bogie || face.All(v=>Mathf.Abs(v.x)<=.680f && v.z<6.599f) ||
                    face.All(v=>v.z>=2.469f && v.z<=2.561f && v.y>=1.244f && Mathf.Abs(v.x)>=.699f && Mathf.Abs(v.x)<=1.031f);
                if(dark)structure.AddRange(new[]{ts[i],ts[i+1],ts[i+2]});else remain.AddRange(new[]{ts[i],ts[i+1],ts[i+2]});
            }
            keep.Add(remain.ToArray());
        }
        var renderer=mf.GetComponent<MeshRenderer>();var old=renderer.sharedMaterials;
        if(bogie){mesh.subMeshCount=1;mesh.SetTriangles(structure,0);renderer.sharedMaterials=new[]{UndercarriageMaterial()};}
        else
        {
            mesh.subMeshCount=keep.Count+1;for(int i=0;i<keep.Count;i++)mesh.SetTriangles(keep[i],i);mesh.SetTriangles(structure,keep.Count);
            renderer.sharedMaterials=old.Concat(new[]{UndercarriageMaterial()}).ToArray();
        }
        mesh.RecalculateBounds();AssetDatabase.CreateAsset(mesh,AssetDatabase.GenerateUniqueAssetPath(Work+"/"+mesh.name+".asset"));mf.sharedMesh=mesh;
        Line("Underframe "+part+": remove "+removed+" baked brake triangles; "+structure.Count/3+" fixed frame triangles use UV-free matte material; all original vertices/UVs retained");
    }
    static void BuildUndercarriage(CarDef car,GameObject root)
    {
        Section(car.Name+": undercarriage presentation");
        foreach(var mf in root.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name=="chassis_R"||m.name=="chassis_L"||m.name.StartsWith("leading_bogie_")||m.name.StartsWith("tender_bogie_")).ToArray())
            ApplyUnderFrameVisualMesh(mf,mf.name,root.transform);
        if(!car.Tender)
        {
            UnderFrameLods(root.transform,"5AT mainframe additions",MainFrameInfill);
            UnderFrameLods(root.transform.Find("BogieF/bogie_car"),"5AT leading frame additions",LeadingFrameInfill);
        }
        BuildUndercarriageBrakes(car,root);
    }
}
