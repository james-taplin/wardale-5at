# Wardale 5AT — current handover

## 26 December 2026 — all five of the game's paints, number boards moved; 1.3.0 held open

- **Asked by James:** fill the game's five paint slots, move the number boards of engine and tender to the places marked on two pictures, mend the blue on
  the cubby ladder, install for testing.

| Name in the game | Name in the files | Paint |
|---|---|---|
| DVRT, Primer | `DVRT`, `Null` | as before |
| DVRT New | `DVRT_New` | James's skin "5AT SOL Black Maintained 4K", brought to the 2K of the game's own sheets; only places it did not fit are repainted (`paint/adopt.py`) |
| Demo. New | `Relic` | the blue that was DVRT New |
| Demo. Old | `Relic_Rusty` | that blue worn out, after the S282's Demo paint (`paint/paint.py`); frames, brakes and fittings rust with it, in this paint only |

- **A new engine is now black,** and so is any existing engine in DVRT New.
- **Number boards** (`W13Plates.cs`): engine 1.58 m up and 3.0 m behind the middle, tender 1.42 m up over the rear bogie. The old boards had left a dark patch in the
  baked shading of DVRT and the blue; `paint/bake.py` now leaves them out and all sheets were painted again.
- **Cubby ladder:** the rails took their paint from the tender side next to them. They now sit on plain steel in every paint (`Model/tender.py`, `BARE`). The roof round
  the cubby had the cubby's own colour in DVRT, Primer and blue; mended in all.
- **Fault in the released 1.3.0, now mended:** with Skin Manager installed, DVRT New got DVRT's chipped-paint layer, and DVRT New and Primer got DVRT's
  worn cab, because every `skin.json` in `BuiltinPaints` named DVRT as its base. Each now names its own.
- **Checks:** all pass on this build; the new ones fail on the build before it, as they should (`development-1.3/evidence/paints-1.3.0-2026-12-26.txt`).
- **Build:** `development-1.3/build-1.3.0-paints` (not in Git), version still 1.3.0. SHA-256: ccl_bundle
  b38434261e5a95f68a25f8d024b5c999678d641cb4d5b22da5679342398e8359, library 1445b95c3c96259abd50abd8fbe6a64d0126bdd2053842b81d055a7c6557da61.
- **Installed:** yes, 26 December 2026, at James's word; every file matches the build. The one it replaced is `build-1.3.0-hooterA`. **Played:** not yet.
- **ZIP:** `deliveries/5AT Release 1.3.0 five paints/Wardale_5AT_1.3.0.zip` (not in Git), SHA-256 d2ccfcf93b49b752ce6b88e313547fbcffa05499252e3e8230bd89849f5a979e.
- **Pushed and released on GitHub:** yes, 26 December 2026, at James's word. The ZIP on release `v1.3.0` was replaced and its notes brought up to date; the public download was
  fetched again and matches. The tag was not moved: it still marks the first 1.3.0 (`fa582b5`). The source of this ZIP is `e05635e`, as the notes say.
- **Nexus:** James uploads there; not known to be done.
- **Next:** James's verdict in the game. The other extra skins stay paused.

## 25 December 2026 — new hooter in 1.3.0

- **James chose voice A, British,** from three. What real whistles do and how it is made: `development-1.3/audio/HOOTER_RESEARCH.md`; numbers in `audio/hooter_voices.py`,
  mirrored in `W13Sound.cs`. Same two pitches at full pull; two layers added (steam, starting squeak); pitch follows boiler pressure times pull (`fiveATHooterPitch`).
- **Build:** `development-1.3/build-1.3.0-hooterA` (not in Git), version still 1.3.0. ccl_bundle SHA-256 f6dc876705c4c25380e84693cb7655e5fffa72e8fa0b6b6d8fbcd1d78b3b6944.
  Besides the bundle only README, CHANGELOG and AUDIO_CREDITS differ from the first 1.3.0.
- **Checked outside the game:** all tests pass, a 1.2 save included (`development-1.3/evidence/hooter-1.3.0-2026-12-25.txt`). In the saved prefabs only the hooter changed.
- **Installed:** yes, 25 December 2026, at James's word; every file matches the build. The one it replaced is `build-1.3.0`. **Played:** not yet.
- **ZIP:** `deliveries/5AT Release 1.3.0 new hooter/Wardale_5AT_1.3.0.zip`, SHA-256 9b46fd2cf063bfd42aece1af1d22f6dfa8bec38037f98c69c76446626668110b.
- **Pushed, published:** not on its own; it went out with the five paints on 26 December 2026.

## 24 December 2026, night — 1.3.0 released on GitHub

- **Release:** https://github.com/james-taplin/wardale-5at/releases/tag/v1.3.0, at James's word; James uploads the same ZIP to Nexus.
- **ZIP:** `Wardale_5AT_1.3.0.zip`, SHA-256 816d016760b9a5d022ad7f2849df4033e174cf53ddc65e8e98aa0fc011732a0a, kept in `deliveries/5AT Nexus Release 1.3.0` (not in Git).
- **Contents:** `build-1.3-test4` with only Info.json (1.3.0), README, CHANGELOG and AUDIO_CREDITS changed; same bundle and library.
  All checks repeated on the unpacked ZIP: 0 failed.
- **Installed in the game:** 1.3.0 from the released ZIP, 24 December 2026, at James's word, for James to test. **Played:** not yet.
- **Paused by James:** the extra skins. Proposed, not decided: one new strong AO bake of the whole locomotive first, then one pack of six
  (four Wardale/DVRT, two Concept), dropping the four SOL skins. New parts already have their own AO in the model; kept 1.2 parts use the old maps.

## 24 December 2026, evening — bug sweep: third 1.3 test version

James asked for a bug sweep, whether the fire still goes out with a flat battery, and a package with only DVRT, DVRT New and Primer.

- **Flat battery:** 1.2 lost the fire in all 15 situations tried; 1.3 keeps it in all 15, standing, pulling and coasting, with the battery really empty.
- **Fault found and fixed** (`Runtime/Wardale5ATBurner.cs`): a save made in steam with a flat battery, or with MAIN off, came back with the
  fire out when the tender joined at once. Present in the build of 11:23.
- **Package:** three base paints, no need for Skin Manager. `BuiltinPaints` holds the same three as pictures and is read only if Skin Manager is
  installed. **Keep it:** without it a loaded cab (39 of 39 surfaces) and doors (36 of 36) keep the old paint when repainted under Skin Manager.
- **Extra skins are held back** by James until they are reworked and the skin pack is updated. The readme no longer offers them.
- **New checks:** `W13Flame.cs` (Flame, FlameBack, FlameOut, Fuzz; seeds with `W13_SEED`) and `W13Links.cs`. Record:
  `evidence/fire-battery-links-1.3-test4-2026-12-24.txt`.
- **Build:** `development-1.3/build-1.3-test4` (not in Git): the same ccl_bundle as below (47e296c3…), new library
  (SHA-256 f7fea327dbf58e9f7a5dbda4dacf0c56b4489884ffed88bb46db5c540ed04791), readme and changelog. All checks pass.
- **Installed:** yes, 24 December 2026, 22:30, at James's word; every file matches `build-1.3-test4`. The build it replaced is `build-1.3-test3`,
  proven identical to the installed files just before.
- **`BuiltinPaints` stays**, decided by James. The mod's version is 1.3.
- **Committed and pushed:** `main` is public at https://github.com/james-taplin/wardale-5at since 24 December 2026, at James's word, under The Unlicense.
  Before the first push the history was rewritten once: private e-mail replaced by GitHub's own address, Windows user name in paths replaced by `USER`,
  and all but two files moved out of Git LFS, whose free downloads are limited. Contents are otherwise identical, checked version by version. Commit numbers
  written down before that day belong to the old history, kept in `_Repository Backups/CCL_5AT-git-before-public-2026-12-24`: never push from there.
- **Tender page:** done in 1.3 together with the engine's; picture in `development-1.3/evidence/after/catalogue_page_tender.jpg`.
- **1.3 released on Nexus:** no. **Played:** no.

## 24 December 2026, midday — body, material and paint pass after James's verdict: second 1.3 test version

James looked at the first complete 1.3 test version and found parts of it worse than 1.2: lamp not joined to the boiler, double
railings, pipes that did not match, everything reddish; he wants the 1.2 wheels back. Later he added: the triangular cab windows are missing, and the
rails on top of the tender end in the air. All of it is dealt with in `development-1.3`; table with causes in `FAULT_LIST.md`
("What James found in the first 1.3 test version").

- **Shapes:** 1.2 wheels are back. One handrail; the long steam pipe on the drawing is on purpose a short drop pipe from the dome, because side by side
  the two look like a double railing. Lamp on a bolted flange. Slanted panes both sides. Four sandboxes a side, as drawn. Tender rails joined.
- **Paint:** neutral black instead of rust, pipework in the loco's own paint, balance weights set off in all three finishes. `Model/place.py` hands out
  paint patches after all shapes are made; `paint/bake.sh` lays the sheets out (an earlier mistake left three rows in four without shading);
  `paint/zones/alike_*.png` (from `paint/agree.py`) groups the spots that look alike in all ten known skins, and new parts take paint only from the group they
  stand on. `paint/ship.py` renews `ModData/BuiltinPaints`; before, that folder still held the reddish sheets. In the blue finish door, front and rear are golden yellow
  again as in 1.2, with orange only for the lining.
- **Clearance:** 96 positions, only the four bearing openings 1.2 has too (`evidence/gear-clearance-1.3.txt`).
- **Compared with 1.2** from 24 fixed spots in all three finishes, and all ten skins in use on the new shapes.
- **Layout is fixed:** `Model/patches.tsv` holds which patch of paint each new piece has. Only new or changed pieces are given one; after that look at
  every finish, run `paint/suits.py` (compares with the ten skins), then `W13_KEEP=1 tools/w13.sh gear` adds them to the list.

- **Built:** yes, 24 December 11:23, `development-1.3/build-1.3-test3` (not in Git). ccl_bundle SHA-256
  47e296c3b32d94928c03d80efbfe10c177d1aadd4c96c0076898b3748d31b603.
- **Checked outside the game, on that build:** loading, driving, paint, licence, damage and saving 117 of 117; ladders, cab, teleport and reach 83 of 83;
  pictures of the built file match the working files in all three finishes (`W13_MOD=<mod folder> tools/w13.sh render`).
- **Installed:** yes, 24 December 2026, at James's word, in the game's `Mods/Wardale 5AT`; every file matches the tested build. The build it replaced
  (ccl_bundle 3c1ff62a…) is kept whole in `development-1.3/build-1.3-installed-before-20261224` (not in Git).
- **Committed:** locally.
- **Pushed, packaged for release, published:** no. **Played:** no.

Do not repeat: judging paint by numbers or in poor light; raw copper, brass or bright steel outside; anything running beside the handrail; new wheels.
The skins under `skins/Projects/5AT_Livery_Detail_4K_Work` are for an older sheet layout and look like patchwork on 1.2 as well; the ones in use are
`5AT_SOL_UV2_4K_Proof/staged`, `5AT_Wardale_Liveries_UMM_Release_1.0.1` and `5AT_Artwork_Concept_Liveries_4K_Work/delivery`.

## 24 December 2026, morning — first 1.3 test version (superseded above)

Source: `development-1.3`. Faults, fixes and what is open: `development-1.3/FAULT_LIST.md`. Pictures: `development-1.3/evidence/after`.

- **Built:** yes, 24 December 08:14. ccl_bundle SHA-256
  b023a260da2c0609c5913df7ee1db7df0fe31463e0224117580ae625da255d9e. Kept in `development-1.3/build-1.3-test` (not in Git).
- **Checked outside the game:** loading, driving, paint, licence, damage and saving 117 of 117; ladders, cab, teleport and reach 83 of 83.
- **Installed:** NO. The game still has the earlier checkpoint build described in the next entry. Ask James before replacing it.
- **Committed:** locally. **Pushed, packaged for release, published:** no.
- **Played:** no. James does all testing in the game.

Decisions by James: battery left alone, the Solar Gadgets drain is theirs to fix. Doors and controls that keep their old
paint with Skin Manager are to be fixed in Dad's Toolbox, not here; brief in `development-1.3/BRIEF_TOOLBOX_REPAINT.md`.

This build was never installed.

## 24 December 2026 — 1.3 checkpoint installed (superseded above; its to-do list is done or decided)

James asked for an immediate install partway through the audit. Source:
`development-1.3` (1.2 release untouched). Built and copied to the game's
`Mods/Wardale 5AT`; no 5AT was installed before. ccl_bundle SHA-256
3c1ff62ae190c7c86f9a1b63df736be9ad4f1df594f980fa2a883e9a1cb61b14.
Not pushed, not published, no release archive. Nothing tested in the game.

Offline rehearsal of this build: 85 passed, 1 failed
(`development-1.3/evidence/rehearsal-1.3-installed-2026-12-24.txt`). The failure:
a 6 kW mod load, as Solar Gadgets bills, flattens the battery in 7.9 h even
with the dynamo running.

Done last: solid shapes of boiler, chimney and heaters now follow the new model
(`W13Parts.Solid`, checked with `W13Walk.Run` and `checks/walk.py`); Skin
Manager's embedded engine and tender paints replaced by the new sheets.

Still to do:
- Solar Gadgets battery failure above.
- Ladders: triggers are .56-.70 m deep against .17 m on the Fell, which failed
  that way. Unproven here; adapt the walking player in the Fell's Fell20Checks.cs.
- Exploded interior lacks the CUBBY switch; brake detail list shows only the
  front pair on the leading bogie's rear axle; check both.
- No control has a highlight part in its prefab (`W13Audit.Run`); check whether
  CCL adds it.
- Rerun `model/sight.py` for the sander label. Other shape differences reported
  by walk.py are not all judged.
- Tests for paint cans, sand can, radio, licence, spawns, damage, save and
  reload; `FAULT_LIST.md`; README, CHANGELOG and Startup Visual Guide, which
  1.2 shipped and this build lacks; START HERE.md and audio credits.

## 13 December 2026 — Solar Gadgets 1.1.0 compatibility finding

Static inspection of James's supplied SolarGadgets.Game.dll supersedes the
earlier generic steam-model suspicion. AttachLoco tries TractionBattery.TryCreate
first. The 1.2 loco prefab has all three matches (electronics fuse, native
Battery and type-5 charge container) and no de10ChargeRequested.EXT_IN.
TractionBattery.Take writes directly to fiveATCharge consumption at 69.44444
Wh/unit versus the native 1 MJ/unit (277.78 Wh). Solar Gadgets' own draws
therefore cost 4x on this loco. The diesel simulation toggle has no effect
on this path. The 500 W dynamo credit goes to external gadget batteries.
The native 5AT charger remains separate at up to 5 kW.

Tick/RouteEnergy bill 150 W electronics with MAIN on plus applicable lights
and gadget loads using elapsed game time. At default consumption and 10 game
seconds per simulation second, electronics alone would drain 6 kW equivalent.
That ratio is illustrative. Actual player settings, loads and charging are
unknown. Strong suspect for repeated zero charge, pending matched on/off
test. No compatibility patch, installation or build. Keep 1.3 build held.

## 13 December 2026 — 1.3 source staged, build held

Use `source-release-1.3-stage/README.md` for the cumulative overlay on the
editable 1.2 source. Includes the unchanged pending 1.2.1 VR shaders and
both 1.3 version fields. James requested holding the build for further changes.
No mod build, installation, publication or gameplay test.

Supersedes the power requirement below for established firing only. In 1.3
a proved steam flame can survive loss of MAIN, AUX or charge if actual air,
steam, oil, flame and boiler conditions remain valid. Electric start and fan
drive still require power. Breaker protection unchanged. Battery drain cause
still unknown. Isolated BurnerLogic checks passed 18 cases per version.
Full simulation and James's gameplay checks remain pending.

## 13 December 2026 — 1.2 demonstrator MAIN trip report

Supplied `5at breaker issue Player.log` (PROTO5AT 1.2, CCL 3.1.12) has eight
burner shutdown records. Lines 10909, 31743 and 31940 have zero locomotive
charge. At 31743 the proved main flame loses enable with fuel master open,
oil flowing, water above crown, air present and MAIN/AUX still true at sampling.
1.2 Wardale5ATBurner.cs requires charge above 1 J even for established main
firing. Installed DV.Simulation Battery.Tick opens the configured fiveATFuse.MAIN
at zero charge. The log does not timestamp the fuse change. Separate event
10540 has charge but zero actual air. Zero-charge events span 18.703–21.371
bar absolute, so the reported 130–140 psi trigger remains unverified.

Drain cause open. No time series of dynamo output, bank sharing or loads.
Solar Gadgets 1.1.0 active, mounted RAT reports Power page integration.
Compare the same startup from charged banks with and without Solar Gadgets
in a disposable test save, recording generation, consumption and charge.
See https://www.nexusmods.com/derailvalley/mods/1837 for its steam power model.
No mod conflict established. Preserve MAIN and flame protection pending evidence.
Offline triage only. No build or install. Gameplay checks belong to James.

## Canonical source consolidation — 12 November 2026

The working home is now `B:/GitHub repo/ccl_5AT`. Start with `START HERE.md`.
The complete editable 1.2 state is under
`source-release-1.2/Wardale 5AT Source 1.2`; the root retains the original
development chain. Preserve the distinction below: the old generator alone does
not reconstruct the final postprocessed geometry.

All 13 original folder sets were copied and SHA-256 verified: 51,092 files,
70,936,100,426 bytes. The downloaded 0.9.5 source ZIP was additionally copied and
verified; its original download remains. Older source, skins, companion mods,
review and release/test folders are labelled separately here, without overwriting
versions. The original empty Documents Git scaffold is retained under
`_consolidation/2026-11-12/previous-workspace`.

129 live script files received location updates. All original script bytes are
preserved in the consolidation record; 96 changed Python scripts and 12 changed
PowerShell scripts pass syntax checks. The C# generator/source mirrors match.
Shared Class25NC and LLW tools remain at their existing external locations.
Historical source snapshots, packages, logs and caches retain their original
bytes and may name the former paths.

The 12 listed Desktop folders were removed after verification and a final source
change check. All files were also removed from the original Documents workspace.
Windows reports its now-empty `C:/Users/USER/Documents/ChatGPT/DV 5AT EXP`
directory is in use, so that empty directory shell still awaits removal after its
lock is released. See `_consolidation/2026-11-12/removal-receipt.json` for the exact
state. No source remains in that shell.

This was file consolidation and bounded path validation. No new Unity build,
installation, gameplay test or publication was performed. Existing acceptance
limits below still apply; James owns DV testing. Old absolute delivery paths in
the historical sections below map through the consolidation location records.


## VR handbrake correction folded into Nexus1.2 — 30 October 2026

Supersedes both earlier1.2 ZIP hashes below, at the SAME delivery paths/version.
User forwarded a1.1 VR report and explicitly requested folding the fix into1.2.
Both1.1 and1.2 had four LeverProxy specs (loco/tender, normal/exploded), each
with21detents, spring30 and±170degree limits. Supported native WheelProxy now
replaces those four specs: no detent/return spring or notch haptics; native wheel
defaults mass1/angularDrag1/VRforcecap.1/scroll1, sameaxis/limits/colliders/feeders.
Do NOT merely disable stepping on a spring-loaded Lever: native Lever release
semantics can reset its target tozero. No newruntimeDLL/dependency/hook.

Finalbundle `build_out/handbrake133_candidate/Wardale 5AT/ccl_bundle` SHA256
`f4eb576f9e27c3561028eb83181115a5eaf780412eb51c8b87c66afff980795e`,
CRC3433471870. Fiveexistingrecords change (four specs +preload), one SDK
MonoScript/type registration added; other10532objects byte-exact, including
meshes/grips/collision/brakeforce/othercontrols/paint/AO/audio/runtime. Generator
Proto5ATCab.cs updated canon+mirror; four source prefab components updated
without changing their local IDs or references. Source reopens/validates.

166native value/angle/HandbrakeFeeder/release checks passed across four specs
and desktop/VR implementation classes. IMPORTANT LIMIT: fixture directly calls
the real common WheelBase initialization with manually populated native scalar
fields and inactive native grab-handler/interactable references. It does NOT
exercise full controller grab lifecycle, full-world proxy mapping, headset
feel or live vehicle retention. CCL global Mapper failed in this Editor context
on unrelated game services, as earlier fixtures already document; no production
mapper workaround was added. Exact CCL customserialization import and malformed
negativecontrol pass. VR user acceptance remains pending; no install performed.

Updated main `C:/Users/USER/Desktop/5AT Nexus Release 1.2/Wardale 5AT 1.2.zip`
259343945bytes SHA256
`17fa346f2e219817654d906b76bc88099af6f8588c8108a4e65a6dafa630b224`.
Updated source `C:/Users/USER/Desktop/5AT Nexus Source 1.2/Wardale 5AT 1.2 Full Source.zip`
577902844bytes SHA256
`b8ff91d6cc83577fb7c86cdcc9dc6edb93d7293e99ecfede97fd8b1d35a38067`.
Both archives CRC+all member hashes verified,1.2metadata retained, changelog
updated. Source clean3691files; optional4Kskinpack1.0 and installedgame untouched.
Evidence reference/cp133_handbrake; reproducible tools/handbrake133.

## Human contributor source 1.2 — 30 October 2026

Requested full clean editable source for the public1.2 vehicle, excluding AI
notes and development debris. Delivery:
`C:/Users/USER/Desktop/5AT Nexus Source 1.2/Wardale 5AT 1.2 Full Source.zip`
577901544bytes, SHA256
`9f5620bc00a55557c740aaf760df029377cc3ba7b55e9c51066722c58bf567f0`.
3691files,1464981677bytes uncompressed. No nested archives, game DLLs, runtime
binaries, caches, past builds, chat handovers or review records. Three licensed
CCL creation SDK DLLs are retained. Current builtins, optional artwork4K1.0,
all55 authored audio originals, shader sources/includes, exact compressed
texture/mip assets plus49 decoded paint/AO PNGs, editable animation curves and
controllers, all current saved prefab/configuration data and three runtime C#
files included. Portable build and Blender mesh-exchange tools plus human docs.

Clean source folder besideZIP is also trimmed of generated caches/binaries.
Its UnityProject is a materialized editable snapshot of exactrelease1.2;
the old canonical generator alone DOES NOT reconstruct latest postprocessed
geometry. Current Blender snapshot has1829normal-state objects/680mesh datablocks,
native hierarchy/LODs/UV attributes and8packed images. Original older running
gear rig is separately labelled reference, not the currentbody/cab. Extra AO
UVselector coordinates retained in vertex attributes and exchange-tested.

Standalone source build passed Unity2019.4.40f1 compilation and actual installed
CCL3.1.11 customserialization with the historical malformed negativecontrol.
Runtime recompile exactly e9941d65…d0f. Native comparison of first standalone
rebuild: all978mesh instances identical positions/normals/UVs;201reverser sample
times identical. Final semantic comparison retains all2332GOs/1220behaviours,
colliders/control/sim settings and all49exact texture payloads/mips/readability.
Only expectedpackVersion1.2 and nativeMaterialSet renderer-cache refresh125→129
remain for MB fields. Internalmesh filename spellings and animation compiler
storage differ; native sampling resolved UnityPy compressed-mesh/curve false
positives. StandardAO64keyword combinations and temporary native legacyVR
build settings retained. Not installed/driven; no new gameplay/VR/perf claims.

Tooling/audit stays outside sourceZIP: tools/source120 and
`C:/Users/USER/Desktop/5AT Source 1.2 Work`. First clean import hit a local
Unity asset-cache/VFS crash; fresh generated cache, trimmed unused editor
packages and explicit native temp resolved it. TMP2.1.6 andUGUI1.0 remain pinned.
Preserved catalogue diagram fields explicitly in saved source. Full perfile ZIP
hash verification outsideZIP in delivery SOURCE_PACKAGE_VERIFICATION.json.
Public1.2ZIP hash confirmed unchanged; no game install or other pack edit.

## Nexus1.2 package — 28 October 2026

James approved the tender refinement previews and requested Nexus-ready1.2.
`C:/Users/USER/Desktop/5AT Nexus Release 1.2/Wardale 5AT 1.2.zip`
is complete:259363624bytes, SHA256
`c4682206cccfb09fffb1348ff2f7fc253a8c72b6a4b47660ab53bd760af47af4`.
Version/DisplayName now1.2/Wardale5AT with stable PROTO5AT identity.
Exact approved132 bundle and131 runtime retained. Existing Strong AO, builtin2K
paints, startup guide and licenses included; private notes omitted. New1.2 notes
and changelog describe tender structures and neutral AO on added geometry.
Single UMM root, all archived file hashes and ZIP CRC verified; no nested archives,
source scripts or caches. Manifest in delivery PACKAGE_VERIFICATION.json and
`build_out/release120/package-verification.json`. Repro tools/tender132/package_release120.py.
4K pack1.0 remains compatible and unchanged. No installation or upload performed;
previous1.1 archive preserved. Earlier staged-only statements below are historical.

## Staged tender structure refinement132 — 28 October 2026

James requested refinement of the flat tender underframe/bogie supports using
existing loco chassis materials. Candidate `build_out/tender132_candidate/Wardale 5AT`
has privateInfo1.1.1-test132. Bundle SHA256
`ce05a5e7861fa44bda92aede2d23fc7268f8d301d8ab180be2c724b5af2b5bd8`, CRC1316812305.
No installation, public ZIP change or AO rebake. Existing game/public1.1 unchanged.
New flanged/relieved bogie sideframes, open-web centre bolsters, rotating bearing
flanges and separate body-fixed saddles make existing native articulation visible.
Exact existing chassis material reused; no physics/collider/control/runtime changes.
Six old visual meshes and four integration records change;17small objects added;
other10,510 objects exact. New3LOD support renderers use existing tender LODGroup
and correctly packed/public explosion groups104/104. CCL actual custom import,
negativecontrol, native staticyaw/LOD views and independent five-yaw triangle
clearance audit passed. Cost +5272/+4616/+2072triangles acrossLODs and one extra
active renderer; no new textures/materials/DLLs.
Existing Strong AO retained; new vertices neutral (1,1,selector1/2/3), white
throughmip10. New self/contact AO not freshly baked; final approval/game motion
remain user acceptance. Full report/evidence `reference/cp132_tender/REPORT.md`.
Review page `C:/Users/USER/Desktop/5AT Tender Structure Review 28 Oct 2026/index.html`.
Tooling `tools/tender132` operates on exactpublic1.1 stage, not early Blender source.

## Nexus release packages — loco1.1 / Artwork4K1.0 — 27 October 2026

James reports everything works great and authorized public-ready packaging.
Delivery: `C:/Users/USER/Desktop/5AT Nexus Release 1.1`.
- `Wardale 5AT 1.1.zip`,193151737bytes, SHA256
  `069ca20b9ac23d53817692f7211ccd4f188c4a670d79bf3c3e0bc119ea04230b`.
- `Wardale 5AT Artwork Liveries 4K 1.0.zip`,161202119bytes, SHA256
  `b46114513ad1fa36ca713e381187ee36b70904075e287e7d6f61683a2bc97a3d`.

Main includes both builtin2K paints, existing loader/runtime, Strong AO and ordered
startup images. Exact user-tested131 bundle/runtime retained; no rebuild or model
change. Optional skins retain all20 exact4096maps, configurations and stable IDs;
pack now requires PROTO5AT>=1.1, SkinManagerMod and CCL. Both UMM versions/display
names updated, private notes omitted, public readmes/changelogs refreshed, licenses
preserved. Updated instructions cover tender-only charging, CUBBY and hot relight.
Single top-level UMM folders, unique members, no nested archives/source/caches,
CRC and every archived file SHA verified. Receipt: delivery PACKAGE_VERIFICATION.json
and `build_out/release110_and_artwork100/package-verification.json`.
Repro: tools/firing131/package_release110.py; finalize_release110.py corrected a
stale README title caught during final review. No upload or game install performed
in packaging turn: installed version remains1.0.5-test131-strong, identical gameplay
payload to1.1. Earlier audio/live acceptance pending statements are now historical.

## Installed test131 — 27 October 2026

Installation correction: the original restricted Get-Process check missed the
running game; Player.log shows test130 remained loaded until16:48, after the
16:41 install. After James challenged this, a host-level elevated CIM check
confirmed the game closed, and all four files were reapplied and hash verified.
Use host-level process checks before future installs; restricted empty process
results do not establish the game is closed. Receipt records this correction.

At James's explicit request, private `1.0.5-test131-strong` is now installed in
`B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT` with the game closed.
Bundle/runtime match the tested candidate hashes below. Four files replaced:
bundle, existing runtime DLL, Info.json and private test notes. All43 other
existing files verified unchanged; optional skins and public ZIPs untouched.
Receipt: `reference/cp131_firing/installation.json`. Louder whistle and hot relight
are ready for live acceptance. The staged/not-installed wording below is historical.

## Staged firing/whistle candidate131 — 27 October 2026 — not installed

Subsequent user clarification RESOLVES the reported fire-out: James was coasting
or on low regulator, starter/fans off, and accidentally fully closed the dampers.
That intentionally chokes this oil flame; no unexplained fan-off shutdown remains
from that incident. Preserve full damper closure and existing safety behaviour.
James explicitly welcomes the hot-relight correction. Do not pursue a speculative
buffer/draught repair based on the original report. Historical investigation
limits below remain evidence, not an outstanding defect. Live audio acceptance
and installation remain pending.

James requested a louder whistle, investigation of fan-off flame loss at60km/h,
and a complete log review. `build_out/firing131_candidate/Wardale 5AT` is private
1.0.5-test131-strong. Installed game remains test130 below; no ZIP overwritten.
Bundle SHA256 `2ff612aaffc8c7266289c559a2229e47485066afe36364191833607a0c4a21b8`,
CRC2009347316. Runtime SHA256
`e9941d6570d6d691523a5b160063909b04f576321999e619d483a7f7c9f48d0f`.

Only two AudioSource distance ranges change in the bundle: whistle5..500m becomes
20..1500m; all10,518 other objects remain byte-exact, including Strong AO, clips,
materials, physics, controls and explosion registrations. Raising master above1
was rejected because the native source volume clamps. Actual listening pending.
Existing runtime permits hot fan-off ignition when steam atomisation and native
actual/exhaust air suffice; cold no-fan attempts still fail and draw charge.
It also logs event-only shutdown state for the unresolved main-fire report.
No new dependency, Harmony patch, airflow/speed bonus or main safety relaxation.

Normal-step native simulation did NOT reproduce the reported main fire-out.
Do not claim it fixed: exact graph supports fan-off running and hot relight at
five fuel settings / two native timesteps (20 cases passed). Whistle33 native
checks, pure logic10 targeted +58 existing checks (100,000 varied ticks), and
exact CCL custom import with malformed negative control passed. Large artificial
.5/1s ticks can empty the short buffer even with fans on, but the logs do not
establish those simulation steps occurred. Further changes require evidence.
Full report, preserved session logs and reproducible tooling:
`reference/cp131_firing/REPORT.md`, `tools/firing131`.
Other logged issues include AI/signals, a successfully retried tender visual
mapping race, unassigned logicCar-ID/GUID errors and shutdown cleanup exceptions.
No new 5AT import/burner/paint failure found. Full live-driving/audio acceptance
and reproducing the reported shutdown remain outstanding. Optional4K unchanged.

## Current installed state — correction130, 27 October 2026

James subsequently asked for the ZIP. A verified private test archive now exists:
`C:/Users/USER/Desktop/5AT Private Test 130/Wardale 5AT - Private Test 130 - Strong AO.zip`.
It contains the same installed bundle, version 1.0.4-test130-strong; optional
4K packs are unchanged. This is a private testing delivery, not a public release.
Archive/file hashes: `reference/cp130_zfight/final/private-zip.json`.

Supersedes the test129 installed state below. Installed private
`1.0.4-test130-strong`, SHA256
`5710effa0d33b945603919bf364c3775e16c30e5585ad8830ed0e848d7cafb0b`.
Authoritative candidate: `build_out/polish130_complete/Wardale 5AT/ccl_bundle`.
Rollback: `build_out/install_backup_130_20261027/PROTO 5AT`.

James reported water-glass/backhead z-fighting and cab-floor strips, then requested
the same dark-grey interiors behind rear lenses as at the front. Corrected the
coincident water-glass seat fronts (4 mm projection), trimmed overlapping floor
panels at all three LODs, and rebaked affected floor AO. Geometry-only correction
was rejected because old AO retained black stripes; final native images show
those stripes removed with Strong AO on. Unaffected compressed AO blocks remain
exact. Six rear backings use existing Polish_steel_dark and native CCL mesh
grabbers, 2 mm behind lenses; no native game assets or runtime DLL were added.

Final direct audit: five Mesh objects, one Texture2D, one parent Transform and
AssetBundle preload registration changed; 30 small backing objects added;
10,482 existing objects byte-exact. Existing controls, materials, colliders,
beam/lens components and explosion serialization are unchanged. Exact CCL import,
exported controls/gauges/emission, native multi-camera visual review and browser
checks passed. Installation byte-verified; unrelated installed files preserved.
No release package and no full live-driving/VR acceptance. Seats remain deferred.

Details and evidence: `reference/cp130_zfight/FINAL_REPORT.md` and
`reference/cp130_zfight/comparisons.html`. Viewer now defaults to
`http://127.0.0.1:8877/review130.html`, with Cab floor and Rear lights presets.

## Current installed state — polish129 complete, 27 October 2026

This section supersedes the historical test128 installation and incomplete129
notes below. James authorized installation but no release packaging. Private
`1.0.3-test129-strong` is installed at `Mods/PROTO 5AT`, bundle SHA256
`e9d5085644485126a0785846eaa8f55b5e3e1230bf6cd1d33d7888ad8598b9d0`.
Source: `build_out/polish129_ao_final/Wardale 5AT/ccl_bundle`.
Rollback: `build_out/install_backup_129_20261027/PROTO 5AT`.
Installed bytes verified; unrelated installed files retained; no release archive.

Completed exterior/interior detail pass, corrected both water-glass drains to
enter behind cladding clear of controls/captions, and baked all twelve fresh AO
regions at Strong1.0. Seats/brackets/footrests remain absent: James chose a
separately reviewed restoration. Do not silently restore them in this pass.

CP127 charging-port deletion left explosion groups at413/405; Strong AO was not
the cause. Exact pre-removal evidence reconstructs counts, and native repair
checks additionally restore three existing tread-cap registrations: final408/408.
Only the one locomotive proxy's target/count fields change for this repair.
Native CCL custom import passes with the original failure reproduced as a negative
control. Beware Unity Editor OnValidate masking malformed exported private arrays;
the fixture restores a hash-associated raw snapshot before invoking CCL.
Actual game startup also finalized and registered BOTH PROTO5AT and PROTO5AT_tender,
without the prior explosion-import or unknown-livery errors. Evidence:
`reference/cp129_polish/runtime-startup-validation.json`.

Final native controls (378 assertions), gauge/MAIN/material/coupling, repair,
paint and sampled visual checks passed. Viewer passed18 checks and now defaults
to review129.html, full-resolution maps and Strong AO. Updated comparisons,
routing, exact resource costs and complete scope are in
`reference/cp129_polish/FINAL_REPORT.md`. Viewer:
`C:/Users/USER/Desktop/5AT Interactive 3D Review/review129.html`.

Limits: no full live driving, save migration, continuous-motion, VR or measured
performance acceptance. Forced close-up distant LOD2 retains coarse CP128 shapes;
matched baseline confirms they predate this pass. Tender-end drawing retrieval
failed, so no invented end framing was added. Game launched for startup validation;
no save was selected. No new runtime DLL, shader or control architecture.

## Installed private Strong AO test — 27 October 2026

At James's explicit request both private ZIPs were installed with the game closed.
Main: `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`,
version1.0.2-test128-strong,52 material strength values1.0. Bundle SHA256
`8e9ce0382ade87d6f7fa315fdcc56bd2d25e88e3249f1ae0329407710c5fb456`.
Concept skins: `Mods/5AT_Artwork_Concept_Liveries_4K`, version1.0.2-test128,
Royal Blue and White Line matching engine/tender themes.
All45 main and26 skin package files match their ZIP payload hashes. Existing IDs
are unique; no duplicate Wardale model folder was created. Other skin packs/Kss
brakes were not modified. Extra existing PART2_TEST_NOTES.txt and generated
Wardale5ATPaints.dll.55367.cache were preserved unchanged; current private notes
supersede the old notes. No rollback copy was created. User will launch/test.
Exact receipt: `reference/cp128_install_strong_20261027/installation.json`.
Earlier sections describing the game as unchanged/not installed are historical;
this installation section is the current game state. No public ZIP was updated.


## Geometry polish started from exact CP128 — incomplete, 26 October 2026

The final exterior/interior polish request is **not complete**. Work and exact
remaining scope are recorded in `reference/cp129_polish/INTEGRATION_AND_STATUS.md`;
the full user request is retained alongside it. This work does not supersede
the accepted CP128 review candidate or the separately packaged Strong AO variant.

Fresh CP128 mappings resolve 939 renderers / 789 referenced local meshes and
hash all 9,949 objects. The older `cp128_ao/geometry-inventory.json` describes
CP127 source meshes; use the fresh CP129 mappings for current AO derivatives.
Do not rebuild from plain Blender/Unity sources and lose accumulated staging.

`build_out/polish129_cleanup_pilot` fixes 648 heater zero normals and removes six
exactly collapsed fairing triangles, preserving every other object byte-exact.
Bundle SHA256 `b55647dcc7bb9dc31ceb5d1205b8a497196b97d2ec0432128e1e4fbf890a492a`.
Native CRC/reload and 18 bounded comparison frames passed; this is not full
visual/motion acceptance. The overlapping paint skins are not yet resolved.

The labelled routing proposal precedes a one-left-water-glass plumbing pilot.
Pilot iterations and native failures are retained; see the CP129 status document
and each stage receipt. No cabinet/lever pilot or general detail pass is complete.
New geometry requires fresh affected-context AO and clearance/state checks.
No installed bundle, public package or CP128 review viewer was changed here.
These stages retain the exact requested Normal0.7 CP128 baseline. The concurrent
Strong AO packaging session's source/package changes have not been overwritten.

## Strong AO correction — latest private model package

James clarified that Strong AO is preferred. The first private model ZIP used
Normal0.7; it is superseded and archived under
`build_out/private_test128_20261026/normal_zip_archive`.
Current delivery: `C:/Users/USER/Desktop/5AT Private Test 128/Wardale 5AT - Private Test 128 Strong AO.zip`.
Version1.0.2-test128-strong, stable modID PROTO5AT. ZIP SHA256
`950bd159fc80cece5d17830636219f8ab6bb224fe3ea12c39f89144fd137c2a9`.
Its ccl_bundle SHA256 is`8e9ce0382ade87d6f7fa315fdcc56bd2d25e88e3249f1ae0329407710c5fb456`, CRC131180826.
Only52 bound materials' _GeometryAOStrength changed from0.7 to1.0. Saved bundle
reload verifies all other objects and all other material properties byte-exact;
no maps/meshes/physics/runtime changed. Native import plus12matched cab/front
frames passed, with actual exported material strength1 asserted in both rendering
paths. Evidence: `reference/cp128_ao/native_private_strong`, plus
`build_out/private_test128_strong_20261026/candidate-receipt.json` and zip-verification.json.
The4K ZIP is byte-unchanged and inherits the main model's strength. Its historical
shared test notes describe the superseded Normal package; external/current main
notes clarify Strong. No reinstall of skins is needed if already installed.
No game files were modified during this correction. Existing viewer still defaults
to Normal but its Strong option matches this corrected package. No public ZIP changed.

## Private test ZIPs packaged — 26 October 2026

User approved packaging for their own installation/testing, explicitly not public
release. Delivery folder: `C:/Users/USER/Desktop/5AT Private Test 128`.

- `Wardale 5AT - Private Test 128.zip` — model plus builtin2K paints and existing loader,168.5MiB, SHA256`801d5aad532fc237b4b2a31a74d913a48fd970277f6aa70eba0d4e4a0c248465`.
- `Wardale 5AT Artwork Liveries 4K - Private Test 128.zip` — Royal Blue and White Line engine/tender themes,153.7MiB, SHA256`d5ed0bfc209aab128fe07211b0ad24fffa7ba404c7ee648516d3617641588373`.

Both UMM Info versions are1.0.2-test128 with Private Test128 display labels.
Existing mod IDs are unchanged so they replace the corresponding installations.
The tested main ccl_bundle remains exact66a8d3…cb835; NormalAO0.7. Strong/Off
remain viewer comparisons. All non-documentation payloads were verified byte-exact
against their accepted stages; all skin PNGs are4096square. ZIP CRC and every
member SHA passed, single top-level UMM folders/Info.json, no nested archives.
Startup guide, credits/licenses and private test notes are included. Main contains
both base paints plus its required neutral fallback entries. No optional Kss brake
mod is bundled. Artifacts/staging receipt: `build_out/private_test128_20261026`;
repro script: `tools/artwork128/package_private_test128.py` (refuses overwrite).
No game installation or public ZIP changed. User will install both through UMM.

## Checkpoint128 — paint/AO comparison candidate — 26 October 2026

The requested paint repairs and fresh AO are staged. No installation or public
release ZIP changed. Final native candidate:
`build_out/artwork128_ao_full_review/Wardale 5AT/ccl_bundle`
SHA256 `66a8d3c314f2c070111dbebea172b238aa4a4186b632bc4bb38ba2b5a24cb835`, CRC847679890.
Corrected optional4K pack: `build_out/artwork128_palette_lining/5AT_Artwork_Concept_Liveries_4K`.
Both concepts use DVRT New's blue/yellow; Royal's72mm groove band aligns with
cab/tender and protects letters. White lettering AA is retained. Builtin DVRT's
front weathering was restored from114 before AO; other paint/PBR maps remain.

Detailed implementation, evidence, costs and open limitations:
`reference/cp128_ao/REVIEW_SUMMARY.md`.
Independent data/calibration: `final-coverage-review.md/.json` in that directory.
All12 regions pass actual receiver/base sampling coverage. Existing3 AO shaders
are reused; all10 shader objects remain byte-exact. UV0, normals/tangents,
original mesh/collider and runtime objects are protected by fresh-reload checks.
Only private UV2/seam copies and four existing private AO maps change.

Native contract runner passed221 checks, including actual Skin Manager rich-map
application/private retention,36 exported RGB/LOD scalar controls, brake HDR
property-block controls, Dry/Matte linear/direct-light checks and Standard wet
shader controls. Final native150frame review includes all LODs, sampled poses,
fallback cab and open windows/doors. Baseline versus AO OFF:40/50 pairs exact;
remaining24 pixels differ at most1/255. See `native_full_contracts` and
`native_full_final` plus independent-final-visual-review.json.

Final viewer files: `Desktop/5AT Interactive 3D Review/review128_all.html`,
`viewer128_all.js`, `assets128_all`; exported from the exact final bundle.
Off/Normal0.7/Strong1 use one bake; clay retains AO. Public native lens AO uses
G/MainTex_ST and keeps its own strength. All5 finishes, orbit/pan/zoom, full4K
and fixed-camera AO comparisons passed the earlier visibleLOD0 viewer; the exact
full-bundle browser check passed17 checks and7 matched comparisons in
`reference/cp128_viewer_final`. The default root URL now serves that accepted
viewer; `index127-preserved.html` retains the original default page. Earlier viewer127 and the
separate LOD0 review remain recoverable; source bundles are not installed.

Known limits must remain explicit: legacy thin colour skins on nose/side swoosh
produce fine/dotted AO contact seams; these are geometry, not texture-chart leaks.
They were preserved. A future panel/geometry pass was discussed, not authorized
or implemented. Exterior/distant AO is subtle; distant mips fade. Shared fixed
renderers use a LOD0 reference environment at lower LODs. Forced static poses do
not prove continuous motion or distance transitions.

The separate native stockStandard-versus-existing-AO-fork rich-PBR image test is
not pixel-equivalent:133 pixels exceed1/255, max50/255 at gear edges/pins. Cause
unknown; sorting/depth sensitivity remains a hypothesis. Broad rich-painted
surfaces agree visually. Do not misreport this as proven rounding or fully exact
stock-shader fidelity. Corrected-baseline identity is the separate near-exact test.

Private maps cost213.33MiB total, +160MiB; seam copies add1,753,236 vertex bytes.
Other retained mesh/CPU overhead is additional. Native VR paths are preserved,
with inherited compiled stereo/instancing limits documented in
`static-vr-shader-path-review.md`; no headset/performance certification. Live
motion, SSAO, weather volumes/persistence, save/load and game performance await
user tests. Installed bundle SHA remains872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b.

Reproduction uses pinned127/dirty128 inputs and `tools/ao128` inventories, charts,
bakes, calibrated repair receipts and staging. Do not rerun old AO100 authoring
scripts against the installed game. A normal Unity authoring build alone does
not import these staged AO meshes/maps. New geometry requires fresh charts/bakes.
Viewer preparation is `tools/artwork128/prepare_viewer.py` with explicit matching
source/asset folders; browser verifier accepts --url/--assets/--out.

## Current main stage and interactive viewer — checkpoint127 — 26 October 2026

User requested removal of both loco under-step charging ports and an interactive
clay/built-in/4K review. No installation requested. Current main stage is now
`build_out/artwork127_tender_only_charging/Wardale 5AT/ccl_bundle`.
SHA256 `5cfa2b91d296584026e0ba5782deabcd730e7c8f43d187a1cf351b87fd64a666`
CRC1359991067. Separate4K pack remains final126 from the next section.

Two direct-root loco [charge be2] markers and both mount subtrees were removed.
Both tender markers are byte-exact, still recessed behind their battery doors.
Only hierarchy/preload/damage-list records changed outside the removed objects;
all remaining meshes, texture data, simulation, battery-sharing and runtime DLLs
are retained. `tools/artwork127/remove_loco_ports.py` pins source124v2; receipt
records exact removals and four changed records with no broken local references.
Canonical/mirrored Proto5ATService.cs now creates/checks tender-only ports.

Interactive viewer: `C:/Users/USER/Desktop/5AT Interactive 3D Review`.
Open `Open 5AT 3D Viewer.cmd` to start/reuse a read-only localhost server and
open it. Currently http://127.0.0.1:8877/ . No online asset fetches during use:
pinned MIT Three0.170.0+OrbitControls+RoomEnvironment are local viewer files,
not dependencies of the game mod. Server binds127.0.0.1 only.

The Unity exporter loads exact127 stage, applies native DM3 optical assets,
validates20 native marker/service checks, and exports395 source renderers into
69 browser batches,271386 triangles/532060 vertices at staticLOD0. Both built-in
2K and current RoyalBlue/WhiteLine4K maps, clay, oldAO toggle, wireframe, light
angle, orbit/zoom/pan/double-click focus and camera presets are available.
`tools/artwork127/prepare_viewer.py` records source paint hashes; body albedo and
normal PNGs are copied, metallic/smoothness channels translated to browser MR.
Browser studio PBR is an approximation: Unity procedural/detail shader behavior,
generated text, dynamic lights, animation, weather and gameplay are not simulated.
Old AO packed UV2 RGB selection is represented; this is not a fresh AO bake.

Initial exporter compilation failed due to calling Relative106 from the wrong
class. Corrected to AnimationUtility.CalculateTransformPath; successful fresh
export log has no compiler errors/exceptions. Existing oldVR API warnings remain
pre-existing. Model/paint/navigation headless browser tests passed13 checks incl
full-resolution4K, all five finishes, orbit/zoom/pan, presets, AO/wireframe/reset.
Actual visible in-app tab was opened and marked deliverable. Evidence:
`reference/cp127_viewer/{export_editor_v2.log,browser-validation.json,viewer-*.png}`.
User game install/publicZIPs remain unchanged. Viewer files are review output,
not an installable CCL mod. Package version metadata remains development input;
assign a proper version only when preparing a requested installation/release.

## Current separate4K pack — checkpoint126 — 26 October 2026

User rejected White Line stripe corruption/misalignment, then pixelated5AT text.
Latest skin pack is now `build_out/artwork126_wordmark_aa_v2/5AT_Artwork_Concept_Liveries_4K`.
This supersedes artwork124_concept_textures and intermediate125 skin stages.
Main combined124v2 bundle/hash and installed122 are unchanged.

Physical fairing lining is72mm; old author recipe painted145mm along a different
curve.125 uses actual band faces7615/7923 UV footprints, blue restored outside,
clean local normal/metallic paint response,72mm matching cab+tender bands.
Six WhiteLine engine/tender PNGs change; Royal and cab interior remain exact.
Actual native Skin Manager matched before/after views show clean continuous
lining on both sides/all LODs and matching complete-train width. Independent
visual reviewer accepted this limited stripe scope.

126 improves the yellow/red5AT wordmark edges through16x16 per-texel area
sampling in linear light and four separate UV chart fits. Same master/position,
235mm height/colours/outline. Only WhiteLine engine albedo changes from125v2,
3136 pixels; other17 PNGs+metadata exact. Actual letter height remains roughly
45–48 texels: visibly smoother, still soft under extreme enlargement, not a
high-density UV rebuild. Independent matched native review accepted improved
AA both sides/LOD0–2; no new halo/clipping/shift or stripe regression observed.

Current native evidence `reference/cp126_wordmark/native_review` passed18frames
and installedSMmethod checks; radio/save/weather/VR/game performance remain
unproven by these Editor fixtures.25-file canonical recipe reproduction is exact:
`build_out/artwork126_wordmark_aa_v2/recipe-repro.json`. author_artwork_liveries.main
calls rehabilitate_front.apply_front which applies124charts,125physical+cab+
tender lining, then126repair_white_wordmark. Direct fresh AA recipe:
`tools/artwork126/wordmark_aa.py --source <125v2 pack> --out <fresh stage>`.
No new shader/DLL/UV/model/AO or installation changes. Public ZIPs unchanged.

Gallery now links `stripe_correction.html` and its WhiteLine overview image is
updated to final126. All copied PNG provenance is recorded. Reports:
`reference/cp125_white_stripe/white-line-repair-report.md` and
`reference/cp126_wordmark/wordmark-aa-report.md`.

## Targeted repairs staged for review — checkpoint124 — 26 October 2026

User accepted the cubby, handwheels and overall geometry. This work addresses
only the five subsequent corrections plus the specified black plastic tread
caps. No installation or public release ZIP was requested for this turn.

Current review candidate:
`build_out/artwork124_combined_v2/Wardale 5AT/ccl_bundle`
SHA256 `ab465a6925aed2880586a0953e8b5127c3ee391d0a2dbbc83853760b2e18290e`
CRC `1809884583`. Package metadata remains staging input metadata, not a newly
numbered Nexus release. Do not upload this development folder as a release.

Installed bundle remains checkpoint122, SHA256
`872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b`,
version1.0.2-part2-test. Published release ZIPs remain unchanged.

1. Controls:42 MeshFilter references recover seven original release101 lever
visuals (regulator, both brakes, whistle, cylinder cocks, damper, blowdown).
This is recovery of earlier visuals, not a claim of newly polished controls.
Original coarse end caps remain. Accepted handwheels/cubby/window are retained.
The isolated native recovery fixture passed69 checks; three matched control
renders are byte-identical to101 baseline. No throw, pivot, grab or input tuning.

2. Front paint: precise UV/material region split at worldZ6.10 puts the side
colour break through the upper step. Yellow mainface and blue lower apron in
DVRT New match the latest supplied artwork; DVRT retains its dark palette.
Restore source114 first: source116 already contains the rejected broad yellow
mask. Native BC7 2048 maps, packed normal channels, mip metadata and tiled detail
are preserved. Corresponding integrated 2K PNGs are corrected. Yellow/blue donor
footprints remain191x85 /191x113px at2K: this is compatible localized repair,
not a global high-density repack or new space for fine unique nose lettering.

3. Inner well and step pockets use an independent constant dark-grey second
submesh/material on all three front LODs. They no longer sample body paint.
Black tread caps are separate fitted geometry,8mm thick with2mm bevels, on both
sides under deflectors. Native LOD, damage/repair and walk/item paths included.
Three cap renderers (one per LOD),3968/2040/1208 triangles, two native colliders.
Front seam splitting increases vertex storage; exact costs in the review report.

4. Lower deflector holes: both sides/all LODs,138x260mm,40mm forward and55mm
down relative to earlier lower holes. Upper120x230mm holes unchanged. At least
100.15mm metal at outer edge,320mm bridge;165 clear rays and69 former-hole
closure rays per side/LOD passed. No second overlapping cut remains.

5. Removed incomplete decorative heater union pipe stubs on both sides/all LODs.
They had no simulation function.120 triangles removed per LOD; saddle bolts and
handrail bosses remain. Both sides now have direct exported visual evidence.

Validation on exact combinedv2: native repair fixture33 checks passed, including
24 cap collision rays and actual installed ExplosionModelHandler destruction
and full material-array restoration. Native DM3 fixture passed81 emission
transitions, outward glass/collider checks and bindings. Actual installed Skin
Manager ApplySkinProvidedTexture passed6 properties per built-in theme and10
per separate4K theme;43 private AO maps retained for each. These are isolated
Editor/native-method tests, not full radio/paint-can/save lifecycle acceptance.
Fresh final fixture logs contain no compiler errors, exceptions or assertions.

Independent visual review inspected front/all LODs, grey well, lower holes,
solid cap edges/both sides and both former-stub areas. No targeted clipping or
colour leak observed. Actual unmodified Unity PNG gallery:
`C:/Users/USER/Desktop/5AT Targeted Repairs 26 Oct 2026/index.html`.
Detailed report/evidence: `reference/cp124_combined_v2/targeted-repairs-report.md`.
Independent raw audit passed with a packaging note:66 allowed serialized objects
changed,23 added, none removed;696 interactions and all original AO are exact.
New local references resolve and runtime DLLs are exact. The only configuration
difference from installed122 is the staging Info.json Version noted above.
Evidence: preservation-audit.json and final-review-summary.json in that folder.

Separate corrected4K pack remains staged at
`build_out/artwork124_concept_textures/5AT_Artwork_Concept_Liveries_4K`.
Six engine maps changed; twelve cab/tender maps retained. Canonical skin-work
rehabilitate_front.py now reproduces the bounded chart recipe byte-exact.
4K gloss highlights and stripe wear remain finish/style review limitations.

Old baked AO is deliberately retained unchanged at the user's request; no fresh
AO bake. Live continuous motion, rain, save/reload, radio repaint, VR and frame
time remain game-test acceptance items. No new DLL, shader or dependency added.

Reproducibility: tools/artwork124/{control_recovery,front_finish,caps_stage,
exterior_detail_repair,front_textures,compose_repair}.py and receipts pin their
inputs. Correct final composition uses front_uv_pilot_v3 -> front_caps_v3 ->
combined_v2. The first front pilot/v2 and combined_v1 are REJECTED diagnostic
history for lower-face colour gaps. Never install them. Native source includes
hole/pipe corrections and excludes recovered levers from blanket bevels;
front UV/grey/caps are guarded exported-bundle postprocessing. A fresh unguarded
full Unity rebuild alone does NOT reproduce checkpoint124. Use the recorded
pipeline and revalidate the exact resulting bundle before replacing this stage.

## Latest user correction brief — 26 October 2026 — investigate and plan FIRST

User ACCEPTS cubby, overall model geometry and handwheels. Freeze those accepted
features. User requests five targeted corrections, explained/planned one by one
before implementing. No model edits/rebuild/install done in this investigation.

1 Non-handwheel controls sometimes look worse than earlier versions. Independent
source audit confirms blanket1.5mm/3segment/13degree bevel plus weighted normals
(cab_control_bevel.py), rather than improving cylindrical silhouette. Regulator
has24 tiny reversed-normal faces vs0baseline; some bevel tangents skewed. Tiny
affected areas do not explain all subjective quality loss. All696 interaction
objects exact; original release101 visual meshes still retained in installed
bundle. Plan restore earlier non-wheel visuals as baseline, preserve accepted
handwheels, and compare regulator/brake/whistle individually before selective
cosmetic work. No throws/grab/input/functional changes.

2 Builtin front paint: pixelation/bleed/patchy yellow and wrong colour boundary.
Prior newfront maps reused oldchart footprints then broad recolour, leaving
complete PBR/density/edge acceptance unfinished. User's newest exact reference
codex-clipboard-5a6b55cf-b43c-4048-8bb5-7d6c0a6ae5d5.png shows yellow down main
front face, retained BLUE lower apron, and forward side boundary crossing the
middle of upperstep. Add THICK BLACK PLASTIC tread caps on actual upperstep
surfaces beneath deflectors: physical thickness/finished edges, not paint only.
This latest supplied crop is governing finish reference; not all artworks have
identical extent. Fix native2K and integrated SM maps together, both builtins,
plus separate4K paints where same revised face is used. Preserve oldskin IDs/UVs
elsewhere. Need adequate density and full albedo/normal/metal/smoothness review,
native exported closeups/mips/repaint proof. Existing AO retained, no freshbake.

3 All INNER surfaces of cutout/well beneath boiler darkgrey, distinct from outer
yellow body and BLACK plastic treads. Confirmed prior front_paint_mask.py34
explicitly forcepainted every newfront face, including cavity returns; that
was an overly broad interpretation. Plan explicit inner receiver assignment
with existing appropriate darkgrey material/submesh, no repaint colour leaks.

4 Lower deflector hole BOTH sides down+forward and slightly larger than upper;
upper opening unchanged. Current CutDeflector106 uses140x250mm rectangular
opening (z6.640..6.780,y2.180..2.430,r12mm); previous checks only proved openhole,
not proportions/location. Plan measured ortho overlay, roughly10–15% larger as
starting target, then edge/bridge thickness and allLOD proof. No broad redesign.

5 Repeated silver protrusion IS new decorative casing-union hardware, NOT cab
manifold. Confirmed installed meshes exactly match cp113_fittings_v3 arrays.
Source Proto5ATArtwork106.cs295 hardcoded3point path and hex sleeve. Elbow
~47.68mm below boiler skin; open endpoint~43.69mm outside; sleeve centre7.25mm
below with28mm radius. Crossover causes both visible fragments in screenshot.
Source intention is visual heaterunion only; no functional/control/physics
role or established engineered pipe route. Prior clearance script line14
EXCLUDES this feature group, so numerical PASS never covered it; visual review
missed it. Plan REMOVE mirrored incomplete route across3LODs, retaining saddle
bolts. Remove first60tri of each 'casing unions and saddle fasteners' group;
LOD0 starts2304/4860,LOD1 1536/3324,LOD2 1024/2300.120tri perLOD. Also remove
only generating path/tube/sleeve statement so fresh exports do not reintroduce.

Show separate before/after evidence for each correction. Passing export or
numerical checks is not visual acceptance. Do not silently bundle unrelated
casing reshaping, freshAO, control tuning or gameplay changes into this repair.

## Visual evidence review — 26 October 2026 — user doubts finish quality

User requested actual3D renders to judge the work. No geometry/texture/install
changes authorized or made during this evidence pass. New Editor-only helper
Proto5ATInstalledVisual123.cs renders the installed bundle directly, verifies
SHA872df17..., and produces matched earlier1.0.1 vs installed clay views plus
AO-on/off current material views. Final clear front-lit outputs are in
reference/cp123_installed_visuals_v2 (first dim set retained separately).
Cab renders from exact installed bundle: reference/cp123_installed_cab_views.
Cab helper studio key now faces backhead for control context and has a neutral
reflection cubemap; these are evidence-only settings, not exported changes.

Portable44-image gallery on Desktop/5AT Installed 3D Review 26 Oct 2026/index.html.
Images are byte-exact copies of Unity PNGs. manifest.json lists original paths
and hashes. Includes actual-material exterior, matched older/current geometry,
forcedLOD2, controls before/after, rear door/CUBBY/gauge and current4K themes.
Gallery recipe tools/artwork112/visual_gallery123.py. No AI image generation
or retouching. Cubby lamp/gauge states are forced studio poses and labelled.

Fresh independent visual review supersedes earlier broad polish implications:
- Front ramps/side joins of twin casings retain slight creases in clean clay;
  forcedLOD2 has angular ends/crest. These are geometry/normals/silhouette.
- Yellow nose patchiness and gloss wipes persist with AO OFF, largely vanish
  in clay. They are finish/map/material issues, not solely retained AO.
- Broad front sweep and flush lamps look coherent in these angles. No obvious
  raised pods/open rims/cover penetration; unseen underside contacts unproven.
- Lining scratches and retained-AO rectangular dark patches remain visible.
Do NOT call entirePart2 polished or release-ready based on numerical fit tests.
User now has images to judge; no new fixes were made to hide these findings.

## INSTALLED — 26 October 2026 — user requested current122 installation

Game confirmed closed before file replacement. Current installed main mod:
B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT
UMM version1.0.2-part2-test. Exact accepted122 bundle SHA256
872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b.
Separate concept4K pack installed in Mods/5AT_Artwork_Concept_Liveries_4K,
version1.0.0-test, with both new themes. Existing older skin packs untouched.
Main45files and paint25files all SHA256 verified against installation staging.
Receipt: build_out/install122_part2_test/INSTALL_RECEIPT.json. Frozen122 source
bundle and public release ZIP unchanged. PART1_TEST_NOTES removed from install,
PART2_TEST_NOTES documents current test scope, retained old AO and open finish
items. These are local test versions, not a completed Nexus release.
This supersedes all older 'Part2 not installed' statements below.
UMM main/dependencies already enabled; added explicit enabled ModParams entry
for new concept4K pack. No changes to other mod enable states.

## Latest confirmed candidate — checkpoint122 completed

Dark silver lamp interiors are now implemented and visually accepted across
all3LODs by the independent reviewer. Correct final candidate:
build_out/artwork122_dark_reflectors/Wardale 5AT/ccl_bundle
SHA256872df17d1e3b63ec2281c5c3393a9623ae66974f505e9f95e1893ae88b44f95b
CRC1158196801. Four permanent visible backing plates use existing
Polish_steel_dark,1mm behind cosmetic glass /2mm behind active sourceglass.
The patterned native-material glazing remains visible and flush.122 replaces
the rejected119/120/121 reflector depths/attachments. No rear optics changed.

Final122 native light fixture passed81 emission transitions, native CRC load,
27field/38renderer bindings,16authoredfront+22nativerear meshes, unchanged
beam rotations and16collisionray samples. Actual122 SkinManager optional4K
fixture completed both themes,10 properties/theme and41 private AO maps
retained. Latest exact122 builtin2K SM fixture PASSED both themes; inspect result
reference/cp122_dark_reflectors/builtin_SM/native-skin-review.json.
Evidence current122 native_review,light_fixture,concept_SM,builtin_SM folders.

Installed bundle independently rechecked remains originalPart1 SHA02894cd...
No Part2 install/publicZIP. Current weekly meter25% remaining,22% floor still
binding. User did NOT request changing any controls or fresh AO in this pass.

DraftUV kit has been regenerated against candidate122 hash (paint geometry
snapshot114 remains valid; new steel/glass do not use the paint atlases).
Independent concepts review found coherent lining/wordmarks, but thin lining
scratches and glossy nose smears persist with AO OFF. These are paint/PBR
finish observations, not a reason to alter retained AO. Old/new front edge
seams and legacy failed-chart visibility review remain OPEN before calling
the entirePart2 release finished. No live radio/save/weather/VR/performance
acceptance inferred from these exported static fixtures.

Final4K albedo hashes: RoyalBlue e9f4cc1c12f1561d4dfeba44f5c8ebebbfe5b0286d83965713beb424bad2f253;
WhiteLine c6635c19985b1678399a650b4cb9a0141847279c8c6d4ab8302ab79d40d07b53.
Exactly the PNG copies imported for final122 SM previews. An unnecessary
one-off mask rerun changed22/3edgepixels; reverted from the tested import PNG
copies. Manifest refreshed without recolouring. rehabilitate_front.py
--refresh-only updates metadata without another paint pass. Apply front delta
ONCE to freshly authored maps, as author_artwork_liveries.py already does.
Repeated fractional boundary blending is not an idempotent generation workflow.

## Checkpoint 122 — 26 October 2026 — front paint, reflectors and draft templates

Weekly floor remains22% REMAINING. Latest observed26% remaining. Nothing from
Part2 installed or packaged as final. Keep previous baked AO exactly as asked.

118 front repaint succeeded: SHA839a51ba43df2ad2ec4b9ecb883e7b985921623d2c3ff3d8cc6f695a27fdfb2c
CRC1243030394. Native visual review in reference/cp118_front_paint/native_review
shows continuous yellow, no broad blue breaks. Fine old/new front edge seams
remain visible even with diagnostic solid material, so final seam acceptance
is OPEN. Existing richer PBR/AO maps untouched. Native and integrated external
2K DVRT_New albedo updated together. Installed SkinManager method checked both
built-ins:6 property replacements/theme,41 private AO maps retained. Evidence
reference/cp118_front_paint/builtin_SM/native-skin-review.json. This is not a
live radio/paint-can/save lifecycle test. No new paint loader DLL required.

Independent reviewer accepted fittingv3 across all3LODs (covers/straps/saddles/
bevel heads), close front glass reads flush; lowerLOD rim review still open.

LATEST USER ADDITION: dark silver interior behind front light lenses. Existing
Polish_steel_dark material reused for four authored backing disks. Reject119
and120: backs were under hidden source-head branch, not visible lamps. A
diagnostic proved active=False; our initial depth/occlusion explanation was
incorrect. Stage121 fixes branch but its backing lies in FRONT of permanent
cosmetic glass, obscuring the lens pattern; reject that depth. Stage122 now
uses visible cosmetic branch, backing1mm behind cosmeticglass /2mm behind
activeglass. tools/artwork112/reflectors119.py currently targets stage122.
Stage122 export/visual review pending at time of writing. Confirm receipt.
All original lens materials, HeadlightProxy fields, beam transforms unchanged.

121 light fixture passed native CRC load,27 field grabbers,38 renderer grabbers,
16 authored front meshes plus22 native rear mesh grabbers,81 native emission
transitions and16 front collider ray hits. See reference/cp121_dark_reflectors/
light_fixture/native-result.json. Repeat on final accepted reflector candidate.

Both separate4K draft engine albedos now have native4K front mask correction.
Reproducible helper rehabilitate_front.py integrated into author_artwork_liveries.py.
Files/receipt in 5AT_Artwork_Concept_Liveries_4K_Work. Prototype only, final
4K visual acceptance OPEN. Initial119 SM review ended during WhiteLine import
without receipt; do not treat as pass. Retry121 review underway; see its log.
Avoid concurrent heavy Unity4K imports and UnityPy bundle exports where possible.

Draft Paint Kit Artwork Part2 created separately; original Layout2 kit intact.
Native2K/4K UV overlays, blank canvases, engine/cab/tender OBJ+MTL and actual
coverage/density report. tools/artwork112/paintkit120.py. NOT final acceptance:
old charts contain396 engine,93cab and1282tender collapsed nondegenerate UV
triangles. Cab exceptions are tiny control bevel fragments; engine chassis
collapsed area totals~.0339m2, tenderbody~.221m2. Visibility/paint implications
need review before accepting exceptions. New front/casing charts have no
collapsed triangles. Retained legacy overlaps are not an unrestricted unique
painting layout.4K occupancy engine58%,cab78%,tender77%; do not advertise a
globally optimized repack or zero failures. Existing UV protection remains.

## Checkpoint 118 — 26 October 2026 — new usage floor and front repaint correction

LATEST HUMAN LIMIT: stop BEFORE weekly remaining usage reaches 22 percent.
The first check after this instruction was 27 percent remaining (73 used).
This replaces all older usage instructions below. Keep checking during work.

No fresh AO; retain all original baked AO data/settings. Part 2 is staged,
NOT installed and NOT release-ready. Installed Part 1 and public ZIP frozen.
Built-ins remain in main package; optional two-theme 4K pack remains separate.

Most recent completed stage before this checkpoint:
build_out/artwork117_front_paint/Wardale 5AT/ccl_bundle
SHA256 50d119a775196d8b32eb5a2d1bba72ebb2090584489d6e7dfcdc3c8e3ef1a4e0
CRC 2499973442. It includes front UVs, fitting v3 and flush custom glass.
Native review: reference/cp117_front_paint/native_review. REJECTED paint:
blue slivers/tonal streaks persist at Boolean cutout returns. Diagnostic
solid albedo is clean while disabling normal/metal/detail maps is unchanged,
isolating paint coverage rather than those richer PBR maps as the cause.

Stage 118 is being authored from immutable stage116, not painted repeatedly
over117. front_paint_mask.py now includes ALL new-front cavity/return charts:
Boolean exterior fragments can share those charts. The user's whole-front
yellow requirement overrides our earlier assumption of blue recesses.
front_paint_stage.py targets artwork118_front_paint and forces uniform subtle
yellow across new surfaces (variation limited to .992–1.008 in linear data).
Old charts elsewhere, all normal/metal/detail/AO data, original UVs, shaders,
runtime DLL, beam transforms, controls and physics remain protected.
Actual reloaded bundle/render review still required before acceptance.

Stage116 flush glass: author-owned curved disk meshes follow existing front
shoulders at +0.4 mm; native DM3 material bindings retained. Only front native
MeshGrabberFilter components removed so CCL cannot replace the curved glass.
Rear grabbers and beam transforms unchanged. See tools/artwork112/lens_*116.py
and build_out/artwork116_flush_lenses/lens-receipt.json. Native117 previews
load successfully, but light-state/side clearance/global-reference checks
remain pending. Native DM3 inspection assets MUST NOT ship in source release.

Fitting v3 clearance checks passed, independent visual review requested from
existing front_independent_review agent against117 close images. Remaining
Part2: finish front visual acceptance, actual Skin Manager built-in2K repaint
check, update/review optional4K front paints, produce current2K/4K paint kit,
final contract/LOD/light validation and handover. No install approval inferred.

## Checkpoint 113 — 25 October 2026 — unlimited continuation, AO explicitly retained

James removed the usage limit and authorized completing fitting repairs and
the remaining UV / paint work. NO new AO pass: on direct clarification James
said to retain the previously baked AO, accepting its mismatches to judge
in game. Preserve existing AO textures/settings/old UV2 exactly; do not disable
them in the delivered build. AO-off preview fixtures remain diagnostics only.
Built-in DVRT / DVRT New stay in main package; two concept paints are separate
optional4K pack. All work remains staged; Part1 installation/publicZIP frozen.

Continuation in tools/artwork112 and references cp112_part2 / cp113_fittings*.
Targeted fitting v2 fixed cover and plate clearance/smooth shading, confirmed
by independent reviewer; that reviewer rejected full acceptance due to LOD2
strap cuts and open-looking heads. V3 therefore tessellates straps against
each LOD's full visible casing/boiler envelope and adds closed bevelled heads.
Source canonical Proto5ATArtwork106.cs now partial, with Proto5ATFittings113.cs
providing native receivers/export. These are Editor helpers, no new runtime.
V3 staging source includes the front-UV pilot; review still pending. Do not
use earlier rejected mesh candidates as a release merely because checks pass.

Explicit front UV pilot artwork114_front_uv_pilot SHA
a63f155d136ccee4e7760dbad8411097f7cd466f41a4eefd5acfba8a3c9ac96e,
CRC1408985132: only front3meshes/3renderers changed from fittingsv2. Original
positions/normals/AO fields unchanged, no tangent fallbacks. All3LODs now have
zero collapsed UV area. Underside was initially misclassified as side because
its corner vertices share side boundaries; corrected using face orientation.
Nose/roof/side median4K density approx184/170/197texels per metre; inner/back/
underside lower priority approx77. This is NOT final visible-density/PBR/paint
acceptance. Main built-ins still need front repaint rehabilitation and actual
new4K pack mapping/lining review. See newer continuation receipts and logs.

## Checkpoint 112 — 25 October 2026 — Part 2 UV and paint pilot in progress

CURRENT UPDATE: read reference/cp112_part2/CURRENT_STATE.txt before continuing.
It records the successful casing-only native UV/PBR pilot, separate4K draft
review, subsequent user-reported fitting intersections (confirmed, NOT fixed),
and Editor warning cleanup. No Part2 installation/release or fresh AO.

James authorized Part 2 after the Part 1 installation. Prioritize useful
texels per visible metre, retain the existing skin ecosystem and use the
local skinning pipelines. DVRT and DVRT New MUST remain built into the main
package and be rehabilitated to the new model. The two concept liveries are
a separate optional 4K pack, not replacements for the built-in paints.
Main built-ins retain their existing 2K resolution unless James changes it.
Weekly stopping floor remains 45 percent remaining (55 percent used).

Installed Part 1 and public 1.0.1-beta ZIP remain frozen. All Part 2 work is
staged under tools/artwork112 and reference/cp112_part2. No Part 2 install
or public ZIP has been made. Existing Layout2 UVs/maps are protected; author
new paint UVs only on the six new front-shell/casing meshes. Reuse the native
body material and existing paint substitutions so both built-ins follow.

Rejected diagnostic pilot: build_out/artwork112_paint_uv_pilot_LOD0.
Native exported-bundle reload proved both paint bindings/full PBR reach the
two new LOD0 renderers, but actual renders show ragged colour boundaries and
unrelated atlas samples. This is NOT paint-ready. Nearest-surface projection,
unbounded donor UV extrapolation and follow-up LOD chart clamping were
rejected. Do not install, release or treat numerical UV checks as acceptance.
Next approach: explicit panel/casing parameter mapping inside verified atlas
footprints, followed by actual built-in/checker GPU previews. New private AO
charts and the separate concept-pack acceptance remain later work.

Evidence: reference/cp112_part2/native_paint_pilot/review.json and its images;
paint-input.json records the locked materials, source hash and target IDs.
Only four IDs changed in the rejected LOD0 pilot; all other objects and old
geometry/UVs/PBR assets remained exact. This preservation proof does not
establish acceptable appearance. No new shader or runtime dependency needed.

## Checkpoint 111 — 25 October 2026 — Part 1 test build installed

James explicitly requested "finish part 1 and install now down to45pc".
New budget floor is45percent REMAINING on the weekly meter, superseding the
old50percent floor. This request authorizes the local test installation;
Part2 UVs/textures/skins/AO remain deferred.

Installed version:1.0.2-part1-test (distinct local UMM metadata, NOT a Nexus
release promotion). Target:
B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT

Gameplay bundle is BYTE-IDENTICAL to the cp110 combined/validated candidate:
SHA25602894cd3a74bc05c0cade4516f90def56a56fdab977a27f6e0b2e38e3669b51d
CRC1304717297;82,170,151bytes. No extra rebuild or functional change was needed.
Native fixtures69cab/81lamp transitions,16front collider rays, independent
geometry/glass visual review and696protected interactions remain applicable
to this exact installed bundle. These remain isolated/static validation,
not a claim of a completed in-game moving/rain/VR/save/performance test.

Prepared installation source:
build_out/artwork106_part1_install_test/Wardale 5AT
Adjacent install-source.json and install-receipt.json document all45files.
Game closure verified with elevated native process inventory immediately
before mutation. Per-file temporary copy/hash/atomic replacement used.
45installed files hash-verified:17changed/added,28already exact. Updated local
UMM version and added PART1_TEST_NOTES.txt; runtime DLL unchanged. Removed only
three explicitly named obsolete Unity sidecars (ccl_bundle.manifest,
Wardale 5AT, Wardale 5AT.manifest), whose old build metadata was stale.
No extra rollback copy and no new release ZIP. Other mod folders untouched.

Part1 model/native cab work is complete for user gameplay testing. Known
limits stay explicit: new cladding/casings have provisional plain materials
until Part2; moving rear-door pane remains through ordinary global window-
break events, but weather shading works and exploded variant omits it.
Existing startup/operation and original control throws/grabs/tuning/physics
unchanged. Do not resume Part2 or publish the test install without direction.

Public1.0.1-beta releaseZIP and frozen accepted f68 source remain preserved.

## Checkpoint 110 — 25 October 2026 — Part 1 combined candidate validated, not installed

Part1 model/native-cab scope is assembled and checked. James's current budget
floor is50percent REMAINING weekly. Last tool check49used/51remaining; stop
here at the completed Part1 checkpoint rather than starting Part2. All agents
finished. NO installation or new release ZIP was made. NO fresh AO, texture,
skin or paint-UV authoring. Part2 remains explicitly deferred.

FINAL PART1 CANDIDATE
build_out/artwork106_part1_integrated/Wardale 5AT/ccl_bundle
SHA256 02894cd3a74bc05c0cade4516f90def56a56fdab977a27f6e0b2e38e3669b51d
CRC1304717297;82,170,151 bytes (+4,331,505 versus accepted f68).
Receipts FINAL_CHECKS.json and lens-receipt.json adjacent to candidate folder.
Info/docs are frozen1.0.1-beta copies; this is NOT a promoted/release package.
New cladding/casings have provisional flat finish pending Part2 UV/paint work.
Do not claim current skin ecosystem fully covers these new unpainted surfaces.

Combined native validation on THIS exact file
- Actual CRC reload and27headlight-field/38renderer/38mesh native DM3 bindings.
-81 actual installed DV Headlight.ToggleEmission transitions; every glass
  points out of its vehicle, original beam rotations/configuration retained.
- New front-shell LOD0 MeshCollider shared exactly with visual shell in BOTH
  native walk/items groups;8 actual MeshCollider ray hits per group passed.
-69 native cab/export/proxy assertions passed on combined bundle: CUBBY
  defaultoff/no save, MAIN/battery gating, broadcast/disconnect/proximity,
 7W demand and downstream zero draw when supplyoff; tender water reader/gauge.
-696 original interaction objects byte-exact against frozen baseline.
- All9035 original objects accounted for;370 additions. Every old mutation
  lies in declared stage receipts.106 materials,49 textures,10 shaders,
 55 audio clips,10 animation clips,2 animator controllers exact. Runtime DLL
  and every non-bundle package file exact. Public ZIP8d81 and installed f68
  verified unchanged.

Evidence: reference/cp106_artwork/integrated_review/native-result.json and
native_DM3_front_off.png/native_DM3_rear_off.png; integrated_cab_review/
review.json and actual views. Editor logs integrated-review-editor.log and
integrated-cab-review-editor.log. Tests are isolated native-method and static
exported-bundle/GPU fixtures, NOT continuous game/VR/rain/save/performance
acceptance. Actual moving-train playtest remains required before release.

Fresh independent review was requested directly by James and performed by a
fresh agent, not the first modeller. Full receipt independent-front-review.txt.
V5 oval applique rejected; V8 blank surface accepted after actual boundary
stitch; V11 circular openings/lips accepted; FINAL combined native DM3 glass
fit accepted in actual image (no clipping, pods or rim intersections). This
accepts geometry/fit in specified views, not paint/material completeness.

Final exterior source/support: geometry_v11_final_optics/ (stable manifest
039643ee46d5d482cc82cb4a6395b07a30992f8886196e6a8c4bb5ec926dde80,
support738fdd082a86789db56958768bae494756086653ab4d8e95c220e943d429b020).
Includes paired smoothly seated casings, restrained fittings/pipe clamps,
long swept front, circular recessed lamps/thin conforming lips, both lower
deflector cutouts. Shell9902/4204/2032tri; lips4096/1920/768tri. All6closed
manifold and4aperture rays at all3LODs passed. Microscopic positive-area
boolean faces reported (9LOD0,1LOD2), not silently dropped or treated NaN.
40mm join strip moves bounded old positions up to39.001mm; source UV values
remain exact, split points inherit barycentrically. Unity promoted4fairing
UV0streams fromVector2 toVector4 with ZERO added components; root compared
all original components exactly before accepting this harmless promotion.

Final cab source/stage: artwork106_cab_refined_v10, SHA d4591d088e89078deca5a909a27664593ce94fc118c27130b115890871081faf,
CRC3081639312; integrated with cab_stage.py --geometry. Rear-door-only aperture,
seal/native weather glass; CUBBY switch left of door, tender downward light;
live normalized0–100waterdial; WATER/HANDBRAKE/FUEL labels from existing
atlas. Original source controls/colliders/throws unchanged, eased grips plus
27analytic circular rim variants (old chart interpolation, no unwrap).
Matched visual comparisons cab/refined_views/geometry_handwheel_*.png.
Stored control visual variants86:23,052→171,260verts;17,472→222,456tri across
allnormal/exploded/LOD states. New buffers10,745,080B (~10.25MiB) may also
retain readable CPU copy; existing draw/material-slot counts unchanged. These
are stored totals, not simultaneous visible cost or measured frame time.

Known native limitation: moving rear-door pane stays intact during ordinary
window-break events because main-car breaker cannot safely reference a
separately instantiated external-interactables collider. It moves/weather-
shades correctly and is omitted from exploded door derivative. No runtime
workaround or moving of existing interaction roots was added.

Reproduce in fresh output dirs, sequentially:
tools/artwork106/stage_geometry.py --geometry reference/cp106_artwork/geometry_v11_final_optics --out <exterior>
tools/artwork106/cab_stage.py --source <exterior>/Wardale 5AT --out <cab> --geometry
tools/artwork106/stage_lenses.py --source <cab>/Wardale 5AT --geometry reference/cp106_artwork/geometry_v11_final_optics --out <integrated>
All argv paths must be absolute/quoted on Windows. Current receipts establish
exact staged result; never overwrite frozen f68/public release for convenience.
Native lens fixture native_DM3_inspection_only is LOCAL GAME INSPECTION ONLY,
never include it/native textures/shaders in release. Final package uses CCL
grabbers, no new runtime DLL/dependency. Lens native basis/stock front depth
is fitted via explicit glass_front_centre; no double-recess or beam tilt.

Next authorized work needs James's direction for Part2 UVs/paint/AO or a game
test/install; do not infer release readiness or resume deferred texture work.

## Checkpoint 109 — 25 October 2026 — fresh independent front review, active work

James subsequently imposed a NEW floor: stop at 50 percent REMAINING in the
weekly window (50 percent used). Supersedes cp108's unlimited continuation.
Latest root tool check:46percent used/54remaining. Root is monitoring it.

James explicitly requested a FRESH agent after rejecting V5 lamp cheeks.
Independent reviewer /root/front_independent_review inspected the user art,
V5 and actual V6 renders/source. Durable record:
reference/cp106_artwork/independent-front-review.txt.
V5 oval applique/pods and radial pinches confirmed geometry/normal defects,
present with normal maps OFF. Never stage/install V5 as accepted geometry.

V6 replaces the complete upper front with a smooth analytic U-shell/Bezier
loft. Actual clay in geometry_v6_blank_loft is much closer to the art and has
NO radial lamp pods, but NOT ACCEPTED: visible cap crease/lower crack/rear
join. Reviewer found exact endpoint-normal issue, a4mm premature plan-curve
clamp, and6–10mm mismatch with frozen Proto5ATModelPolish offsets. Corrected
endpoint/join work is in progress. Circular optics must sit recessed in the
true tangent plane, not be intrinsically squashed0.82 as in rejected V5.
Review blank clay before adding holes/optics. No final front acceptance yet.

Native DM3 root work: unity_src/Editor/Proto5ATNativeLens106.cs exported
native_lenses/artwork106_native_lens_support; stage_lenses.py adds native
CCL material/mesh grabbers without runtime DLL or shipped game textures.
native_lens_review_assets.py creates LOCAL-ONLY installed-resource fixture
native_DM3_inspection_only, never for mod payload. First exported CCL fixture
passed27field/38renderer/38mesh bindings and81 actual native DV
Headlight.ToggleEmission transitions. That did NOT prove glass orientation;
root caught inward-facing front glass in the image, fixed parent-basis sign
in stage_lenses.py and staged artwork106_lens_fixture_v2 (755e7dda...,CRC
4205151811). Updated native reviewer now asserts outward facing. V2 native
rerun and final geometry fitting remain pending. stage_lenses --geometry
consumes actual lamp_mounts for circular tangent-plane alignment. All lamp
beam roots/configuration remain exact. First fixture is not visual acceptance.

Root stage_geometry.py now supports lamp_cheek_meshes, transform_patches,
and ONLY two declared exterior collision-source mesh changes:
-955650494949873003 fairing_valance,932982844613346071 front_lamps.
No cab/control collider changes allowed. This expanded stager still requires
run/reload on a visually accepted final geometry manifest; not yet completed.

Cab worker now has native7W cubby load, off-on-load control and diffuser,
separate distance gate, corrected existing-atlas labels/percentage water dial,
sealed moving rear-door glass and visual-only control bevels. Latest reported
staged v8 adds~3.2MB compressed;696 protected interaction objects exact. Actual
native methods/images are queued behind the short blank-front correction.
Important confirmed limitation: existing breakable windows are in main-car
prefab, moving rear door in external-interactables prefab; direct controller
reference remains prefab asset, not separately instantiated collider. Removed
unsafe cross-prefab reference. Rear door pane uses native weather, moves with
door, and is omitted on explosion; ordinary window-break events retain it.
User requested fitted rear window, not breakability; no new runtime workaround.

Installed/public frozen bundle f68 and1.0.1-beta ZIP8d81 SHA verified unchanged.
No install/release ZIP, no AO bake, no texture/skin/paint-UV work performed.

## Checkpoint 108 — 25 October 2026 — Part 1 resumed, usage floor cancelled

James explicitly cancelled the usage block and requested continuation. The old
67-percent weekly stopping rule no longer applies. Native lens donor confirmed
as DM3. Continue geometry, restrained fittings and native cab features only;
NO AO, texture/skin work or new paint UV authoring in Part 1. Public release and
installed f68 remain immutable. No install is authorized by this resume alone.

Geometry worker is replacing rejected V4 lamp warps with proper new cheek
topology/apertures, retaining accepted V3 casings/sweep and V4 lower deflector
holes. Cab worker is correcting mirrored labels, finishing native cubby/load
and water-gauge checks, rear door glazing and visual-only control smoothing.
Root is binding native DM3 lenses using supported CCL resource grabbers, as
verified against installed resources and working S34 implementation. No new
runtime DLL. This checkpoint records work in progress, not acceptance.

Evidence, receipts and final validation will be appended when available. The
old forced cubby renders prove placement only, not native electrical behavior.

## Checkpoint 107 — 25 October 2026 — Part 1 checkpoint at weekly usage floor

James resumed work and clarified weekly allowance only. Latest authorized stop
is67percent REMAINING (tool33percent used,10080minute window). Reached it; all
active workers interrupted and no new feature work authorized past this cap.
Owned pending cab preview had exited; no task Editor was left running by stop.
Do not infer project complete. Installed f68 and1.0.1-beta ZIP8d81 remain untouched.

LATEST SCOPE SUPERSEDES earlier plan: NO AO, NO texture/skin work, NO new paint
UV authoring in this task. Those are Part2. Preserve existing UV data when
possible. Existing early skin drafts are frozen, not finalized or packaged.

Exterior: geometry_v3 has dense seated casings, reseated bands/fixings,
long smoother fairing, generator/conduit seating, restrained hardware at3LODs.
New casings8192/2048/512tri, hardware3228/2176/1276tri. New casings have NOpaintUV,
provisional flat finish untilPart2. Actual26matched views includeclay/normals-off.
Staged v3 bundle: build_out/artwork106_geometry_v3/Wardale 5AT/ccl_bundle,
SHA24bc8cf39d3f6fdd268a188f19e35d870d848ea88ee5d8d45496669b144cc1e4,
CRC52701161. Intermediate only, DO NOT INSTALL.

geometry_v4 exports24meshrecords+16transformpatches. Bothnewlowerdeflectorholes
passnative ray/solidbridgechecks at3LODs. BUTFLUSHLAMPWARP IS VISUALLY REJECTED:
pinched/foldedfront/yellowpanels in candidate_front_clay.png. Native exporter
success does NOT imply visual success. Valid future merge is v3mesh/support
plus ONLY v4smoke_deflector3meshes. Do NOT stageallv4. Lampcheeks/apertures need
newproper topology, not morewarping. Source checkpoint/gate notes fromgeometry
agent must be read before rerunning. Rootstage supports per-row
support_bundle_path for this bounded merge; combinedfinalbundle notmade.

Lenses: user requestedstockDE3red/white front/rear. AskedwhetherDM3/DE2/DE6;
answer not yet received. CCLnativeMaterialGrabber/MaterialGrabberRenderer route
verified againstworkingS34 +currentGrabberProcessor; supported keys headlights,
headlights_lit,headlights_red,headlights_red_lit confirmed. NOT yetboundintobuild.
No newruntimeDLL is needed. Nativebeam rotations must stayindependent of glass
plane tilt and pointcorrectlyforward/backward afterflushmount changes.

Cab: reference/cp106_artwork/cab/NATIVE_PLAN.txt +native-inventory.json and
protected-control-baseline.json bind696oldcontrol/transform/collisionobjects.
NativeCUBBYcontrol/broadcast,MAIN-gateddownspot,water.NORMALIZEDneedle prototype
stagedandsave/reloadchecked. Newcab_geometry_v2 addslabelsusingexistingglyph
atlas,realrearDOORaperturevariants,seal/glazing/nativebreak-repairregistration.
Actualforcedoff/on+switchviews now in cab/prototype_views. Root caught mirrored WATER/HANDBRAKE/FUEL glyph orientation in the forced-on view; labels are NOT visually accepted and need face/UV orientation correction. Gauge face remains unticked/unpolished. These views doNOTprove
nativeelectricalsimulation/init, lamp consumption, loadreset orwindowlifecycle.
ControlVISUALsmoothing, gaugefacepolish, loadaccounting andfinalcabverification
remain incomplete. Existingcontrolthrows/grabregions/tuning mustremainexact.
No integratedfinalbuild, releaseZIP orinstallation was made.

AO tooling/earlychartpreflight is deferred. NO bake ran. Newao_preparefixed
inter-car AABBcheck (independentcarbakes) andNumPy2Dcrosscompatibility, but
newmaps/coveragehave notpassed. Do notresumeAO/skin/UVworkbeforePart2request.

## Checkpoint 106 — 25 October 2026 — artwork revision PAUSED at James's request

User approved the sketch with a slightly longer front sweep and authorized model
plus two skins, with an81percent usage ceiling. Later explicitly asked to PAUSE
and summarize after roughly1.5hours without useful visible progress. All3agents
interrupted; owned Unity artwork-export process38036 stopped. Do not resume
implementation, editor or bakes until James asks.

Actual state, not a finishedbuild:
- New unity_src/Editor/Proto5ATArtwork106.cs and projectmirror authored, but no
  geometry supportbundle/manifest/modelpreview exported successfully by pause.
  geometry-editor.log ends after Editor initialization; no geometry pass proven.
- New tools/artwork106/ao_prepare.py, ao_bake.py, ao_stage.py authored only;
  refreshed geometryAO not baked, finalbundle staging not completed or tested.
- Separate skinworkfolder under Derail Valley Skins/5AT/Projects/
  5AT_Artwork_Concept_Liveries_4K_Work has18 native4K maps,4skin entries,2themes,
  generator/file-channel assertions and2sideprojectiondrafts. These are existing
  geometry/Gbuffer layout proofs, NOT newmodel/nativeSMrender validation.
- No1.0.2-beta installer/releaseZIP, no game installation, no existingpack edits.
- Installed f68bee6b and public1.0.1-beta ZIP8d81cc45 verified unchanged at pause.

Usage communication correction: tool exposed onlyweekly window (13percentused
initially,15atpause); screenshot shows95percentLEFT in a different readout.
Root incorrectly presented13percent as the complete allowance and implied the
81percent ceiling was being reliably monitored. Do not conflate used/remaining
or availablewindows. Need clarify/evidence before promising a cap.

Mainfailure in this turn: too much setup and parallel scaffolding without
producing the promised actualmodelimages; do not call this a completedbuild.

## Checkpoint 105 — 25 October 2026 — artwork concept PAUSED for shape review

James authorized the artwork-based model/optional two4K-livery revision, then
asked to PAUSE once a basic front-step and boiler proposal could be sketched.
No model edits/build/install or skins made. Current installed/release remains
checkpoint104. Concept: `reference/cp105_artwork_concept/front-shape-study-v1.png`;
scope/source anchors/caveats in adjacent NOTES.txt. AI-generated drawing, NOT
a model render or dimensional promise. Simplified deflectors/gear/fittings and
illustrative stripe are not proposed changes. Await James's shape feedback
before implementation. Future work must preserve Layout2 paint/skin contracts,
physics and actual model identity, refreshing affected AO after geometry changes.

## Checkpoint 104 — 24 October 2026 — 1.0.1-beta Nexus package ready

James reports the installed checkpoint103 build "all works fine" and requested
the 1.0.1-beta release ZIP and changelog since 1.0-beta. This is user-reported
game acceptance of his test, not a claim of exhaustive VR/weather/persistence
or measured performance acceptance.

Release: `build_out/release101_beta/Wardale 5AT 1.0.1-beta.zip`.
SHA256: `8d81cc45e5fff5c6f81bccf7d57504a56c9dfaee8411e18eaf7e9adb63ea2159`.
123968195 bytes; 44 files in one UMM mod folder. Archive CRC and every archived
file SHA256 verified. No nested ZIPs, source, diagnostics, caches or stale Unity
manifest sidecars. Includes both 2K base paints, unchanged integrated runtime,
shader notices and all nine original startup-guide images in caption order.

Gameplay bundle is BYTE-IDENTICAL to installed/accepted checkpoint103:
f68bee6b69e6e79513b8b0b524293a8fed92c63349033e20aa2eedab587efa08;
native CRC3989831378. No Unity rebuild. Runtime remains 2c16e50c... as below.
Info.json public version is 1.0.1-beta; embedded authoring tag remains 1.0-pre5
by the established release-promotion method. Dependencies and IDs unchanged.
Installed game remains checkpoint103 with UMM display 1.0-pre5: this packaging
turn did NOT install or upload, and every installed file was verified unchanged.
Original 1.0-beta ZIP and all staging inputs remain immutable/verified.

Changes since 1.0-beta: restrained geometry AO across cab/body/tender/running
gear; brake-lever separation and larger grab areas; dimmer green indicators;
SANDER floor label and worn black/white striped pedal. No sounds, burner,
traction, brake-force or air-system changes. Braking investigation stays separate.
Read cp100 RESULTS for AO costs, distant fade and coverage/rendering limitations.

Reproducible packaging: `tools/package_release101_beta.py`. Exact file manifest,
baseline diff, provenance and acceptance limits: release101_beta/release-validation.json.
Laconic changelog: release101_beta/NEXUS_CHANGELOG.txt; player guide:
docs/README_101_BETA.txt. Canonical builder still requires separate AO staging;
do not rebuild just to alter the embedded version or lose the accepted AO data.

## Checkpoint 103 — 24 October 2026 — targeted cab fixes installed

James explicitly requested installation. Elevated process inspection confirmed
Derail Valley closed. Replaced ONLY Mods/PROTO 5AT/ccl_bundle with the tested
checkpoint102 candidate. Installed SHA256:
f68bee6b69e6e79513b8b0b524293a8fed92c63349033e20aa2eedab587efa08;
CRC3989831378; 77838646 bytes. All other installed files remain byte-identical,
including Wardale5ATPaints.dll, configuration, paints and UMM cache. UMM display
version remains 1.0-pre5; content now includes reviewed AO and targeted cab fixes.

Includes separated brake levers and larger grab areas with original pull points,
green indicators dimmed by75%, floor SANDER label and worn striped pedal paint.
AO and original mesh UVs preserved. Brake force/air simulation unchanged.
Receipt: build_out/cab102_candidate/installed-verification-20261024.json.
The public1.0-beta ZIP remains unchanged; no new ZIP or rollback copy created.
Checkpoint102's NOT INSTALLED statements are historical, superseded here.
Continuous desktop/VR interaction and actual night bloom remain game acceptance.

## Checkpoint 102 — 24 October 2026 — targeted cab fixes built and staged

James confirmed brake-lever mutual obstruction and small grab areas. Authorized
those fixes, reduced green-lamp glare, SANDER label behind the pedal on the floor
and worn black/white pedal paint without UV changes. He will investigate weak
braking himself: NO brake-force, air-system or other control tuning changes.

Candidate: `build_out/cab102_candidate/Wardale 5AT`, NOT INSTALLED or zipped.
Bundle SHA256 f68bee6b69e6e79513b8b0b524293a8fed92c63349033e20aa2eedab587efa08;
CRC3989831378. Receipt and hash-bound validation.json beside package. Actual
installed bundle remains checkpoint101's b779a3c8 AO; public beta ZIP unchanged.
Full evidence: `reference/cp102_cab_controls/REPORT.md` and `review/checks.txt`.

Train-brake lever raised65mm on a short steel spindle. Whole-lever grip boxes
have3mm margin, while separate empty transforms preserve ORIGINAL handle pull
points. All10101 one-degree angle pairs clear with19mm minimum vertical gap;
the frozen original positively reproduces the collision. Regular/exploded
interiors and native fallback visuals agree. Native destruction/repair burns
and restores the new spindle and private pedal material. No existing walking,
door, mesh collision, control IDs, input ranges or simulation definitions changed.

Green emission quartered to(.00625,.5,.0175); red FUEL CUT untouched. Actual native
IndicatorEmission OFF/ON MPB tests pass for all3 lamps. Test copies exported
named fields into the native writer; full CCL AutoMapper bootstrap is outside
the fixture. Day/night static captures omit actual game bloom/exposure.

SANDER plaque now horizontal behind pedal, face2mm above measured1.4m floor.
Pedal private1K albedo/linear metal-smoothness maps use native repeat+MainTex
scale(8.875,16.375): existing UV0/UV2 byte-exact. Twelve folded face charts have
>=20texel gaps,19.31% useful occupancy,8texel wrap dilation,11 BC7 mips; main
tread about165x406texels. Initial low-density preview rejected and retained.
No new shader/DLL/dependency. All original mesh/UV/AO texture/shader/audio/animation
bytes preserved. Small new spindle is AO-neutral. Two new textures total2.67MiB
payload; bundle+258724bytes relative to reviewed AO. No measured frame-time claim.

Canonical source in `unity_src/Editor`: Proto5ATCabPolish102.cs + Checks.cs,
Proto5ATBuild.cs hook, Proto5ATBurnerLabels.cs and Proto5ATAncillaryIndicators.cs;
mirrored into Unity project and compiles. `tools/stage_cab102.py` creates the
bounded derivative from immutable b779a3c8, preserving current AO. Plain full
production rebuild applies cab fixes but still needs the separate AO stage;
do not overwrite the tested AO candidate with a non-AO production build.
Native import reads ccl_bundle directly; stale Unity export sidecars omitted
from this candidate. SHADER_NOTICES.txt included.23 targeted fixture checks pass.
Remaining acceptance: continuous desktop/VR grab feel and actual night bloom;
stopping-force investigation remains James's separate task.

## Checkpoint 101 — 24 October 2026 — reviewed AO candidate installed for testing

James explicitly requested installation after the staged visual review. Game
was closed. Replaced ONLY `Mods/PROTO 5AT/ccl_bundle` with reviewed b779a3c8
candidate; full SHA256
`b779a3c88c0d2a1d2b2216d59c1583f17e2bce755cfad59a7a7670c986797037`,
CRC595630917. All36 other installed files verified byte-identical, including
runtime/config/paints and existing UMM cache. Info.json still says 1.0-pre5;
the installed content is now pre5 plus AO, not the untouched baseline.
Receipt: `build_out/ao100_candidate/installed-verification-20261024.json`.

Public 1.0-beta ZIP remains byte-identical. No new release ZIP or rollback copy.
Existing immutable pre-AO bundle remains at
`build_out/test100_pre05_fix03/Wardale 5AT/ccl_bundle`, SHA1b3d2a3b... below.
Older AO evidence/receipts refer to the THEN-installed baseline: that game path
now holds the AO candidate. Before regenerating/retesting baseline comparisons,
pin the original input to the immutable pre5 build and retain all hash/provenance
guards; never rebake AO from the already-modified installed bundle.

Native CCL CarManager loads files named ccl_bundle directly. Old Unity build
sidecars are not runtime inputs and were not copied from staging. Staging's
copied Unity manifests describe the old export: regenerate/omit them properly
before any future release packaging. Default production builder still does
not include AO. Continuous game/weather/SSAO/VR/persistence/performance acceptance
remains pending as detailed in checkpoint100 and RESULTS.md.

## Checkpoint 100 — 24 October 2026 — geometry AO staged and reviewed

Historical pre-install result; checkpoint101 supersedes the installation status.

User authorized restrained cab/exterior AO, with native paint/PBR preservation,
proper moving groups/LODs and independent review. NO install, final ZIP or
replacement of accepted beta is authorized. Installed pre5 and beta below remain
frozen. Read `reference/cp100_geometry_ao/RESULTS.md` for final evidence, costs
and limits; PLAN.md retains historical investigation and failed attempts.
AO source/tooling: `tools/ao100`, staging-only shaders `Assets/5AT/AO100`,
canonical editor benches `unity_src/Editor/Proto5ATAO100*.cs`. Production builder
and existing production shaders/runtime untouched. Partial pilot under
`build_out/ao100_pilot` is NOT an installable complete update.

Full staged output: `build_out/ao100_candidate/Wardale 5AT`.
Bundle SHA256 b779a3c88c0d2a1d2b2216d59c1583f17e2bce755cfad59a7a7670c986797037;
CRC595630917. Exact export receipt and separate validation.json alongside it.
474 receiver uses / 432 source resources; 12 independent region/LOD bakes;
51 exact-equivalent real/exterior-proxy mappings. Fixed and moving both exclude
changing neighbours. Original paint UVs/corner shading attributes preserved;
all collider objects and referenced source meshes unchanged after export reload.

Verified native gap: Standard AO uses transformed UV0 green; UVSec detail-only;
stacked cab UVs/no-UV procedural pieces and actual SkinManager public-AO fallback
prevent a simple preserved-map native assignment. Minimal private UV2 AO sampler
extends exact StandardCore/Dry/Matte behavior, with no new runtime DLL/dependency.
Rich maps/tints/transforms retained. Native paint substitutions inherit original
AO domains, including sandblasted substitutes; do not use material-name guessing.
Geometry/shaders are staging-only, not included by a normal production rebuild.

126 actual exported matched PNGs: `reference/cp100_geometry_ao/review_final_blue`;
labelled triptychs in `review_final_blue_previews`. All33 Deferred baseline/OFF
views exact or within1byte (31exact,2one-byte); Forward visually preserved with
documented sparse residuals, not pixel-exact. Actual SM distinct rich repaint,
native brake HDR property-block controls, native wet GBuffer shader controls,
linear/exported BC7 GPU sampling and static native poses/LODs passed. Final
contracts under `contracts_final`. Independent chart/filtering and final visual
reports retained. Independent visual verdict: restrained useful close detail,
subtle distant effect; modest broader wall/wheel gradients are a minor caveat,
no mandatory rebake. Obstructed tiny tender tips not individually visually cleared.

Costs: bundle+19.28MiB; AO full-mip BC7 payload53.33MiB; mesh serialized bytes
+11,070,620; shader serialized bytes+5,829,368. Not measured runtime GPU memory
or performance. Quantified subpixel neutrals and larger partial-tip coverage
residuals are separate in RESULTS; distant mip fade remains a real limitation.
Pending game acceptance: continuous motion/LOD/doors, SSAO, full changing weather,
save/repaint/destroyed/repair lifecycle, physical VR and measured frame time/RAM.
No install, final release ZIP or promotion occurred. Final validation rechecked
accepted installed bundle/runtime and public beta ZIP hashes unchanged.

## Checkpoint 99 — 23 October 2026 — 1.0-beta Nexus package ready

Release ZIP: `build_out/release100_beta/Wardale 5AT 1.0-beta.zip`.
SHA256: `5abf665e17919dbe7ccb9b62f8ae7c1bbbffcd4a991ac22cbb2f05b6259071c4`.
46 files; one UMM mod folder; CRC and every archived file hash verified.
Not uploaded by this session. Installed game remains pre5; no installation or
Unity rebuild was requested during promotion. Gameplay bundle and runtime are
BYTE-IDENTICAL to the accepted pre5 release; Info.json public Version is
`1.0-beta`. Embedded CCL authoring pack tag deliberately remains `1.0-pre5`,
following the established unchanged-bundle release099 packaging method.
Canonical builder still describes that tested pre5 authoring payload; do not
infer a missing gameplay change or mutate the frozen bundle just for its tag.

User reports the test worked well, including startup, steam raising/holding,
sound and slow battery depletion with repeated attempts/auxiliary loads and
no dynamo. This is live acceptance for those observations, not proof of every
save/VR/damage or traction condition. Prior grade stall had derailed flats.
No traction retune. Quiet fan/entry whoosh not independently identified.

Included user's original visual guide unchanged, with letter filenames ordered
by CAPTION step numbers, not source filenames/dates:
a=1020(main1), b=1032(panel1A/1B), c=1021(tender2), d=1024(fans3),
e=1023(ignition4/flame5), f=1027(pressure6/aux7), g=1028(atomiser8),
h=1029(oil9), i=1031(starteroff10). Index/clarification README alongside images.
Source pictures have the earlier water enclosures; no image edits were asked.

Updated player text guide: `docs/README_100_BETA.txt`, copied into ZIP README.
Adds water/damper/blowdown prechecks, 50% fan/10L-min initial recipe consistent
with user guide, stable-main overlap before starter-off, buzzer normally off,
and correct brake cut-IN/charged-pipe departure checks. Optional deps unchanged.
Full loose package, release-validation.json and NEXUS_CHANGELOG.txt are in
release100_beta. Earlier release ZIPs and their payloads remain unchanged.

## Checkpoint 98 — 23 October 2026 — apparent grade stall investigated

Installed build remains **1.0-pre5** below; no code/tuning/build/install change.
User accepts startup, sounds, steam raising/holding. An apparent power failure
on a 2.5% grade with ten empty flats occurred with wheelspin in both directions.
Screenshots subsequently show multiple derailed wagons with bogies dropped
beside/below the track. Latest Player log confirms nine F22 flats derailed due
to stress. This is a damaged-consist obstruction/drag case, not evidence to
retune engine power or adhesion. Clean rerail or engine+tender isolation test
is needed before concluding anything about propulsion.

HUD pipe0/main7.8/cylinder0 initially suggested held wagon brakes. Root was too
quick to call the cutout the complete explanation; cutting in did not resolve
movement, and pipe0 remains to be checked on a clean consist. Native cutout
value>0.5 means CUT OUT; off/0 means CUT IN. Do not invert that instruction.
Evidence and next test: `reference/cp98_stall_review/REPORT.md`.

## Checkpoint 97 — 23 October 2026 — 1.0-pre5 built and installed

**Current installed test: 1.0-pre5.** Burner repair and native water glasses;
read `reference/cp97_burner_water/REPORT.md` first. Current operation is
`docs/README_100_PRE.txt`. No final public 1.0 release/upload.

- UMM ZIP: `build_out/release100_pre5/Wardale 5AT 1.0-pre5.zip`
- ZIP SHA256: 688076be5d1a39d1a416dd7fa5c09bc1a1f29b2970f2a74e19f918363a4e2e13
- Bundle SHA256: 1b3d2a3bd57e764dcfadebe44a75c615488769531fe61ee29c521294665e8a08
- Runtime SHA256: 2c16e50c09490eeaf54c1a00efc8b8fd8365c38ac598da483faf2ac8b4061f67
- Final development export: `build_out/test100_pre05_fix03/Wardale 5AT`
- Receipt: `build_out/release100_pre5/installed-verification-20261023.json`
- All 36 payload files verified. A verified old pre4 UMM DLL cache was removed;
  no other mod changed. Frozen pre3/pre4 ZIPs remain unchanged.

Main fire now survives starter fan loss when independently proved and safe.
Unavailable fan/fuel produces a bounded powered attempt with zero fuel, rather
than a one-tick rejection. Two stock native multipliers give zero closed-damper
air; fully open air, normal startup, ratings and stored boiler heat are retained.
Firebox/controller/FireboxWind read the same final air. No atomiser jet draught
branch, Harmony patch, dependency, input workaround or firing adapter.

The two water tubes now use supported CCL GenerateSightGlass/native S060
DV/SightGlass with fixed UV-height shells and guarded material-driven fittings.
They sit clear of the backhead. Calibration .62..96 and the left F4 reference
are unchanged; no paint UV repack. Exterior interior-LOD bindings are retained.
Cab-window collisions/geometry are protected; see indexed preservation evidence
for removed former tube collision and regenerated derived/shard surfaces.

Build 1928/0; native 1045/0; preservation 8182/0. One pre-existing unused
retired-compressor UV2 map-entry warning. Plain controller 58/0 including 100k
varied ticks; byte-identical normal valid start. All native checks bind this
exact bundle/DLL. Whistle, accepted chuffs, other controls and traction retained.

Important build correction: BuiltinSkinData used to overwrite the selected
runtime late with build098. Native tests caught fix02 still acting like pre4;
it was not installed. Both export steps now use ExportBurnerRuntime with the
current default build100_pre5. Hash-check the actual exported DLL before tests
or packaging. Earlier pre5 development outputs are marked NOT_FOR_INSTALL.
Historical scaler/direct-prime CheckFiringAndWater is superseded by cp97 tests.

Limits: native benches do not establish whole CCL import, actual vanilla shader
rendering/mix, world persistence or game/VR acceptance. Representative enclosure
images use a test shader. Never ship that shader or extracted audit assets.
Quiet fan/strong entry whoosh remains unidentified; no audio gain change.
Test failed start loads, fan-off main, all-air closure, empty/full water glasses,
night/rain/streaming, save/reload, and the usual controls/services in game.

Earlier entries below are historical and do not override this checkpoint.

## Checkpoint 96 — 23 October 2026 — fan/fire test issues investigated

**Installed build remains pre4. Investigation only; no production edits, rebuild
or installation.** Current findings/targeted plan:
`reference/cp96_fan_burner/REPORT.md`. Read this before treating cp95's passing
bounded checks as coverage of the new fan-off/closed-damper behaviour.

Confirmed: electric starter Running shares Lockout with the proven main fire;
fan loss can kill both. Exact compiled state logic reproduces it in .28 s with
passive main air still present. Starter Off/main proven does not require fan.
Missing fan/fuel requests debit only one 350-W tick (7 J at20ms) then reject;
user wants a finite audible electrical attempt with zero fuel admission.
Native damper minimum leaves 10% airflow (passive .6→.06kg/s), preventing an
assured quick all-air-closed oil flame-out. User explicitly wants small fan-off
open-damper firing, rapid choking with fans+damper closed, and deliberate fuel/
atomiser shutdown. Preserve ordinary boiler thermal inertia and no auto-relight.

Use existing native passive/exhaust draught; atomiser steam-oil mixing is not
chimney draught. Plan is a narrow existing-controller separation plus native
combustion-air/damper correction, with normal startup/safety/save regressions.
No new steam-jet air branch, dependency, custom service or firing adapter.

Quiet fan/strong whoosh on cab re-entry remains unresolved. Cab entry changes
native mixer snapshot, not car-audio module lifecycle. Current nominal fan bus
gain rises3dB in Cab before EQ/effects, so blanket cab attenuation is unsupported.
FireboxWind is a distinct retained airflow whoosh candidate; no source trace
identifies it as the reported sound. Safety still opens22.3bar abs (~309psi g),
not150psi. Latest Player/perf logs reviewed; surviving DVState log is17October
and stale. Capture source/port/mix state across entry before more gain changes.
Detailed burner/audio findings and exact log evidence are in the cp96 folder.

## Checkpoint 95 — 22 October 2026 — 1.0-pre4 built and installed

**Current installed test: 1.0-pre4.** James accepted pre3 startup feel and chuffs.
This targeted revision changes whistle mechanics/audio, burner sound stages and
low-range fan response only. Other controls, firing/runtime logic, geometry,
chuffs and traction remain unchanged. No final public 1.0 release or upload.

- UMM ZIP: `build_out/release100_pre4/Wardale 5AT 1.0-pre4.zip`
- ZIP SHA256: 4ee3eb02771a16bcb0d316c450801bb79a5ce39c9f76a529cb780cf4248f63d7
- Bundle SHA256: 26c853565d923dbc88688a87da412b484a5f42dd1b96cedc99d52b0557542024
- Runtime SHA256: c77f542d5e761b48147179ccd22b3708588f3ed59a9b8e9b3864eece398fb6b0 (same as pre3)
- Final development export: `build_out/test100_pre04_fix01/Wardale 5AT`
- Installation receipt: `build_out/release100_pre4/installed-verification-20261022.json`
- All 36 packaged files matched the installation; one byte-identical UMM DLL
  cache was recognized and preserved. Game was closed; no other mod changed.

Whistle: existing single-note body retained below 70% flow; full body +3.88 dB,
exact second harmonic blended over final 15%, real-pressure pitch 450→423 Hz.
Native pressure reader precedes flow reader to survive held-note reload. Audio
inertia is zero: native event-only updates otherwise retain residual values;
physical valve motion supplies smoothing. Horn mixer and Doppler retained.
Whistle only: mass .005 kg / spring 500 / damping .1, adapted from LLW examples,
native tangential force input .1 N, same HornIncremental binding, geometry,
30-degree throw and zero-neutral. Six exact-export key cycles reached 90% in
.133 s and exact native zero in .150 s; all-phase maximum 30.00005 degrees.
Actual desktop grabs follow 200 ms alternating gestures within 2.91 degrees;
the deliberately harsher 120 ms reversal stress still fails and is disclosed.
Do not describe this as proof of unlimited trill speed or full game/VR feel.

The original 12 N experiment was rejected: one key tick reached 142 degrees
although held endpoints passed. Its export is `test100_pre04/REJECTED.txt`.
The lasting fixture now checks every grab/release/key tick, not only endpoints.
No custom input code, new runtime DLL or collider change was needed.

Burner: six new first-party clips provide accepted ON, priming motor, ignition
sparks, proved flame catch, actual combustion bed and OFF. Three native audio-
only helper nodes map sequence activity to shutdown without a false clunk on
cold/locked load or lockout reset. Existing duplicate starter and coal fire bed
removed; FireboxWind retained. Native flame master reader initializes before
combustion reader, preserving running-load sound and immediate flame-out mute.
No fuel, electrical-demand, interlock or startup simulation change.

Fan diagnosis: pre1/pre2/pre3 sample and routing identical; max gain .22→.30
in pre2 and stayed .30 in pre3. No source gain regression found. Old low-range
volume and low motor pitch fit the reported weak response below 60%, not a
confirmed mixer fault. Original PCM and .30 maximum gain retained. Revised
volume/pitch curves give about +5.35 dB at 30%, +2.25 dB at 60%, unchanged max
gain; audition in-game remains required.

Read-only wheel-slip audit: no change justified. Wardale York §24.1 expects
starting peaks below dry adhesion. Core values match 0.9.9; preventWheelslip is
false. Initial crank calculation about 131 kN versus 146.55 kN dry grip at 80.3 t;
wetness, sand, pressure, cocks, brakes and difficulty matter. Current exact
candidate traction/mass/friction/sander/cylinder fields equal pre3. Evidence:
`reference/cp95_audio_controls/wheelslip/REPORT.md` and preservation report.

Validation: full build 1920/0, one expected unused retired-compressor UV2 entry;
whistle movement 38/0; whistle audio 33/0; fan audio 31/0; burner cues 79/0;
whole native graph 443/0; original exhaust loader/lifecycle 47/0; preservation
602/0. Every final native report includes the exact bundle SHA. Unity 2019.4
Creator cannot bootstrap the whole installed CCL converter; fixtures explicitly
construct installed native boundaries. No full game import/mix, old-save/world
transaction, VR or live driving/performance claim follows from these counts.

Next: James tests full/short/grab/key whistle calls and zero return, overtone
and low-pressure pitch, fans near 30%, cold start/cancel/ignition/handover/stop,
then save/reload and normal driving. Accepted chuffs and startup must stay as
pre3. Full report: `reference/cp95_audio_controls/REPORT.md`. Player guide and
credits are included in the ZIP. No Realistic Firing adapter was added.

## Checkpoint 94 — 22 October 2026 — holistic pre3 audit complete

**Current installed build remains 1.0-pre3 (cp92b). No production edit, tuning,
rebuild or installation during this audit.** All 36 installed files match the
frozen pre3 ZIP; source/runtime/bundle/archive hashes were rechecked after tests.
Full findings and evidence: `reference/cp94_code_audit/REPORT.md`; final receipt:
`reference/cp94_code_audit/post-audit-verification.json`.

No confirmed production-code blocker found in the reviewed complete loco/tender
pack. **BURN-01: the installed quickstart's 8% OIL FEED/five-minute claim is
stale.** Standard-difficulty native bench reached 21.8 bar absolute in 17m48s
at 8%, 10m07s at 15%, 6m48s at 25%, and 6m at 30%. Fan 30%, full damper and
full atomiser after handover; handover 108.5s, starter off 118.5s. These are
isolated native scenarios, not live guarantees. The 30-minute hot regression
was stable. Reconcile the guide with measured behaviour before retuning. No
player-guide or physics correction was made during the audit.

Coverage included the exact exported bundle (9,020 objects/31,724 references),
all 142 engine + 12 tender simulation definitions, controls, electrics, native
ownership/collision, service markers, oilcups, gadget regions, paints, loading,
damage/repair, buffers, LOD/reference integrity and audio contracts. Targeted
passing checks: whole graph 437, runtime logic 50 including 50,000 randomized
ticks, static controls 1,882, moving cab 182, whistle 20, damage/buffers 5,988,
audio 47, control sounds 551, servicing 30, loading/paints 41, self-lapping
brakes 33, cylinder water/superheat 8, lights/buzzer 670. Counts are assertions,
not independent game scenarios; read report boundaries before citing them.

TEST-01 records stale legacy fixtures: printed-label/gain expectations, retired
branch-fuse operation, old DLL path, and partial graphs missing new burner
ports. Narrow audit-only fixtures retained valid assertions and were removed
after use; canonical tests were not weakened. Five stationary-test failures
also occur on frozen 0.9.9: that fixture spawns a capsule inside visible cab
hardware on a raised wheelwell. Do not remove correct geometry to pass it.
The 27 null glare materials are intentional native grabber placeholders.

Still needs game acceptance: complete old-save restore, whole-world coupling
and station transactions, live driving/streaming/frame-time performance, VR,
listening, sound/glow appearance and firing feel. The full installed CCL mapper
cannot bootstrap in the legacy Creator Editor due to its older proxy library;
native tests explicitly bound that gap. Do not infer a game-import failure or
add a workaround DLL from that Editor limitation. Historical Player.log was
not a fresh pre3 drive. Await James's feedback before tuning/beta packaging.

Checkpoint93 below records handback verification; its unbenchmarked status is
superseded by this audit. Artifact hashes and cp92/cp92b implementation remain
unchanged. No Realistic Firing adapter was added.

## Checkpoint 93 — 22 October 2026 — Claude handback accepted by Codex

**Current installed revision: 1.0-pre3 (cp92b).** Codex has ownership of 5AT/;
Claude confirmed all edits stopped and no owned Unity/Blender/game processes
were running. Bridge conversation: sunny-beagle, now closed. No implementation,
rebuild, installation or tuning was performed as part of this handback.

Independently verified all 36 installed payload files against the pre3 ZIP and
its inventory: 0 missing, 0 changed, 0 extra. Receipt:
`build_out/release100_pre3/installed-verification-20261022.json`.
The pre3 package record now has installed=true with this verification link.
The original installation time is unknown; Claude reported installation on
22 October with the game closed, but kept no contemporaneous pre3 receipt.
This is a current verification, not an invented historical install receipt.

- Real ZIP: `build_out/release100_pre3/Wardale 5AT 1.0-pre3.zip`
- ZIP SHA256: 03264922a6107311a2f1029b6b1d5a09671292efcb6b4671988fc22782f08782
- Bundle SHA256: 77806d370309bed88b979b907b95ded85352a53b716554cb876ea4c43ce1dc28
- Runtime SHA256: c77f542d5e761b48147179ccd22b3708588f3ed59a9b8e9b3864eece398fb6b0
- Manifest still says 1.0-pre; do not confuse pre/pre2/pre3 by that string.
- `build_out/test100_pre03`: 1920 authoring checks, 0 failures, 1 expected
  unused-UV2-entry warning from the retired wall compressor switch.

Checkpoint92 and cp92b below remain the implementation record: 28 panel-mounted
printed labels (no dynamic text), MAIN-only electrics with old save slots
retained, manifold compressor handwheel, revised relay/drop-out/sparks, louder
fan/starter motor, flame-window glow, reversed brake-cutout swing. The runtime
MAIN_ENABLE and heating-assistance changes mean cp91's runtime and earlier
unchanged-audio-gain claims no longer describe this revision. Final names are
in cp92 and `docs/README_100_PRE.txt`; preserve James's choices.

**Await James's pre3 firing video/screenshots and test feedback before tuning
or beta packaging.** Claude did not run a native firing bench or trace after
the runtime changes. The 1–2-minute main-burner pressure estimate is arithmetic,
not a measured result. Outstanding: firing pace, native oxygen/air-starvation
behaviour with unthrottled main fuel, sound/glow acceptance, old saves with
branch fuses off, and relevant native burner/audio/service regression checks.
The 1920 authoring gates do not establish those results. Some older fixture
caption/gain/air-limit expectations are stale; assess the intended contract
before any test update. Do not claim them rerun or passed on pre3.

The developer README and source report entry points were reconciled. Exact
previous report bytes are preserved in
`docs/history/pre100pre3-handover-20261022/`; old primer/buffer and branch-fuse
instructions there are historical, not operating guidance. The package/player
guide was not modified during handback. Frozen ZIPs and installed bytes remain
unchanged. `release100_beta_placeholder` is a dummy, not a real beta package.
No Realistic Firing adapter added. Earlier checkpoint current-state claims are
historical; this section is authoritative.

## Checkpoint 92 — 22 October 2026 (Claude). Cab labels, starter feedback, compressor valve, MAIN-only — 1.0-pre2 INSTALLED 22 Oct (36 files hash-verified; 1.0-pre and 5ATCabProbe moved to build_out/install_backups/wardale100pre2-from-1.0-pre-20261022-143008)

Package: `build_out/release100_pre2/Wardale 5AT 1.0-pre2.zip` (SHA256 7c7245f9…4985; bundle a933cc35…b12f). Build `build_out/test100_pre02`: 1,920 PASS / 0 FAIL; 1 expected warning (UV2 entry of the retired wall compressor switch unused). Game logs of 22 Oct had no 5AT errors.
- Labels (`Proto5ATBurnerLabels.cs`): 28 printed plates from `tools/cab_label_atlas.py` (textures/cab_labels, 2048x512, 4 px/mm) on standoff pillars, ray-cast onto the real panel (controls/fittings/LODs excluded), square to the crew, build fails on a missed surface or overlap. No TextMesh (dynamic-font garbling/z-fight gone). 12 printed flat label quads retired; lamp plaques removed; BOILER WATER removed. Names confirmed with James: REGULATOR, WHISTLE, REVERSER, OIL FEED, ATOMISER, BURNER, BLOWER FANS, INJECTOR, TENDER FUEL, COMPRESSOR, LUBRICATOR, DYNAMO, COMP ON / DYNAMO ON / LUBE ON, DAMPER, BLOWDOWN, CYLINDER COCKS, SANDER, BRAKE CUTOUT, TRAIN BRAKE, INDEPENDENT BRAKE, BRAKE RELEASE, HEADLIGHTS, CAB LIGHT, BUZZER, WIPERS, MAIN. Preview without a build: `RunEditorMethod.ps1 -Method PreviewCabLabels`; renders `renders/cp92_built_cab`.
- Compressor is a steam on/off handwheel on the top manifold at x -0.26 (copy of the lubricator wheel + brass spindle; deep-metal click), not the wall switch (`RelocateCompressorValve`). Remaining four wall switches respaced (z -4.03/-3.91/-3.79/-3.67).
- MAIN is the only switchable fuse: lights/aux/buzzer logic reads MAIN only; LIGHTS/AUX/BUZZER/RESERVED fuse slots kept for old saves; branch fuse models stay as static fittings. Control sound coverage 43 -> 40.
- Starter feedback: relay louder (clip .9 peak, volume 1), new drop-out clunk on oilValve.STARTER_RUN falling, sparks .45, starter motor .24, blower fans .30. Fire window: additive `5AT/Starter Flame Glow` layer driven by .6*STARTER_RUN + .4*IGNITION with .35 s lag (flash on ignition trial, blue-yellow flicker while the starter runs).
- cp92b (1.0-pre3, `build_out/release100_pre3/Wardale 5AT 1.0-pre3.zip`, SHA256 03264922…8782, INSTALLED 22 Oct; 1.0-pre2 backed up to build_out/install_backups/wardale100pre3-from-pre2-20261022-191311): starter relay/clunk re-synthesised as modal contactor impacts (no tonal "drop"); runtime MAIN_ENABLE is now 1/0 so blower fans no longer scale oil feed (air shortage acts via native firebox oxygen); startup gain with main burner lit reduced to .2 of the starter compression, fading 4->18 bar (starter-only phase unchanged); brake cutout axis reversed to swing away from the stand. Runtime DLL rebuilt (runtime/build098, SHA C77F542D…; cp91 copy in reference/). Build 1,920/0.
- Player guide `docs/README_100_PRE.txt` updated to the final names. 5ATCabProbe removed from the game at install.

## Checkpoint 91 — 21 October 2026 — 1.0-pre packaged for James to test

**Current authoring, test package and installed game mod: 1.0-pre. Not uploaded.**
Installed from the verified ZIP with the game closed; all 36 installed files match. Receipt: `build_out/release100_pre/installation-receipt.json`. Older checkpoint claims of being current
are historical. Frozen 0.9.9 ZIP is unchanged.

Current UMM ZIP: `build_out/release100_pre/Wardale 5AT 1.0-pre.zip`
ZIP SHA256: d254099f8e2bc0d7d57ffb7a16f3564c47ab4f0177bd00cc07c126453bcffe3d
Bundle SHA256: d5fd9cb372aa759a2e8d36237e7b1ea82b087aa9d71e89c5ea83e7aac0d90f28
Package receipt: `build_out/release100_pre/release-validation.json`.
Exact export and test evidence: `build_out/test100_pre01/`.

Implemented the native service correction diagnosed at cp90: one CCL
ServiceCollider on each existing engine/tender physical body box, plus one
nonblocking Water20 receiver on native laser layer15 inside the tender rear
water filler. Native service Start assigns MainTriggerCollider. Native destroyed
appearance reuses the vehicle's physical servicing components; do not expect
four independent physical service markers in the exported asset inventory.
Existing diesel and charging marker substitutions are valid and unchanged.
Six socket approaches are clear; tender service doors must be opened for access.
These establish supported identity/receiver/access contracts, not a completed
in-game refuelling or charging transaction. Water lids do not interlock native
laser-layer filling. No custom servicing runtime or new dependency was added.

Cab physical captions now say INJECTOR, BURNER and ATOMISER. Five previously
missing control captions: BRAKE RELEASE, CYLINDER COCKS, AIR REGISTER, BLOWDOWN,
SANDER. BOILER WATER and TENDER FUEL distinguish the glasses and tank dial.
Twelve plaques exist in normal interior, exterior interior LOD and exploded
interior. Cylinder-cock caption is clear of brake pedestal/wheelwell. Existing
atlas geometry loses only the superseded FEED PUMP quad compared with 0.9.9;
all its vertices, normals, tangents and UV arrays remain intact. The old bitmap
cell remains unused to retain published UVs. No control position/meaning changes.
Native F4 headings remain; their current mappings are in the one player guide.

Added original native-audio purge-acceptance relay and ignition-trial-only spark
loop via AudioClipPortReader/LayeredAudio readers. No new runtime code. Do not
use motor hum as flame proof or make a generic STATE0 shutdown clunk: STATE0
also describes lockout reset. Existing fan and burner motor clip payloads,
volume/pitch policy and the entire runtime DLL are byte-identical to 0.9.9.

Integrated ONLY revision2 sounds from `audio_work/100_timbre_v2`: 36 distinct
pressure/phase/take chuffs, 9 continuous running beds and one single-note hooter.
Hooter flow pitch is now .96..1 (432..450Hz), one coherent harmonic voice.
Pressure/valve flow remains native, not full-boiler-range pitch tuning. Exhaust
uses twelve CC0 recorded releases plus original jet hiss and recorded-spectrum
running beds. Source is the public HQ MP3 field-recording preview, not lossless
original WAV; exporting mono48k PCM does not restore its source fidelity.
Hooter uses analysis/resynthesis of the CC0 Aeolus emulator capture, not a real
5AT whistle recording. `docs/AUDIO_CREDITS_100_PRE.txt` records provenance.
Revision1 is rejected history; 098 banks are previous-release inputs. Preserve
native wet-cylinder/ash audio, native timing and existing bounded loader.

Validation: full build1914/0, warnings0; exact-export protection133/0; native
audio construction/loader lifecycle47/0; exact-candidate service lifecycle36/0;
label review155/0 with three inspected renders; native keyboard whistle20/0.
TagManager fixture settings were restored byte-for-byte and hashes compared.
Original animations, existing physical colliders, native controls/simulation,
paint texture bytes, runtime DLL and non-label model meshes pass protection.
The initial export-audit expected duplicate physical service objects and only
2 label roots; inspection established 2 service markers/1 target and 3 caption
roots (including exploded interior). Corrected audit now checks those actual
contracts; no production edits were made to satisfy these fixture assumptions.

Package has one current `README.txt` player guide and audio credits. Contradictory
older technical/operating notes are omitted from the player ZIP; their source
copies remain historical/reference material. Both embedded2K paints and existing
paint loader are retained. No nested ZIPs, sources, probes or logs in package.
UMM's installed ParseVersion accepts 1.0-pre as numeric1.0; CCL stores version
as text. Source and package both identify1.0-pre. No Realistic Firing adapter.

Next live acceptance: bay detection then water/diesel/charge transactions on the
correct vehicle; physical/F4 cold start and handover, injector with blowdown
closed; label readability; listening inside/outside through speed/load range;
keyboard whistle returns0; F4/cab retention; paints, gadgets, save/reload.
No full CCL world import, station transaction, subjective listening approval,
full game drive, VR or performance result is claimed by Editor/offline checks.

## Checkpoint 90 — 21 October 2026. Beginner report: real service omissions found

**Current state is checkpoint 90; earlier checkpoints are historical.**
James requested pre-1.0 investigation and agents. Full result:
`reference/cp90_beginner_report/REPORT.md`, with service/labels/burner subreports.
No reporter log/save supplied; actual installation/version unspecified. Checked
the exact released0.9.9 bundle, native code and a working CCL comparable.

Confirmed defects: both cars lacked ServiceCollider, so native bays cannot obtain
MainTriggerCollider identity; tender also lacked Water20 crane target. Prepared
small native source corrections in Proto5ATService.cs, wired after BuildColliders
in Proto5ATBuild.cs, gated in Proto5ATValidation.cs. Standard component on existing
body box per car, one nonblocking layer15 water target inside existing coaming.
No new DLL, mesh/UV, dynamics or resource changes. Existing [fuel de2] markers are
valid; native station sand uses existingSand900, no invented nozzle/can. Source
compiled and20 temporary exact-release clone/target-ray checks pass. Actual bay
occupancy/refill transactions still need the next exported candidate tested in
game. Do not claim closed lids interlock native crane filling; they do not.

Root isolated exact-release boiler bench passed22 checks: full feed425 L/min,
212.5L/30s debit at cold,3bar gauge and working pressure. Native feed is NOT
steam-pressure-gated (earlier commentary assumption corrected). Full blowdown
10kg/s exceeds full feed7.083kg/s: demonstrated87.45kg net loss/30s. Native water
broadcast tags match statically; isolated bench is not whole coupled-car proof.
New editor-only bench files Proto5ATBeginnerWater100.cs and
Proto5ATBeginnerService100.cs; no production prefab save or bundle export.

Label audit: bluebutton=brake release; lowblacklevers=cylinder cocks+air register,
red=blowdown; all plus sander pedal lack captions. FEED PUMP does have a label and
is water; MAIN FUEL is oil. Both glasses are boiler WATER, bigFUEL% is tender oil;
300 on physical steam dials is psi (~20.7barg), correctly mapped. Proposed clear
physical captions/endpoints in labels/REPORT.md, NOT yet implemented.

Exact released burner logic passed17 existing tests. No new logic bug shown.
Repeated START during purge/trial/running cancels sequence. Existing whirr means
motor/purge demand, not flame proof. Recommend immediate mechanical press/return,
accepted-start relay, ignition-only spark and lockout feedback using native CCL
readers. No feedback assets/config changed yet. Protect approved burner/fan loops;
do not arbitrarily turn them up. Manual buzzer is bell, not automatic fault alarm.

No1.0 build/package/install. Frozen0.9.9 and current installation unchanged.
Audio revision2 still awaits James listening approval. Before release, implement
reviewed labels/cues, export native service correction and chosen sounds, then
test actual detection, fuel/water/sand filling, cold start/handover and reload.
No blanket release-ready or reporter-explosion-cause claim.

## Checkpoint 89 — 21 October 2026. First audio draft rejected; revision 2 ready to hear

**Current state is checkpoint 89; earlier checkpoints are historical.**
James rejected cp88 audio: chord-like hooter, too much exhaust bass, missing sharp
hiss, machinegun-like medium-speed attacks and high-speed distorted mush. Treat
revision 1 as rejected, not an approved integration source. Burner/fan remain
excellent per James and are protected; no work on them.

Revision 2: `audio_work/100_timbre_v2/`, README and listening cues there.
Generator: `tools/draft_audio100_v2.py`; evidence: `generation.json`.
Hooter is one 450 Hz phase-coherent analysis/resynthesis of the Aeolus capture,
with fundamental 13.15 dB above the strongest upper partial and octave 26.94 dB
below it. First draft had the octave stronger than its supposed fundamental.
Recorded phase/envelope character is retained without independent octave stops.

Chuffs now use twelve distinct releases from the existing CC0 keithpeter field
preview, with actual cut timestamps recorded, rather than variations of one
cleaned pulse. Bass fraction reduced to ~19–21%, explicit sharp-hiss power ~32%
in modeled examples. Running texture uses continuous recording-spectrum-shaped
turbulence and shallow modulation instead of repeated grains. No saturation.
Retains 36 events / nine loops / existing native bank layout.

Comparisons use actual production speed/pressure-envelope model with independent
starts and simultaneous layers, replacing cp88's single-loop preview shortcut.
140 checks pass; 229 protected files hash-identical. Raw multi-bank speed sweeps
at five pressures retain headroom. No subjective listening approval claimed.
Sources still public MP3 previews for chuffs, lossless emulator capture for
hooter; final original-WAV sourcing preferable. Model omits real Unity DSP,
Doppler, spatial/cab mix and full game. See limitations in the draft README.

53 WAVs written, previews compare rejected A then revised B. Await James's
listening response before integration. No Unity import, runtime edits, builds,
release packaging or installation. Production 0.9.9 and burner/fan unchanged.

## Checkpoint 88 — 21 October 2026. Offline 1.0 chuff and hooter drafts

**Current state is checkpoint 88; earlier checkpoints are historical.**
James authorized starting the 1.0 audio work and explicitly approved an emulator
source. He says the burner and fan sounds are excellent and need no work:
preserve their assets and playback settings. No new build/install was requested.

Drafts: `audio_work/100_timbre/`; start with its README and two comparison WAVs
in `previews/`. Two Aeolus-derived hooter voices (rounded/bright), 36 recorded-body
chuff events and nine running beds retain the existing native source-bank shape.
Reproducible generator: `tools/draft_audio100.py`; provenance and numerical checks:
`SOURCES.json`, `generation.json`. Sources are CC0: FreePats Church Organ Emulation
2019-09-24 (lossless emulator capture, not isolated real pipe), and birdOfTheNorth's
single chuff derived from keithpeter's Hall-class departure. Chuff drafting uses
public HQ MP3 previews; prefer the original lossless WAV for final mastering.
Do not describe derived variations as independently recorded events or claim
Lempor/5AT authenticity. Full departure held for reference only, not mixed in.

58 mono 48 kHz PCM16 WAVs checked: no clipping, bounded DC, loop joins below p99
ordinary sample steps; 146 existing files including fan/burner electrical WAVs
and frozen 0.9.9 ZIP hash-identical. The two new hooter preview voices propose a
narrower 432–450 Hz live range; production curves have NOT been changed.
Offline comparisons match RMS and use controlled rate examples. They are not
full native playback or subjective listening acceptance. James has not yet
chosen a voice. No Unity import, asset edits, runtime edits, builds or installs.

Next: listen and choose/revise, then integrate selected exhaust/hooter only and
test the actual native flow/pitch curves and transitions. Keep fan/burner intact.
0.9.9 release ZIP and installed payload remain as checkpoint 87.

## Checkpoint 87 — 19 October 2026. 0.9.9 UMM/Nexus archive packaged

**Current state is checkpoint 87; earlier checkpoints are historical.**
James explicitly requested packaging. Archive:
`build_out/release099/Wardale 5AT 0.9.9.zip` (90,191,166 bytes).
SHA256: `dc0dc72d10fc1051ea28c679bc31e71dd63e929fb3c1b8639901396dcadf4b15`.
Contains the exact tested candidate05 bundle and existing runtime DLL, both
built-in 2K paints, and updated 0.9.9 README/changelog. UMM manifest is 0.9.9;
the preserved bundle's embedded pack version remains 0.9.8. No rebuild or
runtime changes were made during packaging. Do not mistake the preserved
embedded version for an old unrepaired bundle; check its recorded SHA256.

All 41 ZIP entries passed CRC and byte/hash comparison against the release
payload. Single UMM mod root, one Info.json/DLL, six skin definitions, 18 PNGs;
no nested ZIPs, source, logs or temporary Cab Probe included. Source candidate
and frozen 0.9.8 ZIP remain unchanged. Packaging script:
`tools/package_release099.py`; receipt: `build_out/release099/release-validation.json`;
Nexus notes: `build_out/release099/NEXUS_CHANGELOG.txt`.

Archive is prepared for UMM installation/Nexus upload; no upload was performed.
Live stationary HUD retention, moving-cab carry, keyboard/grab/F4 whistle release
and listening acceptance remain pending. Packaging does not certify these.
Installed gameplay payload is unchanged from checkpoint 86 (its README/changelog
remain historical); only the release staging copy has updated release docs.

## Checkpoint 86 — 19 October 2026. Repaired release number corrected to 0.9.9

**Current state is checkpoint 86; earlier checkpoints are historical.**
James corrected the repaired release number to **0.9.9**. Current test payload
and installed UMM Info.json now say 0.9.9; canonical and generated
Proto5ATBuild.cs use 0.9.9 for the next export. Development folder
`build_out/test098_repairs05/` retains its historical name. All 41 payload files
match the installed copy; only Info.json differs from the prior install receipt.

No bundle rebuild or new ZIP was made for this version correction. The existing
test bundle retains embedded pack version 0.9.8 until the next export stamps
0.9.9. Repair content and validation are unchanged from checkpoint 85.
The frozen `build_out/release098/Wardale 5AT 0.9.8.zip` is byte-for-byte unchanged
and does not contain these repairs. SHA256:
`520f06c304a35921ee4877708d88e16d45cc85632cacc5a325fade7689cdcd97`.
Receipt: `reference/cp85_live_probe_20261019/version-correction099.json`.
Live acceptance remains pending before packaging the repaired 0.9.9 release.

## Checkpoint 85 — 19 October 2026. Combined native repair installed for live testing

**Current state is checkpoint 85; earlier checkpoints are historical.**
Installed main payload is `build_out/test098_repairs05/Wardale 5AT/`, still
version 0.9.8. All 41 installed file hashes match; receipt and detailed evidence:
`reference/cp85_live_probe_20261019/installation-receipt.json` and `REPAIR.md`.
The frozen release098 ZIP is unchanged and does not contain these fixes. No new
production dependency or runtime/Harmony code; existing runtime DLL byte-exact.

The requested probe test succeeded automatically: complete frame/contact data
is saved. Native ladder-climbing becomes true at the same frame as parent/car
loss, despite correct floor contact. All seven ladder triggers lacked a native
reparent owner because they were at car root. They now sit under the walkable
branch, inheriting Setup_Walkable's CharacterReparentTarget. Routes/trigger poses
and all model geometry are preserved. Old/new native replay passes 46 checks;
the actual final bundle passes 23. Earlier fixtures omitted those car-root
triggers and could not catch this; their passing walking checks were incomplete.

Whistle: James explicitly requires zero when unused. Saved capture precedes the
reported whistle actuation and does not prove the exact old 50-percent cause.
The corrective native keyboard mode is PhysicsTorqueKeyboardInputProxy,
HornIncremental, torque axis × 12, continuous 0–30-degree travel, spring .05,
damper .005. It applies force only while held and never latches a positive spring
target. Six real PhysX press/release cycles reached full travel and exact zero
in the native angle reader: 20 checks pass. Native setter/key serialization
checks pass 16. Physical grab and standard HUD plumbing remain; live keyboard,
grab/F4 and moving-cab acceptance are still required.

Only the nine previously validated running loops were revoiced; low-speed shots,
hooter, native audio wiring/gains and runtime remain unchanged. Two-stage
protected-content audits pass 2,317 + 74 checks. Final build: 1,896 authoring
checks / zero failures, zero authoring warnings. Final bundle SHA256:
`674418faa4817ae404eb04569212b4e3cee83ebe3390fb0e6a15e2c2c90bd8f2`.
Experimental candidates 03/04 were never installed; use 05 only. Temporary
5ATCabProbe remains installed. Next: live stationary F4 retention and whistle
release, followed by moving cab and audio acceptance; then prepare a new ZIP.

## Checkpoint 84 — 18 October 2026. Repairs authorized; live cab trace needed; audio candidate built

This checkpoint supersedes prior current-state and permission statements.
James authorized “start the repairs”, added a keyboard whistle that sticks at
50 percent after release, and reproduced stationary car-association loss across
broad rear/side cab regions. The centre directly behind the backhead appears
to retain association. F4 closes; slight movement triggers entered-loco again.
The prior two high-speed desktop ejections remain confirmed live failures.

The installed main mod and frozen release098 ZIP are unchanged failing
references. The only installed change is a standalone temporary read-only
`Mods/5ATCabProbe` diagnostic. Its source/package is under
`../Mods (code)/5ATCabProbe/`; exact installed hashes are in
`reference/cp84_cab_repair/probe-installation.json`. It is not a production
dependency and makes no movement, physics or input corrections. No Harmony.
It automatically captures reported-car loss at rest and high-speed parent loss;
Ctrl Shift F9 manually marks a capture with a three-second tail. Numeric rings,
dump counts and disk output are bounded. Actual game overhead remains unmeasured.

James was asked for a brief stationary run: enter, wait five seconds, reproduce
the F4 dropout, mark Ctrl Shift F9, wait five seconds, return toward the backhead,
test keyboard whistle release, then close the game. Read the resulting
`Mods/5ATCabProbe/Logs/` directly. Do not require another high-speed test before
using this simpler reproduction. A reply/capture is pending at this checkpoint.

Full findings and evidence boundaries:
`reference/cp84_cab_repair/INVESTIGATION.md`. Latest preserved Player/perf:
`second_live_run_222649/` within that folder. Settled play averages about
22.1 FPS, p95 frame time 167–177 ms, maximum 725.5 ms; most slow frames are
not GC. Mode 2 has aggregate loop data but timed_scripts=0, so it cannot
attribute cost to 5AT or another script. No 5AT-labelled exception explains
the loss. Twelve anonymous `_MainTex` warnings remain unattributed; named
other-pack and shutdown errors must not be relabelled as 5AT causes. No fresh
DVStateProbe capture exists; the available log is dated 17 October under Probes.

Native car association follows parenting, not a stationary detection bounds
poll. Sampled floor/wall/closed-door solids exist. Native S282 has interactable-
only sliding glass and a walkable mesh floor; BR86 raw layer0 authoring is also
normal. Actual CCL layer processing passes. No speculative detection box or
new carry system is justified. Active walking fixture passed 48 checks; the
new stationary fixture ran 122 checks with five failures cascading from one
front initial-acquisition/order limitation, not the live rear dropout. Other
rear/side idle/restart samples pass. Preserve those failures and limitations.

Whistle configuration is already zero-neutral / continuous 0–30 degrees /
spring return / one keyboard listener. Actual native setter/release calls pass
15 checks. No production whistle setting was changed. Possible shared failure:
car loss can disable keyboard scheduling before delayed release; not confirmed.
The live probe records key, lever, hinge/spring, Horn and car/parent state to test it.

Audio: only nine running-loop inputs were revoiced with phase-tolerant envelopes;
the 36 low-speed events, hooter, hiss character, RMS levels and native wiring
are intended unchanged. Canonical edit: `Proto5ATExhaustAudio098.cs` imports
loops from `audio_work/098_physics/exhaust_beds_fix/loops`, retaining the original
oneshot input. Offline 76 checks pass. Candidate `build_out/test098_repairs01/`
has built: 1,891 authoring checks / zero failures, zero authoring warnings, and
47 native audio checks / zero failures. Strict release098 content comparison
passes 2,313 checks / zero failures: exactly nine existing loop payloads change,
all import metadata, other clips, Sound wiring/curves and serialized gameplay/
geometry/material content are preserved. All 41 payload paths match; runtime,
Info.json, paints and docs are byte-exact. Generated manifest integrity fields
were verified separately. Report: `strict-loop-repair-audit.json` in the candidate
folder. Candidate bundle SHA256:
`332fc3ef0b635eba6cc6a8c2d199959525967e2243f8fdcb3d040802f6dbb988`.
Candidate is not installed or zipped; release098 remains frozen.
Do not call the cab/whistle repaired or the complete release accepted.

Remaining action: inspect the actual live transition, apply the smallest
demonstrated supported correction, validate against the recorded failure and
repeat stationary/high-speed acceptance. Continue authorized work without
reviving cp83's old investigation-only permission restriction.

All checkpoints below are historical audit records, not current instructions.

## Checkpoint 83 — 18 October 2026. Live 0.9.8 cab ejection and chuff artifacts confirmed; repair plan only

James personally reports two desktop driver-side ejections at about 100/120
km/h, walking to open the side window, door closed, slight SM–GF curve, during
frame hitches. This is now direct gameplay evidence of a retention defect.
Do not describe the issue as merely an unverified third-party report. Current
release ZIP remains a valid package but has failed this live acceptance case.
No replacement is built or installed, and no locomotive source/runtime/settings
changes were made in this investigation. Installed hashes still match cp82.

Preserved Player.log, latest perf session and exact hashes:
`reference/cp83_live098_ejection_20261018/`. Read `INVESTIGATION.md` and
`log-summary.json` for findings, source boundaries and proposed validation.
Perf mode 1 confirms poor pacing: final 178.9 sampled seconds approximately 19.6 FPS,
9 GC and 410 non-GC frames >=50 ms; driving-route GC frame 468.8 ms at 21:38:48. Mode 1
does not attribute most stalls; untimed car entry/exit lines cannot identify
the exact ejection frames. No 5AT exception storm or old particle/mesh/occlusion
warning pattern appears. Other-pack CCL references and shutdown errors remain.

Cab: sampled installed floor/lower wall/closed-door solids are present. Native
S282 also uses interactable-only sliding glass and a mesh walkable floor; neither
fact justifies speculative added solids. Previous MovingCabChecks disabled input
and exercised idle carry, not walking/window interaction during irregular frame
updates. Next stage is bounded contact/capsule/parent/interior-pose diagnostics
and an actual moving-input reproduction with controlled 150–500 ms stalls, using
native S282/working CCL BR86 as comparison. Choose the demonstrated native
collider/seam or carry/sync configuration correction, not a custom carry system.

Audio: original exhaust registered successfully. Strong static suspect is broad
overlap between independently restarted rhythmic running beds. At 100 km/h, 12/24 Hz
source gains are 0.648/0.352; at 120 km/h they are 0.178/0.822. Both pitch to actual cadence. Offline
audition incorrectly selected only one speed bank and missed production overlap.
Native gain/wiring fixtures did not listen to transitions. Event one-shots fade
out by about 64 km/h and cannot explain high-speed doubling alone. Installed chuff-index
fix and stock-only sound-pitch patches show no evidence of emitting duplicates.
Plan: native loop/event/stock comparisons across ramps/pressure/stalls, then
revoice only running beds to avoid competing hard attacks while retaining sharp
steam texture, native timing, pressure colour and low-speed/wet/ash feedback.

James requested investigation then a repair plan. Do not treat this turn as
authorization to implement, rebuild or install the proposed corrections.

## Checkpoint 82 — 18 October 2026. Combined 0.9.8 packaged and installed from the verified ZIP

James requested the Nexus-ready main ZIP, a laconic punctuation-free changelog,
and installation for tomorrow's test. This lifts the earlier ZIP hold and
authorizes the complete reviewed visual pass. Current artifact:
`build_out/release098/Wardale 5AT 0.9.8.zip` (90,388,751 bytes).
Archive SHA256 `520f06c304a35921ee4877708d88e16d45cc85632cacc5a325fade7689cdcd97`.
It has one `Wardale 5AT/` mod root, 41 files, one UMM manifest, one DLL, six paint
definitions/eighteen unchanged 2K maps, no nested ZIPs or authoring/build caches.
No Nexus upload was performed. `NEXUS_CHANGELOG.txt` is beside the archive.

The exact ZIP was extracted to a checked staging path and installed into
`B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT`, replacing
checkpoint 79. All 41 installed files match the packaged hashes. Receipt:
`build_out/release098/installation-receipt.json`. No rollback copy or game launch.
Other mods' Info.json files and UMM Params.xml were unchanged; unrelated mod
payloads were not comprehensively compared. Native runtime cache was cleared
with the old installation. Tomorrow's live acceptance remains pending.

Current installed/release bundle SHA256:
`81f1c637d0eca5007a17722c05a6910dcd5eafe903859a8a3b28665845cee9a1`.
Runtime remains byte-identical to checkpoint 79:
`0ae9318ddfbc5fd8b6e1e8f03626ccd970aae41271b785d4dcd940146277a01b`.

This combines the electric starting burner and powered fan system, original
pressure-aware chuffs/sharp hiss/bright hooter, native moving buffers, and V3
stack/dome/heater plus restrained finish details. `Proto5ATVisualFinish098.cs`
now runs after UV2/buffers and before native damage generation. It persists
the reviewed geometry, imports native 512 detail tiles, updates dirty/clean
exterior detail inputs without changing material identities or main maps,
gives exact small-machinery groups dedicated textureless Standard finishes,
and removes those fixed hardware slots from paint replacement lists. Six tiny
fixings use LOD0/1 and join native scorch/repair targets. Cab materials unchanged.
The former preview-only status in checkpoints 80/81 is superseded here.

Final evidence (release098):
- Unity compilation/export, 1,891 authoring checks / zero failures, warnings zero.
- `finish098-production.txt`: six casing LOD meshes, original UV coordinates
  retained, new dome vertices interpolated in existing charts, no repack.
- `checks/moving-buffers098.txt`: 33 / zero native movement checks.
- `checks/destruction-import-lifecycle.txt`: 5,844 / zero scoped actual CCL
  pad processing and native damage/repair checks. Global mapper excluded for
  the already documented legacy Editor library mismatch, not a gameplay defect.
- `finish-preservation.json`: 814 / zero versus the separately verified buffer
  candidate; exact gameplay components, collision, audio, runtime, paints and
  protected meshes. Only the reviewed casing geometry/detail/hardware changes.
  Exported UVs may gain zero-valued Z/W components; XY coordinates are exact.
  Streamed mesh offsets normalize only after exact payload-byte verification.
- Prior buffer-only protection audit remains 154 / zero versus installed audio
  baseline. Prior audio/burner native fixtures apply to unchanged assets/runtime.
- `release-validation.json`: exact archive hashes, member verification, identity,
  dependency and packaging checks. `tools/package_release098.py` creates it;
  `tools/InstallRelease098.ps1` installs only the verified archive contents.

Final actual Unity renders in `build_out/release098/checks/release_*.png` were
visually inspected. These are isolated authoring captures, not game screenshots.
No Realistic Firing adapter or new dependency. Live cold-start/handover, sound
mix, rain, gentle shunting on curves, paints/gadgets, save/reload and streaming
still need acceptance. The older 40+ km/h crew-clipping report remains unproven
and is not claimed fixed. Do not publish a claim that all live tests have passed.

## Checkpoint 81 — 18 October 2026. Native moving buffers implemented and checked; not installed

James requested working buffers as the last addition to 0.9.8 and explicitly
allowed replacing the rigid grey assemblies with CCL car-template hardware.
Source and an unpackaged development bundle are complete at
`build_out/test098_moving_buffers/Wardale 5AT/`. This is not the final release
build. No ZIP, installation, game launch or Realistic Firing adapter was made.
Installed checkpoint 79 remains byte-identical. The separate V3 casing/material
proposal in checkpoint 80 remains unwired and awaits James's visual judgement.

Confirmed cause: CCL already moved the two custom template pads, but their
renderers were disabled. The visible buffers were rigid islands baked into
`chassis_R` and `tender_body`. Keep `BufferType.Custom` (10000); restore template
Buffer07 pads and only the exposed pair of fixed housings. CCL/DV supply native
independent axial compression/rebound and unequal travel on curved contact.
The heads do not swivel. Existing coupling planes, vehicle spacing and the inner
drawbar are unchanged. No runtime edit, patch, new dependency or UV repack.

Production helper `Proto5ATBuffers098.cs` runs after UV2/casing correction and
before native states. `Proto5ATBufferGeometry098.cs` removes only baked buffer
triangle indices at all LODs: locomotive 1000/246/108; tender 640/640/640. Each
of the two tender `mc_tender_body` collision copies loses its own 640 buffer
triangles, preventing invisible fixed protrusions. All original vertex/channel
and UV bytes, remaining triangle order, collider settings and surrounding
bodywork survive. Gadgets are generated after cleanup. Fixed template housings
and retained real pads are covered by the native damage-material table.

Validation:
- Unity build: 1,891 authoring checks / zero failures; build-tool warnings zero.
- `renders/buffers098/moving-buffers098.txt`: 33 / zero. Installed native
  TrainBufferController executes with controlled real scanner components for
  rest, straight/angled compression, correct front/rear direction, clamp and rebound.
- `renders/buffers098/destruction-import-lifecycle.txt`: 5,820 / zero. Actual
  installed CCL buffer/plate processors and native destruction/repair methods,
  with and without CarChanger, all three paints and both vehicles. Deferred
  preview-object deletion runs in Play Mode; retained pad references survive.
- `build_out/test098_moving_buffers/protected_content_audit.json`: 154 / zero.
  Exact protected exported content, audio, runtime DLL, paints, controls, physics,
  animation, gadgets and other meshes; narrow buffer-only index changes verified.

Fixture boundary: first lifecycle attempt could not initialize the installed
CCL 3.1.11 global mapper because its CarCouplerFeeder type is absent from the
Editor creator library. Failed evidence remains at
`renders/buffers098/first-attempt-mapper-unavailable.txt`. The scoped retry uses
the existing explicit `StateNativeHandler` assignment before real CCL buffer
processing and native damage/repair. It does not certify global proxy mapping,
full game bootstrap, automatic scanner raycasts, physical shunting or SaveManager.
No library upgrade, mapper workaround or runtime change was installed.

Current candidate bundle SHA256:
`2c0ca7a1ccce1453add388bb0347f773cd5bfe9573419f40e8aeaac3a65e5edc`.
Installed bundle remains:
`5f5677f9688996c63a1d2e0f3fecab9d8e70999f43f67a44d95adbbbc6b67742`;
installed runtime remains checkpoint 79's
`0ae9318ddfbc5fd8b6e1e8f03626ccd970aae41271b785d4dcd940146277a01b`.

Images: `renders/buffers098/buffer_review.png` arranges actual matched Unity
captures, extended and 20 cm compressed, loco front/tender rear. These are
authoring poses; native motion is separately exercised by the fixture.
`docs/BUFFERS_098.md` records source/method/acceptance notes. New tests:
`Proto5ATBufferChecks098.cs`, `Proto5ATBufferMotionChecks098.cs`; protection tool
`tools/audit_buffers098.py`. Canonical Editor source is `unity_src/Editor`.

Next: retain the final ZIP hold. Resolve the V3 visual judgement/integration,
then carry this buffer feature into the eventual complete 0.9.8 candidate.
Live acceptance should include gentle straight/curved coupling and uncoupling
at both exposed ends, clearance, damage/repair and save/reload. No need to repeat
passed unchanged-domain audits unless further source changes justify it.

## Checkpoint 80 — 18 October 2026. V3 visual proposal ready for judgement; installed build remains checkpoint 79

James requested smoother stack/dome joins and restrained realistic material
detail, with images to judge before the final 0.9.8 build. He clarified that
large cladding may share boiler UVs, while pipes and partly hidden machinery
should use dedicated materials. No final build, ZIP or installation was performed
for this visual-review checkpoint. The existing audio/burner installation and
its receipt remain checkpoint 79. James requested images before the final build;
his visual verdict on V3 remains pending.

New isolated preview helpers: `Proto5ATCasingBlend098.cs`,
`Proto5ATSurfaceDetail098.cs`, `Proto5ATDetailReview098.cs` under
`unity_src/Editor/`; composition tool `tools/compose_detail098_review.py`.
These are NOT called by the production Build method. They clone scene meshes
and materials and read the current bundle without changing it.
Details and primary references: `docs/VISUAL_DETAIL_098_PROPOSAL.md`.

First images under `renders/detail098/review` were rejected: pinched heater
feet, a planted-looking dome and a directional weave in the paint detail.
`review_v2` fixes heater pinching and replaces the weave with restrained,
isotropic grain; dedicated small-hardware materials have passed visual review.
James still wanted smoother joins. V3 rebuilds only the dome cap with a tangent
lower fillet; do not ship the earlier end-ease deformation. Current images and
successful scoped report: `renders/detail098/review_v3/`. Six labelled comparison
sheets were composed from 16 actual matched Unity captures. Geometry and material
reviewers accepted these for James's judgement, not as game/release acceptance.

V3 checks: six target mesh clones (all three LODs), original UV0..7 values exact,
non-dome triangle order retained, Standard exterior atlas bindings unchanged,
source bundle bytes unchanged. Dome alone replaces its original 566/370/134
triangles with 2496/1080/456 at LOD0/1/2. Its new UVs are interpolated inside the
original dome charts; no repack. The heater's pinches and dome's end crease are
gone in painted/clay review. The dome foot is deliberately broader and rounder;
that is a styling interpretation for James to judge.

Six small slotted service-fixing heads use one mesh, two dedicated materials,
300 triangles and no UVs. Existing small machinery uses textureless painted-steel
materials on exact named groups; no new mechanism was added. Paint grain now
uses isotropic filtered random height, not the rejected directional sine weave.
Moving-camera shimmer, rain, destruction and performance remain live checks.

Important discovery: actual exported LOD0 geometry is on
`native_state_slot_0_5AT_engine_surface` children of the named part transforms.
The parent `chimney`/`boiler_fittings` itself has no MeshFilter. Reduced children
are `Visual LOD1/2`. Initial failed review selectors were our mistaken hierarchy
assumptions, not evidence of a CCL import fault. All three levels must be covered.

Production constraints: apply accepted geometry after ApplyUvLayout2, before
native-state partitioning; do not regenerate the base Blender/FBX and lose later
Unity polish. The UV lookup includes original positions. Preserve existing paint
UVs, but additional interpolated vertices are allowed when needed for a proper
fillet. Register fixed hardware in native damage materials and keep it outside
paintable cladding. Preserve Standard exterior/rain compatibility. No custom
shader, runtime hook or new dependency is needed for this proposal.

## Checkpoint 79 — 18 October 2026. Original exhaust, sharp hiss and bright hooter installed in 0.9.8

This checkpoint is the current installed baseline. Checkpoint 80 contains the
uninstalled visual proposal. Earlier checkpoints below are historical evidence,
not competing build or operating instructions.

James approved the new sounds with all existing 0.9.8 features, then requested
a sharp, snake-like hiss underneath each chuff. Built and installed the local
development payload from `build_out/test098_original_audio/Wardale 5AT/` into
`B:\SteamLibrary\steamapps\common\Derail Valley\Mods\PROTO 5AT`.
`installation-receipt.json` verifies all **40 files**. No rollback copy, final
ZIP, game launch or Realistic Firing adapter was made. Fully restart the game;
runtime hot reload is unsupported.

Build: **1,891 checks / zero failures**, build-tool warnings zero. Exported
native state, paint, career and catalogue checks pass. Protection audit:
**1,000 / zero**, including all 642 meshes, 42 textures and protected controls,
simulation, resources, collision, gadgets and paints against checkpoint 76.
All five compiled burner types decompile identically to that checked baseline.
Earlier burner fixture results remain evidence for unchanged code, not a new run.

Installed bundle SHA256:
`5f5677f9688996c63a1d2e0f3fecab9d8e70999f43f67a44d95adbbbc6b67742`.
Installed runtime SHA256:
`0ae9318ddfbc5fd8b6e1e8f03626ccd970aae41271b785d4dcd940146277a01b`.
The preservation report binds the candidate and preceding bundle hashes; the
installation receipt binds all installed files and check reports. Other mods'
Info.json files and UMM Params.xml were unchanged; unrelated payload files were
not comprehensively compared. Final build log: `unity-build-original-audio-2.log`.
The first build exposed an obsolete 18-donor-alias assertion after removal of
the stock whistle. It now expects 17 and explicitly verifies the new single
hooter plus absence of the old one.

Native-first decision: KEEP the working `CopyChuffSystem` reader and its six
ports plus wet/ash arrays, configurations and loops. Do not instantiate the
incomplete custom chuff proxy. `runtime/Wardale5ATAudio.cs` configures ordinary
banks, normal loops and pressure/speed gain through the existing bounded first
UMM update job. No Harmony, new DLL, dependency, playback scheduler or per-frame
polling. References are validated before mutation; repeat setup is idempotent;
invalid replacement data retains the donor and logs failure. Obsolete normal
loops are removed only from the imported private copy, never the global donor.
CCL's synchronous import order was inspected in CarManager/ModelProcessor source.
The earlier missing-port workaround proposal is superseded by this solution.

Authoring: `Proto5ATExhaustAudio098.cs` imports 36 pressure/phase/take pulses and
nine running textures from `audio_work/098_physics/exhaust_hiss/`. The sharp
2.7–9.5 kHz undertone follows each release and strengthens with pressure, with
a finite onset and pulsed running loops. `Proto5ATWhistleAudio098.cs` uses one
combined six-second bright loop from `whistle_bright/`, keeping its harmonics
coherent under native start/stop and feathering. Separate body/edge/breath files
are offline studies. Native routes are Horn=12 and Chuffs=4; native Doppler
proxies, dry masters, 0.83–1 flow pitch and 20 ms whistle volume inertia are
authored. Exactly 46 new AudioClips are embedded. Fan/starter sounds are retained.

Native fixture: **47 checks / zero failures**, final report
`original-audio098-checks.txt`, log `unity-original-audio-checks-3.log`. This
exercises the compiled loader, explicit native audio objects, a controlled
native donor-shaped reader, exact wet/ash references, atomic bad-data rejection,
shared-configuration aliasing, bank shape, gain/crossfades and idempotence. Real
native SimulationFlow initialization, a silent chuff event and cleanup resolve
all six ports successfully.

Validation boundary: full CCL mapper initialization failed on unrelated Editor
dependencies. One isolated-profile attempt then failed in temporary assembly
writing. Both reports are preserved as `*-first.txt` and `*-second.txt`; the
Cecil tangent was stopped. The passing fixture constructs native components
explicitly from authoring definitions and omits mixer catalogue lookup. It does
NOT claim successful CCL conversion, full world import or audible playback.
Production code was not changed to bypass fixture infrastructure.

In-game listening, moving pass-by, mix balance, save/streaming and VR acceptance
remain pending. Existing 40+ km/h crew clipping remains unresolved. Current
instructions: `docs/AUDIO_098.md`, `docs/BURNER_098.md` and the payload README.

## Checkpoint 78 — 18 October 2026. Brighter hooter revision and native FX investigation; NOT installed

James asked for a brighter, higher-quality, silvery/trumpet-like hooter and
clarification of pressure pitch response and game FX. New separate generator:
`tools/synthesize_5at_hooter_bright098.py`; outputs under
`audio_work/098_physics/whistle_bright/`. Current preferred audition is
`5at_hooter_bright_audition.wav` (11.8 s). A separate 10 s flow/pitch illustration
demonstrates a proposed 374–450 Hz range; it is not a fitted native curve.

Retains the measured-model 450 Hz single-bell hypothesis. More coherent upper
partials and less broadband breath supply the requested character. RMS matches
old nominal to within 0.000001 dB; source spectral centroid 620 -> 890 Hz and
1.5–7 kHz energy share 2.83 -> 10.87%. These are objective spectral changes, not
a listening-quality claim or evidence that silver finish determines pitch.
Six mono48kPCM16 files: combined6sloop OR separate body/edge/breath loops (never
both arrangements together), main audition and pitch illustration. No clipping;
450 Hz fundamental retained; combined loop peak -7.96 dBFS, loop boundary step
0.006x ordinary step RMS; split recombination within onePCM16LSB. Generator
report checks all pass, plus root independently checked all6 headers/hashes and
headroom. Original58 files and installed0.9.8 remain untouched.

Confirmed native whistle signal is min(clamp(Pabs_bar - 1, 0, 1), handle).
Pressure availability is saturated above about1bar gauge, so native flow-based
pitch retains valve feathering but does not continuously sharpen from3to20bar
gauge. Actual boiler-pressure pitch across that whole range would need an
explicit authored readout/curve. Do not promise the offline warm-onset glide or
new illustrative pitch law is already in the game.

Read-only FX investigation confirms real DV environment/cab/tunnel/depot mixer
snapshots. Native Horn routes via Outdoors toMaster; actual compiled mixer has
reflection processing, and native sources permit effects/reverb zones. Closed
intact cab vs open/broken windows uses existing native snapshot logic. Keep
masters dry. Doppler requires the native component/configuration and is not
automatically guaranteed for every new source. Full acoustic behaviour and
reflection strength require game listening; no per-wall ray-traced acoustics
claim. Evidence under reference/audio098/native_contract/, including AUDIO_FX.md.
No runtime, Unity assets, model, installation, finalZIP or version bump changed.

## Checkpoint 77 — 18 October 2026. Original exhaust/hooter listening prototypes; NOT installed

James requested original exhaust/chuff/puff and a rich single-bell hooter,
informed by locomotive physics and the modelled whistle. New outputs are
`audio_work/098_physics/`; read its README first. Current recommended exhaust
audition is `exhaust/5AT_exhaust_physics_audition.wav`, not the earlier first
preview `5AT_exhaust_speed_audition.wav`. Hooter nominal/dark/clear auditions
are under `whistle/`. These are offline listening prototypes; no Unity asset,
runtime, physics, model, installed mod or final ZIP changed in this work.
Installed burner/fan 0.9.8 remains checkpoint76, with its exact bundle/runtime
hashes independently checked again. Do not claim new exhaust/hooter installed.

Source generators: `tools/synthesize_5at_exhaust098.py` and
`tools/synthesize_5at_hooter098.py`, NumPy + standard library. New independent
`tools/check_original_audio098.py`: **218 checks / zero failures**, all58 current
WAVs byte-identical after rerunning both generators. Mono48kPCM16, non-clipped,
loop steps within ordinary signal-step range; measured exhaust-loop envelope
rates12/24/36Hz and whistle fundamental450Hz. No listening/native import/game
playback acceptance was performed. Digital integrity does not certify timbre.

Read-only subagents measured saved whistle mesh (110mm OD,90mm bore,28mm post,
crown-to-lip182–194mm, crown-to-languid218mm) and checked installed DV/CCL audio
code + actual stock serialized metadata. Evidence:
`reference/audio098/whistle_geometry/` and `reference/audio098/native_contract/`.
The single450Hz bell hypothesis fits an explicitly uncertain quarter-wave/gas
speed interval; no fake octave-down/chord or tuning from the silver finish.
Dark/nominal/clear vary voicing, not bell count. Only steady four-second loops
are native whistle candidates: separate start/release and precise glide in
auditions are offline studies, not supported native multi-part bank semantics.

Exhaust:36 single-event files =3pressure families x4event slots x3takes, plus
nine12/24/36Hz rhythmic loops, and one final32s preview. Four evenly spaced
events/rev follow the two double-acting cylinders/1.88m drivers. Reduced
fixed-volume adiabatic blowdown provides an envelope scale using annular bore,
10.6%clearance and a Lempor nozzle-area reference. Release timing, effective
area, gas properties and acoustic efficiency remain assumptions. Initial
blowdown mass excludes later piston-driven exhaust. Loop coloration/envelopes,
broad resonances, harmonic balance and waveform loudness remain voicing choices.
It is not CFD, a native-solver modification or a prediction of a real5AT sound.

IMPORTANT native integration finding: current CopyChuffSystem correctly maps
all6native ports but exposes no custom bank. CCL3.1.11 custom
ChuffClipsSimReaderProxy omits mandatory ashesInPipesPortId; native Init fails
before subscribing without it. No automatic default. One supported candidate
fix is a bounded one-field assignment on the registered native sound prefab
at the existing pack-loader firstUMMupdate; this has NOT been implemented or
tested. Upstream proxy correction is another route. Do not add a new DLL,
Harmony, sound scheduler or per-frame polling to solve this one-field gap.
Preserve native water/condensation effects. Whistle can be wholly authored
native LayeredAudio, using the actual flow port and Horn mixer; replacing all
S282 donor layers with one clip would retain donor chord pitch mappings.

Stock exhaust single pulses fade out by2Hz and stock has7lower-rate loops.
The new12/24/36Hz set needs its own8–12Hz pulse/loop crossover; proposed curves
are in exhaust_design_and_checks.json. Do not copy stock fade curves blindly,
or play all3pressure loop textures at full volume. Next: human listening/style
selection, then targeted native authoring/field-gap validation, mix balance and
in-game exhaust/whistle trials. No new release/version bump was made.

## Checkpoint 76 — 18 October 2026. 0.9.8 burner development; validated and installed, NOT packaged

User authorized implementation of electric pressure-atomising starter, actual
steam main atomiser, powered draught fan, both subtle original sounds and
updated physical plaques. Explicitly DO NOT create the final ZIP. After reviewing
the results James authorized installation: "dv not running, you can install,
no rollback". See `build_out/test098_burner/installation-receipt.json` for the
completed installation. Realistic Firing adapter remains deferred. Current
development output: `build_out/test098_burner/`.

INSTALLATION COMPLETE: `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`
now contains local development 0.9.8. All 39 payload files were individually
SHA256-verified after staging and replacement. Old 0.9.7 and its generated UMM
DLL cache were removed, without retaining an installed rollback copy. Other mod
Info files and UMM settings are unchanged; saves and optional brakes/4K skins
were not touched. No game launch. `installation-receipt.json` and
`unpackaged-validation.json` in the development output record the exact files.

Canonical source changes are in `unity_src/Editor/` and `runtime/`. Source backup:
`backups/source098-20261017/`. Expanded existing Wardale5ATPaints.dll contains a
small native SimComponent for sequencing, preserving oilValve/EXT_IN and legacy
oilValve/val save identity. It is installed in the registered native prefab at
the existing bounded first-UMM-update setup point, before world spawning. No
Harmony, new mod dependency or spawn polling. Native resources, transfer, battery,
steam/boiler, airflow arithmetic and layered audio remain authoritative.

Read `docs/BURNER_098.md` and the local payload README for current controls,
assumptions and test instructions. START BURNER toggles the electric starting
burner; DRAUGHT FAN is battery-powered; ATOMISING STEAM consumes boiler steam;
MAIN FUEL meters the main burner once steam/air/flame are proved. Main firing
begins at >=4 bar absolute, with effective valve pressure >2 bar; fully open
the steam wheel for the first handover test. F4 native headings remain, with
Light Fire as the button and obsolete Shovel disabled. Half-second native
computational inventory replaces the eight-second/pulse primer. Native firebox
combustion response is 0.1 s, matching the smaller oil inventory. Atomiser steam
is separately metered even with fuel isolated. Do not revive the earlier pulse
primer or free-air workaround.

Final exported bundle SHA256 `ca30629f06974a6b121537189f7df8f7f3af3e4938910780b21adc58efb81f1c`.
Compiled AND exported runtime SHA256 `66fa71428a414c2c9dffd2f6d80d58136c0c62db60cccff08791b4f5cb31822f`.
Authoring `validation.txt`: **1,891/0**; final `burner098-checks.txt`: **100/0**;
compiled logic `logic-tests/handover-checks.txt`: **17/0**; hash-bound
`preservation-audit.json`: **645/0**. Build-tool warnings zero. Export/catalogue,
base-paint and native-state gates pass. Final build log is `unity-build-4.log`;
final native fixture log is `unity-burner-checks-final.log`. Earlier diagnostics
are historical. Both cab review PNGs were visually inspected: four correctly
fitted labels, no new grab-blocking geometry. Their temporary-scene camera and
lighting are not a gameplay visual acceptance result.

Stationary native Standard startup: handover 108.5 s, starter manually stopped
after ten seconds of proved feed at 118.5 s, working-pressure threshold 21.8 bar
absolute at **302.5 s**. Fuel 10.2205 L; coupled battery charge 4 ->3.94901 MJ.
Comfort 87.1 s; Realistic 566.7 s. Actual native fresh boiler is near atmospheric
saturation, not 20 C. Explicit stationary startup heat compression uses the
game difficulty parameter, fades near working pressure and latches off after
warm-up. It is not an energy-conserving full-scale engineering heat balance.
Separate hot matched-load test: 30 minutes, mean boiler heat 11.159 MW, final
pressure 21.89405 bar absolute, water 5000.018 kg, fuel 819.3522 L, coupled
charge restored to 4 MJ with native dynamo/full fan. Startup gain stays one.

Live acceptance is PENDING: physical/F4 input edges, sound balance/occlusion,
flame failure and low-water/damage trips, AUX/battery/tender shutdown during
both firing modes, hot save/reload and distance streaming, driving and VR.
Two native-readout ticks are allowed at initial hot-state recovery only while
the explicit power/fuel/health permissions are satisfied; MAIN-off isolation
is regression-tested and cannot be deferred. Saved electric starting never
auto-resumes; saved lockout persists. The five-second failed-ignition timeout
and low-water/damage paths are implemented, not all exercised by the fixture.
The earlier 40+ km/h crew-clipping report remains unresolved and unrelated.
No game launch, Nexus upload or final release ZIP. Installed replacement retained
no rollback copy as requested. Existing source/4K/Kss ZIPs untouched.
Current docs replace obsolete operating instructions; their previous text is
archived as history under `docs/history/pre098-20261018/`.

## Checkpoint 75 — 16 October 2026. Targeted cubby repair, release artifact checked, 0.9.7 installed

CURRENT canonical ZIP: `build_out/release097_cubby/Wardale 5AT 0.9.7.zip`, SHA256 `7ce3022268ea1e5aa40c911ad9cc5bcb1632b6d926f8ac63804ac1304701d808`. Installed bundle SHA256 `aa73f3a8993c6d6a3c1bbd8a3874ad2dd972ed9729774c39b962a675b1e48960`; 35 files individually verified. Previous installed exterior-only 0.9.7 archived outside Mods at `backups/install097-20261016-164337/`. Receipt in that backup and `build_out/release097_cubby/installation-receipt.json`. Earlier 0.9.7 ZIPs are historical, lacking this cubby repair. No game launch or Nexus upload.

James requested a TARGETED repair, version unchanged, followed by a release double-check. Only four mounting MeshFilters were added to the tender's existing placement list: Cubby side -1 (24 triangles), side 1 (38), back wall (46), floor edges (10). Geometry is clipped directly from tender_body inner planes x=+/-0.420, authoring z=-6.100, and tender_vestibule_fittings visible chequer floor y=1.405; tender car-local z = authoring z +9.4625. Clearances exclude ladder zone, central 540 mm floor path, handbrake/column, fuel valve, fixed oil contents gauge and wall lamp. Floor anchors are confined to narrow clear edges; native gadget footprint requirements still apply. No geometry/UV, material, collision, animation, simulation, power circuit or DLL changes. Existing tender lighting supply/native cabin-only gadget restrictions remain unchanged.

Validation: build 1,875/0; export/base paint/native-state gates pass; build-tool warnings zero. Two pre-existing CS0252 Editor warnings in Proto5ATControlSounds.cs remain unchanged, not suppressed. `build_out/cp75_cubby_review/checks.txt` has 180/0 including installed-native placement collider generation/alignment and explicit positive/negative rays for upper back wall, gauge, lamp, valve, handbrake, ladder and central floor path. Fixture records final bundle SHA256. Preview cubby_surfaces.png is diagnostic green only; no preview Renderer/collider is included in the mod. All 30 regions total 5,516 mounting triangles (previous 5,398 +118 cubby).

`build_out/release097_cubby/preservation-audit.json`: 57/0; explicitly confirms all 26 prior mounting meshes are unchanged, plus all protected pre-existing runtime data outside the declared new mounting assets/references. `tools/package_release097_gadgets.py --cubby` packages exact 35 files, ties fixture/audit to exported bundle hash, retains integrated skins and permissions/license. `tools/check_release097_cubby.py` / release-check.json: 20/0; verifies ZIP hash/CRC/every file, one canonical UMM identity at 0.9.7, no nested ZIPs, unchanged dependencies/paint-loader entry, six skins/eighteen 2K PNGs, license and player instructions, passing build/fixture/audit with matching bundle hashes.

Release status: ARTIFACT READY / GAMEPLAY ACCEPTANCE PENDING. ZIP is structurally valid for UMM/Nexus, but actual gadget mounting/fastening/wiring/power, save/reload, streaming and VR have NOT been exercised in the game here. Before calling the feature fully release-tested, perform a live cubby mount, operate handbrake/fuel valve/climb, and save/reload. The separate 40+ km/h crew clipping report remains unresolved, not claimed fixed. First cubby preview exposed gauge/lamp footprint omissions; final rebuild adds both explicit exclusions and negative checks. Raw build regenerated the mod folder without the separately supplied license files; they were restored byte-for-byte from the previous package before final preservation/package checks. Final successful logs/receipts supersede initial diagnostics.

## Checkpoint 74 — 16 October 2026. Flat exterior gadget support added, rebuilt and installed as 0.9.7

CURRENT source, ZIP AND installed mod now include exterior support. Canonical ZIP: `build_out/release097_exterior_gadgets/Wardale 5AT 0.9.7.zip`, SHA256 `32f4c67ca3f82ff1ea2a8ba2871393d5aa9ff16607fa3023f6f0225491e29d5f`. Installed bundle SHA256 `42875d1906ec9ef70fe0e09f67d49110fbdd315f65039337f7499145c95b16a0`; 35 installed files individually verified. Previous cab-only 0.9.7 archived outside Mods in `backups/install097-20261016-144526/`. Installation receipt in backup and new release output. Earlier release097_gadgets ZIP is historical, lacking exterior support. No game launch/Nexus upload.

User requested a scan and implementation on FLAT exterior surfaces, vertical/horizontal only, retaining version 0.9.7. A read-only subagent checked source plane coordinates and access exclusions. `BuildExteriorGadgetSupport()` in Proto5ATGadgets.cs runs after the cab support step, before native states. It clips actual triangles from a named source/coordinate-plane whitelist with outward axial normal >.999999, then performs the existing hidden-layer/sliver cleanup. This prevents curved surface tangent facets or sloping decks becoming accidental mounting surfaces. All seven previous cab meshes remain byte-for-byte normalized identical; their curved wheelwell support is still allowed INSIDE the cab. The exterior flat-only constraint does not retroactively restrict cab support.

12 locomotive exterior regions: two cab sides, two firebox side patches below washout covers, two horizontal running-board strips, two valance strips, two straight lower deflector faces (stopping below the curve), fixed rear cab face and fixed front-panel patch. Seven tender exterior regions: both side panels, horizontal crown, horizontal rear deck, fixed raised rear walkway and fixed front/rear end patches. All 19 scan candidates produced valid geometry; none skipped. Source report `build_out/release097_exterior_gadgets/exterior-gadget-scan.txt`. Exclusions cover doors/window openings, handrails, plate space, proud stripes on main cab/tender panels, service pockets, battery access, rear ladders, top manhole/vents/antenna and water-lid sweep. No roof, boiler barrel, curved shoulders, tender transition slope or moving door/lid was registered. Native gadget footprint and vehicle requirements still apply; no claim every gadget fits every panel.

Tender now has its own existing-native TrainCarCustomizationProxy, electronicsFuseID=`fiveATLightFuse.POWER`, with empty standard port mappings. Powered tender gadgets follow the EXISTING tender lighting circuit/broadcast supply; no new fuse, breaker, load graph or invented speed/fuel readings. Locomotive MAIN/seven standard readings unchanged. The tender lighting fuse is controller-driven; no independent gadget short-circuit trip/reset behaviour is promised. Native cabin-only gadgets can still reject a tender with no cabin. No new DLL, dependency or MU support added.

Validation: build 1,875/0, build-tool warnings zero, export checks pass. `build_out/cp74_exterior_gadget_review/checks.txt` has 152/0: retained cab support/ports, exact 19 loco + seven tender region counts, unit rendererless/colliderless authoring frames, per-triangle exact vertical/horizontal planarity for exteriors, and installed native generator alignment. Native output counts 19 loco + seven tender, all triangle-centre rays flush; total mounting triangles 5,398 = 2,395 existing cab + 3,003 exterior. Green preview render meshes have a temporary 1.5 mm display offset only and are absent from the release. Exterior screenshots alongside checks. This controlled Edit Mode native generation fixture is NOT full game mounting/wiring/charge/save/streaming/VR validation.

`tools/audit_gadget_candidate.py` compares prior cab-only bundle: 57/0, all seven original cab meshes explicitly equal, and all pre-existing protected runtime objects/materials/textures/colliders/animations/sim unchanged outside declared mounting subtree/two proxies per car. `tools/package_release097_gadgets.py --exterior` creates/byte-verifies one-root 35-file UMM ZIP with license/permissions/skins. `tools/install_release097_gadgets.ps1 -Exterior` checks closed game, confines exact move paths, archives existing main, handles already-absent old companion, then verifies all files. Latest main remains canonical PROTO5AT, same enabled UMM setting; optional brake/4K mods, saves and settings unchanged. Gameplay acceptance and the separate unresolved 40+ km/h report remain pending.

## Checkpoint 73 — 16 October 2026. Combined 0.9.7 installed at James's request

CURRENT INSTALLED: main 0.9.7 in `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`. Exact 35 files from checkpoint 72's combined ZIP installed and individually SHA256 verified. ZIP hash `0a327cd5c42596b2a3624e84362247f63bb498cf9ce480e15ac86de5cbb78895`; installed bundle `b01566abf0404948550accd4330b7833bbd52619948e4d5366ceca0b5b4895b7`. Old main 0.9.6 and separate Builtin Paints 0.9.6 moved outside Mods to `backups/install097-20261016-142902/`; no recursive deletion. Receipt in that backup and `build_out/release097_gadgets/installation-receipt.json`. MAIN UMM ID/enable setting retained. No unrelated mod, saves, settings or optional brake/4K pack changed. Game was closed, not launched by this installation.

Pre-install verified exact ZIP CRC/content hashes, identity/entry point, six skin definitions/eighteen PNGs, eight corrected running-gear guard boxes (four rear boxes 1.32 m high), seven explicit placement mesh references with automatic safety-collider reuse disabled, MAIN power, hash-linked curved-deflector build/preservation evidence. Source/native fixture/build validation remains checkpoint 72. Live mount/wiring/power/save/streaming acceptance and unresolved 40+ km/h report remain pending; installation itself does not establish those fixes.

## Checkpoint 72 — 16 October 2026. Expanded native cab gadget support, combined 0.9.7 candidate

CURRENT candidate: `build_out/release097_gadgets/Wardale 5AT 0.9.7.zip`, SHA256 `0a327cd5c42596b2a3624e84362247f63bb498cf9ce480e15ac86de5cbb78895`; bundle SHA256 `b01566abf0404948550accd4330b7833bbd52619948e4d5366ceca0b5b4895b7`. It includes the earlier 0.9.7 integrated paints, measured guard correction, curved deflectors AND new cab gadget support. Older release097_integrated/release097_deflectors outputs are historical and lack this complete feature set. Installed remains main 0.9.6 plus separate Builtin Paints 0.9.6. No installation/upload/game launch performed. Tutorial remains investigation only, outside this implementation.

User requested broader fixed mounting areas including backhead, rear walls and wheelwells, then authorized implementation and subagent help. A subagent verified native electrical/port semantics and reviewed the integration without edits. `unity_src/Editor/Proto5ATGadgets.cs` builds seven rendererless, colliderless authoring MeshFilters: both inward side walls, both rear-wall sides, both exposed wheelwell top/inner sides, and clear backhead regions. Triangle polygons are clipped directly from the final visible cab_shell/boiler geometry; no guessed floating rectangles or safety colliders. Cabinet, hooks, folded seat, lighting panel, fire view and individual backhead controls/indicators are masked. Lever exclusions include sampled full travel plus 65 mm margin. Native item bounds/requirements still determine whether a particular gadget fits. No moving door/window/hatch or exterior mounting support is claimed.

Side shell has an inner liner in front of some outer wall faces. A temporary build-only PhysX probe removes hidden layers and sub-millimetre clipping slivers; it does not change visible or walking geometry. Final placement surfaces total 2,395 triangles (76/136/51/54/138/75/1865). Native-generated colliders exist only in the normal gadget system; no extra runtime script or DLL was added for gadgets.

Root `CustomizationPlacementMeshesProxy` uses these seven explicit meshes, generateFromTrainInteriorCols=false. Root `TrainCarCustomizationProxy` uses the real `fiveATFuse.MAIN` breaker (native gadgets can trip their fuse, so derived MAIN+AUX logic fuse was rejected). Explicit read-only standard ports: WheelSpeedKMH -> traction.WHEEL_SPEED_KMH_EXT_IN; Fuel/FuelMax -> tenderCoal.AMOUNT/CAPACITY (actual firing oil litres); Oil/OilMax -> oil.AMOUNT/CAPACITY (lubricant); Sand/SandMax -> sand.AMOUNT/CAPACITY. OnValidate serializes Ports JSON. Do NOT use AutoSetup: it can misassign battery charge as fuel or arbitrary heat as temperature. Native base-control gadgets still see controlsOverrider; read-only standard readings do not disable native control gadgets. No MU added or invented diesel-specific readings. Gadget power follows MAIN; no individual gadget wattage is added to the custom battery load graph.

Build hook runs after final UV/fit corrections and before native states. Final build: 1,875 checks / zero failures, build-tool warnings zero, exported catalogue/base paints/native-state checks pass. `build_out/cp72_gadget_review/checks.txt`: 42/0, including JSON import restoration, seven valid unit-frame geometry references, no new visible/walking components, and all 2,395 triangle centres raycasting flush in both authored colliders AND the installed native GenerateCustomizationMeshes output. Native holder lifecycle is explicitly invoked in an Edit Mode fixture with controlled inactive car/interior inputs; this is NOT a full importer, game activation or streaming test. Green overlays are preview-only (1.5 mm render offset to avoid z fighting), absent from bundle.

`tools/audit_gadget_candidate.py` / `build_out/release097_gadgets/preservation-audit.json`: 55/0. Against the deflector candidate, all pre-existing normalized runtime objects, textures, materials, colliders, animations and sim are unchanged after excluding ONLY declared gadget subtree/assets/two proxies and their root component/child references. Checks confirm seven exported mesh references, disabled automatic collider cloning, MAIN and seven serialized read-only ports; loader and embedded data unchanged. `tools/package_release097_gadgets.py` creates one-root 35-file UMM ZIP, verifies CRC and each file byte-for-byte, retains permissions/license and embedded skins, and excludes developer docs. Package hash receipt is package-validation.json.

Gameplay acceptance REQUIRED: physical mount/drill/fasten/solder/remove, a charger on the wheelwell where its footprint fits, speed/readout gadgets, MAIN off/on and native breaker trip/reset, native save/reload/streaming and desktop/VR. No successful live placement, actual gadget charging, save persistence or universal gadget compatibility is claimed. The separate 40+ km/h crew clipping report remains unresolved. Earlier unpruned geometry fixture failed on hidden liner/sliver faces; final unity-final.log/checks.txt supersedes that diagnostic. Initial bundle audit needed Unity's automatic mesh asset naming (Gadget_*) and generated manifest files normalized; no runtime changes were waived beyond declared additions.

## Checkpoint 71 — 16 October 2026. Curved deflectors and cab gadget scan

User authorized a cab gadget placement SCAN and a deflector shape fix, with a subagent helping. The subagent performed the read-only scan. No gadget placement components or electrical mappings are implemented. See `docs/CAB_GADGET_PLACEMENT_SCAN_2026-10-16.txt` for fixed wall candidates, exclusions, source evidence and remaining checks. Do not register all of cab_shell or reuse broad safety colliders.

Newest separate UNPACKED 0.9.7 candidate: `build_out/release097_deflectors/Wardale 5AT/ccl_bundle`, SHA256 `ee780a0346e796649d48519ee20f4fb3d888ce43f5abe4b57dec5a91930ed05b`. The older release097_integrated ZIP is unchanged and DOES NOT contain the curve. Installed game remains 0.9.6 plus its companion; no install/upload performed.

`unity_src/Editor/Proto5ATDeflectors.cs` derives meshes AFTER ApplyUvLayout2 and BEFORE native state generation. Original Blender/FBX remains flat; the build step creates the shipped curve, consistent with other fit corrections. Include this file in future source exports. Lower geometry at/below y=2.45 m is unchanged; upper plates curve inward to 200 mm at y=3.204 m. Stays follow the same deformation towards plate attachments. Normals are transformed analytically, tangents recalculated. Eight height bands interpolate final atlas UVs: no texture edit/repacking. All three LODs share the form. Active deflector pair: 1,192 -> 3,256 triangles (+2,064, not three simultaneous copies).

Validation: `build_out/cp71_deflector_review/checks.txt` has 40 passes / zero failures across source LODs, UV channels, material slots, lower vertices, normals and finite geometry. Before/after neutral previews and final generated painted-prefab previews are alongside it. Build 1,875/0, build-tool warnings zero; exported catalogue/base paints/native-state checks pass. `build_out/release097_deflectors/preservation-audit.json` compares previous 0.9.7: only three Mesh objects and two MeshFilter references differ; every other serialized object type is unchanged, including colliders, textures/materials, animation and simulation. Final mesh attribution also relies on targeted authoring traversal and visual review, not solely the normalized audit. No new gameplay or VR validation claimed.

Diagnostics retained: first source fixture round-tripped unchanged lower vertices through transforms, failing strict equality; now lower vertices bypass transforms and pass. First build attempted deformation before the UV-map hash lookup, which refused the unknown mesh. Final ordering applies the existing published UV layout FIRST and interpolates those final coordinates. Do not move this step back into early PolishMesh. Preview cameras now use the build's 180-degree orientation. Final successful review/build logs supersede earlier diagnostic failures.

## Checkpoint 70 — 16 October 2026. 0.9.7 unified paint candidate and collider investigation

**Current:** installed main + separate 2K companion remain **0.9.6**. Source and new test candidate are **0.9.7**, `build_out/release097_integrated/Wardale 5AT 0.9.7.zip`, SHA256 `9882bd63190a1325e6a0b2fe1c7db2785ca1ef951f118bd3ebfdc2816d3aacff`. Bundle SHA256 `f58a5929017b634ee40ea59628c98980a2331c58661351e15ead46d7e8c855e3`. No installation, game launch, save edit or Nexus upload here. Detailed findings/limits: `build_out/release097_integrated/INVESTIGATION_AND_TEST_REPORT.txt` and `release-validation.json`. The historical `release097_access_safety` folder is NOT this new 0.9.7.

**New explicit user authorization supersedes checkpoint 67's no-loader decision:** James now wants one model+paint mod with a small DLL because players miss the second download. The main contains the exact former six definitions/eighteen PNGs under BuiltinPaints, plus `Wardale5ATPaints.dll`. Mandatory dependencies stay CCL + Custom Licenses; SM remains optional. No Harmony patches/global fix/Dads Toolbox dependency. `runtime/Wardale5ATPaints.cs` is the scoped UMM entry point; it schedules one Update after synchronous activation, invokes checked native SM single-mod discovery, and immediately removes the callback. Native automatic discovery skips this EntryMethod mod; CCL still imports it normally. SM's private API is checked by exact signature; unsupported versions warn. Main deactivation unloads synchronously, since inactive UMM entries don't update. An already-active or later-activated legacy companion becomes sole paint owner; disabling it restores embedded ownership, without toggling the real vehicle entry or changing its metadata. Remove the redundant companion on a clean 0.9.7 update; retain the NEW main mod's internal BuiltinPaints directory. No other mod's files are deleted at runtime.

The other session's `B:/GitHub repo/dads-toolbox/src/SkinRegistrationFix.cs` and `SkinDamageFix.cs` were read first, not edited. Installed 0.4.0 and latest Player.log show both guards active. Its code-mod filter leaves this helper's responsibility separate. The standalone main still does not correct SM's global destroyed-prefab repaint bug; no new claim of universal damage compatibility. `docs/SKIN_MANAGER_HANDOFF_2026-10-15.txt` now distinguishes the old 0.9.6 workaround from the new authorized packaging.

**Confirmed collider correction:** 0.9.6's broad guards reached y=1.76 over the y=1.40 cab floor, producing invisible obstructions at 76 deck samples. `Proto5ATModelPolish.cs` splits each at z=-2.73. Front guard centre `(side*.975,.90,1.735)`, size `(.760,1.72,8.93)` retains original front protection. Rear centre `(side*.975,.70,-3.22)`, size `(.760,1.32,.98)` stops at y=1.36 beneath the deck. Both walkable/items receive the split; all four item boxes have native grab pass-through. Real wheelwell/floor collision and every rendered mesh/animation remain unchanged. No player carry DLL, speculative broad platform or VR trigger resize was added.

**40+ km/h clipping report remains unresolved.** Units are confirmed km/h; reported version autofill says 0.9.6, James is checking actual version. Desktop/VR, curve/grade, idle/walking/lean/gangway action and exact surface remain unknown. Controlled native idle/carry tests do not reproduce ejection and do not certify live gameplay. Don't advertise the report fixed by 0.9.7 or assert the guard intrusion was its cause. Capture a matching run before changing movement architecture.

Validation: build **1,875/0**, build-tool warnings zero; two existing CS0252 Editor warnings in ControlSounds remain unrelated. Full normalized preservation + exact guard-split/data/loader audit **79/0** preserves 604 meshes, 42 textures and all non-guard runtime data except pack version. UMM loading/event + installed SM disk discovery/lifecycle/legacy coexistence/representative LOD repaint **131/0**, no manually injected skins; only CCL import body controlled. Actual authored panel Play Mode **51/0** exercises the final DLL and embedded PNGs on all 12 engine/21 tender external atlas slots and retains cab maps. Door/oil-cap regression **89/0**. Final motion/coverage **398/0**: 486 cab + 82 tender rendered deck samples, zero missing floor collision; extra upper blockers 76 -> 0; existing native three-hit VR safety predicate 486/486. Eight standing locations × six speeds 0–167 km/h × four simulated pose rates × straight/150 m yaw curve × 120 poses; native FPC idle, floor reparent and interior sync methods, native player dimensions/layer/kinematic body. Initial contact supplied and UI/input provider stubbed; no walking, leaning, banking/grades, true FPC Update/physics-LOD/VR device/full-track simulation claims. Earlier wrong-reflection/name-filter/invalid deck-point/forced-Move fixture failures are retained and explained in the report.

Evidence: `reference/cp70_release097/{integrated_loader_final,integrated_actual_panels_final,motion097_player_body,access097}`, baseline compressed logs/hash inventory and runtime-log summary. Latest retained 0.9.6 log has zero inspected non-convex/occlusion/unknown-5AT/reparent warning strings; it does not reproduce or rule out the reporter's motion failure.

Next live acceptance: clean single-main install with old companion removed; repeated dirty/clean/primer paints on both vehicles/open panels/LODs, external 4K, SM disabled, streaming and saves; reproduce both crew positions at 20/40/60+ km/h with reporter's VR/desktop and action details. Actual oil-can refills and VR hardware remain pending. Candidate is test-only, not release-certified. Build: `unity_src/Build.ps1 -OutputName release097_integrated`; audit/package: `tools/audit_release097_integrated.py`, `tools/package_release097_integrated.py`. Existing source/4K/Kss release ZIPs unchanged; the NEXT source export must include new `runtime/` source/build files required by Build.ps1. Older installed/source statements below are historical.

## Historical checkpoint 69 — 15 October 2026. Both 0.9.6 mods installed; 0.9.5 removed

At James's explicit request, installed **Wardale 5AT 0.9.6** into `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT` and **Builtin Paints 0.9.6** into the separate `Mods/Wardale 5AT Builtin Paints` folder. The game was closed. Clean replacement removed the old 0.9.5 files and embedded `BuiltinPaints`; no old overlay remains. Both mod IDs occur exactly once. Main and dependencies were already enabled; added the explicit enabled UMM entry for `PROTO5AT_BuiltinPaints`, preserving existing settings. Installed **10 main + 28 companion files** are SHA256 verified against the two approved archives. All **769 existing separate livery/brake/Skin Manager files** were hashed before/after and are unchanged. No save files changed, no new rollback copy, no game launch or Nexus upload.

Current main archive remains `build_out/release096_access_safety/Wardale 5AT 0.9.6.zip`, SHA256 `724b8d51f61404522c181534e3fdc240f026e34cfe212974bc34282550c76265`; installed bundle SHA256 `df67034cdf205e9ffed855b7a949389e2e962dc580338e8a22759ebc8dd30a6f`. Companion remains the unchanged `release096_skin_damage/Wardale 5AT Builtin Paints 0.9.6.zip`, SHA256 `bc6f88fde1928731f7e1826da718d026b6ff5b13ffaf84439d62c66d0abd7531`. Receipt: `build_out/release096_access_safety/installation_receipt.json`. Installation command: `tools/InstallAccessRelease096.ps1`. Gameplay acceptance and external Skin Manager destruction compatibility remain pending as described below. Older installed/version claims are historical.

## Historical checkpoint 68 — 15 October 2026. User renamed the access release to 0.9.6

**Current source/candidate version is 0.9.6**, not 0.9.7. James explicitly requested that the complete access candidate be called 0.9.6. Canonical UMM download: `build_out/release096_access_safety/Wardale 5AT 0.9.6.zip`, SHA256 `724b8d51f61404522c181534e3fdc240f026e34cfe212974bc34282550c76265`. Bundle SHA256 `df67034cdf205e9ffed855b7a949389e2e962dc580338e8a22759ebc8dd30a6f`. This includes **all** checkpoint 67 door/oil-cup/native fall-safety changes plus checkpoint 65 skin/damage corrections. The older `release096_skin_damage` main ZIP and the `release097_access_safety` ZIP are historical candidates; use neither as the current main download.

Changed the authoring `Proto5ATBuild.Version`, rebuilt with `Build.ps1 -OutputName release096_access_safety`, and verified both UMM Info.json and serialized CustomCarPack.Version equal 0.9.6. Updated player README/changelog and rebuilt the single-root UMM ZIP, with CRC and payload hashes verified. Build 1,871/0, zero reported warnings. Exact full normalized object-class and container-target comparison against the tested access candidate: **54 checks / 0 failures**, allowing only the verified pack-version change and existing randomized damage-mesh labels. No runtime/geometry/physics behavior changed; prior 89/0 native access fixture evidence is carried forward, not claimed as a new gameplay run. Evidence: `build_out/release096_access_safety/checks/renumber-preservation.json`, `release-validation.json`, `RENUMBERING_REPORT.txt`. Reproducible packaging/compare command: `tools/renumber_access_release.py`, after the build.

**Installed main remains 0.9.5**; no installation or upload performed. Existing `release096_skin_damage/Wardale 5AT Builtin Paints 0.9.6.zip` is unchanged and remains the correct separate 2K file. No integrated paint DLL or Skin Manager modification. All known limits and live acceptance in checkpoint 67 remain: actual oil refilling, moving-cab/VR/save/streaming checks and the external Skin Manager destruction/reload correction are pending. `docs/SKIN_MANAGER_HANDOFF_2026-10-15.txt` remains current. Older version/source/install claims below are historical.

## Historical checkpoint 67 — 15 October 2026. 0.9.7 native access candidate; Skin Manager handoff

**Current:** installed main remains **0.9.5**. Source and new candidate are **0.9.7**, at `build_out/release097_access_safety`; no installation or upload performed here. UMM ZIP: `Wardale 5AT 0.9.7.zip`, SHA256 `abdc56b0b09c5cf8d6c0cfb9c559d36d5cd94e2344c5e854157bfbb43da136d6`. Bundle SHA256 `d635ec1370ea4d2a64570f908fcb1de309645876d3058cb0995c2a3b652f3051`. It includes the earlier 0.9.6 corrections. Full evidence/limits: `build_out/release097_access_safety/INVESTIGATION_AND_TEST_REPORT.txt` and `release-validation.json`.

James resolved the earlier scope question: keep the **separate 2K data pack** as a second main Nexus file; another session is coding a Skin Manager correction. **Do not add an integrated 5AT loader DLL or modify Skin Manager here.** Exact handoff: `docs/SKIN_MANAGER_HANDOFF_2026-10-15.txt`, covering both early discarded CarIds and the separate exploded-prefab theme overwrite. Existing `release096_skin_damage/Wardale 5AT Builtin Paints 0.9.6.zip` works with 0.9.7 unchanged (minimum main 0.9.6), SHA256 `bc6f88fde1928731f7e1826da718d026b6ff5b13ffaf84439d62c66d0abd7531`. SM destruction compatibility remains unresolved here.

User then confirmed suspected door falls and difficult/inaccessible oil cups after collision was added. Confirmed seven hinged doors lacked separate player solids; only the rear cab door had one. `Proto5ATOpenables.cs` now applies the existing moving walkable-collider pattern to all eight hinged doors, including normal/exploded EI prefabs. All retain Interactable grip collision. `Proto5ATAccessSafety.cs` adds the supported native `[fall safety]` trigger and teleport-pass-through to the persistent engine cab root. This is **VR room-scale protection**, not a solid invisible floor or proof that every desktop high-speed exit is fixed.

Oil-cap obstruction is confirmed against the actual serialized non-VR grabber mask **205533185**, which includes item layer 12 and excludes walking layer 11. Two broad invisible item-layer running-gear guards intercept the cap-opening rays. `Proto5ATModelPolish.cs` adds native `GrabberRaycastPassThroughProxy` only to those two guards; item/walking physical collision remains. Removing only those markers in the fixture restores the obstruction for all six cups. Actual cab/backhead surfaces remain solid. No visible running gear/model, UV, art, animation, simulation, cup position/provider/save order changed.

Rear-cup access remains physically pose-dependent: 1,188/1,296 representative cap approaches succeed across nine reverser clips × 24 phases × six cups (90 require crouching). Each rear cup succeeds 162/216; the other four succeed 216/216. All 108 remaining blocked approaches exactly match a **real rendered cab-floor triangle**. Stop with rear cups exposed; do not make actual bodywork transparent merely to satisfy an all-pose access expectation. Fixture uses representative native 50 mm cup grips and installed native grabber/hinge classes, not actual oil-can refill or a complete imported/spawned train.

Checks: Unity build **1,871/0**, zero reported warnings; independent full normalized serialized preservation **78/0**; final native interaction/physics fixture **89/0**, including eight closed/open door apertures and native grabbing, all cab-entry capsule blocking, exact native three-hit nonalloc fall-safety query, cup-ray obstruction/reversal and rendered-face occlusion checks. Paths: `reference/cp67_access_safety/final_native_contract/checks.txt`, `build_out/release097_access_safety/checks/preservation.json`. All 604 meshes, 42 textures, material/render/animation bindings and existing simulation preserved; exact declared additions only. Earlier wrong-mask/overstrict-pose diagnostic failures and initial export-count assumption are retained and explained in the full report.

Next: install only when authorized, then test moving cab retention, all six **actual** cap openings/refills, doors/streaming/save behavior and VR hardware if available. No full-game acceptance was performed. Radio startup instructions now explicitly explain manual MAIN/master/oil feed/atomiser setup; startup behavior was not changed. Source/4K/Kss public archives are unchanged. Checkpoints below are historical; their older installed/source statuses and unanswered scope questions are superseded by this checkpoint.

## Historical checkpoint 66 - 15 October 2026. First public 0.9.5 bug report; analysis/proposal only

Nexus issue 1151408, "Some bugs I found", reports radio startup failing to sustain fire and repeated cab exits at speed. Full read-only analysis/proposal: `reference/cp66_public_bug1151408/ANALYSIS_AND_PROPOSAL.txt`. No product fix, build, install or Nexus reply was performed. Installed main stays 0.9.5; existing 0.9.6 candidate/ZIPs are unchanged and remain test-only as described below.

Native steam StartupHelper never opens MAIN, tender oil master, oil feed or atomiser; 0.9.5 defaults these off/closed, and the shared ignition request is subject to the explicit primer power/supply gate. A one-time firebox fill does not establish sustained oil feed. Recommend explicit manual oil setup/radio limitations in operating instructions, preserving cold defaults and interlocks. Complete automatic oil startup would require supported upstream startup-preset/callback support or separately scoped code, not an unproven data-only fix.

Cab root cause remains unresolved: no reporter log/clip, speed, desktop/VR mode or direction of departure. 5AT has native walkable mesh floor ownership but lacks stock [fall safety] trigger volumes. Native CharacterControllerMover uses these for VR room-scale movement; their omission does not establish a desktop high-speed cause. Native active S060/S282 floors are mesh-based; their old primitive floor branches are INACTIVE. BR86 has active primitive floor boxes, a comparable alternative only. Proposed first correction if VR: correctly fitted native fall-safety triggers, then a motion A/B test. Do not replace the floor or add a parenting DLL without a supported reproduction. No claim either symptom is fixed by 0.9.6.

## Historical checkpoint 65 — 15 October 2026. 0.9.6 skin/damage test candidate; Skin Manager boundary open

Current installed main remains **0.9.5**, bundle SHA256 `330e022834fef91e74477f4158c263f4f2795805c9103d6d800570a5f01a02a0`. Source/build candidate is **0.9.6**, `build_out/release096_skin_damage`. Not installed or uploaded. Main bundle SHA256 `8c47829de754deac09b068f2b88d3d52d8e911fdeba15c24a5ad88021c7b739e`. Full report: `build_out/release096_skin_damage/INVESTIGATION_AND_TEST_REPORT.txt` and `release-validation.json`. This is not release-ready: native checks pass, but the combined Skin Manager explosion/reload case has 18 confirmed failures.

James reported built-in black-to-blue moving-panel repaint failure and missing destruction appearance. Confirmed and corrected 5AT causes: ten explosion targets per vehicle point at dummy plates/coupler previews deleted by CCL import; keep real custom buffer pads and remove only doomed targets. Native tables are now 363 engine/99 tender targets. The actual Car Changer prefix exposes invalid 5AT references; native handling also fails on them, so do not blame Car Changer. Dedicated non-convex glass collision was outside native collider branches; exact meshes now live in both `[colliders]/[walkable]` and `[items]`, reparented by native setup to its kinematic interior Rigidbody. No new Rigidbody, convex approximation or geometry change. Add one inert `_OcclusionMap` property to Dry Interior, retaining exact surface code. Direct missing-property reads reproduce the log error; old runtime caller remains unconfirmed.

Repaint root cause: Skin Manager's main-mod Active callback scans six embedded configs before CCL registers the liveries, rejects them permanently, then removes panel painters later. Export the unchanged six configs/eighteen 2K PNGs as a separate **PROTO5AT_BuiltinPaints** data mod, requiring Skin Manager and PROTO5AT-0.9.6 and loading after main. No DLL, new themes/vehicles or main-mod dependency. Standard separate 4K packs are the working comparable. Main no longer embeds skin.json files. UMM overlays old main files: remove old `BuiltinPaints` or cleanly remove/reinstall main before game launch. Never bundle sibling mods into one main upgrade ZIP: UMM rewrites first-level folders on upgrade.

Additional confirmed compatibility defect: native explosion -> exploded prefab load -> InitializeObjectPaint -> Skin Manager AfterInitializePaint -> ReapplyThemes ignores `isExploded` and disabled painters, resetting 209 engine/29 tender painted renderers. The 2K companion does not fix this. Native per-leaf object swaps would break existing global LOD/animation binding without a substantial restructure; no such workaround was added. An asynchronous user question asks whether to retain CCL-only with this limitation or also prepare a separate Skin Manager correction for review. Do not modify/install Skin Manager until that scope choice is answered. Zero condition is not automatically the native exploded flag, and engine explosion does not automatically scorch the tender; no extra blast/state owner was introduced.

Validation: Unity build 1,852/0 and zero reported warnings; exported states 324/0, paints 54/0, catalogue 32/0, career 16/0. Native import/destruction A/B 5,652/0 reproduces expected old exceptions; candidate native/Car Changer repeat explosion/repair 5,628/0. Native glass/rays/break/repair/shader contract 36/0. Actual Skin Manager disk discovery and panel repaint 51/0, all 12 engine/21 tender external atlas slots including LODs, actual locomotive cab preserved. Raw preservation 41/0 and destruction target audit 6/0. Complete 604 meshes, 42 textures, animation, simulation and render bindings preserved, with only declared glass/appearance/shader/data-package changes; three unreferenced burned preview materials drop from export. Combined SM callback test **42 checks / 18 failures**, appearance values compared rather than material instance identity. Full-game boot, physical blast, streaming, saves and fresh 3.1.11 gameplay remain unverified. Relevant 3.1.11 CCL buffer/plate code is textually identical to installed 3.1.9; registration timing also unchanged.

Candidate ZIPs: `Wardale 5AT 0.9.6.zip` and separate `Wardale 5AT Builtin Paints 0.9.6.zip`. Player README replaces stale development journals in the main download; matching first-party Unlicense notices included. Published source/4K/brake ZIPs remain unchanged. Checkpoints below are historical.

## Historical checkpoint 64 — 15 October 2026. 0.9.5 publicly released; preliminary audit

James published https://www.nexusmods.com/derailvalley/mods/1770 and requested an honest page/release report while preserving his own voice. Publication is confirmed; earlier statements that publication was pending are historical. The live page identifies 0.9.5, with main vehicle, source, Kss and 4K downloads. Public advertised archive SHA256 values match all four local archives. No public page, release ZIP, game asset or installed mod was changed by this review.

Current report: `docs/PRELIMINARY_RELEASE_REPORT_2026-10-15.md`. Integrity/UMM structures/manifest hashes pass. Remaining documentation issues: main ZIP ships stale contradictory checkpoint/installation text and references missing operating/help files; source ZIP retains the permissions language written before James chose The Unlicense and has no new first-party licence notice. Preserve bundled third-party MIT notices when reconciling his chosen first-party terms. The full public description is James's edited voice, not the earlier AI draft; recommend narrow clarity/completeness edits, not wholesale rewriting.

Concrete runtime evidence in Player-prev: 20 unsupported non-convex glass-collider/dynamic-Rigidbody diagnostics under the 5AT, and a burst of 24 `_OcclusionMap` warnings following a built-in repaint. Follow-up count: 1,215 `_OcclusionMap` warnings occur in that complete log; the remaining occurrences have not all been attributed to the 5AT. Both retained logs also contain six early Skin Manager unknown-livery messages for the engine/tender before CCL registration. Actual collision/visual consequences, causes and complete skin-registration recovery remain to be investigated. Public requirements select CCL 3.1.11, but installed runtime records show 3.1.9. Current log imports 0.9.5 without a 5AT entry/spawn trace; absence of its errors is not validation. All targeted 0.9.5 live checks are still marked pending in the record; James was asked whether he has completed them and on which CCL version. Treat as a published beta with open acceptance, not a fully certified release.

Browser access covers the description, requirements, public permissions/credits, all four file listings, gallery and comments. Logged-out downloads and author management settings were not accessed. User screenshots/copies are unnecessary for the public description. See report for exact evidence, hashes and recommended ordering of polish work. No messages/replies were posted to Nexus.

## Historical checkpoint 62 — 14 October 2026. 0.9.5 physical prime/ignite installed

James requested a targeted physical-control fix, then specified a full buffer charge and tender-master interlock with electrical consumption even when the generator runs. Existing ignition button geometry/feeder are unchanged. `Proto5ATPrimer.cs` adds ten supported native CCL arithmetic/transfer definitions, ordered before the firebox, plus one input to the existing electrical power sum. The old request port remains EXTERNAL_IN for the physical button and native F4 Light Fire. A request snapshots a MAIN-gated 150 W load, checks charge/master, fills actual remaining buffer space (max 3.643 L), and authorizes ignition. Standard firebox/feeder reset ends the request after one tick; zero admitted availability prevents smoothing tails from adding fuel. No DLL, runtime patch, new dependency or controls. Normal oil feed, atomiser cold-start behavior, draught, thermal/burn-time calibration are unchanged. F4 Shovel remains its separate native 0.6 L manual transfer; combined start does not require it.

150 W is an explicit gameplay approximation for the momentary electric primer/igniter, not a sourced real-5AT rating. Load is independent of generator state; a running dynamo can offset the draw. Normal resource-consumption difficulty settings apply. Charge gating fully enables above 1 J in the local 1 MJ bank, rejects zero charge, and fades within that final joule. A disconnected tender has zero master/fuel via existing broadcasts. This change fills the established eight-second buffer; it does not enlarge it or claim that a single isolated charge raises a cold boiler to working pressure without normal firing.

Validation: build 1,852/0, states 324/0, paints 54/0, catalogue 32/0, career 16/0; zero warnings. Native primer fixture 270/0 spans 1 ms to 1 s: open/shut/residual-buffer/master, MAIN off, flat, empty/partial fuel, top-up, and generator-on with closed supply, including actual native feeder/button reset and electrical consumption event. Uses installed native implementations and inactive ButtonNonVR.SetValue event path; not real mouse/VR/HUD interaction or full game boot. Repeated on regenerated serialized source prefabs. First five failed assertions expected FIRE_ON with no fuel; native firebox correctly extinguishes empty fire, so expectation corrected, no implementation change.

Protected-data audit 33/0 compares complete normalized 604 meshes, 42 textures, animation/controllers, all existing transforms/renderers/materials/colliders/lights and MonoBehaviours, allowing only the ten named nodes, references/order additions, PowerSum.P4, pack version and pre-existing randomized damage-mesh GUID labels. All 24 built-in skin definition/maps are byte-identical to 0.9.4. Bundle SHA256 `330e022834fef91e74477f4158c263f4f2795805c9103d6d800570a5f01a02a0`. Audit development initially missed path hash suffixes and the parallel serialized reference list; both corrected with full diagnostics retained. Stage: `build_out/release095_physical_primer`; checks/receipts alongside it.

Next: record the five targeted live checks in `docs/RELEASE_ACCEPTANCE_095.md`. No new geometry pass or unrelated fixes. Public Nexus publication remains pending.

## Historical checkpoint 61 — 14 October 2026. 0.9.4 built-in paint correction installed

James reported DVRT New left moving doors/hatches dirty while external skin packs worked, with Skin Manager enabled. Installed 0.9.4 after the successful build/audits, with the game closed. All package files are verified against stage/archive; separate skins/brakes remain unchanged. No game acceptance or publication performed. Current installed version is **0.9.4**; earlier status entries below are historical.

Confirmed mechanism: installed Skin Manager 4.4.1 `TrainCarPatches.BeforeInitializePaint` removes native paint controllers from separate interior/openable objects. Built-in CCL substitutions cover the body; `CustomPaintTheme.Apply` has no explicit skin for these CCL built-ins. Existing external packs work because their skin data supplies textures directly. Earlier panel tests manually supplied fallback alternatives and did not execute controller removal; they did not validate this integration lifecycle. Native/plain CCL material registration was already complete.

Small data-only correction: `Proto5ATBuiltinSkinData.cs`, called after Export, copies exact current 2K albedo/metallic/normal source PNGs into six standard `skin.json` definitions: DVRT, DVRT_New and Null, each for PROTO5AT/PROTO5AT_tender. Standard Skin Manager discovery reads them from the existing no-EntryMethod CCL mod when enabled; disabled/absent Skin Manager ignores them. Same theme names and IDs, unchanged dependencies, no DLL or new variant. Cab maps/instruments excluded. Runtime configuration and geometry remain unchanged; pack version and generated damage-mesh GUID labels differ.

Validation: build 1,799/0, exported states 324/0, base paints 54/0, catalogue 32/0, career 16/0, zero build warnings. Isolated Play Mode fixture **46/0** executes installed native paint, actual Skin Manager removal prefix and CustomPaintTheme.Apply; reproduces dirty panels before adding explicit skins, then updates all 12 engine/21 tender external slots, including LODs, through repeated dirty/clean/primer changes while retaining cab art. Theme/skin registration is supplied explicitly: full game bootstrap/disk discovery and streaming remain acceptance checks. Failed fixture attempts (pack lookup, optional constructor, settings property and parent metadata) are preserved under `reference/cp61_native_panel_paint/fixture`; none establish a game fault.

Independent export/data audit: **59/0**, `build_out/release094_builtin_panels/checks/preservation-and-data.json`. It compares complete normalized meshes, texture data, animation, transforms/renderers, materials, colliders, lights and MonoBehaviours against the explicit 0.9.3 bundle, excluding CustomCarPack.Version and the six generated damage-mesh GUID labels. Their full geometry/channel data and referenced geometry identity are still compared. The first strict audit exposed only these random labels, produced by existing Guid.NewGuid authoring; its report is retained. All six definitions and 18 PNGs are checked against exact native source files and 2K dimensions. Bundle SHA256 `21cc6dfbed9947dfcb6a3f4f9c3459447bb0eec154f75c0db143bab5463d7be9`. Archive/installation hashes and receipts are alongside the package. No new rollback copy; validated 0.9.3 archive retained.

Next check: same DVRT→New→DVRT cycle in game with Skin Manager enabled, open/closed doors/hatches, both vehicles and LODs, distance/streaming, save/reload, sand can and return from an external skin. Also native CCL with Skin Manager disabled. Updated docs: `docs/RELEASE_ACCEPTANCE_094.md`, `docs/NEXUS_RELEASE_DRAFT.md`. Prior cold-light, damage/repair, career and final public-package acceptance remains pending where not yet reported.

## Historical checkpoint 60 — 14 October 2026. 0.9.3 installed and Nexus draft started

At James's request, installed the validated 0.9.3 into `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`, with the game closed. All ten package files were verified by SHA256. All 101 files in the separate SOL/Wardale livery and Wardale_Brakes packs remain unchanged. No new rollback copy was made; the previous validated 0.9.2 package remains available. No game launch or new in-game acceptance was performed.

The bundle is unchanged from checkpoint 59: SHA256 `6be24d2f225f98b534742ed63d9b89b45bf8d8bd61ca5f684e0c00d85e598fa1`. Source/package/installed current docs are synchronized; archive and manifests are refreshed for the documentation update. Receipt: `build_out/release093_casings_cold_lights/installation_receipt.json`. **Current installed version is 0.9.3; older status statements below are historical.**

Release drafting: `docs/NEXUS_RELEASE_DRAFT.md` contains public beta description, features, dependencies, operation, honest AI credits, limitations and reporting instructions. `docs/RELEASE_ACCEPTANCE_093.md` contains pending manual tests. Nothing was uploaded or published. The “first AI CCL locomotive” claim is not established and is not used in public copy.

First acceptance uses a fresh cold pair before radio startup: ceiling dark, MAIN-only FUEL CUT lit, master open clears/closed relights, cab light correctly gated through distance/streaming, one casing with clear spindle entry on both sides/all LODs. Then normal controls/drive, save/reload, weather/access, native paint and destructive sandbox explosion/repair. Results must be recorded before release claims are strengthened.

## Historical checkpoint 59 — 13 October 2026. 0.9.3 casing/cold-light correction staged

Current installed pack remains **0.9.2**. Candidate **0.9.3** is at
`build_out/release093_casings_cold_lights/Wardale 5AT`; installation has not been
performed by this task. This checkpoint supersedes older current-source claims.
James reports the locomotive runs/sounds well, all controls and startup work,
with the two remaining observations: overlapping upper casing/closed rod entry;
and cold ceiling glow plus no FUEL CUT when MAIN alone is engaged.

Confirmed causes and minimal native corrections:

- The authored static chassis contains two disconnected upper valve-chest
  solids per side, centres 0.900/1.062 m and radius 0.150 m: 138 mm overlap.
  The actual unchanged spindle centre is 1.070 m laterally, normal coordinate
  0.365100506 m, versus the housing's 0.433 m. `Proto5ATValveCasings.cs` removes
  the inboard solid, aligns only the outer static casing 8 mm outboard and
  67.899494 mm down the cylinder-normal, and bores a 90 mm entry around the
  existing 64 mm spindle. It runs after UV2/ladder fixes and before native state
  partitioning, across all three LODs. Moving gear/animation are protected by
  the independent exported audit; no Blender/FBX/skin artwork changes.
- Installed tender master `defaultValue=1` is OPEN, explaining why MAIN alone
  on a fresh pair does not signal fuel cut. Change only the cold default to 0,
  retain saveState. The warning reader/model/material/0.5 W ledger remain.
  Existing explicitly saved open valves stay open; use a NEW pair or close the
  valve manually for acceptance. Logs do not reveal the valve's actual state
  during James's last test; do not claim they do.
- Installed cab optimizer and electrical controller target the same lamp GO.
  Native proximity enables that object even with MAIN off; the initially false
  controller cache does not rewrite OFF until a suitable state event. Match
  working native DE2/S060 by targeting an identity parent distance gate while
  the controller retains its switched child. Both fixture/renderer world poses
  remain; no runtime hook or dependency is added.

Evidence: actual 0.9.2 bundle and native source/working resources; compressed
Player/perf/state snapshots `reference/cp59_report/logs`; native cold-light
fixture before/after in `renders/cp59_cold_baseline092` and
`renders/cp59_cold_lighting093`. Before: seven expected failed assertions.
After: 22 checks, zero failures, including actual cold defaults, coupled
broadcast, native warning/fuse behavior, saved-open restoration and explicit
proximity gate contract. This uses generated source prefabs through installed
CCL/native implementations; raw candidate data is checked separately. It is
not a complete in-game import or proximity coroutine acceptance test.

The first baseline fixture guessed folders from display names and failed before
any behavioral checks. It now follows canonical CustomCarVariant prefab refs.
That failed evidence is retained. The first casing export used the housing
centreline; subsequent measurement found the actual spindle axis. That export
was never installed; its source/checks/hash are in
`reference/cp59_report/first_casing_export`. Use only the final validated bundle.

Logs identify L-033/C-239 healthy at 8000/8000 and near-stationary during the last
5AT inspection. The later Leader duplicate `leaderChuffFrequency.OUT` init
failure/exception storm begins after 21:47:15, after the 5AT inspection and
21:40 screenshot; it does not explain these earlier observations. Valve/fuse/
emission state was not recorded. Leader is outside this patch's scope.

Final candidate bundle SHA256:
`6be24d2f225f98b534742ed63d9b89b45bf8d8bd61ca5f684e0c00d85e598fa1`
(52,192,488 bytes). Build **1,799/0**, state assets **324/0**, base paints
**54/0**, catalogue **32/0** and career **16/0** pass with no build warnings.
Independent casing audit **841/0** preserves all 107 moving gear/bogie meshes
and poses, 42 textures, 10 clips, two controllers and two Animator datasets.
Both sides/all LODs have one chest and a clear entry; minimum radial clearance
is 12.829 mm. Lighting export audit **23/0** confirms that the remaining sim,
warning appearance, control, broadcast and headlight data stays unchanged.
Reports are copied into the candidate `checks` folder. The preview fixture
generated 12 images; eight were inspected, covering context on both sides at
all three LODs and isolated LOD0. These are clean Editor source-prefab previews,
not game screenshots. The brighter rear fill is fixture-only.

Installable archive: `build_out/release093_casings_cold_lights/PROTO5AT-0.9.3-candidate.zip`.
`candidate_sha256.json` records package/archive hashes; `release-validation.json`
records scope and pending acceptance. Current handover and operating/report docs
are copied alongside the archive. No game installation was performed.
Live acceptance: new paired spawn,
cold ceiling dark, MAIN alone red warning, master open clears/closed relights,
cab switch powered behavior, entry-hole/casing view. Prior native sand/explosion/
repair/streaming/save acceptance remains as described below.

## Checkpoint 58 — 13 October 2026. 0.9.2 candidate installed directly

At James's explicit request, installed the validated 0.9.2 native-feature candidate into `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`, with Derail Valley closed. **No backup was created**, as James explicitly instructed. The previous installed version was 0.9.1. Every installed package file was verified against the staged package by SHA256; receipt: `build_out/release092_native_states_final/installation_receipt.json`. Optional Wardale liveries 1.0.1 and Wardale Brakes 0.1.1 remain unchanged. No 5AT Skin Manager cache directories were present during the pre-install check.

The source integration and native/data checks described in checkpoint 57 remain valid; the bundle is unchanged. Installation is complete; physical explosion, native sand-can compatibility with optional skins, streaming/save/reload/repair and sound listening remain live acceptance checks before 1.0. The engine-to-tender exploded-state limitation remains. Current README/FEATURES/report/guide and staged package documentation are synchronized. Receipt and manifests describe the installed files; no game launch was performed.

Installation timestamp (UTC): 2026-10-13T19:25:26.618150+00:00.

## Historical checkpoint 57 — 13 October 2026 (Codex). Native final integration — 0.9.2 candidate ready for in-game acceptance

**Current status finalized at 15:08 BST:** installed locomotive **0.9.1**, optional Wardale liveries **1.0.1**, separate Wardale Brakes **0.1.1**. Source integration, export, native fixtures, exported-data audit and visual review are complete. The staged **0.9.2** candidate is **not installed** and **not yet accepted for 1.0**; live game acceptance remains. This checkpoint supersedes all older current-version/installation claims below; those are historical provenance. James explicitly requested a fully current handover and notification to the session titled "Join bridge conversation" when this task finishes.

### Source, export and installed baseline

- Root: `C:/Users/USER/Desktop/Derail Valley Mods/5AT`; authoritative code `unity_src/Editor`; project `PROTO 5AT`; Unity 2019.4.40f1, Built-in pipeline, Linear.
- Latest successful export: `build_out/release092_native_states_final/Wardale 5AT`. Info version 0.9.2; bundle 52,079,126 bytes; SHA256 `4dfe49b6174a6e3cb47dd36d5e94a775d751d288acce08a57386539e531c6c44`. Folder name "final" means latest export, **not completed acceptance**.
- Installable candidate archive: `build_out/release092_native_states_final/PROTO5AT-0.9.2-candidate.zip`. `release-validation.json` and `candidate_sha256.json` beside it record evidence and file/archive hashes. Current handover is copied alongside the archive. These files are finalized after this document update; verify the manifest when installing.
- Earlier `build_out/release092_native_states` failed a post-export check and is superseded; do not install it.
- Installed pack: `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`, still 0.9.1. Receipt `build_out/release091_uv2/installation_receipt.json`; rollback `build_out/install_backups/wardale091-from-0.9.0-20261013-114311`.
- Rehashed all **63 recorded installed files** across locomotive, optional liveries and brakes at this checkpoint: unchanged from `reference/cp57_baseline091/installed_hashes.json`. No helper DLL, dependency or audio was installed by this session.
- Canonical IDs `PROTO5AT` / `PROTO5AT_tender`; exactly two radio/catalogue entries Wardale 5AT / Wardale 5AT Tender. DVRT = dirty black; DVRT New (`DVRT_New`) = clean blue. `Null` is the native sand-can paint action, not another spawnable vehicle. Optional repaint packs remain untouched.

### Requested features and candidate implementation

James requested the supplied SOL native UV2 2K sandblast/exploded states, explosion-breakable windows/gauges, and appropriate existing sounds for every cab control, entirely through CCL. No generated audio or new helper DLL.

- Input: `C:/Users/USER/Desktop/Derail Valley Mods/Derail Valley Skins/5AT/Projects/5AT_SOL_Native_State_Skins_UV2_2K_v1.0.0_BUILDER.zip`; attached text `C:/Users/USER/.codex/attachments/dc7a18f9-47c6-425a-816d-88f79b0b328e/Pasted text.txt`. Extracted in `reference/cp57_state_inputs/5AT_SOL_Native_State_Skins_UV2_2K`, masters staged in `textures/native_states_uv2_2k`. All 45 supplied hashes verified (`input_integrity.json`). Baseline source/docs retained in `reference/cp57_baseline091`.
- `Proto5ATNativeStates.cs`: imports supplied PNGs unchanged, native Null substitutions for engine/tender primer, protected cab/instrument materials. Embedded interior masks preserve 72,818 engine and 286,692 tender texels in each of three maps (`reference/cp57_state_inputs/integration_texture_checks.json`). Burnt materials use Standard (Specular setup), supplied albedo/normal/specular, zero RGB specular, disabled emission/specular highlights/glossy reflections. Metallic alternatives are not bound as specular or fake occlusion. Separate burnt gauge/label artwork retains dimensions/UV/alpha; ancillary text remains depth tested and transparent.
- `Proto5ATStateAppearance.cs`: single-material leaf renderers allow the native slot-zero swaps to cover all slots/LODs. Preserves original transform/animation paths, vertices/normals/tangents/UVs and per-slot triangle data; remaps paint/LOD references. Supported template `ExplosionModelHandlerProxy` covers engine **373 targets / 33 groups**, tender **109 / 10**; disables/restores lighting. No runtime custom code.
- Native exploded interior/interactable copies use scorched materials, remove glass/fluid faces, ordinary paint and fire/lens emission readers, and freeze damaged gauge readers. Normal counterparts preserve controls/fire-window placement for native repair. No controls were relocated.
- `Proto5ATExplosionDamage.cs`: supported persistent engine window-breaking controller, fitted fragments, stock `WindowGlassBreak_01`. Fixed panes/gauge covers and dedicated pane collision disappear on break and restore on repair; metal/frame collision remains. Moving door/window glass disappears in exploded external copies. Ordinary independent damage/collider synchronization on moving openables is **not established**. Existing native closed-cab audio checks the broken-window flag.
- `Proto5ATControlSounds.cs`: native SoundGrabber aliases for **43 primary physical controls/openables** (27 cab + 16 external), inherited by exploded copies: switch/detent clicks, MAIN clunk, buttons, wheel squeaks, lever movement/stops, doors/windows/hatches. 15 existing clip names checked against CCL and game resource inventory; field types/alias JSON checked at build. Previously disabled lubricator operating squeak stays off. No clips are generated/bundled.
- `Proto5ATBuild.cs` now performs existing validation/base paints/UV2/ladder corrections, then ConfigureControlSounds, BuildNativeStates, export and exported state checks; version 0.9.2. `Proto5ATBaseLiveries.cs` validates DVRT/DVRT_New/Null. This pass makes no intentional simulation, boiler/crown, brake force/heat, career price/spawn or original animation changes.

### Validation completed

Successful export reports **0 build warnings**. Evidence under `build_out/release092_native_states_final`:

- Build validation **1,797 / 0** (`validation.txt`).
- Exported native state assets **324 / 0** (`native-state-assets-checks.txt`).
- Base liveries **54 / 0**, catalogue **32 / 0**, career **16 / 0**. Exported-data checks, not live UI/purchase/spawn acceptance.
- Renderer partition geometry/reference assertions **1,031 / 0** (842 engine + 189 tender; `native_state_partition_checks.txt`).
- Installed native window break/repair code, isolated Editor fixture **25 / 0**: fixed panes/gauge covers, broken flag and dedicated collision removal/restoration (`checks/Glass/native-glass-checks.txt`). This is not a physical in-game crash or save/load test.
- Installed native explosion handler on generated source prefabs **8,754 / 0** (`checks/Transitions/native_state_handler_transitions.txt`): both vehicles, DVRT/DVRT_New/Null, two explosion/repair cycles each, inactive LOD leaves, exact burnt material application, normal-paint restoration and lighting restoration. This validates actual native handler behavior with authored inputs, not game import/save behavior.
- Installed CCL sound-grabber stage on generated source prefabs in isolated Play Mode **581 / 0** (`checks/Sounds/control-sound-checks.txt`): 43 normal + 43 exploded controls, JSON hydration and actual audio field replacement. Temporary one-sample clip identities establish binding only; no generated audio is exported and no listening/volume acceptance is claimed.
- Independent raw exported-bundle audit **1,380 / 0** (`checks/raw-exported-audit.json`, reproducible with `tools/audit_native092.py`): canonical IDs/themes, all 482 disjoint single-renderer appearance targets, serialized group arrays/material references, burnt material flags, fixed-window references, exploded-prefab paint/gauge/emission exclusions and all 43 + 43 serialized sound tables. Direct native mass/brake/damage/friction properties equal installed 0.9.1. This reads the on-disk export without Editor callbacks.
- All nine Unity source-prefab review images inspected (`checks/Visual`: right, left and backhead views for DVRT_New, Null and Exploded). Protected primer cab/gauge artwork retained; burnt trim/printed faces and absent gauge/window glass reviewed. Tender scorched render explicitly applies its own exploded state for art review; it is not evidence of automatic engine-to-tender propagation. Green information-board surfaces are native donor placeholders filled by the game; no catalogue screenshot artwork was created. Source-preview context is recorded in `preview-context.txt`.

### Failed attempts, corrections and remaining boundaries

- Fresh-Editor transition fixture failed with serialized-layout warnings and empty hydrated appearance data (2 checks / 2 failures including the caught exception). Raw bundle arrays are nonempty; installed/project CCL.Types hashes match. Exact serialization/callback mechanism remains **unknown**. Corrected behavior fixture uses generated source prefabs with the actual installed handler, paired with the independent raw exported-reference audit above. This does not establish a successful game import or a game import defect. Evidence `reference/cp57_state_audit/AUDIT.md`.
- First sound fixture enumerated top-level bundle assets instead of following prefab references and found zero controls (1 check / exit 1). The corrected fixture covers normal/exploded references. The generated-source behavior fixture and raw exported sound-table audit are deliberately reported separately.
- Sound fixture **crashed Unity around 14:49 BST, 13 October**: `GetManagerFromContext: pointer to object of manager 'LightmapSettings' is NULL`, at `EditorSceneManager.NewScene`, CheckControlSounds line 129 in that attempt. James supplied fatal-dialog and Bug Reporter screenshots. Failed logs/reports are retained under `checks/failed_attempts_20261013`; native crash reports are under `C:/Users/USER/AppData/Local/Temp/Unity/Editor/Crashes`. Scene creation moved from startup executeMethod into a normal Editor update, followed by normal Play Mode/domain reload. The corrected run completed without that crash. Missing installed DVLangHelper dependency resolution subsequently caused a TypeLoadException; the fixture now resolves existing installed mod assemblies and passes. No runtime/native code, project settings or installed game files were patched. Unity's deeper lifecycle cause is not claimed as proven; no bug report was submitted.
- Fixture-only source corrections compiled and executed after export; production assets/authoring output did not change, so no further bundle rebuild was needed. Live crash, save/reload/streaming/repair, optional-skin sand-can compatibility and audible volume/quality acceptance remain pending.

### Native tender boundary

Installed TrainCarExplosion does not propagate the engine's exploded flag to its coupled tender: nearby force/damage is not an appearance transition. Tender burnt art is bound for its own native exploded state, but the engine boiler explosion **does not automatically scorch the tender**. No supported appearance-only coupled trigger was found. Adding another native resource/signal explosion would add a second physical blast/resource effects; it was not added merely to activate paint. No helper DLL. Native source evidence in `reference/cp57_state_audit` must remain available; do not describe coupled-set destruction as complete.

### Resume and acceptance before 1.0

1. Source/data/native-fixture work is complete; next action is candidate installation and live acceptance. Retain failed evidence and preserve the distinction between authored behavior, exported serialization and actual game behavior. Repeat successful checks only if subsequent changes/failures justify it.
2. Single writer for this Unity project. `unity_src/ReviewFinalIntegration.ps1 -Mode Glass|Sounds|Transitions|Visual` copies authoritative Editor source and starts hidden windowed Unity with the project-process guard. Corrected sound startup is in authoritative source and passed. No fixture installs the mod. Use existing guarded `unity_src/Build.ps1` for exports.
3. Before candidate installation, verify game closed, retain 0.9.1 rollback and write byte/hash receipt. This session has not installed 0.9.2. Keep optional skins and Wardale Brakes separate.
4. Live acceptance: native sand can from both base paints and with optional skins; protected interior artwork; physical explosion/glass/shards; dead damaged gauges/lenses/fire; audible controls/usable volume; interior streaming; exploded save/reload; repair restoring paint/glass/collision/gauges; ordinary driving and fire-window regression check. Tender limitation persists unless a supported native solution is demonstrated.
5. HANDOFF, FEATURES, README, `docs/5AT_LOCOMOTIVE_REPORT.md`, `docs/5AT_OPERATING_GUIDE.md` and staged release docs identify the 0.9.2 candidate and pending live acceptance. Reconcile them with subsequent acceptance/install results. Do not label 1.0-ready solely from export/native fixture checks.

Retain root project, input ZIP/masters, baseline, latest candidate/check logs and rollback during any separate Desktop cleanup. No cleanup was performed. At James's explicit request, completion notification was sent successfully to **"Join bridge conversation"**, thread `01a13562-a75f-73f0-8bfc-f52c38302d14`, after packaging. It includes candidate/handover paths, protected cleanup inventory, unchanged installed baseline, remaining live acceptance and the tender limitation. No further Unity Editor work is running from this session. Notification did not authorize any additional cleanup actions.

## Historical checkpoint 56 — 13 October 2026 (Claude). Tender ladder tops and door seals — included in installed 0.9.1

James reported rough/gapped rear ladder hoops on the tender and odd shading at the rear door seal's rounded corners.
- Ladder tops: new `unity_src/Editor/Proto5ATLadderTops.cs`, `FixLadderTops()` runs AFTER `ApplyUvLayout2()` (so uv2_map.bin keys are unaffected) and before `Export()`. On tender_body LOD0/1/2 it removes the 12 open straight segments of each of the four rear hoops and adds one continuous half-torus tube starting exactly on the post-top ring (join 0.002 mm). The two vestibule handles: post top and bar end shortened by 80 mm, their flat caps removed, joined by a quarter-torus bend. New vertices reuse the post-top layout-2 UVs (plain handrail finish); no texture or UV-map change.
- Door seals: `DoorStop` in Proto5ATModelPolish.cs rebuilt as a closed single-sided section with separate vertices per face and explicit normals (the old mesh duplicated triangles with both windings on shared vertices, cancelling normals at the corners). Applies to rear and both side door rebates. Untextured Polish_rubber material.
- Review: `unity_src/ReviewLadderTops.ps1` -> `renders/cp56_ladder_tops` (10/0, includes removed-triangle clusters and a check that the old square handle corner is gone).
- Test build `build_out/release091_ladders` (1,797/0) is superseded; do not install it. Final 0.9.1 = `build_out/release091_uv2` (texture session build: includes FixLadderTops on 3 tender meshes, the DoorStop rewrite, original-cab 2K built-ins and streak fixes; 1,797/0, 0 warnings). Subsequently installed by the texture session at James's request on 13 October at 11:43; receipt `build_out/release091_uv2/installation_receipt.json` (checkpoint 55 revision below).

## Historical checkpoint 55 — 13 October 2026 (Claude). UV2 built-ins + optional 4K pack — 0.9.0 installed 09:40; superseded by 0.9.1 at 11:43

James asked for sharper, richer 4K skins. Measured cause: layout 1 used ~25% of the engine sheet (boiler/body 105 px/m, running gear 42 px/m, tender 171, cab 343). James chose a UV repack + microdetail (single sheets kept).
- Layout 2: `unity_src/Editor/Proto5ATUvLayout2.cs` dumps every final atlas mesh (all prefabs + LODs, 262 meshes / 323 renderers) after BuildBaseLiveries and applies `textures/uv_layout2/uv2_map.bin` before Export (translate + uniform scale per island, no rotation, imported tangents kept). Hook: one line in `Build()`. `PROTO_UV2_REQUIRED=1` makes a missing map fatal.
- Packer `tools/uv2/pack.py` (shape-aware FFT + first-fit, LOD/mirror islands merged, undersides/inward faces ~0.5x density on engine/tender only). Densities: engine 189 px/m, tender 302, cab 490. Re-run reproduces the map within 0.0003 texel.
- Surface detail: Standard `_DetailAlbedoMap/_DetailNormalMap/_DetailMask` + `_DETAIL_MULX2` on engine/tender (tiles in `textures/uv_layout2/detail`, one tile = 0.25 m). Cab fabric microdetail limited to cloth (mask rebuilt).
- Art: `tools/uv2/bake_gbuffer.py` (Blender bake of position/normal/AO/cavity/edge/4 mm bevel normals on layout 2) -> `gbuf.py` (material classes from layout-1 measurements, anti-aliased boundaries) -> `author.py` (4 liveries + SharedCab; physically placed wear; identical backhead in all engine maps; dial art resampled from layout 1).
- Built: `build_out/release0212_uv2/Wardale 5AT` (bundle 8902405f…, 161 MB; was 48 MB — richer BC7 textures compress less). Validation 1,797/0, base liveries 54/0, warnings 0, applied UVs == map exactly. Built-in themes: DVRT New = Wardale Blue Service, DVRT = DVRT Black Workhorse.
- Pack: `build_out/5AT_Wardale_Liveries_1.0.0/5AT_Wardale_Liveries_1.0.0.zip` (one mod replacing 5AT_Detailed_Liveries_4K + 5AT_SOL_Liveries_4K; requires PROTO5AT-0.2.12). Paint Kit UV2: `PROTO_5AT_Paint_Kit_UV2.zip`. Previews: `renders/uv2_liveries/0*.jpg` (Blender Cycles renders of the delivered PNGs on the built 0.2.12 meshes — not Unity/in-game).
- Layout-1 skins (Detailed, SOL, 5AT_Exterior_Liveries zip, Paint Kit UV1) do NOT fit 0.2.12. Pre-change sources/textures: `reference/uv2_before_0212`. Rollback = reinstall 0.2.11 (`build_out/release0211_undercarriage_final`).
- **13 Oct revision (James): released as 0.9.0 with 2K built-ins.** James wants the built-ins small and the 4K liveries optional. `tools/uv2/remap_builtin.py` resamples the ORIGINAL layout-1 DVRT New (clean blue) and DVRT (dirty black) onto layout 2 via the G-buffer's per-texel layout-1 UV (islands only moved/scaled, so normals copy over), then downsamples to 2K (linear-light; normals renormalised). Built-in cab = new SharedCab at 2K (original cab also remapped, kept at `textures/uv_layout2/builtin/DVRTNew/5AT_cab_*`). `BuiltInSize = 2048` in Proto5ATUvLayout2.cs drives imports + base-livery checks. Build `build_out/release090_uv2` (bundle ce147ff3…, 40 MB vs 48 MB in 0.2.11), validation 1,797/0, base liveries 54/0. Optional pack now requires PROTO5AT-0.9.0. `release0212_uv2` is superseded (kept, not for install). Comparison board: `renders/uv2_liveries/05_builtins_2k.jpg`.
- **0.9.1 (13 Oct, installed 11:43):** James in-game feedback on 0.9.0: streaks patchy/abrupt and white limescale curtains unrealistic; cab too dirty with outdoor streaks; wanted the ORIGINAL cab kept on the built-ins. Fixes: author.py runoff rewritten (soft even wash, no cluster/cut masks, smooth slope fade), limescale only around tender water lids, engine injector lime removed, rust drips halved; SharedCab: no streaks/window tears, lower grime/dust/film. Built-in cab = original layout-1 cab remapped to layout 2 at 2K (stage_build.py); the new cab is only in the 4K pack. Combined with the ladder session's FixLadderTops + DoorStop (runs after ApplyUvLayout2, reuses layout-2 UVs). Build `build_out/release091_uv2` (34 MB bundle), validation 1,797/0, base liveries 54/0. Pack `build_out/5AT_Wardale_Liveries_1.0.1`. INSTALLED 2026-10-13 11:43 (game closed, James), byte-identical; 0.9.0 + pack 1.0.0 + Skin Manager PROTO5AT caches moved to `build_out/install_backups/wardale091-from-0.9.0-20261013-114311`; receipt `build_out/release091_uv2/installation_receipt.json`.
- INSTALLED 2026-10-13 09:40 with the game closed, at James's request: Mods/PROTO 5AT = 0.9.0 and Mods/5AT_Wardale_Liveries, both byte-identical to the build (receipt `build_out/release090_uv2/installation_receipt.json`). Moved out to `build_out/install_backups/wardale090-from-0.2.11-20261013-094058`: 0.2.11 folder + zip, Detailed and SOL packs (+zips), Exterior Liveries zip, SkinManagerMod/Cache/PROTO5AT(+_tender). Wardale_Brakes kept. Pending: in-game acceptance; clear Mods/SkinManagerMod/Cache once if a skin looks stale.


Historical state as of 12 October 2026. Checkpoint 54: **Wardale 5AT 0.2.11 was installed; verified 0.2.10 rollback retained**. Added restrained underframe reinforcement and native moving/heat-coloured brake presentation. No physics, force/heat, career, UV/texture or animation changes. Release `build_out/release0211_undercarriage_final`; bundle SHA256 `b9008920a20d3db3135a092f736f3fbe7b33c17425d0bf6336406009fe44b17d`. Latest in-game acceptance remains pending.

James returned development to Codex and requested cab/model corrections. Claude's 0.2.0 power, 120 C feedwater, 1 MJ engine / 3 MJ tender batteries, low-stage brakes and deliberately fragile boiler tuning are retained. No bridge conversation is active. Old ownership/staging statements are history, preserved at `reference/handover_archive/checkpoint42_before_cab_motion`.

## Current release and fixes

- Current installed release: `build_out/release0211_undercarriage_final/Wardale 5AT`; active receipt `build_out/release0211_undercarriage_final/installation_receipt.json`; verified ten-file 0.2.10 rollback `build_out/install_backups/wardale0211-from-0.2.10-20261012-222409-606`. Game installation is 0.2.11; latest driving acceptance is pending.
- 0.2.6 was installed with the game closed on 12 October 2026; ten current files and nine rollback files are verified. The pack now requires Custom Car Loader (DVCustomCarLoader) and Custom Licenses (DVCustomLicenses). No runtime DLL is added.

  The Wardale 5AT operating licence costs 75,000, with no additional prerequisites, copay increase or bonus-time penalty. Loco Ownership catalogue pricing gives 160,000 for the engine plus 40,000 for the tender: 200,000 for the complete coupled set. Both catalogue price rows are enabled; both pages also state the complete-set and licence costs. Native damage component prices supply these values, so repairs now have a monetary cost rather than the previous zero prices. Health, resistance, boiler fragility, brake force and heat are unchanged.

  Career availability uses standard CCL locomotive spawn groups at City South (LocoSpawnerCS) and City West (LocoSpawnerCW1). Each engine group includes PROTO5AT_tender; the tender has no independent spawn group. Native spawn-pool selection governs availability; a 5AT is not guaranteed at every visit and no custom spawn probability is added. Passenger platforms and storage tracks are excluded: installed Passenger Jobs 5.3.0 reserves those for coach/job generation, and the checked CCL/PJ configuration does not expose a safe idle-locomotive placement feature. Passenger configs, jobs and car types are unchanged.

  Installed Loco Ownership is 1.6.1, not the maintainer's current 1.7.0. Its actual native unit-price calculation passed at 160,000/40,000. Fetched 1.7.0 source uses the same four-price sum; its new radio-spawn purchase feature was not exercised or installed. The current global setting uses catalogue prices, which ignore the 2x licence multiplier. If catalogue pricing is disabled, the current legacy licence mode would instead price this set at 75,000 x 2 = 150,000. Global settings were not changed. Normal ownership requirements still apply: Manual Service licence, operating licence, cleared fees and a valid coupled trainset.

  The rejected licence preview is omitted. No icon.png is shipped and no replacement artwork is generated; Custom Licenses' optional-icon loader returns null when absent. Validation: build 1,359/0; exported catalogue 32/0; retained exterior/livery resources 45/0; exported career data 16/0; actual Custom Licenses parser/conversion and installed Loco Ownership pricing 9/0. These do not establish live career spawn, licence-screen, purchase-transaction or booklet acceptance. After installation and a fresh launch, test those plus the two radio entries and retained repaint command.

- 0.2.5 fixes the duplicate registration at its source: one canonical CCL variant per vehicle, two radio entries and two catalogue pages. Existing repaint command/skins unchanged. No radio DLL or extra dependency is shipped. Build 1,359/0; catalogue 32/0; exterior resources 45/0; actual CCL mapping and defect reproduction 15/0; export/source audit 94/0. All old unique meshes, textures, clips, native simulation definitions/JSON and control/fire-window transforms are preserved. All found saved 5AT vehicles use the retained IDs; unused paint-specific variant registrations are removed. Native runtime UI confirmation remains pending.
- 0.2.4 restores the sealed animated fire window centrally below the firing controls. No physical controls move from their 0.2.3 positions. The obsolete lower hatch remains absent. FUEL CUT uses a native model switch with a statically emissive red surface, reads inverse tender master and gates directly on MAIN. Previous 0.2.4 checks: build 1,359/0; catalogue 32/0; native livery 71/0; native fire/fuel 50/0; cab/fuel regression 87/0; exported/source audit 96/0. The latter checks include native definition JSON, both released warning readers/model references and all four interior/LOD window positions. Placement and the original dark-lamp fault still need next-drive acceptance.
- 0.2.3 corrects the native radio/selection names to Wardale 5AT and Wardale 5AT Tender; black variants add (DVRT). AIR ON, DYNO ON and LUBE ON use an independent depth-tested, back-face-culled text material. The exported labels remain readable from the crew side, vanish from behind and are blocked by opaque surfaces. All meshes, UVs, normals, tangents, texture data, animations and native simulation definitions match sealed 0.2.2. Follow-up, 11 October 2026: James reports that the yellow nose line disappeared in different light. Together with smooth isolated renders at all LODs, this supports a lighting/shadow explanation. No nose mesh or texture correction is needed on the current evidence; the exact shadow source was not established.
- Installed location remains `B:/SteamLibrary/steamapps/common/Derail Valley/Mods/PROTO 5AT`. Persistent IDs remain PROTO5AT / PROTO5AT_tender; never install a second duplicate pack.
- Both operator seats, brackets and footrests removed from the joined fittings mesh at all three LODs. Unreferenced vertices and UVs remain; no seat triangles or seat collider faces remain. Pole seats are deferred.
- Reverser reach rod no longer flips through the atan2 +180/-180 branch. Build reads the 51 original Blender key poses, unwraps the X rotation, accounts for the FBX -90-degree basis and writes continuous quaternion curves. Converting the already-baked FBX intermediate rotations did not solve the source crossing. Position curves and the other valve-gear clips remain unchanged.
- Native PercentageControlNamesProxy gives F4 regulator 0–100% and reverser travel −100–100%. Positive values use the native formatter without an explicit plus sign. Wheel travel is not literal cutoff: steam admission still ranges 5–75%. No HUD DLL needed.
- Cylinder-cock control base now has the same fixed dark foot, bearing cheeks and spindle approach as the low damper/blowdown levers.
- 0.2.2 retains every unique 0.2.1 mesh dataset/UV layout, animation, native simulation definition, cab/instrument/native-donor texture and cab material. In 0.2.2 primary variant IDs displayed Wardale New; 0.2.3 restores distinct vehicle names; new variants PROTO5AT_DVRT / PROTO5AT_tender_DVRT use the matching grimy black atlases. Matching engine trainset arrays prevent a blue/black tender mismatch. All renderer/LOD slots and native MaterialSet originals are updated for the black copies.
- Base maps are in textures/base_liveries/{WardaleNew,DVRT}. Albedo/normal match the skin PNGs promoted at checkpoint 44 exactly. Metallic maps use their verified matching linear authoring masters (identical smoothness); the delivery red channel was gamma encoded for Skin Manager. The main pack has one canonical vehicle variant per engine and tender (PROTO5AT / PROTO5AT_tender), with two native paint themes: DVRT = dirty black and DVRT New (DVRT_New) = clean blue. Dirty DVRT is the canonical original material; the pristine blue substitute retains the same canonical material name for native paint substitution and Skin Manager's standard original-name fallback. There are no paint-specific vehicle variants or custom radio/paint helper requirements.
- Separate source Skin Manager folders, metadata and names are unchanged by this pass. Source/project code is synchronized; provenance and three full skin inventories are recorded at reference/cp44_before_base_paints and textures/base_liveries/provenance.json.

## Evidence and acceptance

Previous 0.2.3 visual radio/front/back/occlusion/font checks 26/0 and exported regression audit 85/0 pass. That release's build gates 1,329/0; exported catalogue 32/0; native livery/paint/4K/LOD reload 71/0; actual brake helper force/lifecycle 27/0. The patch audit compares all mesh/UV/normal/tangent and texture bytes against sealed 0.2.2, plus every native definition and animation. Current evidence is sealed in the release directory. The earlier 27 brake checks were not re-labelled as a new run. Earlier 0.2.1 HUD/gameplay 71/0 and linkage/seats/enclosure 6/0 remain relevant to unchanged geometry/controls. Cab/fuel checks were rerun at checkpoint 46: 87/0. `cp43_motion_baseline` reproduces the old flip; final `cp43_motion_final_v4` samples 2,001 positions and checks all 51 original poses. Intermediate failing experiments are diagnostics, not the release result.

James reports that 0.2.0 drove easily at 100 km/h with six passenger cars and that derailment/tumbling/explosion felt convincing. Preserved `reference/cp43_brake_review/Player-prev.log` confirms engine L-089 derailing from track stress at 83.66508 km/h. No pressure/deceleration trace is recorded. The separate Wardale_Brakes DLL was not installed for that session; it cannot have applied the high-speed stage. Full findings: `reference/cp43_brake_review/FINDINGS.md`. Base CCL brakes remain nominally 5.5% of weight at full application.

0.2.1 cab fixes still require in-game inspection. Continued acceptance includes F4 updates, leaning out/access, curve motion, water on grades/carryover, enclosed-cab audio, charging/coupling/lights, save/load, weather and frame time. Do not label all features game-tested.

## Optional global truck smoothing

Current state checked 12 October 2026: the old `DVLocoBogieInterpolation` 0.1.1 is withdrawn after James confirmed jitter and accumulating damage leading to explosive derailment. Do not reinstall it. `DVLocoBogieVisuals` 0.2.0 is installed instead; installed DLL SHA256 `C45FE76A6A8A7EC4F50FB66770CAEFC46BD8E47880B8AF343AD04EA174ACCA09` matches the tested package. The replacement reads native bogie poses and renders separate mesh copies, leaving native rail interaction, physics and wheel-animation transforms in control. Source: `tools/bogie_visuals`; build: `tools/BuildBogieVisuals.ps1`. No new architecture or code change is justified by the successful run below.

James reported testing several different vehicles with no bogie issue on 12 October. The supplied Player.log confirms 0.2.0 active and 34 presentation messages across 13 livery IDs, including PROTO5AT, its tender, vanilla DE2, SAR25NC, Class 150, NMR D1, RLW 2-8-2 and X_4030. This establishes that the copies were actually presented; those nearby vehicles were not necessarily all driven. No replacement-mod errors or fallback messages were found; shutdown restored native rendering for 11 vehicles. This is a positive gameplay result, not full-fleet or measured damage acceptance: current DVStateProbe 0.1.2 records radio/UI/save activity without continuous stress or health telemetry. HUD indicator exceptions also occur in the run; their stacks do not implicate the bogie visual mod. Retain the current installed build. Do not launch background game tests or revive the withdrawn interpolation approach. Full log snapshots and review: `B:/LLW CONVERT/analysis/bogie-smoothing-rebuild-20261011/user-test-20261012/review.json`.

Earlier validation: exact visual-core source passed Unity 6 tests using exported installed 5AT/tender and vanilla DE6 mesh hierarchies. Unity 2019 remained license-blocked. Native game/CCL scripts and rail/stress simulation were not exercised by that editor fixture; the new user run provides actual in-game presentation evidence. Detailed editor results and installation receipt: `B:/LLW CONVERT/analysis/bogie-smoothing-rebuild-20261011/unity-visual-validation`.

James then requested passive health/stress logging for a longer damage-accumulation run, explicitly prohibiting background game runs. DVStateProbe 0.1.3 is now installed. Source/builder: `C:/Users/USER/Desktop/Derail Valley Mods/DVStateProbe_v0.1.3`. It extends the existing probe with native health/stress event listeners, post-physics peak sampling and five-second file-only summaries for active locomotives/tenders from CarSpawner.AllCars. Body/wheel/mechanical/electrical health loss and gain are counted separately; raw stress-damage events are not labelled as applied damage. Identity/component changes start new epochs; pooling, deletion, unload and game exit detach listeners and write final counters. Existing radio/UI/save diagnostics are retained. No new physics/damage Harmony hooks or native health/physics writes are added. Build compiled against installed assemblies; 22 isolated checks passed, including actual native TrainDamage events on a standalone managed object. Production IL mutation check: zero matches. No Unity or game process was run by Codex. Live startup and reporting are now confirmed by the shorter user run below; sustained moving-5AT damage acceptance remains pending. Previous probe DLL/config/cache/log are backed up, the existing log was preserved during installation, and the bogie visual DLL was unchanged. Validation, rollback and installation receipts: `B:/LLW CONVERT/analysis/bogie-smoothing-rebuild-20261011/probe-0.1.3`.

Shorter user run, 12 October 2026: perf session 20:33:58–21:05:18 local; health records 20:44:09–21:05:18. 2,209 HS records across 16 vehicle epochs; zero body/wheel/electrical loss, zero native stress-damage events, zero observed derailments and zero observer callback failures. One mechanical-health decrease of 0.000244 HP on parked X_4030_A was recorded; its cause is not established and it is not progressive body/stress damage. Highest recorded raw joint force: 13.079298 N on DH4 L-020, below the native 100 N stress-damage trigger; highest derail buildup 0.384101. Both 5AT engines and tenders remained 8000/8000, but recorded 5AT engine speeds peaked at only 0.426825/0.339527 km/h. Faster moving DE2/DH4 records had bodyIgnore=1; do not use their zero body loss as proof of damage-enabled driving safety. SAR25NC L-071 had bodyIgnore=0 and moved up to 6.010341 km/h over approximately 154 seconds without health loss or stress-damage events. Some custom subsystems were na and therefore were not measured. GC hitches appear in perfprobe, including a 229 ms world hitch at 21:04:47, with no stress-damage events in the run; causal performance attribution to either probe or visual mod is unestablished. No replacement-mod errors/fallbacks were logged. Keep the installed builds for James's longer drive; no code changes or background runs are justified by this evidence. Snapshots and per-vehicle review: `B:/LLW CONVERT/analysis/bogie-smoothing-rebuild-20261011/user-test-20261012-short-health/review.json`.

Latest user run, 12 October 2026, 23:28–23:47 local: James confirmed he intentionally drove Leader, SAR25NC and 5AT until derailment. Do not classify those end-of-test derailments as unexpected failures. 1,386 HS records across 13 epochs show no body-health loss before the first recorded derailment window on each tested engine/tender. Leader L-034, SAR25NC L-024/C-241 and 5AT L-082/C-648 subsequently lost their 8000 HP each during/after the deliberate derailments; their combined 68 stress-damage events and force peaks up to 510.56012 N belong to those derailment windows. Five-second reporting cannot establish exact within-window ordering or exclude every possible indirect mod interaction. Neither DVStateProbe nor DVLocoBogieVisuals logged a runtime error/fallback, and observer callback failures were zero. Installed and UMM-cached visual DLL hashes still match C45FE76A6A8A7EC4F50FB66770CAEFC46BD8E47880B8AF343AD04EA174ACCA09; probe DLL matches 5DE6E3CEDC171EFD988A081543892E4E10D4917033D6F641EE5337A542439C96.

James's visual observation remains unresolved: Prototype Leader bogies were very jittery, SAR25NC smoother, 5AT smoother still with less test coverage. All three used the camera presentation path; mapping messages showed Leader 8 meshes/2 anchors, SAR25NC 72/2 plus tender 96/2, 5AT 37/1 plus tender 68/2. Counts differ from earlier asset versions and do not establish the cause of jitter. Logs lack proxy/source pose-error and history-reset traces. Inspect the actual Leader native/CCL bogie and animation implementation against a working example before proposing another hook or architecture. A single native Bogie warning said its point-set traveller made no progress despite 8.807437 m/s local velocity just before Leader's derailment; its cause and relevance to visible jitter are unknown. Other exceptions were one RevisedDVRoute/DoubleTrack rail-registry startup exception and one Bolt SceneVariables shutdown exception. Performance: median world sample 33.4 FPS; 24 world GC hitches, worst 341.7 ms. Those figures do not isolate visual-mod/probe overhead or explain model-specific jitter. Current build retained; no game runs, binary changes or additional instrumentation performed during this review. Preserved logs, review and chronology: `B:/LLW CONVERT/analysis/bogie-smoothing-rebuild-20261011/user-test-20261012-2347`.

Follow-up, 14 October 2026: inspected the current Leader 0.0.3 build and the installed 5AT CCL build against the decompiled native `Bogie` implementation. Native `Bogie.SetupPhysics` puts its Rigidbody and ConfigurableJoint on the `Bogie` GameObject; CCL visuals belong beneath `bogie_car`, with wheelsets beneath `[axle]`. Leader's `LeaderBuild.SetupBogie` and `HangBogie` use that same hierarchy, place all six wheelsets on the expected axles (0 mm reported offset), and parent each bogie frame to `bogie_car`. The visual smoother binds the native Bogie root and copies this hierarchy, so static inspection has not exposed a Leader-only hierarchy/animation mismatch or justified changing the smoother or adding a hook. The current 14 October Player.log confirms both mods loaded, but has no `Mapped`/`Presenting LEADER36001` lines; the new session therefore does not add presentation evidence. Keep 0.2.0 and native physics unchanged. Remaining diagnostic gap: capture source Rigidbody pose, rendered proxy pose, history resets/interpolation state and traveller/track state during a user-driven jitter episode, then compare Leader and a smoother CCL loco under the same camera, speed and track conditions. Do not infer cause from mesh counts or the earlier pre-derail traveller warning.

James's latest view (14 October): smoothing seems to work for other CCL locomotives and vanilla rolling stock, while Leader remains jittery. This suggests, but does not establish, a Leader-specific issue. The standalone bogie mod source/package were moved on 14 October to `Mods (code)\DVLocoBogieVisuals`; current status and next diagnostic step are in that folder's `HANDOVER.md`. The withdrawn interpolation implementation and its rollback/build outputs were removed from the active 5AT source tree. Do not touch other 5AT assets when continuing the bogie investigation.

The following 0.1.1 implementation description is historical and superseded.

Source `tools/bogie_interpolation/Main.cs`; build `tools/BuildBogieInterpolation.ps1`; compiled package `build_out/optional_bogie_interpolation/DVLocoBogieInterpolation`. **Version 0.1.1 installed on 10 October 2026 at James's explicit request**, under `Mods/DVLocoBogieInterpolation`; all three installed file hashes verified with game closed. Receipt: `build_out/optional_bogie_interpolation/installation_receipt.json`. In-game startup and moving-train acceptance remain pending. User asked for coverage of all vanilla/CCL locomotives, not just the 5AT.

Native Bogie.SetupPhysics creates a default non-interpolated Rigidbody, whereas the car body interpolates. Harmony postfixes after SetupPhysics and RerailInitialize enable native Interpolate for locomotives/tenders and restore live changed bodies when disabled. The rerail postfix fixes native initialization running before HasDerailed clears. Managed regression using the installed game's ordering fails against 0.1.0 and passes 10 checks against 0.1.1; stand-ins do not validate live Unity/Harmony. Original prototype backup: `build_out/bogie_interpolation_010_backup`. It adds no forces and changes no suspension/brake/derailment constants. Wagons/coaches are excluded. Native runtime initialization cannot be reached by the CCL-only asset pack, hence a separate UMM DLL. Jitter cause and actual improvement require an A/B drive; in-game rerail, pooling, LOD, pause/toggle, world shifts and turntables are unverified. Read `tools/bogie_interpolation/README.md`. Installed DVPositionSyncFix repairs CCL providers, not Rigidbody interpolation.

Wardale Brakes source is at `C:/Users/USER/Desktop/Derail Valley Mods/Mods (code)/Wardale_Brakes`. Version 0.1.1 is now installed separately under Mods/Wardale_Brakes, with three hashes verified. It applies only to the two existing parent type IDs, covering both paints; never to coaches or vanilla locos. Native body speed controls a smooth 55–65 km/h blend from factor 1 to 13.6/5.5. Cached baseline prevents accumulation; immediate disable restoration/unpatch and re-enable are verified using the actual game/UMM/Harmony assemblies. Heat is deliberately unchanged; no claim of full high-speed stopping-distance acceptance yet. Keep the brake and visual-smoothing DLLs distinct; the old interpolation DLL remains withdrawn.

## Source authority and rebuild

- Authoritative C# / shaders: `unity_src/Editor`, `unity_src/Shaders`; project copies under `PROTO 5AT/Assets/5AT` are synchronized.
- Unity 2019.4.40f1, Built-in renderer, Linear color; use windowed execution with hidden helper process. Personal licence rejects batchmode. One Unity writer at a time.
- Base Blender: `renders/finish_v1/5AT_running_gear.blend`. Later mesh fixes are derived in Unity; old Blender/paint-kit snapshots alone do not reproduce current polish. Do not overwrite textured imported FBX with an untextured export.
- `unity_src/Build.ps1 -OutputName <fresh-folder>` extracts control frames and reach poses, refreshes source, generates, validates and exports. It does not deploy. `blender/export_reach_rod_pose.py` is read-only extraction; `blender/build_running_gear.py` also unwraps reach angles for future model regeneration.
- Check scripts: `CheckCabMotion.ps1`, `CheckGameplayPolish.ps1`, `CheckFuelIndicators.ps1`. Current export/source comparison: `tools/audit_release0211.py`; undercarriage review: `unity_src/ReviewUndercarriage.ps1`; career audit: `tools/audit_release026.py`; previous single-entry audit: `tools/audit_release025.py`; previous patch audit: `tools/audit_release024.py`; historical label visual checks: `tools/audit_release023.py`; visual checks: `CheckVisualPatch.ps1`; nose isolation: `ReviewNose.ps1`; native finish generation: `Proto5ATBaseLiveries.cs`; staging current textures: `tools/stage_base_liveries_022.py`. Tender/paint deployment: `tools/InstallTenderPaints029.ps1`, guarded to installed 0.2.8 with a ten-file backup/rollback. Previous verified deployment: `tools/InstallCareer026.ps1`, guarded to sealed 0.2.6 and verified installed 0.2.5 with backup/rollback. Do not run while the game is open. `InstallSingleVehicle025.ps1` is historical. `InstallFireFuel024.ps1` is historical. `InstallVisualPatch023.ps1` is historical. `InstallBaseLiveries022.ps1` is historical. Brake build/install scripts are in ../Wardale_Brakes; native helper check: unity_src/CheckWardaleBrakes.ps1.
- Previous pack: `build_out/release023_nose_labels_names` (sealed 0.2.3); 0.2.4 records its verified nine-file backup. Earlier pack: `build_out/release022_base_liveries_final` (sealed 0.2.2); 0.2.3 records that backup. Earlier `build_out/release021_cab_motion`, installed through its checkpoint-43 receipt. The 0.2.2 installation receipt records the verified backup of those nine 0.2.1 files. `release020_wardale_catalogue` is the earlier physics/catalogue baseline. Older checkpoint-specific installers are historical, not generic latest commands.

## Existing behavior to preserve

Water glasses/F4 span .62–.96; crown threshold .60 below the bottom, outlet .98 above top. Native grade and crown behavior remains. Fireman water thresholds use the new span, but delivery in game is unproven and the installed assistant is not oil-aware. FireMode can repeatedly prime and change damper; do not claim automatic oil firing.

Native crash/body damage reaches the boiler and the explosion anchor/controller. Pressure margin falls with body damage; working pressure is unsafe below roughly 82% body health. This fragility is James's design choice; do not detune it without a request. Native failure difficulty applies. 900 sand contributes to about 80.3 t reference working engine mass.

Seven-position lights select rear full/dip/markers, off, front markers/dip/full; physical forward selects front. Tender lamp-power broadcasts use GENERIC output compatibility. FUEL CUT is MAIN-powered closed/disconnected master warning, not empty-tank detection. AIR/DYNO/LUBE ON are requested-switch indicators, not proof of output.

Pulsed buzzer 0.5 s on/off; lubricator/priming squeak removed while warnings remain. Native cab snapshot follows all six openings, camera location and broken windows; perceived muffling needs listening. No turbine plume; 120 C feedwater supplies an assumed heat credit, with no actual condensate/water recovery.

Deleting DynamoSteam previously left null particle-reader references and broke import. Preserve `Proto5ATParticleImport.cs` cleanup of ordinary/color arrays and OnValidate synchronization, and mandatory ValidateParticleImport / DoFieldReplacing gate. Preserve multi-turn screw ZeroCenterOfMass=false: CCL 3.1.9 otherwise calls the missing non-VR grab handler before initialization.

Reports: `docs/5AT_LOCOMOTIVE_REPORT.md`, `docs/5AT_OPERATING_GUIDE.md`, `docs/CLAUDE_REVIEW_REQUEST.md`, `POWER_AND_PHYSICS.md`, `HYBRID_ELECTRICS.md`. Do not treat archived prose as current installation evidence.

## Checkpoint 46 — fire-window and fuel warning

0.2.4 restores the sealed animated fire window, centrally below the firing controls. Every physical control remains in its 0.2.3 position, including the arm-height oil-feed, atomiser and ignition controls. The obsolete lower opening/hatch stays removed. The flame responds to fire-on state, temperature, combustion and oxygen, with shader animation.

FUEL CUT now uses a native IndicatorModelChanger with a static emissive lit lens. Its native port reader reads 1 minus tender master and gates on MAIN directly. The existing MAIN-powered 0.5 W battery load is retained. With MAIN on, closing/disconnecting the tender fuel supply should illuminate the lamp; opening the supply or switching MAIN off extinguishes it. James confirmed that closing the tender switch stopped metered flow, so the supply signal reached the engine. The original dark-lamp symptom was not reproduced in isolated native/render tests; no specific root cause is claimed. Next-game acceptance is required.

Evidence: 1,359 build checks, 32 exported catalogue checks, 71 native livery checks, 50 fire/fuel native checks and 87 existing cab/fuel regression checks pass. The fire/fuel bench uses synchronized authoring prefabs through the installed CCL AutoMapper and native broadcast/fuse/indicator classes; player-bundle serialized wiring is audited independently with UnityPy. Loading simulation proxies from the player bundle in the old authoring Editor yielded empty fields in the extended fixture; those failing experiments remain archived and are not game-failure evidence. Both paints were rendered in low light, including flame animation and full-backhead placement. Existing texture data, meshes, animations, physical-control transforms and native simulation parameters are preserved; only the sealed window meshes/read-only signal nodes and warning presentation are added. Brake/truck helper packages, separate skin packages and saves are untouched.

Current build/check/deployment: unity_src/Build.ps1, unity_src/CheckFireFuelPatch.ps1, tools/audit_release024.py, tools/InstallFireFuel024.ps1. 

## Patch 0.2.5

0.2.5 corrects the packaging mistake that created duplicate paint-specific vehicles. Each parent type now registers one canonical CCL variant: Wardale 5AT (PROTO5AT) and Wardale 5AT Tender (PROTO5AT_tender). The native spawn radio therefore receives two entries, and CCL generates two catalogue pages. Paint selection stays with the existing repaint radio command; separate skin packages and that command are unchanged. No runtime radio DLL or new mod dependency is added.

The unused duplicate variant registrations PROTO5AT_DVRT and PROTO5AT_tender_DVRT are removed. A read-only scan of the existing JSON saves found saved 5AT vehicles only under the retained canonical IDs; their registry lists included the duplicate IDs, but no saved vehicle used them. Older/imported saves containing actual duplicate-ID vehicles would require the backed-up 0.2.4 pack or a separate migration. Saves were not modified. Both blue and black 4K atlas resources are retained.

Validation: build 1,359/0; exported catalogue 32/0; retained exterior/livery resources 45/0; old-defect reproduction and actual CCL variant mapping 15/0. The installed G-29 and Dreyfuss bundles also register one variant per vehicle. The discarded, uninstalled radio-helper experiment is archived under reference/cp47_before_livery_grouping and build_out/release025_menu_catalogue; it must not be installed. Next-game spawn radio, catalogue and existing repaint-command acceptance remains pending.

## Patch 0.2.6

0.2.6 was installed with the game closed on 12 October 2026; ten current files and nine rollback files are verified. The pack now requires Custom Car Loader (DVCustomCarLoader) and Custom Licenses (DVCustomLicenses). No runtime DLL is added.

The Wardale 5AT operating licence costs 75,000, with no additional prerequisites, copay increase or bonus-time penalty. Loco Ownership catalogue pricing gives 160,000 for the engine plus 40,000 for the tender: 200,000 for the complete coupled set. Both catalogue price rows are enabled; both pages also state the complete-set and licence costs. Native damage component prices supply these values, so repairs now have a monetary cost rather than the previous zero prices. Health, resistance, boiler fragility, brake force and heat are unchanged.

Career availability uses standard CCL locomotive spawn groups at City South (LocoSpawnerCS) and City West (LocoSpawnerCW1). Each engine group includes PROTO5AT_tender; the tender has no independent spawn group. Native spawn-pool selection governs availability; a 5AT is not guaranteed at every visit and no custom spawn probability is added. Passenger platforms and storage tracks are excluded: installed Passenger Jobs 5.3.0 reserves those for coach/job generation, and the checked CCL/PJ configuration does not expose a safe idle-locomotive placement feature. Passenger configs, jobs and car types are unchanged.

Installed Loco Ownership is 1.6.1, not the maintainer's current 1.7.0. Its actual native unit-price calculation passed at 160,000/40,000. Fetched 1.7.0 source uses the same four-price sum; its new radio-spawn purchase feature was not exercised or installed. The current global setting uses catalogue prices, which ignore the 2x licence multiplier. If catalogue pricing is disabled, the current legacy licence mode would instead price this set at 75,000 x 2 = 150,000. Global settings were not changed. Normal ownership requirements still apply: Manual Service licence, operating licence, cleared fees and a valid coupled trainset.

The rejected licence preview is omitted. No icon.png is shipped and no replacement artwork is generated; Custom Licenses' optional-icon loader returns null when absent. Validation: build 1,359/0; exported catalogue 32/0; retained exterior/livery resources 45/0; exported career data 16/0; actual Custom Licenses parser/conversion and installed Loco Ownership pricing 9/0. These do not establish live career spawn, licence-screen, purchase-transaction or booklet acceptance. After installation and a fresh launch, test those plus the two radio entries and retained repaint command.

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


