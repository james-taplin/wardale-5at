using System;
using System.Collections.Generic;
using UnityEngine;

public static partial class Proto5ATBuild
{
    static void CheckSuperheatedSteam(GameObject prefab,Action<bool,string> check)
    {
        var supplied=new Dictionary<string,float>{
            {"throttle.EXT_IN",1},{"reverser.REVERSER",(.255f-.05f)/.7f},{"cylinderCock.EXT_IN",1},
            {"boiler.PRESSURE",22},{"boiler.TEMPERATURE",217},{"boiler.OUTLET_STEAM_QUALITY",1},
            {"firebox.TEMPERATURE",1400},{"firebox.HEAT",RatedFuelThermalWatts*.82f},
            {"lubricator.LUBRICATION_NORMALIZED",1},{"traction.WHEEL_SPEED_KMH_EXT_IN",10},
            {"traction.WHEEL_RPM_EXT_IN",10f/3.6f/(2*Mathf.PI*.94f)*60}
        };
        using(var graph=new PhysicsGraph(prefab,PhysicsNodeNames(prefab),supplied)){
            check(graph.Read("steamEngine.WATER_IN_CYLINDERS_NORMALIZED")>0,"native cold spawn retains its initial cylinder water");
            // Remove the native initial water for this isolated case, so the next
            // assertion measures newly formed condensate rather than inherited water.
            NativeSet(graph.ports["steamEngine.WATER_IN_CYLINDERS_NORMALIZED"],0);
            NativeSet(graph.ports["cylinderCock.EXT_IN"],0);
            NativeSet(graph.ports["traction.WHEEL_RPM_EXT_IN"],1);
            for(int i=0;i<25;i++)graph.Tick(.02f);
            float coldWater=graph.Read("steamEngine.WATER_IN_CYLINDERS_NORMALIZED");
            check(coldWater>0,"450 C dry inlet still condenses in initially cold cylinders: "+coldWater);
            check(Mathf.Abs(graph.Read("fiveATLimitedInletTemperature.OUT")-450)<.01f,"native steam-engine inlet receives design 450 C superheat");
            NativeSet(graph.ports["cylinderCock.EXT_IN"],1);
            NativeSet(graph.ports["traction.WHEEL_RPM_EXT_IN"],supplied["traction.WHEEL_RPM_EXT_IN"]);
            for(int i=0;i<6000;i++)graph.Tick(.02f);
            float hotCylinder=graph.Read("steamEngine.CYLINDER_TEMPERATURE");
            float dryWater=graph.Read("steamEngine.WATER_IN_CYLINDERS_NORMALIZED");
            // Native wall temperature follows intermittent valve admission and cooling;
            // it need not equal the inlet steam's 450 C at this low-speed operating point.
            check(hotCylinder>100 && dryWater<.001f,"hot dry-steam operation warms cylinders and clears startup condensate through cocks: "+hotCylinder+" C / "+dryWater);
            NativeSet(graph.ports["cylinderCock.EXT_IN"],0);
            NativeSet(graph.ports["boiler.OUTLET_STEAM_QUALITY"],.5f);
            for(int i=0;i<250;i++)graph.Tick(.02f);
            float wetWater=graph.Read("steamEngine.WATER_IN_CYLINDERS_NORMALIZED");
            check(wetWater>dryWater+.01f,"wet boiler carry-over still accumulates liquid despite superheat: "+wetWater);
            NativeSet(graph.ports["boiler.OUTLET_STEAM_QUALITY"],1);NativeSet(graph.ports["cylinderCock.EXT_IN"],1);
            for(int i=0;i<1500;i++)graph.Tick(.02f);
            check(graph.Read("steamEngine.WATER_IN_CYLINDERS_NORMALIZED")<.001f,"native cocks drain carried-over water when supply is dry again");
            NativeSet(graph.ports["firebox.TEMPERATURE"],100);
            for(int i=0;i<4;i++)graph.Tick(.02f);
            check(Mathf.Abs(graph.Read("fiveATLimitedInletTemperature.OUT")-217)<.01f,"no superheater temperature rise leaves saturated-temperature steam at 217 C");
            var engine=graph.sims["steamEngine"];
            var expansion=engine.GetType().GetMethod("CondensationExpansionRatio",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
            float saturatedExpansion=(float)expansion.Invoke(engine,null);
            NativeSet(graph.ports["firebox.TEMPERATURE"],1400);for(int i=0;i<4;i++)graph.Tick(.02f);
            float hotExpansion=(float)expansion.Invoke(engine,null);
            check(hotExpansion>saturatedExpansion*2,"native superheat extends expansion before condensation: "+saturatedExpansion+" -> "+hotExpansion);
        }
    }
}
