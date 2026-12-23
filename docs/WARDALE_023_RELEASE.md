# Wardale 5AT 0.2.3 — labels and vehicle names

10 October 2026. Release: `build_out/release023_nose_labels_names`. Bundle SHA256 `1709773e6e4ff1369da39c2ee6de9fd99b23412789ae93b4c2d659ce3e21ad36`.

0.2.3 corrects the native radio/selection names to Wardale 5AT and Wardale 5AT Tender; black variants add (DVRT). AIR ON, DYNO ON and LUBE ON use an independent depth-tested, back-face-culled text material. The exported labels remain readable from the crew side, vanish from behind and are blocked by opaque surfaces. All meshes, UVs, normals, tangents, texture data, animations and native simulation definitions match sealed 0.2.2. Follow-up, 11 October 2026: James reports that the yellow nose line disappeared in different light. Together with smooth isolated renders at all LODs, this supports a lighting/shadow explanation. No nose mesh or texture correction is needed on the current evidence; the exact shadow source was not established.

## Validation

Build 1,329/0; exported catalogue 32/0; native variant/paint/4K/LOD reload 71/0; radio/front/back/occlusion/font checks 26/0; export/source regression audit 85/0.
All unique mesh, UV, normal, tangent and texture datasets match sealed 0.2.2. Existing native definitions, animations and protected materials are unchanged; one dedicated text material is added. The blue names are Wardale 5AT and Wardale 5AT Tender; black names append (DVRT). Persistent IDs and trainset pairings are unchanged.

The nose investigation renders the original bundle with full maps, no normals, albedo only and plain geometry under two light/view setups. All three exported detail levels render smoothly. A diagnostic shed roof casts a sharp boundary across the nose. That supports a shadow hypothesis, not proof of the photographed condition. No blanket shadow suppression or speculative mesh edit is made.

## Installation and ownership

Guarded deployment verifies the sealed nine-file candidate, passing audit and installed 0.2.2 receipt, creates and verifies its backup, then replaces only those nine files with rollback on error. See installation_receipt.json and package-receipt.json.
Two source skin packages and both installed helper directories match the pre-pass inventory. The old installed 5AT_Exterior_Liveries_4K directory was already absent before this pass and is not recreated. Its separate session owns skin deployment. Truck smoothing and Wardale brake force/heat are untouched.

Radio naming and cab occlusion still require confirmation after launch. Follow-up on 11 October: James reports that the nose line disappeared in different light, supporting the shadow explanation. No nose surface change was needed on this evidence. The sealed 10 October release evidence remains unchanged.
