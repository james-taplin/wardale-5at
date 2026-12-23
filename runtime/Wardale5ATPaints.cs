using System;
using System.Reflection;
using UnityModManagerNet;

namespace Wardale5AT
{
    // Optional Skin Manager integration for this pack only. No Harmony patches,
    // no Unity per-frame component, and no compile-time Skin Manager dependency.
    public static class Paints
    {
        private static UnityModManager.ModEntry owner;
        private static bool queued;
        private static bool ownsPaints;
        private static bool burnerInstalled;
        private static bool audioInstalled;

        public static bool Load(UnityModManager.ModEntry entry)
        {
            owner = entry;
            UnityModManager.toggleModsListen += OnModToggle;
            entry.OnToggle = (mod, enabled) => true;
            entry.OnUnload = Unload;
            // CCL import is synchronous. Install the native burner definition
            // in its registered prefab at the same bounded first-update point
            // used for the existing optional paint registration.
            Queue();
            return true;
        }

        private static void OnModToggle(UnityModManager.ModEntry entry, bool active)
        {
            if (entry.Info.Id == "PROTO5AT" || entry.Info.Id == "SkinManagerMod" ||
                entry.Info.Id == "DVCustomCarLoader" || entry.Info.Id == "PROTO5AT_BuiltinPaints")
            {
                // UMM does not update disabled mods, so unload their paint data
                // at this synchronous notification rather than queueing dead work.
                if (owner != null && !owner.Active) Register(owner, 0);
                else Queue();
            }
        }

        private static void Queue()
        {
            if (queued || owner == null) return;
            queued = true;
            owner.OnUpdate += Register;
        }

        private static void Register(UnityModManager.ModEntry entry, float deltaTime)
        {
            // UMM completes synchronous mod activation/CCL import before its first
            // Update. Remove our own callback immediately; this is a bounded job.
            entry.OnUpdate -= Register;
            queued = false;
            if (entry.Active && !burnerInstalled) burnerInstalled = Burner.Install(entry);
            if (entry.Active && !audioInstalled) audioInstalled = OriginalAudio.Install(entry);
            var skinManager = UnityModManager.FindMod("SkinManagerMod");
            if (skinManager == null || !skinManager.Active || skinManager.Assembly == null)
                return; // Plain CCL's built-in paints remain available without SM.

            // SM deliberately excludes mods with an EntryMethod from automatic
            // discovery. Invoke its exact existing single-mod loader explicitly.
            var provider = skinManager.Assembly.GetType("SkinManagerMod.SkinProvider", false);
            var reload = provider == null ? null : provider.GetMethod("ReloadSkinMod",
                BindingFlags.Static | BindingFlags.NonPublic, null,
                new[] { typeof(UnityModManager.ModEntry), typeof(bool) }, null);
            if (reload == null || reload.ReturnType != typeof(int))
            {
                entry.Logger.Warning("Optional 2K paint registration skipped: unsupported Skin Manager loading API.");
                return;
            }
            try
            {
                var legacy = UnityModManager.FindMod("PROTO5AT_BuiltinPaints");
                if (entry.Active && legacy != null && legacy.Active)
                {
                    if (ownsPaints)
                    {
                        // A legacy companion can activate after our startup job.
                        // Native unload identifies a collection by its ModInfo
                        // reference. A never-activated entry removes ours without
                        // toggling the real vehicle mod or touching its metadata.
                        var inactive = new UnityModManager.ModEntry(entry.Info, entry.Path);
                        reload.Invoke(null, new object[] { inactive, true });
                        reload.Invoke(null, new object[] { legacy, true });
                        ownsPaints = false;
                    }
                    entry.Logger.Log("The legacy Builtin Paints companion supplies the 2K paints. It is redundant with 0.9.7; remove it on the next clean update.");
                    return;
                }
                int count = (int)reload.Invoke(null, new object[] { entry, true });
                ownsPaints = entry.Active && count > 0;
                entry.Logger.Log(entry.Active
                    ? "Registered " + count + " embedded 2K paint definitions after CCL activation."
                    : "Unloaded this pack's Skin Manager definitions.");
                if (entry.Active && count != 6)
                    entry.Logger.Warning("Expected six 5AT paint definitions; check the preceding Skin Manager diagnostics.");
            }
            catch (TargetInvocationException ex)
            {
                entry.Logger.Error("Optional paint registration failed: " + (ex.InnerException ?? ex));
            }
        }

        private static bool Unload(UnityModManager.ModEntry entry)
        {
            UnityModManager.toggleModsListen -= OnModToggle;
            entry.OnUpdate -= Register;
            queued = false;
            ownsPaints = false;
            burnerInstalled = false;
            audioInstalled = false;
            owner = null;
            return true;
        }
    }
}
