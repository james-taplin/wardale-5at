Checkpoint 62 — 14 October 2026. Wardale 5AT 0.9.5 installed.
Combined physical prime/ignite fills or tops up the existing 3.643 L burner buffer using tender fuel. MAIN and stored charge are required. With the tender master shut/disconnected, a powered press draws electrical energy but adds no fuel and does not ignite, even with fuel already in the buffer. Generator operation does not bypass this interlock or remove the primer load.
Verified package: build_out/release095_physical_primer. Native CCL configuration only; all model, UV, texture, animation, existing continuous-firing and auxiliary calibrations are retained.
0.9.4 built-in skin data retained byte-for-byte; moving-panel paint/cold-light corrections remain.
Career: 75,000 licence; 160,000 engine + 40,000 tender = 200,000 complete set.
Dependencies: DVCustomCarLoader + DVCustomLicenses; separate liveries and Wardale_Brakes remain unchanged.
Current evidence: HANDOFF.md. Pending live checks: docs/RELEASE_ACCEPTANCE_095.md.

# 5AT steam auxiliaries and electrical system

Historical checkpoint 37 evidence (model 0.1.26, 9 October 2026): Output:
build_out/test27_particle_loadfix. Installation receipt and actual successful CCL
load log are in that folder. Auxiliary calibration remains based on checkpoint 24.
CCL 3.1.9 for auxiliaries; Custom Licenses additionally supplies the career licence. Latest cab/control/material changes and evidence: HANDOFF.md.
No electrical/audio runtime DLL is included. The separate installed brake companion changes braking force only.
Native integration is tested; full game acceptance is pending.

The directional selector retains its saved seven-position table. Its optic
setups now map Off/Red/Markers/Dipped/Full to native Standard settings 0/2/2/2/3.
Native setting 01 hides the glare-wrapped red optic; 04 was entirely dark.
Red/marker groups have no beam or road lights. Full explicitly has high-beam
data; the CCL helper otherwise recognises only names containing High.
The warning buzzer uses a latching native click/keyboard toggle, exact 0/1,
with a 0.5 s audible / 0.5 s silent loop. While switched on its configured 80 W
load remains continuous; the sound pulse does not change the electrical ledger.
Existing fuse gating and electrical load calibration are unchanged.

Native StartupHelper enables all fuses only in its diesel branch. Steam startup
enables the turbine/compressor and boiler/lubrication requests but leaves MAIN
unchanged. CCL has no direct startup-fuse configuration. MAIN remains manually
operated, including after radio startup; no startup code hook is added.
Read-only Fireman Assistant compatibility evidence and its oil/water limitations
are retained in reference/cp30_lights_startup/FINDINGS.txt.

The backhead FUEL CUT warning is MAIN-powered, independent of branch fuses.
It reads 1 minus the tender master signal; the existing broadcast's disconnected
value is zero, so disconnection also lights the warning. Native fuse gating
switches both the indication and a 0.5 W load off with MAIN. Normal continuous
load remains 400.625 W with the tender master open; a lit warning adds 0.5 W.
The mechanical FUEL FLOW gauge uses no electrical load. Its 0..30 L/min scale
reads the native smoothed burner metering rate, with a zero reading when the
fuel resource is empty. It is not an independent instantaneous flow measurement.

## Current status lights, audio and turbine VFX

Lower-right AIR ON, DYNO ON and LUBE ON lights independently read the respective
control requests through native MAIN fuse gates. They indicate selected state;
compressor governor idle, low steam, empty lubrication or full batteries do not
turn them into production/fault indicators. Their small demand is not separately
itemized in the existing electrical ledger. All eight combinations and MAIN-off
were checked with native classes; emissive on/off renders were reviewed.
FUEL CUT and status lenses use the explicit 5AT/Warning Lens shader to preserve
emission through CCL import. Full spawned-cab lamp acceptance is still pending.
Lubricator and priming-crank sound aliases are omitted. Mechanical lubrication,
low-oil and damaged valve-gear warnings remain simulated. Native cab audio
snapshots respond to all openings/broken windows; perceived quietness is pending.
Turbine exhaust plume is absent. Removing it also removes/synchronizes particle
reader references, as required to avoid a CCL load exception. Steam demand remains;
exhaust-water return, oil separation and heat recovery are not simulated credits.

## Historical basis and implementation boundaries

Wardale specifies a reciprocating steam air compressor with its exhaust returned
through an oil separator to the tender in §7.2 of the
[Version E specification](https://www.5at.co.uk/5AT%20Specification%20Ver%20E.pdf).
The locally retained York paper, reference/Wardale_York_text.txt §24.5, specifies
steam-turbine electrical generation sufficient for the locomotive and battery
charging where necessary. [FDC 9 notes](https://5at.co.uk/index.php/engineering/fundamental-design/notes-on-fdc-9.html)
describe the tender hotwell feeding the pump, with auxiliary exhaust/condensate
returned there. The surface heater is downstream of the pump.

The 72 V arrangement, battery capacities, 5 kW turbine rating, compressor ratings,
governor calibration and branch circuit layout below are implementation
assumptions. They are not recovered Wardale equipment specifications.

The new brief's older version numbers and independent-light instructions are
superseded by James's subsequent decisions: start from 0.1.13, retain the raised
cabinet/hooks, self-lapping brakes and seven-position combined lights. GENERATOR
is explicitly on/off turbine admission. Geometry and other controls are retained.

## Steam air compressor — implemented

The native SteamCompressor remains connected to compressorControl.EXT_IN (AIR),
boiler.PRESSURE, and steamConsumptionCalculator.COMPRESSOR. Native
CompressorSimController supplies the brake-system activation signal and normalized
reservoir pressure. No electrical fuse, battery voltage or electrical power port
is connected to the compressor. Its sound is native SteamerAirPump, not BE2.

- Reservoir 1,000 L; governor starts below 8.3 bar absolute (7.3 gauge) and stops
  at 9 bar absolute (8 gauge), using the installed native BrakeSystem.
- Maximum nominal delivery 20 bar-L/s = 1,200 L/min free air near 1 bar.
- Maximum nominal steam consumption 0.12 kg/s = 432 kg/h.
- Native pressure response rises from zero at 1 bar absolute to maximum at
  22 bar absolute. Low steam pressure therefore reduces output.
- The native reservoir backpressure factor is retained: full output at or below
  7 bar absolute, tapering to 20% at 9 bar absolute. In the governing band the
  actual output is 9.6 down to 4 bar-L/s and steam use 0.0576 down to 0.024 kg/s.
  These figures, rather than 20 bar-L/s everywhere, describe actual delivery.
- Smoothing is zero. Native numerical smoothing has a negligible residual for
  one transition tick; there is no useful air production after AIR closes or
  steam is exhausted. Steam demand follows the same production fraction.
- The built-in damage/failure path remains. Normal native reservoir leakage,
  pneumatic demand and self-lapping valve behavior are retained.

Sizing is a conservative engineering estimate, not a compressor manufacturer
curve. Compressing 0.020 m3/s free air from 1 to 9 bar requires 4.39 kW ideally
isothermally, or about 6.1 kW ideally adiabatically (air gamma 1.4). Allowing
roughly 70% air-end efficiency gives about 8.7 kW shaft demand. At 0.12 kg/s,
that is about 73 kJ useful shaft work per kg of steam, roughly 3.1% of the
approximately 2.36 MJ/kg steam-to-105-C-feedwater enthalpy difference. This
deliberately modest total conversion efficiency supplies a defensible starting
steam cost; actual machinery dimensions/indicator diagrams remain unavailable.
Native steam flow scales with air output, at 0.006 kg per delivered bar-L.
The native backpressure taper makes high-pressure refill slower than the former
constant-delivery electric model. The measured governor-band refill is 110.5 s
from 7.29 to 8 bar gauge at full boiler pressure, without braking demand.

## Generator, storage and protection — implemented

GENERATOR is now a quarter-turn native on/off control (0 or 1), like LUBE.
AIR and sander are also on/off. The turbine is enabled by the generator switch.
Above 2 bar absolute (1 gauge), the native dynamo supplies its operating signal
and consumes 0.1 kg/s (360 kg/h). It does not depend on speed or MAIN.
Zero smoothing prevents useful generation continuing after admission/steam loss.

The operating signal drives a CCL SteamMechanicalStokerDefinition used as a
bounded time-scaled transfer operator, maximum 0.005 MJ/s (5 kW), into the
locomotive ElectricCharge container. Its own steam demand is zero because the
native dynamo already debits steam. Its constant pressure input enables only the
transfer calculation; it cannot start the actual turbine. Destination capacity
limits accepted energy. At full charge the turbine still uses steam while
enabled, but surplus electrical capacity is not added to storage. There is no
demand-following turbine governor or separate generator overvoltage/fault model.

Storage is gameplay-sized at 1 MJ locomotive + 3 MJ tender (0.1.28; formerly 10 + 30 MJ),
initially full, equivalent to 3.9 + 11.6 Ah at nominal 72 V. Coupled, the 4 MJ lasts
about 2.8 h at the 400.625 W continuous load or 2.3 h at the 480.625 W worst case with
the GENERATOR off; the engine bank alone lasts about 40 minutes. This is deliberate:
the driver must remember to run the generator. The native battery uses 36 lead-acid cells,
actual load and charge to calculate voltage. Its native trip occurs at exhausted
storage or an unsustainable voltage/load solution; it is not a custom early
low-state-of-charge cutout. MAIN requires deliberate reset after a trip.
The voltmeter reads the switched locomotive voltage, not combined state of charge.

The charging connection is upstream of MAIN. MAIN isolates switched consumer
demand and voltage; an open/tripped MAIN does not prevent steam charging or air
production. CCL ResourceSharerController balances the two banks, loco rear to
tender front, 0.02..0.10 MJ/s limits. External BE2 service charging remains.
The native sharing algorithm was executed in tests with manually connected
controllers; real coupling events, cable services and saving the whole train
still require in-game checks.

## Branch circuits and physical controls

| Circuit | Supply and load |
|---|---|
| LIGHTS | MAIN AND LIGHTS; front/rear lamps and 30 W cab light |
| AUX | MAIN AND AUX; wipers up to 90 W and 15 W instrument/control allowance |
| BUZZER | MAIN AND BUZZER; native electric bell behavior, 80 W at full sound |
| AIR | Mechanical steam admission; independent of all electrical circuits |
| GENERATOR | On/off steam turbine admission; charging independent of MAIN |

The former COMP label is now AUX in the same cabinet position. The source mesh
identifier ctl_fuse_compressor is retained solely to preserve existing geometry;
its actual fuse is fiveATFuse.AUX. A fifth, unconnected RESERVED fuse slot
preserves the length of older native indexed saves. It controls nothing.

The saved seven-position selector is rear full/dipped/markers, OFF, front
markers/dipped/full. The opposite end shows fixed red. Native decoded values are
0 off, .25 red, .5 markers, .75 dipped, 1 full. The only selector is
fiveATLightSelector; do not restore separate front/rear controls. Rear demand
requires tender presence. F4 retains tender water and Bell routed to the buzzer.
Cab light uses the existing roof fitting, live lens and native light controller.
Wiper drivers and their power ledger both require AUX. MAIN, branch switches,
cab light and AIR remain click toggles; no cabinet repositioning is involved.

## Electrical load and charge ledger

These are retained engineering load allowances evaluated by the saved native
graph. Lamp demand is 250 W times decoded level squared, per end.

| Connected-tender state | Sustained demand | Nominal charging margin |
|---|---:|---:|
| Day markers / opposite red, no cab light/wipers | 93.125 W | 4,906.875 W |
| Forward full / rear red, controls only | 280.625 W | 4,719.375 W |
| Above plus cab lamp | 310.625 W | 4,689.375 W |
| Above plus fast wipers | 400.625 W | 4,599.375 W |
| Above plus buzzer enabled (pulsed audio, continuous electrical load) | 480.625 W | 4,519.375 W |
| MAIN open | 0 W | up to 5,000 W |

(0.1.27 measurements at 10 + 30 MJ; the 0.1.28 bench repeats them scaled to the
smaller banks.) A 600 s test measured 4,599.76 W net charging with all continuous loads, and
400.54 W discharge with the turbine disabled. Small differences are native
float accumulation. Both banks rose from partial charge to effectively full
during a 150-minute native integration with all continuous loads and one second
of buzzer each minute. Capacity clamps remained effective. A synthetic 6 kW
bench load drew the 1 kW deficit from storage; it is not an installed consumer.
At the normal game resource multiplier of 1, margin greatly exceeds the
brief's proposed 1 kW target. Native difficulty modifiers alter consumer debit.
The generator rating was not increased.

## Steam and water ledger

| Design operating case | Steam demand |
|---|---:|
| Cylinders at reference design point | 16,200 kg/h |
| Enabled turbine | 360 kg/h |
| Air pump running in governor band | 86.4..207.36 kg/h |
| Air pump stopped | 0 |
| Both auxiliaries, instantaneous governor band | 446.4..567.36 kg/h |
| Repeated native braking test, pump average | 62.93 kg/h |
| Boiler design evaporation reference | 17,000 kg/h |

The 30-minute native compressor/brake test used 31.465 kg steam for 5,244.16
bar-L delivered and six governor starts, with no battery energy. Duty depends
on train size, leaks and brake use; this is a bench scenario, not a universal
service average. Initial empty-reservoir filling can reach 432 kg/h compressor
steam before backpressure reduces delivery.

The thermal integration used the existing hot-fire calibration unchanged,
4.5 kg/s cylinder demand, a repeating measured-duration compressor cycle,
and the actual compressor/dynamo/steam-sum/boiler components. Over 900 s it used
90 kg turbine steam and 13.469 kg compressor steam, ending at 22.123 bar absolute.
Fuel was 409.777 L, feedwater 4,250 kg, boiler mass about 5,003.65 kg, and total
boiler mass loss including native safety action about 4,246.35 kg. Metered
cylinder+auxiliary demand was 4,153.46 kg. Safety venting accounts for most of
the difference; native discrete integration/float rounding also contributes.
No condensate was credited. A 4.8 kg/s forced cylinder demand reduced pressure
to 16.825 bar absolute. Reducing feed to 85% reduced boiler inventory to
4,204 kg. These are imposed-load thermal tests, not a closed-loop train journey.

Do not treat the whole 800 kg/h design gap as unused margin: blower/whistle
demand is additional. The existing oil atomiser and feed arrangement has no
separately calibrated auxiliary steam debit; this inherited limitation remains.
The boiler/firebox/cylinder parameters are unchanged. Auxiliary exhaust is credited
only as heat: feedwater is 120 C from 0.1.29 (was 105 C). No water is returned.

## Exhaust recovery — NOT implemented in this candidate

Required future routing remains:
compressor exhaust -> oil separator -> tender hotwell;
turbine exhaust -> separate return -> tender hotwell;
hotwell -> existing feed pump -> heated boiler feed.
Neither auxiliary injects exhaust into the pressurized boiler. No oil-separator
consumable, fuel mixing, water-refill source or additional heat source is shipped.

Investigation confirmed native writable water refill ports and coupling
broadcasts exist. However, direct per-tick mass credit is not conservative with
the native float ResourceContainer at 45,000 kg. In 600 s, legitimate auxiliary
exhaust was 94.56 kg; illustrative .90 compressor/.95 turbine recovery would
return 88.104 kg. Native storage actually gained:

| Simulation step | Recorded water gain |
|---|---:|
| .02 s | 117.1875 kg (MORE than exhaust consumed) |
| .10 s | 93.75 kg |
| .50 s | 89.0625 kg |

These tests directly execute the native container; this rejected prototype is
editor-test code only. A safe CCL-only implementation needs accumulated batch
transfers with conservative debit, capacity handling, difficulty independence
and reset/save/disconnect guarantees. Such a batch graph has not been validated.
This is a demonstrated blocker for direct transfer, not proof every CCL-only
approach is impossible. Current actual recovery is ZERO and all auxiliary
exhaust water is lost. Thus no full hotwell/oil-separator feature is claimed.

## Preserved fittings and evidence

The raised cabinet, coat hooks, self-lapping brake, separate tender, doors,
six oil cups, running gear, LODs, UVs, fire window, superheat/condensation/priming,
master oil shutoff and adjustable cab feed remain. Only the instrument atlas
COMP->AUX label changed visually; geometry and its UV layout were not rebaked.
Locomotive: two exposed charge sockets; tender: two charging doors, separate
fuel doors and deck water lids. Actual service alignment and billing need playtests.

Reproduce with unity_src/Build.ps1 -OutputName test15_auxiliaries,
unity_src/CheckAuxiliaries.ps1, and unity_src/CheckPhysics.ps1 with Unity closed.
The auxiliary suite executes installed native implementations and saved prefab
parameters, but does not run the full CCL importer. Its results are
build_out/native-auxiliary-checks.txt and native-auxiliary-ledger.csv.
CheckSelfLappingBrake separately checks the retained valve. Build validation
and exported-bundle audit are under build_out/test15_auxiliaries.
Do not relabel old tests as new runs. Archive receipts identify exact candidates.

Game acceptance remains: fresh/old spawn, cold/warm start, physical/F4 AIR and
GENERATOR, air-pump sound, recharge after braking, low-battery/Main reset,
all branch isolation, both banks coupled/disconnected/reconnected, external
charging, seven lamp positions, save/load, resource trends and frame time.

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
