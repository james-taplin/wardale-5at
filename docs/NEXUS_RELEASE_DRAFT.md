# Wardale 5AT — Nexus description draft

Editorial note, not public copy: drafted against vehicle 0.9.5, Wardale Brakes 0.1.1, Wardale Liveries 4K 1.0.1 and the curated 0.9.5 source ZIP. Latest in-game acceptance remains to be recorded. Deliberately expansive for James to edit; nothing has been published. These are four separate downloads. Choose source-reuse permissions separately before publication; this draft does not grant a new licence.

**Suggested short description**

David Wardale's proposed 5AT brought to Derail Valley: a streamlined, oil-fired 4-6-0 with a separate tender, animated valve gear, manual firing, superheated steam and a working cab. Two base paints included, with optional 4K liveries, Kss braking and editable source downloads.

---

**Wardale 5AT — a childhood dream, finally under steam**

The 5AT has been one of my favourite locomotives since childhood, which is a slightly odd thing to say about an engine that was never built. Something about that shape, those enormous driving wheels and the idea of a modern steam locomotive stayed with me. For years I could look at the drawings and the painting, but I couldn't climb into its cab or hear it working.

Now I can, and I'd like to share that with you.

This is my interpretation of David Wardale's proposed 5AT for Derail Valley: a streamlined, oil-fired 4-6-0 with a separate tender, a manually operated cab and performance informed by the original design calculations. The real project aimed to bring modern steam technology onto the main line; it remained an unbuilt proposal. You can read more in the [Advanced Steam Traction 5AT archive](https://advanced-steam.org/5at/).

I had never made a 3D model before this project. Much of the modelling, configuration and development was carried out with substantial help from Claude and OpenAI Codex, with me directing the project, choosing what mattered and testing it in the game. There has been a lot of iteration behind something as small as a door fitting properly or a valve doing what its label says. Seeing the running gear move and hearing the locomotive work means a great deal to me.

The available references don't describe every surface or every detail, so some parts of the model and cab are an interpretation. I've tried to keep the spirit of a modern, streamlined steam locomotive while giving you something enjoyable to operate in Derail Valley.

I'm excited to put it into other people's hands, and a little nervous too. This is a public beta, and thoughtful feedback is very welcome. I hope you'll enjoy getting to know it, whether that means carefully raising steam in the yard, finding the right cutoff on a climb, or simply walking around an engine that almost was.

**Choose your download**

| Download | Contents | Installation |
|---|---|---|
| Main vehicle pack | Complete locomotive and separate tender, working systems and two built-in 2K exterior paints: DVRT and DVRT New | Unity Mod Manager |
| Optional 4K paint pack | Four matching engine/tender finishes and a shared detailed cab | UMM; requires Skin Manager and the main pack |
| Optional Wardale Brakes / Kss companion | Speed-sensitive two-stage brake force for the 5AT engine and tender | UMM, after the main pack |
| Editable source project | Blender models, Unity project, authoring code, shaders, textures, UV templates and contributor guide | Extract to a working folder; not a UMM installation |

You only need the main vehicle download to use the locomotive. The other files are optional. The main pack contains no custom first-party runtime DLL; the Kss companion is the separate code mod that adds its braking feature.

**Requirements**

- Unity Mod Manager, configured for Derail Valley.
- [Custom Car Loader](https://www.nexusmods.com/derailvalley/mods/324).
- [DV Custom Licenses](https://github.com/WhistleWiz/dv-custom-licenses).
- Their required dependencies, including DV Language Helper.

For the optional 4K paints, also install [Skin Manager](https://www.nexusmods.com/derailvalley/mods/34). Skin Manager is not required for the two built-in paints.

The development installation used CCL 3.1.9, DV Custom Licenses 1.1.3, DV Language Helper 1.2.1 and Skin Manager 4.4.1. These are the development versions, rather than a claim that every other version is incompatible. Package metadata specifies UMM 0.27.3 or later.

Loco Ownership is optional for purchasing the set through its supported ownership workflow. Multiplayer compatibility has not been established for this release.

**Installation and updating**

1. Close Derail Valley.
2. Install and enable the dependencies through Unity Mod Manager.
3. Install the main Wardale 5AT ZIP using UMM's mod installation function. Use the ZIP itself; there is no need to unpack and re-zip it.
4. If wanted, install the optional Kss ZIP and/or 4K paint ZIP as separate mods. Install Skin Manager before using the 4K paints.
5. Check that UMM shows everything enabled and reports no missing dependencies.
6. Restart the game. In sandbox, look for **Wardale 5AT** and **Wardale 5AT Tender**.

For manual installation, extract the mod folder containing `Info.json` into `Derail Valley/Mods`. The main vehicle folder must contain both `Info.json` and `ccl_bundle`; avoid an extra enclosing directory level.

When updating, replace the previous copy of the same mod rather than keeping two versions enabled. Old UV-layout-1 5AT skins do not fit the current model. Use the current UV2 4K pack supplied on this page if you are unsure which skin version you have.

The source ZIP is for contributors. Extract it outside the game's `Mods` folder and read `START HERE.md`. It is not another vehicle installation.

**Full feature list — main pack**

*Model, motion and access*

- Custom streamlined 4-6-0 locomotive and separate tender, with usable rear gangway.
- Rounded body transitions, tapered boiler/smokebox treatment, hollow funnel geometry, high smokebox lamp and recessed front steps.
- Animated running gear and valve gear responding to wheel motion and reverser position.
- Three exterior visual levels of detail.
- Tender drawbar sleeves and moving gangway plate, with walking and item collision.
- Seven climbing routes: both cab entries, both front running-board approaches, both rear tender ladders and the internal tender ladder.
- Opening side doors, rear gangway door, sliding side windows and roof hatch over a real opening.
- Fixed door glass that moves with its door.
- Opening electrical cabinet, tender charging doors, fuel-access doors and water lids: thirteen openable panels across the set.
- Two exposed charging sockets below the locomotive cab and two tender charging connections behind doors.
- Separate exterior and cab materials, including dry interior surfaces and weather-responsive exterior finishes.

*Oil firing, steam and water*

- Oil firing using native fuel resources; approximately 8,235 litres of tender fuel and 46,000 litres of tender water.
- Working tender fuel shutoff, adjustable cab oil feed and atomiser.
- Physical combined prime/ignite button: one press fills or tops up the burner buffer and requests ignition.
- The same combined action through F4 Light Fire, without a separate Shovel action.
- Primer interlocks for MAIN, stored charge and tender supply. A powered press with the tender shut has an electrical load but cannot add fuel or ignite.
- Damper, blower, feed-pump and blowdown controls.
- Burner-linked combustion air for stationary firing alongside native steam draught.
- Sealed, animated fire-viewing window below the firing controls, without an opening firebox hatch.
- Two working water glasses calibrated to the useful operating range.
- Boiler-pressure, steam-chest-pressure, boiler-temperature, fuel-flow, fuel-quantity, speed, air-pressure and voltage instrumentation.
- Superheated steam with a configured cylinder-inlet temperature limit of 450°C and nominal 21 bar gauge working pressure.
- Native cylinder heating, condensation, wet-steam carryover and cylinder-damage risks. Superheated steam is still water: cylinder cocks and water management matter.
- Derived fuel, heat, steam-flow, mass and traction settings, with gameplay approximations where DV cannot represent the complete proposed machinery.

*Driving, braking and maintenance*

- Regulator, screw reverser/cutoff and cylinder-cock controls.
- Self-lapping train brake: intermediate positions select and hold brake-pipe pressure.
- Independent brake, brake cutout and cylinder-release control.
- Separate engine and tender parking handbrakes.
- Native adhesion, wheel slip and sanding, with a latched sander switch.
- Six serviceable oil cups following their running-gear bearings, alongside the lubrication system.
- Steam-driven compressor with its native reservoir governor.
- Visible air-brake shoe movement and native hot-brake appearance.
- Native body/mechanical damage, boiler failure, servicing and repair integration.

*Electricity, lighting and sound*

- Finite batteries with coupled charge sharing: 1 MJ on the engine and 3 MJ on the tender.
- Steam-turbine generator configured for up to 5 kW of charging when sufficient steam is available.
- MAIN breaker and LIGHTS, AUX and BUZZER branch circuits, with electrical consumption.
- Modelled cab lamp controlled by its switch and lighting circuit.
- Seven-position directional lights: rear full/dipped/markers, off, front markers/dipped/full. The opposite end displays fixed-intensity red markers.
- Four-position wipers: off, intermittent, slow and fast.
- Latching warning buzzer with half-second pulses, operated by the Bell action.
- MAIN-powered FUEL CUT warning for shut/disconnected tender supply, plus AIR ON, DYNO ON and LUBE ON status lamps.
- Native game sounds for steam operation, controls and opening parts, including switch clicks, detents, wheels and doors/hatches.
- Native enclosed-cab audio responding to doors, windows, roof hatch and damaged glass.

*Paint, damage appearance and career*

- Two included 2K exterior paints: **DVRT**, the dirty black default, and **DVRT New**, the clean blue alternative.
- Existing repaint-system integration, with moving-panel compatibility data when Skin Manager is present.
- Native sandblasted/primer and scorched damage appearances, preserving appropriate interior/instrument treatment.
- Breakable fixed cab glass and gauge covers, with native fragments and glass-break sound.
- Damaged interior/external copies and native repair/reload integration.
- One canonical engine and one tender entry in the spawner/catalogue; paints do not require duplicate vehicle variants.
- Career operating licence configured at **75,000**.
- Configured ownership/catalogue prices of **160,000** for the engine and **40,000** for the tender: **200,000** for the pair through the supported ownership workflow. Service and repair bills are additional.
- Engine/tender pairing configured in the normal City South and City West locomotive spawn pools, without guaranteed availability on each visit.

**Optional 4K paints**

The main pack already includes both base paints. The optional pack offers four more detailed working identities:

- **5AT Wardale Blue Service** — clean blue, orange lining and yellow ends.
- **5AT Wardale Blue Hard Worked** — faded, streaked and chipped blue with heavier wear.
- **5AT DVRT Black Maintained** — cared-for black with cream lining.
- **5AT DVRT Black Workhorse** — dusty, oily black with a harder working life showing through.

Each has matching engine and tender textures. A shared detailed cab preserves the instrument artwork. All 36 supplied base-map PNGs are 4096 × 4096, covering albedo, metallic/smoothness and normals. The locomotive's tiled surface-detail layers remain.

Use Skin Manager to select the matching finish on **both** vehicles. Changing the engine's skin does not mean the tender has changed too. This pack changes appearance, not power or physics.

**Optional Knorr-Bremse Kss brakes**

Wardale proposed the **Knorr-Bremse Kss air-brake system**, including speed-sensitive brake force, for the real 5AT. His reasoning appears in [the design paper](https://advanced-steam.org/wp-content/uploads/2017/07/Dave_Wardale_York_paper.pdf).

Wardale Brakes approximates its two-stage force behavior:

| Speed | Configured full-brake rail-force target |
|---|---|
| 55 km/h and below | Nominal 5.5% of vehicle weight |
| 55–65 km/h | Smooth transition |
| 65 km/h and above | Nominal 13.6% of vehicle weight |

These are rail-force percentages, not brake-shoe pressure percentages. Delivered braking still depends on air pressure, adhesion, wheel slide and native temperature fade.

The companion affects only the 5AT engine/tender. Coaches and wagons retain their own braking. It works in both directions and with either paint; the base self-lapping handle and air simulation remain. Extra force diminishes as you slow through the transition, so allow for that in your final approach.

It scales native brake force rather than recreating every Kss valve. DV's brake-heat calculation remains, so extra high-stage heat is not separately modelled. Without the companion, the main pack remains usable with its low stage at all speeds.

**Your first cold start**

For your first run, use sandbox, a fresh engine/tender pair and manual operation with the Fireman Assistant disabled.

1. **Couple the set.** Spawn both vehicles, connect them and connect the appropriate brake hoses. Confirm that the engine sees the tender's fuel and water.
2. **Secure it.** Apply parking brakes, close the regulator, centre the reverser and close blowdown. Leave the cylinder cocks open for initial movement.
3. **Check water and lubrication.** Confirm adequate boiler/tender water, replenish lubrication and service the six oil cups. Aim initially around mid-glass.
4. **Turn MAIN on.** Check the electrical supply. A fresh tender starts with its fuel master shut, so FUEL CUT should light with MAIN on.
5. **Open the tender fuel master.** FUEL CUT should go out. Set the cab atomiser fully open for a straightforward first test, admit a modest oil feed and open the damper.
6. **Press the backhead prime/ignite button once**, or use F4 Light Fire. It fills/top ups the buffer to about 3.64 litres and ignites; no separate Shovel action is needed.
7. **Watch the fire and pressure.** Confirm combustion through the window and adjust firing to build steam. A cold blower cannot provide useful steam draught. Watch the glasses and operate the feed pump as needed.
8. **Enable the auxiliaries.** Select lubrication and the steam compressor as appropriate. Run the generator when steam permits. Check actual pressure/voltage rather than relying only on ON lamps.
9. **Charge and test the brakes.** Check reservoir, pipe and cylinder readings. Release both parking handbrakes only when ready to move and after confirming air-brake response.
10. **Move gently.** Select direction and starting cutoff, open the regulator progressively and clear cylinder water before closing the cocks. Shorten cutoff as speed builds.

A closed tender shutoff cannot be overcome by repeated priming. A powered combined-button press draws electrical energy but cannot transfer fuel or ignite. A working generator may offset the draw, so the charge indication need not visibly fall. MAIN off or a flat local battery prevents operation.

The buffer is a priming aid. Maintain an established fire with oil feed and air; don't repeatedly prime to answer every pressure drop. If using radio startup, check MAIN manually afterward: the native steam startup routine does not automatically switch it on.

**The cab and F4 HUD**

Some labels are inherited from DV's native controls:

| HUD label/action | 5AT function |
|---|---|
| Dynamic Brake | Cab oil feed |
| Gearbox A / Gear A | Atomiser |
| Light Fire | Combined prime and ignition |
| Shovel | Separate legacy 0.6-litre manual charge; unnecessary for the combined start |
| Bell | Electric buzzer |
| Tender Coal / coal-labelled fuel quantity | Tender oil fuel |

The reverser readout is **control travel**, −100% to +100%, rather than literal steam-admission cutoff. Actual simulated admission is approximately 5–75%; negative travel selects reverse.

The main pressure dial reads **psi gauge**: working pressure is about **305 psi / 21 bar gauge**. Boiler temperature is not superheater temperature. The fuel-flow dial indicates nominal metering; check tank quantity too.

AIR ON, DYNO ON and LUBE ON show selected switch states, not proof of delivered air, charging or lubrication. FUEL CUT reports shut/disconnected supply; it does not report an empty tank with its valve open.

**Driving, lights and parking**

Use longer cutoff for starting, then shorten it as speed increases. Balance regulator, cutoff, oil feed and air against pressure. Reduce regulator if slipping, sand as needed, and switch the latched sander off afterward.

Keep water visible with margin for gradients. The glasses show a useful operating range, not all boiler capacity. Low water and overfilling both have consequences. Superheat does not prevent condensation in cold cylinders or wet carryover.

The light switch has OFF in the centre. Select front markers, dipped lights or full beam for forward travel; the opposite end shows red. Reverse the selection for rearward travel. DV's automatic headlight options may affect coupled ends.

Cab lighting needs MAIN/LIGHTS and the cab switch; wipers need MAIN/AUX; the buzzer needs MAIN/BUZZER. Close doors, windows and roof hatch for the enclosed-cab audio treatment.

Batteries are finite. At the configured worst-case electrical load, a fully charged coupled set holds roughly 2.3 hours of energy with the generator off; the local engine bank alone is around 40 minutes. These are energy-budget estimates, not guaranteed durations for every combination of loads. Watch voltage and use the generator when steam permits.

To park, stop and secure the set, close the regulator, centre the reverser, turn sand off and apply the appropriate handbrakes. Close oil feed/tender master, monitor residual fire, water and pressure, and switch off unwanted electrical loads. Residual heat does not disappear instantly.

**Performance and engineering**

Configured around approximately 80 tonnes engine working weight, an approximately 80-tonne fully supplied tender, 450 × 800 mm cylinders and 1.88-metre driving wheels.

Native-simulator calibration gives approximately **146 kN mean starting force**, **1,890 kW estimated drawbar power at 113 km/h**, and **2,580 kW peak indicated power at 167 km/h**. Drawbar and indicated power differ. These are results under specified conditions, not a promised train tonnage or performance on every route.

The real proposal's speed figures do not override DV's track limits. This engine still needs water, lubrication, sensible braking and attention to the line ahead.

Some machinery is represented through native game components. The feed-pump control uses injector delivery behavior, including cold operation; feedwater heating is a fixed temperature/heat credit. There is no fully simulated hotwell or exhaust-water recovery. Damage-sensitive boiler tuning is gameplay balance, not a pressure-vessel strength calculation.

**For modders and modellers**

The source download is there because I'd love people who know these tools better than I do to be able to look inside, understand how it works and help improve it.

It contains editable Blender stages, the Unity project and current generated geometry, C# authoring scripts, shaders, textures, current UV mapping, a static OBJ paint reference and separate 2K/4K templates. The contributor guide explains which file to open and how assets reach the game.

Use **Unity 2019.4.40f1** and **Blender 5.2.2** or a compatible later Blender version. Finished geometry includes Unity-generated corrections/fittings, and the current UV layout is applied after FBX import. Read `START HERE.md` before rebuilding or changing topology.

This is a clean contributor project, with old releases, backups, caches, session logs and giant bake intermediates excluded. Game assemblies are not included. Modelling, texture and implementation contributions are welcome; please get in touch so changes can be reviewed and credited properly.

**Known limitations and beta notes**

- Manual oil firing is intended. The Fireman Assistant fork used during development is not oil-aware and can repeatedly prime or move combustion controls. An assistant for coal firing should not be assumed to operate this engine correctly.
- Some HUD labels remain inherited, as explained above.
- Engine and tender paints are selected separately.
- An engine boiler explosion does not automatically trigger the tender's burnt appearance; the tender has its own native damage state.
- Handbrake-only application provides parking force but does not animate the air-driven brake shoes.
- Optional Kss braking does not add a separate high-stage heat model.
- Operator seats are currently omitted to leave clear standing/control access.
- Body damage can considerably lower the boiler pressure-failure threshold. A damaged engine in steam can fail at pressures it tolerated when healthy. This sensitivity is part of the current gameplay tuning.
- Multiplayer compatibility has not been established. Damage/repair, save/reload and optional-mod combinations remain part of beta testing.

**Feedback and credits**

For a problem report, include which downloads you installed, their versions, your game/CCL versions and other enabled mods. Say whether it was a fresh spawn or saved locomotive, whether radio startup/an assistant was used, and what happened immediately beforehand. Screenshots or clips help with geometry/control problems; `Player.log` from the affected run helps with errors.

Thanks to **David Wardale and the 5AT project** for the design and engineering; **Robin Barnes** for the concept painting used as a visual reference; **Altfuture** for Derail Valley; and the developers of **Custom Car Loader, Custom Licenses, DV Language Helper and Skin Manager** for making projects like this possible. CCL credits Katycat, Wiz and lassombra, with the original project by Freznosis; Custom Licenses credits Wiz and DV Language Helper credits Katycat.

I directed and tested the project as **James Taplin**, with substantial help from **Claude and OpenAI Codex** in modelling, authoring, debugging and documentation. I'm sharing that openly because it is part of how this locomotive came to exist, and the editable project is worth being able to examine.

Thank you for taking it for a run. For me, simply having the chance to drive the 5AT has already made the work worthwhile. I hope it finds a place in your railway too.
