using System;
using UnityEngine;
using UnityModManagerNet;

namespace FiveATCabProbe
{
    public static class Main
    {
        internal static UnityModManager.ModEntry Entry;
        private static GameObject host;
        internal static Session Probe;
        public static bool Load(UnityModManager.ModEntry entry)
        {
            Entry = entry;
            entry.OnToggle = Toggle;
            entry.OnUnload = Unload;
            Start();
            return true;
        }
        private static void Start()
        {
            if (host) return;
            Probe = new Session(Entry);
            host = new GameObject("5AT Cab Probe temporary observers");
            host.hideFlags = HideFlags.HideAndDontSave;
            UnityEngine.Object.DontDestroyOnLoad(host);
            host.AddComponent<EarlyObserver>();
            host.AddComponent<LateObserver>();
            Entry.Logger.Log("Read-only cab probe active for PROTO5AT only. Ctrl Shift F9 marks a capture; automatic car-association loss at any speed or high-speed parent loss includes3s post-tail. No Harmony or movement corrections.");
        }
        private static bool Toggle(UnityModManager.ModEntry entry, bool active) { if (active) Start(); else Stop(); return true; }
        private static bool Unload(UnityModManager.ModEntry entry) { Stop(); return true; }
        private static void Stop()
        {
            Probe?.Stop();
            if (host) UnityEngine.Object.Destroy(host);
            host = null; Probe = null;
        }
    }

    [DefaultExecutionOrder(-32000)]
    public sealed class EarlyObserver : MonoBehaviour
    {
        private void Update() { Main.Probe?.EarlyUpdate(); }
        private void OnApplicationQuit() { Main.Probe?.Stop(); }
    }

    [DefaultExecutionOrder(32000)]
    public sealed class LateObserver : MonoBehaviour
    {
        private void LateUpdate() { Main.Probe?.LateUpdate(); }
    }

    // Receives the CharacterController's real callback, never a synthetic cast
    // and never edits a hit, its collider, the character or reparenting state.
    public sealed class ContactObserver : MonoBehaviour
    {
        internal Session Owner;
        private void OnControllerColliderHit(ControllerColliderHit hit) { Owner?.Hit(hit); }
    }
}
