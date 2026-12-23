# Wardale 5AT 1.2.1 — staged changes only

Status: **staged source only.** Not compiled in Unity, not built, not packaged,
not installed, not published, not VR-tested. `source-release-1.2` is unchanged.

Overlay: paths mirror `source-release-1.2/Wardale 5AT Source 1.2/`. Copy these
files over a working copy of the 1.2 source to apply.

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
