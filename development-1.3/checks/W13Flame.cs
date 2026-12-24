using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

/// <summary>James's question: does the fire still go out when the battery runs flat although steam, oil and draught are there? The battery is really emptied here, engine and tender, not only switched off.</summary>
public static partial class W13Rehearsal
{
    static bool Burning => V("firebox.FIRE_ON") > .5f && V("oilValve.MAIN_ENABLE") > .5f && V("oilBurner.STOKING_NORMALIZED") > 0;
    static float Charge => V("fiveATCharge.AMOUNT") + bank;
    /// <summary>Leaves a few seconds' worth in both batteries; what is switched on uses it up by itself.</summary>
    static void Nearly(float joules = 3000) { In("fiveATCharge.CONSUME_EXT_IN", Mathf.Max(0, V("fiveATCharge.AMOUNT") - joules / 1e6f)); bank = 0; }
    /// <summary>In steam on the main burner, starter off, dynamo shut.</summary>
    static void InSteam(float bar = 15) { rolling = false; climb = load = speed = 0; wet = false; Begin(); Start(false); In("dynamoControl.EXT_IN", 0); In("oilValve.EXT_IN", .6f); In("blower.EXT_IN", 1); Go(900, () => Bar >= bar, .04f); }
    static object Parse(string text, object like) => like.GetType().GetMethod("Parse", new[] { typeof(string) }).Invoke(null, new object[] { text });

    static void Flame()
    {
        errors.Clear();
        void Case(string what, float bar, float kmh, float regulator, float oil, float fan, bool starter = false, float step = .02f, float atomiser = 1, float damper = 1)
        {
            InSteam(bar); In("oilValve.EXT_IN", oil); In("atomizerValve.EXT_IN", atomiser); In("damper.EXT_IN", damper); In("blower.EXT_IN", fan); if (starter) { Burner(); Go(15); } if (kmh > 0) { rolling = true; load = 350000; speed = kmh / 3.6f; In("lubricatorControl.EXT_IN", 1); In("reverser.CONTROL_EXT_IN", .7f); In("throttle.EXT_IN", regulator); } Go(5, null, step);
            bool before = Burning; string was = State; In("fiveATCabLight.EXT_IN", 1); In("fiveATLightSelector.FRONT_HEADLIGHTS_EXT_IN", 1); Nearly(); bool empty = Go(120, () => V("fiveATCharge.AMOUNT") <= 1e-6f || !Lit("fiveATFuse.MAIN"), step); float when = clock; bool held = !Go(120, () => !Burning, step);
            Test(before && empty && held, "battery runs flat, " + what, was + " before, " + State + (held ? " two minutes after" : " " + F(clock - when) + " s after") + ", MAIN " + (Lit("fiveATFuse.MAIN") ? "in" : "tripped") + ", air " + F(V("fiveATActualCombustionAir.MUL_OUT"), "F2") + ", " + F(Bar) + " bar, " + F(speed * 3.6f, "F0") + " km/h"); rolling = false;
        }
        Case("standing, fans on", 15, 0, 0, .4f, 1); Case("standing, fans off", 15, 0, 0, .4f, 0); Case("standing at 4 bar", 4, 0, 0, .3f, 1); Case("standing, a small fire", 15, 0, 0, .05f, .3f); Case("standing, full oil", 15, 0, 0, 1, 1);
        Case("starter still running", 15, 0, 0, .4f, 1, true); Case("pulling at 40 km/h", 18, 40, .6f, .6f, 1); Case("pulling at 100 km/h", 18, 100, .8f, .9f, 1); Case("pulling at 60 km/h with the starter still running", 18, 60, .5f, .6f, .5f, true); Case("coasting at 60 km/h, regulator shut", 18, 60, 0, .3f, 1);
        Case("damper nearly shut", 15, 0, 0, .3f, .5f, false, .02f, 1, .1f); Case("atomiser a quarter open", 15, 0, 0, .3f, .5f, false, .02f, .25f); foreach (float step in new[] { .005f, .1f, .2f }) Case("time steps of " + F(step * 1000, "F0") + " ms", 15, 0, 0, .4f, 1, false, step);

    }

    static void FlameBack()
    {
        errors.Clear();
        // the way back: dynamo on, breaker in, everything works again and the fire never noticed
        InSteam(); In("oilValve.EXT_IN", .4f); Nearly(); Go(60); bool lit = Burning; In("dynamoControl.EXT_IN", 1); Go(120); float got = V("fiveATCharge.AMOUNT"); Fuse("fiveATFuse.MAIN", true); Go(5); bool breaker = Lit("fiveATFuse.MAIN"), turns = V("oilValve.FAN_SPEED") > .5f; Go(30);
        Test(lit && got > .01f && breaker && turns && Burning, "with the battery flat the dynamo charges it again, MAIN goes back in and the fire stays lit", F(got * 277.8f) + " Wh in two minutes, MAIN " + (breaker ? "in" : "out") + ", fans " + (turns ? "turning" : "still") + ", " + State);

        // a save made on the road with a flat battery; with MAIN out; tender at once or late
        foreach (bool flat in new[] { true, false }) { InSteam(); In("oilValve.EXT_IN", .4f); if (flat) Nearly(); else Fuse("fiveATFuse.MAIN", false); Go(30); bool ok = Burning; float bar = Bar; var saved = Call(flow.GetType(), "GetSaveStateData", flow); string text = saved.ToString();
            foreach (float late in new[] { 0, .02f, .04f, .5f, 3 }) { Begin(Parse(text, saved)); if (flat) bank = 0; if (late > 0) { In("fiveATLightSupply.TENDER_PRESENT", 0); Go(late); In("fiveATLightSupply.TENDER_PRESENT", 1); } In("fiveATOilSupply.MASTER", 1); Go(20); Test(ok && Burning && Mathf.Abs(Bar - bar) < 1.5f, "save and reload in steam with " + (flat ? "a flat battery" : "MAIN out") + (late > 0 ? ", tender " + F(late) + " s late" : ""), State + ", " + F(bar) + " -> " + F(Bar) + " bar, MAIN " + (Lit("fiveATFuse.MAIN") ? "in" : "out") + ", charge " + F(V("fiveATCharge.AMOUNT"), "F3") + " MJ"); } }

    }

    static void FlameOut()
    {
        errors.Clear();
        // what must still put it out, battery or not
        void Out(string what, Action set, float wait = 10) { InSteam(); In("oilValve.EXT_IN", .4f); Nearly(); Go(30); bool ok = Burning; string before = State + ", oil " + F(V("oilBurner.STOKING_NORMALIZED"), "F3") + ", buffer " + F(V("firebox.COAL_LEVEL"), "F3") + ", charge " + V("fiveATCharge.AMOUNT"); set(); bool gone = Go(wait, () => V("firebox.FIRE_ON") < .5f); Go(5); Test(ok && gone && !Burning, "flat battery: " + what + " still puts the fire out", State + ", burning before " + ok + " (" + before + "), out within " + F(wait, "F0") + " s " + gone); }
        Out("closing the damper", () => In("damper.EXT_IN", 0)); Out("the tender fuel master", () => In("fiveATOilSupply.MASTER", 0)); Out("closing the oil feed", () => In("oilValve.EXT_IN", 0)); Out("closing the atomiser", () => In("atomizerValve.EXT_IN", 0)); Out("an empty tender", () => supply["tenderCoal"] = 0);
        Begin(); Fuse("fiveATFuse.MAIN", true); In("fiveATOilSupply.MASTER", 1); In("damper.EXT_IN", 1); In("blower.EXT_IN", .5f); Go(2); Burner(); Go(20); bool starting = V("firebox.FIRE_ON") > .5f; Nearly(); Go(60); Test(starting && V("firebox.FIRE_ON") < .5f, "the electric starter alone, without steam, does need the battery", State);
        Errors("nothing complains about flat batteries");
    }

    /// <summary>Random driving: every control, breaker, battery, tender and reload at random. A main flame that has oil, steam, air and water must never go out by itself, and one that lacks oil must.</summary>
    static void Fuzz()
    {
        errors.Clear(); int first = int.Parse(Environment.GetEnvironmentVariable("W13_SEED") ?? "1"), runs = int.Parse(Environment.GetEnvironmentVariable("W13_RUNS") ?? "4"); var wrong = new List<string>(); float lit = 0, all = 0; int loads = 0, flats = 0, losses = 0;
        for (int seed = first; seed < first + runs; seed++)
        {
            var r = new System.Random(seed); float R(float a, float b) => a + (float)r.NextDouble() * (b - a); InSteam(R(5, 19)); In("oilValve.EXT_IN", R(.1f, 1));
            if (r.Next(2) == 0) { rolling = true; speed = R(0, 45); load = R(0, 600000); In("lubricatorControl.EXT_IN", 1); In("reverser.CONTROL_EXT_IN", R(.6f, 1)); }
            var acts = new List<string>(); float good = 0, bad = 0, step = new[] { .02f, .02f, .05f, .1f }[r.Next(4)], next = clock + 5, end = clock + 150;
            void Wrong(string s) { wrong.Add("seed " + seed + ": " + s + " | " + State + ", " + F(Bar) + " bar, step " + step + ", last: " + string.Join(", ", acts.Skip(Math.Max(0, acts.Count - 4)).ToArray())); }
            while (clock < end)
            {
                if (clock >= next)
                {
                    next = clock + R(.1f, 14); string did; float o;
                    switch (r.Next(17))
                    {
                        case 0: o = r.Next(5) == 0 ? 0 : R(.02f, 1); In("oilValve.EXT_IN", o); did = "oil " + F(o, "F2"); break;
                        case 1: o = r.Next(5) == 0 ? 0 : R(.1f, 1); In("atomizerValve.EXT_IN", o); did = "atomiser " + F(o, "F2"); break;
                        case 2: o = r.Next(5) == 0 ? 0 : R(.02f, 1); In("damper.EXT_IN", o); did = "damper " + F(o, "F2"); break;
                        case 3: o = R(0, 1); In("blower.EXT_IN", o); did = "fans " + F(o, "F2"); break;
                        case 4: case 5: Burner(); did = "BURNER"; break;
                        case 6: bool on = !Lit("fiveATFuse.MAIN"); Fuse("fiveATFuse.MAIN", on); did = "MAIN " + on; break;
                        case 7: Nearly(1500); flats++; did = "battery flat"; break;
                        case 8: In("fiveATCharge.REFILL_EXT_IN", 5); bank = Bank; did = "battery charged"; break;
                        case 9: o = r.Next(3) == 0 ? 0 : 1; In("fiveATOilSupply.MASTER", o); did = "fuel master " + F(o); break;
                        case 10: o = R(0, 1); In("throttle.EXT_IN", o); did = "regulator " + F(o, "F2"); break;
                        case 11: o = R(0, 1); In("reverser.CONTROL_EXT_IN", o); did = "reverser " + F(o, "F2"); break;
                        case 12: o = R(0, 1); In("injector.EXT_IN", o); did = "injector " + F(o, "F2"); break;
                        case 13: o = r.Next(2); In("dynamoControl.EXT_IN", o); did = "dynamo " + F(o); break;
                        case 14: speed = rolling ? R(0, 45) : 0; did = "speed " + F(speed * 3.6f, "F0"); break;
                        case 15: In("whistle.EXT_IN", R(0, 1)); In("fiveATLightSelector.HEADLIGHTS_EXT_IN", r.Next(2)); In("fiveATCabLight.EXT_IN", r.Next(2)); In("fiveATWipers.EXT_IN", r.Next(2)); did = "whistle and lamps"; break;
                        default:
                            var s = Call(flow.GetType(), "GetSaveStateData", flow); bool ro = rolling, burning = Burning && good > 1; float b = bank, sp = speed, ld = load, master = V("fiveATOilSupply.MASTER"), was = clock, late = r.Next(2) == 0 ? 0 : R(0, 5); var keep = supply.ToDictionary(k => k.Key, k => k.Value);
                            Begin(Parse(s.ToString(), s)); clock = was; bank = b; speed = sp; load = ld; rolling = ro; foreach (var k in keep) supply[k.Key] = k.Value; loads++; did = "reload, tender " + F(late) + " s late, master " + F(master); acts.Add(did); Go(late, null, step); In("fiveATOilSupply.MASTER", master); Go(3, null, step);
                            if (burning && Can && !Burning) Wrong("the fire did not come back after a reload"); good = bad = 0; break;
                    }
                    if (acts.Count == 0 || acts[acts.Count - 1] != did) acts.Add(did);
                }
                bool main = V("oilValve.MAIN_ENABLE") > .5f; Go(step, null, step); all += step; if (V("firebox.FIRE_ON") > .5f) lit += step; bool can = Can; good = can ? good + step : 0; bad = can ? 0 : bad + step;
                if (main && V("oilValve.MAIN_ENABLE") < .5f) { losses++; if (good > 1) { Wrong("the main flame stopped with oil, steam, air and water there (" + F(good) + " s)"); break; } }
                if (V("fiveATOilSupply.MASTER") < .5f && bad > 15 && V("firebox.FIRE_ON") > .5f) { Wrong("still burning " + F(bad) + " s after the supply went"); break; }
                float c = V("fiveATCharge.AMOUNT"); if (c < 0 || c > V("fiveATCharge.CAPACITY") + .001f || Bar > 24 || Bar < -.01f || V("firebox.COAL_LEVEL") < -.001f) { Wrong("out of range: charge " + c + ", buffer " + V("firebox.COAL_LEVEL")); break; }
            }
        }
        rolling = false; Say("      random driving, seeds " + first + " to " + (first + runs - 1) + ": " + F(all / 60, "F0") + " minutes, alight " + F(lit / all * 100, "F0") + "%, " + loads + " reloads, " + flats + " flat batteries, main flame stopped " + losses + " times for a reason");
        foreach (string w in wrong.Take(12)) Say("      " + w); Test(wrong.Count == 0, "random driving finds no fault in fire, power and water", wrong.Count + " faults in " + runs + " drives"); Errors("nothing complains during random driving");
    }
    /// <summary>Everything a main flame needs is there, with a little to spare.</summary>
    static bool Can => V("fiveATOilSupply.MASTER") > .5f && supply["tenderCoal"] > 1 && V("boiler.WATER_LEVEL_NORMALIZED") > .605f && V("boiler.IS_BROKEN") < .5f && V("boiler.PRESSURE") >= 4.1f && V("atomizerValve.EXT_IN") * V("boiler.PRESSURE") > 2.1f && V("oilValve.EXT_IN") > .01f && V("fiveATActualCombustionAir.MUL_OUT") > .012f && V("boiler.OUTLET_STEAM_QUALITY") >= .905f;
}
