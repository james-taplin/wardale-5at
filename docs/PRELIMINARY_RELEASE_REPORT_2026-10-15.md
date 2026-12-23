# Wardale 5AT 0.9.5 — preliminary public release report

15 October 2026. Public page: https://www.nexusmods.com/derailvalley/mods/1770

**Verdict:** a distinctive, substantial and worthwhile public beta, with a strong personal voice. Packaging integrity passes. Documentation consistency and final runtime acceptance do not yet support describing it as 100% polished. This report does not recommend a broad model rewrite or assert that every pending test is a failure.

Scope: read the current public description, requirements, permission text, four file listings, seven-image gallery and public discussion in a logged-out browser; inspected a full-size cab image; compared publicly advertised archive hashes with local packages; read the retained runtime logs and validation records. No game/Unity launched, no public page edited, and no release ZIP changed. Only this report and the working handover were updated.

## Access and evidence limits

- The web text tool can read the main public description, metadata, changelog and author instructions. Its direct Files-tab request failed.
- The in-app browser can read the Files tab, requirements, gallery, public credits/permissions and comments. No copy/paste or screenshots are needed for these public sections.
- The browser is logged out. It cannot download the archives without authentication, and the author's management/editor pages have not been accessed. Screenshots or pasted text would be needed for owner-only settings the public view does not expose.
- Nexus's four VirusTotal links advertise SHA256 values matching the local archives exactly. That ties the following archive audit to those published file entries without claiming an independent fresh download.
- Gameplay cannot be certified from the page, screenshots or a clean import alone. Fresh test observations and their run logs are needed for unresolved behaviors.
- The page is changing: fresh browser text shows a ten-year-old childhood recollection and 21-bar pressure; the screenshot/initial web extraction showed eight years and 22 bar. Review the fresh browser wording, not the old cache. The current 21-bar figure should be labelled gauge for precision.

## What succeeds

The musician introduction, childhood motivation, humour and frank AI disclosure make the page recognizably James's work. The generosity toward other modders fits that voice. Keep the personal story, YOLO and warmth; a polished page does not require corporate prose or hiding the tools used.

The model has a distinctive silhouette and coherent visual identity. The gallery shows an actual game locomotive, cab, doors and tender rather than only authoring renders. The full-size cab shot makes its simpler forms/material treatment visible; the visual standard should be represented honestly as this interpretation of an unbuilt engine. Cab screenshots are quite dark for teaching control locations. A bright annotated cab image and a short running/sounding clip would communicate more than additional adjectives.

There are four clearly separated public downloads, and the main game pack is not buried inside the source project. The public page identifies the vehicle as experimental and acknowledges possible bugs. Credits are explicit about both human direction and AI assistance.

## Archive integrity — passed

| Public file | Local archive evidence |
|---|---|
| Main 0.9.5 | 34 files; CRC passes; one mod root; valid UMM Info.json and ccl_bundle; correct version/dependencies; no nested archives |
| Kss 0.1.1 | Three files; CRC passes; valid UMM DLL/entrypoint metadata; requires the 5AT; no nested archives |
| Source 0.9.5 | 2,445 files; CRC passes; all 2,444 manifest entries match size/hash; no nested archives |
| 4K paints | 48 files; CRC passes; all 47 manifest entries match; all 36 PNG maps are 4096×4096; valid UMM metadata; no nested archives |

Advertised public/local archive SHA256:

- Main: `a6a9b99b2d6f4e80a694d842f6de59dedf7babc8d117bad5d9b1ec93521f8a7b`
- Kss: `95882782fad93cdd5e16298056aac078159a8e6aa04f27132d555de9dd9055a1`
- Source: `1087a86f5c02fe55d0a9cd8dcce8bbe0faeb914f7f37280e961b47d06098eeb3`
- 4K: `961e7e4c9335aa72255144ff80d3c85e0c110f0a4d514e980ae60c5a253098e9`

Current local human-facing packages are `build_out/release095_physical_primer/Wardale 5AT 0.9.5.zip` and `Wardale 5AT Kss Brakes 0.1.1.zip`. The main candidate-named ZIP has identical bytes. The old assistant link to `Wardale-Brakes-0.1.1.zip` no longer names an existing file after renaming; use the human-facing filename.

## Priority 1 — investigate runtime diagnostics and establish the tested dependency baseline

**Glass collisions:** the previous game log contains 20 unsupported non-convex MeshCollider/non-kinematic Rigidbody diagnostics, repeating four fixed-glass collider paths under `PROTO5AT(Clone)/5AT glass collision`. See `C:/Users/USER/AppData/LocalLow/Altfuture/Derail Valley/Player-prev.log`, first group around lines 9197 onward. This is concrete 5AT runtime evidence. Actual collision consequences are not established. Investigate that narrow collider configuration rather than changing running gear or broadly rebuilding geometry.

**Repainting:** the same log records a DVRT-to-DVRT_New radio action, followed by a burst of 24 `_OcclusionMap` property warnings (messages at lines 22023–22092 in the current line enumeration). The complete previous log contains **1,215** occurrences of that warning, not just 24. The specific repaint association is clear; the exact source/cause, attribution of the remaining occurrences and visual consequence remain unknown. A recorded repaint event does not prove that all door/hatch panels matched.

**Load order:** both retained logs include six unknown-livery messages before CCL registers the 5AT. Later radio telemetry offers 11 themes. These messages cannot fairly be labelled a fatal skin failure or dismissed as harmless without checking the recovery path.

**Dependency mismatch in validation evidence:** installed CCL and both Player logs identify **3.1.9**; public requirements select **3.1.11**. This does not prove incompatibility. It means the publicly selected version has not been demonstrated by these runtime records. Verify a clean profile using the stated requirements, with optional packs introduced separately.

Runtime evidence: Player-prev last written 14 October 23:19 BST; current Player.log last written 15 October 09:21 BST. Both load PROTO5AT 0.9.5. The newer log shows import/catalogue construction without a 5AT cab-entry/spawn trace, so its absence of glass errors is not evidence of a fix. No trace proves physical priming, electrical draw or panel colour correctness.

## Priority 1 — align the downloadable licensing and player documentation

**Source permissions disagree with the page.** James has now publicly chosen The Unlicense. The source ZIP was prepared before that choice and still says redistribution/reuse permissions require contacting him; `START HERE.md` line 58 and `Third Party/README.txt` retain that earlier position. None of the four ZIPs contains an Unlicense notice. Replace the conflicting first-party wording and include the intended notice when repackaging; retain the separate bundled CCL/JSONObject MIT notices. This is a concrete consistency finding, not a certification of legal effect. The Unlicense's own instructions recommend including an `UNLICENSE` file: https://unlicense.org/ . Main `License/license.json` is an in-game career licence, not a copyright notice.

**The main README is a development journal.** It opens with 0.9.5, later says 0.9.4 is installed, and its installation section refers to a 0.9.2 candidate that has not been installed. It includes old checkpoint history, absolute machine paths and obsolete directions. The other technical Markdown documents also retain historical appendices. This is packaging debt from our preparation; James should not have to apologize for it on the page.

**Promised help is absent from the download.** The README directs the player to HANDOFF.md, an acceptance checklist and a docs folder containing the operating guide. Those files are not in the main ZIP. Ship a concise current player README and operating guide, with engineering detail separated from development history. A downloaded copy should stand on its own.

## Priority 2 — edit the page lightly while preserving James's voice

1. Complete the FEATURES section. Remove the explicit placeholder and split the single dense paragraph into about eight short bullets. Surface the oil firing, superheat, self-lapping brake, six oil cups, batteries/generator, seven-position lights, working cab/access and two included paints.
2. Put the start before MAIN: couple the engine/tender, verify fuel/water, secure the set, check boiler water/lubrication, and use manual firing for the first test. Include brake charging/testing and initial cylinder-cock use.
3. Add the essential F4 translations: Dynamic Brake = oil feed, Gearbox A = atomiser, Bell = buzzer. Say the combined physical button/F4 Light Fire needs no separate Shovel action. Explain the developed Fireman Assistant fork is not oil-aware; do not make a claim about every possible assistant mod.
4. State plainly that the main download includes two 2K paints; the optional pack contains four matching 4K finishes plus shared cab. The current description makes the optional pack sound like only two enlarged images.
5. Mark the source as a contributor download to extract separately, not install through UMM. Describe it as the clean editable project rather than every cache/intermediate from the workspace.
6. Correct the copyright spelling, apostrophe in the boiler sentence, brake-shoe wording and oil-firing terminology. Small typographical fixes are enough; no need to standardize away the informal voice.
7. Consider trimming the sentence defending AI use. The disclosure and credits are strong; the defensive sentence anticipates an argument. This is a taste recommendation, not a factual or ethical requirement. Likewise, surprise is charming without implying that the locomotive barely works or that James contributed nothing.
8. Add one brief beta/support line: report versions, enabled optional packs and Player.log from the affected run. Clarify the expected unvalidated areas without presenting an alarming list of hypothetical failures.

Possible tiny wording substitutions, offered for James to accept or ignore:

- Oil firing using diesel fuel.
- Animated brake shoes with heat effects.
- Four matching 4K engine/tender finishes, plus the shared cab.
- Full editable source, if you fancy a look under the bonnet. Extract this separately; it is not a UMM mod.

## Priority 2 — tighten file descriptions and metadata

- Public 4K version says 1.0; its UMM metadata says 1.0.1. Align them.
- The Kss public file blurb says approximately 13% above 60 km/h. Actual defaults are 5.5% low, 13.6% high, blended from 55 to 65 km/h. These are nominal rail-force percentages of vehicle weight, with native pressure/adhesion/heat limiting the result. Give the accurate short explanation and retain the extra-heat-model limitation.
- Main and skin UMM authors currently list james-taplin and Claude; the public creator is JimTaplin and code/implementation credits include Codex. Harmonize presentation while retaining honest assistance credits.
- Main UMM HomePage is empty. The live Nexus URL can now replace it on the next metadata/package update.
- Source CURRENT_STATE still refers to publication as not completed. Its technical guide is useful, but that release-state sentence is now historical.

## First public feedback

The first outside commenter explicitly says they have not yet played. They ask about driver position, the tender compartment, gauges in bar, startup and fireman-mod compatibility. This is not a gameplay bug reproduction. It does demonstrate which design choices and operating details readers need explained. Answer the startup/assistant/gauge questions before treating it as a request to relocate controls or redesign the tender. No reply was sent.

## What the passed checks establish

Recorded 0.9.5 evidence: 1,852 build/authoring checks, 270 native primer fixture checks and 33 protected-data checks, with zero recorded failures/warnings. The primer fixture uses installed simulator/feeder implementations and the native button's SetValue event path, not real grabbing/VR or full game boot. Prior paint-lifecycle fixture evidence is also explicitly isolated.

The acceptance document still leaves all five targeted primer checks and the broader live checklist pending. That does not mean James never performed those checks; it means the record does not yet establish their results. The source portability checks preserve geometry/UV/animation and resolve image paths, but a clean-cache source rebuild on a second machine was not run.

To close the most important gaps, record a cold manual start, physical/F4 prime and shutoff cases, generator-on/off blocked presses, MAIN-off/flat-bank rejection, dirty/clean repainting of moving panels and save/reload. Test the publicly stated CCL version and capture the resulting log. Then investigate the glass/repaint diagnostics against the same reproducible scenario. Broaden into career, damage/repair, performance and optional-mod coverage as required by the acceptance list.

**Release status:** published experimental/public-beta release; substantial native and data validation; real author gameplay evidence exists; final live acceptance and two focused runtime investigations remain open. No basis for a promise of zero bugs or universal compatibility.
