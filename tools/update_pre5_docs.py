"""Reconcile developer entry points only after verified pre5 installation."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
release = ROOT / 'build_out/release100_pre5'
r = json.loads((release / 'release-validation.json').read_text(encoding='utf-8-sig'))
assert r['installed'] and r['label'] == '1.0-pre5'
p = json.loads(Path(r['preservation']).read_text(encoding='utf-8-sig'))
assert p['failures'] == 0 and p['candidate_sha256'] == r['bundle_sha256']

def write(name, text):
    (ROOT / name).write_text(text.strip() + '\n', encoding='utf-8')

write('README.txt', '''
WARDALE 5AT - DEVELOPER ENTRY POINT

Current installed test: 1.0-pre5, built and installed 23 October 2026.
All 36 payload files hash verified. No public 1.0 release or upload.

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
''')

write('FEATURES.md', '''
# Wardale 5AT — current feature status

Current installed test: **1.0-pre5**, hash verified 23 October 2026. See
[HANDOFF.md](HANDOFF.md), checkpoint 97, and the [current report](reference/cp97_burner_water/REPORT.md).

Pre5 adds native DV liquid sight glasses with new guarded enclosures. Existing
water calibration, F4 reference and paint UVs are retained. Established main
firing can continue at modest feed with fans off, damper open and sufficient
steam. Missing fan/fuel gives a bounded electrical start attempt without fuel;
closing all combustion air promptly extinguishes the oil flame.

Pre4 whistle mechanics/timbre, burner-stage sounds, fan curves and accepted
chuffs are retained. Other controls, skins, service functions, running gear,
cab/door collision and traction calibration are retained. The quiet fan/entry
whoosh is still unconfirmed; no new gain adjustment is presented as a fix.

The cab retains the named controls, MAIN as its only switchable breaker,
top-manifold COMPRESSOR/LUBRICATOR/DYNAMO, native gadgets, servicing and both
2K built-in paints. Skin Manager and the separate Kss/4K packs remain optional.
No Realistic Firing adapter or new dependency is included.

[Player guide](docs/README_100_PRE.txt). Native checks pass; actual vanilla glass
appearance, live audio balance, full-world save/reload, VR and moving-cab
acceptance remain gameplay tests. Earlier handover entries are historical.
''')

write('HYBRID_ELECTRICS.md', '''
# 5AT auxiliaries and electrics — current status

Current installed test: **1.0-pre5**. [Operation](docs/README_100_PRE.txt) and
[handover](HANDOFF.md), checkpoint 97, are current.

MAIN is the only switchable breaker. Legacy branch-fuse save slots remain;
branch models are static. COMPRESSOR, LUBRICATOR and DYNAMO are steam valves on
the top manifold. BLOWER FANS and the electric starter consume native battery
power. Their physical electrical ratings are unchanged in pre5.

Pre5 changes the existing bounded burner controller: unavailable fan or fuel
allows a ten-second powered attempt with no fuel admission, then lockout.
Native accounting confirms about 2497 J pump work per failed attempt. Dynamo
generation may offset battery depletion, but never removes the attempted load.
Fan loss stops the electric starter while retaining an independently proved,
safe main flame; power, fuel, water, steam quality and flame gates remain.

No automatic restart is added. One BURNER press resets a lockout; another
requests a new start. Main proof may restore only alongside valid native flame,
fuel/steam/control state; an unproved electric start never auto-resumes.

Existing audible start/purge/spark/catch/burning/stop routing and fan curves are
unchanged. Native state/routing checks pass; subjective mix, the reported entry
whoosh and full-world persistence/charging transactions require game acceptance.
See reference/cp97_burner_water/REPORT.md for exact evidence and limits.
''')

write('POWER_AND_PHYSICS.md', '''
# 5AT power and physics — current status

Current installed test: **1.0-pre5**. Car mass/friction, cylinder/power envelope,
wheel-slip and sander calibration are retained. Sound, whistle mechanics and
other controls are unchanged from pre4.

Pre5 corrects combustion-air closure with two native multiplier nodes:
actual air = previous final air * D/(.1+.9D), for damper D in 0..1. Fully open
air is exactly preserved; fully closed gives zero. It adds no oxygen or heat.
Native passive/exhaust draught permits modest fan-off main firing with damper
open and enough atomising steam. Atomiser mixing is not a chimney steam jet.
Closed fans and damper extinguish oil flame promptly; boiler stored heat remains.

The [wheel-slip audit](reference/cp95_audio_controls/wheelslip/REPORT.md)
supports retaining current settings: Wardale expected full-regulator/full-forward
starting peaks below dry-rail adhesion. preventWheelslip remains false. Dry
light-engine starts without obvious slip are not by themselves a regression.

The prior [holistic audit](reference/cp94_code_audit/REPORT.md) measured Standard
native working-pressure times of 17m48s at 8% oil feed, 10m07s at 15%, 6m48s at
25% and six minutes at 30%, under its recorded control/bench conditions. These
are not live-game guarantees. Pre5 preserves the valid-start controller trace
and fully-open native airflow; it does not retune startup heat or difficulty.

The electric starter/fan system is a plausible modern/gameplay interpretation,
not a documented complete Wardale cold-start installation. Intended fuel stays
diesel/gas oil. No heavy-oil preheat or refractory heat-storage model is added.
[Checkpoint 97](reference/cp97_burner_water/REPORT.md) records current evidence,
native test boundaries and remaining live-game acceptance.
''')

handoff = ROOT / 'HANDOFF.md'
old = handoff.read_text(encoding='utf-8-sig')
assert '## Checkpoint 97 —' not in old
entry = f'''## Checkpoint 97 — 23 October 2026 — 1.0-pre5 built and installed

**Current installed test: 1.0-pre5.** Burner repair and native water glasses;
read `reference/cp97_burner_water/REPORT.md` first. Current operation is
`docs/README_100_PRE.txt`. No final public 1.0 release/upload.

- UMM ZIP: `build_out/release100_pre5/Wardale 5AT 1.0-pre5.zip`
- ZIP SHA256: {r['archive']['sha256']}
- Bundle SHA256: {r['bundle_sha256']}
- Runtime SHA256: {r['runtime_sha256']}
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

Build 1928/0; native 1045/0; preservation {p['checks']}/0. One pre-existing unused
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

'''
first, rest = old.split('\n', 1)
handoff.write_text(first + '\n\n' + entry + rest.lstrip(), encoding='utf-8')
progress = ROOT / 'PROGRESS.md'
old = progress.read_text(encoding='utf-8-sig')
start = old.find('## Checkpoint 55')
assert start >= 0
progress.write_text('''## Current status — 23 October 2026 — 1.0-pre5 installed

HANDOFF.md checkpoint97 is current. The paired burner/runtime/air correction
and native water glasses are packaged and all 36 payload files installation
verified. Build 1928/0 and native 1045/0; exact preservation report in final
development export. Pre4 sounds, other controls, paints and traction retained.
Vanilla glass appearance and live gameplay/mix remain acceptance items; the
quiet fan/entry whoosh remains unidentified. No public 1.0 upload. Older entries
below are historical and do not supersede the current handover.

''' + old[start:], encoding='utf-8')
print('Reconciled six developer entry points to verified installed pre5')

