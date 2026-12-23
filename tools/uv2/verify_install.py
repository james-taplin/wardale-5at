"""Verify the 0.9 + 4K pack installation against the build and write a receipt."""
import sys, hashlib, json, pathlib, datetime
M, P, BK = map(pathlib.Path, sys.argv[1:4])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def tree(root): return {p.relative_to(root).as_posix(): sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
pairs = [(P / 'build_out/release090_uv2/Wardale 5AT', M / 'PROTO 5AT'),
         (P / 'build_out/5AT_Wardale_Liveries_1.0.0/5AT_Wardale_Liveries', M / '5AT_Wardale_Liveries')]
rec = dict(installed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), version='0.9.0',
           skin_pack='5AT_Wardale_Liveries 1.0.0', backup=str(BK), installs=[])
ok = True
for src, dst in pairs:
    a, b = tree(src), tree(dst); same = a == b; ok &= same
    rec['installs'].append(dict(source=str(src), target=str(dst), files=len(a), identical=same, files_sha256=b))
    print(dst.name, len(a), 'files,', 'identical' if same else 'MISMATCH')
print('installed 5AT version', json.loads((M / 'PROTO 5AT/Info.json').read_text())['Version'])
print('backup files', sum(1 for p in BK.rglob('*') if p.is_file()))
left = [p.name for p in M.iterdir() if any(k in p.name for k in ('5AT_Detailed', '5AT_SOL', '5AT_Exterior', 'PROTO 5AT.zip'))]
print('old 5AT items left in Mods:', left or 'none')
rec['removed_to_backup'] = ['PROTO 5AT (0.2.11)', 'PROTO 5AT.zip', '5AT_Detailed_Liveries_4K (+zip)', '5AT_SOL_Liveries_4K (+zip)',
                            '5AT_Exterior_Liveries_4K.zip', 'SkinManagerMod/Cache/PROTO5AT', 'SkinManagerMod/Cache/PROTO5AT_tender']
rec['kept'] = ['Wardale_Brakes (companion mod, requires PROTO5AT, version-agnostic)']
(P / 'build_out/release090_uv2/installation_receipt.json').write_text(json.dumps(rec, indent=1))
print('receipt written;', 'all identical' if ok else 'PROBLEM')
