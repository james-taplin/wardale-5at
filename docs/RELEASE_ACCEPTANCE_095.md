# Wardale 5AT 0.9.5 release acceptance

0.9.5 built 14 October 2026; installation status is recorded in HANDOFF.md. Build/export checks and native fixtures pass; the in-game results below are still pending. Record observed results rather than treating an unchecked row as a pass.

## Targeted 0.9.5 checks

- Cold pair, MAIN on, tender master open: one physical button press fills the buffer and lights the fire. No F4 Shovel action. Repeat using F4 Light Fire.
- MAIN on, tender master shut: press with generator off, then on. No fuel transfer or ignition; an electrical demand occurs in both cases. A running generator can offset it, so the charge gauge need not visibly fall.
- Repeat with fuel already in the buffer but fire extinguished: a shut master still blocks ignition. Open it and press to top up/light.
- MAIN off, then empty batteries: the button cannot transfer fuel or ignite.
- Confirm no continued priming/load after release, normal oil feed/atomiser/startup remain usable, and fuel/water/air behavior remains as previously tested.

All five targeted live checks remain pending.

## Test setup

Use a fresh engine and tender in a disposable sandbox save. Start with the cold pair before radio startup or an assistant changes its controls. Keep the Fireman Assistant off for the manual test. Record the game version, CCL version and optional livery/brake mods used. For clear log attribution, use a test containing the 5AT without the Leader, whose last recorded run produced a separate initialization storm.

Existing saved open tender valves remain open after updating. A new pair is necessary to test the cold default; an existing pair can test the warning if you explicitly close its master.

## Paint correction first

With Skin Manager enabled, start with a fresh DVRT pair. Switch DVRT â†’ DVRT New â†’ DVRT â†’ DVRT New. Inspect both cab doors, rear door, roof hatch and tender service doors, including open positions and lower LODs. All exterior panels must match the selected finish while cab artwork stays unchanged. Repeat after walking away/returning and save/reload. Check the sand can and switching from an optional skin back to both built-in finishes. The spawn catalogue must still have just the engine and tender.

With Skin Manager disabled on a separate fresh game launch, verify native CCL dirty/clean repainting still covers those panels. This checks the pack without the optional integration.

## First session

| Test | Action and expected result | Result |
|---|---|---|
| Cold ceiling | Enter the untouched cab with MAIN off. No yellow/orange ceiling glow. Leave and return once; it remains dark. | Pending |
| MAIN only | Turn on MAIN, leaving the tender master shut and cab-light switch off. FUEL CUT glows red; the ceiling remains dark. | Pending |
| Fuel warning | Open the tender master: FUEL CUT goes out. Close it: red returns. Switch MAIN off: warning goes out. Re-enable MAIN with master shut: red returns. | Pending |
| Cab-light gates | With MAIN and LIGHTS powered, cab switch on lights the cab and off darkens it. Leave the cab switch on and turn MAIN off: dark. Walk away far enough for interior streaming, return, and check it stays dark. Restore power: switch-on lighting returns. | Pending |
| Valve housings | Inspect both sides. One upper housing per side; a clear spindle entry rather than two overlapping caps. During slow forward/reverse movement, the spindle enters without clipping. Watch as distance changes the LOD; no duplicate casing reappears. | Pending |
| Controls and startup | Start as usual, test regulator/cutoff/oil feed/atomiser/lubricator, and move each through useful ranges by grab and F4. Whistle can be trilled; switches click cleanly. Check radio startup separately, including manual MAIN. | Pending |
| Normal drive | Drive a short loaded trip, including acceleration, coasting, a grade, ordinary self-lapping/independent braking and a restart after standing. Water, pressure, firing and air remain controllable; no lost controls, unexplained air collapse or repeated exceptions. | Pending |

If one of these fails, record the exact breaker/valve state, vehicle IDs, time and whether the pair was fresh or saved. Capture a screenshot and keep Player.log, perf and DVState logs from that run. Do not move straight to destructive testing with an unresolved control or lighting failure.

## Release checks

| Test | Action and expected result | Result |
|---|---|---|
| Directional lamps | Sweep all seven positions: rear full/dipped/markers, off, front markers/dipped/full. Selected end follows the level; the opposite end shows one red intensity; centre is off. Verify at night from outside. | Pending |
| Electrical loads | Check cab light, all wiper modes and buzzer with the required power/branch breakers. Turn the buzzer off after testing. Check generator/voltage behavior once steam is available. | Pending |
| Cab and access | Open/close doors, side windows, roof and service access. Glass travels correctly, closed seams fit, and controls remain reachable. Climb both cab entries, tender ladder and front running-board access. | Pending |
| Weather and distance | In rain, cab interior remains appropriately matte while exterior bodywork responds to wetness. Walk around both sides/ends and away through LOD distances: no floating parts, obvious seams or missing body sections. | Pending |
| Paint and sand can | Repaint clean blue and dirty black, then use the sand can. Primer covers intended exterior areas while printed instruments/interior artwork remain. Repeat with a separate optional skin if it will be advertised as supported. | Pending |
| Save and streaming | Save/reload with master open, then with it shut; valve and warning remain consistent. Repeat with cab light switched on and MAIN off. Leave/return after interior streaming; no glow or missing controls. | Pending |
| Service and brakes | Refill the supported resources and all six oil cups. Test train brake, independent brake, cylinder release, cutout and both parking handbrakes. Note whether Wardale Brakes is enabled; its high-speed force stage needs its own test. | Pending |
| Damage and repair | In the disposable save, cause an engine boiler explosion. Confirm scorched appearance, missing fixed glass/gauge covers and no revived fire/lamp glow. Leave/return, save/reload while damaged, then repair: normal appearance, controls, gauges and lighting return. Do not expect the tender to scorch automatically from the engine explosion. | Pending |
| Sound and performance | Listen to controls/doors, whistle, exhaust and auxiliaries during normal play. No conspicuous silent controls, stuck loops or harsh level jumps. Note persistent stutter/FPS changes at realistic settings; compare repeatable conditions rather than claiming a universal FPS target. | Pending |
| Career and public package | In a separate career test, check licence, prices and normal ownership flow if advertised. Check the final public archive on a clean mod installation: only one engine and tender entry; dependencies and included guide suffice to operate it. | Pending |

## Ready to publish

The cold-state, control and save/streaming tests must pass, with no unexplained repeated 5AT errors. Finish damage/repair and paint checks before advertising those features as accepted. Record any remaining cosmetic issue or compatibility limit in the release notes. Update the Nexus draft from the results and inspect the final archive before uploading.

## Results record

Date and tester:

Game and CCL versions:

Optional mods used:

Passed tests:

Failures with reproduction steps and evidence:

Accepted limitations for the public beta:
