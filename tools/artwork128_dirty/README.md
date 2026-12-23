# Checkpoint128 dirty DVRT front restoration

The checkpoint124 front recipe replaced both dirty `DVRT_engine` donor charts
with RGB(49,48,44), constant metallic/smoothness and flat normals. It preserved
the dark palette but erased the original weathering, leaving a uniform olive
grey nose. `DVRT_New_engine` is a separate finish and is outside this repair.

`restore_dirty_front.py` stages from pinned checkpoint127. It restores actual
checkpoint114 dirty albedo and metallic/smoothness pixels inside the two
existing front donor UV footprints, with nearest own-core edge extension into
the existing four-pixel padding. It does not darken the fill or invent noise.
The original and current front donor normal maps are both flat, so the normal
stream and PNG are retained unchanged. No raised damage is added.

The native BC7 edit is limited to the two target texture streams and their
chart blocks/mips. Base blocks shared with unrelated geometry are retained;
the excluded pixels are padding only and do not remove any donor core pixels.
Every unrelated serialized object, texture stream, package file, AO map,
DVRT_New finish, mesh, UV, shader and runtime component is checked unchanged.
All non-target PNG pixels stay exact; source114 core pixels stay exact in the
matching dirty-engine PNGs. Native recompression is verified after reload.

Run with the existing Python environment, without launching Unity:

```powershell
& 'C:\Users\USER\Desktop\Derail Valley Mods\Claudes Place\.venv312\Scripts\python.exe' `
  'C:\Users\USER\Desktop\Derail Valley Mods\5AT\tools\artwork128_dirty\restore_dirty_front.py'
```

The default output is a fresh immutable
`build_out/artwork128_dvrt_dirty_front/Wardale 5AT` stage. The script refuses an
existing output; use `--out` for a separate reproduction. The adjacent
`texture-receipt.json` records hashes, native CRC, texture IDs, allowed byte
intervals, changed blocks and measured source/restored colour distributions.

Native visual approval remains required. This source tool does not install,
launch Unity, edit the viewer, or modify a release ZIP or the separate4K pack.
