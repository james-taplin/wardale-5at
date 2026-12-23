from pathlib import Path
import json,shutil
R=Path(__file__).resolve().parents[2];F=Path('B:/GitHub repo/ccl_5AT/source-release-1.2/Wardale 5AT Source 1.2')
def write(name,text):
 p=F/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
write('START HERE.md','''# Wardale 5AT 1.2 — editable source

This is the source distribution for JimTaplin's Wardale 5AT 1.2 locomotive and tender. It is for editing, not installation through Unity Mod Manager.

## Open the part you want to change

| Work | Starting point |
|---|---|
| Current model, cab, tender and all three LODs | `Model/Wardale 5AT 1.2.blend` — Blender 5.2.3 LTS |
| Complete vehicle configuration, animation, controls, collisions and physics | `UnityProject` — Unity **2019.4.40f1** |
| Open the assembled vehicle in Unity | **Wardale 5AT → Open assembled model** |
| Car identities, liveries, simulation, brakes, HUD, catalogue and paint definitions | **Wardale 5AT → Select car pack configuration**, then follow its Inspector references |
| Running gear and reverser animation curves and blend trees | `UnityProject/Assets/Wardale5AT/AnimationSource` |
| Parametric running gear design and original baked rig | `Model/Original running gear rig.blend`, `kin.py`, `design.py` and `Rig data` |
| Both built-in 2K liveries and the runtime paint registration files | `ModData/BuiltinPaints` |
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
.\\Build.ps1 -UnityPath 'C:\\Tools\\Unity2019.4.40f1\\Editor\\Unity.exe' -GamePath 'D:\\SteamLibrary\\steamapps\\common\\Derail Valley'
```

Use your actual installation paths. The script compiles `Runtime/Build.ps1`, then builds the current saved prefab graph into a new `Build` subfolder. It does not install anything. The generated `Wardale 5AT` folder is the mod payload; test a rebuilt mod before distributing it. Native shader compilation includes the release's Standard AO keyword combinations and legacy single-pass VR build settings. Building those variants is not a VR hardware test.

See `Documentation/Editing.md` before changing meshes or UVs, and `Documentation/Validation.txt` for the checks performed on this source distribution.

## Scope and permissions

First-party code and authored assets follow the included Unlicense. CCL, Unity shader adaptations, CC0 audio sources and game assets retain their own notices. See `ThirdParty` and `ModData`.

Game assemblies, extracted game assets, the Unity Editor, Blender and installed third-party gameplay mods are not bundled. Native CCL material/mesh/sound grabbers obtain their stock resources from the player's game. The separate KSS brakes mod is a separate project and is not included here.

This package intentionally omits previous releases, development builds, caches, source mirrors, chat handovers, AI work notes, diagnostic recordings, review galleries and old one-off migrations. Saved current assets replace the old reconstruction chain; rebuilding does not depend on any private checkpoint folder.
''')
write('Documentation/Editing.md','''# Editing the 1.2 vehicle

## Unity is the integration source

The assembled scene contains prefab instances. Edit the referenced prefab assets, or apply the intended scene overrides back to their prefabs before building. The pack references prefab assets, not an arbitrary open scene. Keep the supplied `.meta` files so GUID references remain intact.

The `Content` folders are grouped by original asset identifier to distinguish different meshes/materials that share a display name. Those folder numbers are internal provenance, not new vehicle IDs.

Normal and exploded interiors/interactables are separate prefabs. Check the affected normal and exploded versions after changing a control or openable. There are three model LODs; altering LOD0 alone leaves the distant model unchanged. Editor checks refresh the supported CCL serialization before export, including destruction material groups and material renderer caches.

`PROTO5AT` and `PROTO5AT_tender` are the established vehicle identities. Preserve them for an update to this vehicle. For a separately installed fork, decide new pack/car/livery identities deliberately and update all trainset, licence, paint and runtime string references together. Runtime code currently targets this vehicle's existing IDs and port paths.

Stock optical parts, audio, hoses and other native references are supplied through ordinary CCL grabbers at import time. Keep their replacement names and intended transforms. A plain Blender or Unity authoring preview cannot substitute for those game resources.

## Mesh work in Blender

`Wardale 5AT 1.2.blend` uses metres, X right, Y forward, Z up. It retains separate objects, parenting, material slots, normals and paint UVs. LOD0 is visible initially; LOD1/LOD2 are separate collections. Configuration nodes are hidden as small empties. The tender is displayed in its assembled position, while native pivots and local transforms remain represented.

The Blender file is a static editing snapshot. The authoritative running gear/reverser curves and controllers remain editable in Unity. The original rig is supplied separately for the older parametric design and authored animation, with its image resources packed.

For an existing mesh, select the edited mesh objects in Blender and run `Model/export_mesh_edits.py` from the Text Editor. It creates a new `Mesh edits ...` folder beside the blend file. In Unity choose **Wardale 5AT → Import Blender mesh edits** and select `mesh-edits.json`. The importer updates existing mesh assets by GUID, preserving their prefab references. Shared mesh instances all receive the change. It does not transfer object transforms, controls, collision settings or animation; make those changes deliberately in Unity. New objects can use a normal FBX import and explicit prefab integration.

This mesh exchange is for triangle meshes with the supplied UV attributes. It recalculates tangents in Unity. Keep an unmodified copy and review the affected LODs, normals, collider references, paint and destruction state after import. Modifiers must be applied deliberately before export; the script exports the stored mesh, not an evaluated modifier stack.

## UV and PBR contract

Paint coordinates are Unity channel 0 / Blender `UV0`. The historical name “Layout2” refers to the paint layout version, not to Unity's UV1 channel. Do not globally repack these UVs if existing Skin Manager packs must stay compatible. Modify or project only the affected surfaces, preserving the rest.

Independent geometry AO uses Unity **channel 2** (the third UV set), with an extra third coordinate selecting the LOD component. The Blender `UV2` layer retains XY; the named `unity_uv2_zw` vertex attribute retains the extra coordinates. LOD0 selector 1 samples green, LOD1 selector 2 samples red, LOD2 selector 3 samples blue. The supplied exchange preserves these dimensions; an ordinary FBX round trip can drop the third coordinate.

AO maps are linear data with white exposed surfaces. The shipped materials retain Strong AO at strength 1.0. The custom shaders apply geometry AO to indirect light, preserve the native paint channels and keep HDR emission separate. `_UVSec` selects detail UVs; it is not an independent Standard AO selector. Public Standard paint AO remains the green channel on transformed UV0.

Topology or major position changes can invalidate AO. Bake fixed assemblies and independent moving/rigid groups separately, for each LOD in its intended environment, with sufficient chart density and mip-safe padding. Avoid frozen neighbour shadows on both sides of a moving joint. The 1.2 tender additions deliberately sample neutral white and have no new self/contact AO bake; that limitation is preserved here.

The native Texture2D `.asset` files preserve the exact compressed payloads and mip chains from the release. `Painting/Embedded maps` contains decoded top-level PNGs for editing and reference; `Texture index.json` maps them to the Unity assets, dimensions, formats and colour-space roles. Normal-map PNGs in that directory reflect Unity's packed runtime encoding and are not automatically conventional RGB normal maps. Use the existing built-in/optional skin normal sources or configure a new normal importer deliberately. Metallic/smoothness maps retain their alpha channel. Replacing a PNG outside Unity does not silently update a compressed Texture2D asset: explicitly import and assign the intended replacement with the correct colour space, format and mips.

Skin Manager uses the files under `ModData/BuiltinPaints`; CCL's ordinary built-in paints also reference the embedded material/texture assets. Update and test both routes when changing a built-in livery. Check doors, hatches and tender as well as the main shell. The optional 4K artwork pack remains a separate Skin Manager mod, with its original configuration and matching engine/tender textures in `Painting/Optional Artwork 4K`.

## Runtime and sound

`Wardale5ATPaints.cs` supplies the existing UMM entry point, delayed registration and optional Skin Manager paint loading. `Wardale5ATBurner.cs` defines the existing native-simulation burner component and its references, gating and electrical demand. `Wardale5ATAudio.cs` registers the exhaust banks against native DV playback. No game DLLs are included; the build script references your installed copies.

The editable WAVs retain the actual accepted audio sources. Importer `.meta` files preserve settings. Native DV still owns event timing, the steam pressure/flow controls, spatial playback and stock resources loaded by grabbers. Update the appropriate source clips, curves or runtime constants rather than adding a duplicate playback system. Sound provenance and CC0 terms are in `ModData/AUDIO_CREDITS.txt`.

Re-test cold start, failed ignition, fuel isolation, hot relight, fan/damper operation, battery depletion and dynamo charging after burner changes. Re-test whistle release and all intended input methods after control/audio changes. Review native CCL import, radio repaints with and without Skin Manager, destroyed states, collisions, service points, sounds, bogie motion and LOD transitions before releasing a modified build.
''')
write('ThirdParty/README.txt','''CCL authoring SDK: CCL.Creator.dll, CCL.Types.dll and DVLangHelper.Data.dll are the creation dependencies supplied with this project's working toolkit. CCL's MIT and JSONObject notices are included. Upstream: https://github.com/derail-valley-modding/custom-car-loader

The game, CCL importer/runtime, Unity Mod Manager and other installed mods are separate requirements. They are referenced from the contributor's own game installation when compiling runtime code. No Derail Valley managed assemblies or native-game comparison fixture is included.

Unity built-in shader adaptations retain their notices in the source and ModData/SHADER_NOTICES.txt. native-core-provenance.json records the upstream Unity 2019.4.40f1 include hashes and the AO change. These upstream works are not relicensed as first-party 5AT code.

Audio sources and CC0 attribution are in ModData/AUDIO_CREDITS.txt. The author's first-party permissions and Unlicense are included separately.
''')
provenance=json.loads((R/'reference/cp100_geometry_ao/shaders/native-core-provenance.json').read_text());provenance['source_editor']='Unity 2019.4.40f1 Editor/Data/CGIncludes'
write('ThirdParty/native-core-provenance.json',json.dumps(provenance,indent=2)+'\n')
# The release notice names this file without a path.
write('ModData/native-core-provenance.json',json.dumps(provenance,indent=2)+'\n')
write('.gitignore','**/Library/\n**/Temp/\n**/Logs/\n**/UserSettings/\n**/obj/\nRuntime/bin/\nBuild/\nModel/Exchange/\nModel/Mesh edits */\n__pycache__/\n*.pyc\n*.blend1\n*.blend2\n*.zip\n')
write('Documentation/Validation.txt','''WARDALE 5AT 1.2 SOURCE DISTRIBUTION
Prepared 30 October 2026

The source copy was built in Unity 2019.4.40f1 from its saved editable assets,
with the portable runtime build script and installed CCL 3.1.11 references.
The runtime DLL is byte-identical to release 1.2.

The original 1.2 release bundle used for comparison has SHA256
ce05a5e7861fa44bda92aede2d23fc7268f8d301d8ab180be2c724b5af2b5bd8

Native Unity comparison found zero position, normal or UV error across all
978 MeshFilter instances in the first standalone source rebuild. Native
sampling of the reverser animation at 201 times found zero position or
rotation difference. All 55 audio source originals match native sample counts,
channels and rates. Complete texture payloads/mips and runtime readability
flags were compared against the released assets.

The source graph retains all 2332 GameObjects, 1220 CCL behaviours, controls,
colliders, simulation connections, two animation controllers, ten animation
clips and both vehicle identities. Saving/export refreshes supported CCL
renderer caches; the main MaterialSet cache now includes four additional
existing renderer entries found by its normal validation. Internal asset IDs,
some mesh filename spellings, animation compiler tables and shaders can differ
on rebuild. The result is not claimed to be a byte-identical release bundle.

Blender's current-model file contains 1829 normal-state scene objects and
680 mesh datablocks, with native hierarchy, three LODs and UV attributes.
The additional destruction/configuration data remains in Unity prefabs.
Blender material previews do not reproduce the full DV shader/rendering path.

These are static source/build/import checks. The rebuilt source copy was not
installed or driven in-game. Continuous motion, radio repaint persistence,
weather, VR hardware, audio listening and performance acceptance still require
normal game testing after modification. Existing source notices and the 1.2
neutral-AO limitation on new tender details are retained.
''')
print('Contributor documentation written')
