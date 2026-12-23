# Wardale Brakes (5AT) 0.1.1

Optional companion to the PROTO 5AT car pack. It adds the speed-sensitive two-stage
brake David Wardale proposed for the 5AT:

- **At or below 55 km/h:** full brake gives the pack's nominal 5.5% of weight.
- **At or above 65 km/h:** the high stage raises it to nominal 13.6% of weight.
- **Between 55 and 65 km/h:** the change blends smoothly, so it never jolts.

It applies only to the PROTO 5AT engine and its tender. Coupled wagons and coaches keep
their normal brakes. The brake handle, air system, brake heating and wheel slide are all
the game's own. The helper scales each bogie's cached native force coefficient by
1.0 to 13.6/5.5 (about 2.47), using its actual body speed. It does not compound the
multiplier each tick or apply any force with the brakes released. Native adhesion,
wheel slide, pressure propagation and temperature fade still limit the result.
The game's heat calculation uses speed and brake application, rather than the
changed force; extra high-stage heat is not modelled and no heat patch is installed.

Without this mod the 5AT works normally, with the low stage at every speed.

The settings panel in the mod manager lets you turn it off, or change the changeover
speed, the blend width and the high-stage figure.
Disabling the mod restores the cached original coefficients immediately and removes
its own physics patch. This works with both Wardale New and DVRT native variants;
the scope is the existing engine/tender parent type IDs, not the paint or livery ID.

CCL brake curves describe handle position, without a speed input. The small companion
DLL supplies the missing speed input before the native bogie calculates brake force.
It does not replace the air-brake simulation or change suspension/truck movement.

Requires: Unity Mod Manager, Custom Car Loader 3.1.9 and PROTO 5AT.
