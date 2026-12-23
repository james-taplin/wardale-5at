// Embedded Skin Manager data. The existing pack loader also installs the
// 0.9.8 native burner definition; only its Skin Manager integration is optional.
using System;
using System.IO;
using System.Linq;
using CCL.Types;
using UnityEditor;
using UnityEngine;

public static partial class Proto5ATBuild
{
    static void ExportBuiltinSkinData()
    {
        Section("Embedded 2K paint data and pack-specific native burner/paint loader");
        carFolder=Loco.Folder;var pack=(CustomCarPack)FindAsset("CustomCarPack");
        // The EntryMethod excludes this pack from SM's premature automatic scan.
        // Our one-shot loader calls SM's same-pack discovery after CCL activation.
        string mainRoot=Path.Combine(outDir,Loco.Name);
        string compatibilityRoot=Path.Combine(mainRoot,"BuiltinPaints");
        Directory.CreateDirectory(compatibilityRoot);
        ExportBurnerRuntime(mainRoot);
        foreach(string theme in new[]{"DVRT","DVRT_New","Null"})
        foreach(var car in new[]{Loco,Tender})
        {
            string group=car.Tender?"tender":"engine";
            var original=PaintAtlas(group);
            var finish=pack.PaintSubstitutions.Single(s=>s.Paint==theme).Substitutions.Single(s=>s.Original==original).Substitute;
            string folder=Path.Combine(compatibilityRoot,theme+"_"+group);Directory.CreateDirectory(folder);
            // Same global theme names: no extra paint themes or vehicle variants.
            // Explicit PNGs keep working after Skin Manager removes the native
            // TrainCarPaint components from separately loaded openables.
            File.WriteAllText(Path.Combine(folder,"skin.json"),"{\n  \"Name\": \""+theme+"\",\n  \"CarId\": \""+car.Id+"\",\n  \"BaseTheme\": \"DVRT\"\n}\n");
            foreach(var pair in new[]{("_MainTex","albedo"),("_MetallicGlossMap","metallic"),("_BumpMap","normal")})
            {
                var texture=finish.GetTexture(pair.Item1) as Texture2D;
                if(!texture||texture.width!=2048||texture.height!=2048)throw new Exception("Built-in compatibility map is not 2K: "+theme+" "+group+" "+pair.Item1);
                string source=AssetDatabase.GetAssetPath(texture);
                byte[] png=File.ReadAllBytes(source);
                Func<int,int> be=i=>(png[i]<<24)|(png[i+1]<<16)|(png[i+2]<<8)|png[i+3];
                if(png.Length<24||be(16)!=2048||be(20)!=2048)throw new Exception("Compatibility source PNG dimensions differ from native atlas: "+source);
                File.WriteAllBytes(Path.Combine(folder,"5AT_"+group+"_"+pair.Item2+".png"),png);
                Line(theme+" "+car.Id+" "+pair.Item1+": exact 2K source PNG "+source);
            }
        }
        Line("Six standard skin definitions embedded in the main mod. Small pack-specific loader registers them after CCL; Skin Manager stays optional. Existing themes/vehicle IDs, exact 2K PNGs and cab artwork retained.");
    }
}

