# Wardale 5AT 0.2.1

Both operator seats and supports are removed at all LODs to clear the handbrake and switch panel. Pole seats are deferred. The cylinder-cock lever gains a fixed dark base enclosure.

The reverser reach rod previously flipped because its original angle crossed +180/-180 and FBX baked the intermediate rotation. The builder now extracts 51 original authoring keys and writes continuous quaternion curves, retaining positions and wheel clips. F4 uses native 0–100% regulator opening and −100–100% reverser travel. Positive travel has no explicit plus sign. These are control percentages; actual steam admission remains approximately 5–75%.

Textures/formats/color spaces, material settings, simulation definitions, persistent IDs and skins 1.0.1 compare unchanged with 0.2.0. Power, base braking, 120 C feedwater, batteries and crash tuning are retained. Only three joined fittings mesh datasets and the reverser clip change; enclosure reuses primitive geometry. No runtime DLL is added to the car pack.

Validation: build 1,329/0; catalogue 32/0; native HUD/gameplay 71/0; cab/fuel 87/0; motion/seats/enclosure 6/0; export/source audit 60/0. Motion sampling covers 2,001 positions and all 51 original key rotations. Baseline worst adjacent rotation was about 9 degrees, corrected about 0.001 degrees per sample. In-game alignment and clearances still need inspection.

James reported 100 km/h with six passenger cars and convincing crash behavior on 0.2.0. Player-prev records derailment from track stress at 83.66508 km/h, but lacks a braking trace. Wardale_Brakes was absent. See reference/cp43_brake_review/FINDINGS.md.

Optional global locomotive/tender bogie interpolation was initially compiled separately and left uninstalled with the 0.2.1 release. Subsequently, James requested the rerail fix and installation on 10 October 2026: version 0.1.1 is installed, with all three package hashes verified. It adds a postfix after native RerailInitialize clears HasDerailed; 10 managed lifecycle checks pass. Live startup and moving-train acceptance remain pending. See tools/bogie_interpolation/README.md for the hypothesis and A/B drive, and build_out/optional_bogie_interpolation/installation_receipt.json for this later installation. The sealed 5AT 0.2.1 receipt remains historical evidence of the separate asset-pack installation.

Release: build_out/release021_cab_motion/Wardale 5AT. Installer: tools/InstallCabMotion021.ps1. Check installation_receipt.json for deployment and backup evidence. Installation requires the closed game and verified 0.2.0 baseline, backs up nine files, verifies nine replacements and checks exterior skins unchanged. Saves are not edited. Do not install duplicate IDs.
