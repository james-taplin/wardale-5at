# 0.9.8 development: electric start and steam main firing

These notes describe the 0.9.8 release candidate packaged for Nexus and local
testing. See HANDOFF.md and the release installation receipt for the installed
state. Realistic Firing compatibility is not implemented here. Automated checks
do not replace the remaining live driving and cold-start acceptance tests.

The same 0.9.8 source now includes original pressure-aware exhaust with a sharp
steam-jet undertone and a brighter single-bell hooter. These use native audio
timing, flow input and mixer routing; burner operation and loads are unchanged.
See AUDIO_098.md and HANDOFF.md for the current audio validation/install state.

## Player controls

| Control | Action |
|---|---|
| START BURNER pushbutton / native F4 Light Fire | Requests electric starter on/off. A second press resets a lockout; a further press requests a fresh purged start. |
| DRAUGHT FAN wheel / existing F4 blower axis | Electric fan speed, available from cold with MAIN, AUX and charge. |
| ATOMISING STEAM wheel / existing F4 gearbox A axis | Admits real boiler steam to the main atomiser. Consumes steam even with main fuel shut. |
| MAIN FUEL wheel / existing F4 dynamic brake axis | Main burner fuel demand, limited by available steam, air and flame permission. |
| Tender fuel master | Isolates both starting and main burner fuel. |

F4 headings for repurposed native axes retain their native names. Physical
plaques identify the 5AT functions. The obsolete Shovel slot and fuel charge are
disabled; startup no longer dumps 3.64 litres into an eight-second buffer.

Suggested start: MAIN and AUX on, tender fuel master open, damper open, fan
around 30%, press START BURNER. Allow the purge and ignition sequence to finish.
At about 3 bar gauge open ATOMISING STEAM beyond halfway, or fully for the first
test, and admit a small MAIN FUEL setting. A barely cracked steam valve cannot
permit main firing at this pressure. Keep the starter running while main feed
establishes, and allow at least ten seconds of stable firing before pressing
START BURNER again to turn the starter off. Turn on the steam dynamo once
useful steam is available.
Close ATOMISING STEAM when it is no longer needed; its steam demand is real.

## What is documented and what is interpreted

Wardale's York paper specifies diesel/gas oil, an internal-mixing steam/oil
atomiser and separate superheating of atomising steam. It proposes that steam
entrainment and gravity may avoid a main oil pump and that a controlled flame
may avoid refractory lining. Detailed combustion equipment was deferred to
specialists. The electric pressure-atomising starting burner and powered fans
are our plausible game adaptation, not recovered Wardale equipment details.
There is no heavy-oil heater, refractory heat store, or atomising-air compressor.

The starter is represented as 1 MW fuel input at 43 MJ/kg and 0.85 kg/litre:
0.02736 litres/second. Its pump/controls use 250 W and an additional 100 W during
the ignition trial. A powered denied start also draws a short attempt load.
The fan's maximum is 1,550 W with a cubic speed/load approximation. These are
explicit gameplay sizing choices. Full fan airflow uses the pack's calibrated
native combustion-air range; it is not a pressure-drop calculation for hardware.
The existing 1+3 MJ coupled batteries remain unchanged.

Atomising-steam flow is a native pressure-dependent valve approximation, up to
about 0.0774 kg/s at full admission/22 bar absolute. A 4 bar absolute minimum is
required for main firing, and effective valve pressure must exceed the native
stoker's minimum. Neither this flow nor the threshold is a manufacturer's
specification for the unbuilt 5AT nozzle. Existing cylinder inlet quality,
condensation, priming and native failure paths remain connected.

The native boiler fresh spawn is saturated near 100 C, not a 20 C cold vessel.
Startup heating is deliberately accelerated using the game's steam-startup
difficulty parameter. Fuel and battery use remain native metered quantities;
the extra startup heat is explicit time compression, not an energy-conserving
physical claim. It ends after the warm-up reaches working pressure and cannot
be recovered by merely dropping pressure during a hot stop. Ordinary hot heat
calibration remains the existing single heat path with gain one.

## Implementation boundaries

DV/CCL still owns fuel containers, bounded transfers, the small half-second
coal-equivalent computational inventory, boiler/steam physics, charge sharing,
battery consumption, exhaust draught, controls and layered sound playback.
Only the steam blower contribution is disabled; exhaust draught and whistle
steam demand remain native. Actual powered fan speed replaces the former free
air allowance. There is no separate audio runtime or Realistic Firing adapter.

The existing Wardale5ATPaints.dll also registers a small native SimComponent
before spawning. It replaces the existing oilValve definition, preserving its
oilValve/EXT_IN port, component ID and legacy val save key. It provides timed
purge/ignition/proving, fuel/power/water/damage permissions and startup gain.
CCL's periodic TickingOutput and time-of-day TimeReader do not provide this
sequence. No Harmony patches, global simulation replacement or spawn polling
are used. Full game restart is required when changing this runtime; live mod
hot reload is not supported.

The starter requires two seconds of adequate purging airflow, then a bounded
five-second ignition trial. Proof uses native firing plus positive combustion,
not a hot firebox temperature alone. Main-feed proof requires sustained main
metering before starter shutdown can leave the flame operating. Fuel/power
loss closes both branches and removes combustible virtual inventory. Residual
water/metal heat is distinct from continued fuel burning. A saved electric
start never resumes automatically; saved lockout persists. Proven hot main
operation has a bounded native-readout recovery allowance on reload.

## Validation and remaining acceptance

The preceding burner development export passed 1,891 authoring checks, 100
native-graph and visual/audio-configuration checks, 17 compiled controller-logic
checks and 645 preservation checks, all with zero failures. The later original
audio build passes 1,891 authoring, 47 controlled native audio and 1,000
preservation checks. Its simulation graph and all five compiled burner types
are unchanged; the earlier burner tests were not rerun. The audio fixture uses
explicitly constructed native components and does not claim full CCL conversion
or mixer catalogue lookup. See [AUDIO_098.md](AUDIO_098.md).

Both cab preview images were
visually inspected; the four new labels fit their plaques without control or
label overlap. The preview is not a gameplay camera or lighting acceptance test.

The isolated native startup profile uses 30% fan, open damper, full atomising
steam and 8% MAIN FUEL at 4.2 bar absolute. It proves main feed for ten seconds
before stopping the starter. Standard reached the working-pressure test
threshold of 21.8 bar absolute in 302.5 seconds, with handover at 108.5 seconds
and starter shutdown at 118.5 seconds. It consumed 10.22 litres; coupled battery
charge fell from 4 to 3.949 MJ. Comfort measured 87.1 seconds and Realistic
566.7 seconds. These figures describe this stationary test sequence, not a
guarantee for every player control setting or difficulty customization.

A separate established-hot, matched-load native test ran for 30 minutes with
the starter off. Mean boiler heat remained 11.159 MW, final pressure 21.894 bar
absolute and fuel use 819.35 litres; the native dynamo replenished both coupled
batteries with the full fan load. Startup heat assistance remained off.

Evidence is in build_out/test098_burner. Automated checks are not an in-game
acceptance claim. Before packaging, complete the live checks below:

- Listen to fan and starter in the cab and outside, including door/window
  occlusion, zero sound when unpowered and comfortable relative loudness.
- Use both the physical button and F4 Light Fire for start, stop and lockout
  reset; check the repurposed axes and plaque readability.
- Repeat startup on Standard and confirm the handover remains lit after the
  starter stops. Check oil, steam, airflow and electrical gauges during use.
- Test MAIN/AUX shutdown, battery exhaustion and tender isolation during both
  starter and main firing. Neither branch may continue metering fuel.
- Test a failed ignition, flame loss, low-water/damage trip and deliberate
  lockout reset. The five-second failed-ignition timeout and low-water/damage
  trips are implemented but not all were exercised by the automated fixture.
- Save/reload and distance-stream a hot main flame, an active starting sequence
  and a lockout. The starter must not resume automatically; lockout must persist.
- Check ordinary driving, existing lights, skins, gadgets and optional brakes.

The earlier 40+ km/h crew clipping report is unrelated and is not claimed fixed
by the burner work. Realistic Firing adapter work remains deferred.
