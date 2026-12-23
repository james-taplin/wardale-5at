WARDALE 5AT - DEVELOPER ENTRY POINT

Current installed test: 1.0-pre5, built and installed 23 October 2026.
All 36 payload files hash verified. No public 1.0 release or upload.

PUBLIC BETA PACKAGE
build_out/release100_beta/Wardale 5AT 1.0-beta.zip is the current upload-ready
archive. HANDOFF.md checkpoint99 records promotion and included a-i guide.
Public UMM version is1.0-beta; the preserved accepted bundle build tag ispre5.
Player guide for this package: docs/README_100_BETA.txt.
Installed gameplay remains the identical pre5 bundle/runtime below.

START HERE
HANDOFF.md checkpoint97 - current implementation, artifacts and limitations
reference/cp97_burner_water/REPORT.md - burner, native water glasses and checks
build_out/release100_pre5/Wardale 5AT 1.0-pre5.zip - current UMM test package
build_out/release100_pre5/installed-verification-20261023.json - install receipt
docs/README_100_PRE.txt - current packaged player guide and control map

CURRENT WORK
Pre5 corrects starter/main flame separation, bounded failed electric attempts,
and native all-air-closed oil flame extinction. It replaces the two opaque
water columns with native DV sight glasses and new guarded enclosures. Normal
valid startup, accepted sounds, other controls, skins and traction are retained.
The quiet fan/entry whoosh report remains unidentified; no gain change.

SOURCE
unity_src/Editor is canonical; PROTO 5AT/Assets/5AT/Editor is synchronized.
runtime/build100_pre5/Wardale5ATPaints.dll is the current compiled runtime.
runtime/build098 is frozen old runtime, not a current export input. Both late
and early exports use ExportBurnerRuntime; PROTO_BURNER_RUNTIME may explicitly
select a build, otherwise the current default is build100_pre5. Verify hashes.
Requires CCL + Custom Licenses; Skin Manager remains optional. No firing adapter.

BUILD CAUTIONS
Use test100_pre05_fix03 as the final development export. Earlier test100_pre05,
fix01 and fix02 are marked NOT_FOR_INSTALL. Frozen pre3/pre4 ZIPs are unchanged.
The first two failed before export; fix02 copied the old runtime late in export
and failed native integration. Do not mix old DLLs with the new native air graph.
Root owns Unity launches; never launch concurrent 5AT Editors. Current native
benches, preview boundary and full-game acceptance limits are in checkpoint97.
CheckWaterGlass100 supersedes the historical scaler water test. Legacy partial
burner benches must include both new final-air nodes or supply that boundary.
Test-only preview shader/stock audit images must never enter release/source ZIPs.

