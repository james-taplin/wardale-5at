# Wardale 5AT 0.2.2

The current richer blue and heavily weathered black 4K artwork is now built into native CCL engine/tender variants named Wardale New and DVRT. Both complete finishes include albedo, metallic/smoothness and normal maps at 4096x4096. Existing Wardale New IDs are preserved; the black IDs append _DVRT. Each engine's trainset selects the matching tender. All renderers, LODs and native paint-set originals follow the selected variant. These are native vehicle variants, not new paint-can theme registrations.

The separate Skin Manager pack is unchanged, including source copies, names and metadata. Colour/normal bytes match the current installed skins. Native metallic imports use the verified matching linear authoring masters with identical smoothness, avoiding Skin Manager delivery gamma compensation in a linear data map. Texture provenance is recorded at textures/base_liveries/provenance.json.

All unique 0.2.1 mesh/UV datasets, animation clips, native simulation definitions and non-exterior texture data are retained. Cab art/instruments/native donor oilcups and info boards remain protected. No suspension or heat change is part of this release.

Wardale Brakes 0.1.1 is installed separately, targeting only the existing engine/tender parent types. A smoothstep blend over 55–65 km/h scales cached native braking force from factor 1 to 13.6/5.5 = 2.472727, using actual body speed in either direction. Air-brake controls, pressure, fade and wheel slide remain native. Heat remains unchanged by explicit request. Disable restores base force immediately and removes the helper patch; re-enable does not compound it. 27 checks pass using actual installed game, UMM and Harmony assemblies. The old reviewed 100 km/h drive did not have the helper.

Validation: 1,329 build gates, 32 catalogue reload checks, 71 native variant/paint/4K/LOD checks and 27 native brake tests; export/source regression audit is release-validation.json. New appearance and high-speed stopping behavior remain subject to driving acceptance. Truck smoothing belongs to its other session and is not modified here.

Release: build_out/release022_base_liveries_final/Wardale 5AT. Bundle SHA256: de8033ab29efdb8bb084ee309920940cd67b85fa6a6520afc626cf52c1a91a88. Sealed manifest and installation receipt in the parent folder. Guarded deployment replaces the verified installed 0.2.1 pack only after a verified backup; nine replacement hashes and unchanged skin files are checked. Saves are untouched.
