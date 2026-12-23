# Wardale 5AT — current features

Updated 18 October 2026 for **0.9.8 source and its local development candidate**.
Installation is separately authorized; see [HANDOFF.md](HANDOFF.md) and the latest
installation receipt for the actual installed version. The main 0.9.8 release
candidate is packaged for Nexus; no Realistic Firing adapter is included. Older checkpoint narratives
are archived under [docs/history/pre098-20261018](docs/history/pre098-20261018/).

## Burner and driving

- Original pressure-aware exhaust pulses and running loops, with a sharp,
  pressure-linked steam hiss beneath the main chuff. Native cylinder timing,
  wheelslip and wet-cylinder feedback remain in use.
- A bright single-bell hooter voiced from the model's rough acoustic scale,
  with native valve-controlled pitch, Doppler and environmental mixer routing.
  See [audio integration notes](docs/AUDIO_098.md) and HANDOFF.md for test/install status.
- Separate streamlined 4-6-0 locomotive and tender, with native steam simulation
  calibrated to Wardale's published design points and explicit game approximations.
- Electric pressure-atomising starting burner, controlled by the existing
  **START BURNER** button or F4 **Light Fire**. Fuel is metered continuously;
  the former charge-and-ignite primer is superseded.
- Battery-powered **DRAUGHT FAN**, useful from cold, with speed-dependent sound,
  pitch and electrical demand. Native exhaust draught and the damper remain active.
- **ATOMISING STEAM** admits real boiler steam. Main firing requires at least
  3 bar gauge and useful valve admission; at that pressure open it beyond halfway
  or fully for the first test. **MAIN FUEL** remains continuously adjustable.
- A sequenced purge, ignition trial and flame/feed permission system isolates
  both fuel branches on loss of the required supplies. Tender master closes both.
- Standard-difficulty native startup fixture reaches working pressure in
  **302.5 seconds**. This is deliberately accelerated gameplay heating, not a
  physical prediction for warming an ambient-temperature locomotive.
- Subtle original fan and starting-burner loops use native CCL layered audio.
  Physical plaques identify the revised controls; repurposed F4 axis headings
  retain their native names. F4 Shovel is disabled.
- Native superheated-steam expansion, cylinder heating, condensation, priming,
  cylinder-cock drainage and damage remain connected. Dry steam is still water.
- Regulator, screw reverser, self-lapping train brake, independent brake,
  lubricator, feedwater, damper, blowdown and cylinder cocks retain their controls.
  Engine and tender have separate handbrakes.

The authoritative procedure, safety boundaries and engineering assumptions are
in [docs/BURNER_098.md](docs/BURNER_098.md). The electric starter and fans are a
plausible modern interpretation; Wardale documented the diesel/gas-oil main
steam atomiser, not this complete starting installation.

## Model and access

- Rounded streamlined nose, recessed front steps, high smokebox lamp, hollow
  twin funnel, tapered boiler transition and curved upper smoke deflectors.
- Animated running and valve gear; six native oil cups move with their bearings.
- Native sliding buffers at the locomotive front and tender rear, with independent
  compression and rebound. Included in the combined 0.9.8 release candidate;
  see [buffer notes](docs/BUFFERS_098.md) for install/test status.
- Welded-frame and suspension detail, native moving clasp-brake shoes and stock
  brake heating/cooling colours. Handbrake-only shoe animation is not provided.
- Three visual detail levels; full-detail wheel meshes are retained at lower
  levels to preserve brake-shoe clearance. Runtime frame cost is unmeasured.
- Enclosed, labelled cab with sealed animated fire-view window, water glasses,
  mechanical gauges, dry interior materials and original instrument artwork.
- Moving drawbar sleeves and gangway plate; supported charging sockets below the
  cab; sliding side windows and hinged doors with attached glass.
- Seven climbing routes across the cab, front running board and tender; a real
  roof opening and restrained roof-hatch movement. No rear-facing cab windows.
- Door walkable solids, native fall safety and oil-cap ray pass-through on the
  identified invisible item guards are retained. Real bodywork can still hide
  rear cups at some gear positions; stop with the cups exposed.

## Paint, damage and gadgets

- One canonical vehicle per engine/tender, with dirty black **DVRT** and clean
  blue **DVRT New** built-in 2K paints. Exterior and cab materials remain distinct;
  optional 4K paint packs and the UV paint kit are separate.
- The integrated loader registers supplied paints after CCL vehicle registration,
  fixing the reproduced Skin Manager loading-order problem for moving panels.
- Native scorched/exploded states and breakable glass are retained, including
  corrected import references and glass-collider ownership. Zero condition is
  not itself the native exploded flag, and an engine explosion does not
  automatically scorch the tender. Skin Manager's destruction/reload behaviour
  is a separate compatibility boundary; no global Skin Manager patch is included.
- Native gadget mounting on selected fixed cab/backhead/rear-wall/wheelwell
  surfaces, flat exterior patches and tender-cubby surfaces. These mounting
  meshes follow visible geometry and exclude controls, openings and access paths.
  Native gadget size and cabin requirements still apply; every gadget will not
  fit every patch. Moving panels and curved/sloping exteriors are excluded.
- Locomotive gadgets use MAIN and seven explicit standard readings. Tender
  gadgets use its existing lighting supply; no new battery-load allowance or
  invented diesel-only readings are added for gadgets.

## Electrical equipment and career

- Finite coupled native batteries: 1 MJ locomotive plus 3 MJ tender; steam-turbine
  charging rated at 5 kW. The steam air compressor remains independent of MAIN.
- MAIN and branch fuses, warm cab lamp, four-position wipers and latching warning
  buzzer. One seven-position selector chooses rear full/dipped/markers, centre
  off, or front markers/dipped/full; the opposite end displays fixed red.
- FUEL CUT is MAIN-gated and follows the tender shutoff/disconnection. AIR ON,
  DYNO ON and LUBE ON indicate selected switch state, not proven output.
- Two exposed locomotive charging sockets and two tender charging doors, plus
  separate fuel doors and water lids. Electrical and auxiliary assumptions are
  documented in [HYBRID_ELECTRICS.md](HYBRID_ELECTRICS.md).
- Custom Licenses operating licence: 75,000. Catalogue prices: 160,000 engine,
  40,000 tender. Standard City South/West locomotive spawn pools govern career
  availability; a visit does not guarantee a spawn. Optional Wardale_Brakes
  supplies the speed-dependent high brake stage; the main pack retains low stage.

## Evidence and limits

The current audio build passes **1,891 authoring checks, 47 controlled native
audio checks and 1,000 preservation checks**, each with zero failures. Reports
are in `build_out/test098_original_audio`. The audio fixture uses explicitly
constructed native components; full CCL conversion and mixer catalogue lookup
were unavailable in this Editor. See [AUDIO_098.md](docs/AUDIO_098.md).

Earlier burner-baseline evidence remains in `build_out/test098_burner`: 100
native graph/asset checks and 645 preservation checks. Its fixture covers
startup/handover, selected supply trips, resource metering, three timesteps and
a 30-minute hot balance. Those results were not rerun for the audio change;
all five compiled burner types and the simulation graph are unchanged. These
are offline checks, not a game journey or coverage of every failure mode.
[HANDOFF.md](HANDOFF.md) identifies the current installed artifacts.

Live acceptance still includes control feel/edge triggering, sound mix, failed
ignition and lockout reset, low-water/damage trips, battery exhaustion, save/load
and streaming, driving/VR, gadget fastening/wiring/charging, and installed paint
and destruction behaviour. The separate **40+ km/h crew clipping report remains
unresolved**. Radio startup leaves MAIN/manual oil setup to the player; the
Fireman Assistant is not assumed to understand this oil-burner sequence.

No aerodynamic coasting model, exhaust-water recovery or oil-separator simulation
is implemented. See [POWER_AND_PHYSICS.md](POWER_AND_PHYSICS.md) for retained
performance calibration and its limits.
