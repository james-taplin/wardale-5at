// Editor-only native CCL paint/damage assets. No runtime helper assembly.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using CCL.Types;
using CCL.Types.Proxies.Customization;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string StateTextureRoot = "Assets/5AT/StateTextures";
    static readonly Dictionary<Material,Material> BurnMaterials = new Dictionary<Material,Material>();

    static Texture2D NativeStateTexture(string state,string name,bool colour,bool normal,bool ancillary=false)
    {
        string relative=state+(ancillary?"/ancillary":"");
        string folder=StateTextureRoot+"/"+relative;Folder(folder);
        string asset=folder+"/"+name+".png",source=OutPath("textures/native_states_uv2_2k/"+relative+"/"+name+".png");
        byte[] bytes=File.ReadAllBytes(source);
        if(!File.Exists(asset)||!File.ReadAllBytes(asset).SequenceEqual(bytes))
        {
            File.WriteAllBytes(asset,bytes);AssetDatabase.ImportAsset(asset,ImportAssetOptions.ForceUpdate);
        }
        return SurfaceTexture(name,colour,normal,2048,false,folder);
    }

    static void NativeBurnPreset(Material m)
    {
        m.SetOverrideTag("RenderType","Opaque");m.renderQueue=-1;
        m.SetFloat("_Mode",0);m.SetInt("_SrcBlend",1);m.SetInt("_DstBlend",0);m.SetInt("_ZWrite",1);
        m.SetColor("_SpecColor",Color.black);m.SetFloat("_SpecularHighlights",0);m.SetFloat("_GlossyReflections",0);
        m.SetFloat("_GlossMapScale",1);m.SetFloat("_SmoothnessTextureChannel",0);m.SetFloat("_Glossiness",.04f);
        m.SetColor("_EmissionColor",Color.black);m.SetTexture("_EmissionMap",null);m.SetTexture("_OcclusionMap",null);
        foreach(string k in new[]{"_METALLICGLOSSMAP","_SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A","_EMISSION","_ALPHATEST_ON","_ALPHABLEND_ON","_ALPHAPREMULTIPLY_ON"})m.DisableKeyword(k);
        m.EnableKeyword("_SPECULARHIGHLIGHTS_OFF");m.EnableKeyword("_GLOSSYREFLECTIONS_OFF");
    }

    static Material NativeBurnMaterial(Material original)
    {
        if(!original)return null;
        if(BurnMaterials.TryGetValue(original,out var found))return found;
        int atlasIndex=Uv2Atlas(original);string atlas=atlasIndex<0?null:Uv2Atlases[atlasIndex];
        var shader=Shader.Find("Standard (Specular setup)");
        if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Native Standard specular shader unavailable");
        var mat=new Material(shader){name="SOL_Exploded_"+original.name};NativeBurnPreset(mat);
        string n=original.name.ToLowerInvariant();
        Vector3 rgb=n.Contains("brass")?new Vector3(68,57,39):n.Contains("rubber")?new Vector3(17,19,18):
            n.Contains("glass")||n=="water"?new Vector3(18,22,23):n.Contains("lens")||n.Contains("glow")||n.Contains("combustion")?new Vector3(9,12,13):new Vector3(55,61,60);
        mat.color=new Color(rgb.x/255,rgb.y/255,rgb.z/255,1).linear;
        if(atlas!=null)
        {
            mat.color=Color.white;
            mat.mainTexture=NativeStateTexture("SOL_Exploded","5AT_"+atlas+"_albedo",true,false);
            mat.SetTexture("_BumpMap",NativeStateTexture("SOL_Exploded","5AT_"+atlas+"_normal",false,true));mat.EnableKeyword("_NORMALMAP");
            mat.SetTexture("_SpecGlossMap",NativeStateTexture("SOL_Exploded","5AT_"+atlas+"_specular",false,false));mat.EnableKeyword("_SPECGLOSSMAP");
            foreach(string p in new[]{"_DetailAlbedoMap","_DetailNormalMap","_DetailMask"})if(original.HasProperty(p))
            {
                mat.SetTexture(p,original.GetTexture(p));mat.SetTextureScale(p,original.GetTextureScale(p));mat.SetTextureOffset(p,original.GetTextureOffset(p));
            }
            foreach(string p in new[]{"_DetailNormalMapScale","_UVSec"})if(original.HasProperty(p))mat.SetFloat(p,original.GetFloat(p));
            if(original.IsKeywordEnabled("_DETAIL_MULX2"))mat.EnableKeyword("_DETAIL_MULX2");
        }
        else if(new[]{"5AT_instruments","5AT_fuel_flow","5AT_fuel_cut_label"}.Contains(original.name))
        {
            mat.color=Color.white;mat.mainTexture=NativeStateTexture("SOL_Exploded",original.name,true,false,true);
            if(original.IsKeywordEnabled("_ALPHATEST_ON"))
            {
                mat.SetOverrideTag("RenderType","TransparentCutout");mat.SetFloat("_Mode",1);mat.renderQueue=2450;
                mat.SetFloat("_Cutoff",original.HasProperty("_Cutoff")?original.GetFloat("_Cutoff"):.5f);mat.EnableKeyword("_ALPHATEST_ON");
            }
        }
        else if(original.name=="ancillary_label_depth_tested")
        {
            // Retain the glyph texture and alpha, rather than making opaque label rectangles.
            mat.mainTexture=original.mainTexture;mat.SetOverrideTag("RenderType","Transparent");mat.renderQueue=3000;
            mat.SetFloat("_Mode",2);mat.SetInt("_SrcBlend",5);mat.SetInt("_DstBlend",10);mat.SetInt("_ZWrite",0);
            mat.EnableKeyword("_ALPHABLEND_ON");
        }
        string folder=Work+"/NativeStates/Materials";Folder(folder);
        AssetDatabase.CreateAsset(mat,AssetDatabase.GenerateUniqueAssetPath(folder+"/"+mat.name.Replace('/','_')+".mat"));
        BurnMaterials.Add(original,mat);return mat;
    }

    static void BuildNativeSandPaint()
    {
        carFolder=Loco.Folder;var pack=(CustomCarPack)FindAsset("CustomCarPack");
        var sand=ScriptableObject.CreateInstance<PaintSubstitutions>();sand.Paint="Null";
        sand.Substitutions=new[]{"engine","tender"}.Select(group=>
        {
            var original=PaintAtlas(group);var material=new Material(original){name="SOL_Sandblasted_"+group};
            material.mainTexture=NativeStateTexture("SOL_Sandblasted","5AT_"+group+"_albedo",true,false);
            material.SetTexture("_MetallicGlossMap",NativeStateTexture("SOL_Sandblasted","5AT_"+group+"_metallic",false,false));
            material.SetTexture("_BumpMap",NativeStateTexture("SOL_Sandblasted","5AT_"+group+"_normal",false,true));
            material.color=Color.white;material.SetFloat("_BumpScale",1);material.SetFloat("_GlossMapScale",1);
            material.EnableKeyword("_METALLICGLOSSMAP");material.EnableKeyword("_NORMALMAP");material.DisableKeyword("_EMISSION");
            AssetDatabase.CreateAsset(material,Work+"/NativeStates/"+material.name+".mat");
            return new PaintSubstitutions.Substitution{Original=original,Substitute=material};
        }).ToArray();
        sand.OnValidate();AssetDatabase.CreateAsset(sand,Work+"/NativeStates/5AT_Sand_Paint.asset");
        pack.PaintSubstitutions=pack.PaintSubstitutions.Concat(new[]{sand}).ToArray();pack.OnValidate();EditorUtility.SetDirty(pack);
        Line("Native Null sand-can substitutions: exterior engine/tender only; cab atlas and independent instruments protected.");
    }

    static GameObject NativeExplodedPrefab(GameObject original,string path)
    {
        if(!original)return null;
        var root=PrefabUtility.LoadPrefabContents(AssetDatabase.GetAssetPath(original));
        try
        {
            root.name=Path.GetFileNameWithoutExtension(path);
            ConfigureExplodedGlass(root);
            foreach(var r in root.GetComponentsInChildren<Renderer>(true))r.sharedMaterials=r.sharedMaterials.Select(NativeBurnMaterial).ToArray();
            foreach(var paint in root.GetComponentsInChildren<TrainCarPaintProxy>(true))Object.DestroyImmediate(paint);
            foreach(var set in root.GetComponentsInChildren<MaterialSet>(true))Object.DestroyImmediate(set);
            foreach(var light in root.GetComponentsInChildren<Light>(true))light.enabled=false;
            foreach(var ps in root.GetComponentsInChildren<ParticleSystem>(true))ps.gameObject.SetActive(false);
            // The scorched fire/lamp surfaces must not resume a normal emission reader on reload.
            foreach(Component emission in root.GetComponentsInChildren(T("CCL.Types.Proxies.Indicators.IndicatorEmissionProxy"),true))
            {
                var reader=emission.GetComponent(T("CCL.Types.Proxies.Indicators.IndicatorPortReaderProxy"));
                if(reader)Object.DestroyImmediate(reader);Object.DestroyImmediate(emission);
            }
            return PrefabUtility.SaveAsPrefabAsset(root,path);
        }
        finally{PrefabUtility.UnloadPrefabContents(root);}
    }

    static void BuildNativeStates()
    {
        Section("Native sandblasted and exploded appearance states");BurnMaterials.Clear();Folder(Work+"/NativeStates");
        BuildNativeSandPaint();
        foreach(var car in new[]{Loco,Tender})
        {
            carFolder=car.Folder;var variant=(CustomCarVariant)FindAsset("CustomCarVariant");
            string template=car.Folder+"/"+car.Id+"_template.prefab";
            var root=PrefabUtility.LoadPrefabContents(template);
            try
            {
                SplitNativeStateRenderers(car,root);
                ConfigureExplosionGlass(car,root);
                ConfigureNativeStateTemplate(car,variant,root,NativeBurnMaterial);
                PrefabUtility.SaveAsPrefabAsset(root,template);
            }
            finally{PrefabUtility.UnloadPrefabContents(root);}
            variant.explodedInteriorPrefab=NativeExplodedPrefab(variant.interiorPrefab,Work+"/NativeStates/"+car.Id+"_exploded_interior.prefab");
            variant.explodedExternalInteractablesPrefab=NativeExplodedPrefab(variant.externalInteractablesPrefab,Work+"/NativeStates/"+car.Id+"_exploded_interactables.prefab");
            variant.ForceValidation();EditorUtility.SetDirty(variant);
        }
        AssetDatabase.SaveAssets();
    }
}
