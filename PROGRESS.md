## Current status — 23 October 2026 — 1.0-pre5 installed

HANDOFF.md checkpoint97 is current. The paired burner/runtime/air correction
and native water glasses are packaged and all 36 payload files installation
verified. Build 1928/0 and native 1045/0; exact preservation report in final
development export. Pre4 sounds, other controls, paints and traction retained.
Vanilla glass appearance and live gameplay/mix remain acceptance items; the
quiet fan/entry whoosh remains unidentified. No public 1.0 upload. Older entries
below are historical and do not supersede the current handover.

## Checkpoint 55 — 13 October 2026 (Claude). 0.9.0 (UV layout 2, 2K built-ins) + optional 4K skin pack — INSTALLED 13 Oct 09:40

James asked for sharper, richer 4K skins. Measured cause: layout 1 used ~25% of the engine sheet (boiler/body 105 px/m, running gear 42 px/m, tender 171, cab 343). James chose a UV repack + microdetail (single sheets kept).
- Layout 2: `unity_src/Editor/Proto5ATUvLayout2.cs` dumps every final atlas mesh (all prefabs + LODs, 262 meshes / 323 renderers) after BuildBaseLiveries and applies `textures/uv_layout2/uv2_map.bin` before Export (translate + uniform scale per island, no rotation, imported tangents kept). Hook: one line in `Build()`. `PROTO_UV2_REQUIRED=1` makes a missing map fatal.
- Packer `tools/uv2/pack.py` (shape-aware FFT + first-fit, LOD/mirror islands merged, undersides/inward faces ~0.5x density on engine/tender only). Densities: engine 189 px/m, tender 302, cab 490. Re-run reproduces the map within 0.0003 texel.
- Surface detail: Standard `_DetailAlbedoMap/_DetailNormalMap/_DetailMask` + `_DETAIL_MULX2` on engine/tender (tiles in `textures/uv_layout2/detail`, one tile = 0.25 m). Cab fabric microdetail limited to cloth (mask rebuilt).
- Art: `tools/uv2/bake_gbuffer.py` (Blender bake of position/normal/AO/cavity/edge/4 mm bevel normals on layout 2) -> `gbuf.py` (material classes from layout-1 measurements, anti-aliased boundaries) -> `author.py` (4 liveries + SharedCab; physically placed wear; identical backhead in all engine maps; dial art resampled from layout 1).
- Built: `build_out/release0212_uv2/Wardale 5AT` (bundle 8902405f…, 161 MB; was 48 MB — richer BC7 textures compress less). Validation 1,797/0, base liveries 54/0, warnings 0, applied UVs == map exactly. Built-in themes: DVRT New = Wardale Blue Service, DVRT = DVRT Black Workhorse.
- Pack: `build_out/5AT_Wardale_Liveries_1.0.0/5AT_Wardale_Liveries_1.0.0.zip` (one mod replacing 5AT_Detailed_Liveries_4K + 5AT_SOL_Liveries_4K; requires PROTO5AT-0.2.12). Paint Kit UV2: `PROTO_5AT_Paint_Kit_UV2.zip`. Previews: `renders/uv2_liveries/0*.jpg` (Blender Cycles renders of the delivered PNGs on the built 0.2.12 meshes — not Unity/in-game).
- Layout-1 skins (Detailed, SOL, 5AT_Exterior_Liveries zip, Paint Kit UV1) do NOT fit 0.2.12. Pre-change sources/textures: `reference/uv2_before_0212`. Rollback = reinstall 0.2.11 (`build_out/release0211_undercarriage_final`).
- **13 Oct revision (James): released as 0.9.0 with 2K built-ins.** James wants the built-ins small and the 4K liveries optional. `tools/uv2/remap_builtin.py` resamples the ORIGINAL layout-1 DVRT New (clean blue) and DVRT (dirty black) onto layout 2 via the G-buffer's per-texel layout-1 UV (islands only moved/scaled, so normals copy over), then downsamples to 2K (linear-light; normals renormalised). Built-in cab = new SharedCab at 2K (original cab also remapped, kept at `textures/uv_layout2/builtin/DVRTNew/5AT_cab_*`). `BuiltInSize = 2048` in Proto5ATUvLayout2.cs drives imports + base-livery checks. Build `build_out/release090_uv2` (bundle ce147ff3…, 40 MB vs 48 MB in 0.2.11), validation 1,797/0, base liveries 54/0. Optional pack now requires PROTO5AT-0.9.0. `release0212_uv2` is superseded (kept, not for install). Comparison board: `renders/uv2_liveries/05_builtins_2k.jpg`.
- **0.9.1 (13 Oct, built not installed):** James in-game feedback on 0.9.0: streaks patchy/abrupt and white limescale curtains unrealistic; cab too dirty with outdoor streaks; wanted the ORIGINAL cab kept on the built-ins. Fixes: author.py runoff rewritten (soft even wash, no cluster/cut masks, smooth slope fade), limescale only around tender water lids, engine injector lime removed, rust drips halved; SharedCab: no streaks/window tears, lower grime/dust/film. Built-in cab = original layout-1 cab remapped to layout 2 at 2K (stage_build.py); the new cab is only in the 4K pack. Combined with the ladder session's FixLadderTops + DoorStop (runs after ApplyUvLayout2, reuses layout-2 UVs). Build `build_out/release091_uv2` (34 MB bundle), validation 1,797/0, base liveries 54/0. Pack `build_out/5AT_Wardale_Liveries_1.0.1`. INSTALLED 2026-10-13 11:43 (game closed, James), byte-identical; 0.9.0 + pack 1.0.0 + Skin Manager PROTO5AT caches moved to `build_out/install_backups/wardale091-from-0.9.0-20261013-114311`; receipt `build_out/release091_uv2/installation_receipt.json`.
- INSTALLED 2026-10-13 09:40 with the game closed, at James's request: Mods/PROTO 5AT = 0.9.0 and Mods/5AT_Wardale_Liveries, both byte-identical to the build (receipt `build_out/release090_uv2/installation_receipt.json`). Moved out to `build_out/install_backups/wardale090-from-0.2.11-20261013-094058`: 0.2.11 folder + zip, Detailed and SOL packs (+zips), Exterior Liveries zip, SkinManagerMod/Cache/PROTO5AT(+_tender). Wardale_Brakes kept. Pending: in-game acceptance; clear Mods/SkinManagerMod/Cache once if a skin looks stale.

Checkpoint 54 — 12 October 2026. Wardale 5AT 0.2.11 installed; verified 0.2.10 rollback retained.
Current installed release: build_out/release0211_undercarriage_final; see installation_receipt.json, release-validation.json and release_manifest.json.
Verified previous-version rollback: build_out/install_backups/wardale0211-from-0.2.10-20261012-222409-606; current installation_receipt.json records all ten backup hashes.
Career: 75,000 licence; 160,000 engine + 40,000 tender = 200,000 complete set.
City South/West normal locomotive pools include the tender; passenger tracks are excluded.
Only Wardale 5AT / Wardale 5AT Tender entries; DVRT black and DVRT New blue remain.
New native brake visuals and no-UV matte underframe; no force/heat/physics tuning.
Dependencies: DVCustomCarLoader + DVCustomLicenses; separate helper/skin sessions untouched.
Reports: docs/5AT_LOCOMOTIVE_REPORT.md, docs/5AT_OPERATING_GUIDE.md, HANDOFF.md.

# Current progress

<!-- cp54-current:start -->
0.2.11 is installed at `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT` from `build_out/release0211_undercarriage_final/Wardale 5AT`. James authorized deployment of 0.2.11; the guarded installer recorded the game closed at `2026-10-12T22:24:11.5249244Z` UTC and verified all ten installed files. The active receipt is `build_out/release0211_undercarriage_final/installation_receipt.json`. The complete previous 0.2.10 pack is retained at `build_out/install_backups/wardale0211-from-0.2.10-20261012-222409-606` with all ten rollback hashes verified. Separate packages, settings and saves are unchanged by this installation. Latest in-game acceptance remains pending; installation verification is not a driving test.

The undercarriage now has simple welded-plate frame reinforcement: heavy transverse stretchers and flanges, a central sliding boiler bearer, cab bearers, a rear dragbox, horn stays, stepped leaf-spring packs and short equalising links. Bogie-mounted additions follow the existing native bogie_car transforms. These are visual components; no mass, suspension, rigidbody or player-collision changes are made.

The engine and tender use native CCL moving tread shoes with clasp braking. Coupled-wheel shoes have two friction blocks; the trailing axle of the leading bogie has only its forward shoe, as specified by Wardale's clearance exception. Two simple pull rods and linked carriers fill out the rigging. Native IndicatorBrakeCylinderReader and IndicatorSlider take up 8 mm of clearance between 1.0 and 1.5 bar absolute cylinder pressure; higher pressure keeps the shoe at the contact position. This is visible slack take-up, not a new brake-force curve. ExtraBrakeRenderers feeds the stock brake-overheat controller, using the installed game's heat gradient and clearing emission on cooling. Native brake force, heat generation, fade and the separate Wardale_Brakes companion are unchanged.

Final bundle SHA256: `b9008920a20d3db3135a092f736f3fbe7b33c17425d0bf6336406009fe44b17d`. Final validation: build 1,797/0; catalogue 32/0; native liveries 54/0; career 16/0; native brake presentation 569/0; geometry 229/0; Skin Manager panel repaint 163/0; export/source preservation 1,629/0; exported tyre-facet clearance 581/0. Exact release record: `build_out/release0211_undercarriage_final/release-validation.json`; nativeBrakes: `renders/cp54_native_final/native_brake_presentation_checks.txt`; geometry: `renders/cp54_geometry_final/undercarriage_checks.txt`; panelPaint: `renders/cp54_paint_final/checks.txt`; preservationAudit: `reference/cp54_undercarriage/preservation_final/report.json`; tyreFit: `reference/cp54_undercarriage/tyre_fit_final/report.json`. The read-only tyre-fit audit checks static geometry against the actual exported tyre facets through the 8 mm shoe stroke, on both sides and all axles, including a conservative full-face bound across wheel-spin orientations. It establishes geometric clearance, not live wheel/rail contact, braking performance or a game drive. Live acceptance: Final export, native installed-code air-pressure/heat fixtures, sampled rod and conservative bogie sweeps, all LODs, and actual Skin Manager repaint fallback pass offline. In-game appearance, sustained heating/cooling, live bogie-copy presentation, spawn/save/load and frame time await the next drive. Pure handbrake-only shoe motion is not provided by the native cylinder reader. Editor/native fixtures and rendered clearance checks do not establish in-game spawning, sustained braking/cooling, save/load, bogie-copy presentation or frame time. Intermediate candidate failures remain diagnostic history; only the final record is cited here.

The older career milestone below is historical; the current installed state is stated above.
<!-- cp54-current:end -->

0.2.6 was installed with the game closed on 12 October 2026; ten current files and nine rollback files are verified. The pack now requires Custom Car Loader (DVCustomCarLoader) and Custom Licenses (DVCustomLicenses). No runtime DLL is added.

The Wardale 5AT operating licence costs 75,000, with no additional prerequisites, copay increase or bonus-time penalty. Loco Ownership catalogue pricing gives 160,000 for the engine plus 40,000 for the tender: 200,000 for the complete coupled set. Both catalogue price rows are enabled; both pages also state the complete-set and licence costs. Native damage component prices supply these values, so repairs now have a monetary cost rather than the previous zero prices. Health, resistance, boiler fragility, brake force and heat are unchanged.

Career availability uses standard CCL locomotive spawn groups at City South (LocoSpawnerCS) and City West (LocoSpawnerCW1). Each engine group includes PROTO5AT_tender; the tender has no independent spawn group. Native spawn-pool selection governs availability; a 5AT is not guaranteed at every visit and no custom spawn probability is added. Passenger platforms and storage tracks are excluded: installed Passenger Jobs 5.3.0 reserves those for coach/job generation, and the checked CCL/PJ configuration does not expose a safe idle-locomotive placement feature. Passenger configs, jobs and car types are unchanged.

Installed Loco Ownership is 1.6.1, not the maintainer's current 1.7.0. Its actual native unit-price calculation passed at 160,000/40,000. Fetched 1.7.0 source uses the same four-price sum; its new radio-spawn purchase feature was not exercised or installed. The current global setting uses catalogue prices, which ignore the 2x licence multiplier. If catalogue pricing is disabled, the current legacy licence mode would instead price this set at 75,000 x 2 = 150,000. Global settings were not changed. Normal ownership requirements still apply: Manual Service licence, operating licence, cleared fees and a valid coupled trainset.

The rejected licence preview is omitted. No icon.png is shipped and no replacement artwork is generated; Custom Licenses' optional-icon loader returns null when absent. Validation: build 1,359/0; exported catalogue 32/0; retained exterior/livery resources 45/0; exported career data 16/0; actual Custom Licenses parser/conversion and installed Loco Ownership pricing 9/0. These do not establish live career spawn, licence-screen, purchase-transaction or booklet acceptance. After installation and a fresh launch, test those plus the two radio entries and retained repaint command.

## Archived chronology

Checkpoint 38 â€” 10 October 2026. Model 0.1.27, skins 1.0.1.
Candidate: build_out/test28_water_glass. Deployment status is recorded in its installation_receipt.json.
Water glasses/F4 now span .62..96; crown .60 and outlet .98 unchanged.
Build 1329/0; native firing/display 70/0; lights/Fireman curves 670/0.
The Fireman water-threshold bug is corrected; oil-firing assistance remains incompatible.
Full reports: docs/5AT_LOCOMOTIVE_REPORT.md, docs/5AT_OPERATING_GUIDE.md, docs/CLAUDE_REVIEW_REQUEST.md.
Prior CCL game-load proof applies to 0.1.26; latest load evidence must be checked separately.

# 5AT progress â€” current pointer and chronological history

Current as of 9 October 2026: model 0.1.26 and skins 1.0.1 installed, checkpoint 37.
Actual game startup successfully loaded engine/tender; full gameplay acceptance
remains pending. Read HANDOFF.md for the complete current state, evidence and
source authority. Records below are historical; later accepted decisions supersede them.

## Historical build log

# 5AT build log



Current status and next actions: **HANDOFF.md**, reconciled by Codex on 8 October

2026 after checkpoint 12. The checkpoints below are chronological history;

later decisions supersede earlier ones.



### Current user direction â€” 8 October 2026, after checkpoint 11



James approved installing 0.1.1; the pack is now in `Mods/PROTO 5AT/` with its

bundle hash verified. Game testing is optional/pending and does not block further

development. Continue the agreed cab, oil-firing and electrics stages.

Before UVs/detail texturing, perform a model-polish pass: whistle notches, a long

taper blending boiler front into smokebox, interior geometry in the funnel, and

similar unfinished details across the model. Supply regular updates and images.



## Checkpoint 1 â€” dimension sheet (2026-10-08)

`DIMENSION_SHEET.md`; references in `reference/`. Decisions: **oil-fired**, **screw-wheel reverser**.



## Checkpoint 2 â€” running gear (2026-10-08)

- Code: `blender/` â€” `kin.py` (kinematics, pure Python), `design.py` (fits lever ratio + cut-off),

  `geo.py` (mesh helpers), `build_running_gear.py` (builds scene, bakes 1 revolution, renders),

  `check_clearance.py` (mesh overlap test over the cycle), `overlay_side.py` (drawing comparison).

- Build: `blender -b --factory-startup -P blender/build_running_gear.py -- renders/rg_v3 72 all`

- Output: `renders/rg_v3/` â€” `5AT_running_gear.blend`, stills, `running_gear.gif`, `side_overlay.png`.

- Valve gear (Walschaerts, inside admission) fitted to paper values: lead 7 mm (front 4 / back 10),

  75 % cut-off at die 350 mm (front 78 % / back 73 %), full-gear travel â‰ˆ284 mm, link swing Â±25Â°.

- Clearance: no unexpected contacts at 72 positions per revolution.

- Clip: 72 frames = one revolution, linear keys, every moving part a separate object with pivot

  at its joint (DV wants one looped revolution clip; see LLW guide A02).



## Checkpoint 3 â€” body (2026-10-08)

- Code: `blender/body.py` (called from `build_running_gear.py`). Build mode `body` renders the full-loco views.

- Output: `renders/body_v3/` â€” painting-angle view, front, rear 3/4, side, cab-inside, side overlay, GIF.

- Boiler: 150 mm-lagged tapered barrel (top 3520â†’3605) + Belpaire firebox (narrow below 1950 to clear the

  trailing wheels), smokebox r720 with yellow bullet door, double chimney, German deflectors with slots,

  feedwater-heater casing, dome, 2 safety valves + whistle, handrails, washout plugs, boiler bands.

- Semi-streamlined fairing + valance as one U-shell loft (side profile from the drawing), yellow nose and

  corner wrap, orange swoosh â†’ stripe along valance, cab and door.

- Cab: raked front with spectacles, quarter-lights, 2-pane side windows, hinged doors (separate objects,

  pivot at hinge), roof hatch (separate, hinged), floor, curved splashers over trailing wheels.

- Compressor (left) and feed pump (right) between driving and trailing wheels (P Â§23).

- Clearance with body: no unexpected contacts at 72 positions.



## Checkpoint 4 â€” cab interior + controls (2026-10-08)

- Code: `blender/cab.py`; `blender/check_controls.py` (sweeps every control through its travel, BVH contact

  test vs cab/backhead/fittings/needles/other controls; contact within 75 mm of own pivot ignored).

- Output: `renders/cab_v3/` â€” backhead, driver and fireman views, `controls_sweep.gif`, **`controls.json`**

  (each control: object, DV mapping, kind, local axis, travel, pivot, notches; 9 indicators with ports).

- Driver left: regulator, screw reverser (+ cut-off pointer), train + independent brake valves, whistle,

  cylinder cocks, sander pedal, headlight/cab-light switches. Fireman right: oil-burner (red), atomiser,

  blower, feed-pump (=injector), damper (=air register), blowdown, sight-hole cover (=fireDoor);

  compressor / lubricator / dynamo valves on the manifold. Water gauges with scalable water columns.

- Gauges: boiler (0â€“350 psi, red 305), steam chest, speedo, brake duplex, brake cylinder, oil level, steam temp;

  needles separate, identity = zero, +270Â° about local Y.

- Checks: 0/21 controls with contacts (12 steps each); running-gear clearance still clean.

- DV notes: screw reverser and handwheels are designed for multiple turns, but DV hinge joints are limited

  to Â±177Â°, so the CCL build must remap. Oil burner/atomiser have no stock DV sim input (coal-fired sim).

  British loco: no bell (S282 HUD bell slot must be removed).



## Checkpoint 4b â€” DV control decisions (2026-10-08, from the user)

- **Multi-turn wheels are display-only**: reverser, oil burner, atomiser, blower, feed pump, compressor, lubricator,

  dynamo. Each is driven by a hidden normal DV lever (`proxies` collection, `proxy_<name>`, local X, Â±170Â° reverser /

  0..170Â° others) inside the firebox casing behind the backhead, where it cannot be grabbed. `controls.json` gives

  `interactive:false`, `proxy`, `visual_map` for each.

- **Oil firing = ALCo 1610 scheme**: oil burner wheel â†’ `oilValve` (CCL stoker CONTROL, HUD dynamic-brake slot);

  atomiser wheel â†’ `atomizerValve` (HUD **Gearbox A**, 5 notches); new red **ignition-spray button** beside the sight

  hole â†’ shovel action (Steam.Shovel / shovel key primes oil). See `Claudes Place/DV-Oil-Burning.md` and guide Â§256

  (tender oil needs its own storage/socket/consume bridge once the tender exists).

- **Bell added** (it's a DV loco): brass bell in a yoke on the front deck under the smokebox door (Coronation Scot

  style), swing Â±20Â° about local X, `animated` in controls.json; bell-rope lever on the driver's side wall

  (ControlType 15). Checks: 0/23 controls with contacts; bell swing clear.

- Output: `renders/cab_v4/` (controls.json, bell_front.png, cab views).



## Checkpoint 4c â€” bell removed (2026-10-08, user)

- External bell + mount removed. DV `bell` = **modern warning buzzer**: 4th toggle on the driver's light panel

  (`ctl_warning_buzzer`, ControlType 15), sound from an empty `audio_buzzer` inside the front fairing (CCL audio

  only needs a transform; add a small PA horn mesh only if CCL turns out to need one).



## Checkpoint 5 â€” triangle budget (2026-10-08)

- LOD0: **158,624 â†’ 76,128** triangles (engine, excl. track). Size-based segment caps in `geo.seg_for`

  (pins 8â€“12 â€¦ wheels/boiler 48), single-segment bevels, no bevels on hidden chassis/aux, fewer loft stations

  (feedwater casing, dome, handrails, fairing over the cylinders), simpler tyre profiles. Cab handwheels exempt

  (`nocap`, seen close up).

- LOD1: `blender/lod.py` â†’ `<name>_LOD1` child per object (identity local transform, so it follows animated parents),

  collapse-decimated to 35 % (wheelsets 55 %), cab shell/doors/hatch share LOD0 mesh; cab interior, gauges,

  controls and parts < 0.45 m culled. **LOD1 = 28,420** triangles. Compare: `renders/lod_v2/lod_compare.png`.

- `blender/tri_report.py` for per-object/collection counts. Clearance + control checks re-run: clean.

- Breakdown LOD0: wheels 20.1k, body 15.9k, cab 14.3k, valve gear 9.7k, motion 8.4k, chassis 7.7k.



## Checkpoint 6 â€” cab front, openables, reverser rig (2026-10-08)

- **Cab front rebuilt to the painting**: two facets angled 40Â° in plan + raked 26Â°, each with a large fixed

  window (user: front windows don't open) and a top-mounted pendulum **wiper** (`wiper_R/L`, rotate about local Y,

  Â±11Â°, start/end empties on the blade; `window_front_R/L` empties for CCL WindowProxy with size_m). Wiper switch

  on the driver's panel â†’ DV Wipers (WiperControllerProxy). Centre plate over the firebox; roof visor.

  The old "quarter lights" were the angled fronts seen side-on â€” removed.

- **Openables** (`animated` in controls.json, U04 Puller + LoadAnimations): doors (exterior hinges, 90Â° out),

  door drop windows (child of door, âˆ’400 mm), sliding rear side panes (+560 mm), roof hatch (âˆ’55Â°).

- **Reverser rig**: 9 wheel clips (frames 0,100â€¦800, reverser +1â€¦âˆ’1; die +350â€¦âˆ’260 mm) for a 1D blend tree on

  a "reverser" Animator parameter (AnimatorPortReaderProxy SET_PARAMETER); measured blend error â‰¤ 6.4 mm at pins.

  Reverser clip frames 1000â€“1100 (value âˆ’1â€¦+1): reverse arms, new **reach rod** (weighshaft up-arm â†’ screw nut in

  the cab, nut travel 303 mm), reverser wheel (Â±3 turns) and cut-off pointer. Details in `controls.json â†’ reverser_rig`.

- Main frames now drop below the cab floor. Checks: running gear clear across the reverser range (5 clips);

  24 controls + 9 openables clear. Triangles LOD0 77.5k.

- Output: `renders/rev_v1/` (reverser_sweep.gif, open_*.png, controls.json).



## Checkpoint 7 â€” cab rear + boiler/firebox joint (2026-10-08)

- Barrel â†’ Belpaire **transition loft** (u +450 â†’ âˆ’150, smoothstep morph of a resampled outline); handrails follow it.

- **Cab rear wall** (own design, no source view): gangway door to the tender (`cab_rear_door`, hinged driver's side,

  opens 100Â° into the cab, window, handles both sides) + two lookout windows. Interior faces cream.

- Rear-wall fittings (`cab_rear_fittings`): electrical cabinet behind the driver (breakers, meter, lamps, conduit),

  fire extinguisher on a bracket, toolbox on a shelf, coat hooks with a jacket.

- Fixes: `geo.boolean_diff` now recalculates normals first (a wall cut had silently failed); both checkers

  triangulate properly (concave n-gons gave false contacts). **Export note: triangulate in Blender before FBX â€”

  Unity may mis-triangulate concave n-gons like the rear wall.**

- Checks: 24 controls + 10 openables clear; running gear clear (fwd/mid/rev clips). LOD0 82.5k tris.

- Output: `renders/rear_v1/`.



## Checkpoint 8 â€” hybrid electrics + white/red lamps (2026-10-08)

- Design + CCL findings: `HYBRID_ELECTRICS.md` (battery, fuses, electric compressor/bell, headlight fuse; dynamo

  charging = the one thing to TEST).

- Electrical cabinet behind the driver now opens (`cab_electrical_door`, 90Â°, battery voltmeter needle parented

  to it). Inside: **battery isolator** (`ctl_battery_breaker`, rotary 0â€“90Â°, = MAIN fuse), 3 real MCB fuses

  (`ctl_fuse_lights/compressor/buzzer`), dummy MCBs, cartridge fuses, toggles.

- Compressor switch added to the driver's panel; manifold "compressor" valve is now a dummy steam-heat valve.

- Headlight switches: red âˆ’90 / off 0 / dim white +45 / full white +90 (5 notches). Front lamps: 2 white

  headlamps + 2 twin markers (white + red); every lens is its own object (`lamp_F_*`), listed in controls.json `lamps`.

- Battery box + turbo-generator on the fireman's running board.

- Checks: 28 controls + all openables clear.

- Output: `renders/elec_v1/`.



## Checkpoint 8b â€” battery + turbo-generator moved, tender battery plan (2026-10-08, user)

- **Battery box** (`battery_box`) moved off the running board: hung from the right-hand frame under the cab footplate,

  behind the trailing coupled wheel and ahead of the cab steps. Outward lid, louvres, padlocked hasp, conduit up into

  the cab floor.

- **Turbo-generator** made smaller (~0.4 m long, was ~0.55 m) and moved to the front deck between the smokebox and the

  fireman's-side deflector. Steam from a stop valve on the barrel front, exhaust into the smokebox side, conduit

  under the deflector edge and back along the running-board edge to the cab. The running board in front of both cab

  windows is now clear.

- **Tender battery** (big) sharing one circuit with the loco battery (small) via CCL `ResourceSharerController`:

  design in `HYBRID_ELECTRICS.md` (TEST). Charging plan updated: dynamo â†’ container `REFILL_EXT_IN` (preferred).

- Checks: running gear clear (fwd/mid/rev); 28 controls + all openables clear; new parts only touch their mounts.

- Output: `renders/elec_v2/`.



## Checkpoint 9 â€” oil tender, first pass (2026-10-08)

- Code: `blender/tender.py` (called from `build_running_gear.py`; collection `tender`; build mode `tender` renders the

  tender views). Writes **`tender.json`** (car origin, bogies/wheelsets, couplings, capacities, controls, animated, lamps,

  static list). `check_controls.py` now also takes a json `static` list, so it checks the tender too.

- Profile from the drawing (7.72 mm/px): body u âˆ’5172â€¦âˆ’14228, tank top 3736, S-curve down to the rear deck at 3003,

  well tank between the bogies down to 220, arches round the inner wheels, bogie pivots âˆ’6766/âˆ’12159, wheelbase 1845,

  1050 mm wheels. Volume â‰ˆ52 mÂ³ = 45,000 L water + 7 t light oil (wiki); 80 t loaded (paper).

- Yellow rear face + 260 mm corner wrap + yellow rear buffer beam (user). Rear lamps: 2 white headlamps + 2 twin

  markers (white + red), separate lens objects `lamp_T_*`.

- Front vestibule facing the cab rear door: fall plate, chequer floor, handbrake column (wheel = display, hidden

  proxy lever), water and oil valves, oil-contents gauge, lamp. Climbing rungs on the front, ladder + grab loops at

  the rear, walkway to the water filler (2 openable lids). Oil filler doors both sides (openable) with filler necks and

  `tender_oil_socket_L/R` empties. Battery compartment in the well (louvred, padlocked doors both sides) + battery

  jumper socket on the front beam. Oil manhole, vents, GSM-R antenna, balise antenna under the well.

- Bogies: fabricated frames, axleboxes, primary and secondary coil springs, side bearers, brake blocks, beams and

  cylinders, yaw dampers; wheelsets parented to the bogies.

- Checks: tender handbrake + 4 openables clear. The bogies touch only their own axle journals.

- Triangles: whole scene 121k (tender â‰ˆ 35k: **needs a budget pass + LOD1**, like checkpoint 5).

- Output: `renders/tender_v1/` (tender_rear34, train_side, tender_front34, tender_bogie, tender_deck, tender_side_ortho).



## Checkpoint 9b â€” tender triangle budget + LOD1 (2026-10-08)

- Backup: `Desktop\Derail Valley Mods\5AT_backup_2026-10-08_cp9.zip` (whole project at checkpoint 9, verified).

- Tender LOD0 **34.7k â†’ 22.9k** triangles: 8-segment coil springs, lighter wheel profile and segments, fewer body

  loft stations (the sides are flat), 20-segment buffers, no bevel on the battery doors.

  Split: body 5.4k, bogies 2.8k each, wheelsets 1.9k each.

- LOD1 (`lod.py`, unchanged) engine + tender: **LOD0 109k â†’ LOD1 41k**. Output `renders/tender_v2/5AT_lod.blend`.

- Checks: engine 28 controls + openables clear, running gear clear, tender handbrake + 4 openables clear.

- Output: `renders/tender_v2/`.



## Checkpoint 10 â€” handbrakes + first CCL build "test 1" (2026-10-08) â€” NOT yet run in game

- Handbrakes: cab = pillar + DV wheel (`ctl_handbrake`, fireman side ahead of the door, interactive, -170..170 about

  local X); tender = DV wheel on its vestibule column (interactive, proxy removed). Checks: 29 + 1 controls clear.

- Unity project **`5AT/PROTO 5AT`** (Unity 2019.4.40f1 at `B:/Games/Unity 2019.4.40f1`, CarCreator 3.1.9 = game's

  CCL 3.1.9). Run Unity **windowed** (Personal licence refuses -batchmode).

- `blender/export_fbx.py` â†’ `export/5AT_loco.fbx` (+ one baked take 0..1100) and `5AT_tender.fbx` (tender-local).

  Import settings + pose check: `unity_src/Editor/Proto5ATImport.cs` (`bash unity_src/run_check.sh`): every probed part

  matches Blender within **0.01 mm** in every clip. Unity shows the model turned 180Â° (FBX axis header) â†’ the build

  puts it under a node yawed 180Â°.

- Build: `unity_src/Editor/Proto5ATBuild.cs` (+ `Proto5ATUtil.cs`, `Proto5ATProbe.cs`), copied into

  `PROTO 5AT/Assets/5AT/Editor/`. Entry `Proto5ATBuild.Build`. Output `build_out/latest/PROTO 5AT/` (+ build_report.txt).

  Test 1 contents: engine + tender pack, S282 sim basis, tender sim (45,000 L water, 7000 "coal" = oil until test 3),

  DV bogies (engine: leading bogie + coupled group; tender bogie frames swivel, wheelsets on DV axles), coupler rigs

  (drawbar plane -5.116), wheel 1D blend tree (9 clips) on a `reverser` Animator parameter + reverser linkage animator,

  walkable MeshColliders, cab teleport, particles, DV S282 sounds, S282 HUD, magic shovelling. 0 warnings.

- No interactive cab controls, lights, oil firing or electrics yet (tests 2+).



### Order of work (user, 2026-10-08)

Geometry, sim and CCL to near-final first; **textures last**. **Codex** will do the detail textures (it can generate

images). I still provide clean UVs and material slots for it to work from.



### Current known simplifications / to-do (checkpoint 12)

- Test 3 / 0.1.2 compiled and exported; installed baseline remains 0.1.1.

  Neither version has a reported driving test yet.

- Seventeen cab inputs, both handbrakes, HUD readers, core/fuel gauges and 13

  openable panels are wired. Physical interaction, driving, refuelling and

  save/reload need game tests. Wipers, physical ignition button, pyrometer and

  voltage gauges are outstanding.

- Oil firing and coupled-tender fuel consumption are configured using native

  CCL components. The S282 firebox remains the combustion buffer; this is not a

  bespoke oil combustion model. Native shovel action provides a 0.6 L fuel prime.

- Hybrid batteries/charging/sharing, electric compressor/buzzer and working

  lamps are still planned. The compressor remains steam-driven. Charging must

  account for elapsed time and recover from an empty bank; see HYBRID_ELECTRICS.md.

- Forward/mid/reverse animation is now present (nine wheel clips plus reverser

  linkage). It still needs game validation across direction/cutoff/speed changes.

- Tender bogie swivel and wheel parenting are configured. Engine leading bogie

  visual swivel needs review; its wheels remain in the common animation group.

- LOD/triangle reductions exist in Blender. The current FBX exporter discards LOD

  helpers, so those LOD1 assets are not integrated into the CCL pack yet.

- Cylinder placement differs from the source drawing; verify against the documented

  clearance compromise before changing it. Remaining brake/sander/drain detail

  needs inspection rather than relying on the obsolete early geometry list.

- Materials are placeholder colours. Final UVs and detailed textures remain last.



## Codex takeover reconciliation â€” 8 October 2026



Read Claude's final action transcript and checked the actual checkpoint 10 source,

Unity assets, build output and existing logs. All four imported editor scripts match

`unity_src/Editor/`. The project CCL.Types.dll matches installed CCL 3.1.9 by hash.

Existing import receipts show 0.01 mm worst sampled vertex-bounds errors; the

builder reports zero warnings and emitted the engine/tender pack. These receipts

were inspected, not rerun. The handover now distinguishes the exported prototype

from the remaining design. No Unity assets or game installation changed during

takeover; the previous handover is archived under `reference/handover_archive/`.



## Checkpoint 11 â€” cab foundation / test 2, version 0.1.1 (2026-10-08)



- Preserved checkpoint 10's original pack and pre-change authoring files under

  `build_out/checkpoint10_original/` before modifying the builder.

- Fixed enum serialization: numeric CCL values must be assigned through

  `SerializedProperty.intValue`. The earlier index-based setter silently saved

  DE6 HUD, S282 bogie/buffer choices and zero-valued sound aliases instead of the

  intended steam HUD, custom geometry choices and S282 sounds.

- Added `Proto5ATCab.cs`: an interior prefab, 15 control feeders, seven supporting

  locomotive control references, 14 HUD indicator references, and separate

  physical cab/tender handbrakes. Multi-turn wheels remain display-only, driven

  by hidden keyboard/HUD levers as agreed. Visible controls were moved into their

  interaction prefabs; render-only interior copies cover interior unloading.

- Added control-frame extraction from the blend. Hidden proxy meshes have baked

  vertex offsets, so their pivot comes from metadata rather than object origin.

  Corrected that issue before export; the hidden controls no longer overlap at

  the car origin.

- Connected steam/air/speed gauges and water sight glasses. Added the reservoir

  needle to the duplex dial; calibrated pressure gauges for absolute input

  values. Corrected cylinder-cock sound ports to cylinder-cock flow.

- Added export gates in `Proto5ATValidation.cs`: **143 checks, zero failures**.

  They cover selected references/ports, execution order, enums, pressure zeros,

  handbrake feeders and 25-pose control-vs-control sweeps with other controls at

  rest. They do not validate native game physics or all static cab clearances.

- Unity 2019.4.40f1 compiled and exported the pack, zero builder warnings; no

  matched warning/error calls in the final build log. Final preview render also

  exited successfully. The original Blender geometry was not rebuilt.

- Pack: `build_out/test2_cab/PROTO 5AT/`, mirrored to `build_out/latest/PROTO 5AT/`.

  ZIP: `build_out/PROTO5AT-0.1.1-test2.zip`. Checklist: `build_out/test2_cab/TESTING.md`.

  Images: `renders/cp11_cab_foundation/` (actual Unity authoring assets).

- `unity_src/Build.ps1` provides a Windows rebuild launcher using the imported

  geometry and current control metadata. Launcher syntax checked; component

  Blender/Unity commands exercised separately. It does not install into the game.

- **Not deployed or driven.** Oil firing, battery electrics, lamps/buzzer,

  openables/wipers and remaining gauges are later stages. The native steam/coal

  basis and steam compressor remain deliberately in this test.



Bundle SHA-256:

`686120DC738EDBC912105F1BCEF0616D080A1D1CE45CE11CE294F49B72DFFCC1`.



## Checkpoint 12 â€” oil firing and openables / test 3, version 0.1.2 (2026-10-08)



- Installed the approved 0.1.1 pack in the game and verified its bundle hash.

  Subsequent development is separate; the installed baseline is still 0.1.1.

- Preserved pre-change editor/Blender authoring files in

  `build_out/checkpoint11_original/authoring.zip`.

- Added tender Fuel storage (~8,235.3 L using the metadata's 7 t at 0.85 kg/L),

  actual amount/consumption broadcasts, zero fuel when disconnected and two native

  diesel-hose socket markers. Removed coal-tower receiver components.

- Added the established ALCo-style oil valve/atomiser burner: 1.2 L/s maximum,

  3 s smoothing, 0..10 bar equivalent atomiser demand, full feed from 5 bar.

  Both firebox and burner use the same 1.2 multiplier. The native shovel action

  withdraws a small 0.6 L priming dose; fuel is no longer supplied as coal units.

- Custom steam HUD adds oil valve in Dynamic Brake and atomiser in Gear A.

  Seventeen control feeders and a connected cab fuel-level needle are present.

- Added nine cab panels and four tender covers as native lever/puller controls.

  Drop windows remain children of their moving doors. Closed-pose bounds are

  checked during construction. Wipers and physical ignition button remain pending.

- **295 validation checks passed**, including every serialized simulation

  reference connection, unique execution order, fuel bridge direction/type,

  atomiser/fuel controls, panel counts and drop-window parenting. Unity compiled

  and exported with zero builder warnings; preview renderer exited successfully.

  No native game-runtime claim is made from these editor checks.

- Images: `renders/cp12_oil_openables/`; pack/checklist/receipts:

  `build_out/test3_oil_openables/`; ZIP: `build_out/PROTO5AT-0.1.2-test3.zip`.

- Inspected native dose and battery code. Resource and firebox doses apply

  immediately, so the burner does not overwrite a priming dose. Charging must be

  time-scaled; native battery negative-power charging cannot recover an empty

  bank by itself. Corrected the electrical design note before implementation.

- Required model-polish stage remains before UVs/textures: whistle notches,

  long boiler-to-smokebox taper, funnel interior and comparable unfinished details.



## Checkpoint 13 â€” game feedback / test 4, version 0.1.3 (2026-10-08)



- James tested installed 0.1.1 in sandbox using startup. Running gear looked good;

  reported very slow keyboard input, misplaced/sideways cylinder-cock jets,

  failed V cab entry and protruding stock handbrake wheels. Preserved the log at

  `reference/feedback-20261008/Player-0.1.1.log`. Brake investigation is closed and

  unrelated; this checkpoint is exclusively the 5AT project.

- James confirmed separate engine and tender vehicles. Retained the existing

  two-car trainset, rear cab door and tender gangway design.

- Fixed native stepped-lever scroll increments from 0.05 to 1 notch per tap.

  Retained sensible notch counts. Spring-return controls now use their degree

  travel; sliding-panel Pullers retain normalized 5% steps. Hinged-panel scroll

  increments corrected too. Native implementation evidence is in sim_source.

- Removed stock brake replacement markers from both external-interactable

  prefabs, retaining each vehicle's purpose-built physical handbrake.

- Removed double cylinder-cock transforms; child emitters receive car-space

  positions once. Front/rear steam discharge follows the longitudinal axis with

  downward inclination; water drips point down.

- Cab floor ray passed at 1.400 m. Expanded the cab trigger beyond the shell;

  side-ray tests now hit it 150 mm before the wall. Runtime V entry needs retest.

- Added the previously absent six native working oil-cup definitions, stable

  L front/middle/rear then R front/middle/rear order, six moving rod providers,

  and six flat seats generated in Unity. Centre seats use the taller rear-rod

  bearing. The first clearance pass caught the incorrect lower centre seat;

  the corrected pass clears all model meshes with 70 Ã— 90 Ã— 70 mm envelopes.

- **355 editor checks passed**, zero builder warnings. Nine reverser clips Ã—

  48 phases Ã— six cups show no envelope contacts, zero sampled seat separation

  and tilt. Repeated established Blender checks: running gear clear, 29 cab

  controls clear, tender control clear. Blender/FBX input was rebuilt for the roof fix;

  new Unity seats/cup envelopes are covered by the separate Unity motion checks.

- Successful Unity export and preview render. No in-game claim is made from

  authoring checks. Pack: `build_out/test4_feedback/PROTO 5AT/`; ZIP:

  `build_out/PROTO5AT-0.1.3-test4.zip`; mirrored to `build_out/latest`.

  Test instructions and receipts are beside the pack. New views are under

  `renders/cp13_feedback/`; gold cylinders are cup size/position markers only.

- Authoring backup: `build_out/checkpoint12_original/authoring.zip`.

  Installed game remains the approved 0.1.1. Hybrid electrics and the mandatory

  model-polish pass remain pending as detailed in the current HANDOFF.md.

- Same-checkpoint follow-up: James identified the uncut roof under the hatch and

  excessive hatch travel without visible support. Cut an 860 Ã— 850 mm aperture,

  modelled its rim, reduced travel from 55 to 25 degrees and added friction-hinge

  hardware with terminal stops. The sampled hatch sweep is clear until its

  intended open-stop contact. Rebuilt the Blender model in `renders/hatch_v1/`,

  exported both FBXs, repeated clearance checks and the Unity pose-import check.

  Added six aperture/lid ray gates plus an angle/hardware gate (355 total checks).

  This follow-up is included in 0.1.3; earlier staged 0.1.3 files are superseded.

- Visual review caught the original cab lamp below the new aperture. Relocated

  it to the solid rear roof (u=-4450 mm), modelled its mounting stem, and repeated

  the geometry, import and build checks before repackaging.





## Checkpoint 14 â€” streamlined-body polish, 0.1.4 / test 5



Compared the current model with the supplied elevation and watercolour. Added

a tangent boiler/smokebox taper and continuous boiler wrapper, rounded saddle,

blended heater ends, hollow twin funnel, whistle mouth, smooth nose/stripe

curves and shared colour-skin stations. Removed protruding front beam corners.

Rounded cab visor and tender end returns; retained purposeful mechanical edges,

separate vehicles and all functional openings. Detailed decisions/provenance

are in the current HANDOFF.md exterior-polish section.



Canonical input is now renders/polish_v1; matched before/after Unity images are

in cp13_audit and cp14_polish. The prior source is archived in

build_out/checkpoint13_original/authoring.zip. Both FBXs were regenerated.

Geometry openings/tangents, gear/control/panel clearance, imported poses and

355 Unity gates pass; only intentional hatch-stop contact at full travel.

Staged pack: build_out/test5_polish, ZIP PROTO5AT-0.1.4-test5.zip.

Installed game remains 0.1.1; no new runtime test or deployment claimed.





## Checkpoint 15 â€” front details, native bogie motion and seven climbing routes



0.1.5/test6_finish corrects the orange lining, front shoulders and recessed steps,

adds a high smokebox lamp and true under-door opening, reshapes lamps and buffers.

Leading bogie frame/wheels now use native yaw/spin. Concealed cylinder position

and piston/spindle lengths were adjusted together for the swept bogie envelope;

specified wheelbase, bore, stroke and timing are unchanged. Cab/tender front

geometry clears representative +/-8-degree authoring yaw. All seven ladder

routes have native CCL trigger components and verified landings. Rear tender

ladders face sideways around the buffers; the front route is inside an enlarged

open vestibule. See current HANDOFF.md for dimensions and exact scope.



Current authoring input is renders/finish_v1, Unity review is cp15_final.

403 editor gates pass; real recess/opening and full-stroke piston checks pass.

No new native game test or deployment. Electrical hookups, integrated LODs and

UV/detail texture work remain authorized next work.





## Plan addition â€” final geometry performance pass (9 October 2026)



James requested another geometry performance pass at the end. The current

HANDOFF.md now requires this after hookups, LOD integration and UV/textures,

with measured before/after results and preservation of functional geometry.

This is planned work, not a completed optimization or a new build. The staged

test6 source receipt predates this documentation-only addition.





## 9 October 2026 â€” checkpoint 16 / test 7



CCL-only native hybrid graph, electric compressor, lamps, cab light, buzzer,

wipers, voltage/temperature gauges and ignition input wired. Nineteen checks

against installed native charging code pass; editor pack checks: 769, zero

warnings. No companion DLL or patches. Current banks 10+30 MJ, tuning pending.

Two exposed loco charge sockets at upper cab steps; exactly two tender charging

doors, one per side, over recessed bays. Existing fuel doors/water lids retained.

Authoritative status is HANDOFF.md and HYBRID_ELECTRICS.md. Earlier design and

companion experiments in this chronological log are historical, not instructions.

LOD, UV/textures, final performance pass and native game tests remain pending.





## 9 October 2026 â€” install test 7 and checkpoint 17 LODs



James authorized installation of 0.1.6. Existing 0.1.1 backed up, files copied

and hashes verified; see test7_electrics/installation_receipt.json. No game

process was running at installation.



Three visual LOD levels now integrated in staged 0.1.7 test8_lods. Eligible

geometry 130990 / 77490 / 54834 triangles; 1143 editor checks, zero warnings.

Material-boundary-preserving shell simplification replaces the rejected first

collapse attempt. Moving parts retain parent transforms; physics and controls

remain full resolution. Matched images reviewed in renders/cp17_lods. Detailed

UV/textures, final performance pass and game validation remain outstanding.



## 9 October 2026 â€” checkpoint 18 / test 9

Staged 0.1.8: material-separated UV atlases, surface maps, eight calibrated
instrument faces and nineteen labels. Combined artwork uses two renderers with
independent cabinet-door parenting. Six switches and panel moved 300 mm aft to
clear the driver's seat. Labels and 0/mid/full dial poses reviewed in Unity.
138 textured meshes pass UV/tangent checks; 1143 build checks, zero warnings;
final sampled FBX bounds error 0.01 mm. Complete assembly triangles:
138104 / 84184 / 61524, renderers 157 / 128 / 109. No native frame-time claim.
Physics simplification was evaluated but rejected: under 1% accepted gain at
1 mm surface tolerance. Original collision geometry retained. Current methods
and status are in HANDOFF.md; installed 0.1.6 is unchanged. Native gameplay and
performance validation, including optional battery tuning, remain outstanding.

## 9 October 2026 â€” checkpoint 19 / test 10

Installed test 9 with a hash-verified backup, then completed the authorized
derived power/physics pass for 0.1.9. The same geometry/UV/LOD assets are retained.
Corrected cylinder dimensions and rod area, three powered axles, 21 bar working
pressure, resource-exclusive masses, 46 t tender water, oil heat-content units
and one-for-one water consumption. CCL-only arithmetic calibrates the native
steam solver to the published power points while retaining its controls/failures.

1,239 editor checks, zero build warnings; 67 isolated native physics checks pass.
Measured 1,890.03 kW estimated drawbar at 113 km/h, 145.52 kN mean starting torque
equivalent, 2,579.92 kW indicated at 167 km/h. Established hot boiler holds 22 bar
absolute for 30 minutes at 17 t/h evaporation, consuming 8.5 t feedwater and
0.45533 L/s fuel. These are native implementation benches, not game driving tests.
Mass, adhesion, brake and thermal derivations, approximations and limitations are
now consolidated in POWER_AND_PHYSICS.md. High-speed Kss brake staging and
separate aerodynamic coast drag are not available in this implementation.
Deployment evidence belongs to build_out/test10_physics/installation_receipt.json.

## Checkpoint 20 â€” 9 October 2026: fire view, roof lamp and native superheat verification

0.1.10/test11_firewindow validated and staged. Installation deferred because the
user's game was running; 0.1.9 remains installed until a test11 deployment receipt
exists. Added a fixed, shallow refractory-glass observation window between water
glasses, driven by native temperature, combustion and oxygen availability.
Fixed the native cab-light activation bug and connected the roof fitting's lens
to CAB and MAIN/LIGHTS. Verified native superheated expansion, cold condensation,
wet carry-over and cylinder-cock drainage; clarified the saturated-density solver
limitation without incorrectly claiming that DV/CCL lack superheat support.
1,271 build checks, 75 native physics checks, seven native fire-state checks pass.
Actual model captures and a weak/hot animation: renders/cp20_fire_window.
No extra runtime dependency. Full-import/gameplay testing remains pending.

## Checkpoint 39 â€” 10 October 2026: Claude resumes development; gameplay batteries

Development ownership returned from Codex to Claude (bridge chat green-tiger); Codex is
read-only. Full backup: Derail Valley Mods/5AT_backup_2026-10-10_cp38_v0.1.27.zip
(7,654 files, verified; Unity Library excluded).
0.1.28 / build_out/test29_batteries (installed 10 Oct; receipt in folder; 0.1.27 backed up):
batteries gameplay-sized at 1 MJ engine + 3 MJ tender (James), about 40 min engine-only
or 2.3 h coupled at the worst-case load with the generator off. Boiler fragility kept
as designed (James: any derailment or seriously negligent impact in steam should blow
the 21 bar boiler); guide/report now say so plainly. Docs corrected: Fireman Assistant
must not be engaged, feed pump works without pressure, 80 t baseline vs 80.3 t working
mass labels, stale README. Build 1,329/0 (0 warnings); auxiliaries 50/0; fuel
indicators 87/0; lights 670/0. Bundle SHA256 ba55a2f36d843d857e231a1feec100bb958da8a5fcb4104df7f0bebf283a361b.

## Checkpoint 46 â€” 11 October 2026

0.2.4 restores the sealed animated fire window, centrally below the firing controls. Every physical control remains in its 0.2.3 position, including the arm-height oil-feed, atomiser and ignition controls. The obsolete lower opening/hatch stays removed. The flame responds to fire-on state, temperature, combustion and oxygen, with shader animation.

FUEL CUT now uses a native IndicatorModelChanger with a static emissive lit lens. Its native port reader reads 1 minus tender master and gates on MAIN directly. The existing MAIN-powered 0.5 W battery load is retained. With MAIN on, closing/disconnecting the tender fuel supply should illuminate the lamp; opening the supply or switching MAIN off extinguishes it. James confirmed that closing the tender switch stopped metered flow, so the supply signal reached the engine. The original dark-lamp symptom was not reproduced in isolated native/render tests; no specific root cause is claimed. Next-game acceptance is required.

Evidence: 1,359 build checks, 32 exported catalogue checks, 71 native livery checks, 50 fire/fuel native checks and 87 existing cab/fuel regression checks pass. The fire/fuel bench uses synchronized authoring prefabs through the installed CCL AutoMapper and native broadcast/fuse/indicator classes; player-bundle serialized wiring is audited independently with UnityPy. Loading simulation proxies from the player bundle in the old authoring Editor yielded empty fields in the extended fixture; those failing experiments remain archived and are not game-failure evidence. Both paints were rendered in low light, including flame animation and full-backhead placement. Existing texture data, meshes, animations, physical-control transforms and native simulation parameters are preserved; only the sealed window meshes/read-only signal nodes and warning presentation are added. Brake/truck helper packages, separate skin packages and saves are untouched.

Release: build_out/release024_fire_window_fuel_cut_v3. Bundle SHA256: de35fec6d9b4d89fd23f6aaf45a31b264b2acd88cfb715200d9254fec21fecb6. Installation completed 2026-10-11T21:53:47.7388409Z with the game closed: all nine installed files and all nine 0.2.3 backup files verified; separate skins and current helper packages unchanged. Export/source audit: 96/0, including native definition JSON. Archive verified: Wardale-5AT-0.2.4.zip.

## Patch 0.2.5

0.2.5 corrects the packaging mistake that created duplicate paint-specific vehicles. Each parent type now registers one canonical CCL variant: Wardale 5AT (PROTO5AT) and Wardale 5AT Tender (PROTO5AT_tender). The native spawn radio therefore receives two entries, and CCL generates two catalogue pages. Paint selection stays with the existing repaint radio command; separate skin packages and that command are unchanged. No runtime radio DLL or new mod dependency is added.

The unused duplicate variant registrations PROTO5AT_DVRT and PROTO5AT_tender_DVRT are removed. A read-only scan of the existing JSON saves found saved 5AT vehicles only under the retained canonical IDs; their registry lists included the duplicate IDs, but no saved vehicle used them. Older/imported saves containing actual duplicate-ID vehicles would require the backed-up 0.2.4 pack or a separate migration. Saves were not modified. Both blue and black 4K atlas resources are retained.

Validation: build 1,359/0; exported catalogue 32/0; retained exterior/livery resources 45/0; old-defect reproduction and actual CCL variant mapping 15/0. The installed G-29 and Dreyfuss bundles also register one variant per vehicle. The discarded, uninstalled radio-helper experiment is archived under reference/cp47_before_livery_grouping and build_out/release025_menu_catalogue; it must not be installed. Next-game spawn radio, catalogue and existing repaint-command acceptance remains pending.

Checkpoint 47 deployment: installed 0.2.5 at 2026-10-11T22:20:42.1850518Z with game closed. Nine main files and nine rollback files hash-verified. Export/source audit 94/0. Archived runtime-radio workaround was never installed; the shipped correction is the standard CCL single-variant setup.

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

## Checkpoint 56 — 13 October 2026 (Claude). Tender ladder tops and door seals — 0.9.1 source, NOT installed

James reported rough/gapped rear ladder hoops on the tender and odd shading at the rear door seal's rounded corners.
- Ladder tops: new `unity_src/Editor/Proto5ATLadderTops.cs`, `FixLadderTops()` runs AFTER `ApplyUvLayout2()` (so uv2_map.bin keys are unaffected) and before `Export()`. On tender_body LOD0/1/2 it removes the 12 open straight segments of each of the four rear hoops and adds one continuous half-torus tube starting exactly on the post-top ring (join 0.002 mm). The two vestibule handles: post top and bar end shortened by 80 mm, their flat caps removed, joined by a quarter-torus bend. New vertices reuse the post-top layout-2 UVs (plain handrail finish); no texture or UV-map change.
- Door seals: `DoorStop` in Proto5ATModelPolish.cs rebuilt as a closed single-sided section with separate vertices per face and explicit normals (the old mesh duplicated triangles with both windings on shared vertices, cancelling normals at the corners). Applies to rear and both side door rebates. Untextured Polish_rubber material.
- Review: `unity_src/ReviewLadderTops.ps1` -> `renders/cp56_ladder_tops` (10/0, includes removed-triangle clusters and a check that the old square handle corner is gone).
- Build `build_out/release091_ladders`: validation 1,797/0, warnings 0. It also contains the texture session's newly staged 2K built-ins; the texture session does the final 0.9.1 build. Install pending James's go-ahead.

