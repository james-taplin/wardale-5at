# Wardale 5AT fault list (1.3)

Audit of release 1.2, 23 and 24 December 2026, against its own Unity source, the installed CCL 3.1.12, Skin
Manager 4.4.1, Custom Licenses 1.1.3 and the installed game's code. The work that answers it is 1.3.

**"Fixed" means checked outside the game, on the built mod file, with the game's own code where possible. None
of it has been played: that is James's test.** The checks are listed at the end.

## A. Stopped you playing

| # | Fault in 1.2 | Evidence | 1.3 |
|---|---|---|---|
| A1 | You could not back down any of the seven ladders, and climbing up often failed | Simulated player: cab 60 of 80 climbs, front 50 of 90, tender rear 34 of 90. Backing down worked 0 to 3 times in 9. The climbing areas were .56 to .70 m deep | Fixed. Arranged like the game's own ladders. All climbs and descents work |
| A2 | Open cab doors blocked teleporting | 310 of 1,692 aims landed on a door | Fixed |
| A3 | The main flame died when the battery ran flat | Rehearsal: fire out within seconds | Fixed. A proved flame needs only steam, oil and air |
| A4 | The fire could go out after a reload | Happened when the tender joined half a second late | Fixed |
| A6 | A save made in steam with a flat battery, or MAIN off, came back with the fire out | Reload check: failed in the build of 24 December 11:23. In 1.2 the fire was already out before the save | Fixed in test 4 |
| A5 | The battery was very small | 1,111 Wh: fans at full for 43 minutes, lights for 129 | Fixed. 10,000 Wh: 6 hours and 19 hours |

## B. Played wrongly

| # | Fault in 1.2 | 1.3 |
|---|---|---|
| B1 | Wheels and machinery had no health, so they never wore out and never needed repair | Fixed, with health in line with the game's steam locos |
| B2 | The engine and tender could be cleared away as unused | Fixed |
| B3 | None of the 41 controls had an outline for a hand coming near | Fixed |
| B4 | The damaged cab had no cubby lamp switch | Fixed |
| B5 | Handbrakes logged an error each time the vehicle loaded | Fixed |
| B6 | Exhaust was hissy and thin | New exhaust, voice B, chosen by James from samples |
| B7 | The hooter's upper note came with pull at any pressure | Now only at about full pull with 14 bar or more |
| B8 | The driver's seat was in the way | Seats moved back, the driver's down ready to use, the other folded up, nothing solid |
| B9 | Leftover helper parts were shipped inside the vehicle | Removed |

## C. Looked wrong

| # | Fault in 1.2 | 1.3 |
|---|---|---|
| C1 | Running gear passed through itself: connecting rod through the expansion link in 48 of 96 positions, combination lever through the rod in 38 and the crosshead in 35, wheels through the frame in all 96 | Fixed. New rods and valve gear on the 1.2 wheels, no clash between moving parts. The reversing shaft still sits in its bearings and the reach rod still runs through the cab front, as intended |
| C2 | Smokebox .72 m in radius against .832 m on the drawing. Bands, plugs, heaters, dome and chimney did not follow it either | Fixed. New boiler to the Wardale side view |
| C3 | The smokebox lamp's glass sat between the frames, and nothing joined the lamp to the door | Fixed. The lamp stands on a curved flange bolted to the smokebox door |
| C4 | DVRT was a flat near-black, DVRT New dull, Primer cream. Several materials had no metal or shine at all | All three repainted for engine, tender and cab |
| C5 | Paint missed the heater and front casings and the cubby knob. The cab looked the same in every paint | Fixed. All 274 engine and 50 tender surfaces change |
| C6 | Low-detail cab | New pipework, burner front, floor, framing, tools and seats. Nothing hides a control |
| C7 | Flat square bars at the cab doors | Round rails on pillars, one on each side of a door, as drawn |
| C8 | Bare plate where the drawing has the slanted pane ahead of each cab side window | Added, both sides, through the wall |
| C9 | The two bent rails on top of the tender ended in the air | They now land on the roof |
| C10 | No sandboxes, although the drawing shows four on each side under the running plate | Added, with their pipes to the rail |

### What James found in the first 1.3 test version, and what was done

James looked at the pictures of the first complete test version (24 December, 08:14) and found parts of it worse than 1.2.
He was right. Everything outside was then compared again with 1.2 from 24 fixed places, and with the side elevation laid over a
true side view.

| What James saw | Cause | Now |
|---|---|---|
| Headlight not joined to the boiler | The lamp was moved but never given a mounting | Curved, bolted flange on the smokebox door |
| "Horrible double railings" | The steam pipe the drawing shows runs close beside the handrail for its whole length, and cab doors had two bars | One handrail. The pipe now drops straight from the dome to the running plate, a deliberate departure from the drawing. One rail each side of a door |
| Pipes and lines not matching the loco | Raw copper, brass and steel on a sooty engine | All outside pipework is in the loco's own paint. Boiler bands and handrail are dull steel, as in 1.2 |
| Everything very reddish | Far too much orange rust, and a dull red line. 39 % of the engine sheet was orange-brown, against 0.5 % in 1.2 | Neutral black, grey dust, soot near the chimney; 0 % orange-brown. The line is a soft cream-grey. Blue finish: golden yellow panels again as in 1.2, orange only for the lining |
| Wants the old wheels back | They had been replaced | 1.2 wheels, with the large holes. The balance weight is set off in all three finishes; in 1.2 it could hardly be seen |
| Triangular window missing | See C8 | Added |
| Rails loose on top of the tender | See C9 | Joined |

Also found while looking: a mistake in the paint program left three out of four rows of every sheet without shading, which
showed as fine stripes and ticks; the sand pipes ran through the brake hangers; bracket and slidebar touched the cap of the leading crank pin; in two existing skins a few small new parts borrowed paint from a yellow spot (`paint/agree.py` now groups the spots that look alike in all ten known skins). All corrected.

Found in the last round, by the checks and by looking once more beside the S282:

- With the second bar at the cab doors the hidden guides beside the steps had gone too, and a climber starting at an angle slid
  off. The access check caught it (4 of 83 failed); the guides are back, unseen.
- The worn front had broad dark bars that all began at one height. Now thin and broken up, as on the S282.
- The thin oil pipes looked frayed: on the sheet they shared pixels with the boiler behind them. They now wear one calm spot of its paint.
- A change to one part could move the paint of another. `Model/patches.tsv` now holds the layout that was looked at in all three
  finishes and all ten skins; only new or changed pieces are given a place. `paint/suits.py` compares new pieces with the ten skins.

## D. Catalogue, licence and page

| # | Fault in 1.2 | 1.3 |
|---|---|---|
| D1 | White squares where the loco and licence icons belong | Fixed |
| D2 | Name and nickname overlapped. No scores, load ratings or years | Fixed. Load ratings come from pull measured in the game's simulation |
| D3 | The licence had no picture | Fixed |
| D4 | Pack author, home page and version text were wrong ("1.0-pre5") | Fixed |
| D5 | The demonstrator was called "PROTO 5AT Drivetrain" | Renamed |

## E. Reports that turned out to be something else

- **Solar Gadgets battery drain.** Solar Gadgets 1.1.0 assumes the game's usual battery unit and so bills the 5AT four times
  too much. James decided this is theirs to fix. Nothing in the 5AT was changed for it.
- **Doors and controls keeping their old paint with Skin Manager.** Skin Manager drops the paint lists of loaded parts. James
  wants this fixed in Dad's Toolbox. See `BRIEF_TOOLBOX_REPAINT.md`. Without Skin Manager everything repaints.
- **Injector.** It works. At full fire the boiler uses about 5.2 kg of water a second; fully open the injector gains, at 60
  percent the level falls slowly. This is now in the readme.
- **Licence.** The licence mod reads it, the locomotive asks for the right one, and no other installed mod uses the name.
- **Leading bogie has brake blocks only at the front of its rear axle.** Intended: the driving wheel is 28 cm behind.

## What James found on 26 December 2026, and what came to light on the way

| Fault | Cause | Now |
|---|---|---|
| Number boards sat too high on cab and tender | Places taken over from 1.2 | Low on the cab side and over the rear tender bogie |
| Blue on the ladder in the tender's cubby | The new rails borrowed paint from the tender side | Plain steel in every paint |
| Roof round the cubby in another colour | It had the cubby's colour in the 1.2 zones | Same paint as the rest of the roof |
| Dark patch where the old boards hung | They threw shade in the bake | Left out of the bake, sheets painted again |
| With Skin Manager: chipped layer on DVRT New, worn cab in DVRT New and Primer | All base themes said DVRT | Each paint names its own; looks the same with and without |

## F. Open

- **VR.** Three shaders carry corrections for headsets. Only a headset can show whether they work.
- **Starting places.** The demonstrator waits on two tracks only, CitySouth and CityWest. Left as it was.
- **Video memory.** The four shading maps take about 213 MB, as in 1.2.
- **After a reload** the regulator, reverser and fans return to rest, as in CCL's own steam locomotive template.
- **Collision** follows the new boiler, chimney and heaters. Thin pipes and some curved edges differ by up to .30 m and
  were not all judged one by one.

## The checks

All run from `tools/w13.sh`, without starting the game. Results on the test build of 24 December 2026, 11:23 (`build-1.3-test3`):

| Check | 1.2 | 1.3 test build | Record in `evidence/` |
|---|---|---|---|
| Loading, driving, paint, licence, damage, saving (`rehearse`) | Fails on A3 to A5, B1, B3, B5, D3 and paint | 117 passed, 0 failed | `rehearsal-1.3-test-2026-12-24.txt`, `rehearsal-release-1.2.txt`, `licence-damage-save-release-1.2.txt` |
| Ladders, cab, teleport, reach (`unity W13Access.Run`) | 54 passed, 29 failed | 83 passed, 0 failed | `access-1.3-test-2026-12-24.txt`, `access-release-1.2.txt` |
| Flat battery, reload without power, links, package, random driving (`W13_ONLY=Helper,Flame` and so on) | Fire lost in 15 of 15 | Test 4: all passed, 28 random drives without a fault | `fire-battery-links-1.3-test4-2026-12-24.txt` |
| Five paints with and without Skin Manager, number boards (`W13_ONLY=Helper,Paints` and `Links`) | not run; build of 25 December: 15 failed | Build of 26 December: all passed | `paints-1.3.0-2026-12-26.txt` |
| Running gear clearance, 96 positions | 10 clashes | 4 left, all bearings and openings | `gear-clearance-*.txt` |

A save made in steam by 1.2 loads in 1.3 and carries on under steam. The paint check stops part-way on 1.2, because one of
its paint lists was never filled in.
