"""Package the checked 0.9.6 candidate; never install or overwrite published ZIPs."""
from pathlib import Path
import datetime
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build_out/release096_skin_damage'
PACK = OUT / 'Wardale 5AT'
COMPAT = OUT / 'Wardale 5AT Builtin Paints'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

checks = json.loads((OUT/'checks/preservation.json').read_text())
destruction = json.loads((OUT/'checks/destruction-import.json').read_text())
assert checks['failures'] == destruction['failures'] == 0
assert re.search(r'TOTAL \d+ checks; 0 failures', (OUT/'validation.txt').read_text())
assert 'warnings: 0' in (OUT/'build_report.txt').read_text()
assert sha(PACK/'ccl_bundle') == checks['candidate_sha256']
fixture_files = {
    'destruction': ROOT/'reference/cp65_repaint_damage/destruction096/destruction-import-lifecycle.txt',
    'glass_material': ROOT/'reference/cp65_repaint_damage/glass_material096/glass-material-contracts.txt',
    'repaint': ROOT/'reference/cp65_repaint_lifecycle/fixture/checks.txt',
}
for name, path in fixture_files.items():
    text = path.read_text()
    assert re.search(r'failures: 0', text, re.I), (name, 'fixture did not pass')
combined_path=ROOT/'reference/cp65_repaint_damage/destruction_skin096_confirmed/destruction-skin-reapply.txt'
combined_text=combined_path.read_text()
combined_result=re.search(r'checks: (\d+); failures: (\d+)',combined_text,re.I)
assert combined_result and 'EXCEPTION ' not in combined_text
assert int(combined_result[2])==18, 'Reassess changed combined-test result before packaging.'

readme = '''WARDALE 5AT 0.9.6 - EXPERIMENTAL
By JimTaplin
https://www.nexusmods.com/derailvalley/mods/1770

A streamlined oil-fired 4-6-0 interpretation of David Wardale's proposed 5AT,
with a separate tender, manual cab, two built-in 2K paints and native CCL
simulation. The real proposal was never built; this is an interpretation.

INSTALL AND UPDATE
Install and enable Custom Car Loader and Custom Licenses through Unity Mod
Manager, then install the main 5AT ZIP through UMM. Use the ZIP directly.

When updating 0.9.4/0.9.5, remove the previous main 5AT mod through UMM before
installing 0.9.6. UMM overlays updates and can leave old BuiltinPaints files.
Alternatively remove only the old main-mod BuiltinPaints folder. Keep your
saves and separate brake/4K skin mods. Restart the game after installation.

IF YOU USE SKIN MANAGER
Also install the separate Wardale 5AT Builtin Paints 0.9.6 ZIP through UMM.
This standard data-only pack supplies the existing 2K DVRT, DVRT New and
sandblasted paints after CCL registers the vehicles. It fixes painting moving
doors/hatches with Skin Manager enabled. It adds no DLL or paint-menu themes.
The main locomotive does not require Skin Manager or this companion when
Skin Manager is disabled. The optional 4K paints remain separate.

FINDING THE LOCOMOTIVE
Look for Wardale 5AT and Wardale 5AT Tender in the sandbox vehicle list.
Use them as a coupled pair. Career requires the separate operating licence;
normal game ownership, servicing and route rules still apply.

FIRST COLD START
1. Couple engine and tender, connect hoses and verify fuel/water supplies.
   Secure both vehicles. Close the regulator, centre the reverser and close
   blowdown. Keep cylinder cocks open for the initial movement.
2. Check boiler water and lubrication, including the six oil cups. Do not
   light the fire with insufficient water. Use manual firing for this test;
   the Fireman Assistant fork used during development is not oil-aware.
3. Turn MAIN on and check voltage. Open the tender fuel master. FUEL CUT
   should go out. Confirm both water valves are at FLOW. Set the atomiser
   fully open for an uncomplicated first test, admit modest oil feed and
   open the damper.
4. Press the backhead prime/ignite button once, or F4 Light Fire. It fills or
   tops up the existing burner buffer from the tender and ignites. A separate
   Shovel action is not needed. Confirm combustion through the fire window.
5. Adjust firing and maintain boiler water as pressure rises. Enable AIR,
   LUBE and the steam generator as appropriate. Verify actual reservoir
   pressure and voltage; the ON lamps indicate switch selection.
6. Charge and test the brakes before moving. Select direction/cutoff, release
   parking brakes, then open the regulator progressively. Clear cylinder
   water before closing the cocks. Watch pressure, water and wheel slip.

ELECTRIC PRIMER INTERLOCKS
MAIN, stored electrical charge and an open connected tender master are
required. With MAIN on and the master shut/disconnected, a press draws an
electrical load but transfers no fuel and cannot ignite residual fuel. The
generator does not bypass this interlock. MAIN off or flat batteries block
the operation. Normal resource-consumption difficulty settings still apply.

INHERITED F4 LABELS
Dynamic Brake = adjustable oil feed.
Gearbox A = atomiser.
Bell = electric buzzer.
Light Fire = combined prime/ignite.
Shovel = legacy separate small manual charge; unnecessary for normal priming.
Cutoff shows reverser wheel travel, not literal cylinder admission percentage.

LIGHTS AND BRAKES
The combined light selector has seven positions: rear full, rear dipped,
rear markers, OFF, front markers, front dipped, front full. The opposite end
shows red when an end is selected. The buzzer uses the other inherited slot.
Train brakes are self-lapping; intermediate positions hold selected pipe
pressure. The optional Kss brake DLL adds the separate speed-dependent stage.
It is not needed for this appearance update. Test stopping response for your
train and route before relying on it.

DAMAGE APPEARANCE
The scorched appearance follows the game's exploded state, including a
boiler explosion. Zero condition alone is not a native scorch trigger.
An engine explosion does not automatically set its coupled tender's exploded
flag. This update adds no extra physical blast to force tender paint changes.
Normal repair restores the undamaged appearance through the native system.

KNOWN SKIN MANAGER 4.4.1 LIMITATION
Skin Manager reapplies ordinary paint when exploded interior/interactable
objects load. This can overwrite the scorched exterior even after the native
explosion succeeds. That separate compatibility defect remains unresolved in
this CCL-only candidate. The 2K companion fixes doors/hatches; it does not fix
that explosion/reload interaction. Do not describe 0.9.6 as fully resolving
destruction appearance with Skin Manager enabled.

0.9.6 VALIDATION AND FEEDBACK
Native import/destruction/repair, paint discovery/repainting and glass
ownership are checked in isolated Unity fixtures against installed game/mod
implementations. Full in-game explosion physics, streaming, save/reload and
the visual result still need acceptance. See CHANGELOG.txt for this update.
Report your game/CCL/Skin Manager versions, enabled optional packs, the steps
and Player.log from the affected run on the Nexus page.

CREDITS AND PERMISSIONS
Design/engineering: David Wardale and the 5AT project.
Concept painting and visual reference: Robin Barnes.
Game: Altfuture. Mod loading/integration: CCL and supporting mod authors.
Human direction and testing: JimTaplin, with substantial Claude/Codex help.
First-party source is released under The Unlicense, as stated on the mod page.
Third-party software/assets retain their own licences; see public credits.
'''
(PACK/'README.txt').write_text(readme, encoding='utf-8')
changelog = '''WARDALE 5AT 0.9.6

- Excludes deleted CCL buffer-preview and dummy plate objects from explosion
  material targets, retaining the real custom buffer pads. This removes the
  invalid references that interrupted the boiler-explosion appearance change.
- Places exact glass collision meshes in the native walkable/items branches,
  where the stock kinematic interior collider body owns them. Window break
  and repair still remove/restore their collision.
- Exports the six built-in 2K skin definitions as a separately installed,
  standard Skin Manager data pack. The previous embedded definitions were
  read too early and discarded before CCL registered the locomotive/tender.
- Exposes an inert standard occlusion texture property on the dry cab shader
  for texture-tool compatibility, retaining its existing surface calculations.
  Missing-property reads reproduce the old diagnostic; attribution of every
  historical warning to a specific mod caller remains unconfirmed.
- Preserves model/UV/artwork, animation, firing, controls and physics.

Known limitation: Skin Manager 4.4.1 reapplies normal exterior paint during
exploded cab/interactable reload. This separate incompatibility is reproduced
and remains open; the 2K compatibility data does not correct it.

Install the separate built-in paint companion if Skin Manager is enabled.
Remove obsolete main-mod BuiltinPaints files when upgrading 0.9.4/0.9.5.
No new runtime DLL or required main-mod dependency is added.
'''
(PACK/'CHANGELOG.txt').write_text(changelog, encoding='utf-8')
# These copied developer journals are replaced by the current player README.
for name in ['FEATURES.md', 'POWER_AND_PHYSICS.md', 'HYBRID_ELECTRICS.md']:
    path = PACK/name
    if path.exists():
        path.unlink()
info_path = PACK/'Info.json'
info = json.loads(info_path.read_text(encoding='utf-8-sig'))
info['HomePage'] = 'https://www.nexusmods.com/derailvalley/mods/1770'
info_path.write_text(json.dumps(info, indent=2)+'\n', encoding='utf-8')
compat_readme = COMPAT/'README.txt'
text = compat_readme.read_text()
if 'UPDATING 0.9.4/0.9.5' not in text:
    text += ('\nUPDATING 0.9.4/0.9.5\nRemove the obsolete BuiltinPaints folder from the old main mod, or remove\n'
             'the old main mod through UMM before installing 0.9.6. UMM overlays updates.\n'
             'Keep this companion as its own separately installed UMM mod.\n')
compat_readme.write_text(text, encoding='utf-8')
unlicense = '''This is free and unencumbered software released into the public domain.

Anyone is free to copy, modify, publish, use, compile, sell, or
distribute this software, either in source code form or as a compiled
binary, for any purpose, commercial or non-commercial, and by any
means.

In jurisdictions that recognize copyright laws, the author or authors
of this software dedicate any and all copyright interest in the
software to the public domain. We make this dedication for the benefit
of the public at large and to the detriment of our heirs and
successors. We intend this dedication to be an overt act of
relinquishment in perpetuity of all present and future rights to this
software under copyright law.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
IN NO EVENT SHALL THE AUTHORS BE LIABLE FOR ANY CLAIM, DAMAGES OR
OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE,
ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR
OTHER DEALINGS IN THE SOFTWARE.

For more information, please refer to <https://unlicense.org/>
'''
for folder in [PACK, COMPAT]:
    (folder/'UNLICENSE').write_text(unlicense, encoding='utf-8')
    (folder/'PERMISSIONS.txt').write_text(
        'JimTaplin releases the first-party 5AT code and authored assets under\n'
        'The Unlicense, matching the public mod-page choice. This does not\n'
        'relicense Derail Valley, CCL or other third-party software/assets.\n'
        'Those retain their own notices and terms. The game and loader are\n'
        'separate requirements, not bundled runtime assemblies.\n', encoding='utf-8')

archives=[]
for folder, name in [(PACK,'Wardale 5AT 0.9.6.zip'), (COMPAT,'Wardale 5AT Builtin Paints 0.9.6.zip')]:
    files = sorted(p for p in folder.rglob('*') if p.is_file())
    assert not any(p.suffix.lower() == '.zip' for p in files)
    archive = OUT/name
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in files:
            z.write(p, p.relative_to(OUT).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for p in files:
            assert hashlib.sha256(z.read(p.relative_to(OUT).as_posix())).hexdigest() == sha(p)
    archives.append(dict(name=name, bytes=archive.stat().st_size, sha256=sha(archive),
                         files=[dict(path=p.relative_to(folder).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in files]))

record = dict(version='0.9.6', timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
              status='test candidate with a known Skin Manager explosion/reload incompatibility; not installed or uploaded', build_failures=0,
              independent_audits=[checks,destruction], native_fixtures={k:str(v) for k,v in fixture_files.items()},
              combined_skin_manager_explosion_test=dict(path=str(combined_path),checks=int(combined_result[1]),failures=int(combined_result[2]),
                  status='confirmed unresolved external paint/reload interaction'),
              game_acceptance_pending=True, release_ready=False, archives=archives)
(OUT/'release-validation.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps([dict(name=a['name'],bytes=a['bytes'],sha256=a['sha256'],files=len(a['files'])) for a in archives],indent=2))
