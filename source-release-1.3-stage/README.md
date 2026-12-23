# Wardale 5AT 1.3 — staged changes only

Status: **staged source only.** Not compiled in Unity, not built, not packaged,
not installed, not published, not VR-tested. `source-release-1.2` is unchanged.

Build on hold for further changes. Apply Runtime, ModData and UnityProject
over a working copy of `source-release-1.2/Wardale 5AT Source 1.2/` when ready.
This overlay includes the earlier 1.2.1 VR stage. UMM and CCL versions are 1.3.

## Steam firing after electrical failure (13 December 2026)

An established main flame can continue when MAIN opens or the battery runs
flat. Electric starting and fan drive stop. Oil, steam atomisation, actual
airflow, combustion, water and damage checks still apply. Loss of fan airflow
can still put the fire out. Use the tender fuel master to isolate both burners.
This change does not address battery drain or prevent breaker trips.

Isolated BurnerLogic checks passed against 1.2 and 1.3 with version-specific
expectations (18 cases each). The checks used in-memory C# and synthetic inputs.
They covered MAIN, AUX, empty charge, overlapping starter and main, restore,
unproved and cold starts, and loss of individual firing conditions.
No native simulation graph or game test yet.

After a future build James should check MAIN off after stable handover with
adequate independent draught, fan rundown, fuel shutoff and no automatic
relight on power restoration. Repeat with the starter still running after
main firing is established.

## Change: VR single-pass stereo support for three hand-written shaders (21 Nov 2026)

Symptom reported: ghosting in the headset. These three vertex/fragment shaders
had no stereo/instancing macros, unlike `5ATStandardCoreAO.cginc`, which already
has them. Added the standard Unity 2019.4 built-in pipeline macros
(`multi_compile_instancing`, `UNITY_VERTEX_INPUT_INSTANCE_ID`,
`UNITY_VERTEX_OUTPUT_STEREO`, `UNITY_SETUP_INSTANCE_ID`,
`UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO`). Shading maths is unchanged.

| File | SHA-256 |
|---|---|
| UnityProject/Assets/Wardale5AT/Shaders/5ATFireWindow.shader | 01f746f5ccf3286cc22b05655c5a2ba312c270c346670c4c0b81f9a6a61f0722 |
| UnityProject/Assets/Wardale5AT/Shaders/5ATStarterFlameGlow.shader | 3a2079d3066397619f7edf4aac450d709de632103396345d2efd49b6e50ee9e0 |
| UnityProject/Assets/Wardale5AT/Shaders/DepthTestedLabel.shader | d4e0fb0ba67839f23c08af752ee90c4342ef3610adc4228558870219620330d6 |

`.meta` files are copied unchanged (same GUIDs), so material references hold.

Remaining before release: Unity compile check, bundle rebuild, James's VR test.
Not addressed here: the injector and licence reports, which need in-game checks first.
