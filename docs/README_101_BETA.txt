WARDALE 5AT 1.0.1-beta

INSTALL
Close Derail Valley and install this ZIP directly through Unity Mod Manager.
Requires Custom Car Loader and Custom Licenses. Skin Manager is optional.
Keep the included DLL and BuiltinPaints folder. Both 2K base paints are included;
remove the obsolete separate Builtin Paints companion if it is still installed.
Fully restart the game after installation. Do not hot-reload the mod.
The separate Kss brake mod and external 4K paints remain optional.

QUICK START FROM COLD
Keep the locomotive secured while raising steam. Check that boiler water
is visible in the glasses and that the tender has water and fuel.
The images in Startup Visual Guide are ordered a through i by their
printed steps. Use the additional checks below alongside those images.
1. Turn MAIN on (the red isolator on the rear cabinet; it is the only electrical
   switch). Check battery supply and boiler water. Open the tender FUEL MASTER
   and the DAMPER. The FUEL CUT lamp goes out with the master open and MAIN on.
2. Set BLOWER FANS around 50 percent as a starting point. Make sure
   DAMPER is open and BLOWDOWN is closed. Press BURNER once. A contactor clack accepts
   the start and the priming motor runs during purge. Ignition ticks and a blue
   flash mark the ignition trial; a short flame-catch whoosh marks proved firing,
   followed by a steady burning sound and blue-yellow flicker. Pressing BURNER
   again during starting cancels the sequence with a shutdown clunk.
3. At about 3 bar gauge, open ATOMISER fully for an initial test and set OIL FEED
   until the fuel-flow dial reads about 10 L/min for initial steam raising.
   Adjust this starting setting as needed. The electric starter and main are
   separate supplies; OIL FEED adjusts the main burner, not the starter.
4. After at least ten seconds of stable main firing, press BURNER again to stop
   the electric starter (a heavy clunk). Confirm the fire stays lit. Open the
   DYNAMO valve when steam permits. Fans and the starter draw battery power.
5. Open the COMPRESSOR and LUBRICATOR valves on the top manifold. Adjust OIL FEED,
   ATOMISER, DAMPER and BLOWER FANS for the load. Use INJECTOR to replenish boiler
   water from the tender. Close BLOWDOWN unless deliberately blowing down.
6. Close ATOMISER when it is not needed: an open valve consumes steam even when
   oil feed is closed. Close the tender FUEL MASTER to isolate both burners.

If the fan is off or the tender master is closed, BURNER makes a bounded ten
second electrical attempt, drawing power without admitting fuel. Fix the cause
before trying again. Once main firing is proved, switching the fans off stops
the electric starter and permits a small main fire with the damper open and
adequate atomiser steam. Large firing rates still need sufficient draught.
Closing both fans and damper extinguishes the oil flame promptly. Reopening
air does not relight it. Close OIL FEED and ATOMISER for deliberate shutdown;
close the tender FUEL MASTER for complete fuel isolation.

At a lockout, fix the cause first. One BURNER press resets the lockout; a second
requests a fresh start. An interrupted saved electric start does not auto-resume.
Pressure build-up takes several minutes and varies substantially with oil feed,
difficulty and operation. Do not leave a hot boiler with low water.

BEFORE MOVING
At about 45 psi (3 bar gauge), the atomiser handover can begin. This is
not full working pressure. Enable steam auxiliaries as steam permits;
confirm actual air pressure and charging rather than only the ON lamps.
Train brakes must be CUT IN: brake cutout OFF means CUT IN. Allow the
brake pipe to charge with the train-brake control released, then check
that brakes release. Release the handbrake when ready to move.
Open cylinder cocks for the initial movement while clearing condensation,
then close them once the cylinders have cleared. Monitor boiler water
and use INJECTOR as needed. Keep BLOWDOWN closed unless deliberately used.

WHAT THE CONTROLS AND GAUGES MEAN
Every control carries a plate naming it. INJECTOR is boiler water feed, not fuel.
The two vertical water glasses show boiler water using the native DV liquid
glass material with the existing calibrated level range. TENDER FUEL is the fuel
percentage dial. Steam pressure dial numbers are psi (300 psi is about 21 bar).
OIL FEED meters the main burner. ATOMISER admits its atomising steam. BURNER
starts/stops the electric starting sequence. BLOWER FANS are electric and work
from cold with MAIN on. DAMPER sets the combustion-air opening. COMPRESSOR,
LUBRICATOR and DYNAMO are steam valves on the top manifold (on/off). HEADLIGHTS,
CAB LIGHT, BUZZER and WIPERS are on the driver's side wall panel and need MAIN.
The blue button on the brake pedestal is BRAKE RELEASE. SANDER is the striped foot pedal; its label is on the floor behind it.
The buzzer is a manually selected warning signal, not an automatic fault alarm.
Normally leave BUZZER off; use it when a warning signal is wanted.

NATIVE F4 HEADINGS
Some standard F4 headings keep their original game names:
Light Fire = BURNER; Blower = BLOWER FANS; Gearbox A = ATOMISER;
Dynamic Brake = OIL FEED; Injector = INJECTOR; Damper = DAMPER.
The obsolete Shovel action is disabled. Physical cab plates show actual uses.

SERVICING
Put the vehicle requiring service inside the service bay. Water and diesel
storage are on the TENDER, so position the tender in the bay for these supplies.
Use the tender rear-deck water filler under its opening lids with the water
crane. Use the tender diesel-hose sockets for fuel. Use the native charging
sockets below either cab side or behind the tender battery doors for charging.
Hose attachment and bay detection are separate: check the station display too.
The locomotive has a sand container served through the native station system.

CHANGES FROM 1.0-beta TO 1.0.1-beta
restrained geometry ambient occlusion throughout the cab body tender and running gear
brake levers no longer obstruct each other at full travel
larger grab areas across both brake levers
reduced green indicator glare with fuel cut unchanged
sander label moved to the floor behind the pedal
worn black and white striped sander pedal

EARLIER 1.0-beta CHANGES RETAINED
Native DV water glasses with clear tubes and rebuilt protective enclosures
Main fire may continue at low feed with fans off and the damper open
Failed starts without fan or fuel make a bounded electrical attempt without fuel
Closing all combustion air now promptly extinguishes the oil flame
Native service detection on both vehicles and tender water-filling target
Clearer cab captions including the previously unlabelled low controls
Separate mechanical start, priming, ignition, flame-catch, burning and stop sounds
Louder full-pull hooter with a smooth top harmonic and pressure-driven lower pitch
Lighter and faster physical whistle with spring return to zero
More audible low fan settings with unchanged maximum gain and original sample
Retained recorded-source exhaust with sharper hiss
Retained native wet-cylinder/ash audio, pressure banks and wheel-linked timing
Existing cab/ladder ownership and spring-return keyboard whistle corrections

AUDIO AND BETA FEEDBACK
The hooter is a single-note 450 Hz interpretation. Pitch gently falls with actual
boiler pressure towards 423 Hz near zero gauge pressure; available steam still
limits flow and silences it at zero. A quiet second harmonic emerges over the
last 15 percent of pull. This is not a measured 5AT whistle.
Exhaust uses twelve distinct recorded releases with added jet texture and
continuous spectrum-derived running beds. See AUDIO_CREDITS.txt for provenance.
The fan sample is unchanged; pre4 low-speed volume/pitch response is retained
and its maximum gain is unchanged. Burner sound stages use new first-party
samples. No added baked reverb.

Please test both water glasses from empty to full and from outside the cab, then
failed starts without fan or fuel, fan-off main firing, all-air-closed flame-out,
and deliberate fuel isolation. Check water/diesel/charging transactions and main
burner handover. Check labels at normal cab viewing distance; physical/F4
controls; lights; both paints; save/reload; and water feed with blowdown closed.
Listen from inside/outside at low, medium and high speeds, with short and held
whistle calls. Check keyboard whistle returns to zero, F4 remains available
throughout the cab, and walking near closed doors/windows at speed remains safe.
Automated asset/native checks do not establish those live-game results.
Realistic Firing compatibility is not included.

