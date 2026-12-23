Checkpoint 62 — 14 October 2026. Wardale 5AT 0.9.5 installed.
Combined physical prime/ignite fills or tops up the existing 3.643 L burner buffer using tender fuel. MAIN and stored charge are required. With the tender master shut/disconnected, a powered press draws electrical energy but adds no fuel and does not ignite, even with fuel already in the buffer. Generator operation does not bypass this interlock or remove the primer load.
Verified package: build_out/release095_physical_primer. Native CCL configuration only; all model, UV, texture, animation, existing continuous-firing and auxiliary calibrations are retained.
0.9.4 built-in skin data retained byte-for-byte; moving-panel paint/cold-light corrections remain.
Career: 75,000 licence; 160,000 engine + 40,000 tender = 200,000 complete set.
Dependencies: DVCustomCarLoader + DVCustomLicenses; separate liveries and Wardale_Brakes remain unchanged.
Current evidence: HANDOFF.md. Pending live checks: docs/RELEASE_ACCEPTANCE_095.md.

# 5AT power and physics — current implementation

Historical checkpoint 37 evidence (model 0.1.26, 9 October 2026): Actual CCL engine/tender
loading passed; full driving and crash acceptance remains pending. Core power,
fuel heat and auxiliary calibration remains based on checkpoint 24. See HANDOFF.md
for current release evidence and latest cab/material/control changes.
Steam/physics uses CCL 3.1.9; the career licence additionally requires Custom Licenses. All changes are serialized
definitions and ports. The car pack contains no DLL; the separately installed Wardale_Brakes 0.1.1 adds only speed-dependent brake force. This is a
calibrated approximation of an unbuilt locomotive, not a validated digital twin.
The native bench results live in build_out/native-physics-checks.txt and
build_out/physics-calibrated-sweep.csv. A driving test in Derail Valley remains necessary.

The separate 0.2.0 release passes **87 native physics/thermal checks**, 38 native
power checks, 50 auxiliary checks, 70 firing/water checks, 1,329 build gates and
32 exported catalogue checks. Evidence: build_out/release020_wardale_catalogue.
At 120 C, a matched 17,487.45 kg/h steam demand ends after 30 minutes with
5,000 kg boiler water, no safety-valve loss and 21.905 bar absolute. Feedwater
consumption is 8,743.722 kg; oil remains 0.455333 L/s. The historical 17 t/h
demand now wastes the additional heat through the safety valves and loses about
291 kg boiler water; it is no longer a balanced-load test.

Historical 105 C calibration (75 checks): the native graph gives 1,890.03 kW estimated drawbar power
at 113 km/h, 145.52 kN low-speed mean torque-equivalent force, and 2,579.92 kW
limited indicated power at 167 km/h. Cylinder steam demand at those two speed
points is 4.5001 and 4.5017 kg/s. With an established hot fire, 30 minutes at
17,000 kg/h total steam demand holds 22.00 bar absolute, consumes 8,500 kg
feedwater and approximately 0.45533 L/s diesel. These results validate the
calibration and energy balance, not the full game's vehicle behaviour.

## Current crash/boiler gameplay balance

The native boiler.IS_BROKEN explosion signal has a Boiler prefab anchor and full-car
explosion enabled. Body damage lowers the permitted pressure via a piecewise-linear
multiplier of the 22.3 bar absolute safety opening: health 0/.25/.50/.75/.90/1
maps to .08/.30/.60/.92/1.10/1.25. At 75% health the limit is about 20.5 bar
absolute; at full health it is 27.875. Healthy normal 22-bar operation is below
that limit. Crown-sheet damage remains active. Difficulty can disable failures.
Native simulation checks passed; actual crash effects still need game acceptance.
This is a gameplay drawback, not a recovered pressure-vessel strength calculation.

## Evidence and targets

The principal source is Dave Wardale, *The Design of the Proposed 5AT*, York,
2006: reference/Dave_Wardale_York_paper.pdf. The extracted searchable text is
reference/Wardale_York_text.txt. Section numbers below refer to that paper.
These are design predictions, not measurements from a completed locomotive.

| Quantity | Design value | Source |
|---|---:|---|
| Engine working mass / adhesive mass | 80 t / 60 t | §7.1.3 |
| Driving wheels | 1,880 mm diameter, three powered axles | §7.1 |
| Tender supplies | 46 t water, about 7 t diesel/gas oil | §7.5 |
| Tender full / average working mass | 80 t / 62.2 t | §7.5 |
| Normal working / first safety lift | 21 / 21.3 bar gauge | §7.8 |
| Cylinders / piston and tail rods | two, 450 × 800 mm / 90 mm | §7.9–7.11 |
| Maximum cutoff | 75% | §11 |
| Nominal starting tractive effort | 146 kN at the wheel rim | §7.10 |
| At 113 km/h | 2,380 kW indicated; 1,890 kW drawbar | §7.7 |
| Peak indicated power | 2,580 kW at 167 km/h | §7.7 |
| Design cutoff at 113 km/h | 25.5% | §7.12 |
| Cylinder inlet temperature | 450°C | §7.13 |
| Cylinder / total steam production | 16,200 / 17,000 kg/h | §7.14 |
| Feedwater temperature | 105°C allowing average scale deposits (pack uses 120°C, see below) | §15.1 |
| Overall boiler and superheater efficiency | 82% | §17.3.7 |
| Indicated thermal efficiency at 113 km/h | 14.3% | §25 |
| Continuous operating / design speed | 180 / 200 km/h | §7.2 |

Diesel lower heating value is taken as **43 MJ/kg**, the IPCC default tabulated
in [Annex VI fuel properties](https://www.legislation.gov.uk/cy/eur/2018/2066/annexes/2018-12-19).
Fuel density is the game's native **0.85 kg/L**. This is an explicit representative
fuel assumption, not an assay of a particular fuel batch. Do not substitute gross
heating value into these efficiency calculations.

## Mass, adhesion and braking

Native TrainMassController adds resource mass to the car-type mass. The engine
therefore uses approximately **74,305.84 kg dry configuration mass**, plus:

- 5,000 kg boiler water at the nominal reference state;
- 900 kg sand (increased from the 600 kg calibration baseline) and 100 L lubricating oil (90 kg);
- 4.161 kg maximum virtual burner buffer.

The unchanged dry configuration plus the increased sand totals 80,300 kg at
this reference state. The previous 80,000 kg figures remain the calibration
baseline. With the same reference water/oil supplies and no burner fuel, the
engine is about 4 kg lighter; actual spawn water and subsequent supplies change mass. Boiler water and service supplies subsequently
change its actual mass. Electrical equipment is included in dry mass; native
ElectricCharge itself has zero mass. The 5 t boiler-water inventory is an
engineering estimate, not a recovered Wardale dimension.

Tender: 27,000 kg tare + 46,000 L water + 7,000/0.85 L diesel = **80,000 kg full**.
At two-thirds supplies it is 62,333 kg; Wardale's rounded 62.2 t reference is
used for the published power comparison. There is no double counting of supplies.

DV distributes weight uniformly across axle count for adhesion. Three powered
axles out of five would give only 48 t effective adhesive mass from an 80 t car.
The intended physical coefficient is 146,000/(60,000×9.81) = 0.2480. The CCL
coefficient is corrected to **0.31006**, giving 146 kN at the game's reference
adhesion multiplier. This preserves native rain, sanding and wheel-slip effects.
It does not give the rigid-body model separate 20 t and 10 t axle loads.

Native bogies carry half the total rigid-body mass. Rolling resistance 0.002
therefore produces **0.001×total weight** on straight, unstressed track. For
the 142.2 t reference pair this is 1.395 kN, or 43.79 kW at 113 km/h. Curve/stress
resistance, gradients and weather still come from the game.

Full brake force is set to **5.5% of current vehicle weight** using
`0.055×9.81 / ((15000/11500)×0.5) = 0.82731` as the per-bogie multiplier.
Tender braking consequently decreases with supplies. Native brake pressure,
handbrakes, heat and fade remain active.

**Installed speed stage:** Wardale_Brakes 0.1.1 scales the cached native force coefficient before Bogie.FixedUpdate, only for the engine/tender parent IDs PROTO5AT / PROTO5AT_tender. Below 55 km/h it uses 1.0; above 65 km/h, 13.6/5.5 = 2.472727; between them, a smoothstep blend centred on 60 km/h. At 60 km/h the factor is 1.736364 (nominal 9.55% of weight). Actual Rigidbody speed magnitude supplies the speed, including reverse; wheel spin does not trigger the stage. Both paints use the same force behavior. Coaches/wagons and vanilla locos remain unchanged.

CCL brake curves have a handle input but no speed input, so this needs the separate helper DLL. It changes no air-pressure regulation or heat equations. Native Bogie applies brake-system brakingFactor, adhesion/wheel slide and fade after the force coefficient is set. Released brakes still produce no added force. Native heating is driven by speed and brake application, not the modified force: extra high-stage heat is deliberately not modelled at James's request. Disabling restores original coefficients immediately and removes the helper's own Harmony patch. 27 checks pass against the installed game and UMM/Harmony assemblies; stopping distance at 100 km/h remains a driving test. The car pack without the helper remains low-stage only.
The 73.6%/181% shoe forces in §21.1 must never be entered as rail braking forces.

## Cylinders and the calibrated power envelope

Native piston area has no separate rod-area deduction. Its equivalent bore is
sqrt(0.450²−0.090²) = **0.440908 m**; the visible cylinder remains 450 mm. Stroke
is 0.8 m, two cylinders, cutoff 5–75%. Neutral remains native neutral.

DV and CCL **do support superheated steam**. The native steam engine reads inlet
temperature to change its expansion-before-condensation calculation and cylinder
wall heating. CCL's S282 setup provides its superheater by wiring firebox temperature
to that inlet; there is no separate superheater component required. This pack uses
the same native inlet-temperature path, with a 5AT-specific rise from boiler
temperature, bounded at the design **450°C**, rather than feeding flame temperature
directly into the cylinders.

Dryness and superheat are separate. `steamEngine.INTAKE_QUALITY` stays connected
to `boiler.OUTLET_STEAM_QUALITY`: dry vapour has quality 1, and boiler water
carry-over reduces it. The pack does not force quality to 1 or suppress cylinder
water. Dry steam is still water vapour and condenses against cold cylinder walls;
native cold-start condensate, priming, cylinder-cock drainage and water damage
remain active. A superheater is not modelled as an unlimited water separator.

The native solver nevertheless uses saturated-steam density in its chest/valve
mass calculations even when supplied with a superheated inlet temperature.
This is a limitation of that part of the solver, **not absence of native
superheating support**. It also approximates valve admission using a numerical chest volume.
It cannot reproduce Wardale's detailed valve-flow calculations from physical
dimensions alone. The **1,000 L numerical chest** and **12 kg/s valve-flow bound**
are solver calibration parameters, not claimed real steam-chest dimensions or
the engine's actual rated steam consumption.

The unmodified native solver, with these cylinder settings at 22 bar absolute
and 450°C, was swept across speed and cutoff. Results are retained in
build_out/physics-native-sweep.csv. The 120 L comparison is a rejected numerical
experiment, not another usable setup. The resulting CCL arithmetic graph:

1. Scales native mean starting torque by 146/152.00145. Native low-speed cylinder
   pulsation remains. A 170 kN numerical guard allows those pulses; the nominal
   target is 146 kN mean, not a flat 146 kN force at every crank angle. Native
   adhesion can clip pulses or cause slipping before the mean target is reached.
2. Allows up to 2,380 kW indicated through 113 km/h, rising linearly to 2,580 kW
   at 167 km/h, then bounded at 2,580 kW. These intermediate limits are an
   interpolation/upper bound, not additional published data points.
3. Corrects the solver's high-speed admission approximation between 113 and
   167 km/h so the latter target is attainable within the same 4.5 kg/s cylinder
   steam budget. Using 25.5% cutoff at 167 is a calibration choice; the source
   specifies that cutoff only at 113 km/h.
4. Applies a rail-output factor falling linearly from 1 at rest to **0.812516**
   at 113 km/h, held above that speed. This follows
   `(1890 kW + 43.79 kW native rolling loss)/2380 kW`. It combines the unspecified
   mechanical and running losses needed to match the published drawbar point.
   It is not a measured transmission-efficiency curve. High-speed drawbar values
   away from the anchor are estimates, not separately sourced 5AT predictions.
5. Corrects cylinder mass drawn from the boiler by **4.5/6.11968422 = 0.73533**,
   because the native saturated-density model otherwise overstates the rated
   mass demand. The actual boiler debit is corrected once; native chuff/exhaust
   visual flow retains its original solver scale.

Throttle, reverser, boiler pressure, cold/wet cylinders, mechanical damage,
lubrication and native wheel slip still govern the underlying engine. The graph
does not create force with a closed regulator or atmospheric boiler. Large
cutoff at high speed can waste steam against the power envelope and drain the
boiler; it is not free extra power.

**Limits:** the loss factor operates on powered torque. The pack does not add a
separate aerodynamic coasting drag model. The low-speed force benchmark measures
the torque offered to adhesion, not a guaranteed rail force. No hard speed lock
is imposed; 180 km/h is the design's continuous operating figure and 200 km/h
its design/proof figure, not a promise about track safety in DV.

## Oil burner and boiler energy

Rated fuel input is 2.380 MW / 0.143 = **16.643 MW**, corresponding to roughly
**0.45536 L/s**, **1,639 L/h** or **1,393 kg/h** of the assumed diesel.
Native Firebox uses a fixed 32 MJ/kg coal equivalent. The CCL stoker/primer
conversion is therefore `32/(43×0.85) = 0.87551 L per equivalent kg`.
This replaces the inherited arbitrary fuel multiplier. Actual tender contents
and resource difficulty still constrain and scale consumption.

The native firebox has an 8-second equivalent buffer, capacity 4.161 kg. This
models burner response within CCL's coal-based component; it is not an oil pool
of that size. A cold start has no inherited 25× accelerated combustion boost.
The oil atomiser remains an abstract cold-start-capable control rather than a
separately simulated compressed-air atomisation system.

Checkpoint 26 corrects a missed stationary combustion-air restriction. The native
coal draught supplies only 0.6 kg/s air without steam blower, or 1.425 kg/s with
the full blower at sufficient pressure. The earlier hot balance benches supplied
12 kg/s air explicitly; they did not validate a stationary cold start. Executing
the actual exhaust/firebox/burner/boiler graph reproduces approximately 812 C at
full stationary firing and about 16.5 minutes to working pressure.

The corrected native arithmetic provides a burner combustion-air allowance of
(RatedFuelThermalWatts/32 MJ) x 13.899433 = 7.22916 kg/s at full admission and damper.
It follows the existing smoothed oilBurner.STOKING_NORMALIZED signal, multiplied
by the native damper factor (0.1..1). The firebox receives the greater of that
allowance and native exhaust air. No extra heat, fuel, accelerated combustion,
changed pressure-vessel mass or removed blower debit is used. These are stateless
CCL definitions, with no runtime patch. Separate fan/pneumatic machinery and its
energy cost remain unmodelled, as with the inherited abstract atomiser; this is
an explicit burner-air approximation, not a recovered equipment specification.
The F4 firebox/Coal widget reads the virtual buffer; keeping it half-full is not
the correct control target for building pressure.

Both water columns also lose the Blender 60% preview scale. Empty-to-full native
boiler level now spans the whole 440 mm glass, with its bottom fixed. The native
indicator reader is driven from boiler.WATER_LEVEL_NORMALIZED, also used by F4.
This corrects scale; complete in-game visibility/interaction still needs a test.

The maintained-water cold-start comparison is in
build_out/cp26_firing_water_corrected_final and cp26_reversed_corrections_verified.
Corrected full fire reaches working pressure in 263 s, versus 1051.3 s with the
old draught edge restored. It continues for 20 minutes at working pressure with
water supplied by a simulated test operator, and shuts down through the tender
master. That operator is not an automatic feed feature in the pack. The original
0.1.15 baseline is separately preserved in cp26_firing_water_baseline. These
timings test the native game model, not physical locomotive warming practice.

At full fire, 82% absorption gives 13.647 MW to boiler plus superheater. Only
**0.817665 of that absorbed heat** enters the native saturated boiler. The
remaining approximately 2.49 MW represents superheating and omitted heat paths;
it is not also available to boil extra water. The fraction is derived with the
installed native steam tables:

`[(17000/3600) × (h_steam(22 bar) − h_water(105°C)) × 1000 + shell loss]
 / (16.643 MW × 0.82)`

Here h_steam=2799.370 kJ/kg and h_water=436.950 kJ/kg. Shell loss is about 3.26 kW
for the assumed geometry/insulation. The resulting boiler heat is about 11.16 MW.
This is a rated-point equivalence; the native firebox's part-load efficiency law
is retained. Exhaust heat recovery is represented by the feedwater input,
not by a separate condensate-return circuit or detailed feedwater-heater model.
From 0.1.29 the feedwater is 120°C rather than Wardale's 105°C, with the heat
fraction above unchanged: about 2.9% more steam per unit of boiler heat. This is a
deliberate gameplay credit for turbine/compressor exhaust returned to the feed
circuit. No condensate water is added to the tender.

Boiler assumptions: 1.7 m effective diameter, 5.5 m effective length, **7,500 L
net pressure-vessel volume** after tube displacement; 5,000 kg initial water.
These are lumped simulation dimensions, not external casing measurements. The
capacity multiplier is derived from the target net volume. A thermal resistance
of 2 m²K/W approximates 100 mm insulation at 0.05 W/(m·K); Wardale allows up to
150 mm where clearance permits. Sensitivity to these assumptions chiefly affects
warm-up time, pressure storage and water-level response.
The native unpressurised spawn starts near boiling temperature, not at ambient;
boiler steel heat capacity and warming stresses are not separately modelled.
Consequently its warm-up time is not a prediction of a real cold 5AT start.

Native pressure is absolute: normal 22 bar, first lift 22.3, reseat 22.0, slop
0.1. The 6 kg/s safety capacity exceeds rated 4.722 kg/s generation. Reseat/slop
and valve capacity are explicit engineering assumptions. Feed capacity is 1.5×
rated evaporation (7.083 kg/s); blowdown is 10 kg/s. Water multiplier is 1, so
each nominal kg drawn from the tender supplies one kg to the boiler. The game's
difficulty/resource modifier remains active. Existing water protection and damage
are retained. Cab steam gauges already read gauge pressure on a 350 psi scale.

## Steam auxiliaries and electrical engineering assumptions

See HYBRID_ELECTRICS.md for the authoritative auxiliary ratings, derivations,
native integration ledger and operating limitations. The compressor is now
steam-driven, independent of MAIN and batteries; its former 10 kW electrical
demand is removed. Nominal maxima are 20 bar-L/s and 0.12 kg/s at 22 bar absolute,
with the native pressure/backpressure taper and 7.3/8 bar gauge governor.
The turbine remains 5 kW and 0.1 kg/s, on/off admission, charging upstream of MAIN.
The banks are gameplay-sized at 1 MJ + 3 MJ, nominal 72 V (0.1.28; formerly 10 + 30 MJ).
The measured continuous electrical demand is 400.625 W with headlamps, cab lamp,
wipers and control allowance, leaving about 4.6 kW net charging headroom.

The new actual-component thermal test retains every propulsion and firing
constant. At 4.5 kg/s imposed cylinder demand, generator on and compressor
cycling, a 15-minute hot run finishes at 22.123 bar absolute. Steam used:
90 kg turbine + 13.469 kg compressor, in addition to 4,050 kg cylinder demand.
Fuel 409.777 L, feed 4,250 kg; native safety venting also removes water.
A forced 4.8 kg/s cylinder demand drops pressure to 16.825 bar absolute.
The original 30-minute 17,000 kg/h benchmark is rerun separately; do not replace
it with the auxiliary cases or call either a full train driving test.

No exhaust-water recovery is implemented; the only heat credit is the 120°C feedwater. The tested direct
native float refill can create water and is excluded. Hotwell/oil separator
routing is documented as the intended remaining feature, not functioning
equipment. Feedwater is 120 C (0.1.29 auxiliary-exhaust credit). The inherited oil
atomiser/feed representation has no separate calibrated auxiliary steam debit;
blower/whistle remain additional native consumers. Do not allocate the full
800 kg/h design gap to only the compressor and generator.

## Reproduction and remaining validation

- Build with unity_src/BuildTextures.ps1 -OutputName test15_auxiliaries after regenerating
  the canonical Blender model. Geometry changes require regenerated UVs/LODs/FBXs.
- Run unity_src/CheckPhysics.ps1 with the project editor closed to repeat both
  native charging and physics suites against the generated prefabs.
- Proto5ATBuild.CheckPhysics loads the installed simulation implementations and
  CCL stoker inside Unity. It copies selected prefab parameters/ports into an
  isolated native graph. It does **not** run CCL's whole game importer: global
  importer mapping requires unrelated game UI assemblies unavailable in this bench.
- Power cases cover forward/reverse, closed/partial regulator, low/atmospheric
  pressure, 10/20 ms steps and speed/cutoff sweeps. A 30-minute hot-boiler case
  checks actual native heat, feedwater and CCL burner consumption.
- Superheat cases exercise the actual native engine: initial cylinder water,
  fresh condensation with a 450°C dry supply and cold walls, warming/drainage,
  wet carry-over into already hot cylinders, subsequent drainage, the saturated
  inlet endpoint, and increased expansion before condensation when superheated.
  Native wall temperature follows intermittent admission and cooling; it is not
  expected to equal the inlet steam temperature at every operating point.
- CheckNativePower separately verifies the existing 5 kW bounded charging flow.
- Run unity_src/CheckAuxiliaries.ps1 for the 50 native steam/electrical integration
  checks and rejection evidence for direct condensate return.
- Game tests must still check spawning, cold/quick startup, control direction,
  pressure holding under load, adhesion/weather, stopping distance, grades/curves,
  sounds, resource sharing, frame time and save/load. Prefer newly spawned vehicles
  for the first physics test; old saved supplies and component state are not reset
  automatically by replacing a bundle.

Do not restore S282 pressure, cylinder geometry, four powered axles, fourfold
water consumption, 45,000 L tender water or a flat 76 t engine base mass. The
current evidence, assumptions and limits above supersede those inherited values.

The 0.1.11 correction adds a tender master-oil gate upstream of the existing
burner command. It does not change the calibrated power envelope, native steam
temperature, condensation, priming or resource conversion. The cab feed remains
continuously adjustable; closing the tender master removes the burner command
with the existing burner smoothing/residual combustion still in effect.

## Train-brake valve — checkpoint 23

The locomotive now uses the native self-lapping valve, with a linear handle
curve and matching F4 presentation. Release selects 5 bar gauge brake-pipe
pressure; full service selects 3.5 bar gauge. Intermediate positions select
intermediate pressures, automatically held by the valve when air is available.
The physical handle has 11 positions. No manual lap position or emergency dump
detent is represented by this native self-lapping control. The tender follows
brake-pipe demand and has no separate train-brake valve. The derived 5.5%-of-weight
braking force remains in the CCL pack; the installed companion now supplies the speed-sensitive force stage described above.
Verification is recorded in build_out/native-selflap-checks.txt; it does not
measure a complete coupled train's propagation or stopping distance.

## Patch 0.2.4

0.2.4 restores the sealed animated fire window, centrally below the firing controls. Every physical control remains in its 0.2.3 position, including the arm-height oil-feed, atomiser and ignition controls. The obsolete lower opening/hatch stays removed. The flame responds to fire-on state, temperature, combustion and oxygen, with shader animation.

FUEL CUT now uses a native IndicatorModelChanger with a static emissive lit lens. Its native port reader reads 1 minus tender master and gates on MAIN directly. The existing MAIN-powered 0.5 W battery load is retained. With MAIN on, closing/disconnecting the tender fuel supply should illuminate the lamp; opening the supply or switching MAIN off extinguishes it. James confirmed that closing the tender switch stopped metered flow, so the supply signal reached the engine. The original dark-lamp symptom was not reproduced in isolated native/render tests; no specific root cause is claimed. Next-game acceptance is required.

Evidence: 1,359 build checks, 32 exported catalogue checks, 71 native livery checks, 50 fire/fuel native checks and 87 existing cab/fuel regression checks pass. The fire/fuel bench uses synchronized authoring prefabs through the installed CCL AutoMapper and native broadcast/fuse/indicator classes; player-bundle serialized wiring is audited independently with UnityPy. Loading simulation proxies from the player bundle in the old authoring Editor yielded empty fields in the extended fixture; those failing experiments remain archived and are not game-failure evidence. Both paints were rendered in low light, including flame animation and full-backhead placement. Existing texture data, meshes, animations, physical-control transforms and native simulation parameters are preserved; only the sealed window meshes/read-only signal nodes and warning presentation are added. Brake/truck helper packages, separate skin packages and saves are untouched.

## Patch 0.2.5

0.2.5 corrects the packaging mistake that created duplicate paint-specific vehicles. Each parent type now registers one canonical CCL variant: Wardale 5AT (PROTO5AT) and Wardale 5AT Tender (PROTO5AT_tender). The native spawn radio therefore receives two entries, and CCL generates two catalogue pages. Paint selection stays with the existing repaint radio command; separate skin packages and that command are unchanged. No runtime radio DLL or new mod dependency is added.

The unused duplicate variant registrations PROTO5AT_DVRT and PROTO5AT_tender_DVRT are removed. A read-only scan of the existing JSON saves found saved 5AT vehicles only under the retained canonical IDs; their registry lists included the duplicate IDs, but no saved vehicle used them. Older/imported saves containing actual duplicate-ID vehicles would require the backed-up 0.2.4 pack or a separate migration. Saves were not modified. Both blue and black 4K atlas resources are retained.

Validation: build 1,359/0; exported catalogue 32/0; retained exterior/livery resources 45/0; old-defect reproduction and actual CCL variant mapping 15/0. The installed G-29 and Dreyfuss bundles also register one variant per vehicle. The discarded, uninstalled radio-helper experiment is archived under reference/cp47_before_livery_grouping and build_out/release025_menu_catalogue; it must not be installed. Next-game spawn radio, catalogue and existing repaint-command acceptance remains pending.

## Patch 0.2.6

0.2.6 was installed with the game closed on 12 October 2026; ten current files and nine rollback files are verified. The pack now requires Custom Car Loader (DVCustomCarLoader) and Custom Licenses (DVCustomLicenses). No runtime DLL is added.

The Wardale 5AT operating licence costs 75,000, with no additional prerequisites, copay increase or bonus-time penalty. Loco Ownership catalogue pricing gives 160,000 for the engine plus 40,000 for the tender: 200,000 for the complete coupled set. Both catalogue price rows are enabled; both pages also state the complete-set and licence costs. Native damage component prices supply these values, so repairs now have a monetary cost rather than the previous zero prices. Health, resistance, boiler fragility, brake force and heat are unchanged.

Career availability uses standard CCL locomotive spawn groups at City South (LocoSpawnerCS) and City West (LocoSpawnerCW1). Each engine group includes PROTO5AT_tender; the tender has no independent spawn group. Native spawn-pool selection governs availability; a 5AT is not guaranteed at every visit and no custom spawn probability is added. Passenger platforms and storage tracks are excluded: installed Passenger Jobs 5.3.0 reserves those for coach/job generation, and the checked CCL/PJ configuration does not expose a safe idle-locomotive placement feature. Passenger configs, jobs and car types are unchanged.

Installed Loco Ownership is 1.6.1, not the maintainer's current 1.7.0. Its actual native unit-price calculation passed at 160,000/40,000. Fetched 1.7.0 source uses the same four-price sum; its new radio-spawn purchase feature was not exercised or installed. The current global setting uses catalogue prices, which ignore the 2x licence multiplier. If catalogue pricing is disabled, the current legacy licence mode would instead price this set at 75,000 x 2 = 150,000. Global settings were not changed. Normal ownership requirements still apply: Manual Service licence, operating licence, cleared fees and a valid coupled trainset.

The rejected licence preview is omitted. No icon.png is shipped and no replacement artwork is generated; Custom Licenses' optional-icon loader returns null when absent. Validation: build 1,359/0; exported catalogue 32/0; retained exterior/livery resources 45/0; exported career data 16/0; actual Custom Licenses parser/conversion and installed Loco Ownership pricing 9/0. These do not establish live career spawn, licence-screen, purchase-transaction or booklet acceptance. After installation and a fresh launch, test those plus the two radio entries and retained repaint command.

## Deployment 12 October 2026

Deployment confirmed 12 October 2026: Wardale 5AT 0.2.6 installed at Mods/PROTO 5AT with the game closed. All ten installed hashes and all nine 0.2.5 rollback hashes verified. Receipt: build_out/release026_career_integration_final/installation_receipt.json. Separate helper/skin/dependency packages and global settings are unchanged. Licence, both-city spawning and ownership transactions still require a fresh game launch.

## Patch 0.2.7

0.2.7 was installed with the game closed on 12 October 2026; ten installed files and ten 0.2.6 rollback files are verified. This is a focused geometry correction. Measured 0.2.6 defects: frame seating edge 20 mm below the cab-floor underside, backhead bottom 50 mm above the floor, lower plate half-width 580 mm versus the wheelwell lining at 625 mm, and viewport rear flange 91 mm clear of the backhead.

The rear frame seating edge now extends to Y=1.365, 5 mm into the unchanged floor underside. The backhead bottom now reaches Y=1.395, 5 mm into the floor, and the lower plate half-width is 635 mm, overlapping the lining. These derived-mesh changes apply to all three LODs. Only the two ignition-plaque triangles are removed; its unused atlas cell stays intact. The sealed fire window stays central at Y=1.94 and moves back to Z=-2.733: its flange overlaps the plate by 6 mm and its flame surface remains 3 mm clear. Physical ignition/oil-feed/atomiser controls retain their arm-height positions. All UVs, texture artwork, animation, simulation, licence/prices and city spawn configuration are retained.

Evidence: unchanged 0.2.6 defect reproduction 29/0; corrected joint measurements/LOD renders and existing collision, access and UV checks in renders/cp49_cab_joints_acceptance/checks.txt. Build 1,359/0, catalogue 32/0, exterior resources 45/0 and exported career data 16/0. The first baseline fixture incorrectly measured the outer boiler instead of the plate and assumed the artwork had three LODs; its failed diagnostics are archived, and the corrected baseline measures the actual plate and single always-visible artwork mesh. See tools/audit_release027.py for exported geometry/UV and protected-data comparisons. No new runtime DLL, textures or settings changes. The independent skin session owns its package. Next-game inspection of these joints remains required.

## Deployment 0.2.7 — 12 October 2026

Deployment confirmed 12 October 2026: Wardale 5AT 0.2.7 installed at Mods/PROTO 5AT with the game closed. All ten installed hashes and all ten 0.2.6 rollback hashes verified. Receipt: build_out/release027_cab_joints/installation_receipt.json. Cab-frame/backhead joints and the window mount are corrected, ignition plaque removed, physical control positions and UVs retained. No binary changes during this documentation reconciliation. Other mods, repaint packages, settings and saves are preserved. Next-game inspection of the reported joints remains pending.

## Patch 0.2.8

0.2.8 installed on 12 October 2026. The rear gangway door now carries an enabled, non-trigger BoxCollider using CCL InteriorNonStandardLayerProxy (Train_Walkable). The former grab collider was on Interactable, which did not block walking. The new collider follows the existing 0..100 degree hinge and remains separate from the grab collider. This is the same supported native arrangement checked in installed BR86 and Class DCB; no runtime DLL is added. James reports the 0.2.7 geometry looks great; retain its sealed cab/backhead joints, seated animated viewport and removed ignition plaque. All existing meshes/UVs, textures, control positions, animation, simulations, career prices/spawns, vehicle IDs and separate skins remain unchanged. Evidence: renders/cp50_rear_door_baseline reproduces the closed-door collision defect; renders/cp50_rear_door_final checks walking-capsule blocking from both sides, partial opening, clearance fully open and blocking after reclosing. These are editor physics queries using the installed importer layer rules; live-game walkthrough, grabbing and reopening still require next-drive confirmation. Release and protected-data audit: build_out/release028_rear_door/release-validation.json; installer tools/InstallRearDoor028.ps1.

## Patch 0.2.9

0.2.9 installed on 12 October 2026. Three unwanted raised blue beads per tender side are removed at all LODs. The physically flat side panels now use planar normals with tangent vectors kept perpendicular, eliminating the false panel divisions from uneven smooth shading. Vertex positions/counts and every UV channel remain unchanged; unused bead vertices/atlas cells are retained. Gold lining, radiused corners, roof, access pockets and functional fittings remain. SOL provided the initial constant-colour/no-shadow diagnostic; checkpoint 51 preserves it and verifies strip removal separately from the normal correction. See renders/cp51_tender_sides_baseline and cp51_tender_sides_final for both sides at all three LODs, with actual paint and constant-colour shaded surfaces.

The main CCL pack now supports exactly two native paint themes: DVRT New (DVRT_New) = clean blue, DVRT = very dirty black. 0.2.8 registered only DVRT with self-substitutions to blue; black artwork was present but not selectable as a native theme. 0.2.9 fixes the existing CCL PaintSubstitutions and sets the initial theme to DVRT_New; no new DLL, separate required skin pack or vehicle variant is needed. The radio/catalogue still list only Wardale 5AT and Wardale 5AT Tender. Both themes retain the existing cab artwork. A saved vehicle already tagged DVRT will now display the correct black paint after loading; use the ordinary repaint command to select DVRT New for blue. Saves are not edited.

Existing textures, cab/model corrections including the moving rear-door collider, control positions, animations, simulation, brake force/heat, licence prices and career spawning remain. The independent SOL/detailed-livery packages belong to their own sessions and are untouched. Validation: build_out/release029_tender_sides_paints/release-validation.json; source/export audit tools/audit_release029.py. Actual installed-game PaintTheme lookup and TrainCarPaint material replacement are exercised in the editor, without loading Skin Manager. Live paint-menu/repaint, latest tender appearance and rear-door operation require next-drive confirmation.

## Patch 0.2.10

0.2.10 installed on 12 October 2026. The whistle lever now has a fixed backhead flange, bearing supports and spindle at its existing pivot. Both main rods have a gradual lateral offset at the small end, clearing the crosshead/slippers by at least 11 mm across all nine reverser clips, 48 wheel phases and all three LODs. Their big ends retain the original wheel-pin plane. The gunmetal gudgeon pins extend through the small-end eyes. Expansion-link foot pins ended at the same 1.240 m plane as the eccentric-rod eyes; their outer caps/bevels now stand 16 mm proud. Mesh positions change only laterally on those parts. All animated transforms, linkage centres, clips, UV channels, material slots, colliders and simulation data are retained.

The yellow domed nose retains its exact shape and texture layout. Analytic normals for its existing 300 x 725 mm ellipse replace uneven averaged normals around the tiny pole, reducing the radial pucker. This is distinct from the earlier straight shed-shadow line that James confirmed disappeared with different light. Before/after renders: renders/cp53_bearings_baseline_final and cp53_bearings_final_v3. The first two geometry candidates caught unextended reduced-LOD gudgeon caps, including one decimated cap just outside the initial radius selector. Their failed checks are retained at cp53_bearings_final and cp53_bearings_final_v2; the second bundle is preserved under reference/cp53_geometry_notes/rc2. They are not the release result. James confirmed the previously suspected disconnected running gear was a false alarm; no connection/animation repair was made.

Paint: DVRT = very dirty black; DVRT New (DVRT_New) = clean blue. The original material is now dirty DVRT, with a pristine blue substitute using the same canonical material name. Skin Manager 4.4.1 indexes original-material names, treats them as DVRT defaults and uses DVRT_New as its pristine alternative. The previous black substitute's _DVRT name was absent from that lookup, leaving black texture instances stale when panels repainted to blue. This was reproduced with the installed Skin Manager CarMaterialData and TextureUtility against exported 0.2.9 (35 checks). Repeated material and actual-renderer repaint checks cover both vehicles' moving panels and their LODs. Existing albedo, metallic/smoothness and normal-map bytes are unchanged. The precise reason a particular live external-interactable panel missed its initial native material pass was not established; correcting the standard fallback contract resolves the reproduced stale-material path. No runtime helper, repaint-command change or additional dependency is added.

The previous 0.2.9 editor checks applied native substitutions directly and did not test Skin Manager's fallback; their success did not prove the live transition worked. Preserve this regression check in later releases. Keep one canonical vehicle variant per engine/tender, native paints and the existing four-K artwork. Do not revive the rejected radio/catalogue DLL approach.

Release: build_out/release0210_model_panel_paint_final/Wardale 5AT; bundle SHA256 4f36f91f0928e0dc1e17197e2eefa2760f3a6482be5f7bef45d60d776d4b7491. Installer: tools/InstallModelPaint0210.ps1, guarded to the verified ten-file 0.2.9 install, with backup/rollback. Build.ps1 builds only. Archive, audit and receipts are in the release directory. Rear-door collision, cab controls, fire window, brakes/heat, water glass, ancillary simulation, career licence/prices/spawning and separate skin packages are retained. The game was closed before deployment if an installation receipt is present. Latest in-game appearance, repaint transitions and door operation remain next-drive acceptance; do not describe editor checks as a driving test.

## Checkpoint 54 — undercarriage and native brake presentation (0.2.11)

0.2.11 is installed at `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT` from `build_out/release0211_undercarriage_final/Wardale 5AT`. James authorized deployment of 0.2.11; the guarded installer recorded the game closed at `2026-10-12T22:24:11.5249244Z` UTC and verified all ten installed files. The active receipt is `build_out/release0211_undercarriage_final/installation_receipt.json`. The complete previous 0.2.10 pack is retained at `build_out/install_backups/wardale0211-from-0.2.10-20261012-222409-606` with all ten rollback hashes verified. Separate packages, settings and saves are unchanged by this installation. Latest in-game acceptance remains pending; installation verification is not a driving test.

The undercarriage now has simple welded-plate frame reinforcement: heavy transverse stretchers and flanges, a central sliding boiler bearer, cab bearers, a rear dragbox, horn stays, stepped leaf-spring packs and short equalising links. Bogie-mounted additions follow the existing native bogie_car transforms. These are visual components; no mass, suspension, rigidbody or player-collision changes are made.

New structural steel shares a dark, even, dirty, rust-flecked opaque matte material. Its restrained variation uses object-space procedural shading: new meshes have no UV channels or bitmap artwork. Existing livery atlases and their UV layouts are retained. The friction blocks alone use the supported DV/CCL brake material and stock heating/cooling colours; the carriers, pins, hangers and pull rods stay dark.

The engine and tender use native CCL moving tread shoes with clasp braking. Coupled-wheel shoes have two friction blocks; the trailing axle of the leading bogie has only its forward shoe, as specified by Wardale's clearance exception. Two simple pull rods and linked carriers fill out the rigging. Native IndicatorBrakeCylinderReader and IndicatorSlider take up 8 mm of clearance between 1.0 and 1.5 bar absolute cylinder pressure; higher pressure keeps the shoe at the contact position. This is visible slack take-up, not a new brake-force curve. ExtraBrakeRenderers feeds the stock brake-overheat controller, using the installed game's heat gradient and clearing emission on cooling. Native brake force, heat generation, fade and the separate Wardale_Brakes companion are unchanged.

Shoe motion follows the air brake cylinders, including train/independent application and cylinder release/dump. Pure handbrake-only application does not move these shoes: no supported native handbrake indicator reader was established, and no helper DLL was invented for it. Handbrake force and native combined braking/heat behavior still operate. Hot shoe colour is an indication of the existing simulated brake temperature, not an independent measurement or a promise of safe stopping distance.

Design basis: David Wardale's York paper, especially sections 19–21, and the BR Standard Class 5 scale/axle layout. The 5AT specifies welded plate frames and clasp brakes rather than the older BR5's single-sided coupled brakes and unbraked bogie. Exact new stretcher, spring, dragbox and brake-rigging dimensions are conservative visual interpretations fitted to this model. No complete dimensioned manufacturing drawing set was available; this is not an exact engineering reconstruction. References and confirmed/inferred distinctions: `reference/cp54_undercarriage/class5_references/DESIGN_NOTES.md`, `reference/cp54_undercarriage/native_brakes`, and `reference/Dave_Wardale_York_paper.pdf`.

Reduced wheel meshes altered the tread profile enough to intrude into the tight brake-shoe clearance. Each wheelset now reuses its existing full-detail mesh and original material slots at both lower visual levels, retaining the exact tread shape, UVs, wheel centres and native wheel/rail physics. Other body/frame detail reductions and distance culling remain. Obsolete decimated wheel assets may be unreferenced and therefore absent from the exported bundle; preservation does not mean every old mesh asset must still ship. This supported LOD choice costs more distant wheel triangles. Runtime frame-rate impact has not been measured.

The 0.2.10 whistle bracket, main-rod/crosshead clearance, pin-face separation, nose normal correction and standard Skin Manager moving-panel fallback are retained. Original animation pivots/clips, texture bytes, retained livery UV layouts, cab controls/collision, simulation and career settings are preserved. Existing brake/structure visual triangle/material assignments change where the old simple shoes are replaced; lower wheel-LOD renderer references now reuse the unchanged full-detail wheel meshes and their original material slots as described above. There are still exactly two canonical vehicles, PROTO5AT and PROTO5AT_tender, named Wardale 5AT and Wardale 5AT Tender. DVRT is dirty black; DVRT New (DVRT_New) is clean blue. The 75,000 licence, 160,000/40,000 unit prices, 200,000 complete set and City South/West standard locomotive spawn pools remain. No new DLL, dependency, texture, UV unwrap, physics tuning, repaint command, save edit or passenger-track placement is added. Separate skin, brake, bogie-visual and diagnostic packages remain with their own sessions.

Final bundle SHA256: `b9008920a20d3db3135a092f736f3fbe7b33c17425d0bf6336406009fe44b17d`. Final validation: build 1,797/0; catalogue 32/0; native liveries 54/0; career 16/0; native brake presentation 569/0; geometry 229/0; Skin Manager panel repaint 163/0; export/source preservation 1,629/0; exported tyre-facet clearance 581/0. Exact release record: `build_out/release0211_undercarriage_final/release-validation.json`; nativeBrakes: `renders/cp54_native_final/native_brake_presentation_checks.txt`; geometry: `renders/cp54_geometry_final/undercarriage_checks.txt`; panelPaint: `renders/cp54_paint_final/checks.txt`; preservationAudit: `reference/cp54_undercarriage/preservation_final/report.json`; tyreFit: `reference/cp54_undercarriage/tyre_fit_final/report.json`. The read-only tyre-fit audit checks static geometry against the actual exported tyre facets through the 8 mm shoe stroke, on both sides and all axles, including a conservative full-face bound across wheel-spin orientations. It establishes geometric clearance, not live wheel/rail contact, braking performance or a game drive. Live acceptance: Final export, native installed-code air-pressure/heat fixtures, sampled rod and conservative bogie sweeps, all LODs, and actual Skin Manager repaint fallback pass offline. In-game appearance, sustained heating/cooling, live bogie-copy presentation, spawn/save/load and frame time await the next drive. Pure handbrake-only shoe motion is not provided by the native cylinder reader. Editor/native fixtures and rendered clearance checks do not establish in-game spawning, sustained braking/cooling, save/load, bogie-copy presentation or frame time. Intermediate candidate failures remain diagnostic history; only the final record is cited here.

Source: `unity_src/Editor/Proto5ATUndercarriage.cs`, `Proto5ATUndercarriageBrakes.cs`, and `unity_src/Shaders/5ATMatteUnderframe.shader`. Structure uses reduced-detail LODs; brake assemblies use native LOD culling. `unity_src/Build.ps1` remains build-only. Revalidate the exact bundle after authoring changes; do not use old candidate results as final evidence.
