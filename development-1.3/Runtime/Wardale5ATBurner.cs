using System;
using System.Collections.Generic;
using System.Linq;
using CCL.Importer;
using LocoSim.Definitions;
using LocoSim.Implementations;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityModManagerNet;

namespace Wardale5AT
{
    // A small native simulation extension. No spawn polling, Harmony patches,
    // independent Update clock, fuel transfer or duplicate battery accounting.
    public static class Burner
    {
        public const string ComponentId = "oilValve";
        public static readonly string[] OutputNames = {
            "STARTER_RUN", "STARTER_SOUND", "FAN_SPEED", "FAN_WATTS", "PUMP_WATTS",
            "MAIN_ENABLE", "IGNITION", "EXTINGUISH", "STARTUP_GAIN", "STATE"
        };

        // Same map is used by the runtime installation and the native graph bench.
        // Only the three native EXTERNAL_IN references are writable.
        public static IEnumerable<KeyValuePair<string, string>> ReferenceConnections
        {
            get
            {
                foreach (var pair in References)
                    yield return new KeyValuePair<string, string>(ComponentId + "." + pair.Key, pair.Value);
            }
        }

        internal static readonly KeyValuePair<string, string>[] References = {
            Ref("REQUEST", "firebox.IGNITION_EXT_IN"),
            Ref("FIRE_ON", "firebox.FIRE_ON"),
            Ref("COMBUSTION", "firebox.COMBUSTION_RATE_NORMALIZED"),
            Ref("MAIN_FEED", "oilBurner.STOKING_NORMALIZED"),
            Ref("FUEL_BUFFER", "firebox.COAL_LEVEL"),
            Ref("BUFFER_CHANGE", "firebox.COAL_CONTROL_EXT_IN"),
            Ref("EXTINGUISH_REQUEST", "firebox.EXTINGUISH_EXT_IN"),
            Ref("PRESSURE", "boiler.PRESSURE"),
            Ref("TEMPERATURE", "boiler.TEMPERATURE"),
            Ref("BROKEN", "boiler.IS_BROKEN"),
            Ref("WATER_LEVEL", "boiler.WATER_LEVEL_NORMALIZED"),
            Ref("STEAM_QUALITY", "boiler.OUTLET_STEAM_QUALITY"),
            Ref("CHARGE_NORMALIZED", "fiveATCharge.NORMALIZED"),
            Ref("CHARGE_AMOUNT", "fiveATCharge.AMOUNT"),
            Ref("FUEL_MASTER", "fiveATOilSupply.MASTER"),
            Ref("FUEL_AMOUNT", "tenderCoal.AMOUNT"),
            Ref("FAN_CONTROL", "blower.EXT_IN"),
            Ref("ATOMISER_CONTROL", "atomizerValve.EXT_IN"),
            Ref("EXHAUST_AIR", "exhaust.AIR_FLOW"),
            Ref("COMBUSTION_AIR", "fiveATActualCombustionAir.MUL_OUT"),
            Ref("FORWARD_SPEED", "traction.FORWARD_SPEED_EXT_IN")
        };

        private static KeyValuePair<string, string> Ref(string name, string target)
        { return new KeyValuePair<string, string>(name, target); }

        public static void ConfigureConnections(SimConnectionDefinition connections)
        {
            var rows = (connections.portReferenceConnections ?? new PortReferenceConnection[0]).ToList();
            foreach (var pair in ReferenceConnections)
            {
                var matches = rows.Where(r => r.portReferenceId == pair.Key).ToArray();
                if (matches.Length > 1 || (matches.Length == 1 && matches[0].portId != pair.Value))
                    throw new InvalidOperationException("Conflicting burner reference: " + pair.Key);
                if (matches.Length == 0) rows.Add(new PortReferenceConnection(pair.Key, pair.Value));
            }
            connections.portReferenceConnections = rows.ToArray();
        }

        // Called once after CCL's synchronous import, before the player can load
        // a world. Changing an already-created SimulationFlow is unsupported.
        public static bool Install(UnityModManager.ModEntry entry)
        {
            try
            {
                var cars = CarManager.CustomCarTypes.Where(c => c.id == "PROTO5AT").ToArray();
                if (cars.Length != 1) throw new InvalidOperationException("Expected one registered PROTO5AT car type.");
                int installed = 0;
                foreach (var variant in cars[0].Variants)
                {
                    var prefab = variant.prefab;
                    if (prefab == null) throw new InvalidOperationException("5AT locomotive prefab is unavailable.");
                    var connections = prefab.GetComponentInChildren<SimConnectionDefinition>(true);
                    if (connections == null) throw new InvalidOperationException("5AT native connections are unavailable.");
                    var old = connections.executionOrder.Single(d => d.ID == ComponentId);
                    if (old is BurnerDefinition) { installed++; continue; }
                    // Refuse an old or foreign bundle: every expected authoring
                    // placeholder must exist before replacing any component.
                    var declared = old.InstantiateImplementation().GetAllPorts().Select(p => p.id).ToArray();
                    if (!declared.Contains(ComponentId + ".EXT_IN") ||
                        OutputNames.Any(n => !declared.Contains(ComponentId + "." + n)))
                        throw new InvalidOperationException("5AT bundle lacks the burner placeholder ports.");
                    var boiler = prefab.GetComponentsInChildren<BoilerDefinition>(true).Single(d => d.ID == "boiler");
                    var replacement = old.gameObject.AddComponent<BurnerDefinition>();
                    replacement.ID = ComponentId;
                    replacement.MinimumWaterLevel = boiler.crownSheetNormalizedWaterLevel;
                    connections.executionOrder = connections.executionOrder.Select(d => d == old ? replacement : d).ToArray();
                    ConfigureConnections(connections);
                    UnityEngine.Object.DestroyImmediate(old);
                    installed++;
                }
                if (installed == 0) throw new InvalidOperationException("No 5AT locomotive variant was found.");
                entry.Logger.Log("Registered the burner controller in " + installed + " native locomotive simulation prefab(s).");
                return true;
            }
            catch (Exception error)
            {
                entry.Logger.Error("5AT burner registration failed; the locomotive cannot be fired: " + error);
                return false;
            }
        }
    }

    public sealed class BurnerDefinition : SimComponentDefinition
    {
        // Copied from the actual boiler, rather than inventing a second crown level.
        public float MinimumWaterLevel = .6f;
        public override SimComponent InstantiateImplementation() { return new BurnerSimulation(this); }
    }

    public enum BurnerPhase { Off = 0, Purge = 1, IgnitionTrial = 2, Running = 3, Lockout = 4 }

    // Plain state logic is independent of Unity lifecycle/save plumbing and is
    // exercised directly as well as within the actual native simulation graph.
    public sealed class BurnerLogic
    {
        public struct Inputs
        {
            public bool Request, MainPower, AuxPower, Broken, FlameOn;
            public float ChargeMJ, FuelMaster, FuelLitres, FanControl, AtomiserControl, MainFuel;
            public float PressureAbs, TemperatureC, WaterLevel, SteamQuality, Combustion, MainFeed, ExhaustAir, CombustionAir, ForwardSpeed;
            public float StartupSetting, MinimumWaterLevel;
        }

        public BurnerPhase Phase { get; private set; }
        public float PhaseTime { get; private set; }
        public float ProofTime { get; private set; }
        public float FlameLossTime { get; private set; }
        public float FanSpeed { get; private set; }
        public float StarterSound { get; private set; }
        public float MainAirLimit { get; private set; }
        public bool WarmupComplete { get; private set; }
        public bool StarterRun { get; private set; }
        public bool MainEnable { get; private set; }
        public bool MainProven { get; private set; }
        public float MainProofTime { get; private set; }
        public float MainFlowLossTime { get; private set; }
        public bool Ignite { get; private set; }
        public bool Extinguish { get; private set; }
        public float FanWatts { get; private set; }
        public float PumpWatts { get; private set; }
        public float StartupGain { get; private set; }

        private static float Clamp(float v, float a, float b) { return Math.Max(a, Math.Min(b, v)); }
        private static float Smooth(float v) { v = Clamp(v, 0, 1); return v * v * (3 - 2 * v); }
        private void Enter(BurnerPhase next) { Phase = next; PhaseTime = ProofTime = FlameLossTime = 0; }

        public void MarkWarmupComplete() { WarmupComplete = true; }

        public void Restore(BurnerPhase savedPhase, bool warmupComplete = false, bool mainProven = false)
        {
            // Never resume an unproved electric ignition sequence on load.
            // Main firing may resume only from the separately restored native
            // flame, fuel, steam and control state. A saved lockout stays locked.
            Enter(savedPhase == BurnerPhase.Lockout ? BurnerPhase.Lockout : BurnerPhase.Off);
            WarmupComplete = warmupComplete;
            MainProven = mainProven && savedPhase != BurnerPhase.Lockout;
            MainProofTime = MainFlowLossTime = 0;
            FanSpeed = StarterSound = MainAirLimit = 0; StarterRun = MainEnable = Ignite = false;
            Extinguish = true; FanWatts = PumpWatts = 0; StartupGain = 1;
        }

        public void InferRestoredMain(bool mainProven) { MainProven = mainProven; }

        public void Tick(float delta, Inputs input)
        {
            float dt = Math.Max(0, delta);
            bool powered = input.MainPower && input.AuxPower && input.ChargeMJ > .000001f;
            float wantedFan = powered ? Clamp(input.FanControl, 0, 1) : 0;
            // First-order rotor response is deterministic and timestep stable.
            FanSpeed += (wantedFan - FanSpeed) * (1 - (float)Math.Exp(-dt / .4f));
            if (FanSpeed < .0001f) FanSpeed = 0;
            FanWatts = powered ? 1500 * FanSpeed * FanSpeed * FanSpeed + 50 * FanSpeed : 0;
            bool fuel = input.FuelMaster >= .5f && input.FuelLitres > .00001f;
            bool boilerSafe = !input.Broken && input.WaterLevel > input.MinimumWaterLevel;
            bool mainSafe = fuel && boilerSafe;
            bool starterSafe = powered && mainSafe;
            bool canAttempt = powered && boilerSafe;
            bool fanReady = FanSpeed >= .15f;
            const float ratedAir = 2380000f / .143f / 32000000f * 13.899433f;
            const float startingAir = 1000000f / 32000000f * 13.899433f;
            // A cold start still needs the powered fan. Once steam is available,
            // adequate real exhaust/passive draught can support the pressure-
            // atomised starter without an arbitrary fan-switch interlock.
            // Speed alone grants no air: the native final-air path includes the
            // damper and remains authoritative, including during coasting.
            bool steamAtomiserReady = input.PressureAbs >= 4 && input.SteamQuality >= .9f &&
                input.AtomiserControl > .005f && input.PressureAbs * input.AtomiserControl > 2;
            bool startingAirReady = input.CombustionAir >= startingAir &&
                (fanReady || (steamAtomiserReady && input.ExhaustAir >= startingAir));
            bool draught = input.CombustionAir > .01f;
            MainAirLimit = input.MainFuel > .0001f
                ? Clamp(input.CombustionAir / (input.MainFuel * ratedAir), 0, 1) : 0;
            bool flame = input.FlameOn && input.Combustion > .00001f;
            // Only established steam firing can continue without electrical power.
            bool mainSupported = mainSafe && (powered || MainProven) && draught &&
                steamAtomiserReady && input.MainFuel > .0001f && flame;
            // A failed electric starter must not extinguish an independently
            // proved steam main. Stop that starter cleanly to Off so existing
            // save/restore retains the main proof without relaxing Lockout.
            bool keepMain = MainProven && mainSupported;
            bool wasActive = Phase == BurnerPhase.Purge || Phase == BurnerPhase.IgnitionTrial || Phase == BurnerPhase.Running;
            bool wasMain = MainEnable;
            bool manualOff = false;

            if (input.Request)
            {
                if (Phase == BurnerPhase.Lockout) Enter(BurnerPhase.Off);
                else if (wasActive) { Enter(BurnerPhase.Off); manualOff = true; }
                else if (canAttempt) Enter(BurnerPhase.Purge);
                else Enter(keepMain ? BurnerPhase.Off : BurnerPhase.Lockout);
            }
            // A failed starter must not lock out an already supported steam flame.
            if (wasMain && (!mainSafe || !draught || (!powered && !keepMain)))
                Enter(BurnerPhase.Lockout);
            else if (!canAttempt && wasActive)
                Enter(keepMain ? BurnerPhase.Off : BurnerPhase.Lockout);

            PhaseTime += dt;
            if (Phase == BurnerPhase.Purge)
            {
                // Run a finite electrical attempt even with fan/fuel missing.
                // Only proved combustion airflow plus fuel permission can advance to
                // ignition, so a denied attempt transfers no fuel at all.
                ProofTime = starterSafe && startingAirReady ? ProofTime + dt : 0;
                if (!canAttempt) Enter(BurnerPhase.Lockout);
                else if (ProofTime >= 2) Enter(BurnerPhase.IgnitionTrial);
                else if (PhaseTime >= 10) Enter(keepMain ? BurnerPhase.Off : BurnerPhase.Lockout);
            }
            else if (Phase == BurnerPhase.IgnitionTrial)
            {
                ProofTime = flame ? ProofTime + dt : 0;
                if (!starterSafe || !startingAirReady) Enter(keepMain ? BurnerPhase.Off : BurnerPhase.Lockout);
                else if (ProofTime >= .25f) Enter(BurnerPhase.Running);
                else if (PhaseTime >= 5) Enter(keepMain ? BurnerPhase.Off : BurnerPhase.Lockout);
            }
            else if (Phase == BurnerPhase.Running)
            {
                FlameLossTime = flame ? 0 : FlameLossTime + dt;
                if (!starterSafe || !startingAirReady || FlameLossTime >= .75f) Enter(keepMain ? BurnerPhase.Off : BurnerPhase.Lockout);
            }

            StarterRun = starterSafe && startingAirReady && (Phase == BurnerPhase.IgnitionTrial || Phase == BurnerPhase.Running);
            bool mainQualified = mainSupported && Phase != BurnerPhase.Lockout;
            if (!mainQualified)
            {
                MainProven = false;
                MainProofTime = MainFlowLossTime = 0;
            }
            else if (input.MainFeed > .0001f)
            {
                MainFlowLossTime = 0;
                MainProofTime += dt;
                if (MainProofTime >= .5f) MainProven = true;
            }
            else
            {
                MainProofTime = 0;
                MainFlowLossTime += dt;
                // Native feed is published after this controller. A restored
                // proven flame gets only a bounded interval for it to resume.
                if (MainFlowLossTime >= .5f) MainProven = false;
            }
            MainEnable = mainQualified && (StarterRun || MainProven);
            // With a proven main flame, switching off the starter leaves the
            // main burner operating. Otherwise all remaining buffer is isolated.
            Ignite = StarterRun && Phase == BurnerPhase.IgnitionTrial;
            Extinguish = !StarterRun && !MainEnable;
            bool electricActive = powered && (Phase == BurnerPhase.Purge || StarterRun);
            PumpWatts = electricActive ? 250 + (Phase == BurnerPhase.IgnitionTrial ? 100 : 0) : 0;
            // A denied start still draws electrical charge; it never admits fuel.
            if (input.Request && powered && !manualOff) PumpWatts = Math.Max(PumpWatts, 350);
            float motorTarget = powered && PumpWatts > 0 ? 1 : 0;
            StarterSound += (motorTarget - StarterSound) * (1 - (float)Math.Exp(-dt / .4f));
            if (StarterSound < .0001f) StarterSound = 0;
            if (input.PressureAbs >= 21.8f) WarmupComplete = true;
            else if (input.PressureAbs <= 1.1f && input.TemperatureC <= 105 && !input.FlameOn && Phase == BurnerPhase.Off)
                WarmupComplete = false;
            StartupGain = 1;
            if (!WarmupComplete && mainSafe && draught && flame && (StarterRun || MainEnable))
            {
                // Current DV presets: Standard 1, Comfort .25, Realistic 2.
                // Calibrated for about five minutes on Standard with the stated
                // startup procedure; retain their relative timing differences.
                float difficulty = Clamp(11 / Math.Max(.25f, input.StartupSetting), 1, 44);
                float stationary = Clamp(1 - Math.Abs(input.ForwardSpeed), 0, 1);
                float pressureFade = 1 - Smooth((input.PressureAbs - 16) / 6);
                // cp92 (James): once the main burner is lit, compress far less and fade
                // out by 18 bar, so pressure still jumps when the atomised main burner
                // comes in but climbs to working pressure over a minute or two, not seconds.
                // The starter-only phase keeps its full calibration.
                float weight = MainEnable ? .2f * (1 - Smooth((input.PressureAbs - 4) / 14)) : pressureFade;
                StartupGain += (difficulty - 1) * stationary * weight;
            }
        }
    }

    public sealed class BurnerSimulation : SimComponent
    {
        private readonly Dictionary<string, Port> outputs = new Dictionary<string, Port>();
        private readonly Dictionary<string, PortReference> inputs = new Dictionary<string, PortReference>();
        private readonly FuseReference main, aux;
        private readonly float minimumWater;
        private bool inferLegacyWarmup;
        private bool inferLegacyMain;
        private int initializationTicks;
        // Set by a load that had the main flame alight. The tender's oil and master
        // valve reach the engine through the coupling, which can be a little later
        // than the engine's first tick. 1.2 read that as "no oil" and put the fire out.
        private bool resumeMain;
        private float resumeTime, relitTime;
        private const float TenderWait = 10, RelightTime = 1.5f;
        private bool pendingRequest;
        public readonly Port Control;
        public readonly BurnerLogic Logic = new BurnerLogic();
        public override bool HasSaveData { get { return true; } }

        public BurnerSimulation(BurnerDefinition definition) : base(definition.ID)
        {
            minimumWater = definition.MinimumWaterLevel;
            Control = AddPort(new PortDefinition(PortType.EXTERNAL_IN, PortValueType.CONTROL, "EXT_IN"));
            foreach (string name in Burner.OutputNames)
            {
                PortValueType type = name.EndsWith("WATTS") ? PortValueType.POWER : PortValueType.GENERIC;
                outputs.Add(name, AddPort(new PortDefinition(PortType.READONLY_OUT, type, name), name == "STARTUP_GAIN" ? 1 : 0));
            }
            foreach (var pair in Burner.References)
            {
                bool writable = pair.Key == "REQUEST" || pair.Key == "BUFFER_CHANGE" || pair.Key == "EXTINGUISH_REQUEST";
                inputs.Add(pair.Key, AddPortReference(new PortReferenceDefinition(PortValueType.GENERIC, pair.Key, writable)));
            }
            main = AddFuseReference("fiveATFuse.MAIN");
            aux = AddFuseReference("fiveATAux.OUT");
        }

        private float Read(string name) { return inputs[name].Value; }
        public override void Tick(float delta)
        {
            bool request = Read("REQUEST") >= .5f;
            if (request) inputs["REQUEST"].Value = 0;
            if (initializationTicks < 2)
            {
                initializationTicks++;
                // Native Boiler.SetSaveStateData restores the private vessel,
                // but its pressure/water/temperature readouts stay zero until
                // the first boiler tick. The derived airflow follows its native
                // exhaust source one tick later. Give those readouts at most
                // two ticks to publish before evaluating a saved hot flame.
                // A saved main flame needs no electricity, so a flat battery or an
                // open MAIN must not cut this wait short: it put the fire out.
                bool electric = main.State && aux.State && Read("CHARGE_AMOUNT") > .000001f;
                bool supplyReady = (electric || resumeMain || inferLegacyMain) &&
                    Read("FUEL_MASTER") >= .5f && Read("FUEL_AMOUNT") > .00001f && Read("BROKEN") < .5f;
                if (supplyReady && (Read("PRESSURE") <= 0 || Read("TEMPERATURE") <= 0 || Read("COMBUSTION_AIR") <= 0))
                {
                    pendingRequest |= request;
                    return;
                }
            }
            bool relight = false;
            if (resumeMain)
            {
                resumeTime += delta;
                bool oil = Read("FUEL_MASTER") >= .5f && Read("FUEL_AMOUNT") > .00001f;
                if (!oil && resumeTime < TenderWait && !request && Read("BROKEN") < .5f)
                    return; // Nothing is fed or put out until the tender answers.
                // The few seconds without oil may have emptied the firebox. Light it
                // again from the saved flame, once, for as long as the feed needs.
                relight = oil && relitTime < RelightTime;
                relitTime += delta;
                if (!relight) resumeMain = false;
            }
            request |= pendingRequest;
            pendingRequest = false;
            var input = new BurnerLogic.Inputs {
                Request = request, MainPower = main.State, AuxPower = aux.State,
                ChargeMJ = Read("CHARGE_AMOUNT"), FuelMaster = Read("FUEL_MASTER"), FuelLitres = Read("FUEL_AMOUNT"),
                Broken = Read("BROKEN") >= .5f, WaterLevel = Read("WATER_LEVEL"), MinimumWaterLevel = minimumWater,
                PressureAbs = Read("PRESSURE"), TemperatureC = Read("TEMPERATURE"), SteamQuality = Read("STEAM_QUALITY"),
                FanControl = Read("FAN_CONTROL"), AtomiserControl = Read("ATOMISER_CONTROL"), MainFuel = Control.Value,
                FlameOn = Read("FIRE_ON") >= .5f, Combustion = Read("COMBUSTION"), MainFeed = Read("MAIN_FEED"),
                ExhaustAir = Read("EXHAUST_AIR"), CombustionAir = Read("COMBUSTION_AIR"), ForwardSpeed = Read("FORWARD_SPEED"),
                StartupSetting = gameParams == null ? 2 : gameParams.SteamStartupMultiplier
            };
            if (relight && !input.FlameOn) { input.FlameOn = true; input.Combustion = Math.Max(input.Combustion, .001f); }
            else relight = false;
            if (inferLegacyWarmup)
            {
                // Older saves contain only oilValve/val. Avoid granting a fresh
                // cold-start heat bonus to an already hot saved locomotive.
                if (input.PressureAbs > 1.1f || input.TemperatureC > 105) Logic.MarkWarmupComplete();
                inferLegacyWarmup = false;
            }
            if (inferLegacyMain)
            {
                // Old saves did not distinguish a proven main flame from the
                // shared firebox flag. Infer only a hot, supported main setup;
                // Tick still checks fuel, water, steam, draught and combustion.
                Logic.InferRestoredMain(input.FlameOn && input.PressureAbs >= 4 &&
                    input.PressureAbs * input.AtomiserControl > 2 && input.SteamQuality >= .9f &&
                    input.MainFuel > .0001f);
                inferLegacyMain = false;
            }
            bool wasMainEnabled = Logic.MainEnable;
            BurnerPhase previousPhase = Logic.Phase;
            Logic.Tick(delta, input);
            // Event-only diagnostics: capture why a real flame/feed shutdown
            // happened, rather than inferring control state from player memory.
            if ((wasMainEnabled && !Logic.MainEnable) ||
                (previousPhase != BurnerPhase.Lockout && Logic.Phase == BurnerPhase.Lockout))
                Debug.LogWarning(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                    "[PROTO5AT burner] Shutdown {0}->{1}; main={2}->{3}; dt={4:F4}s speed={5:F2}m/s " +
                    "fan={6:F3} actualAir={7:F4} exhaustAir={8:F4} pressureAbs={9:F3} atomiser={10:F3} " +
                    "oilFeed={11:F3} nativeFeed={12:F4} flame={13} combustion={14:F6} " +
                    "fuelMaster={15:F1} fuelL={16:F2} chargeMJ={17:F6} mainPower={18} aux={19} " +
                    "water={20:F4} crown={21:F4} steamQuality={22:F4} broken={23}",
                    previousPhase, Logic.Phase, wasMainEnabled, Logic.MainEnable, delta, input.ForwardSpeed,
                    Logic.FanSpeed, input.CombustionAir, input.ExhaustAir, input.PressureAbs, input.AtomiserControl,
                    input.MainFuel, input.MainFeed, input.FlameOn, input.Combustion, input.FuelMaster,
                    input.FuelLitres, input.ChargeMJ, input.MainPower, input.AuxPower, input.WaterLevel,
                    input.MinimumWaterLevel, input.SteamQuality, input.Broken));
            outputs["STARTER_RUN"].Value = Logic.StarterRun ? 1 : 0;
            outputs["STARTER_SOUND"].Value = Logic.StarterSound;
            outputs["FAN_SPEED"].Value = Logic.FanSpeed;
            outputs["FAN_WATTS"].Value = Logic.FanWatts;
            outputs["PUMP_WATTS"].Value = Logic.PumpWatts;
            // cp92 (James): oil feed depends only on boiler pressure, atomiser and the
            // OIL FEED setting. Air shortage reduces combustion through the native
            // firebox oxygen model instead of throttling the fuel.
            outputs["MAIN_ENABLE"].Value = Logic.MainEnable ? 1 : 0;
            outputs["IGNITION"].Value = Logic.Ignite ? 1 : 0;
            outputs["EXTINGUISH"].Value = Logic.Extinguish ? 1 : 0;
            outputs["STARTUP_GAIN"].Value = Logic.StartupGain;
            outputs["STATE"].Value = (float)Logic.Phase;
            if (Logic.Extinguish)
            {
                inputs["REQUEST"].Value = 0;
                inputs["EXTINGUISH_REQUEST"].Value = 1;
                float remainingFuel = Read("FUEL_BUFFER");
                if (remainingFuel > 0) inputs["BUFFER_CHANGE"].Value = -remainingFuel;
            }
            else
            {
                inputs["EXTINGUISH_REQUEST"].Value = 0;
                if (Logic.Ignite || (relight && Logic.MainEnable)) inputs["REQUEST"].Value = 1;
            }
        }

        public override JObject GetSaveStateData()
        {
            // Existing oilValve/val data remains compatible with old saves.
            return new JObject {
                ["val"] = Control.Value, ["burnerVersion"] = 1,
                ["phase"] = (int)Logic.Phase, ["phaseTime"] = Logic.PhaseTime,
                ["proofTime"] = Logic.ProofTime, ["flameLossTime"] = Logic.FlameLossTime,
                ["warmupComplete"] = Logic.WarmupComplete, ["mainProven"] = Logic.MainProven
            };
        }

        public override void SetSaveStateData(JObject data)
        {
            float value = (float?)data["val"] ?? 0;
            Control.Value = float.IsNaN(value) || float.IsInfinity(value) ? 0 : Mathf.Clamp01(value);
            int saved = (int?)data["phase"] ?? 0;
            bool warmupComplete = (bool?)data["warmupComplete"] ?? false;
            Logic.Restore(Enum.IsDefined(typeof(BurnerPhase), saved) ? (BurnerPhase)saved : BurnerPhase.Off,
                warmupComplete, (bool?)data["mainProven"] ?? false);
            inferLegacyWarmup = data["warmupComplete"] == null;
            inferLegacyMain = data["mainProven"] == null;
            resumeMain = Logic.MainProven;
            resumeTime = relitTime = 0;
        }
    }
}
