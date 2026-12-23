# 5AT steam auxiliaries and electrical system

Current source: **0.9.8**, updated 18 October 2026. Installation is a separate
operation; [HANDOFF.md](HANDOFF.md) and its receipt identify the installed build.
There is no final 0.9.8 release ZIP or Realistic Firing adapter. This document
replaces the old checkpoint journal; exact originals are retained in
[docs/history/pre098-20261018](docs/history/pre098-20261018/).

## Design basis and implementation boundary

The 0.9.8 original exhaust and brighter single-bell hooter use native audio
playback. The existing pack DLL performs a bounded ordinary-bank substitution
on the already imported native exhaust reader, preserving its wet/ash systems.
It adds no sound playback loop, electrical load or steam-consumption path.
Detailed sound and pitch boundaries: [AUDIO_098.md](docs/AUDIO_098.md).

Wardale's York paper documents steam-turbine generation and a diesel/gas-oil
steam atomiser. The 5AT specification describes a reciprocating steam compressor
and auxiliary-exhaust return through a hotwell/oil separator. Local references
are `reference/Wardale_York_text.txt` and `reference/Dave_Wardale_York_paper.pdf`.
The mod's 72 V arrangement, battery capacities, 5 kW turbine, compressor ratings,
branch circuits, electric starting burner and fans are engineering/gameplay
interpretations, not recovered equipment specifications.

DV/CCL owns fuel and charge containers, coupling/sharing, bounded transfers,
battery voltage/trips, steam consumption and sound playback. The existing
`Wardale5ATPaints.dll` now also installs a small native burner SimComponent before
spawning. It sequences purge/ignition/proving and supplies safety permissions;
it does not add another battery ledger, independent update clock, Harmony patch
or spawn polling. Full restart is required after replacing the runtime.

## Burner and draught circuits

See [docs/BURNER_098.md](docs/BURNER_098.md) for the authoritative procedure.
**START BURNER** toggles the electrically powered starter; **DRAUGHT FAN** uses
the former blower axis. Both require MAIN, AUX and available charge. The tender
master isolates both starter and main fuel. **ATOMISING STEAM** operates a
mechanical steam-valve approximation and consumes steam even with fuel shut.
A lit fire window alone does not prove that main feed can sustain handover.

| Added consumer | Native electrical demand |
|---|---:|
| Draught fan at actual speed fraction s | 1,500 s^3 + 50 s W; maximum 1,550 W |
| Starter pump/control during purge and operation | 250 W |
| Ignition trial addition | 100 W |
| Powered denied start attempt | Short 350 W request, no fuel admission |

Fan and starter loops use actual operating-state signals, native layered audio,
Engine mixer routing and spatial falloff. They add no audio runtime. The small
half-second firebox inventory is a computational combustion buffer, not a
3.64-litre starting charge. F4 Shovel is disabled; F4 Light Fire operates the
same starter request as the physical button.

## Steam air compressor

AIR is native mechanical steam admission, independent of MAIN and every electrical
branch. Native compressor sound, governor, damage and brake-system demand remain.

- Main reservoir: 1,000 L. Governor starts below 7.3 bar gauge and stops at 8.
- Nominal maximum: 20 bar-L/s, equivalent to 1,200 L/min free air near 1 bar;
  maximum steam demand 0.12 kg/s at 22 bar absolute boiler pressure.
- Native boiler-pressure response reduces low-pressure production. Reservoir
  backpressure tapers delivery from full at 7 bar absolute to 20% at 9.
  In the governing band the actual output is 9.6 down to 4 bar-L/s and steam
  demand 0.0576 down to 0.024 kg/s; nominal maximum is not sustained there.
- Native smoothing is zero; no useful production continues after AIR/steam loss.

The retained sizing assumes approximately 8.7 kW shaft demand at the nominal
maximum, allowing 70% air-end efficiency. It is not a manufacturer curve. The
historical native bench measured 110.5 s refill from 7.29 to 8 bar gauge with no
braking demand. A separate 30-minute braking scenario consumed 31.465 kg steam
for 5,244.16 bar-L and six governor starts. These are retained calibration records,
not a new 0.9.8 gameplay test or universal duty-cycle prediction.

## Generator, storage and protection

GENERATOR is on/off steam admission. Above 2 bar absolute the native dynamo's
operating signal enables a bounded 0.005 MJ/s (5 kW) charge transfer and consumes
0.1 kg/s steam. Charging is upstream of MAIN and independent of locomotive speed.
The transfer adds no second steam debit. At full storage the turbine still uses
steam while selected; there is no demand-following turbine governor.

Storage is initially full: **1 MJ engine + 3 MJ tender**, equivalent to about
3.9 + 11.6 Ah at nominal 72 V. Native battery voltage derives from 36 lead-acid
cells, actual load and charge. Exhausted storage/unsustainable load trips MAIN;
reset is deliberate. The voltmeter reads switched locomotive voltage, not total
coupled state of charge. Resource sharing remains 0.02..0.10 MJ/s from the rear
engine connection to the tender front. External service charging is retained.

## Branches and retained loads

| Circuit/control | Supply and action |
|---|---|
| LIGHTS | MAIN AND LIGHTS: directional lamps and 30 W cab lamp |
| AUX | MAIN AND AUX: wipers up to 90 W, 15 W instrument/control allowance, new fan and starter |
| BUZZER | MAIN AND BUZZER: latching buzzer, 80 W while selected |
| FUEL CUT | MAIN only: 0.5 W when tender master is shut/disconnected |
| AIR | Mechanical steam admission; no battery load |
| GENERATOR | Mechanical steam admission; charging upstream of MAIN |

The RESERVED fifth fuse remains unconnected to preserve indexed save layout.
The cabinet's legacy `ctl_fuse_compressor` mesh name does not make AIR electric;
that position operates AUX. AIR ON, DYNO ON and LUBE ON lamps indicate selected
control state, not proved production, healthy supplies or available steam.

One saved seven-position selector controls rear full/dipped/markers, centre off,
front markers/dipped/full. The opposite end shows fixed red; tender lighting
requires its coupling supply. Buzzer audio pulses 0.5 s on/off while its selected
80 W ledger allowance remains continuous. Native enclosed-cab audio follows
openings and broken windows. Radio steam startup does not turn MAIN on.

Retained baseline loads below exclude the new fan/starter and a lit FUEL CUT:

| Coupled state | Sustained baseline demand |
|---|---:|
| Day markers / opposite red, no cab lamp or wipers | 93.125 W |
| Forward full / rear red, controls only | 280.625 W |
| Above plus cab lamp | 310.625 W |
| Above plus fast wipers | 400.625 W |
| Above plus buzzer selected | 480.625 W |
| MAIN open | 0 W |

Add the burner/fan demand from the first table. For example, all listed baseline
loads plus full fan use about **2.031 kW**, leaving about **2.969 kW** of nominal
5 kW generation for charging. A simultaneous ignition trial brings that load to
about 2.381 kW. Four MJ storage at the 2.031 kW example lasts roughly 33 minutes
without generation, before native voltage/difficulty effects; the old multi-hour
baseline-only endurance is not a fan-on endurance claim. Actual demand depends
on selected loads. Native difficulty/resource modifiers remain active.

Gadgets use supported native power integration: locomotive MAIN; tender lighting
supply. Individual gadget wattages are not separately added to this pack's custom
load allowance. Do not treat the tables as a fully metered gadget energy budget.

## Steam, feedwater and recovery

Retained reference demand is 16,200 kg/h for cylinders, plus 360 kg/h while the
turbine is selected and 86.4..207.36 kg/h for the compressor in its governing
band. Whistle and **new explicitly metered atomising steam** are additional.
Atomising flow reaches approximately 0.0774 kg/s (279 kg/h) at full valve and
22 bar absolute, independent of whether fuel is open. The electric fan adds no
steam-blower debit; native exhaust draught and whistle demand remain connected.

Feedwater input remains 120 C: a gameplay heat credit for auxiliary-exhaust
recovery, compared with Wardale's 105 C design calculation. There is **no water
return**, hotwell inventory, oil separator or fuel heater. Auxiliary exhaust is
lost. A rejected per-tick native float refill created more stored water than
exhaust consumed at small timesteps; it must not be revived as a working feature.
Any future return needs conservative accumulated transfer and capacity/save/
coupling validation. This is a limit of the tested approach, not proof that all
native approaches are impossible.

## Evidence and remaining acceptance

The current audio build has **1,891/0 authoring, 47/0 controlled native audio
and 1,000/0 preservation** checks in `build_out/test098_original_audio`.
The audio fixture constructs native components explicitly; full CCL conversion
and mixer catalogue lookup were unavailable in this Editor. See
[AUDIO_098.md](docs/AUDIO_098.md) for that validation boundary.

The preceding burner baseline has **100/0 native graph/asset and 645/0
preservation** checks in `build_out/test098_burner`. The audio build preserves
all five compiled burner types and the simulation graph; these burner tests
were not rerun for the audio change. The baseline's 30-minute hot scenario
holds about 21.894 bar absolute, preserves the approximately 11.16 MW hot boiler
heat calibration and restores the coupled banks to 4 MJ with full fan and dynamo.
Earlier auxiliary measurements above retain their original evidence identity;
they have not been relabelled as new 0.9.8 runs.

Live checks remain for cold/hot starting, ignition failure/reset, low-water and
damage trips, AUX/MAIN and battery exhaustion, coupling/external charging, native
save/reload/streaming, sound balance, gadget power and real driving/VR. Native
fixtures and renders do not establish full game import/lifecycle acceptance.
The separate 40+ km/h crew clipping report remains unresolved.
