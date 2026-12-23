using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types;
using UnityEngine;
using UnityEditor;
public static partial class Proto5ATBuild {
 public static void CheckFiring131() {
  var text=new StringBuilder();AssetBundle bundle=null;int failures=0;
  string game=@"B:\SteamLibrary\steamapps\common\Derail Valley",managed=Path.Combine(game,"DerailValley_Data/Managed"),ccl=Path.Combine(game,"Mods/DVCustomCarLoader"),runtime=Environment.GetEnvironmentVariable("PROTO_BURNER_RUNTIME"),output=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT");
  ResolveEventHandler resolver=(s,e)=>{foreach(var dir in new[]{managed,ccl,Path.Combine(managed,"UnityModManager"),Path.GetDirectoryName(runtime)}){var p=Path.Combine(dir,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
  AppDomain.CurrentDomain.AssemblyResolve+=resolver;
  try {
   Assembly.LoadFrom(Path.Combine(managed,"Assembly-CSharp.dll"));Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));Assembly.LoadFrom(runtime);
   bundle=AssetBundle.LoadFromFile(Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE"));var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();var v=pack.Cars.SelectMany(c=>c.liveries).Single(x=>x.id=="PROTO5AT");v.AfterImport();
   foreach(float feed in new[]{.05f,.15f,.3f,.6f,1f})foreach(float dt in new[]{.02f,.1f}) using(var g=RepairGraph100(v.prefab,21))using(var ledger=new RepairLedger100(g)) {
    ledger.Run(1);NativeSet(g.ports["atomizerValve.EXT_IN"],1);NativeSet(g.ports["oilValve.EXT_IN"],feed);NativeSet(g.ports["blower.EXT_IN"],1);NativeSet(g.ports["firebox.IGNITION_EXT_IN"],1);ledger.Run(8); NativeSet(g.ports["firebox.IGNITION_EXT_IN"],1);ledger.Run(.5f);
    // Native world speed and engine controls, without simulating movement of a consist.
    foreach(var p in g.ports.Keys.Where(x=>x.Contains("traction")||x.Contains("reverser")||x.Contains("throttle")))if(feed==.05f&&dt==.02f)text.AppendLine("PORT "+p+"="+g.Read(p));
    NativeSet(g.ports["traction.FORWARD_SPEED_EXT_IN"],60f/3.6f);
    NativeSet(g.ports["traction.WHEEL_RPM_EXT_IN"],60f/3.6f/(Mathf.PI*1.88f)*60f); NativeSet(g.ports["traction.WHEEL_SPEED_KMH_EXT_IN"],60); NativeSet(g.ports["reverser.CONTROL_EXT_IN"],.75f);
    if(g.ports.ContainsKey("throttle.EXT_IN"))NativeSet(g.ports["throttle.EXT_IN"],.5f);
    for(int i=0;i<50;i++)g.Tick(dt);
    text.AppendLine("BEFORE feed="+feed+" dt="+dt+" "+Firing131Row(g));
    NativeSet(g.ports["blower.EXT_IN"],0);
        for(int i=0;i<100;i++){g.Tick(dt);if(i<10||i%50==0)text.AppendLine("AFTER t="+(i*dt)+" "+Firing131Row(g));}
    bool live=g.Read("oilValve.MAIN_ENABLE")==1&&g.Read("firebox.FIRE_ON")==1;
    text.AppendLine((live?"PASS ":"FAIL ")+"native main survives fan-off feed="+feed+" dt="+dt);if(!live)failures++;
    NativeSet(g.ports["firebox.FIRE_ON"],0);for(int i=0;i<20;i++)g.Tick(.02f);
    NativeSet(g.ports["firebox.IGNITION_EXT_IN"],1);for(int i=0;i<300;i++)g.Tick(.02f);
    bool relit=g.Read("firebox.FIRE_ON")==1&&g.Read("oilValve.MAIN_ENABLE")==1;
    text.AppendLine((relit?"PASS ":"FAIL ")+"native hot relight without fan feed="+feed+" "+Firing131Row(g));if(!relit)failures++;
   }
  }catch(Exception e){failures++;text.AppendLine(e.ToString());}
  finally{if(bundle)bundle.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolver;}
  Directory.CreateDirectory(output);File.WriteAllText(Path.Combine(output,"firing131.txt"),text+"\nexceptions="+failures);EditorApplication.Exit(failures==0?0:1);
 }
 static string Firing131Row(Cp94PhysicsGraph g){return string.Join(" ",new[]{"oilValve.STATE","oilValve.MAIN_ENABLE","oilValve.STARTER_RUN","oilBurner.STOKING_NORMALIZED","fiveATActualCombustionAir.MUL_OUT","exhaust.AIR_FLOW","steamEngine.EXHAUST_FLOW","firebox.COAL_LEVEL","firebox.FIRE_ON","firebox.COMBUSTION_RATE_NORMALIZED","boiler.OUTLET_STEAM_QUALITY","boiler.PRESSURE"}.Where(g.ports.ContainsKey).Select(p=>p+"="+g.Read(p)));}
}
