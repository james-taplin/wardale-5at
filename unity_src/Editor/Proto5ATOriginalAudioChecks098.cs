// Editor-only native integration fixture. Not shipped in the locomotive pack.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using CCL.Types;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    static readonly string[] OriginalAudioPortFields098 = {
        "chuffEventPortId", "exhaustPressurePortId", "chuffFrequencyPortId",
        "cylinderWaterNormalizedPortId", "cylinderCockControlPortId", "ashesInPipesPortId"
    };

    static object AudioField098(object obj, string field) { return obj.GetType().GetField(field, BF).GetValue(obj); }
    static void AudioSet098(object obj, string field, object value) { obj.GetType().GetField(field, BF).SetValue(obj, value); }
    static Array AudioArray098(Type type, params object[] values)
    { var a = Array.CreateInstance(type, values.Length); for (int i=0;i<values.Length;i++) a.SetValue(values[i],i); return a; }
    static Type AudioNested098(string nested) { return T("DV.ModularAudioCar.ChuffClipsSimReader+"+nested); }

    // Explicit native construction boundary: the complete installed CCL mapper
    // cannot initialize in this legacy Editor (an unrelated newer proxy type is
    // unavailable). One isolated-profile attempt also failed in Cecil metadata
    // writing. We do not claim that this fixture exercises CCL conversion.
    static void AudioConstructNative098(GameObject sound)
    {
        foreach(var proxy in sound.GetComponentsInChildren(T("CCL.Types.Proxies.Audio.DopplerProxy"),true).Cast<Component>().ToArray()) {
            proxy.gameObject.AddComponent(T("DV.DopplerEffects.Doppler"));
            Object.DestroyImmediate(proxy);
        }
        foreach(var proxy in sound.GetComponentsInChildren(T("CCL.Types.Proxies.Audio.LayeredAudioProxy"),true).Cast<Component>().ToArray()) {
            var native=proxy.gameObject.AddComponent(T("LayeredAudio"));
            foreach(string field in new[]{"masterVolume","linearPitchLerp","minPitch","maxPitch","randomizeStartTime"})
                AudioSet098(native,field,AudioField098(proxy,field));
            var typeField=native.GetType().GetField("type",BF);
            typeField.SetValue(native,Enum.ToObject(typeField.FieldType,Convert.ToInt32(AudioField098(proxy,"type"))));
            var authoring=((IEnumerable)AudioField098(proxy,"layers")).Cast<Component>().ToArray();
            var layers=Array.CreateInstance(T("LayeredAudio+Layer"),authoring.Length);
            for(int i=0;i<authoring.Length;i++) {
                var layer=Activator.CreateInstance(T("LayeredAudio+Layer"));
                foreach(string field in new[]{"name","volumeCurve","usePitchCurve","pitchCurve","inertia","inertialPitch","source"})
                    AudioSet098(layer,field,AudioField098(authoring[i],field));
                AudioSet098(layer,"clips",new AudioClip[0]);layers.SetValue(layer,i);
                Object.DestroyImmediate(authoring[i]);
            }
            AudioSet098(native,"layers",layers);
            // Native mixer catalogue lookup is intentionally omitted here.
            // Authoring Chuffs/Horn enum assignments are checked separately.
            Object.DestroyImmediate(proxy);
        }
        foreach(var proxy in sound.GetComponentsInChildren(T("CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy"),true).Cast<Component>().ToArray()) {
            var native=proxy.gameObject.AddComponent(T("DV.Simulation.Ports.LayeredAudioPortReader"));
            foreach(var field in native.GetType().GetFields(BindingFlags.Public|BindingFlags.Instance)) {
                var source=proxy.GetType().GetField(field.Name,BindingFlags.Public|BindingFlags.Instance);
                if(source==null)continue;
                object value=source.GetValue(proxy);if(field.FieldType.IsEnum)value=Enum.ToObject(field.FieldType,Convert.ToInt32(value));
                field.SetValue(native,value);
            }
            Object.DestroyImmediate(proxy);
        }
    }

    static object AudioConfig098(Transform parent)
    {
        var config=Activator.CreateInstance(AudioNested098("IndividualChuffAudioSourceConfig"));
        AudioSet098(config,"parent",parent);
        AudioSet098(config,"chuffFrequencyToMasterVolume",AnimationCurve.Linear(0,1,2,0));
        AudioSet098(config,"spatialCurve",AnimationCurve.Linear(0,1,1,0));
        AudioSet098(config,"pitch",1f);AudioSet098(config,"spread",30f);
        AudioSet098(config,"minDistance",3f);AudioSet098(config,"maxDistance",500f);
        return config;
    }
    static Array AudioDonorBank098(AudioClip clip)
    {
        var groups=new object[4];
        for(int i=0;i<4;i++) { groups[i]=Activator.CreateInstance(AudioNested098("OrderedChuffClips"));AudioSet098(groups[i],"chuffVariations",new[]{clip}); }
        return AudioArray098(AudioNested098("OrderedChuffClips"),groups);
    }
    static object AudioDonorLoop098(Transform reader, string name)
    {
        var node=new GameObject(name);node.transform.SetParent(reader,false);
        var audio=node.AddComponent(T("LayeredAudio"));
        AudioSet098(audio,"layers",Array.CreateInstance(T("LayeredAudio+Layer"),0));
        var loop=Activator.CreateInstance(AudioNested098("ChuffLoop"));
        AudioSet098(loop,"chuffLoop",audio);
        AudioSet098(loop,"chuffFrequencyToMasterVolume",AnimationCurve.Linear(0,0,20,0));
        return loop;
    }

    // A controlled donor-shaped native reader, rather than a game catalogue
    // imitation: native classes, ports and serialized configuration structure
    // are real; sample sentinels are candidate clips, not extracted stock audio.
    static Component AudioDonorReader098(GameObject sound, AudioClip sentinel)
    {
        var copy=sound.GetComponentInChildren(T("CCL.Types.Components.CopyChuffSystem"),true);
        var node=new GameObject("SteamChuff");node.transform.SetParent(copy.transform,false);
        var reader=node.AddComponent(T("DV.ModularAudioCar.ChuffClipsSimReader"));
        foreach(string field in OriginalAudioPortFields098) AudioSet098(reader,field,AudioField098(copy,field));
        foreach(string field in new[]{"lowPressureClips","mediumPressureClips","highPressureClips"})AudioSet098(reader,field,AudioDonorBank098(sentinel));
        var shared=AudioConfig098(node.transform); // Deliberate alias tests cloning.
        AudioSet098(reader,"regularChuffConfig",shared);AudioSet098(reader,"waterChuffConfig",shared);
        AudioSet098(reader,"ashChuffConfig",AudioConfig098(node.transform));
        AudioSet098(reader,"pressureToVolumeCurve",new AnimationCurve(new Keyframe(0,0),new Keyframe(1,0),new Keyframe(2,.6986543f),new Keyframe(11,1)));
        AudioSet098(reader,"mediumPressureThreshold",6f);AudioSet098(reader,"highPressureThreshold",9f);
        AudioSet098(reader,"waterChuffClips",new[]{sentinel});AudioSet098(reader,"ashChuffClips",new[]{sentinel});
        AudioSet098(reader,"chuffLoops",AudioArray098(AudioNested098("ChuffLoop"),AudioDonorLoop098(node.transform,"old regular 1"),AudioDonorLoop098(node.transform,"old regular 2")));
        AudioSet098(reader,"waterChuffLoops",AudioArray098(AudioNested098("ChuffLoop"),AudioDonorLoop098(node.transform,"retained water")));
        AudioSet098(reader,"ashChuffLoops",AudioArray098(AudioNested098("ChuffLoop"),AudioDonorLoop098(node.transform,"retained ash")));
        return reader;
    }

    static void AudioNativeLifecycle098(Component reader, Action<bool,string> check)
    {
        var root=new GameObject("Native audio port lifecycle boundary");root.SetActive(false);
        try {
            var conn=root.AddComponent(T("LocoSim.Definitions.SimConnectionDefinition"));
            var defs=new List<Component>();
            foreach(string id in new[]{"steamEngine","cylinderCock"}) {
                var def=root.AddComponent(T("LocoSim.Definitions.ConfigurablePortsDefinition"));
                AudioSet098(def,"ID",id);
                string[] names=id=="steamEngine" ? new[]{"CHUFF_EVENT","EXHAUST_PRESSURE","CHUFF_FREQUENCY","WATER_IN_CYLINDERS_NORMALIZED","ASHES_IN_PIPES"}:new[]{"EXT_IN"};
                AudioSet098(def,"ports",AudioArray098(T("LocoSim.Definitions.PortDefinition"),names.Select(n=>NativePortDef(n,"READONLY_OUT")).ToArray()));
                AudioSet098(def,"startingValues",names.Select(n=>n=="EXHAUST_PRESSURE"?1f:0f).ToArray());defs.Add(def);
            }
            AudioSet098(conn,"executionOrder",AudioArray098(T("LocoSim.Definitions.SimComponentDefinition"),defs.Cast<object>().ToArray()));
            foreach(string field in new[]{"connections","portReferenceConnections"}) {
                var f=conn.GetType().GetField(field,BF);f.SetValue(conn,Array.CreateInstance(f.FieldType.GetElementType(),0));
            }
            var flow=Activator.CreateInstance(T("LocoSim.Implementations.SimulationFlow"),conn,Activator.CreateInstance(T("LocoSim.Implementations.SimGameParams"),false,false,false,1f,1f));
            var car=root.AddComponent(T("TrainCar"));
            reader.GetType().GetMethod("Init").Invoke(reader,new[]{car,flow});
            check(new[]{"chuffEventPort","exhaustPressurePort","chuffFrequencyPort","cylinderWaterNormalizedPort","cylinderCockControlPort","ashesInPipesPort"}.All(n=>AudioField098(reader,n)!=null),"actual native reader Init resolves and subscribes with all six real SimulationFlow ports");
            var ports=((IEnumerable)AudioField098(flow,"AllPorts")).Cast<object>().ToArray();
            var chuff=ports.Single(p=>(string)AudioField098(p,"id")=="steamEngine.CHUFF_EVENT");
            NativeSet(chuff,1);NativeSet(chuff,0);
            check(true,"native chuff-event handler executes at the silent atmospheric/stationary boundary without port or index errors");
            reader.GetType().GetMethod("Deinit").Invoke(reader,null);
            check(AudioField098(reader,"chuffEventPort")==null && AudioField098(reader,"exhaustPressurePort")==null,"native reader Deinit releases its event/pressure subscriptions");
        }
        finally { Object.DestroyImmediate(root); }
    }

    public static void CheckOriginalAudio098()
    {
        string dir=Environment.GetEnvironmentVariable("PROTO_CHECK_OUT")??OutPath("build_out/original-audio098-checks");Directory.CreateDirectory(dir);
        string game=@"B:\SteamLibrary\steamapps\common\Derail Valley",managed=Path.Combine(game,"DerailValley_Data/Managed"),ccl=Path.Combine(game,"Mods/DVCustomCarLoader");
        string runtime=Environment.GetEnvironmentVariable("PROTO_AUDIO_RUNTIME")??OutPath("runtime/build098_audio/Wardale5ATPaints.dll");
        var report=new StringBuilder();int count=0,failures=0;GameObject working=null,empty=null;AssetBundle bundle=null;
        Action<bool,string> check=(ok,message)=>{count++;if(!ok)failures++;report.AppendLine((ok?"PASS ":"FAIL ")+message);};
        ResolveEventHandler resolve=(s,e)=>{foreach(string f in new[]{managed,ccl,Path.Combine(managed,"UnityModManager"),Path.GetDirectoryName(runtime)}){string p=Path.Combine(f,new AssemblyName(e.Name).Name+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);}return null;};
        AppDomain.CurrentDomain.AssemblyResolve+=resolve;
        try {
            foreach(string file in new[]{"Assembly-CSharp.dll","DV.Simulation.dll","DV.LayeredAudio.dll","DV.NAudio.dll"})Assembly.LoadFrom(Path.Combine(managed,file));
            Assembly.LoadFrom(Path.Combine(ccl,"CCL.Importer.dll"));Assembly.LoadFrom(runtime);
            var configure=T("Wardale5AT.OriginalAudio").GetMethod("ConfigurePrefab");
            GameObject source;
            string selected=Environment.GetEnvironmentVariable("PROTO_REVIEW_BUNDLE");
            if(!string.IsNullOrEmpty(selected)) {
                bundle=AssetBundle.LoadFromFile(selected);
                if(!bundle)throw new Exception("Cannot load selected audio bundle "+selected);
                var pack=bundle.LoadAllAssets<CustomCarPack>().Single();pack.AfterImport();
                source=pack.Cars.Single(c=>c.id=="PROTO5AT").SimAudioPrefab;
                using(var stream=File.OpenRead(selected))using(var hash=System.Security.Cryptography.SHA256.Create())
                    report.AppendLine("BUNDLE "+selected+" SHA256="+BitConverter.ToString(hash.ComputeHash(stream)).Replace("-","").ToLowerInvariant());
            } else source=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_CCL_CARS/PROTO 5AT/PROTO5AT_Sound.prefab");
            check(source!=null,"selected audio source exists");if(!source)throw new Exception("Missing sound prefab");
            var data=source.transform.Find("[sim] Engine/5AT Original Exhaust Data");
            var whistle=source.transform.Find("[sim] Engine/"+OriginalWhistleRootName098);
            check(data && whistle,"original exhaust marker and single-bell whistle exist");
            check(source.GetComponentsInChildren(T("CCL.Types.Components.CopyChuffSystem"),true).Length==1 && source.GetComponentsInChildren(T("CCL.Types.Proxies.Audio.ChuffClipsSimReaderProxy"),true).Length==0,"complete native donor reader retained; incomplete custom chuff proxy is not used");
            check(source.GetComponentsInChildren(T("CCL.Types.Components.CopyVanillaAudioSystem"),true).Cast<Component>().All(c=>Convert.ToInt32(AudioField098(c,"AudioSystem"))!=3100),"old S282 five-chime whistle is absent");
            var holders=data.GetComponentsInChildren<AudioSource>(true).Where(s=>s.transform.parent==data).ToArray();
            check(holders.Length==36 && holders.All(s=>s.clip && !s.enabled && !s.loop && !s.playOnAwake),"36 non-playing pressure/phase/variation holders are complete");
            check(holders.All(s=>s.clip.channels==1 && s.clip.frequency==48000 && s.clip.samples==23040),"all exhaust individual pulses are exact 0.48-second mono48k clips");
            foreach(int rate in new[]{12,24,36}) {
                var node=data.Find("5AT Exhaust "+rate+"Hz");var layered=node.GetComponent(T("CCL.Types.Proxies.Audio.LayeredAudioProxy"));
                var layers=((IEnumerable)AudioField098(layered,"layers")).Cast<object>().ToArray();
                check(layers.Length==3 && Convert.ToInt32(AudioField098(layered,"audioMixGroup"))==4 && !(bool)AudioField098(layered,"randomizeStartTime"),rate+"Hz loop uses three pressure layers, Chuffs mixer and deterministic starts");
                check(layers.All(l=>{var s=(AudioSource)AudioField098(l,"source");return s.clip&&s.clip.samples==192000&&s.clip.frequency==48000&&s.clip.channels==1&&s.loop&&!s.playOnAwake&&s.GetComponent(T("CCL.Types.Proxies.Audio.DopplerProxy"));}),rate+"Hz native loop source format/spatial Doppler configuration");
                check(layers.All(l=>Math.Abs(((AnimationCurve)AudioField098(l,"pitchCurve")).Evaluate(rate)-1)<.0001f&&Math.Abs(((AnimationCurve)AudioField098(l,"pitchCurve")).Evaluate(rate*2)-2)<.0001f),rate+"Hz loop pitch follows native chuff frequency divided by base frequency");
                bool bounded=true;for(int p=0;p<=500;p++){float sum=layers.Sum(l=>((AnimationCurve)AudioField098(l,"volumeCurve")).Evaluate(p*.05f));bounded&=sum>=-.0001f&&sum<=.8001f;if(p==0)bounded&=sum==0;}
                check(bounded,rate+"Hz pressure-layer sum stays silent at atmosphere and within intended gain");
            }
            var whistleProxy=whistle.GetComponent(T("CCL.Types.Proxies.Audio.LayeredAudioProxy"));
            var whistleLayers=((IEnumerable)AudioField098(whistleProxy,"layers")).Cast<object>().ToArray();
            check(whistleLayers.Length==2 && Convert.ToInt32(AudioField098(whistleProxy,"audioMixGroup"))==12,"single-bell whistle retains its combined body plus an exact second-harmonic bloom on native Horn mixer");
            var wreaders=whistle.GetComponents(T("CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy"));
            check(wreaders.Length==2&&(string)AudioField098(wreaders[0],"portId")=="boiler.PRESSURE"&&Convert.ToInt32(AudioField098(wreaders[0],"updateType"))==2&&(string)AudioField098(wreaders[1],"portId")=="exhaust.WHISTLE_FLOW_NORMALIZED"&&Convert.ToInt32(AudioField098(wreaders[1],"updateType"))==1,"whistle pitch reads boiler pressure before independent native-flow volume reader initialization");
            check(whistleLayers.All(l=>{var s=(AudioSource)AudioField098(l,"source");var c=(AnimationCurve)AudioField098(l,"pitchCurve");return s.clip&&s.clip.samples==288000&&s.clip.channels==1&&s.clip.frequency==48000&&s.loop&&!s.playOnAwake&&Math.Abs(c.Evaluate(0)-OriginalWhistleMinimumPitch098)<.0001f&&Math.Abs(c.Evaluate(1)-1)<.0001f&&(float)AudioField098(l,"inertia")==0&&s.GetComponent(T("CCL.Types.Proxies.Audio.DopplerProxy"));}),"whistle uses seamless six-second mono48k loops, pressure-driven .94-to-1 pitch, exact terminal volume and Doppler");

            empty=new GameObject("Earlier compatible audio");empty.SetActive(false);
            check(!(bool)configure.Invoke(null,new object[]{empty}),"earlier 0.9.8 sound prefab without marker skips original banks gracefully");
            working=Object.Instantiate(source);working.SetActive(false);
            // Exclude unchanged auxiliary audio; only new nodes enter this profile test.
            foreach(Transform child in working.transform.Find("[sim] Engine").Cast<Transform>().ToArray())
                if(child.name!="5AT Original Exhaust Data"&&child.name!=OriginalWhistleRootName098&&child.name!="SteamChuffMain")Object.DestroyImmediate(child.gameObject);
            report.AppendLine("BOUNDARY: installed CCL converter is unavailable in this legacy Editor; native component fields below are constructed explicitly from authoring definitions. No converter success is claimed.");
            AudioConstructNative098(working);
            check(working.GetComponentsInChildren(T("LayeredAudio"),true).Length==4,"explicit native boundary contains three exhaust loops and one whistle with actual native LayeredAudio");
            check(working.GetComponentsInChildren(T("DV.DopplerEffects.Doppler"),true).Length==11,"explicit native boundary contains all eleven authored layer Doppler components");
            var nativeWhistle=working.transform.Find("[sim] Engine/"+OriginalWhistleRootName098).GetComponent(T("LayeredAudio"));
            check(((Array)AudioField098(nativeWhistle,"layers")).Length==2&&working.transform.Find("[sim] Engine/"+OriginalWhistleRootName098).GetComponents(T("DV.Simulation.Ports.LayeredAudioPortReader")).Length==2,"explicit native whistle keeps body and harmonic plus its native pressure and flow readers");
            var nativeReader=AudioDonorReader098(working,holders[0].clip);
            var retained=new[]{"waterChuffClips","waterChuffConfig","ashChuffClips","ashChuffConfig","waterChuffLoops","ashChuffLoops"}.ToDictionary(n=>n,n=>AudioField098(nativeReader,n));
            object oldBank=AudioField098(nativeReader,"lowPressureClips"),oldRegular=AudioField098(nativeReader,"regularChuffConfig");
            var oldObjects=((IEnumerable)AudioField098(nativeReader,"chuffLoops")).Cast<object>().Select(l=>((Component)AudioField098(l,"chuffLoop")).gameObject).ToArray();
            var first=working.transform.Find("[sim] Engine/5AT Original Exhaust Data/bank_low_phase0_take0").GetComponent<AudioSource>();var clip=first.clip;first.clip=null;
            bool rejected=false;try{configure.Invoke(null,new object[]{working});}catch(TargetInvocationException e){rejected=e.InnerException is InvalidOperationException;}first.clip=clip;
            check(rejected&&ReferenceEquals(oldBank,AudioField098(nativeReader,"lowPressureClips")),"malformed clip data fails before changing native banks");
            check((bool)configure.Invoke(null,new object[]{working}),"compiled bounded loader configures authored new banks on actual native reader");
            foreach(var pair in retained)check(ReferenceEquals(pair.Value,AudioField098(nativeReader,pair.Key)),"native "+pair.Key+" reference survives exactly");
            check(!ReferenceEquals(oldRegular,AudioField098(nativeReader,"regularChuffConfig"))&&ReferenceEquals(oldRegular,retained["waterChuffConfig"]),"regular configuration is cloned without mutating deliberately shared wet configuration");
            check(oldObjects.All(o=>!o),"only obsolete regular-loop copies are destroyed");
            foreach(string bank in new[]{"lowPressureClips","mediumPressureClips","highPressureClips"}) {
                var entries=((IEnumerable)AudioField098(nativeReader,bank)).Cast<object>().ToArray();
                check(entries.Length==4&&entries.All(x=>((AudioClip[])AudioField098(x,"chuffVariations")).Length==3),bank+" has four native ordered phases and three variations");
            }
            check((float)AudioField098(nativeReader,"mediumPressureThreshold")==6&&(float)AudioField098(nativeReader,"highPressureThreshold")==9,"native absolute exhaust-pressure bank thresholds remain 6 and 9 bar");
            var gain=(AnimationCurve)AudioField098(nativeReader,"pressureToVolumeCurve");
            check(Math.Abs(gain.Evaluate(11)-.8f)<.0001f,"regular pulse pressure curve has conservative .8 gain");
            var frequency=(AnimationCurve)AudioField098(AudioField098(nativeReader,"regularChuffConfig"),"chuffFrequencyToMasterVolume");
            check(frequency.Evaluate(8)==1&&frequency.Evaluate(12)==0,"one-shot-to-running transition uses 8-to-12 Hz instead of stale stock 2 Hz fade");
            var nativeLoops=((IEnumerable)AudioField098(nativeReader,"chuffLoops")).Cast<object>().ToArray();
            bool crossfade=nativeLoops.Length==3;for(int i=0;i<=1000;i++){float hz=i*.05f;float sum=nativeLoops.Sum(l=>((AnimationCurve)AudioField098(l,"chuffFrequencyToMasterVolume")).Evaluate(hz))+frequency.Evaluate(hz);crossfade&=sum<=1.0002f&&sum>=-.0001f;}
            check(crossfade,"speed crossfade amplitude sum is bounded through 0-to-50 Hz");
            check((bool)configure.Invoke(null,new object[]{working})&&ReferenceEquals(gain,AudioField098(nativeReader,"pressureToVolumeCurve")),"repeated bounded setup is idempotent and never scales gain twice");
            check(source.GetComponentsInChildren(T("DV.ModularAudioCar.ChuffClipsSimReader"),true).Length==0,"authoring source/donor prefab is not mutated by native fixture");
            AudioNativeLifecycle098(nativeReader,check);
            report.AppendLine("Scope: actual authoring audio definitions, explicitly constructed native audio components, compiled existing loader, controlled native donor-shaped reader, and real native SimulationFlow lifecycle. CCL converter unavailable in this legacy Editor; mixer catalogue lookup omitted. No CCL conversion success, full world/catalogue import, audible mix, moving pass-by, VR, or in-game acceptance is claimed.");
        }
        catch(Exception error){failures++;report.AppendLine(error.ToString());}
        finally{if(working)Object.DestroyImmediate(working);if(empty)Object.DestroyImmediate(empty);if(bundle)bundle.Unload(true);AppDomain.CurrentDomain.AssemblyResolve-=resolve;}
        report.AppendLine("Checks: "+count+"; failures: "+failures);File.WriteAllText(Path.Combine(dir,"original-audio098-checks.txt"),report.ToString());EditorApplication.Exit(failures==0?0:1);
    }
}
