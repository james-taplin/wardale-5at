using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using HarmonyLib;
using UnityEngine;
using UnityModManagerNet;

namespace WardaleBrakes
{
    public class Settings : UnityModManager.ModSettings
    {
        public bool Enabled = true;
        public float SwitchKmh = 60f;           // Kss regulator changeover speed
        public float RampKmh = 10f;             // blend width centred on SwitchKmh, so the step never jolts
        public float HighStagePercent = 13.6f;  // Wardale 5AT rail brake force above 60 km/h
        public const float LowStagePercent = 5.5f; // the CCL pack's native full-brake setting

        public override void Save(UnityModManager.ModEntry modEntry) => Save(this, modEntry);

        public void Clamp()
        {
            SwitchKmh = Mathf.Clamp(SwitchKmh, 20f, 160f);
            RampKmh = Mathf.Clamp(RampKmh, 0f, 40f);
            HighStagePercent = Mathf.Clamp(HighStagePercent, LowStagePercent, 20f);
        }
    }

    // Wardale's proposed Kss two-stage brake for the 5AT: a speed-sensitive regulator raises rail
    // brake force from the low stage to 13.6% of weight above 60 km/h. DV/CCL brake curves map handle
    // position only, so this scales the native per-bogie brake force by speed, for the PROTO 5AT
    // engine and tender only. Handle, air system, brake heat and wheel slide all stay native.
    public static class Main
    {
        internal static UnityModManager.ModEntry Mod;
        internal static Settings Settings;
        static Harmony harmony;
        static readonly string[] CarIds = { "PROTO5AT", "PROTO5AT_tender" };

        static bool Load(UnityModManager.ModEntry modEntry)
        {
            Mod = modEntry;
            Settings = UnityModManager.ModSettings.Load<Settings>(modEntry);
            Settings.Clamp();
            harmony = new Harmony(modEntry.Info.Id);
            modEntry.OnGUI = OnGUI;
            modEntry.OnSaveGUI = e => { Settings.Clamp(); Settings.Save(e); };
            modEntry.OnToggle = OnToggle;
            OnToggle(modEntry, true);
            return true;
        }

        static bool OnToggle(UnityModManager.ModEntry entry, bool enabled)
        {
            if (enabled)
            {
                if (!Harmony.HasAnyPatches(entry.Info.Id)) harmony.PatchAll(typeof(Main).Assembly);
            }
            else
            {
                BogiePatch.Restore();
                harmony.UnpatchAll(entry.Info.Id);
            }
            return true;
        }

        internal static bool IsFiveAT(Bogie bogie)
        {
            var car = bogie.Car;
            var type = car && car.carLivery ? car.carLivery.parentType : null;
            if (!type) return false;
            foreach (var id in CarIds) if (type.id == id) return true;
            return false;
        }

        // 1 below the blend, HighStage/LowStage above it, smoothstep in between.
        internal static float Factor(float speedMs)
        {
            if (!Settings.Enabled || !Mod.Active) return 1f;
            float kmh = speedMs * 3.6f, half = Settings.RampKmh * .5f;
            float t = Settings.RampKmh <= 0f ? (kmh >= Settings.SwitchKmh ? 1f : 0f)
                : Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(Settings.SwitchKmh - half, Settings.SwitchKmh + half, kmh));
            return Mathf.Lerp(1f, Settings.HighStagePercent / Settings.LowStagePercent, t);
        }

        static void OnGUI(UnityModManager.ModEntry modEntry)
        {
            Settings.Enabled = GUILayout.Toggle(Settings.Enabled, " High-speed brake stage on the PROTO 5AT engine and tender");
            GUILayout.Label($"Full brake: {Settings.LowStagePercent:F1}% below {Settings.SwitchKmh - Settings.RampKmh / 2:F0} km/h, " +
                            $"{Settings.HighStagePercent:F1}% above {Settings.SwitchKmh + Settings.RampKmh / 2:F0} km/h.");
            GUILayout.Label("Brake heat uses the unchanged game calculation.");
            GUILayout.Label($"5AT bogies seen this session: {BogiePatch.SeenCount}");
        }
    }

    [HarmonyPatch(typeof(Bogie), "FixedUpdate")]
    static class BogiePatch
    {
        sealed class State { public float Base; }
        static ConditionalWeakTable<Bogie, State> States = new ConditionalWeakTable<Bogie, State>();
        static readonly List<WeakReference<Bogie>> Tracked = new List<WeakReference<Bogie>>();
        static bool logged;
        internal static int SeenCount;

        internal static void Restore()
        {
            foreach (var reference in Tracked)
                if (reference.TryGetTarget(out var bogie) && bogie && States.TryGetValue(bogie, out var state))
                    bogie.maxBrakingForcePerKg = state.Base;
            Tracked.Clear();
            States = new ConditionalWeakTable<Bogie, State>();
            SeenCount = 0;
            logged = false;
        }

        // Bogie.FixedUpdate turns maxBrakingForcePerKg (set once in Bogie.Awake) into this tick's
        // braking force. Rescale it from the cached native value before the bogie runs.
        static void Prefix(Bogie __instance)
        {
            if (!__instance.rb) return;
            if (!States.TryGetValue(__instance, out var s))
            {
                // Do not cache a negative result while CCL is still assigning the livery.
                if (!Main.IsFiveAT(__instance)) return;
                s = new State { Base = __instance.maxBrakingForcePerKg };
                States.Add(__instance, s);
                Tracked.Add(new WeakReference<Bogie>(__instance));
                SeenCount++;
                if (!logged) { logged = true; Main.Mod.Logger.Log("High-speed brake stage attached to " + __instance.Car.carLivery.parentType.id); }
            }
            __instance.maxBrakingForcePerKg = s.Base * Main.Factor(__instance.rb.velocity.magnitude);
        }
    }
}
