# Editing the 1.2 vehicle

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
