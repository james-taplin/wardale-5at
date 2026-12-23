using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const float WaterGlassHeight100=.44f,WaterGlassWidth100=.034f;
    const string SightGlassGenerator100="CCL.Types.Components.Materials.GenerateSightGlass";
    static bool KeepWaterGlassBinding100(Component component)
    {
        // The exterior's unloaded-interior view needs the same native material
        // and mechanical water reading, not a frozen authoring fill level.
        return component.name.StartsWith("Indicator water_column_") &&
            new[]{SightGlassGenerator100,"CCL.Types.Proxies.Indicators.IndicatorShaderValueProxy","CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy"}.Contains(component.GetType().FullName);
    }
    static bool IsOldWaterEnclosure100(Vector3 p)
    {
        return Mathf.Abs(Mathf.Abs(p.x)-.33f)<=.0811f && p.y>=2.4799f && p.y<=3.0001f && p.z>=-2.8101f && p.z<=-2.6999f;
    }
    static Material WaterHousingMaterial100(string name,Color colour,float metal,float smooth)
    {
        var mat=new Material(Shader.Find("5AT/Dry Interior")){name=name,color=colour};
        mat.SetFloat("_Metallic",metal);mat.SetFloat("_Glossiness",smooth);
        AssetDatabase.CreateAsset(mat,Work+"/"+name+".mat");return mat;
    }
    static Component BuildNativeWaterGlass100(Transform holder,Transform body,string name)
    {
        // The old opaque cylinder intersects the backhead. Replace only these
        // two indicators; native UV-height rendering keeps the entire tube fixed.
        Kill(holder.Find(name));holder.localScale=Vector3.one;holder.rotation=Quaternion.identity;
        holder.position=new Vector3(name.EndsWith("L")?-.33f:.33f,2.52f,-2.782f);
        var glass=Child(holder,name,new Vector3(-WaterGlassWidth100*.5f,0,-WaterGlassWidth100*.5f));
        glass.localScale=new Vector3(WaterGlassWidth100,WaterGlassHeight100,WaterGlassWidth100);
        var mesh=AssetDatabase.LoadAssetAtPath<Mesh>("Assets/CarCreator/Prefabs/Mesh/sight_glass.asset");
        if(!mesh)throw new InvalidOperationException("CCL's UV-height sight-glass mesh is missing");
        glass.gameObject.AddComponent<MeshFilter>().sharedMesh=mesh;
        var renderer=glass.gameObject.AddComponent<MeshRenderer>();
        renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        // Authoring placeholder only. CCL generates the actual S060 material
        // from the user's game, rather than redistributing its shader/textures.
        var placeholder=new Material(Shader.Find("Standard")){name=name+"_native_material_placeholder",color=new Color(.85f,.91f,.92f,.18f)};
        placeholder.SetFloat("_Glossiness",.85f);
        AssetDatabase.CreateAsset(placeholder,Work+"/"+placeholder.name+".mat");
        placeholder.SetFloat("_Mode",3);placeholder.SetInt("_SrcBlend",(int)UnityEngine.Rendering.BlendMode.SrcAlpha);
        placeholder.SetInt("_DstBlend",(int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);placeholder.SetInt("_ZWrite",0);
        placeholder.EnableKeyword("_ALPHABLEND_ON");placeholder.renderQueue=3000;renderer.sharedMaterial=placeholder;
        var generated=Add(holder.gameObject,SightGlassGenerator100);
        Set(generated,"RenderersToAssign",new Renderer[]{renderer});
        Set(generated,"BackgroundTextureTiling",new Vector2(1,5));Set(generated,"GlassTextureTiling",new Vector2(.2f,1));
        Set(generated,"PipeThickness",.22f);Set(generated,"LiquidTint",new Color(.76f,.86f,.89f,1));
        Set(generated,"GlassTint",new Color(.94f,.97f,.97f,1));
        var indicator=Add(holder.gameObject,"CCL.Types.Proxies.Indicators.IndicatorShaderValueProxy");
        Set(indicator,"renderer",renderer);Set(indicator,"minValue",.62f);Set(indicator,"maxValue",.96f);
        PortRead(holder.gameObject,"boiler.WATER_LEVEL_NORMALIZED");
        BuildWaterHousing100(body,holder.position,name.EndsWith("L")?"L":"R");
        Line(name+": native CCL/S060 sight-glass generation and shader-level indicator, fixed 440-mm UV-height shell, working range .62..96");
        return indicator;
    }
    static void ValidateNativeWaterGlass100(Transform holder,string name,Action<bool,string> check)
    {
        var indicator=holder.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorShaderValueProxy"));
        var renderer=holder.Find(name).GetComponent<MeshRenderer>();
        check(indicator&&Mathf.Abs(Get<float>(indicator,"minValue")-.62f)<.00001f&&Mathf.Abs(Get<float>(indicator,"maxValue")-.96f)<.00001f,name+" working glass retains .62..96 calibration");
        check(Mathf.Abs(renderer.bounds.size.y-WaterGlassHeight100)<.0001f&&Mathf.Abs(renderer.bounds.min.y-2.52f)<.0001f,name+" fixed native glass retains 440-mm height and calibrated bottom");
        check(holder.GetComponent(T(SightGlassGenerator100))&&(Renderer)NativeField(indicator,"renderer")==renderer&&!holder.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorScalerProxy")),name+" native S060 material generation replaces solid scaled liquid");
    }
    static Mesh WaterLathe100(Vector2[] profile,int segments=16)
    {
        var v=new List<Vector3>();var uv=new List<Vector2>();var t=new List<int>();
        for(int j=0;j<profile.Length;j++)for(int i=0;i<=segments;i++){
            float a=i*Mathf.PI*2/segments;v.Add(new Vector3(Mathf.Cos(a)*profile[j].x,Mathf.Sin(a)*profile[j].x,profile[j].y));uv.Add(new Vector2((float)i/segments,(float)j/(profile.Length-1)));
        }
        for(int j=0;j<profile.Length-1;j++)for(int i=0;i<segments;i++){int a=j*(segments+1)+i,b=a+segments+1;t.AddRange(new[]{a,a+1,b,a+1,b+1,b});}
        var m=new Mesh();m.SetVertices(v);m.SetUVs(0,uv);m.SetTriangles(t,0);m.RecalculateNormals();return m;
    }
    static Mesh WaterBox100(Vector3 size,float bevel=.002f)
    {
        var edge=new[]{new Vector2(-size.x/2+bevel,-size.y/2),new Vector2(size.x/2-bevel,-size.y/2),new Vector2(size.x/2,-size.y/2+bevel),new Vector2(size.x/2,size.y/2-bevel),new Vector2(size.x/2-bevel,size.y/2),new Vector2(-size.x/2+bevel,size.y/2),new Vector2(-size.x/2,size.y/2-bevel),new Vector2(-size.x/2,-size.y/2+bevel)};
        var v=new List<Vector3>();foreach(float z in new[]{-size.z/2,size.z/2})foreach(var p in edge)v.Add(new Vector3(p.x,p.y,z));
        var t=new List<int>();for(int i=1;i<7;i++){t.AddRange(new[]{0,i+1,i,8,8+i,8+i+1});}for(int i=0;i<8;i++){int n=(i+1)%8;t.AddRange(new[]{i,n,i+8,n,n+8,i+8});}
        var m=new Mesh();m.SetVertices(v);m.SetTriangles(t,0);m.RecalculateNormals();return m;
    }
    static void BuildWaterHousing100(Transform body,Vector3 position,string side)
    {
        var root=Child(body,"Water glass enclosure "+side,Vector3.zero);root.position=position;root.rotation=Quaternion.identity;
        var mats=new[]{WaterHousingMaterial100("water_gland_"+side,new Color(.37f,.29f,.16f),.72f,.4f),WaterHousingMaterial100("water_guard_"+side,new Color(.32f,.35f,.36f),.85f,.55f),WaterHousingMaterial100("water_backplate_"+side,new Color(.83f,.85f,.81f),.05f,.3f),WaterHousingMaterial100("water_scale_"+side,new Color(.045f,.05f,.05f),.15f,.3f)};
        var pieces=new List<CombineInstance>[4];for(int i=0;i<4;i++)pieces[i]=new List<CombineInstance>();var scratch=new List<Mesh>();
        Action<int,Mesh,Vector3,Quaternion> add=(mat,mesh,p,r)=>{pieces[mat].Add(new CombineInstance{mesh=mesh,transform=Matrix4x4.TRS(p,r,Vector3.one)});scratch.Add(mesh);};
        // Chamfered end bridges, union glands and guarded transparent tube.
        foreach(float y in new[]{-.018f,.458f}){
            add(0,WaterBox100(new Vector3(.078f,.022f,.030f),.004f),new Vector3(0,y,.004f),Quaternion.identity);
            add(0,WaterLathe100(new[]{new Vector2(.015f,-.020f),new Vector2(.015f,.020f),new Vector2(.021f,.020f),new Vector2(.024f,.015f),new Vector2(.024f,-.014f),new Vector2(.020f,-.020f),new Vector2(.015f,-.020f)}),new Vector3(0,y,0),Quaternion.Euler(-90,0,0));
            add(0,WaterLathe100(new[]{new Vector2(.012f,.016f),new Vector2(.012f,.049f),new Vector2(.018f,.049f),new Vector2(.018f,.054f),new Vector2(.012f,.054f)}),new Vector3(0,y,0),Quaternion.identity);
        }
        foreach(float x in new[]{-.030f,.030f})add(1,WaterLathe100(new[]{new Vector2(.0032f,-.008f),new Vector2(.0032f,.448f)}),new Vector3(x,0,-.023f),Quaternion.Euler(-90,0,0));
        add(2,WaterBox100(new Vector3(.052f,.446f,.003f),.003f),new Vector3(0,.22f,.021f),Quaternion.identity);
        for(int i=0;i<=8;i++)add(3,WaterBox100(new Vector3(i%4==0?.010f:.006f,.0014f,.001f),.0004f),new Vector3(.023f,i*.055f,.0188f),Quaternion.identity);
        var groups=new List<CombineInstance>();for(int i=0;i<4;i++){var m=new Mesh();m.CombineMeshes(pieces[i].ToArray(),true,true);scratch.Add(m);groups.Add(new CombineInstance{mesh=m,transform=Matrix4x4.identity});}
        var combined=new Mesh{name="water_glass_housing_"+side};combined.CombineMeshes(groups.ToArray(),false,true);combined.RecalculateBounds();
        AssetDatabase.CreateAsset(combined,Work+"/"+combined.name+".asset");
        root.gameObject.AddComponent<MeshFilter>().sharedMesh=combined;root.gameObject.AddComponent<MeshRenderer>().sharedMaterials=mats;
        foreach(var m in scratch)Object.DestroyImmediate(m);
    }
}
