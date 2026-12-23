using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object=UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static readonly string[] AuxiliaryNodes={"fiveATCubby","fiveATCubbyLoad","fiveATAncillaryLamp0","fiveATAncillaryLamp1","fiveATAncillaryLamp2","fiveATFuse","fiveATLighting","fiveATAux","fiveATBuzzer",
        "fiveATBus","fiveATCharge","fiveATLightSelector","fiveATCabLight","fiveATWipers","compressor","dynamo","bell",
        "fiveATFrontLampLoad","fiveATRearLampLoad","fiveATTenderLampLoad","fiveATCabLoad","fiveATLampLoad",
        "fiveATPoweredLampLoad","fiveATWiperLoad","fiveATBuzzerLoad","fiveATIdleLoad","fiveATAuxLoad",
        "fiveATPoweredAuxLoad","fiveATFuelCutState","fiveATFuelCutLoad","fiveATFuelCutSignal","fiveATPowerSum","fiveATLightSignal","fiveATPower","fiveATBattery","fiveATDynamoCharger"};
    static PhysicsGraph AuxGraph(GameObject prefab,float charge=.5f,float steam=22f,float generator=1f)
    {
        var graph=new PhysicsGraph(prefab,AuxiliaryNodes,new Dictionary<string,float>{
            {"boiler.PRESSURE",steam},{"dynamoControl.EXT_IN",generator},{"compressorControl.EXT_IN",1},{"lubricatorControl.EXT_IN",0},
            {"compressor.ACTIVATION_SIGNAL_EXT_IN",1},{"compressor.MAIN_RES_PRESSURE_NORMALIZED",.9125f},
            {"fiveATCabLight.EXT_IN",1},{"fiveATWipers.EXT_IN",1},{"bellControl.EXT_IN",0},
            {"fiveATLightSupply.TENDER_PRESENT",1},{"fiveATOilSupply.MASTER",1},
            // Isolated electrical bench: current exported burner fan/pump are off.
            {"oilValve.FAN_WATTS",0},{"oilValve.PUMP_WATTS",0}});
        // Benches start from a charge within the gameplay-sized locomotive bank.
        NativeSet(graph.ports["fiveATCharge.CONSUME_EXT_IN"],LocoBatteryMJ-Mathf.Clamp(charge,0,LocoBatteryMJ));
        graph.Fuse("fiveATFuse.MAIN",true);
        NativeSet(graph.ports["fiveATLightSelector.HEADLIGHTS_EXT_IN"],1);
        return graph;
    }
    static void RunAux(PhysicsGraph g,float seconds,float dt=.1f) {for(int i=0;i<Mathf.RoundToInt(seconds/dt);i++)g.Tick(dt);}
    static double[] AuxLoadRun(PhysicsGraph g,float seconds,float dt=.1f)
    {
        double start=g.Read("fiveATCharge.AMOUNT"),load=0,steam=0,airSteam=0;
        int ticks=Mathf.RoundToInt(seconds/dt);
        for(int i=0;i<ticks;i++) {g.Tick(dt);load+=g.Read("fiveATPower.OUTPUT");steam+=g.Read("dynamo.STEAM_CONSUMPTION");airSteam+=g.Read("compressor.STEAM_CONSUMPTION");}
        return new[]{(g.Read("fiveATCharge.AMOUNT")-start)*1e6/seconds,load/ticks,steam/ticks,airSteam/ticks};
    }
    sealed class NativeSharingBench:IDisposable
    {
        readonly GameObject holder=new GameObject("Native coupled battery sharing bench");
        readonly Component loco,tender;
        public readonly object bank;
        public NativeSharingBench(PhysicsGraph g,float initial=.6f)
        {
            var type=T("CCL.Importer.Components.Controllers.ResourceSharerControllerInternal");
            loco=holder.AddComponent(type); tender=holder.AddComponent(type); bank=NativeContainer(initial,TenderBatteryMJ);
            foreach(var row in new[]{("_capacity","CAPACITY","capacityReadOutPort"),("_amount","AMOUNT","amountReadOut"),
                ("_consume","CONSUME_EXT_IN","consumeExtIn"),("_refill","REFILL_EXT_IN","refillExtIn")}) {
                SetField(loco,row.Item1,g.ports["fiveATCharge."+row.Item2]);SetField(tender,row.Item1,NativeField(bank,row.Item3));
            }
            foreach(var c in new[]{loco,tender}) {SetField(c,"MaxTransfer",.10f);SetField(c,"MinTransfer",.02f);}
            Connect(true);
        }
        public void Connect(bool on) {SetField(loco,"_rearShared",on?tender:null);SetField(tender,"_frontShared",on?loco:null);}
        public void Tick(float dt) {foreach(var c in new[]{loco,tender})c.GetType().GetMethod("Tick").Invoke(c,new object[]{dt});}
        public float Amount=>NativeValue(NativeField(bank,"amountReadOut"));
        public void Dispose()=>Object.DestroyImmediate(holder);
    }
    static void CompressorGovernorCheck(GameObject prefab,Action<bool,string> check,StringBuilder ledger)
    {
        var holder=new GameObject("Native compressor and self-lapping reservoir bench");
        try {
            var bt=T("DV.Simulation.Brake.BrakeSystem");var brake=holder.AddComponent(bt);
            SetField(brake,"mainResVolume",1000f);SetField(brake,"compressorActivationPressure",8.3f);
            SetField(brake,"selfLappingController",true);SetField(brake,"trainBrakeCutout",true);
            SetField(brake,"gameParams",Activator.CreateInstance(T("DV.Simulation.Brake.BrakeGameParams"),1f,false,false));
            var list=(IList)Activator.CreateInstance(typeof(List<>).MakeGenericType(bt));list.Add(brake);
            var set=Activator.CreateInstance(T("DV.Simulation.Brake.Brakeset"),BindingFlags.Instance|BindingFlags.NonPublic,null,new object[]{list},null);
            SetField(set,"pipeVolume",1000f);SetField(set,"pipePressure",6f);SetField(brake,"brakeset",set);
            bt.GetMethod("SetMainReservoirPressure").Invoke(brake,new object[]{8.29f});
            var airTick=bt.GetMethod("SimulateCompressor",BF);var valveTick=bt.GetMethod("SimulateTrainBrake",BF);
            using(var g=AuxGraph(prefab,0,22,0)) {
                g.Fuse("fiveATFuse.MAIN",false); const float dt=.1f;double consumed=0,delivered=0;float firstFull=-1;int restarts=0;
                for(int i=0;i<18000;i++) {
                    if(i==3000 || i==6000 || i==9000 || i==12000 || i==15000) SetField(brake,"trainBrakePosition",1f);
                    if(i%3000==200) SetField(brake,"trainBrakePosition",0f);
                    bool before=(bool)NativeField(brake,"compressorActivationSignal");
                    NativeSet(g.ports["compressor.ACTIVATION_SIGNAL_EXT_IN"],before?1:0);
                    // Controller receives the smoothed reservoir gauge in-game. For this isolated
                    // governor test use the same 1..9 bar normalization with no gauge animation lag.
                    float pressure=(float)NativeField(brake,"mainReservoirPressureUnsmoothed");
                    NativeSet(g.ports["compressor.MAIN_RES_PRESSURE_NORMALIZED"],Mathf.InverseLerp(1,9,pressure));g.Tick(dt);
                    SetField(brake,"compressorProductionRate",g.Read("compressor.PRODUCTION_RATE"));
                    consumed+=g.Read("compressor.STEAM_CONSUMPTION")*dt;delivered+=g.Read("compressor.PRODUCTION_RATE")*dt;
                    airTick.Invoke(brake,new object[]{dt});valveTick.Invoke(brake,new object[]{dt});
                    bool after=(bool)NativeField(brake,"compressorActivationSignal");
                    if(!before && after)restarts++;
                    if(before && !after && firstFull<0) firstFull=i*dt;
                    if(i%600==0) ledger.AppendLine("air-cycle,"+(i*dt)+","+((float)NativeField(brake,"mainReservoirPressureUnsmoothed")-1)+","+g.Read("compressor.STEAM_CONSUMPTION")+","+consumed);
                }
                check(firstFull>0 && firstFull<180,"native governor reaches 8 bar gauge and switches off in "+firstFull+" s from 7.29 bar");
                check(restarts>=5,"repeated self-lapping applications/recharges restart native governor "+restarts+" times");
                check(consumed>0 && Math.Abs(delivered*.006-consumed)<.002,"governed air has matching steam debit: "+consumed+" kg / "+delivered+" bar-L over 30 min");
                check(!g.FuseState("fiveATFuse.MAIN") && g.Read("fiveATCharge.AMOUNT")==0,"30 min air cycle works with flat battery and MAIN open");
                check((float)NativeField(brake,"mainReservoirPressureUnsmoothed")<=9.00001f,"native upper reservoir clamp preserved");
            }
        } finally{Object.DestroyImmediate(holder);}
    }
    static void AuxiliaryThermalCheck(GameObject prefab,Action<bool,string> check,StringBuilder report)
    {
        foreach(var test in new[]{("normal",3f,1f,1f,1f),("design-both-off",4.5f,0f,0f,1f),
            ("design-generator",4.5f,1f,0f,1f),("design-compressor",4.5f,0f,1f,1f),
            ("design-both",4.5f,1f,1f,1f),("high-demand",4.8f,1f,1f,1f),("reduced-feed",4.5f,1f,1f,.85f)}) {
            var supply=new Dictionary<string,float>{
                {"coalDumpControl.EXT_IN",.5f},{"waterDetector.STATE_EXT_IN",0},{"exhaust.AIR_FLOW",12},
                {"traction.FORWARD_SPEED_EXT_IN",113f/3.6f},{"oilValve.EXT_IN",1},{"fiveATOilSupply.MASTER",1},{"atomizer.OUT",10},{"damper.EXT_IN",1},
                {"tenderCoal.AMOUNT",FuelLitres},{"tenderCoal.CONSUME_EXT_IN",0},
                {"injector.EXT_IN",test.Item5/1.5f},{"blowdown.EXT_IN",0},
                {"tenderWater.AMOUNT",46000},{"tenderWater.CONSUME_EXT_IN",0},
                {"fiveATCylinderSteamMass.OUT",test.Item2},{"exhaust.STEAM_CONSUMPTION",0},
                {"fiveATBus.ZERO_STEAM",0},{"dynamoControl.EXT_IN",test.Item3},{"compressorControl.EXT_IN",test.Item4},
                {"compressor.ACTIVATION_SIGNAL_EXT_IN",1},{"compressor.MAIN_RES_PRESSURE_NORMALIZED",.9125f}};
            using(var g=new PhysicsGraph(prefab,new[]{"fiveATGatedOilFeed","oilBurner","firebox","boiler","fiveATPhysics","fiveATBoilerHeat","compressor","dynamo","steamConsumptionCalculator","fiveATBurnerAir","fiveATBurnerDamper","fiveATDampedBurnerAir","fiveATCombustionAir"},supply,(id,def)=>{
                if(id=="boiler"){SetField(def,"spawnPressure",22f);SetField(def,"spawnWaterLevel",5000f*(1.04f+22f*(.00943f-22f*.000129f)));}
            })) {
                NativeSet(g.ports["firebox.COAL_CONTROL_EXT_IN"],BurnerBufferKg);NativeSet(g.ports["firebox.IGNITION_EXT_IN"],1);
                SetField(g.sims["oilBurner"],"_rate",RatedFuelLitresPerSecond);SetField(g.sims["firebox"],"combustionRate",RatedFuelThermalWatts/32000000f);
                NativeSet(g.ports["firebox.TEMPERATURE"],1400);NativeSet(g.ports["firebox.HEAT"],RatedFuelThermalWatts*.82f);
                double fuel=0,water=0,steam=0,compressorSteam=0,turbineSteam=0;const float dt=.1f;
                float massStart=g.Read("boiler.WATER_MASS");
                for(int i=0;i<9000;i++) {
                    // Repeat the native measured ~110 s charge/~190 s idle duty. The separate
                    // governor integration above owns the actual brake/pressure feedback test.
                    NativeSet(g.ports["compressor.ACTIVATION_SIGNAL_EXT_IN"],i%3000<1100?1:0);
                    NativeSet(g.ports["compressor.MAIN_RES_PRESSURE_NORMALIZED"],Mathf.Lerp(.9125f,1,Mathf.Clamp01((i%3000)/1100f)));
                    g.Tick(dt);fuel+=g.Read("tenderCoal.CONSUME_EXT_IN");water+=g.Read("tenderWater.CONSUME_EXT_IN");
                    NativeSet(g.ports["tenderCoal.CONSUME_EXT_IN"],0);NativeSet(g.ports["tenderWater.CONSUME_EXT_IN"],0);
                    steam+=g.Read("steamConsumptionCalculator.OUT")*dt;compressorSteam+=g.Read("compressor.STEAM_CONSUMPTION")*dt;turbineSteam+=g.Read("dynamo.STEAM_CONSUMPTION")*dt;
                }
                float pressure=g.Read("boiler.PRESSURE"),mass=g.Read("boiler.WATER_MASS");
                report.AppendLine("THERMAL "+test.Item1+": 900 s; cylinder="+test.Item2+" kg/s, final="+pressure+" bar abs; fuel="+fuel+" L; feed="+water+" kg; turbine="+turbineSteam+" kg; compressor="+compressorSteam+" kg; metered steam="+steam+" kg; vessel mass="+mass+" kg; total boiler mass loss incl native safety="+(massStart+water-mass)+" kg; recovery=0.");
                check(!float.IsNaN(pressure) && pressure>1 && Math.Abs(fuel/900-RatedFuelLitresPerSecond)<.01,"hot thermal "+test.Item1+" remains finite with unchanged firing calibration");
                check(Math.Abs(steam-(test.Item2*900+turbineSteam+compressorSteam))<.1,"thermal "+test.Item1+" debits cylinder plus auxiliary steam once");
                if(test.Item1=="design-both")check(pressure>=21.9f,"design cylinder demand plus cycling auxiliaries sustains approximately 21 bar gauge");
                if(test.Item1=="high-demand")check(pressure<21.9f,"demand above rated evaporation reduces pressure; no hidden power uplift");
                if(test.Item1=="reduced-feed")check(mass<4800,"insufficient feedwater reduces boiler inventory despite hot fire");
            }
        }
    }
    public static void CheckAuxiliaries()
    {
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve=(sender,e)=>{foreach(string d in new[]{managed,ccl}){string p=Path.Combine(d,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        var report=new StringBuilder();var ledger=new StringBuilder("case,time_s,pressure_gauge_or_loco_MJ,steam_kg_s_or_tender_MJ,cumulative_steam_kg_or_load_W\n");
        int code=0,count=0;Action<bool,string> check=(ok,msg)=>{report.AppendLine((ok?"PASS ":"FAIL ")+msg);count++;if(!ok)code=1;};
        try {
            Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));Assembly.LoadFrom(Path.Combine(managed,"DV.BrakeSystem.dll"));Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab");
            using(var g=AuxGraph(prefab,.1f,1)) {
                RunAux(g,5);check(g.Read("compressor.PRODUCTION_RATE")==0 && g.Read("dynamo.DYNAMO_FLOW_NORMALIZED")==0,"cold boiler produces no air or electricity");
                NativeSet(g.ports["boiler.PRESSURE"],22);NativeSet(g.ports["compressorControl.EXT_IN"],0);NativeSet(g.ports["dynamoControl.EXT_IN"],0);
                RunAux(g,2);check(g.Read("compressor.PRODUCTION_RATE")==0 && g.Read("dynamo.STEAM_CONSUMPTION")==0,"AIR and GENERATOR off close steam admission");
                NativeSet(g.ports["compressorControl.EXT_IN"],1);NativeSet(g.ports["dynamoControl.EXT_IN"],1);RunAux(g,2);
                check(Mathf.Abs(g.Read("compressor.PRODUCTION_RATE")-9.6f)<.01f && Mathf.Abs(g.Read("compressor.STEAM_CONSUMPTION")-.0576f)<.0001f,"native compressor at 7.3 bar gauge: 9.6 bar-L/s, 0.0576 kg/s");
                // 100 s keeps the 1 MJ bank below full so net charging stays measurable.
                var normal=AuxLoadRun(g,100);
                check(Math.Abs(normal[1]-400.625)<.02 && normal[0]>4500 && normal[0]<4650,"100 s all continuous loads: "+normal[1]+" W; measured net charge "+normal[0]+" W");
                check(Math.Abs(normal[2]-.1)<.00001,"operating turbine consumes 0.1 kg/s");
                NativeSet(g.ports["bellControl.EXT_IN"],1);RunAux(g,2);
                check(Mathf.Abs(g.Read("fiveATPower.OUTPUT")-480.625f)<.02f,"continuous buzzer worst-case total 480.625 W");
                g.Fuse("fiveATFuse.AUX",false);RunAux(g,2);check(Mathf.Abs(g.Read("fiveATPower.OUTPUT")-375.625f)<.02f,"AUX removes 90 W wipers and 15 W controls");
                g.Fuse("fiveATFuse.LIGHTS",false);RunAux(g,2);check(Mathf.Abs(g.Read("fiveATPower.OUTPUT")-80)<.02f,"LIGHTS isolates all lamps independently");
                g.Fuse("fiveATFuse.BUZZER",false);RunAux(g,2);check(g.Read("fiveATPower.OUTPUT")<.001f,"BUZZER branch isolates sound and demand");
                check(g.Read("compressor.PRODUCTION_RATE")>9,"all electrical branch fuses open leave mechanical air pump running");
                g.Fuse("fiveATFuse.MAIN",false);var open=AuxLoadRun(g,60);
                check(open[0]>4900 && open[1]==0,"MAIN open still charges battery at 5 kW with zero switched demand");
                NativeSet(g.ports["boiler.PRESSURE"],1);RunAux(g,1);
                check(g.Read("compressor.PRODUCTION_RATE")==0 && g.Read("dynamo.STEAM_CONSUMPTION")==0,"steam loss stops compressor and turbine without useful coast");
            }
            using(var g=AuxGraph(prefab,.5f,22,0)) {
                var run=AuxLoadRun(g,600);check(run[0]<-390 && run[0]>-410,"generator off: 10 min measured battery discharge "+(-run[0])+" W");
                NativeSet(g.ports["dynamoControl.EXT_IN"],.01f);RunAux(g,2);
                check(g.Read("dynamo.DYNAMO_FLOW_NORMALIZED")==1,"GENERATOR is native on/off admission, not a proportional output regulator");
                NativeSet(g.ports["boiler.PRESSURE"],11.5f);RunAux(g,2);
                check(Mathf.Abs(g.Read("compressor.PRODUCTION_RATE")-4.8f)<.01,"half design steam head gives half compressor delivery");
            }
            using(var g=AuxGraph(prefab,0,22,0)) {
                RunAux(g,2);check(!g.FuseState("fiveATFuse.MAIN") && g.Read("fiveATBattery.VOLTAGE")==0,"flat battery trips MAIN");
                check(g.Read("compressor.PRODUCTION_RATE")>9,"flat battery does not stop steam air pump");
                NativeSet(g.ports["dynamoControl.EXT_IN"],1);RunAux(g,600);
                check(g.Read("fiveATCharge.AMOUNT")>LocoBatteryMJ-.01f && !g.FuseState("fiveATFuse.MAIN"),"flat battery fully recharges in 10 min without automatic MAIN reset");
                g.Fuse("fiveATFuse.MAIN",true);RunAux(g,1);check(g.Read("fiveATBattery.VOLTAGE")>60 && g.Read("fiveATPower.OUTPUT")>400,"deliberate MAIN reset restores consumers");
            }
            using(var g=AuxGraph(prefab,.9f,22,1)) {
                var reader=NativeField(g.sims["fiveATBattery"],"powerReader");
                var overload=NativePort("syntheticLoad",6000);
                SetField(reader,"port",null); // Bench-only replacement; native references reject double connection.
                reader.GetType().GetMethod("SetPortReference").Invoke(reader,new[]{overload});
                var run=AuxLoadRun(g,600);
                check(run[0]<-990 && run[0]>-1010,"synthetic 6 kW overload draws the 1 kW shortfall from storage");
                NativeSet(overload,400000);RunAux(g,1);
                check(!g.FuseState("fiveATFuse.MAIN"),"native battery voltage-collapse protection trips MAIN under a synthetic excessive load");
            }
            using(var g=AuxGraph(prefab,LocoBatteryMJ-.01f)) {
                g.Fuse("fiveATFuse.MAIN",false);RunAux(g,600);
                check(g.Read("fiveATCharge.AMOUNT")==LocoBatteryMJ,"generator delivery is clamped when battery is full");
                var fuses=g.sims["fiveATFuse"];
                g.Fuse("fiveATFuse.LIGHTS",false);g.Fuse("fiveATFuse.AUX",false);
                var saved=fuses.GetType().GetMethod("GetSaveStateData").Invoke(fuses,null);
                g.Fuse("fiveATFuse.LIGHTS",true);g.Fuse("fiveATFuse.AUX",true);
                fuses.GetType().GetMethod("SetSaveStateData").Invoke(fuses,new[]{saved});
                check(!g.FuseState("fiveATFuse.LIGHTS") && !g.FuseState("fiveATFuse.AUX") && g.fuses.ContainsKey("fiveATFuse.RESERVED"),"five-slot native fuse save round trip preserves branch states and retired slot compatibility");
            }
            using(var g=AuxGraph(prefab,LocoBatteryMJ*.1f,22,0))using(var sharing=new NativeSharingBench(g,TenderBatteryMJ)) {
                for(int i=0;i<1200;i++){g.Tick(.5f);sharing.Tick(.5f);}
                check(g.Read("fiveATCharge.AMOUNT")>LocoBatteryMJ*.5f && sharing.Amount<TenderBatteryMJ*.87f,"charged tender supports depleted locomotive bank through actual CCL sharing");
            }
            using(var g=AuxGraph(prefab))using(var sharing=new NativeSharingBench(g)) {
                const float dt=.5f;float previous=g.Read("fiveATCharge.AMOUNT")+sharing.Amount;bool monotonic=true;
                for(int i=0;i<18000;i++) {
                    // One second of buzzer every minute; all normal lamps and wipers remain on.
                    NativeSet(g.ports["bellControl.EXT_IN"],i%120<2?1:0);g.Tick(dt);sharing.Tick(dt);
                    float total=g.Read("fiveATCharge.AMOUNT")+sharing.Amount;
                    if(total+1e-5f<previous)monotonic=false;previous=total;
                    if(i%120==0)ledger.AppendLine("coupled-charge,"+(i*dt)+","+g.Read("fiveATCharge.AMOUNT")+","+sharing.Amount+","+g.Read("fiveATPower.OUTPUT"));
                }
                check(monotonic && g.Read("fiveATCharge.AMOUNT")>LocoBatteryMJ-.005f && sharing.Amount>TenderBatteryMJ-.005f,"150 min native battery + actual CCL sharing: both banks recharge under lights, wipers and intermittent buzzer");
                check(g.Read("fiveATCharge.AMOUNT")<=LocoBatteryMJ && sharing.Amount<=TenderBatteryMJ,"both battery banks stay within capacity");
                sharing.Connect(false);float tenderBefore=sharing.Amount;NativeSet(g.ports["dynamoControl.EXT_IN"],0);for(int i=0;i<1200;i++){g.Tick(dt);sharing.Tick(dt);}
                check(sharing.Amount==tenderBefore && g.Read("fiveATCharge.AMOUNT")<LocoBatteryMJ-.1f,"disconnected tender does not supply or receive charge");
                sharing.Connect(true);float sumBefore=g.Read("fiveATCharge.AMOUNT")+sharing.Amount;for(int i=0;i<1200;i++){g.Tick(dt);sharing.Tick(dt);}
                float expected=sumBefore-400.625f*600/1e6f;
                check(Mathf.Abs(g.Read("fiveATCharge.AMOUNT")+sharing.Amount-expected)<.03,"reconnection shares energy without a new source");
            }
            CompressorGovernorCheck(prefab,check,ledger);
            AuxiliaryThermalCheck(prefab,check,report);
            // Characterise the proposed direct-return path before permitting it in a pack.
            // ResourceContainer uses floats: small packets can round UP at a nearly full tender.
            foreach(float dt in new[]{.02f,.1f,.5f}) {
                var water=NativeContainer(45000,46000);var inlet=NativeField(water,"refillExtIn");
                for(int i=0;i<Mathf.RoundToInt(600/dt);i++) NativeSet(inlet,(.1f*.95f+.0576f*.9f)*dt);
                float returned=NativeValue(NativeField(water,"amountReadOut"))-45000;
                report.AppendLine("RESEARCH direct hotwell return dt="+dt+": consumed 94.56 kg, intended return 88.104 kg, stored "+returned+" kg. This unsafe direct-return graph is NOT exported.");
            }
        } catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        report.AppendLine("Checks: "+count+"; exit code: "+code+". Native component integration; full game coupling/UI/audio/save acceptance remains pending.");
        File.WriteAllText(OutPath("build_out/native-auxiliary-checks.txt"),report.ToString());
        File.WriteAllText(OutPath("build_out/native-auxiliary-ledger.csv"),ledger.ToString());
        EditorApplication.Exit(code);
    }
}


