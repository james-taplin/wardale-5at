# 5AT power and physics — current implementation

Updated 18 October 2026 for **0.9.8 source and its local development candidate**.
Actual installation status is recorded in [HANDOFF.md](HANDOFF.md) and the latest
receipt. No final 0.9.8 ZIP or Realistic Firing adapter is part of this work.
The original checkpoint journal is archived in
[docs/history/pre098-20261018](docs/history/pre098-20261018/).

This is a calibrated game approximation of an unbuilt locomotive. Retained
propulsion and hot-boiler calibration is distinct from the new, deliberately
accelerated cold-start gameplay. [docs/BURNER_098.md](docs/BURNER_098.md) is the
authoritative description of the current burner controls, sequence and safety
boundaries; old pulse-primer instructions are superseded.

## Design targets and assumptions

Principal reference: Dave Wardale, *The Design of the Proposed 5AT*, York 2006,
retained as `reference/Dave_Wardale_York_paper.pdf` and searchable
`reference/Wardale_York_text.txt`. These are predictions, not measured output
from a completed locomotive.

| Quantity | Design reference |
|---|---:|
| Engine working / adhesive mass | 80 / 60 t |
| Driving wheels / powered axles | 1,880 mm / three |
| Tender water / diesel-gas oil | 46 / about 7 t |
| Tender full / average working mass | 80 / 62.2 t |
| Normal working / first safety lift | 21 / 21.3 bar gauge |
| Cylinders / piston and tail rods | Two, 450 x 800 mm / 90 mm |
| Maximum cutoff | 75% |
| Nominal starting effort | 146 kN at wheel rim |
| At 113 km/h | 2,380 kW indicated; 1,890 kW drawbar |
| Peak indicated power | 2,580 kW at 167 km/h |
| Design cutoff at 113 km/h | 25.5% |
| Cylinder inlet temperature | 450 C |
| Cylinder / total steam production | 16,200 / 17,000 kg/h |
| Feedwater reference | 105 C; pack uses 120 C heat credit |
| Boiler/superheater efficiency | 82% |
| Indicated thermal efficiency at 113 km/h | 14.3% |
| Continuous operating / design speed | 180 / 200 km/h |

These values are in York sections 7, 11, 15, 17 and 25. Diesel lower heating value
is assumed **43 MJ/kg** and native fuel density **0.85 kg/L**. They are representative
fuel properties, not a particular fuel assay. Do not replace lower heating value
with gross heating value in the efficiency calculation.

## Mass, adhesion and brakes

Native vehicle mass includes supplies. The current engine dry setting is
`80000 - 5000 - 600 - 90 - BurnerBufferKg`, approximately **74,309.74 kg**.
With 5,000 kg boiler water, the enlarged 900 kg sand fill, 90 kg lubricating oil
and the maximum 0.260 kg computational buffer, reference working mass is **80.3 t**.
The original 600 kg sand case remains the 80 t propulsion calibration baseline.
Charge has zero native resource mass; electrical hardware is included in dry mass.
The assumed 5 t boiler inventory is not a recovered manufacturing dimension.

Tender mass is 27 t tare plus 46 t water and 7 t diesel, giving 80 t full and
about 62.33 t at two-thirds supplies. The published comparison uses Wardale's
rounded 62.2 t working tender. Supplies are counted once.

DV divides adhesion weight uniformly over five axles, so three powered axles
would otherwise give 48 t from an 80 t engine. The coefficient **0.31006** corrects
that native distribution to the intended approximately 146 kN reference effort.
It retains native weather, sanding, adhesion limits and wheel slip; it does not
create separately modelled 20 t/10 t axle loads. Rolling resistance 0.002 combines
with the native half-mass bogies to give 0.001 times weight on straight unstressed
track: about 1.395 kN for the 142.2 t comparison pair.

The main pack uses **5.5% of current weight** as full native brake force. Tender
force consequently changes with supplies. Native pressure, handbrake force,
adhesion, brake temperature and fade remain. The self-lapping train valve has
11 physical positions: release selects 5 bar gauge pipe pressure; full service
3.5 bar; intermediate positions select and hold intermediate pressures. There is
no manual lap position or emergency-dump detent on this control.

The optional, separate **Wardale_Brakes 0.1.1** supplies the speed stage: multiplier
1 below 55 km/h, 13.6/5.5 above 65 km/h, smoothstep between, using actual speed in
either direction. It changes only cached native force for the two 5AT parent IDs;
native brakingFactor, slip and fade still apply. Additional high-stage heat is
not modelled by explicit gameplay choice. Do not confuse Wardale's shoe-force
percentages with rail braking force. This helper is separate from the integrated
paint/burner DLL; installation of that optional mod is not assumed here.

## Cylinders and power envelope

The native solver has no separate rod-area deduction, so equivalent bore is
`sqrt(0.450^2 - 0.090^2) = 0.440908 m`, with 0.8 m stroke and two cylinders.
Visible geometry remains 450 mm. Native cutoff spans 5-75%; neutral stays neutral.

DV/CCL supports superheated steam. The inlet-temperature path rises from boiler
temperature to a maximum **450 C**, affecting expansion and cylinder-wall heating.
`boiler.OUTLET_STEAM_QUALITY` still supplies intake quality. Condensation on cold
walls, wet carry-over/priming, cylinder-cock drainage and water damage remain;
superheat does not force quality to one or make cylinders immune to water.

The solver still uses saturated-steam density in chest/valve mass calculations.
The **1,000 L numerical chest** and **12 kg/s valve-flow bound** are calibration
parameters, not physical chest dimensions or rated fuel/steam use. The retained
arithmetic graph therefore:

1. Scales mean starting torque by 146/152.00145, retaining native crank pulses.
   A 170 kN numerical guard accommodates pulses; 146 kN is a mean target.
2. Bounds indicated power at 2,380 kW through 113 km/h, rising to 2,580 kW at
   167 km/h and held there. Intermediate values are interpolation, not new evidence.
3. Corrects high-speed admission to reach the peak within the same approximately
   4.5 kg/s cylinder budget. Using 25.5% cutoff at 167 is a calibration choice;
   Wardale specifies that cutoff at 113 km/h.
4. Applies a rail-output factor declining to **0.812516** at 113 km/h, then held:
   `(1890 kW + 43.79 kW native rolling loss) / 2380 kW`. This is an inferred loss
   allowance, not a measured transmission curve or aerodynamic coasting model.
5. Corrects boiler cylinder debit by **4.5/6.11968422 = 0.73533**, once. Native
   exhaust/chuff presentation retains the solver's original scale.

Regulator, reverser, steam conditions, damage and lubrication still govern native
output. Large cutoff at speed can waste steam against the power bound; closed
regulator or atmospheric boiler does not create useful force. The earlier native
sweep produced 1,890.03 kW estimated drawbar at 113 km/h and 2,579.92 kW indicated
at 167; these retained benchmarks are not a new 0.9.8 driving result. No hard speed
lock or promise of safe DV track speed is implied.

## Main burner, starter and thermal accounting

Rated fuel input is `2.380 MW / 0.143 = 16.643 MW`, approximately **0.455 L/s**,
**1,639 L/h** of diesel. Native firebox energy is 32 MJ per equivalent kg, so the
fuel conversion remains `32 / (43 x 0.85) = 0.87551 L/equivalent kg`.

Current firebox inventory is a **half-second**, approximately **0.260 kg** numerical
buffer; combustion smoothing is 0.1 s. It represents response within a coal-based
component, not an oil pool. The former eight-second inventory, full-buffer primer
and abstract pressure-free main atomiser are superseded. Native metering controls
both branches, with hard fuel-availability masks preventing residual admission
after isolation. The controller removes combustible inventory on full shutdown.

The electric starting burner supplies **1 MW fuel input**, consuming approximately
0.02736 L/s with the stated fuel assumptions. The main burner requires at least
**4 bar absolute**, quality at least 0.9, and effective valve pressure above
2 bar absolute. At 3 bar gauge this needs more than half steam-wheel admission;
full admission is recommended for initial testing. Sustained metered main feed
must establish before stopping the starter. The pressure-dependent atomising
valve consumes up to about **0.0774 kg/s** at full opening/22 bar absolute, even
with fuel closed. This is a sizing approximation, not a nozzle specification.

Actual powered fan speed now supplies the calibrated combustion-air branch,
limited by the retained damper factor. The greater of fan draught and native
exhaust draught feeds combustion; they are not added twice. Main fuel permission
is limited by available air. The old free burner-air allowance is superseded.
Only native steam-blower consumption is removed; whistle and engine exhaust
remain connected. Fan/pump power is debited from the native electrical system.

At full hot fire, 82% absorption gives about 13.647 MW to boiler plus superheater.
The retained **0.81766523** fraction sends about **11.16 MW** to the native saturated
boiler; the remainder represents superheating/omitted paths and is not available
again to boil water. It was derived from 17,000 kg/h evaporation at 22 bar absolute
and 105 C feedwater plus shell loss, using native steam tables. Native part-load
efficiency remains. The 120 C feedwater setting is a deliberate gameplay credit
for auxiliary exhaust heat, about 2.9% more steam per boiler heat than that original
105 C reference. There is no condensate mass return or separate hotwell model.

Startup heat alone is deliberately accelerated by the game's difficulty parameter,
stationary-speed gate and pressure fade. Standard native startup measured **302.5 s**
to 21.8 bar absolute, with handover at 108.5 s, starter off at 118.5 s and 10.2205 L
fuel consumed. Comfort/Realistic settings measured 87.1/566.7 s in the same fixture.
The gain stops after warm-up and is not restored merely by dropping hot pressure.
These are gameplay timings: native spawn is near saturated 100 C, with no separately
simulated ambient steel heating or warming stress. Extra startup heat is explicit
time compression, not an energy-conserving real cold-start calculation.

## Boiler and failure model

Lumped boiler dimensions remain 1.7 m diameter, 5.5 m length, **7,500 L net vessel
volume** and approximately 5,000 kg initial water. These are simulation assumptions,
not external casing dimensions. Thermal insulance is 2 m2 K/W. Native normal
pressure is **22 bar absolute**, first safety lift 22.3, reseat 22.0, slop 0.1;
maximum vent 6 kg/s, feed 7.083 kg/s, blowdown 10 kg/s. Resource difficulty remains
active. Cab gauges show gauge pressure, while technical fixture values are absolute.
Both water glasses span their full 440 mm and read the same native level as F4.

Body damage lowers the explosion-pressure multiplier: health
0/.25/.50/.75/.90/1 maps to .08/.30/.60/.92/1.10/1.25 of the 22.3 bar safety setting.
Thus full-health limit is 27.875 bar absolute and 75%-health limit about 20.5.
This is a gameplay balance, not pressure-vessel strength analysis. Native crown-sheet
failure remains; the new burner also isolates fuel below its actual crown-level
permission or on boiler breakage. Difficulty can disable native failures.

## Auxiliaries, evidence and limits

[HYBRID_ELECTRICS.md](HYBRID_ELECTRICS.md) defines the retained steam compressor,
5 kW/0.1 kg/s turbine, finite 1+3 MJ batteries and new fan/starter load. No exhaust
water return, oil separator, heavy-oil heating, refractory heat store or separate
aerodynamic coasting model is implemented. Do not allocate all the design's
800 kg/h steam-production gap to the compressor/generator: atomisation and whistle
are additional consumers.

Current candidate evidence in `build_out/test098_burner`: **1,891/0 authoring,
100/0 native graph/assets, 645/0 preservation**. The final 30-minute hot fixture
retains approximately **11.159 MW** mean boiler heat, ends at **21.894 bar absolute**
and approximately **5,000.018 kg** water, consumes **819.352 L** fuel and keeps the
coupled banks at 4 MJ with generator and full fan. This is an imposed-load native
graph with matched feedwater, not an automatic firing/feed feature or game journey.
Retained older propulsion/auxiliary records remain in the archive and their named
build outputs; they have not been relabelled as newly rerun suites.

Remaining live acceptance includes startup/control edge triggering and sounds,
failed ignition/lockout reset, water/damage trips, power loss/depletion, pressure
under load, weather/adhesion, braking distance, grades/curves, actual gadget use,
save/reload/streaming and frame time/VR. The separate 40+ km/h crew clipping report
remains unresolved. Do not describe offline checks or installation as a successful
drive, and do not regenerate/reunwrap the model merely to validate these changes.
