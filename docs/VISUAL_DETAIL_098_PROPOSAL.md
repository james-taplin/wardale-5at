# 0.9.8 visual refinement — study and production record

Current status 18 October: James requested the complete release ZIP and local
installation. The V3 study below is now integrated by Proto5ATVisualFinish098.cs
in the combined build_out/release098 candidate. Production renders are in
build_out/release098/checks. HANDOFF checkpoint 82 and its installation receipt
record deployment. Earlier review stages below describe the study history.

## Scope

- Blend the stack base into the smokebox and ease the dome/heater casing feet.
  Preserve the stack openings, neck and lip, dome crowns, working geometry,
  running gear, controls, colliders and the overall semi-streamlined outline.
- Refine close-range paint texture without moving or repacking existing UVs.
- Large painted cladding may reuse the boiler's existing paint/UV system.
  Small pipes and partly concealed machinery use dedicated material finishes,
  without new atlas allocation. This distinction follows James's clarification.
- Keep detail sparse. Six near-flush service-fixing heads on the existing heater
  casing are a plausible interpretation, not documented 5AT manufacturing detail.
  No new pipes, mechanisms or access panels are part of this study.

## References and interpretation

The user-provided Robin Barnes painting is the form reference, held locally at
`reference/painting.jpg`. Wardale's documented proposal is the engineering basis;
the project did not leave complete manufacturing detail for these cosmetic choices.

- [Wardale's York paper](https://advanced-steam.org/wp-content/uploads/2017/07/Dave_Wardale_York_paper.pdf),
  sections 7.6, 12 and 18.5: deliberate semi-streamlining, insulated cylinder
  clothing and chimney/deflector considerations. Refine the joins while retaining
  the established upper stack and its function.
- [FDC 1.1](https://advanced-steam.org/wp-content/uploads/2017/06/FDC.1.1.pdf),
  item 26: semi-streamlining for aesthetic reasons.
- [5AT detail-design status](https://advanced-steam.org/5at/engineering-2/detail-design/):
  fundamental calculations were a basis for later detailed component design.
- [Tornado construction record](https://www.a1steam.com/tornado/about-tornado/the-build/the-building-of-tornado):
  separate dome casing, fitted cladding sheets over insulation, chimney/liner
  assembly and cab-to-boiler fitting. Precedent for subtle removable casing detail.
- [Tornado maintenance close-ups](https://www.a1steam.com/a1news/early-march-overhaul-update):
  real fittings and access requirements, rather than invented external machinery.
- [DLM modern steam](https://dlm-ag.ch/wp-content/uploads/2020/10/2020-10-07_Modern-Steam-Traction-homepage.pdf):
  clean light-oil equipment, insulation and modern construction. The proposed
  finish avoids blanket rust, soot, leaks and oversized surface texture.

## Review implementation

`unity_src/Editor/Proto5ATCasingBlend098.cs` operates only on supplied scene
instances. It clones six targeted meshes and retains existing UV coordinates,
material slots and transforms. Stack/heater topology is unchanged; the lower
stack rings and heater feet are eased with coherent normals. The dome island
alone is rebuilt with a continuous cap and tangent skirt, replacing 566 original
LOD0 triangles with 2,496; lower LODs use 1,080 and 456 triangles. New vertices
borrow barycentric UVs within the original dome's existing charts, without atlas
repacking. Existing vertex UV0..7 values stay exact, and non-dome triangle order
is retained. The two internal stack bores are protected. All LODs are selected,
including the native-state LOD0 partition children in the exported model.

`unity_src/Editor/Proto5ATSurfaceDetail098.cs` uses existing native Standard detail
inputs for large painted surfaces. This reuses their existing UV coordinates;
it is not falsely described as UV-independent. Albedo, metallic/smoothness,
base-normal and class-mask references stay intact. Small separately named
compressor/feed-pump, generator/conduit and charge-mount hardware use temporary
textureless Standard painted-steel materials. The merged boiler-fittings mesh
is excluded from that wholesale material override.

`unity_src/Editor/Proto5ATDetailReview098.cs` reads the exact current bundle,
instantiates only normal body/interior/external parts and captures identical
camera/light views before and after. The six 8.6 mm fixing heads use one small
mesh and two dedicated materials (satin metal and scoring) with no UVs: 300
triangles in total. Clay views expose form
without livery or normal-map shading. The review never saves prefabs or builds
an asset bundle. Earlier failed captures are retained as investigation records.

`tools/compose_detail098_review.py` labels and arranges the actual Unity renders;
it does not paint over, retouch or substitute generated imagery. Review images
and the exact scope/preservation report are under `renders/detail098/review_v3/`.
These are studio model renders, not in-game screenshots or rain/damage tests.

The first review's pinched heater feet and woven paint detail were rejected.
V2 resolved those but left a dome end crease. V3 replaces that dome surface;
painted and plain-clay views show a continuous lower fillet. Six labelled review
sheets cover form, finish, overview, overall clay, small machinery and close dome
clay. The broader, rounder dome foot is a styling choice awaiting James's verdict.
The final Unity review exits successfully and verifies source bundle bytes unchanged.

## Production integration after visual review

Do not regenerate the base Blender/FBX to implement this pass. Later model polish
lives in Unity, and the UV2 lookup keys contain the original vertex positions.
Apply geometry refinement **after ApplyUvLayout2**, using the existing deflector
refinement pattern and before native-state partitioning. The existing UV map
must not be rebuilt or silently replaced.

Import any accepted material tiles through the established Standard detail
import path. Register the fixed small-hardware materials with the existing
native destruction-material setup and exclude them from paintable cladding.
Preserve native rain, repainting, burnt/sand appearances and all LODs. Do not
replace the exterior shader or add runtime code/dependencies for this treatment.

Before a final build, check exact allowed geometry/material changes, protected
UVs and physics/audio/control data, all LODs, paint swaps and damage material
references. Live wetness, game lighting, damage and visual quality still need
acceptance. Earlier checks of the installed build do not certify this proposal.
