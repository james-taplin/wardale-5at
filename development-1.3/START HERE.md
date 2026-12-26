# Wardale 5AT 1.3.0 source

This is the 1.2 source carried forward to 1.3. The 1.2 release itself is untouched in `../source-release-1.2`.

- **What was wrong and what was done:** `FAULT_LIST.md`
- **Where things stand:** the top entry of `../HANDOFF.md`
- **Where the numbers come from:** `MEASUREMENTS.md`
- **Build, test and draw:** `tools/w13.sh` (run it without arguments for a list). `Build.ps1` still works.
- **New shapes** come from `Model/*.py` and are placed by `UnityProject/Assets/Editor/W13Parts.cs`. **Paint** comes from `paint/` (order: `tools/w13.sh gear`, `paint/bake.sh`, `paint/adopt.py` for DVRT New, `paint/all.sh`; which piece wears which patch of the sheet is kept in `Model/patches.tsv`), **sound** from
  `audio/`, **catalogue pages** from `page/`. `Model/Wardale 5AT 1.2.blend` does not contain the 1.3 shapes.
- `W13_ONLY=Helper,Paints` (or `Helper,Drive`, or `Helper,Extras,Care`) before `tools/w13.sh rehearse` runs one part of the test, so parts can run side by side.

The rest of this page was written for 1.2 and still holds.

## Open the part you want to change

| Work | Starting point |
|---|---|
| Current model, cab, tender and all three LODs | `Model/Wardale 5AT 1.2.blend` — Blender 5.2.3 LTS |
| Complete vehicle configuration, animation, controls, collisions and physics | `UnityProject` — Unity **2019.4.40f1** |
| Open the assembled vehicle in Unity | **Wardale 5AT → Open assembled model** |
| Car identities, liveries, simulation, brakes, HUD, catalogue and paint definitions | **Wardale 5AT → Select car pack configuration**, then follow its Inspector references |
| Running gear and reverser animation curves and blend trees | `UnityProject/Assets/Wardale5AT/AnimationSource` |
| Parametric running gear design and original baked rig | `Model/Original running gear rig.blend`, `kin.py`, `design.py` and `Rig data` |
| The five built-in paints as Skin Manager reads them (engine and tender) | `ModData/BuiltinPaints` |
| Both optional 4K artwork liveries | `Painting/Optional Artwork 4K` |
| All embedded paint, detail, normal and AO maps | `Painting/Embedded maps` and `Painting/Texture index.json` |
| Shading and geometry AO | `UnityProject/Assets/Wardale5AT/Shaders` |
| Whistle, chuffs, fans, burner and buzzer audio originals | `UnityProject/Assets/Wardale5AT/Audio` |
| Burner state machine, electrical demand, paint loading and exhaust registration | `Runtime` — all three C# source files |
| Licence definition and installation metadata | `ModData/License` and `ModData/Info.json` |

The Unity assets are the complete editable 1.2 state, including changes made after the early Blender model. The current Blender file is a mesh/hierarchy editing snapshot of that state. Its materials are convenient Blender previews; Unity supplies the actual shaders, animation, controls and game configuration.

The separate original rig is retained for its authored running gear, keyframes and mathematical design. Its older body and cab are **not** the 1.2 vehicle. Do not replace the current model with a complete export of that reference rig.

## First build

Install Unity 2019.4.40f1 with Windows build support and an activated licence. Install a .NET SDK. Runtime compilation also requires your own Derail Valley installation, Unity Mod Manager and CCL; the validation environment used CCL 3.1.11. The matching CCL creation SDK is included in `UnityProject/Assets/CarCreator` with its notices. Unity resolves its pinned UGUI and TextMeshPro packages on first open.

Open `UnityProject`, allow imports to finish, inspect the assembled model, and close that source-copy Editor before a command-line build. From this source folder in PowerShell:

```powershell
.\Build.ps1 -UnityPath 'C:\Tools\Unity2019.4.40f1\Editor\Unity.exe' -GamePath 'D:\SteamLibrary\steamapps\common\Derail Valley'
```

Use your actual installation paths. The script compiles `Runtime/Build.ps1`, then builds the current saved prefab graph into a new `Build` subfolder. It does not install anything. The generated `Wardale 5AT` folder is the mod payload; test a rebuilt mod before distributing it. Native shader compilation includes the release's Standard AO keyword combinations and legacy single-pass VR build settings. Building those variants is not a VR hardware test.

See `Documentation/Editing.md` before changing meshes or UVs, and `Documentation/Validation.txt` for the checks performed on this source distribution.

## Scope and permissions

First-party code and authored assets follow the included Unlicense. CCL, Unity shader adaptations, CC0 audio sources and game assets retain their own notices. See `ThirdParty` and `ModData`.

Game assemblies, extracted game assets, the Unity Editor, Blender and installed third-party gameplay mods are not bundled. Native CCL material/mesh/sound grabbers obtain their stock resources from the player's game. The separate KSS brakes mod is a separate project and is not included here.

This package intentionally omits previous releases, development builds, caches, source mirrors, chat handovers, AI work notes, diagnostic recordings, review galleries and old one-off migrations. Saved current assets replace the old reconstruction chain; rebuilding does not depend on any private checkpoint folder.
