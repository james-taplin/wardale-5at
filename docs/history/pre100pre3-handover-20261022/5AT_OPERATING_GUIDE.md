Checkpoint 62 — 14 October 2026. Wardale 5AT 0.9.5 installed.
Combined physical prime/ignite fills or tops up the existing 3.643 L burner buffer using tender fuel. MAIN and stored charge are required. With the tender master shut/disconnected, a powered press draws electrical energy but adds no fuel and does not ignite, even with fuel already in the buffer. Generator operation does not bypass this interlock or remove the primer load.
Verified package: build_out/release095_physical_primer. Native CCL configuration only; all model, UV, texture, animation, existing continuous-firing and auxiliary calibrations are retained.
0.9.4 built-in skin data retained byte-for-byte; moving-panel paint/cold-light corrections remain.
Career: 75,000 licence; 160,000 engine + 40,000 tender = 200,000 complete set.
Dependencies: DVCustomCarLoader + DVCustomLicenses; separate liveries and Wardale_Brakes remain unchanged.
Current evidence: HANDOFF.md. Pending live checks: docs/RELEASE_ACCEPTANCE_095.md.


## Retained native features introduced in 0.9.2

- The ordinary sand can uses native `Null` paint substitutions for the supplied SOL 2K exterior primer maps. No new vehicle/livery registration; original cab atlas and printed instruments remain. Backhead/tender interior pixels embedded in exterior maps are preserved exactly.
- Native exploded appearance uses the supplied cooled soot/oxide/char maps, zero-specular Standard materials, scorched independent instrument artwork and dull trim. Exterior LODs and mixed material slots are deliberately covered. No new runtime DLL or damage/physics changes.
- Exploded interior/external prefab copies preserve control geometry, remove glass/fluid faces, freeze damaged gauge needles and prevent fire/lamp emission from restarting. Normal counterparts return through native repair/reload.
- Native persistent window damage blows out fixed cab glass and gauge covers, removes dedicated pane collision, plays the stock glass-break sound and emits fitted short-lived fragments. Moving window/door panes are removed in exploded external copies.
- All 43 physical controls and openable parts have native CCL sound aliases: switches/detents, MAIN clunk, button clicks, wheel squeaks, lever movement/stops and door/window/hatch movement. The disabled lubricator operating squeak remains disabled. No audio files are bundled.
- Tender burnt appearance is bound, but an engine boiler explosion does not automatically change the tender's native exploded flag. No second physical blast has been added to force a paint transition.
- Live sand-can use with optional skins, crash/explosion, interior streaming, damaged save/reload, repair and sound listening remain acceptance checks before 1.0.

# Wardale 5AT operating guide

Installed model is 0.9.4, verified on 14 October 2026. James reports satisfactory running, startup, controls and sound on 0.9.2. The corrections and native damage/repair features still need in-game acceptance. Separate Wardale Brakes 0.1.1 remains installed. This guide describes the implemented locomotive, including its undercarriage and brake visuals. Route limits and DV difficulty settings still apply; operating recommendations require refinement through driving tests.

## Career licence and ownership

With the current pack installed, restart the game and purchase the Wardale 5AT operating licence for 75,000. The complete coupled locomotive/tender costs 200,000 in Loco Ownership catalogue mode: 160,000 engine and 40,000 tender. Both catalogue pages show their unit price and list the complete-set/licence costs. Have Manual Service and the operating licence, clear locomotive fees, and use the normal ownership purchase flow on the complete coupled set. City South/West normal locomotive spawn pools may provide a matching pair; no guarantee on each visit. Passenger platforms/storage are not used. Service and repair bills are separate from purchase.

Installed Loco Ownership 1.6.1 supports the normal purchase flow. The maintainer's 1.7.0 adds radio-spawn purchases; it has not been installed or exercised here. Keep catalogue pricing enabled for the stated 200,000 price. Legacy licence pricing with the current 2x multiplier would charge 150,000 instead.

## Know the controls

| Control | Use |
|---|---|
| Regulator | Admit steam for traction |
| Reverser | Direction and cutoff; longer cutoff for starting |
| Cylinder cocks | Clear cylinder water, especially after standing/cold starts |
| Tender master | Permit continuous oil supply to the engine |
| Oil feed | Adjust firing rate |
| Atomiser | Enable burner admission; use fully open for an uncomplicated first test |
| Shovel action | Supply a small priming-oil charge, not continuous coal firing |
| Backhead prime/ignite button / F4 Light Fire | Fill/top up the burner buffer and ignite in one request; MAIN, charge and tender supply required |
| Damper | Adjust combustion air |
| Blower | Steam draught aid; consumes steam |
| Feed pump | Add boiler water; delivery follows the handle and works without pressure |
| Blowdown | Discharge boiler water; normally closed |
| AIR | Steam compressor on/off |
| DYNO or generator | Steam generator on/off |
| LUBE | Lubricator on/off; oil cups still need servicing |
| Sander | Sand on/off; latched until switched off |
| Train brake | Self-lapping train braking |
| Independent brake | Locomotive braking |
| Handbrakes | Secure engine and tender when parked |
| MAIN and branch fuses | Enable electrical circuits |

F4 inherited labels: Dynamic Brake is oil feed; Gear A is atomiser; Shovel is priming; Bell is buzzer. Coal-labelled fuel information inherits native widgets; the firebox's small internal buffer is not a coal pile to maintain. Use the physical labelled cab controls when a HUD label is ambiguous. Numeric speed is km/h and shares the dash speed signal; wheel slip may affect that signal. Regulator shows 0–100% opening. Cutoff shows −100–100% reverser travel, with negative for reverse; it is not a literal steam-admission percentage. Actual native admission is approximately 5–75%, so 60% wheel travel corresponds to about 47% admission. The two seats are currently removed to clear access under the sliding windows.

## Read the instruments

The large boiler dial is in psi gauge: normal working pressure is about 305 psi and the safety valve starts around 309 psi. Steam-chest pressure shows admission to the cylinders. The temperature instrument reads boiler temperature, not superheated cylinder-inlet temperature.

The duplex air dial shows pipe and reservoir pressure; the cylinder dial shows brake-cylinder pressure. Fuel quantity and water/resource readouts help plan servicing. The fuel-flow dial is nominal burner metering. The switched voltmeter shows the powered electrical bus.

Both water glasses now show the working range, rather than 0–100% boiler capacity:

| Visible glass | Native indicated boiler level |
|---|---|
| Empty bottom | 62% |
| Quarter full | 70.5% |
| Half full | 79% |
| Three-quarter full | 87.5% |
| Full top | 96% |
| Crown-sheet threshold below glass | 60% |

Aim initially around half glass and adjust feed to keep a stable visible level with margin at both ends. This is an operating recommendation, not a validated optimum. Do not run routinely at the bottom or completely full. Grades affect indication and crown exposure; anticipate them. Overfilling can introduce wet steam/cylinder water.

The sealed fire window beneath the arm-height firing controls shows a live, animated indication of combustion. It has no opening hatch. FUEL CUT is a shutoff/disconnection warning with MAIN on. New 0.9.3 tenders start with the master shut, so MAIN alone lights the warning until you open that valve. Existing saved master positions are retained; close the valve explicitly to test a previously saved pair. A dark lamp does not prove the tank contains fuel. AIR ON, DYNO ON and LUBE ON prove the selected switch state while powered, not actual ancillary output.

## Cold preparation

1. Couple the correct engine and tender, connect the required couplings/hoses, and verify fuel/water supply. Select matching skins if desired.
2. Secure the locomotive with brakes. Close the regulator, centre the reverser, and close blowdown. Keep cylinder cocks open for the first movement.
3. Inspect water glasses, fuel and tender water. Service the six oil cups and confirm lubrication supply. Do not light a boiler with insufficient water.
4. Turn MAIN on and confirm charge/voltage. Open the tender oil master. Set atomiser fully open for the first test, admit a modest oil feed and open the damper.
5. Press the existing backhead prime/ignite button once (or use F4 Light Fire). It fills/top ups the existing buffer, up to 3.643 L, from actual tender fuel and ignites. No separate Shovel action is needed. The tender master must be open. With MAIN on but master closed/disconnected, the press only draws electrical energy; it cannot add fuel or ignite, even with residual fuel. MAIN off or a flat battery disables it. The dynamo may replenish charge but does not bypass the load or interlock. If it fails, inspect supply and settings before repeating. F4 Shovel remains the inherited separate 0.6 L manual charge, not this combined electrical operation.
6. Confirm the fire is established and pressure is rising. Increase firing as needed while watching water. A cold blower cannot provide useful steam draught; burner-linked air supports cold firing.
7. Operate feed pump as required. Observe actual water response; a requested feed is not proof of delivered water. Use the recalibrated glass as your reference.
8. Enable AIR, LUBE and generator as appropriate. The steam auxiliaries need adequate pressure. Charge the reservoir and check its gauge.
9. Turn on MAIN and required LIGHTS/AUX/BUZZER fuses. Check lamps, voltage, wipers and cab light. MAIN also needs manual attention after radio startup.
10. Test brakes before moving. Do not depart merely because the green AIR lamp is on.

The isolated full-fire bench reaches working pressure in roughly 263 seconds with water maintained. This is not a guaranteed in-game startup time, and full firing is not necessary for every departure.

## Starting and accelerating

Select the intended direction and a long cutoff, release parking brakes, and release the train/independent brakes when ready. Open the regulator progressively. Keep cylinder cocks open long enough to clear water, then close them once movement and cylinder condition allow.

Watch wheel slip. Reduce regulator if slipping; apply sand briefly if needed and switch it off afterward. As speed increases, shorten cutoff progressively and balance regulator against load and boiler pressure. Avoid using long cutoff at speed simply to chase power: steam consumption and pressure loss increase.

Match firing to demand. If pressure falls, first consider regulator/cutoff demand, firing air, atomiser, feedwater cooling and auxiliary consumption. Do not answer every pressure drop by repeatedly priming. Keep water visible and stable throughout acceleration.

## Cruising and grades

Use the shortest useful cutoff for the required load and speed. Adjust oil feed and damper to maintain pressure without prolonged safety-valve lifting. Watch fuel-flow and quantity, but confirm consumption through resource change rather than treating nominal flow as a transfer meter.

Anticipate gradients with water margin. A grade can move the indicated level and expose the crown even if the boiler's average contents have not changed much. Do not use blowdown to regulate normal steam pressure. Reduce firing/demand as appropriate.

Do not hand this engine to the Fireman Assistant. Its water curves have safe glass bounds, but the installed fork is not oil-aware: with its FireMode on (as currently installed) it repeatedly uses Shovel, the priming spray, and moves the damper/blower. Fire and feed by hand. No global assistant settings have been changed by this release.

## Native finishes

Spawn Wardale 5AT and Wardale 5AT Tender; those are the only two 5AT vehicle entries. Use the existing repaint radio command to select the exterior finish. Separate skin packages and that command are unchanged. The original vehicle IDs and engine/tender trainset remain. The black finish is no longer a separately spawnable vehicle.

## Braking and reversing

<!-- cp54-current:start -->
In 0.2.11 the shoes visibly approach the wheel tread when air-brake cylinder pressure rises, then withdraw on release. Their stock heat colour follows native temperature and fades on cooling. This changes presentation, not brake force or heat production.

Shoe motion follows the air brake cylinders, including train/independent application and cylinder release/dump. Pure handbrake-only application does not move these shoes: no supported native handbrake indicator reader was established, and no helper DLL was invented for it. Handbrake force and native combined braking/heat behavior still operate. Hot shoe colour is an indication of the existing simulated brake temperature, not an independent measurement or a promise of safe stopping distance.
<!-- cp54-current:end -->

Reduce regulator and apply the self-lapping train brake early enough for the load and route. Intermediate positions select and hold a brake-pipe pressure; there is no separate lap step. Release restores the nominal 5 bar gauge pipe pressure. Watch reservoir and brake gauges through repeated applications.

Use independent brake carefully for the locomotive; retain normal DV practices for coupled trains. Use cylinder release/cutout only when you understand their effect on the connected brake system. The CCL-only pack uses its low-stage braking at every speed. Wardale_Brakes 0.1.1 is now installed. At or below 55 km/h braking uses the base coefficient; at or above 65 km/h it uses about 2.47 times that coefficient, blending smoothly between. Both paints and reverse travel have the same stage; coaches keep normal braking. As you slow through the blend, expect the extra force to diminish. Native heat behavior remains unchanged. It was absent from the earlier reviewed run; validate the new stopping response before relying on it. Player-prev lacks the pressure and speed trace needed to judge the 100 km/h braking response. Test reservoir charge, pipe and cylinder response before an extended run.

Before reversing, stop, close the regulator and secure the train. Change direction with the reverser, use appropriate cutoff and cylinder cocks, check your lights, then move gently.

## Lights and enclosed cab

The seven light positions are rear full/dipped/markers, off, then front markers/dipped/full. The opposite end shows red. Move the switch forward for forward lighting. If the manual selection appears overridden at a coupled end, inspect DV's automatic headlight options.

Wipers offer off, intermittent, slow and fast, with MAIN/AUX power. Cab lighting needs MAIN, LIGHTS and the cab-light switch. The 0.9.3 distance gate cannot power the switched lamp; the former cold-cab yellow ceiling glow was a binding fault, not an emergency light. The buzzer is a latching control with half-second pulses and needs MAIN/BUZZER power.

For enclosed-cab sound, close both side doors, rear door, both sliding windows and roof hatch, remain inside, and ensure windows are intact. Open a window/door to compare outside sound. Seats and supports are currently removed; stand beneath the sliding windows for leaning out. The amount of audible attenuation needs in-game confirmation.

## Servicing and parking

Refill the tender's oil fuel and water through the appropriate service facilities/targets. Replenish sand and lubrication, including manual cups. Inspect body, running gear, brakes and electrical condition after hard use or derailment.

For a secured shutdown: stop, close regulator, centre reverser, apply suitable train/independent brakes and parking handbrakes, turn sand off, close oil feed/tender master, and allow residual burner heat to decay while monitoring water/pressure. Switch off electrical loads you do not need. The batteries are small (engine alone about 40 minutes, coupled about 2.3 h at full electrical load): keep the GENERATOR on whenever you have steam, and watch the voltmeter. Manage remaining fire/steam safely; this pack has no one-action fully validated cold shutdown sequence.

## Trouble and emergencies

| Symptom | Check or response |
|---|---|
| Glass falling toward empty | Reduce firing demand, check feedwater supply/delivery immediately |
| Water already below glass with a hot boiler | Treat as danger; stop firing. Do not blindly refill an overheated/damaged boiler and assume it is safe |
| Full glass, cylinder water or poor steam quality | Reduce feed, reduce demand, clear cylinders cautiously |
| Pressure falls while working | Shorten cutoff/reduce demand; check fire, air, atomiser and feed cooling |
| No fire | Tender fuel/master, atomiser, oil feed, priming and separate ignition |
| FUEL CUT never lights | MAIN/power first; then close tender master to test the warning |
| Green ancillary lamp on but no output | Check steam pressure, actual reservoir/voltage/resource behavior |
| No lights or wipers | MAIN, branch fuse, voltage, selector and automatic-headlight override |
| Wheel slip | Reduce regulator; use sand briefly |
| Hot crash or derailment | Expect the boiler to blow. Below about 82% body health a boiler at working pressure fails at once; stopping the fire afterwards does not save it. Prevention is the only defence |

The glass correction only aligns low-water warning with crown exposure. The boiler is fragile by design: a derailment or hard impact in steam should be treated as fatal to it, water or not, and failures depend on DV difficulty. Complete a fresh-engine acceptance drive before relying on automatic water operation or unfamiliar limits.

## Patch 0.2.3

0.2.3 corrects the native radio/selection names to Wardale 5AT and Wardale 5AT Tender; black variants add (DVRT). AIR ON, DYNO ON and LUBE ON use an independent depth-tested, back-face-culled text material. The exported labels remain readable from the crew side, vanish from behind and are blocked by opaque surfaces. All meshes, UVs, normals, tangents, texture data, animations and native simulation definitions match sealed 0.2.2. Follow-up, 11 October 2026: James reports that the yellow nose line disappeared in different light. Together with smooth isolated renders at all LODs, this supports a lighting/shadow explanation. No nose mesh or texture correction is needed on the current evidence; the exact shadow source was not established.

Source: unity_src/Editor/Proto5ATAncillaryIndicators.cs, Proto5ATBaseLiveries.cs and unity_src/Shaders/DepthTestedLabel.shader. Evidence: renders/cp45_visual_patch and the latest release-validation.json. Both helper installations and source skin packages are preserved; new runtime driving acceptance is pending.

## Patch 0.2.4

0.2.4 restores the sealed animated fire window, centrally below the firing controls. Every physical control remains in its 0.2.3 position, including the arm-height oil-feed, atomiser and ignition controls. The obsolete lower opening/hatch stays removed. The flame responds to fire-on state, temperature, combustion and oxygen, with shader animation.

FUEL CUT now uses a native IndicatorModelChanger with a static emissive lit lens. Its native port reader reads 1 minus tender master and gates on MAIN directly. The existing MAIN-powered 0.5 W battery load is retained. With MAIN on, closing/disconnecting the tender fuel supply should illuminate the lamp; opening the supply or switching MAIN off extinguishes it. James confirmed that closing the tender switch stopped metered flow, so the supply signal reached the engine. In 0.9.3, a new tender starts with its master shut; native cold-state and exported-data checks confirm the expected MAIN-only warning. Saved valve positions remain. The last game logs did not record valve state; fresh-pair in-game acceptance is still required.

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
