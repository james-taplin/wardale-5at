using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types.Proxies.Customization;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static Bounds GadgetBox(Vector3 lo,Vector3 hi)=>new Bounds((lo+hi)*.5f,hi-lo);

    // Clip real visible triangles, never fit a floating rectangle to their bounds.
    static List<Vector3> GadgetClip(List<Vector3> input,int axis,float edge,bool above)
    {
        var output=new List<Vector3>();
        for(int i=0;i<input.Count;i++)
        {
            Vector3 a=input[i],b=input[(i+1)%input.Count];
            float da=(a[axis]-edge)*(above?1:-1),db=(b[axis]-edge)*(above?1:-1);
            bool ina=da>=0,inb=db>=0;
            if(ina)output.Add(a);
            if(ina!=inb)output.Add(Vector3.LerpUnclamped(a,b,da/(da-db)));
        }
        return output;
    }

    static List<List<Vector3>> GadgetSubtract(List<Vector3> polygon,Bounds box)
    {
        var outside=new List<List<Vector3>>();var remaining=polygon;
        for(int axis=0;axis<3&&remaining.Count>=3;axis++)foreach(bool above in new[]{true,false})
        {
            float edge=above?box.min[axis]:box.max[axis];
            var piece=GadgetClip(remaining,axis,edge,!above);if(piece.Count>=3)outside.Add(piece);
            remaining=GadgetClip(remaining,axis,edge,above);
        }
        return outside;
    }

    static MeshFilter GadgetSurface(Transform holder,MeshFilter source,string name,Bounds region,
        Func<Vector3,bool> facing,List<Bounds> exclusions,StringBuilder evidence,bool allowEmpty=false)
    {
        var mesh=source.sharedMesh;var input=mesh.vertices;
        var vertices=new List<Vector3>();var triangles=new List<int>();
        var renderer=source.GetComponent<MeshRenderer>();
        for(int sub=0;sub<mesh.subMeshCount;sub++)
        {
            var material=renderer&&sub<renderer.sharedMaterials.Length?renderer.sharedMaterials[sub]:null;
            if(material&&(material.name.ToLowerInvariant().Contains("glass")||material.renderQueue>=3000))continue;
            var indices=mesh.GetTriangles(sub);
            for(int i=0;i<indices.Length;i+=3)
            {
                var polygon=new List<Vector3>();
                for(int j=0;j<3;j++)polygon.Add(holder.InverseTransformPoint(source.transform.TransformPoint(input[indices[i+j]])));
                var normal=Vector3.Cross(polygon[1]-polygon[0],polygon[2]-polygon[0]).normalized;
                if(!facing(normal))continue;
                for(int axis=0;axis<3;axis++)
                {
                    polygon=GadgetClip(polygon,axis,region.min[axis],true);
                    polygon=GadgetClip(polygon,axis,region.max[axis],false);
                }
                if(polygon.Count<3)continue;
                var pieces=new List<List<Vector3>>{polygon};
                foreach(var exclusion in exclusions)pieces=pieces.SelectMany(p=>GadgetSubtract(p,exclusion)).ToList();
                foreach(var piece in pieces)for(int j=1;j+1<piece.Count;j++)
                {
                    if(Vector3.Cross(piece[j]-piece[0],piece[j+1]-piece[0]).sqrMagnitude<1e-12f)continue;
                    int start=vertices.Count;vertices.AddRange(new[]{piece[0],piece[j],piece[j+1]});triangles.AddRange(new[]{start,start+1,start+2});
                }
            }
        }
        if(triangles.Count==0){if(allowEmpty){evidence.AppendLine("SKIP "+name+": no exact planar faces");return null;}throw new Exception("No visible mounting triangles: "+name);}
        var patch=new Mesh{name="Gadget surface "+name};patch.SetVertices(vertices);patch.SetTriangles(triangles,0);patch.RecalculateNormals();patch.RecalculateBounds();
        // The shell contains a separate inner liner in front of some wall
        // faces. Reject hidden layers and sub-millimetre clipping slivers using
        // the same PhysX mesh cooking/ray test used by native gadget placement.
        var probe=new GameObject("Temporary mounting surface probe");probe.transform.SetPositionAndRotation(holder.position,holder.rotation);
        try
        {
            var collider=probe.AddComponent<MeshCollider>();
            for(int pass=0;pass<3;pass++)
            {
                collider.sharedMesh=null;collider.sharedMesh=patch;var kept=new List<int>();int removed=0;
                for(int i=0;i<triangles.Count;i+=3)
                {
                    Vector3 a=vertices[triangles[i]],b=vertices[triangles[i+1]],c=vertices[triangles[i+2]];
                    var cross=Vector3.Cross(b-a,c-a);float longest=Mathf.Max((b-a).magnitude,Mathf.Max((c-a).magnitude,(c-b).magnitude));
                    var n=probe.transform.TransformDirection(cross.normalized);var center=probe.transform.TransformPoint((a+b+c)/3);
                    bool visible=cross.magnitude/longest>.0005f&&collider.Raycast(new Ray(center+n*.02f,-n),out var hit,.03f)&&Mathf.Abs(hit.distance-.02f)<.0001f;
                    if(visible)kept.AddRange(new[]{triangles[i],triangles[i+1],triangles[i+2]});else removed++;
                }
                if(removed==0)break;triangles=kept;patch.SetTriangles(triangles,0);
                evidence.AppendLine(name+": removed "+removed+" hidden or sub-millimetre faces (pass "+pass+")");
            }
        }
        finally{Object.DestroyImmediate(probe);}
        if(triangles.Count==0){if(allowEmpty){Object.DestroyImmediate(patch);evidence.AppendLine("SKIP "+name+": no exposed planar faces");return null;}throw new Exception("No exposed mounting faces: "+name);}
        patch.RecalculateBounds();
        AssetDatabase.CreateAsset(patch,Work+"/Gadget_"+name.Replace(' ','_')+".asset");
        var filter=Child(holder,name,Vector3.zero).gameObject.AddComponent<MeshFilter>();filter.sharedMesh=patch;
        evidence.AppendLine(name+": "+triangles.Count/3+" triangles; bounds "+patch.bounds);
        return filter;
    }

    static void BuildExteriorGadgetSupport()
    {
        Section("Flat exterior gadget mounting surfaces");var evidence=new StringBuilder();
        foreach(var car in new[]{Loco,Tender})
        {
            string path=car.Folder+"/"+car.Id+"_template.prefab";var root=PrefabUtility.LoadPrefabContents(path);
            try
            {
                var holder=root.transform.Find("[Gadget mounting surfaces]")??Child(root.transform,"[Gadget mounting surfaces]",Vector3.zero);
                var patches=new List<MeshFilter>();var proxy=root.GetComponent<CustomizationPlacementMeshesProxy>();
                if(proxy)patches.AddRange(proxy.collisionMeshes);else{proxy=root.AddComponent<CustomizationPlacementMeshesProxy>();proxy.generateFromTrainInteriorCols=false;}
                Action<MeshFilter,string,Bounds,Func<Vector3,bool>,List<Bounds>> add=(source,name,region,facing,exclude)=>
                {
                    var patch=GadgetSurface(holder,source,"Exterior "+name,region,facing,exclude,evidence,true);if(patch)patches.Add(patch);
                };
                if(!car.Tender)
                {
                    var filters=root.GetComponentsInChildren<MeshFilter>(true);
                    var shell=filters.Single(m=>m.name=="cab_shell");var boiler=filters.Single(m=>m.name=="boiler");
                    var fairing=filters.Single(m=>m.name=="fairing_valance");var deflectors=filters.Single(m=>m.name=="smoke_deflectors");
                    foreach(int side in new[]{-1,1})
                    {
                        Func<float,float,float> low=(a,b)=>side<0?-b:a,high=(a,b)=>side<0?-a:b;
                        var exclusions=new List<Bounds>{GadgetBox(new Vector3(-2,2.065f,-5.1f),new Vector3(2,2.155f,-1.8f)),
                            GadgetBox(new Vector3(-2,1.25f,-4.94f),new Vector3(2,2.51f,-4.80f)),
                            GadgetBox(new Vector3(-2,1.25f,-4.11f),new Vector3(2,2.51f,-3.97f)),
                            GadgetBox(new Vector3(-2,1.72f,-3.65f),new Vector3(2,2.20f,-2.45f))};
                        add(shell,"cab side "+side,GadgetBox(new Vector3(low(1.299f,1.301f),1.5f,-4.99f),new Vector3(high(1.299f,1.301f),3.55f,-1.91f)),n=>n.x*side>.999999f,exclusions);
                        add(boiler,"firebox side "+side,GadgetBox(new Vector3(low(.899f,.901f),2.28f,-1.70f),new Vector3(high(.899f,.901f),2.84f,-.20f)),n=>n.x*side>.999999f,new List<Bounds>());
                        add(fairing,"running board "+side,GadgetBox(new Vector3(low(1.04f,1.22f),2.214f,-2.55f),new Vector3(high(1.04f,1.22f),2.216f,1.5f)),n=>n.y>.999999f,new List<Bounds>());
                        add(fairing,"valance side "+side,GadgetBox(new Vector3(low(1.299f,1.307f),2.025f,-2.65f),new Vector3(high(1.299f,1.307f),2.151f,3.25f)),n=>n.x*side>.999999f,new List<Bounds>());
                        add(deflectors,"lower deflector "+side,GadgetBox(new Vector3(low(1.187f,1.189f),2.05f,3.95f),new Vector3(high(1.187f,1.189f),2.43f,6.80f)),n=>n.x*side>.999999f,new List<Bounds>());
                    }
                    add(shell,"cab rear",GadgetBox(new Vector3(-1.27f,1.5f,-5.001f),new Vector3(1.27f,3.55f,-4.999f)),n=>n.z<-.999999f,new List<Bounds>());
                    add(fairing,"front panel",GadgetBox(new Vector3(-.70f,1.30f,6.742f),new Vector3(.70f,1.55f,6.770f)),n=>n.z>.999999f,new List<Bounds>());
                }
                else
                {
                    var body=root.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="tender_body");
                    Func<float,float> z=u=>u-Tender.Origin.z;
                    foreach(int side in new[]{-1,1})
                    {
                        var exclusions=new List<Bounds>{GadgetBox(new Vector3(-2,1.36f,z(-6.29f)),new Vector3(2,1.77f,z(-5.51f))),
                            GadgetBox(new Vector3(-2,.25f,z(-9.52f)),new Vector3(2,1.08f,z(-8.60f))),
                            GadgetBox(new Vector3(-2,2.03f,z(-14.2f)),new Vector3(2,2.16f,z(-5.4f))),
                            GadgetBox(new Vector3(-2,.4f,z(-14.12f)),new Vector3(2,3.35f,z(-13.47f)))};
                        add(body,"tender side "+side,GadgetBox(new Vector3(side<0?-1.301f:1.299f,.3f,z(-14.15f)),new Vector3(side<0?-1.299f:1.301f,3.70f,z(-5.48f))),n=>n.x*side>.999999f,exclusions);
                    }
                    var topExclusions=new List<Bounds>();
                    foreach(var item in new[]{new Vector3(0,.39f,-6.65f),new Vector3(.65f,.18f,-6.90f),new Vector3(-.65f,.18f,-6.90f),new Vector3(0,.18f,-10.70f)})
                        topExclusions.Add(GadgetBox(new Vector3(item.x-item.y,3.6f,z(item.z)-item.y),new Vector3(item.x+item.y,4.1f,z(item.z)+item.y)));
                    topExclusions.Add(GadgetBox(new Vector3(-.20f,3.6f,z(-9.56f)),new Vector3(.20f,4.1f,z(-9.04f))));
                    add(body,"tender crown",GadgetBox(new Vector3(-.94f,3.735f,z(-11.10f)),new Vector3(.94f,3.737f,z(-6.25f))),n=>n.y>.999999f,topExclusions);
                    var deckExclusions=new List<Bounds>{GadgetBox(new Vector3(-1.20f,2.9f,z(-13.76f)),new Vector3(.46f,3.3f,z(-12.34f))),
                        GadgetBox(new Vector3(.54f,2.9f,z(-14.20f)),new Vector3(1.1f,3.1f,z(-13.63f)))};
                    add(body,"tender rear deck",GadgetBox(new Vector3(-.94f,3.002f,z(-14.15f)),new Vector3(.94f,3.004f,z(-12.34f))),n=>n.y>.999999f,deckExclusions);
                    add(body,"tender walkway",GadgetBox(new Vector3(.57f,3.014f,z(-14.17f)),new Vector3(.97f,3.016f,z(-13.67f))),n=>n.y>.999999f,new List<Bounds>());
                    add(body,"tender rear panel",GadgetBox(new Vector3(-.90f,1.88f,z(-14.229f)),new Vector3(.90f,2.78f,z(-14.227f))),n=>n.z<-.999999f,new List<Bounds>());
                    add(body,"tender front panels",GadgetBox(new Vector3(-1.10f,1.85f,z(-5.173f)),new Vector3(1.10f,3.30f,z(-5.171f))),n=>n.z>.999999f,new List<Bounds>());
                    // Targeted cubby repair: expose its real inward-facing
                    // walls and chequer floor without altering exterior patches.
                    var cubby=root.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="tender_vestibule_fittings");
                    foreach(int side in new[]{-1,1})
                    {
                        var clearances=new List<Bounds>();
                        if(side<0)clearances.Add(GadgetBox(new Vector3(-.5f,1.43f,z(-6.04f)),new Vector3(.5f,3.80f,z(-5.44f))));
                        else clearances.Add(GadgetBox(new Vector3(-.5f,1.43f,z(-6.04f)),new Vector3(.5f,2.40f,z(-5.65f))));
                        var patch=GadgetSurface(holder,body,"Cubby side "+side,GadgetBox(new Vector3(side<0?-.421f:.419f,1.46f,z(-6.04f)),new Vector3(side<0?-.419f:.421f,3.65f,z(-5.25f))),n=>n.x*side<-.999999f,clearances,evidence);
                        patches.Add(patch);
                    }
                    var backClearances=new List<Bounds>{GadgetBox(new Vector3(-.43f,1.94f,z(-6.15f)),new Vector3(-.09f,2.36f,z(-6.0f))),
                        GadgetBox(new Vector3(.06f,1.43f,z(-6.15f)),new Vector3(.40f,2.41f,z(-6.0f))),
                        GadgetBox(new Vector3(-.17f,2.57f,z(-6.15f)),new Vector3(.17f,2.93f,z(-6.0f))),
                        GadgetBox(new Vector3(-.20f,3.08f,z(-6.15f)),new Vector3(.20f,3.28f,z(-6.0f)))};
                    patches.Add(GadgetSurface(holder,body,"Cubby back wall",GadgetBox(new Vector3(-.40f,1.46f,z(-6.101f)),new Vector3(.40f,3.65f,z(-6.099f))),n=>n.z>.999999f,backClearances,evidence));
                    var floorClearances=new List<Bounds>{GadgetBox(new Vector3(-.27f,1.3f,z(-6.15f)),new Vector3(.27f,1.5f,z(-5.15f))),
                        GadgetBox(new Vector3(-.5f,1.3f,z(-6.04f)),new Vector3(-.29f,1.5f,z(-5.44f))),
                        GadgetBox(new Vector3(.06f,1.3f,z(-6.04f)),new Vector3(.40f,1.5f,z(-5.65f)))};
                    patches.Add(GadgetSurface(holder,cubby,"Cubby floor edges",GadgetBox(new Vector3(-.40f,1.404f,z(-6.04f)),new Vector3(.40f,1.406f,z(-5.25f))),n=>n.y>.999999f,floorClearances,evidence));
                    var custom=root.AddComponent<TrainCarCustomizationProxy>();custom.electronicsFuseID="fiveATLightFuse.POWER";
                    custom.Ports=new TrainCarCustomizationProxy.STDPortDefinition[0];custom.OnValidate();
                }
                proxy.collisionMeshes=patches.ToArray();proxy.drillDisableMeshes=new MeshFilter[0];proxy.generateFromTrainInteriorCols=false;
                evidence.AppendLine(car.Id+": "+patches.Count+" total mounting regions; flat exterior only; unchanged cab regions retained.");
                PrefabUtility.SaveAsPrefabAsset(root,path);AssetDatabase.SaveAssets();
            }
            finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        File.WriteAllText(Path.Combine(outDir,"exterior-gadget-scan.txt"),evidence.ToString());Line(evidence.ToString());
    }

    static void BuildGadgetSupport()
    {
        Section("Native cab gadget support");
        string path=Loco.Folder+"/"+Loco.Id+"_template.prefab";
        var root=PrefabUtility.LoadPrefabContents(path);
        var cab=PrefabUtility.LoadPrefabContents(Loco.Folder+"/"+Loco.Id+"_interior.prefab");
        var evidence=new StringBuilder();
        try
        {
            var shell=root.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="cab_shell");
            var boiler=root.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="boiler");
            var holder=Child(root.transform,"[Gadget mounting surfaces]",Vector3.zero);
            var patches=new List<MeshFilter>();
            foreach(int side in new[]{-1,1})
            {
                float lo=side<0?-1.295f:1.235f,hi=side<0?-1.235f:1.295f;
                var exclusions=new List<Bounds>();
                if(side<0)exclusions.Add(GadgetBox(new Vector3(-1.4f,2.19f,-4.20f),new Vector3(-1.1f,2.53f,-3.50f)));
                patches.Add(GadgetSurface(holder,shell,"Side wall "+side,GadgetBox(new Vector3(lo,1.50f,-4.99f),new Vector3(hi,3.56f,-2.77f)),n=>n.x*side<-.75f,exclusions,evidence));
                // Real curved splasher top and inward-facing sides. No floor or
                // broad invisible running-gear guard participates in placement.
                float xlo=side<0?-1.025f:.605f,xhi=side<0?-.605f:1.025f;
                patches.Add(GadgetSurface(holder,shell,"Wheelwell "+side,GadgetBox(new Vector3(xlo,1.425f,-3.56f),new Vector3(xhi,2.05f,-2.70f)),n=>n.y>.15f||n.x*side<-.75f,new List<Bounds>(),evidence));
                var rearExclusions=new List<Bounds>{GadgetBox(new Vector3(-1.22f,2.43f,-5.1f),new Vector3(-.51f,3.25f,-4.8f)),
                    GadgetBox(new Vector3(.53f,1.45f,-5.1f),new Vector3(1.22f,2.59f,-4.8f)),
                    GadgetBox(new Vector3(.52f,3.04f,-5.1f),new Vector3(1.23f,3.28f,-4.8f))};
                patches.Add(GadgetSurface(holder,shell,"Rear wall "+side,GadgetBox(new Vector3(side<0?-1.27f:.37f,1.50f,-4.99f),new Vector3(side<0?-.37f:1.27f,3.56f,-4.95f)),n=>n.z>.75f,rearExclusions,evidence));
            }
            // Project each individual control/indicator footprint onto the
            // backhead, including margins for hands and modest control travel.
            var backheadExclusions=new List<Bounds>();
            var controls=cab.transform.Find("Controls");
            var fittings=cab.transform.Cast<Transform>().Where(t=>t.name.StartsWith("Indicator ")||t.name.Contains("fire viewing")||t.name.IndexOf("ancillar",StringComparison.OrdinalIgnoreCase)>=0).ToList();
            if(controls)fittings.AddRange(controls.Cast<Transform>());
            foreach(var fitting in fittings)
            {
                var renderers=fitting.GetComponentsInChildren<MeshRenderer>(true);if(renderers.Length==0)continue;
                var bounds=renderers[0].bounds;foreach(var r in renderers.Skip(1))bounds.Encapsulate(r.bounds);
                var joint=fitting.GetComponents<Component>().FirstOrDefault(c=>c&&c.GetType().GetField("jointAxis")!=null);
                if(joint)
                {
                    var axis=fitting.TransformDirection((Vector3)joint.GetType().GetField("jointAxis").GetValue(joint));
                    float low=(float)joint.GetType().GetField("jointLimitMin").GetValue(joint),high=(float)joint.GetType().GetField("jointLimitMax").GetValue(joint);
                    var initial=bounds;
                    for(int step=0;step<=24;step++)foreach(int x in new[]{-1,1})foreach(int y in new[]{-1,1})foreach(int z in new[]{-1,1})
                    {
                        var point=initial.center+Vector3.Scale(initial.extents,new Vector3(x,y,z));
                        var rotation=Quaternion.AngleAxis(Mathf.Lerp(low,high,step/24f),axis);
                        bounds.Encapsulate(fitting.position+rotation*(point-fitting.position));
                    }
                }
                if(bounds.center.z< -3.10f||bounds.center.z> -2.45f)continue;
                var min=bounds.min-Vector3.one*.065f;var max=bounds.max+Vector3.one*.065f;min.z=-3.1f;max.z=-2.5f;
                backheadExclusions.Add(GadgetBox(min,max));
            }
            backheadExclusions.Add(GadgetBox(new Vector3(-.15f,1.75f,-3.1f),new Vector3(.15f,2.12f,-2.5f)));
            patches.Add(GadgetSurface(holder,boiler,"Backhead",GadgetBox(new Vector3(-1.05f,1.46f,-2.79f),new Vector3(1.05f,3.55f,-2.68f)),n=>n.z<-.85f,backheadExclusions,evidence));
            var placement=root.AddComponent<CustomizationPlacementMeshesProxy>();placement.generateFromTrainInteriorCols=false;
            placement.collisionMeshes=patches.ToArray();placement.drillDisableMeshes=new MeshFilter[0];
            var customization=root.AddComponent<TrainCarCustomizationProxy>();customization.electronicsFuseID="fiveATFuse.MAIN";
            customization.Ports=new[]{GadgetPort(0,"traction.WHEEL_SPEED_KMH_EXT_IN"),GadgetPort(10,"tenderCoal.AMOUNT"),GadgetPort(11,"tenderCoal.CAPACITY"),
                GadgetPort(12,"oil.AMOUNT"),GadgetPort(13,"oil.CAPACITY"),GadgetPort(14,"sand.AMOUNT"),GadgetPort(15,"sand.CAPACITY")};
            customization.OnValidate();
            PrefabUtility.SaveAsPrefabAsset(root,path);AssetDatabase.SaveAssets();
            evidence.AppendLine("Seven unit-scale fixed mounting meshes; no walking colliders, moving panels or glass registered.");
            evidence.AppendLine("MAIN-powered native gadgets; seven explicit read-only standard ports. No MU added; native base-control gadget support remains native.");
            File.WriteAllText(Path.Combine(outDir,"gadget-authoring.txt"),evidence.ToString());Line(evidence.ToString());
        }
        finally{PrefabUtility.UnloadPrefabContents(cab);PrefabUtility.UnloadPrefabContents(root);}
    }

    static TrainCarCustomizationProxy.STDPortDefinition GadgetPort(int port,string name)=>new TrainCarCustomizationProxy.STDPortDefinition
        {port=(TrainCarCustomizationProxy.STDSimPort)port,name=name,readOnly=true};

    public static void CheckGadgetSupport()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("build_out/gadget_review");Directory.CreateDirectory(dir);
        var report=new StringBuilder();int checks=0,failures=0;
        Action<bool,string> check=(ok,msg)=>{checks++;report.AppendLine((ok?"PASS ":"FAIL ")+msg);if(!ok)failures++;};
        try
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            string testedBundle=Environment.GetEnvironmentVariable("PROTO_GADGET_BUNDLE");
            if(!string.IsNullOrEmpty(testedBundle))
            {
                using(var sha=System.Security.Cryptography.SHA256.Create())report.AppendLine("Bundle SHA256: "+BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(testedBundle))).Replace("-","").ToLowerInvariant());
            }
            var root=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab"));
            var placement=root.GetComponent<CustomizationPlacementMeshesProxy>();var custom=root.GetComponent<TrainCarCustomizationProxy>();
            check(placement&&custom,"native CCL customization and placement proxies on loco root");
            check(!placement.generateFromTrainInteriorCols,"automatic safety collider reuse disabled");
            check(placement.collisionMeshes.Count(m=>!m.name.StartsWith("Exterior "))==7,"all seven cab mounting regions retained");
            check(placement.collisionMeshes.Length==19,"all twelve scanned locomotive exterior regions exported");
            check(placement.collisionMeshes.Any(m=>m.name=="Exterior cab side -1")&&placement.collisionMeshes.Any(m=>m.name=="Exterior cab side 1"),"both flat cab exterior sides available");
            check(custom.electronicsFuseID=="fiveATFuse.MAIN","MAIN circuit supports native gadget fuse trips");
            check(custom.Ports.Length==7&&custom.Ports.All(p=>p.readOnly),"seven explicit read-only standard ports");
            custom.Ports=new TrainCarCustomizationProxy.STDPortDefinition[0];custom.AfterImport();
            check(custom.Ports.Length==7&&custom.Ports.Single(p=>(int)p.port==10).name=="tenderCoal.AMOUNT","custom port JSON survives import reconstruction");
            foreach(var filter in placement.collisionMeshes)
            {
                check(filter&&filter.sharedMesh&&filter.sharedMesh.triangles.Length>0,filter.name+" valid referenced geometry");
                check(filter.transform.localScale==Vector3.one&&filter.transform.localPosition==Vector3.zero&&filter.transform.localRotation==Quaternion.identity,filter.name+" unit placement transform");
                check(!filter.GetComponent<Renderer>()&&!filter.GetComponent<Collider>(),filter.name+" no visible mesh or walking collider");
                var collider=filter.gameObject.AddComponent<MeshCollider>();collider.sharedMesh=filter.sharedMesh;
                var mesh=filter.sharedMesh;var v=mesh.vertices;var t=mesh.triangles;int hits=0;
                for(int i=0;i<t.Length;i+=3)
                {
                    Vector3 a=filter.transform.TransformPoint(v[t[i]]),b=filter.transform.TransformPoint(v[t[i+1]]),c=filter.transform.TransformPoint(v[t[i+2]]);
                    var n=Vector3.Cross(b-a,c-a).normalized;var center=(a+b+c)/3;
                    if(collider.Raycast(new Ray(center+n*.02f,-n),out var hit,.03f)&&Mathf.Abs(hit.distance-.02f)<.0001f)hits++;
                }
                check(hits==t.Length/3,filter.name+" all triangle centres raycast flush ("+hits+"/"+t.Length/3+")");
                if(filter.name.StartsWith("Exterior "))check(GadgetIsAxialFlat(mesh),filter.name+" every triangle is horizontal-up or vertical on an exact axial plane");
                Object.DestroyImmediate(collider);
            }
            CheckNativeGadgetMeshes(root,placement,check);
            var tender=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT tender/PROTO5AT_tender_template.prefab"));
            var tenderPlacement=tender.GetComponent<CustomizationPlacementMeshesProxy>();var tenderCustom=tender.GetComponent<TrainCarCustomizationProxy>();
            check(tenderPlacement&&!tenderPlacement.generateFromTrainInteriorCols,"tender uses explicit exterior surfaces only");
            check(tenderPlacement.collisionMeshes.Length==11,"seven tender exterior regions and four cubby regions exported");
            check(tenderCustom&&tenderCustom.electronicsFuseID=="fiveATLightFuse.POWER","tender powered gadgets use existing lighting supply");
            foreach(string name in new[]{"Exterior tender side -1","Exterior tender side 1","Exterior tender crown","Exterior tender rear deck","Cubby side -1","Cubby side 1","Cubby back wall","Cubby floor edges"})
                check(tenderPlacement.collisionMeshes.Any(m=>m.name==name),"tender flat mounting area exists: "+name);
            foreach(var filter in tenderPlacement.collisionMeshes)
            {
                check(filter&&filter.sharedMesh&&!filter.GetComponent<Renderer>()&&!filter.GetComponent<Collider>(),filter.name+" valid rendererless, colliderless source");
                check(filter.transform.localPosition==Vector3.zero&&filter.transform.localRotation==Quaternion.identity&&filter.transform.localScale==Vector3.one,filter.name+" unit placement frame");
                check(GadgetIsAxialFlat(filter.sharedMesh),filter.name+" every triangle is horizontal-up or vertical on an exact axial plane");
            }
            CheckNativeGadgetMeshes(tender,tenderPlacement,check);
            var cubbyColliders=new Dictionary<string,MeshCollider>();
            foreach(var filter in tenderPlacement.collisionMeshes.Where(m=>m.name.StartsWith("Cubby ")))
            {
                var collider=filter.gameObject.AddComponent<MeshCollider>();collider.sharedMesh=filter.sharedMesh;cubbyColliders.Add(filter.name,collider);
            }
            check(cubbyColliders["Cubby back wall"].Raycast(new Ray(new Vector3(0,3.45f,3.50f),Vector3.back),out var cubbyHit,.20f),"cubby upper back wall accepts mounting rays");
            check(!cubbyColliders["Cubby back wall"].Raycast(new Ray(new Vector3(0,2.75f,3.50f),Vector3.back),out cubbyHit,.20f),"fixed contents gauge footprint excluded from cubby back wall");
            check(!cubbyColliders["Cubby back wall"].Raycast(new Ray(new Vector3(0,3.18f,3.50f),Vector3.back),out cubbyHit,.20f),"fixed lamp footprint excluded from cubby back wall");
            check(!cubbyColliders["Cubby back wall"].Raycast(new Ray(new Vector3(-.26f,2.15f,3.50f),Vector3.back),out cubbyHit,.20f),"fuel valve footprint excluded from cubby back wall");
            check(!cubbyColliders["Cubby back wall"].Raycast(new Ray(new Vector3(.22f,1.90f,3.50f),Vector3.back),out cubbyHit,.20f),"handbrake footprint excluded from cubby back wall");
            check(!cubbyColliders["Cubby side -1"].Raycast(new Ray(new Vector3(0,2.6f,3.70f),Vector3.left),out cubbyHit,.5f),"ladder zone excluded from cubby side wall");
            check(!cubbyColliders["Cubby floor edges"].Raycast(new Ray(new Vector3(0,1.60f,4.10f),Vector3.down),out cubbyHit,.3f),"central gangway floor kept free of mounting surfaces");
            check(cubbyColliders["Cubby floor edges"].Raycast(new Ray(new Vector3(-.34f,1.60f,4.10f),Vector3.down),out cubbyHit,.3f),"clear floor edge accepts mounting rays");
            foreach(var collider in cubbyColliders.Values)Object.DestroyImmediate(collider);
            foreach(var lod in root.GetComponentsInChildren<LODGroup>(true))lod.ForceLOD(0);
            var cab=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_interior.prefab"));
            var interiorLod=root.transform.Find("[interior LOD]");if(interiorLod)interiorLod.gameObject.SetActive(false);
            var green=new Material(Shader.Find("Unlit/Color"));green.color=new Color(.1f,.85f,.25f);
            foreach(var filter in placement.collisionMeshes.Concat(tenderPlacement.collisionMeshes))
            {
                // Preview-only offset prevents z fighting in the overlay.
                var overlay=Object.Instantiate(filter.sharedMesh);var v=overlay.vertices;var n=overlay.normals;
                for(int i=0;i<v.Length;i++)v[i]+=n[i]*.0015f;overlay.vertices=v;filter.sharedMesh=overlay;
                var r=filter.gameObject.AddComponent<MeshRenderer>();r.sharedMaterial=green;
            }
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=Color.gray;
            var light=new GameObject("Gadget review light").AddComponent<Light>();light.type=LightType.Directional;light.intensity=1.1f;light.transform.rotation=Quaternion.Euler(45,-35,0);
            Capture(Path.Combine(dir,"backhead_surfaces.png"),new Vector3(0,2.85f,-4.6f),new Vector3(0,2.6f,-2.7f),0);
            Capture(Path.Combine(dir,"rear_wall_surfaces.png"),new Vector3(0,2.85f,-3.0f),new Vector3(0,2.65f,-5f),0);
            Capture(Path.Combine(dir,"wheelwell_surfaces.png"),new Vector3(0,2.85f,-4.5f),new Vector3(.8f,1.8f,-2.95f),0);
            tender.transform.position=Tender.Origin+Vector3.back*TenderStandOff;
            foreach(var lod in tender.GetComponentsInChildren<LODGroup>(true))lod.ForceLOD(0);
            Capture(Path.Combine(dir,"exterior_loco_surfaces.png"),new Vector3(11,5,11),new Vector3(0,2.1f,.5f),7);
            Capture(Path.Combine(dir,"exterior_tender_surfaces.png"),new Vector3(9,7,-16),new Vector3(0,2.5f,-9.8f),6.4f);
            var cubbyPosition=tender.transform.position;
            Capture(Path.Combine(dir,"cubby_surfaces.png"),cubbyPosition+new Vector3(0,2.85f,4.62f),cubbyPosition+new Vector3(0,2.40f,3.37f),0);
        }
        catch(Exception e){failures++;report.AppendLine(e.ToString());}
        report.AppendLine("Checks: "+checks+"; failures: "+failures);File.WriteAllText(Path.Combine(dir,"checks.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);
    }

    static void CheckNativeGadgetMeshes(GameObject authored,CustomizationPlacementMeshesProxy proxy,Action<bool,string> check)
    {
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed";
        ResolveEventHandler resolve=(sender,e)=>{string path=Path.Combine(managed,new AssemblyName(e.Name).Name+".dll");return File.Exists(path)?Assembly.LoadFrom(path):null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        GameObject carObject=null,interior=null;
        try
        {
            Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));
            carObject=new GameObject("Inactive native gadget fixture car");carObject.SetActive(false);
            var car=carObject.AddComponent(T("TrainCar"));interior=new GameObject("Native gadget fixture interior");SetField(car,"interior",interior.transform);
            var native=carObject.AddComponent(T("DV.Customization.CustomizationPlacementMeshes"));
            SetField(native,"collisionMeshes",proxy.collisionMeshes);SetField(native,"drillDisableMeshes",new MeshFilter[0]);SetField(native,"generateFromTrainInteriorCols",false);
            // Native holder lifecycle is invoked explicitly in this Edit Mode
            // fixture; actual game activation/streaming is a separate test.
            var holder=new GameObject("[GadgetMeshColliders]");holder.transform.SetParent(interior.transform,false);
            var component=holder.AddComponent(T("DV.Customization.GadgetColliderHolder"));
            if(component.GetType().GetProperty("holderTransform").GetValue(component)==null)component.GetType().GetMethod("Awake",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(component,null);
            native.GetType().GetMethod("GenerateCustomizationMeshes").Invoke(native,new[]{car});
            var generated=(Transform)component.GetType().GetProperty("holderTransform").GetValue(component);generated.gameObject.SetActive(true);
            var colliders=generated.GetComponentsInChildren<MeshCollider>(true);
            check(colliders.Length==proxy.collisionMeshes.Length,"installed native generator creates exactly "+proxy.collisionMeshes.Length+" mounting colliders");
            foreach(var filter in proxy.collisionMeshes)
            {
                var collider=colliders.Single(c=>c.sharedMesh==filter.sharedMesh);
                var mesh=filter.sharedMesh;var v=mesh.vertices;var t=mesh.triangles;int hits=0;
                for(int i=0;i<t.Length;i+=3)
                {
                    var a=filter.transform.TransformPoint(v[t[i]]);var b=filter.transform.TransformPoint(v[t[i+1]]);var c=filter.transform.TransformPoint(v[t[i+2]]);
                    var center=(a+b+c)/3;var n=Vector3.Cross(b-a,c-a).normalized;
                    if(collider.Raycast(new Ray(center+n*.02f,-n),out var hit,.03f)&&Mathf.Abs(hit.distance-.02f)<.0001f)hits++;
                }
                check(hits==t.Length/3,"native copied "+filter.name+" aligns with all authored triangle centres ("+hits+"/"+t.Length/3+")");
            }
        }
        finally{if(interior)Object.DestroyImmediate(interior);if(carObject)Object.DestroyImmediate(carObject);AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
    }

    static bool GadgetIsAxialFlat(Mesh mesh)
    {
        var vertices=mesh.vertices;var indices=mesh.triangles;
        for(int i=0;i<indices.Length;i+=3)
        {
            var a=vertices[indices[i]];var b=vertices[indices[i+1]];var c=vertices[indices[i+2]];
            var n=Vector3.Cross(b-a,c-a).normalized;
            if(n.y>.999995f){if(Mathf.Max(a.y,Mathf.Max(b.y,c.y))-Mathf.Min(a.y,Mathf.Min(b.y,c.y))>.00005f)return false;}
            else if(Mathf.Abs(n.x)>.999995f){if(Mathf.Max(a.x,Mathf.Max(b.x,c.x))-Mathf.Min(a.x,Mathf.Min(b.x,c.x))>.00005f)return false;}
            else if(Mathf.Abs(n.z)>.999995f){if(Mathf.Max(a.z,Mathf.Max(b.z,c.z))-Mathf.Min(a.z,Mathf.Min(b.z,c.z))>.00005f)return false;}
            else return false;
        }
        return true;
    }
}
