using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    // Sources, dimensional derivations and explicit simulation approximations: POWER_AND_PHYSICS.md.
    const float RatedFuelThermalWatts = 2380000f / .143f;
    const float RatedFuelLitresPerSecond = RatedFuelThermalWatts / (43000000f * .85f);
    const float BurnerBufferSeconds = .5f;
    const float BurnerBufferKg = RatedFuelThermalWatts / 32000000f * BurnerBufferSeconds;
    // 80 t calibration baseline with the original 600 sand. The enlarged 900 sand load
    // (Proto5ATBuild sand +50%) makes the actual working mass about 80.3 t.
    const float LocoDryMass = 80000f - 5000f - 600f - 90f - BurnerBufferKg;
    const float NativeSteamMassScale = 4.5f / 6.11968422f;
    const float NativeStartingTorqueScale = 146f / 152.00145f;
    const float NativePeakTorqueGain = 2580000f / (2431732.18f * NativeStartingTorqueScale);
    const float RatedRailEfficiency = (1890000f + .002f * .5f * 142200f * 9.81f * 113f / 3.6f) / 2380000f;
    const float BoilerHeatFraction = .81766523f; // derived at Wardale's 105 C feedwater (section 15.1)
    // 0.1.29 gameplay credit for auxiliary exhaust (turbine/compressor) returned to the feed
    // circuit: 120 C instead of 105 C, about 2.9% more steam per unit boiler heat. No water is returned.
    const float FeedwaterTemperatureC = 120f;
    // Native coal-equivalent combustion uses 13.899433 kg air/kg at its excess-air allowance.
    const float RatedBurnerAirKgPerSecond = RatedFuelThermalWatts / 32000000f * 13.899433f;

    static void ReplacePhysicsReference(Component conn, string reference, string port)
    {
        RemoveReference(conn, (r,p) => r == reference); Reference(conn, reference, port);
    }
    static string PhysicsAffine(Transform sim, Component conn, string id, string input, float scale, float offset)
    {
        var c=NewDefinition(sim,id,"CCL.Types.Components.Simulation.ConstantMultiplierOffsetDefinition");
        Set(c,"Multiplier",scale); Set(c,"Offset",offset); Reference(conn,id+".IN",input); SerializeDefinition(c);
        return id+".OUT";
    }
    static string PhysicsFunction(Transform sim, Component conn, string id, int kind, params string[] inputs)
    {
        var c=NewDefinition(sim,id,SimPrefix+"ConfigurableFunctionDefinitionProxy"); Set(c,"type",kind);
        SetArraySize(c,"readers",inputs.Length);
        for(int i=0;i<inputs.Length;i++) { Set(c,$"readers.Array.data[{i}].ID","P"+i); Set(c,$"readers.Array.data[{i}].valueType",100); Reference(conn,id+".P"+i,inputs[i]); }
        Set(c,"outReadOut.valueType",100); SerializeDefinition(c); return id+".OUT";
    }
    static void ConfigurePhysicsAsset(CarDef car, Object type)
    {
        Set(type,"rollingResistanceCoefficient",.002f);
        if (!car.Tender) {
            Set(type,"brakes.brakeValveType",1); // CCL SelfLap -> native selfLappingController.
            Set(type,"brakes.TrainBrakeCurveType",0); // Linear handle -> selected pipe pressure.
        }
        // DV averages the vehicle's weight over all five axles: correct 48 t effective to 60 t adhesive.
        Set(type,"wheelslipFrictionCoefficient",car.Tender ? .2f : 146000f/(80000f*9.81f*3f/5f));
        // The stock bogies carry half the total mass. This gives 5.5% weight at full brake.
        // CCL brake curves map handle position, NOT speed: the 5AT high-speed brake stage is unavailable.
        Set(type,"brakes.brakingForcePerBogieMultiplier",.055f*9.81f/(15000f/11500f*.5f));
    }
    static void BuildPhysics(CarDef car, GameObject root, Transform sim)
    {
        Section(car.Name+": derived physics");
        if(car.Tender) { Line("27 t tare + 46 t water + 7 t diesel = 80 t full; charge has zero native resource mass."); return; }
        var conn=sim.GetComponent(T(SimPrefix+"SimConnectionsDefinitionProxy"));
        var engine=Named(sim,"steamEngine","CCL.Types.Proxies.Simulation.Steam.ReciprocatingSteamEngineDefinitionProxy");
        Set(engine,"numCylinders",2); Set(engine,"cylinderBore",Mathf.Sqrt(.45f*.45f-.09f*.09f)); Set(engine,"pistonStroke",.8f);
        Set(engine,"minCutoff",.05f); Set(engine,"maxCutoff",.75f); Set(engine,"throttleMaxFlow",12f);
        // Numerical compliance volume, not a claim that the real valve chests hold one cubic metre.
        Set(engine,"steamChestVolume",1000f); SerializeDefinition(engine);
        var powered=sim.Find("poweredAxles").GetComponent(T(SimPrefix+"ConfigurablePortDefinitionProxy")); Set(powered,"value",3f); SerializeDefinition(powered);
        var boiler=Named(sim,"boiler","CCL.Types.Proxies.Simulation.Steam.BoilerDefinitionProxy");
        Set(boiler,"diameter",1.7f); Set(boiler,"length",5.5f); Set(boiler,"capacityMultiplier",7.5f/(Mathf.PI*.85f*.85f*5.5f));
        Set(boiler,"spawnPressure",1f); Set(boiler,"spawnWaterLevel",5000f*(1.04f+.00943f-.000129f));
        Set(boiler,"thermalInsulance",2f); Set(boiler,"maxInjectorRate",17000f/3600f*1.5f);
        Set(boiler,"defaultFeedwaterTemperature",FeedwaterTemperatureC); Set(boiler,"waterConsumptionMultiplier",1f);
        Set(boiler,"maxBlowdownRate",10f); Set(boiler,"safetyValveOpeningPressure",22.3f);
        Set(boiler,"safetyValveClosingPressure",22f); Set(boiler,"safetyValveSlop",.1f); Set(boiler,"maxSafetyValveVentRate",6f); SerializeDefinition(boiler);
        var fire=Named(sim,"firebox","CCL.Types.Proxies.Simulation.Steam.FireboxDefinitionProxy");
        Set(fire,"maxCoalCapacity",BurnerBufferKg); Set(fire,"burnTime",BurnerBufferSeconds); Set(fire,"efficiencyAtMaxCombustion",.82f);
        // The coal donor's slow combustion smoothing overruns a small liquid
        // inventory during ramp-up. Keep its response shorter than residence.
        Set(fire,"combustionRateSmoothTime",.1f);
        Set(fire,"startupMaxPressure",1f); SerializeDefinition(fire);
        // This native airflow branch is connected to actual powered fan speed by
        // BuildPhysicalPrimer after electrics/physics are authored. Native exhaust
        // draught and the existing damper remain part of the combustion model.
        var burnerAir=PhysicsAffine(sim,conn,"fiveATBurnerAir","oilBurner.STOKING_NORMALIZED",RatedBurnerAirKgPerSecond,0);
        var damperAir=PhysicsAffine(sim,conn,"fiveATBurnerDamper","damper.EXT_IN",.9f,.1f);
        burnerAir=NativeProduct(sim,conn,"fiveATDampedBurnerAir",burnerAir,damperAir);
        var combustionAir=PhysicsFunction(sim,conn,"fiveATCombustionAir",0,"exhaust.AIR_FLOW",burnerAir);
        ReplacePhysicsReference(conn,"firebox.AIR_FLOW",combustionAir);
        var execution=(IList)NativeField(conn,"executionOrder");
        int airAt=execution.IndexOf(fire);
        foreach(string id in new[]{"fiveATBurnerAir","fiveATBurnerDamper","fiveATDampedBurnerAir","fiveATCombustionAir"}) {
            var node=sim.Find(id).GetComponent(T(SimPrefix+"SimComponentDefinitionProxy"));
            execution.Remove(node); execution.Insert(airAt++,node);
        }
        EditorUtility.SetDirty(conn);
        Line("Oil-burner combustion-air allowance: "+RatedBurnerAirKgPerSecond+" kg/s at full admission/damper; native steam draught retained; no extra heat or startup multiplier.");
        var constants=Ports(sim,"fiveATPhysics",("ZERO",3,100,0), ("ONE",3,100,1), ("EPSILON_SPEED",3,100,.1f),
            ("START_TORQUE",3,100,170000f*.94f), ("POWER_RISE",3,100,200000f), ("STEAM_TEMP",3,100,450f), ("FEED_TEMP",3,100,FeedwaterTemperatureC));
        // CCL's S282 superheater connects firebox temperature to the native inlet-temperature
        // port. Keep that native expansion/condensation path, calibrated to 5AT's 450 C inlet.
        // Quality remains the boiler outlet's dryness fraction, never a constant "dry" override.
        var heatRise=PhysicsAffine(sim,conn,"fiveATSuperheatRise","firebox.TEMPERATURE",233f/1300f,-100f*233f/1300f);
        heatRise=PhysicsFunction(sim,conn,"fiveATPositiveSuperheat",0,heatRise,"fiveATPhysics.ZERO");
        var inlet=NativeSum(sim,conn,"fiveATInletTemperature","boiler.TEMPERATURE",heatRise);
        inlet=PhysicsFunction(sim,conn,"fiveATLimitedInletTemperature",1,inlet,"fiveATPhysics.STEAM_TEMP");
        ReplacePhysicsReference(conn,"steamEngine.INTAKE_TEMPERATURE",inlet);
        ReplacePhysicsReference(conn,"boiler.FEEDWATER_TEMPERATURE","fiveATPhysics.FEED_TEMP");
        var heat=PhysicsAffine(sim,conn,"fiveATBoilerHeat","firebox.HEAT",BoilerHeatFraction,0);
        ReplacePhysicsReference(conn,"boiler.HEAT",heat);
        var flow=PhysicsAffine(sim,conn,"fiveATCylinderSteamMass","steamEngine.INTAKE_FLOW",NativeSteamMassScale,0);
        ReplacePhysicsReference(conn,"steamConsumptionCalculator.ENGINE",flow);
        // Native piston solver remains the source. The following graph bounds power by the published envelope.
        var square=NativeScale(sim,conn,"fiveATSpeedSquared","traction.WHEEL_SPEED_KMH_EXT_IN",1,2);
        var speed=NativeScale(sim,conn,"fiveATSpeedMagnitude",square,1,.5f);
        var safeSpeed=PhysicsFunction(sim,conn,"fiveATNonzeroSpeed",0,speed,"fiveATPhysics.EPSILON_SPEED");
        var inverse=NativeScale(sim,conn,"fiveATInverseSpeed",safeSpeed,1,-1);
        var rise=PhysicsAffine(sim,conn,"fiveATPowerRise",speed,200000f/54f,-113f*200000f/54f);
        rise=PhysicsFunction(sim,conn,"fiveATNonnegativePowerRise",0,rise,"fiveATPhysics.ZERO");
        rise=PhysicsFunction(sim,conn,"fiveATBoundedPowerRise",1,rise,"fiveATPhysics.POWER_RISE");
        var power=PhysicsAffine(sim,conn,"fiveATIndicatedEnvelope",rise,1,2380000f);
        var cap=NativeProduct(sim,conn,"fiveATPowerOverSpeed",power,inverse);
        cap=PhysicsAffine(sim,conn,"fiveATPowerTorqueLimit",cap,3.6f*.94f,0);
        cap=PhysicsFunction(sim,conn,"fiveATPositiveTorqueLimit",1,cap,"fiveATPhysics.START_TORQUE");
        var minusCap=PhysicsAffine(sim,conn,"fiveATNegativeTorqueLimit",cap,-1,0);
        var raw=PhysicsAffine(sim,conn,"fiveATCylinderTorque","steamEngine.TORQUE_OUT",NativeStartingTorqueScale,0);
        // The stock valve-flow approximation under-predicts the high-speed design point at the same mass flow.
        var highSpeedGain=PhysicsAffine(sim,conn,"fiveATHighSpeedExpansion",rise,(NativePeakTorqueGain-1f)/200000f,1);
        raw=NativeProduct(sim,conn,"fiveATCalibratedCylinderTorque",raw,highSpeedGain);
        var torque=PhysicsFunction(sim,conn,"fiveATForwardTorqueLimit",1,raw,cap);
        torque=PhysicsFunction(sim,conn,"fiveATReverseTorqueLimit",0,torque,minusCap);
        var fraction=PhysicsAffine(sim,conn,"fiveATLossSpeedFraction",speed,1f/113f,0);
        fraction=PhysicsFunction(sim,conn,"fiveATBoundedLossFraction",1,fraction,"fiveATPhysics.ONE");
        var efficiency=PhysicsAffine(sim,conn,"fiveATRailEfficiency",fraction,RatedRailEfficiency-1f,1);
        var output=NativeProduct(sim,conn,"fiveATRailTorque",torque,efficiency);
        var finalTorque=sim.Find("fiveATRailTorque").GetComponent(T(SimPrefix+"ConfigurableMultiplierDefinitionProxy"));
        Set(finalTorque,"mulReadOut.type",1); Set(finalTorque,"mulReadOut.valueType",101); SerializeDefinition(finalTorque);
        var so=new SerializedObject(conn); var connections=so.FindProperty("connections");
        bool replaced=false;
        for(int i=0;i<connections.arraySize;i++) {
            var row=connections.GetArrayElementAtIndex(i);
            if(row.FindPropertyRelative("fullPortIdIn").stringValue=="traction.TORQUE_IN") {row.FindPropertyRelative("fullPortIdOut").stringValue=output;replaced=true;}
        }
        if(!replaced) throw new InvalidOperationException("Native traction torque connection missing");
        so.ApplyModifiedPropertiesWithoutUndo();
        // Preserve the native feedback loops, but evaluate new feed-forward nodes before their consumers.
        var order=(IList)conn.GetType().GetField("executionOrder").GetValue(conn);
        Action<string[],string> before=(ids,destination)=>{
            var nodes=ids.Select(id=>sim.Find(id).GetComponent(T(SimPrefix+"SimComponentDefinitionProxy"))).ToArray();
            foreach(var node in nodes) order.Remove(node);
            int at=order.IndexOf(sim.Find(destination).GetComponent(T(SimPrefix+"SimComponentDefinitionProxy")));
            foreach(var node in nodes) order.Insert(at++,node);
        };
        before(new[]{"fiveATBoilerHeat"},"boiler");
        before(new[]{"fiveATSuperheatRise","fiveATPositiveSuperheat","fiveATInletTemperature","fiveATLimitedInletTemperature"},"steamEngine");
        before(new[]{"fiveATCylinderSteamMass"},"steamConsumptionCalculator");
        EditorUtility.SetDirty(conn); SerializeDefinition(conn);
        Line($"80 t calibration baseline (600 sand), about 80.3 t working with 900 sand; 3 powered axles; annular bore {Mathf.Sqrt(.45f*.45f-.09f*.09f):F6} m, 0.8 m stroke, 75% cutoff; 21 bar gauge normal / 21.3 safety.");
        Line($"Diesel {RatedFuelLitresPerSecond:F6} L/s rated, heat split {BoilerHeatFraction:F6}; indicated envelope 2.38/2.58 MW, calibrated rail efficiency {RatedRailEfficiency:F6}.");
    }
    static void ValidatePhysics(CarDef car, GameObject root, Dictionary<string,string> refs, Action<bool,string> check)
    {
        var sim=root.transform.Find("[sim]");
        var type=FindAsset("CustomCarType");
        check(Mathf.Abs(Get<float>(type,"mass")-car.Mass)<.1f,car.Id+" resource-exclusive mass");
        check(Mathf.Abs(Get<float>(type,"brakes.brakingForcePerBogieMultiplier")-.82731f)<.0001f,car.Id+" 5.5% weight native brake derivation");
        if(car.Tender) {
            var water=Named(sim,"water","CCL.Types.Proxies.Resources.ResourceContainerProxy");
            check(Get<float>(water,"capacity")==46000f,"46,000 L tender water");
            check(Mathf.Abs(car.Mass+46000+FuelLitres*.85f-80000)<.1f,"80 t full tender mass"); return;
        }
        var boiler=Named(sim,"boiler","CCL.Types.Proxies.Simulation.Steam.BoilerDefinitionProxy");
        var engine=Named(sim,"steamEngine","CCL.Types.Proxies.Simulation.Steam.ReciprocatingSteamEngineDefinitionProxy");
        check(Get<float>(sim.Find("poweredAxles").GetComponent(T(SimPrefix+"ConfigurablePortDefinitionProxy")),"value")==3,"three powered axles");
        check(Mathf.Abs(Get<float>(engine,"cylinderBore")*Get<float>(engine,"cylinderBore")-(.45f*.45f-.09f*.09f))<.00001,"piston rod area deducted");
        check(Get<float>(engine,"pistonStroke")==.8f && Get<float>(engine,"maxCutoff")==.75f,"800 mm stroke / 75% cutoff");
        check(Get<float>(boiler,"waterConsumptionMultiplier")==1,"unaccelerated water consumption");
        check(Get<float>(boiler,"safetyValveOpeningPressure")==22.3f,"safety pressure stored as absolute bar");
        check(Mathf.Abs(car.Mass+5000+600+90+BurnerBufferKg-80000)<.1f,"dry mass matches the 80 t calibration baseline (600 sand; 80.3 t working with 900)");
        check(refs["steamConsumptionCalculator.ENGINE"]=="fiveATCylinderSteamMass.OUT","corrected cylinder steam mass reaches boiler");
        check(refs["boiler.HEAT"]=="fiveATStartupBoilerHeat.MUL_OUT" && refs["fiveATStartupBoilerHeat.A"]=="fiveATBoilerHeat.OUT","startup time compression wraps the existing single boiler heat path");
        check(refs["steamEngine.INTAKE_TEMPERATURE"]=="fiveATLimitedInletTemperature.OUT","steam temperature bounded at 450 C");
        check(refs["steamEngine.INTAKE_QUALITY"]=="boiler.OUTLET_STEAM_QUALITY","native dry/wet steam quality and boiler priming remain connected");
        var torque=sim.Find("fiveATRailTorque").GetComponent(T(SimPrefix+"ConfigurableMultiplierDefinitionProxy"));
        check(Get<int>(torque,"mulReadOut.type")==1 && Get<int>(torque,"mulReadOut.valueType")==101,"traction source is OUT / TORQUE, not a read-only indicator port");
    }
}
