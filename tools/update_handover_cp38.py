from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
old=ROOT/'reference/handover_archive/checkpoint38_before_water_glass'
t=(old/'HANDOFF.md').read_text(encoding='utf-8-sig')
t=t.replace('Updated 9 October 2026. Checkpoint 37: **model 0.1.26 and exterior skins 1.0.1 installed**.','Updated 10 October 2026. Checkpoint 38: **model 0.1.27 and exterior skins 1.0.1 installed**.')
t=t.replace('build_out/test27_particle_loadfix/PROTO 5AT','build_out/test28_water_glass/PROTO 5AT').replace('build_out/test27_particle_loadfix/installation_receipt.json','build_out/test28_water_glass/installation_receipt.json')
t=t.replace('gameplay-0.1.25-1.0.1-20261009-222529','gameplay-0.1.26-1.0.1-20261009-231814')
t=t.replace('- Actual game startup successfully loaded **PROTO5AT and PROTO5AT_tender** and','- Previous 0.1.26 game startup successfully loaded **PROTO5AT and PROTO5AT_tender** and')
t=t.replace('- Actual game loading is confirmed; full spawned-locomotive gameplay acceptance','- Current 0.1.27 load status: check `build_out/test28_water_glass/installation_receipt.json`.\n- Full spawned-locomotive gameplay acceptance')
t=t.replace('## Current implemented changes','## Water glass correction and operator documents\n\nBoth glasses/F4 now show the .62..96 working range, with crown exposure at .60\nbelow the bottom and steam outlet at .98 above the top. Native grade behavior,\ncrown protection and crash pressure thresholds are unchanged. Empty/half/full\nglass correspond to .62/.79/.96. The installed assistant\'s Startup, LowPressure,\nHighPressure and Default water curves all demand full feed at/below the bottom\nand stop at the top. Oil firing remains outside its capability; live automatic\nwater delivery is still pending acceptance. No assistant settings/code changed.\nEvidence: `build_out/cp38_water_glass/` (70/0) and\n`build_out/cp38_fireman_water/` (670/0). Latest build: 1329/0.\n\nFull current report: `docs/5AT_LOCOMOTIVE_REPORT.md`.\nOperating guide: `docs/5AT_OPERATING_GUIDE.md`.\nStandalone Claude review request: `docs/CLAUDE_REVIEW_REQUEST.md`.\nExact review bundle identity: `build_out/test28_water_glass/review_identity.json`.\n\n## Current implemented changes')
t=t.replace('Latest build: 1,327 checks / 0 failures.','Latest build: 1,329 checks / 0 failures. Water/firing: 70 / 0; lights/Fireman: 670 / 0.\nPrevious 0.1.26 build: 1,327 checks / 0 failures.')
t=t.replace('Fireman Assistant fork is not oil-aware and has incompatible water thresholds;\nmanual oil firing/feedwater operation remains necessary.','Fireman Assistant fork is not oil-aware. Checkpoint 38 corrects its glass water\nthresholds; manual oil firing and monitored water operation remain necessary\nduring acceptance.')
t=t.replace('`tools/stage_particle_loadfix.py` and `InstallParticleLoadfix.ps1` describe the','`tools/stage_water_glass.py` / `tools/InstallWaterGlass.ps1` describe 0.1.27.\n  Previous `tools/stage_particle_loadfix.py` and `InstallParticleLoadfix.ps1` describe the')
(ROOT/'HANDOFF.md').write_text(t,encoding='utf-8')
for name in ('README.txt','FEATURES.md','POWER_AND_PHYSICS.md','HYBRID_ELECTRICS.md'):
    p=ROOT/name; current=p.read_text(encoding='utf-8-sig')
    # The prior version body remains explicitly historical after the current override.
    marker='\n\n'+(old/name).read_text(encoding='utf-8-sig').splitlines()[0]
    if marker in current: current=current.replace(marker,'\n\nEarlier checkpoint 37 reference follows. Current calibration and operating instructions are in docs.\n\n'+(old/name).read_text(encoding='utf-8-sig').splitlines()[0],1)
    p.write_text(current,encoding='utf-8')
print('Current handover updated; historical release files/receipts preserved.')
