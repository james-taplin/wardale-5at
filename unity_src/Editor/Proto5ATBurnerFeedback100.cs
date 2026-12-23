using System;
using System.IO;
using System.Collections;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    const string BurnerFeedbackRoot100 = "5AT starter sequence feedback";
    const string BurnerFeedbackAssets100 = "Assets/5AT/StarterFeedback100";
    const string BurnerSequenceActivity100 = "fiveATBurnerSequenceActive.OUT";

    // Call after ConfigureControlSounds, before native state copies. Existing
    // momentary input and fan remain; starter/coal-fire holders are replaced.
    // STATE=1 is entered only by a permitted start request; restored starts
    // return to Off. This is acceptance of purge, not a flame-proof sound.
    static void ConfigureBurnerStartFeedback100()
    {
        Section("1.0 native burner sound stages");
        Folder(BurnerFeedbackAssets100);
        BuildBurnerAudioActivity100();
        var relay = ImportBurnerFeedbackClip100("5AT_burner_on.wav", .32f);
        var pump = ImportBurnerFeedbackClip100("5AT_burner_priming_loop.wav", 4f);
        var sparks = ImportBurnerFeedbackClip100("5AT_burner_sparks_loop.wav", .5f);
        var caught = ImportBurnerFeedbackClip100("5AT_burner_flame_catch.wav", .32f);
        var burning = ImportBurnerFeedbackClip100("5AT_burner_burning_loop.wav", 6f);
        var clunk = ImportBurnerFeedbackClip100("5AT_burner_off.wav", .42f);
        string path = Loco.Folder + "/" + Loco.Id + "_Sound.prefab";
        var sound = PrefabUtility.LoadPrefabContents(path);
        try
        {
            var engine = sound.transform.Find("[sim] Engine");
            if (!engine) throw new InvalidOperationException("Starting feedback needs the existing native engine-audio root.");
            // Replace the old command-driven starter motor, rather than layering a
            // second motor over it. The electric draught-fan holder is untouched.
            Kill(engine.Find("Electric starting burner"));
            Kill(engine.Find("Fire")); // Retired native coal-fire bed; new oil flame replaces it.
            Kill(engine.Find(BurnerFeedbackRoot100));
            var root = Child(engine, BurnerFeedbackRoot100, new Vector3(0, 2.38f, -2.74f));
            var acknowledge = Add(Child(root, "Accepted purge relay", Vector3.zero).gameObject,
                "CCL.Types.Proxies.Audio.AudioClipPortReaderProxy");
            Set(acknowledge, "clips", new AudioClip[] { relay });
            Set(acknowledge, "positionAnchor", acknowledge.transform);
            Set(acknowledge, "volume", .62f); Set(acknowledge, "pitch", 1f);
            Set(acknowledge, "minDistance", 1f); Set(acknowledge, "maxDistance", 18f);
            Set(acknowledge, "audioMixGroup", 7); Set(acknowledge, "isParented", true);
            Set(acknowledge, "playType", 2); // Native PLAY_ON_EQUAL_TO_THRESHOLD, rearms outside.
            Set(acknowledge, "playAudioThreshold", 1f); Set(acknowledge, "portId", "oilValve.STATE");

            // Activity begins only after an accepted start. Its native zero initial
            // value prevents a phantom OFF sound on cold/locked load or denied start.
            // Unlike STARTER_RUN, it also falls when a purge is cancelled.
            var dropout = Add(Child(root, "Starter off clunk", Vector3.zero).gameObject,
                "CCL.Types.Proxies.Audio.AudioClipPortReaderProxy");
            Set(dropout, "clips", new AudioClip[] { clunk });
            Set(dropout, "positionAnchor", dropout.transform);
            Set(dropout, "volume", .60f); Set(dropout, "pitch", 1f);
            Set(dropout, "minDistance", 1f); Set(dropout, "maxDistance", 18f);
            Set(dropout, "audioMixGroup", 7); Set(dropout, "isParented", true);
            Set(dropout, "playType", 1); // Native PLAY_ON_BELOW_THRESHOLD, rearms above.
            Set(dropout, "playAudioThreshold", .5f); Set(dropout, "portId", BurnerSequenceActivity100);

            var proof = Add(Child(root, "Proved flame catch", Vector3.zero).gameObject,
                "CCL.Types.Proxies.Audio.AudioClipPortReaderProxy");
            Set(proof, "clips", new AudioClip[] { caught }); Set(proof, "positionAnchor", proof.transform);
            Set(proof, "volume", .34f); Set(proof, "pitch", 1f);
            Set(proof, "minDistance", 1f); Set(proof, "maxDistance", 18f);
            Set(proof, "audioMixGroup", 7); Set(proof, "isParented", true);
            Set(proof, "playType", 2); Set(proof, "playAudioThreshold", 3f); Set(proof, "portId", "oilValve.STATE");

            var pumpCurve = new AnimationCurve(new Keyframe(0,0),new Keyframe(1,1),new Keyframe(2,1),new Keyframe(3,.62f),new Keyframe(4,0));
            for(int i=0;i<pumpCurve.length;i++) { AnimationUtility.SetKeyLeftTangentMode(pumpCurve,i,AnimationUtility.TangentMode.Linear);AnimationUtility.SetKeyRightTangentMode(pumpCurve,i,AnimationUtility.TangentMode.Linear); }
            BuildBurnerStageLoop100(root,"Priming pump and burner motor",pump,"oilValve.STATE",.22f,pumpCurve);

            var ignition = Child(root, "Ignition trial sparks", Vector3.zero);
            var audio = Add(ignition.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioProxy");
            Set(audio, "masterVolume", .33f); Set(audio, "type", 0);
            Set(audio, "audioMixGroup", 7); Set(audio, "randomizeStartTime", false);
            audio.GetType().GetMethod("AddLayer").Invoke(audio, null);
            var layer = ignition.GetComponentInChildren(T("CCL.Types.Proxies.Audio.AudioLayerProxy"));
            Set(layer, "name", "Ignition trial only");
            Set(layer, "volumeCurve", AnimationCurve.Linear(0, 0, 1, 1));
            Set(layer, "usePitchCurve", false); Set(layer, "inertia", 0f);
            Set(layer, "inertialPitch", false);
            var source = layer.GetComponent<AudioSource>();
            source.clip = sparks; source.loop = true; source.playOnAwake = false;
            source.volume = 0; source.pitch = 1; source.spatialBlend = 1;
            source.dopplerLevel = 0; source.minDistance = 1; source.maxDistance = 18;
            source.priority = 160; source.rolloffMode = AudioRolloffMode.Linear;
            var reader = Add(ignition.gameObject, "CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy");
            Set(reader, "portId", "oilValve.IGNITION"); Set(reader, "updateType", 0);
            // A Boolean native output: no added attack/release inertia and no
            // free-running recorded sequence after flame proof or shutdown.
            Set(reader, "useValueMapper", true); Set(reader, "inMapMin", 0f);
            Set(reader, "inMapMax", 1f); Set(reader, "outMapMin", 0f); Set(reader, "outMapMax", 1f);

            var flameCurve = new AnimationCurve(new Keyframe(0,0),new Keyframe(.01f,.30f),new Keyframe(.05f,.62f),new Keyframe(.15f,.78f),new Keyframe(1,1));
            for(int i=0;i<flameCurve.length;i++) { AnimationUtility.SetKeyLeftTangentMode(flameCurve,i,AnimationUtility.TangentMode.Linear);AnimationUtility.SetKeyRightTangentMode(flameCurve,i,AnimationUtility.TangentMode.Linear); }
            // Gate residual smoothed combustion immediately with actual FIRE_ON.
            // The master reader must initialize BEFORE the combustion reader:
            // native Init resets cached inputs, so the final reader must set volume.
            // The bed continues after electric starter OFF if main firing survives.
            BuildBurnerStageLoop100(root,"Actual oil flame",burning,"firebox.COMBUSTION_RATE_NORMALIZED",.18f,flameCurve,"firebox.FIRE_ON");
            ValidateBurnerFeedback100(sound);
            PrefabUtility.SaveAsPrefabAsset(sound, path);
        }
        finally { PrefabUtility.UnloadPrefabContents(sound); }
        Line("Native burner stages: mechanical accepted ON; purge pump; ignition-only sparks; proved-flame catch; actual combustion bed; accepted-sequence OFF including purge cancel/trip. No runtime or fan changes.");
    }

    static void BuildBurnerAudioActivity100()
    {
        string path=Loco.Folder+"/"+Loco.Id+"_template.prefab";
        var prefab=PrefabUtility.LoadPrefabContents(path);
        try {
            var sim=prefab.transform.Find("[sim]");var conn=sim.GetComponent(T(SimPrefix+"SimConnectionsDefinitionProxy"));
            string[] ids={"fiveATBurnerSequenceOffset","fiveATBurnerSequenceSquare","fiveATBurnerSequenceActive"};
            if(ids.Any(id=>sim.Find(id))) {
                if(!ids.All(id=>sim.Find(id)))throw new InvalidOperationException("Incomplete burner audio activity signal.");
                return;
            }
            // Audio-only activity = (4 - (STATE-2)^2)/3: 0 in Off/Lockout;
            // 1, 4/3, 1 in Purge/Trial/Running. The final OUT starts at zero.
            // A raw STATE off threshold would falsely clunk on saved Lockout load.
            var offset=PhysicsAffine(sim,conn,ids[0],"oilValve.STATE",1,-2);
            var square=NativeScale(sim,conn,ids[1],offset,1,2);
            PhysicsAffine(sim,conn,ids[2],square,-1f/3f,4f/3f);
            var order=(IList)NativeField(conn,"executionOrder");
            var definitions=ids.Select(id=>sim.Find(id).GetComponent(T(SimPrefix+"SimComponentDefinitionProxy"))).ToArray();
            foreach(var d in definitions)order.Remove(d);
            int at=order.IndexOf(sim.Find("oilValve").GetComponent(T(SimPrefix+"SimComponentDefinitionProxy")))+1;
            foreach(var d in definitions)order.Insert(at++,d);
            SerializeDefinition(conn);PrefabUtility.SaveAsPrefabAsset(prefab,path);
        } finally { PrefabUtility.UnloadPrefabContents(prefab); }
    }

    static Transform BuildBurnerStageLoop100(Transform parent,string name,AudioClip clip,string port,float gain,AnimationCurve volume,string gatePort=null)
    {
        var root=Child(parent,name,Vector3.zero);var audio=Add(root.gameObject,"CCL.Types.Proxies.Audio.LayeredAudioProxy");
        Set(audio,"masterVolume",gain);Set(audio,"type",0);Set(audio,"audioMixGroup",7);Set(audio,"randomizeStartTime",false);
        audio.GetType().GetMethod("AddLayer").Invoke(audio,null);
        var layer=root.GetComponentInChildren(T("CCL.Types.Proxies.Audio.AudioLayerProxy"));
        Set(layer,"name",name);Set(layer,"volumeCurve",volume);Set(layer,"usePitchCurve",false);Set(layer,"inertia",0f);Set(layer,"inertialPitch",false);
        var source=layer.GetComponent<AudioSource>();source.clip=clip;source.loop=true;source.playOnAwake=false;source.volume=0;source.pitch=1;source.spatialBlend=1;
        source.dopplerLevel=0;source.minDistance=1;source.maxDistance=18;source.priority=160;source.rolloffMode=AudioRolloffMode.Linear;
        if(gatePort!=null) {
            var gate=Add(root.gameObject,"CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy");Set(gate,"portId",gatePort);Set(gate,"updateType",3);
            Set(gate,"useValueMapper",true);Set(gate,"inMapMin",0f);Set(gate,"inMapMax",1f);Set(gate,"outMapMin",0f);Set(gate,"outMapMax",gain);
        }
        var reader=Add(root.gameObject,"CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy");Set(reader,"portId",port);Set(reader,"updateType",0);Set(reader,"useValueMapper",false);
        return root;
    }

    static AudioClip ImportBurnerFeedbackClip100(string name, float seconds)
    {
        string source = OutPath("audio_work/100_pre4_burner/" + name);
        if (!File.Exists(source)) throw new InvalidOperationException("Generate tools/draft_burner_feedback100_pre4.py first: " + source);
        string asset = BurnerFeedbackAssets100 + "/" + name;
        File.Copy(source, Path.Combine(Application.dataPath, "5AT/StarterFeedback100/" + name), true);
        AssetDatabase.ImportAsset(asset, ImportAssetOptions.ForceSynchronousImport);
        var importer = (AudioImporter)AssetImporter.GetAtPath(asset);
        var settings = importer.defaultSampleSettings;
        settings.loadType = AudioClipLoadType.DecompressOnLoad;
        settings.compressionFormat = AudioCompressionFormat.PCM;
        settings.sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate;
        importer.defaultSampleSettings = settings;
        importer.forceToMono = true; importer.loadInBackground = false; importer.preloadAudioData = true;
        var serialized = new SerializedObject(importer);
        var normalize = serialized.FindProperty("m_Normalize") ?? serialized.FindProperty("normalize");
        if (normalize != null) { normalize.boolValue = false; serialized.ApplyModifiedPropertiesWithoutUndo(); }
        importer.SaveAndReimport();
        var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(asset);
        if (!clip || clip.channels != 1 || clip.frequency != 48000 || clip.samples != Mathf.RoundToInt(seconds * 48000))
            throw new InvalidOperationException("Invalid original start-feedback PCM clip: " + name);
        return clip;
    }

    static void ValidateBurnerFeedback100(GameObject sound)
    {
        var root = sound.transform.Find("[sim] Engine/" + BurnerFeedbackRoot100);
        if (!root) throw new InvalidOperationException("Starting feedback root missing.");
        var cue = root.Find("Accepted purge relay").GetComponent(T("CCL.Types.Proxies.Audio.AudioClipPortReaderProxy"));
        if (Get<string>(cue, "portId") != "oilValve.STATE" || Get<int>(cue, "playType") != 2 ||
            Get<float>(cue, "playAudioThreshold") != 1 || Get<int>(cue, "audioMixGroup") != 7)
            throw new InvalidOperationException("Purge acknowledgement must read only accepted Purge state through native audio.");
        var off=root.Find("Starter off clunk").GetComponent(T("CCL.Types.Proxies.Audio.AudioClipPortReaderProxy"));
        if(Get<string>(off,"portId")!=BurnerSequenceActivity100||Get<int>(off,"playType")!=1||Get<float>(off,"playAudioThreshold")!=.5f)
            throw new InvalidOperationException("OFF must observe accepted sequence activity, including purge cancellation, without a cold/locked-load clunk.");
        var proof=root.Find("Proved flame catch").GetComponent(T("CCL.Types.Proxies.Audio.AudioClipPortReaderProxy"));
        if(Get<string>(proof,"portId")!="oilValve.STATE"||Get<int>(proof,"playType")!=2||Get<float>(proof,"playAudioThreshold")!=3f)
            throw new InvalidOperationException("Flame-catch sound must wait for the proved Running state.");
        if(sound.transform.Find("[sim] Engine/Electric starting burner")||sound.transform.Find("[sim] Engine/Fire"))throw new InvalidOperationException("Old starter/coal-fire audio would duplicate the new staged sounds.");
        var flame=root.Find("Actual oil flame").GetComponents(T("CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy"));
        if(flame.Length!=2||Get<string>(flame[0],"portId")!="firebox.FIRE_ON"||Get<int>(flame[0],"updateType")!=3||
            Get<string>(flame[1],"portId")!="firebox.COMBUSTION_RATE_NORMALIZED"||Get<int>(flame[1],"updateType")!=0)
            throw new InvalidOperationException("Burning sound must track actual combustion and be gated by actual flame, not merely a command.");
        var ignition = root.Find("Ignition trial sparks");
        var reader = ignition.GetComponent(T("CCL.Types.Proxies.Audio.LayeredAudioPortReaderProxy"));
        var layer = ignition.GetComponentInChildren(T("CCL.Types.Proxies.Audio.AudioLayerProxy"));
        var clipSource = layer.GetComponent<AudioSource>();
        if (Get<string>(reader, "portId") != "oilValve.IGNITION" || Get<float>(layer, "inertia") != 0 ||
            Get<bool>(layer, "inertialPitch") || !clipSource.loop || clipSource.playOnAwake || clipSource.volume != 0)
            throw new InvalidOperationException("Spark loop must be silent at rest and follow only actual ignition trial, without inertia.");
    }
}
