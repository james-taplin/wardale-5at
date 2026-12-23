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
    static void NativeSet(object port,float value) => port.GetType().GetProperty("Value").SetValue(port,value);
    static Component MapNativeDefinition(Component proxy, GameObject holder, bool useImporter=false)
    {
        string name=proxy.GetType().Name;
        string type=name=="ConstantMultiplierOffsetDefinition" ? "CCL.Importer.Components.Simulation.ConstantMultiplierOffsetDefinitionInternal" :
            new[]{"SteamMechanicalStokerDefinition","TickingOutputDefinition","MultipleFuseLogicDefinition"}.Contains(name) ? "CCL.Importer.Components.Simulation."+name+"Internal" :
            "LocoSim.Definitions."+name.Replace("Proxy","");
        var native=holder.AddComponent(T(type));
        if(useImporter) {
            ImportMapComponent(proxy,native);
            return native;
        }
        // Map the isolated simulator fields directly. CCL's global AutoMapper initialization
        // scans unrelated game/UI types unavailable in an editor-only native assembly bench.
        foreach(var field in native.GetType().GetFields(BindingFlags.Public|BindingFlags.Instance)) {
            var source=proxy.GetType().GetField(field.Name,BindingFlags.Public|BindingFlags.Instance);
            if(source!=null) field.SetValue(native,ConvertNativeField(source.GetValue(proxy),field.FieldType));
        }
        if(name=="ConfigurablePortsDefinitionProxy") {
            var rows=((IEnumerable)NativeField(proxy,"Ports")).Cast<object>().ToArray();
            var ports=Array.CreateInstance(T("LocoSim.Definitions.PortDefinition"),rows.Length);
            for(int i=0;i<rows.Length;i++) ports.SetValue(ConvertNativeField(NativeField(rows[i],"Port"),T("LocoSim.Definitions.PortDefinition")),i);
            SetField(native,"ports",ports); SetField(native,"startingValues",rows.Select(x=>(float)NativeField(x,"StartingValue")).ToArray());
        }
        return native;
    }
    static object ConvertNativeField(object source,Type target)
    {
        if(source==null)return null;
        if(target.IsInstanceOfType(source))return source;
        if(target.IsEnum)return Enum.ToObject(target,Convert.ToInt32(source));
        if(target.IsArray){var rows=((IEnumerable)source).Cast<object>().ToArray();var arr=Array.CreateInstance(target.GetElementType(),rows.Length);for(int i=0;i<rows.Length;i++)arr.SetValue(ConvertNativeField(rows[i],target.GetElementType()),i);return arr;}
        if(target.Name=="PortDefinition")return Activator.CreateInstance(target,Enum.ToObject(T("LocoSim.Definitions.PortType"),Convert.ToInt32(NativeField(source,"type"))),Enum.ToObject(T("LocoSim.Definitions.PortValueType"),Convert.ToInt32(NativeField(source,"valueType"))),(string)NativeField(source,"ID"));
        if(target.Name=="PortReferenceDefinition")return Activator.CreateInstance(target,Enum.ToObject(T("LocoSim.Definitions.PortValueType"),Convert.ToInt32(NativeField(source,"valueType"))),(string)NativeField(source,"ID"),(bool)NativeField(source,"writeAllowed"));
        if(target.Name=="FuseDefinition")return Activator.CreateInstance(target,(string)NativeField(source,"id"),(bool)NativeField(source,"initialState"),(float)NativeField(source,"offValue"));
        if(target.FullName=="LocoSim.Definitions.MultiplePortDecoderEncoderDefinition+FloatArray") {
            var row=Activator.CreateInstance(target);
            target.GetField("array").SetValue(row,((float[])NativeField(source,"array")).Clone());
            return row;
        }
        throw new InvalidOperationException("Unmapped native field: "+source.GetType()+" -> "+target);
    }
    sealed class PhysicsGraph : IDisposable
    {
        public readonly Dictionary<string,object> ports=new Dictionary<string,object>();
        public readonly Dictionary<string,object> sims=new Dictionary<string,object>();
        public readonly Dictionary<string,object> fuses=new Dictionary<string,object>();
        readonly List<object> order=new List<object>();
        readonly GameObject holder=new GameObject("Native physics graph verification");
        public PhysicsGraph(GameObject prefab, IEnumerable<string> selected, Dictionary<string,float> supplied, Action<string,Component> configure=null, bool useImporter=false, bool burner098=false, float startupSetting=1f)
        {
            var sim=prefab.transform.Find("[sim]"); var conn=sim.GetComponent(T(SimPrefix+"SimConnectionsDefinitionProxy"));
            var names=new HashSet<string>(selected); var refs=new Dictionary<string,object>();
            foreach(Component proxy in (IEnumerable)NativeField(conn,"executionOrder")) {
                string id=useImporter?(string)NativeField(proxy,"ID"):Get<string>(proxy,"ID"); if(!names.Contains(id)) continue;
                object native;
                if(proxy.GetType().Name=="ResourceContainerProxy") {
                    native=Activator.CreateInstance(T("LocoSim.Implementations.ResourceContainer"),id,
                        Enum.ToObject(T("LocoSim.Resources.ResourceContainerType"),Get<int>(proxy,"type")),Get<float>(proxy,"defaultValue"),Get<float>(proxy,"capacity"),
                        NativePortDef("REFILL_EXT_IN","EXTERNAL_IN"),NativePortDef("CONSUME_EXT_IN","EXTERNAL_IN"),
                        NativePortDef("AMOUNT","READONLY_OUT"),NativePortDef("NORMALIZED","READONLY_OUT"),NativePortDef("CAPACITY","READONLY_OUT"));
                } else {
                    Component def;
                    if (burner098 && id == "oilValve") {
                        def = holder.AddComponent(T("Wardale5AT.BurnerDefinition"));
                        SetField(def, "ID", "oilValve");
                    } else def=MapNativeDefinition(proxy,holder,useImporter);
                    configure?.Invoke(id,def); native=def.GetType().GetMethod("InstantiateImplementation").Invoke(def,null);
                }
                order.Add(native); sims.Add(id,native);
                foreach(var f in (IEnumerable)native.GetType().GetMethod("GetAllFuses").Invoke(native,null)) fuses.Add((string)NativeField(f,"id"),f);
                foreach(var p in (IEnumerable)native.GetType().GetMethod("GetAllPorts").Invoke(native,null)) ports.Add((string)NativeField(p,"id"),p);
                foreach(var p in (IEnumerable)native.GetType().GetMethod("GetAllPortReferences").Invoke(native,null)) refs.Add((string)NativeField(p,"id"),p);
                var gp=Activator.CreateInstance(T("LocoSim.Implementations.SimGameParams"),false,false,false,1f,startupSetting);
                native.GetType().GetMethod("SetGameParams").Invoke(native,new[]{gp});
            }
            foreach(var pair in supplied) if(!ports.ContainsKey(pair.Key)) ports.Add(pair.Key,NativePort(pair.Key,pair.Value,pair.Key.EndsWith("EXT_IN")?"EXTERNAL_IN":"READONLY_OUT"));
            foreach(var row in (IEnumerable)NativeField(conn,"portReferenceConnections")) {
                string id=(string)NativeField(row,"portReferenceId"), input=(string)NativeField(row,"portId");
                if(!refs.ContainsKey(id)) continue;
                if(!ports.ContainsKey(input)) throw new InvalidOperationException("Missing native bench source "+input+" -> "+id);
                refs[id].GetType().GetMethod("SetPortReference").Invoke(refs[id],new[]{ports[input]});
            }
            if (burner098) foreach (var pair in (IEnumerable)T("Wardale5AT.Burner").GetProperty("ReferenceConnections").GetValue(null,null)) {
                string id=(string)pair.GetType().GetProperty("Key").GetValue(pair,null), input=(string)pair.GetType().GetProperty("Value").GetValue(pair,null);
                if (refs.ContainsKey(id)) {
                    if (!ports.ContainsKey(input)) throw new InvalidOperationException("Missing burner bench input " + input);
                    refs[id].GetType().GetMethod("SetPortReference").Invoke(refs[id], new[]{ports[input]});
                }
            }
            foreach(var row in (IEnumerable)NativeField(conn,"connections")) {
                string input=(string)NativeField(row,"fullPortIdIn"),output=(string)NativeField(row,"fullPortIdOut");
                if(!ports.ContainsKey(input) || !ports.ContainsKey(output)) continue;
                if(NativeField(ports[output],"type").ToString()!="OUT" || NativeField(ports[input],"type").ToString()!="IN") throw new InvalidOperationException("Incorrect native connection type: "+output+" -> "+input);
                if(!NativeField(ports[output],"valueType").Equals(NativeField(ports[input],"valueType"))) throw new InvalidOperationException("Native torque units differ");
                ports[output].GetType().GetMethod("ConnectPort").Invoke(ports[output],new[]{ports[input]});
            }
            foreach(var native in order) {
                foreach(var f in (IEnumerable)native.GetType().GetMethod("GetAllFuseReferences").Invoke(native,null))
                    f.GetType().GetMethod("SetFuse").Invoke(f,new[]{fuses[(string)NativeField(f,"fuseId")]});
                native.GetType().GetMethod("InitializationAfterConnecting").Invoke(native,null);
            }
            // Feed owned input ports after subscription. External constants retain their
            // initial value without an artificial change event, exactly as in the game.
            foreach(var pair in supplied) NativeSet(ports[pair.Key],pair.Value);
        }
        public void Tick(float dt) { foreach(var sim in order) sim.GetType().GetMethod("Tick").Invoke(sim,new object[]{dt}); }
        public float Read(string id)=>NativeValue(ports[id]);
        public void Fuse(string id,bool on)=>fuses[id].GetType().GetMethod("ChangeState").Invoke(fuses[id],new object[]{on});
        public bool FuseState(string id)=>(bool)fuses[id].GetType().GetProperty("State").GetValue(fuses[id]);
        public void Dispose()=>Object.DestroyImmediate(holder);
    }
    static void ThermalCheck(GameObject prefab, Action<bool,string> check, bool matchHotFeedwaterDemand = false)
    {
        float evaporation=17000f/3600f;
        if (matchHotFeedwaterDemand) {
            // Independent energy balance from the installed native steam tables.
            // Keep the historical 17 t/h case too: excess heat must vent, consuming water.
            var tables=T("LocoSim.Implementations.SteamTables");
            float steam=(float)tables.GetMethod("SteamSpecificEnthalpy").Invoke(null,new object[]{22f});
            float cold=(float)tables.GetMethod("WaterSpecificEnthalpyByTemp").Invoke(null,new object[]{105f});
            float hot=(float)tables.GetMethod("WaterSpecificEnthalpyByTemp").Invoke(null,new object[]{120f});
            evaporation *= (steam-cold)/(steam-hot);
        }
        var supply=new Dictionary<string,float> {
            {"coalDumpControl.EXT_IN",.5f},{"waterDetector.STATE_EXT_IN",0},{"exhaust.AIR_FLOW",12},
            {"traction.FORWARD_SPEED_EXT_IN",113f/3.6f},{"oilValve.EXT_IN",1},{"fiveATOilSupply.MASTER",1},{"atomizer.OUT",10},{"damper.EXT_IN",1},
            {"tenderCoal.AMOUNT",FuelLitres},{"tenderCoal.CONSUME_EXT_IN",0},
            {"injector.EXT_IN",evaporation/(17000f/3600f*1.5f)},{"blowdown.EXT_IN",0},
            {"steamConsumptionCalculator.OUT",evaporation},{"tenderWater.AMOUNT",46000},{"tenderWater.CONSUME_EXT_IN",0}
        };
        using(var graph=new PhysicsGraph(prefab,new[]{"fiveATGatedOilFeed","oilBurner","firebox","boiler","fiveATPhysics","fiveATBoilerHeat","fiveATBurnerAir","fiveATBurnerDamper","fiveATDampedBurnerAir","fiveATCombustionAir"},supply,(id,def)=>{
            if(id=="boiler") {
                check(Math.Abs((float)NativeField(def,"defaultFeedwaterTemperature")-120f)<.001f,"native boiler default feedwater is 120 C in 0.2.0");
                SetField(def,"spawnPressure",22f);SetField(def,"spawnWaterLevel",5000f*(1.04f+22f*(.00943f-22f*.000129f)));
            }
        })) {
            NativeSet(graph.ports["firebox.COAL_CONTROL_EXT_IN"],BurnerBufferKg);
            NativeSet(graph.ports["firebox.IGNITION_EXT_IN"],1);
            // This is a hot, established-fire balance test, not a cold burner ramp-up.
            SetField(graph.sims["oilBurner"],"_rate",RatedFuelLitresPerSecond);
            SetField(graph.sims["firebox"],"combustionRate",RatedFuelThermalWatts/32000000f);
            NativeSet(graph.ports["firebox.TEMPERATURE"],1400);
            NativeSet(graph.ports["firebox.HEAT"],RatedFuelThermalWatts*.82f);
            double fuel=0,water=0,vented=0;float heat=0;int samples=0; const float step=.1f;
            for(int i=0;i<18000;i++) {
                graph.Tick(step);fuel+=graph.Read("tenderCoal.CONSUME_EXT_IN");water+=graph.Read("tenderWater.CONSUME_EXT_IN");
                vented+=graph.Read("boiler.SAFETY_VALVE_NORMALIZED")*6f*step;
                NativeSet(graph.ports["tenderCoal.CONSUME_EXT_IN"],0);NativeSet(graph.ports["tenderWater.CONSUME_EXT_IN"],0);
                if(i>6000){heat+=graph.Read("fiveATBoilerHeat.OUT");samples++;}
            }
            float pressure=graph.Read("boiler.PRESSURE");
            check(Mathf.Abs(graph.Read("fiveATPhysics.FEED_TEMP")-120f)<.001f,"live native feedwater signal is 120 C");
            check(Mathf.Abs(pressure-22)<.15f,"30 min hot boiler, "+(evaporation*3600)+" kg/h steam demand: final "+pressure+" bar absolute");
            check(Math.Abs(fuel/1800-RatedFuelLitresPerSecond)<.01,"actual CCL burner fuel "+(fuel/1800)+" L/s");
            check(Math.Abs(water-evaporation*1800)<2,"30 min actual native feedwater consumption "+water+" kg matches delivery, with no water recovery");
            float finalMass=graph.Read("boiler.WATER_MASS");
            check(Math.Abs(finalMass-(5000+water-evaporation*1800-vented))<35,"native water conservation includes safety-valve loss: final "+finalMass+" kg, vented "+vented+" kg");
            if(matchHotFeedwaterDemand) {
                check(Mathf.Abs(finalMass-5000)<35 && vented<5,"matched 120 C heat balance maintains boiler water without safety-valve waste");
                check(evaporation*3600>17400 && evaporation*3600<17600,"120 C native heat balance supports about 2.9% more steam at unchanged fuel flow");
            } else check(vented>35 && finalMass<4965,"historical 17 t/h demand vents the additional 120 C heat; it is no longer a balanced load");
            check(Mathf.Abs(heat/samples-11158500)<200000,"native firebox/boiler heat near 11.16 MW: "+heat/samples);
        }
    }
    static string[] PhysicsNodeNames(GameObject prefab)
    {
        var nodes=prefab.transform.Find("[sim]").Cast<Transform>().ToArray();
        int first=Array.FindIndex(nodes,x=>x.name=="fiveATPhysics");
        if(first<0) throw new InvalidOperationException("Physics graph not built");
        return nodes.Skip(first).Select(x=>x.name).Concat(new[]{"steamEngine","traction"}).ToArray();
    }
    static float[] PhysicsPoint(GameObject prefab,float speed,float cut,float throttle,float pressure,float dt)
    {
        var supply=new Dictionary<string,float> {
            {"throttle.EXT_IN",throttle},{"reverser.REVERSER",Mathf.Sign(cut)*(Mathf.Abs(cut)-.05f)/.7f},
            {"cylinderCock.EXT_IN",0},{"boiler.PRESSURE",pressure},{"boiler.TEMPERATURE",217},
            {"boiler.OUTLET_STEAM_QUALITY",1},{"firebox.TEMPERATURE",1400},{"firebox.HEAT",RatedFuelThermalWatts*.82f},
            {"lubricator.LUBRICATION_NORMALIZED",1},{"traction.WHEEL_SPEED_KMH_EXT_IN",speed},
            {"traction.WHEEL_RPM_EXT_IN",speed/3.6f/(2*Mathf.PI*.94f)*60}
        };
        using(var graph=new PhysicsGraph(prefab,PhysicsNodeNames(prefab),supply)) {
            float force=0,steam=0,ind=0;int count=0;
            for(int i=0;i<Mathf.RoundToInt(90/dt);i++) { graph.Tick(dt); if(i*dt>=30) {
                force+=graph.Read("traction.TORQUE_IN")/.94f/1000;steam+=graph.Read("fiveATCylinderSteamMass.OUT");
                ind+=graph.Read("fiveATReverseTorqueLimit.OUT")/.94f/1000;count++;
            }}
            force/=count;steam/=count;ind/=count;
            float rolling=.002f*.5f*142200f*9.81f/1000;
            return new[]{speed,cut,throttle,pressure,dt,force,force*speed/3.6f,steam,Mathf.Max(0,Mathf.Abs(force)-rolling)*Mathf.Abs(speed)/3.6f,Mathf.Abs(ind*speed/3.6f)};
        }
    }
    public static void CheckPhysics()
    {
        string managed=@"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data\Managed",ccl=@"B:\SteamLibrary\steamapps\common\Derail Valley\Mods\DVCustomCarLoader";
        ResolveEventHandler resolve=(sender,e)=>{foreach(string dir in new[]{managed,ccl}){string p=Path.Combine(dir,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        var csv=new StringBuilder("speed_kmh,cutoff,throttle,pressure_abs,step_s,rail_kN,rail_kW,cylinder_steam_kg_s,estimated_drawbar_kW,limited_indicated_kW\n");
        var report=new StringBuilder(); int code=0,count=0;
        Action<bool,string> check=(ok,msg)=>{report.AppendLine((ok?"PASS ":"FAIL ")+msg);count++;if(!ok)code=1;};
        try {
            Assembly.LoadFrom(Path.Combine(managed,"DV.Simulation.dll"));Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_template.prefab");
            CheckSuperheatedSteam(prefab,check);
            using(var idleGraph=new PhysicsGraph(prefab,new[]{"fiveATIdleLoad"},new Dictionary<string,float>{{"fiveATBus.ONE",1}})) {
                idleGraph.Tick(.02f);check(Mathf.Abs(idleGraph.Read("fiveATIdleLoad.OUT")-15)<.001f,"constant standing electrical load is evaluated to 15 W");
            }
            Func<float,float,float,float,float,float[]> sample=(speed,cut,throttle,pressure,dt)=>{var p=PhysicsPoint(prefab,speed,cut,throttle,pressure,dt);csv.AppendLine(string.Join(",",p.Select(x=>x.ToString("G9",CultureInfo.InvariantCulture))));return p;};
            var rated=sample(113,.255f,1,22,.02f);
            check(Mathf.Abs(rated[8]-1890)<19,"113 km/h, 25.5% cutoff: estimated drawbar "+rated[8]+" kW (target 1890)");
            check(Mathf.Abs(rated[7]-4.5f)<.05f,"rated cylinder steam "+rated[7]+" kg/s (target 4.5)");
            var start=sample(2,.75f,1,22,.02f);check(Mathf.Abs(start[5]-146)<5,"low-speed mean rim force "+start[5]+" kN (target 146)");
            var peak=sample(167,.255f,1,22,.02f);check(Mathf.Abs(peak[9]-2580)<26,"167 km/h indicated envelope "+peak[9]+" kW (target 2580)");
            check(Mathf.Abs(peak[7]-4.5f)<.05f,"high-speed design point remains within the cylinder steam budget");
            var reverse=sample(-113,-.255f,1,22,.02f);check(reverse[5]<0 && Mathf.Abs(reverse[5]+rated[5])<.5f,"reverse torque is symmetric and signed");
            var off=sample(113,.255f,0,22,.02f);check(Mathf.Abs(off[5])<.01f,"closed regulator produces no sustained tractive force");
            var cold=sample(113,.255f,1,1,.02f);check(Mathf.Abs(cold[5])<.01f,"atmospheric boiler produces no tractive force");
            var reduced=sample(113,.255f,.25f,22,.02f);check(reduced[5]>0 && reduced[5]<rated[5]*.8f,"partial regulator reduces force");
            var low=sample(113,.255f,1,10,.02f);check(low[5]<rated[5]*.8f,"low boiler pressure reduces force");
            var finerStep=sample(113,.255f,1,22,.01f);check(Mathf.Abs(finerStep[5]-rated[5])<rated[5]*.02f,"10/20 ms force agreement within 2%");
            foreach(float speed in new[]{20f,40f,60f,80f,100f,113f,140f,167f,180f,200f})
            foreach(float cut in new[]{.15f,.255f,.4f,.6f,.75f}) {
                var p=sample(speed,cut,1,22,.02f);
                check(!p.Any(x=>float.IsNaN(x)||float.IsInfinity(x)) && p[9]<=2581,"finite bounded power at "+speed+" km/h / cutoff "+cut);
            }
            ThermalCheck(prefab,check);
            ThermalCheck(prefab,check,true);
        }catch(Exception e){code=1;report.AppendLine(e.ToString());}
        finally{AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        report.AppendLine("Checks: "+count+"; exit code: "+code+". Native assembly bench, not a game driving test.");
        File.WriteAllText(OutPath("build_out/physics-calibrated-sweep.csv"),csv.ToString());
        File.WriteAllText(OutPath("build_out/native-physics-checks.txt"),report.ToString());
        EditorApplication.Exit(code);
    }
}
