# Native moving buffers — 0.9.8

The locomotive front and tender rear use the CCL car template's Buffer07 pads
and fixed housings. The internal locomotive–tender drawbar is unchanged.
No runtime code, physics tuning, dependency or UV repack is required.

## Cause and supported correction

The previous build selected `BufferType.Custom`, but disabled the template pad
renderers. Installed CCL already moved those invisible pads into its native
buffer controller. The visible grey assemblies were separate, rigid geometry
baked into `chassis_R` and `tender_body`.

Keep `BufferType.Custom` (10000). Restore the two exposed template pads and their
fixed housings, translated from the template rig to the existing 5AT rig position.
CCL's `BufferProcessor.SetupCustomBuffers` transplants the pads and assigns the
native anchors. `TrainBufferController` then gives each pad axial compression
and rebound; angled contact produces different left/right travel. Native DV
does not rotate the pad heads. No artificial swivel has been added.

The existing buffer faces and coupling planes are retained. Template pad faces
land within approximately 1.5 mm of those planes. The native anchor stroke is
0.30 m. The creator and game retain responsibility for contact/force behaviour.

## Geometry and preservation

`Proto5ATBufferGeometry098.cs` removes only the disconnected, baked buffer
islands from indexed triangles after UV2, at all three LODs. It retains every
vertex, UV channel, normal, tangent, material slot and unrelated triangle order.
The unused vertices remain deliberately, preserving the existing paint maps.

Removed visual triangles: locomotive 1000/246/108 at LOD0/1/2; tender 640 at
each LOD. Both tender `mc_tender_body` collision copies lose the same 640 buffer
triangles each. Their own geometry, transforms and collider settings are used;
they are not replaced by render meshes. Surrounding locomotive fairing collision
is retained. Gadgets are generated after this cleanup.

`Proto5ATBuffers098.cs` persists those meshes and restores template hardware
before native destruction-material partitioning. The existing native appearance
filter retains the real custom pads and excludes consumed preview objects.
The new housings join the normal scorch/repair material table.

## Validation and release boundary

Current combined release candidate: `build_out/release098/`.
Current checks and matched Unity renders: `build_out/release098/checks/`.
The buffer-only precursor remains `build_out/test098_moving_buffers/`.
The source handover records exact results and current installation status.

Current combined results: Unity authoring 1,891/0; native motion 33/0; scoped CCL/native
damage lifecycle 5,844/0; finish preservation 814/0, following the buffer-only
preservation audit 154/0. Build-tool warnings
are zero. These counts are separate evidence scopes, not a full game test.

The motion fixture executes the installed native controller against controlled
real scanner components: separated rest, straight compression, angled unequal
compression, travel clamp and loss-of-contact rebound at both ends. Rendered
compression pictures are illustrative authoring poses, not game captures.

The Editor creator library and installed CCL 3.1.11 differ: the installed global
mapper expects `CarCouplerFeeder`, absent from the Editor library. The first
full-mapper lifecycle attempt is retained as failed fixture evidence. The bounded
buffer lifecycle path uses existing explicit native explosion-handler assignment,
then executes actual CCL buffer/plate processing and native damage/repair methods.
It does not certify global CCL mapping or full game bootstrap. No production
workaround or library upgrade was introduced to make the fixture pass.

Before release, check gentle coupling/uncoupling on straight and curved track,
clearance at both buffers, damage/repair and save/reload in Derail Valley.
Do not ram rolling stock to validate visual buffer movement.

James lifted the ZIP hold and requested packaging and installation. The combined
0.9.8 candidate includes these buffers and the V3 casing/material finish. See
HANDOFF checkpoint 82 and release098 receipts for current archive/install hashes.
