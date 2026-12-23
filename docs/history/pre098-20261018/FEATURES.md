Checkpoint 62 — 14 October 2026. Wardale 5AT 0.9.5 installed.
Combined physical prime/ignite fills or tops up the existing 3.643 L burner buffer using tender fuel. MAIN and stored charge are required. With the tender master shut/disconnected, a powered press draws electrical energy but adds no fuel and does not ignite, even with fuel already in the buffer. Generator operation does not bypass this interlock or remove the primer load.
Verified package: build_out/release095_physical_primer. Native CCL configuration only; all model, UV, texture, animation, existing continuous-firing and auxiliary calibrations are retained.
0.9.4 built-in skin data retained byte-for-byte; moving-panel paint/cold-light corrections remain.
Career: 75,000 licence; 160,000 engine + 40,000 tender = 200,000 complete set.
Dependencies: DVCustomCarLoader + DVCustomLicenses; separate liveries and Wardale_Brakes remain unchanged.
Current evidence: HANDOFF.md. Pending live checks: docs/RELEASE_ACCEPTANCE_095.md.

# Wardale 5AT — current features

Historical checkpoint 37 evidence: model **0.1.26**, skins **1.0.1**, 9 October 2026.
Actual CCL loading passed for both engine and tender. Full driving acceptance
remains pending. Current evidence and source authority: HANDOFF.md.


## Retained native features introduced in 0.9.2

- The ordinary sand can uses native `Null` paint substitutions for the supplied SOL 2K exterior primer maps. No new vehicle/livery registration; original cab atlas and printed instruments remain. Backhead/tender interior pixels embedded in exterior maps are preserved exactly.
- Native exploded appearance uses the supplied cooled soot/oxide/char maps, zero-specular Standard materials, scorched independent instrument artwork and dull trim. Exterior LODs and mixed material slots are deliberately covered. No new runtime DLL or damage/physics changes.
- Exploded interior/external prefab copies preserve control geometry, remove glass/fluid faces, freeze damaged gauge needles and prevent fire/lamp emission from restarting. Normal counterparts return through native repair/reload.
- Native persistent window damage blows out fixed cab glass and gauge covers, removes dedicated pane collision, plays the stock glass-break sound and emits fitted short-lived fragments. Moving window/door panes are removed in exploded external copies.
- All 43 physical controls and openable parts have native CCL sound aliases: switches/detents, MAIN clunk, button clicks, wheel squeaks, lever movement/stops and door/window/hatch movement. The disabled lubricator operating squeak remains disabled. No audio files are bundled.
- Tender burnt appearance is bound, but an engine boiler explosion does not automatically change the tender's native exploded flag. No second physical blast has been added to force a paint transition.
- Live sand-can use with optional skins, crash/explosion, interior streaming, damaged save/reload, repair and sound listening remain acceptance checks before 1.0.

## Latest cab/gameplay additions

- Numeric F4 km/h shares the dash gauge signal.
- Old lower firedoor/view hatch removed; sealed live fire window below unchanged arm-height firing/ignition controls.
- Forward throw selects forward lights. Generator/sander latch on/off.
- Both operator seats, brackets and footrests removed at every LOD to clear the controls.
- Reverser reach rod retains original poses without the Euler branch-crossing flip.
- F4 regulator opening 0–100%; reverser travel −100–100%, using native names.
- Cylinder-cock lever has a fixed dark mounting enclosure.
- Sand capacity and fresh fill increased 600 -> 900; consumption unchanged.
- MAIN-powered AIR ON, DYNO ON and LUBE ON lights show selected switch state; their labels now respect depth and hide their backs.
- Dedicated emissive FUEL CUT lens; closed/disconnected fuel warning is MAIN-gated.
- Lubricator/priming squeaks omitted; lubrication and fault sounds retained.
- Buzzer pulses 0.5 s on/off. Native enclosed-cab audio follows doors/windows/hatch.
- Turbine plume removed, including controller references that previously broke load.
- Native boiler explosion pressure margin falls with damage; difficulty applies.
- Original cab artwork retained at native 2K on UV layout2; the blue base and black DVRT atlas resources are retained; one canonical variant per vehicle uses the existing repaint route. Separate source skin packages are untouched; deployment is managed by their other session.

## Locomotive and tender

- Model-testing phase continues; exterior texturing resumed by explicit request.
  Both native finishes preserve UVs and use the existing current livery artwork. The separate skin pack is unchanged.
- Continuous rounded side/rear door rebates; clean roof-hatch rim and nose seams.
- Obsolete burner sight cover removed; central firing controls and aligned labels.
- Fixed low-lever bearings, connected handwheel spindles, player/item backhead
  collision and stationary running-gear guards.
- Tender lamp-power broadcast matches the engine's native GENERIC output type.

- Separate streamlined 4-6-0 locomotive and tender, with usable rear gangway.
- Additional 200 mm tender clearance, CCL-driven drawbar sleeves and a moving
  gangway plate with matching walkable/item colliders.
- Closed side-window reveal channels and supported exposed cab charging sockets.
- Blue and yellow finish based on the supplied design references, with interpreted
  details where original views or dimensions are unavailable.
- Polished nose, recessed front steps, high smokebox lamp, hollow twin funnel,
  tapered boiler/smokebox transition and visible running gear.
- Moving valve gear with nine reverser-blended wheel animations and native bogies.
- Six functional native oil cups following their rod bearings.
- Three visual detail levels, UV surface maps and labelled instruments.
- Native 2K locomotive, tender and original cab maps on UV layout2; optional 4K liveries and current UV2 paint kit remain separate.
- Clean working cab: dark grey short-pile carpet, satin graphite
  backhead, brass and steel fittings, resin panels and polymer grips; no wood.
- UV-aligned stitching, panel joints and restrained wear, plus masked fabric/
  carpet microdetail in world units. Optional 2K cab maps remain separate.
- Native CCL exterior/interior paint material sets, including LOD slots and dry
  interior-facing door, hatch, floor and wheel-cover surfaces. The optional Wardale/DVRT skins are registered separately from the base maps.

## Steam, oil and braking

- Native steam simulation calibrated to Wardale's 5AT design, with documented
  approximations and CCL limitations.
- 80 t nominal working engine; 27 t tender tare / 80 t full; three powered axles.
- Tender water capacity 46,000 L; fuel capacity approximately 8,235 L.
- 21 bar gauge working pressure, 450 × 800 mm cylinders with rod area accounted
  for in the simulation, 75% maximum cutoff and realistic resource scaling.
- Derived oil-burner heat/fuel balance; calibrated 1,890 kW drawbar point at
  113 km/h and 2,580 kW peak indicated point at 167 km/h in the native bench.
- Oil feed, atomiser, feed pump, blower, lubricator, damper, blowdown, cylinder
  cocks, regulator, screw reverser, self-lapping train brake and independent brake controls.
- Lubricator wheel is a native ON/OFF toggle with quarter-turn travel and 0/1
  click/keyboard values, replacing its former full-turn screw axis.
- Backhead red FUEL CUT indicator follows the closed/disconnected tender
  shutoff with MAIN on; 0.5 W warning demand is charged to the native battery.
- Backhead 0..30 L/min mechanical FUEL FLOW gauge indicates smoothed metered
  feed (27.32 L/min full). Empty/disconnected fuel reads zero; MAIN is not needed.
  This is nominal metering, not a separate instantaneous transfer measurement.
- Burner-admission/damper combustion air supports stationary oil firing without
  the inherited coal draught bottleneck. Rated heat/fuel and steam costs are retained.
- Both water columns span their full 440 mm visible glass; the boiler-level
  port is shared with F4. Full game display confirmation remains pending.
- Separate engine and tender handbrakes.
- The physical backhead button and F4 Light Fire fill/top up the existing burner
  buffer and ignite in one request, gated by MAIN, charge and tender oil master.
  F4 Shovel retains its inherited separate 0.6 L manual charge; it is not needed
  for the combined start.
- Working speed, pressure, duplex air, fuel, water, boiler-temperature and voltage
  indicators, with eight numbered dial faces and two water glasses.
- Native superheated-steam expansion and cylinder heating, with a 450°C inlet
  limit. Native steam quality, cold-wall condensation and priming remain active.

## Electrical equipment

- Finite native batteries on both vehicles, with coupled resource sharing.
- Steam-driven air compressor independent of MAIN/battery, and 5 kW steam-turbine charging.
- Opening electrical cabinet raised 550 mm, with MAIN breaker and lights/AUX/buzzer fuses.
- Coat hooks raised 650 mm; toolbox retained. Operator seats are currently removed.
- One seven-position light selector: rear full/dipped/markers, centre off,
  front markers/dipped/full. Opposite end automatically shows fixed-level red.
  Native visual setups now use supported controller settings; red optics are
  visible and Full has high-beam intensity/angle data.
- Modelled roof lamp with a live lens and warm cab illumination. CAB switches it;
  either MAIN or LIGHTS open extinguishes it. Latching ON/OFF warning buzzer
  with native toggle keyboard action; four-position wipers.
- Exactly two exposed loco charging sockets below the cab; exactly two tender
  charging doors, one per side. Separate fuel doors and water lids.

## Access and operation

- Seven native climbing routes: both cab entries, both front running-board
  climbs, both tender rear ladders and the internal tender tank-top ladder.
- Opening cab doors with fixed attached glass, sliding side windows, rear door, electrical cabinet and roof hatch. Rear-facing cab windows removed.
- A real roof opening and a restrained 25-degree hatch opening with visible hinges.
- Thirteen opening panels across the engine and tender.
- Labelled cab controls; ancillary status plaques and clear standing/leaning-out space beneath sliding windows.

## Current test limits

Native steam radio startup leaves MAIN unchanged; manual MAIN ON is required.
Automatic startup fuse switching needs a code hook outside the CCL-only pack.
The installed Fireman Assistant fork discovers the 5AT but does not control its
oil feed/atomiser/shutoff. Checkpoint 38 corrects the glass water thresholds.
Do not treat the assistant as oil-aware; evaluate water assistance separately. No companion or
mod-wide settings changes are included. See reference/cp30_lights_startup/FINDINGS.txt.

Editor checks and export comparisons pass. Extended gameplay, charging fittings,
coupled power sharing, weather effects, climbing, curves, save/load and actual
frame time still need a driving test. Some outer cab panels share the dry cab atlas. Battery capacities are gameplay-sized at
1 MJ locomotive plus 3 MJ tender (about 2.3 h worst-case load coupled, generator off). The temperature dial reads the native boiler
temperature; there is no separately simulated superheater-temperature output.

The CCL-only pack retains its documented low-speed brake stage. Installed Wardale_Brakes 0.1.1 adds the high-speed stage to both native finishes, without changing heat. It was absent from the earlier reviewed run.
A separate aerodynamic coasting model is not implemented.

Usage and test priorities: README.txt.
Authoritative technical handover: HANDOFF.md, HYBRID_ELECTRICS.md and POWER_AND_PHYSICS.md.

Exhaust-water recovery and oil-separator simulation remain unimplemented. The
native direct-return prototype failed mass-conservation testing and is not shipped.
See HYBRID_ELECTRICS.md for the measured auxiliary steam and electrical ledgers.

## Current control corrections

Physical multi-turn valve wheels; click-toggle electrical switches and brake
cutout; native brake release; working tender master oil shutoff with adjustable
cab feed; lighter spring-return controls; saved combined directional lighting;
fixed door glass and improved cab closure; removed tender obstruction and two
decorative valves; visible drain outlets; dry cab materials.

F4 shows numerical km/h, regulator opening and signed reverser travel percentages, sand, Whistle, tender water and Bell (the buzzer). The native steam-style
bell slider uses the former rear-headlight slot. Oil feed, atomiser, fuel and
priming retain the stock labels Dynamic Brake, Gear A, Coal and Shovel.
Damper still controls combustion airflow; coal dump remains hidden and unused.
James reports a successful 100 km/h drive with six passenger cars and realistic
derailment/explosion behavior on 0.2.0. The 0.2.1 cab corrections still need in-game inspection.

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
