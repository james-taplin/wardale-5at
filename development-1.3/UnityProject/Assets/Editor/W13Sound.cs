// The 1.3 exhaust loops and the overblowing hooter, written into the saved prefabs. Safe to run again.
using System;using System.Collections.Generic;using System.Linq;
using UnityEditor;using UnityEngine;
using CCL.Types;using CCL.Types.Proxies.Audio;using CCL.Types.Proxies.Ports;using CCL.Types.Components.Simulation;
using Object=UnityEngine.Object;

public static class W13Sound
{
    const string Prefabs="Assets/Wardale5AT/Content/Prefabs/",Clips="Assets/Wardale5AT/Audio/";
    static readonly int[] Rates={10,14,20,29};static readonly string[] Loads={"low","medium","high"};
    static AudioClip Clip(string n){var c=AssetDatabase.LoadAssetAtPath<AudioClip>(Clips+n+".wav");if(!c)throw new Exception("Missing sound "+n);return c;}
    public static AnimationCurve Line(params float[] xy)
    {
        var k=new Keyframe[xy.Length/2];for(int i=0;i<k.Length;i++){Func<int,float> slope=j=>(xy[j*2+3]-xy[j*2+1])/(xy[j*2+2]-xy[j*2]);k[i]=new Keyframe(xy[i*2],xy[i*2+1],i==0?0:slope(i-1),i==k.Length-1?0:slope(i));}
        return new AnimationCurve(k){preWrapMode=WrapMode.ClampForever,postWrapMode=WrapMode.ClampForever};
    }
    static void Import(string path)
    {
        var i=(AudioImporter)AssetImporter.GetAtPath(path);var s=i.defaultSampleSettings;i.forceToMono=true;i.loadInBackground=false;i.preloadAudioData=true;s.loadType=AudioClipLoadType.DecompressOnLoad;s.compressionFormat=AudioCompressionFormat.PCM;s.sampleRateSetting=AudioSampleRateSetting.PreserveSampleRate;i.defaultSampleSettings=s;
        var o=new SerializedObject(i);o.FindProperty("m_Normalize").boolValue=false;o.ApplyModifiedPropertiesWithoutUndo();i.SaveAndReimport();
    }
    public static void Exhaust(GameObject root)
    {
        var data=root.transform.Find("[sim] Engine/5AT Original Exhaust Data");var nodes=data.Cast<Transform>().Where(t=>t.name.StartsWith("5AT Exhaust ")).ToList();
        while(nodes.Count<Rates.Length){var c=Object.Instantiate(nodes[0].gameObject,data);c.transform.SetSiblingIndex(nodes.Last().GetSiblingIndex()+1);nodes.Add(c.transform);}
        for(int i=0;i<Rates.Length;i++){
            nodes[i].name="5AT Exhaust "+Rates[i]+"Hz";var audio=nodes[i].GetComponent<LayeredAudioProxy>();if(audio.layers.Count!=3)throw new Exception("Expected three pressure layers");
            for(int p=0;p<3;p++){var layer=audio.layers[p];if(!layer.transform.IsChildOf(nodes[i])||layer.name!=Loads[p])throw new Exception("Layer order "+layer.name);
                layer.source.clip=Clip("5at_"+Loads[p]+"_"+Rates[i]+"chuffs_loop");layer.usePitchCurve=true;layer.pitchCurve=Line(0,0,80,80f/Rates[i]);}
        }
    }
    // Note and overtone against the hooter drive. The drive is the pull, held to .8 until the boiler has about 14 bar on the gauge, so only a full pull on a full boiler reaches the top.
    static readonly float[] Note={0,0,.02f,.06f,.10f,.22f,.30f,.48f,.55f,.68f,.80f,.90f,.90f,.92f,.955f,.30f,1,.24f},Over={0,0,.89f,0,.955f,.82f,1,1};
    // The steam opens first and closes last; the squeak is heard once at the start of a blow. Pitch follows pressure times pull. Same numbers as LEVELS and PITCH in audio/hooter_voices.py.
    static readonly float[] Steam={0,0,.015f,.30f,.10f,.62f,.35f,.80f,.80f,.92f,1,1},Speak={0,0,.04f,0,.12f,.7f,.5f,.9f,1,1},Bend={0,.88f,.05f,.915f,.12f,.945f,.30f,.968f,.50f,.981f,.75f,.991f,1,1};
    static readonly string[] HooterClips={"5at_hooter_note_loop","5at_hooter_overtone_loop","5at_hooter_steam_loop","5at_hooter_speak_loop"};
    public static void Hooter(GameObject root)
    {
        var audio=root.GetComponentsInChildren<LayeredAudioProxy>(true).Single(a=>a.name=="Original 5AT single bell hooter");
        while(audio.layers.Count<4){var g=Object.Instantiate(audio.layers[0].gameObject,audio.transform);audio.layers.Add(g.GetComponent<AudioLayerProxy>());}
        if(audio.layers.Count!=4)throw new Exception("Expected four hooter layers");
        var names=new[]{"Hooter note","Hooter overtone","Hooter steam","Hooter speak"};var curves=new[]{Note,Over,Steam,Speak};
        for(int i=0;i<4;i++){var l=audio.layers[i];l.name=l.gameObject.name=names[i];l.source=l.GetComponent<AudioSource>();l.source.clip=Clip(HooterClips[i]);l.volumeCurve=Line(curves[i]);l.usePitchCurve=true;l.pitchCurve=i==2?Line(0,1,1,1):Line(Bend);}
        var readers=audio.GetComponents<LayeredAudioPortReaderProxy>();readers.Single(r=>r.updateType==LayeredAudioPortReaderProxy.UpdateType.SET_VOLUME).portId="fiveATHooterDrive.MUL_OUT";
        var pitch=readers.Single(r=>r.updateType==LayeredAudioPortReaderProxy.UpdateType.SET_PITCH);pitch.portId="fiveATHooterPitch.MUL_OUT";pitch.inMapMin=0;pitch.inMapMax=22;
    }
    static T Part<T>(SimConnectionsDefinitionProxy sim,string id,Transform parent) where T:SimComponentDefinitionProxy
    {
        var t=parent.Find(id);var go=t?t.gameObject:new GameObject(id);if(!t)go.transform.SetParent(parent,false);var p=go.GetComponent<T>();if(!p)p=go.AddComponent<T>();p.ID=id;if(!sim.executionOrder.Contains(p))sim.executionOrder.Add(p);return p;
    }
    static void Link(SimConnectionsDefinitionProxy sim,string reader,string port){sim.portReferenceConnections.RemoveAll(c=>c.portReferenceId==reader);sim.portReferenceConnections.Add(new PortReferenceConnectionProxy{portReferenceId=reader,portId=port});}
    public static void HooterDrive(GameObject root)
    {
        var sim=root.GetComponentInChildren<SimConnectionsDefinitionProxy>(true);sim.AfterImport();var parent=sim.executionOrder.Single(c=>c&&c.ID=="whistle").transform.parent;
        var limits=Part<ConfigurablePortsDefinitionProxy>(sim,"fiveATHooterLimits",parent);limits.Ports=new[]{new ConfigurablePortsDefinitionProxy.PortStartValue(new PortDefinition(DVPortType.READONLY_OUT,DVPortValueType.GENERIC,"HELD"),.8f),new ConfigurablePortsDefinitionProxy.PortStartValue(new PortDefinition(DVPortType.READONLY_OUT,DVPortValueType.GENERIC,"FULL"),1)};
        var steam=Part<ConstantMultiplierOffsetDefinition>(sim,"fiveATHooterSteam",parent);steam.Multiplier=.2f/.7f;steam.Offset=.8f-14.3f*steam.Multiplier;steam.Input=new PortReferenceDefinition(DVPortValueType.PRESSURE,"IN");steam.Output=new PortDefinition(DVPortType.READONLY_OUT,DVPortValueType.GENERIC,"OUT");
        var top=Part<ConfigurableFunctionDefinitionProxy>(sim,"fiveATHooterTop",parent);top.type=ConfigurableFunctionDefinitionProxy.FunctionType.MIN;var gate=Part<ConfigurableFunctionDefinitionProxy>(sim,"fiveATHooterGate",parent);gate.type=ConfigurableFunctionDefinitionProxy.FunctionType.MAX;
        foreach(var f in new[]{top,gate}){f.readers=new[]{new PortReferenceDefinition(DVPortValueType.GENERIC,"P0"),new PortReferenceDefinition(DVPortValueType.GENERIC,"P1")};f.outReadOut=new PortDefinition(DVPortType.READONLY_OUT,DVPortValueType.GENERIC,"OUT");}
        var drive=Part<ConfigurableMultiplierDefinitionProxy>(sim,"fiveATHooterDrive",parent);drive.aReader=new PortReferenceDefinition(DVPortValueType.GENERIC,"A");drive.bReader=new PortReferenceDefinition(DVPortValueType.GENERIC,"B");drive.mulReadOut=new PortDefinition(DVPortType.READONLY_OUT,DVPortValueType.GENERIC,"MUL_OUT");
        var bend=Part<ConfigurableMultiplierDefinitionProxy>(sim,"fiveATHooterPitch",parent);bend.aReader=new PortReferenceDefinition(DVPortValueType.PRESSURE,"A");bend.bReader=new PortReferenceDefinition(DVPortValueType.GENERIC,"B");bend.mulReadOut=new PortDefinition(DVPortType.READONLY_OUT,DVPortValueType.GENERIC,"MUL_OUT");Link(sim,"fiveATHooterPitch.A","boiler.PRESSURE");Link(sim,"fiveATHooterPitch.B","exhaust.WHISTLE_FLOW_NORMALIZED");
        Link(sim,"fiveATHooterSteam.IN","boiler.PRESSURE");Link(sim,"fiveATHooterTop.P0","fiveATHooterSteam.OUT");Link(sim,"fiveATHooterTop.P1","fiveATHooterLimits.FULL");Link(sim,"fiveATHooterGate.P0","fiveATHooterTop.OUT");Link(sim,"fiveATHooterGate.P1","fiveATHooterLimits.HELD");Link(sim,"fiveATHooterDrive.A","exhaust.WHISTLE_FLOW_NORMALIZED");Link(sim,"fiveATHooterDrive.B","fiveATHooterGate.OUT");
        foreach(var p in new SimComponentDefinitionProxy[]{limits,steam,top,gate,drive,bend})p.OnValidate();sim.OnValidate();
    }
    public static void Edit(string prefab,params Action<GameObject>[] steps)
    {
        string path=prefab.StartsWith("Assets/")?prefab:Prefabs+prefab+".prefab";var root=PrefabUtility.LoadPrefabContents(path);
        try{foreach(var s in steps)s(root);bool ok;PrefabUtility.SaveAsPrefabAsset(root,path,out ok);if(!ok)throw new Exception("Not saved "+path);}finally{PrefabUtility.UnloadPrefabContents(root);}
    }
    public static void Build()
    {
        AssetDatabase.Refresh();foreach(var p in Rates.SelectMany(r=>Loads.Select(l=>"5at_"+l+"_"+r+"chuffs_loop")).Concat(HooterClips))Import(Clips+p+".wav");
        Edit("PROTO5AT_Sound",Exhaust,Hooter);Edit("PROTO5AT_template",HooterDrive);
        foreach(var old in Loads.SelectMany(l=>new[]{12,24,36}.Select(r=>"5at_"+l+"_"+r+"chuffs_loop")).Concat(new[]{"5at_single_note_hooter_pre4_body_loop","5at_single_note_hooter_pre4_top_octave_loop"}))AssetDatabase.DeleteAsset(Clips+old+".wav");
        AssetDatabase.SaveAssets();Debug.Log("W13 sound: 4 running loops, 36 single beats, hooter note and overtone");
    }
    public static void RunHooter(){int code=0;try{AssetDatabase.Refresh();foreach(var p in HooterClips)Import(Clips+p+".wav");Edit("PROTO5AT_Sound",Hooter);Edit("PROTO5AT_template",HooterDrive);AssetDatabase.SaveAssets();Debug.Log("W13 hooter: four layers");}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
    public static void Run(){int code=0;try{Build();}catch(Exception e){code=1;Debug.LogException(e);}EditorApplication.Exit(code);}
}
