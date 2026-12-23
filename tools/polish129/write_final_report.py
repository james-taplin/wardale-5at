from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];P=R/'reference/cp129_polish';D=R/'build_out/polish129_ao_final'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
r=read(D/'candidate-receipt.json');cost=read(D/'final-costs.json');visual=read(P/'visual-final-review.json');viewer=read(P/'viewer_final/browser-validation.json');install=read(D/'installation-receipt.json')
assert visual['status']=='passed_static_visual_review' and viewer['status']=='passed' and install['status']=='installed_byte_verified'
checks=[('native_final_serialization','serialization-checks.json'),('native_final_controls','checks.json'),('native_final_contracts','native-contracts.json'),('native_final_repair','repair-contracts.json'),('native_final_optional','native-skin-review.json')]
for folder,file in checks:assert read(P/folder/file)['status']!='failed'
text=f'''# Wardale 5AT polish129 — installed private test

Installed the corrected polished candidate with fresh Strong AO (1.0). No release archive was created. The original request's installation exclusion was superseded by James's later explicit installation instruction. Seats, brackets and footrests remain absent: restoration is a separately reviewed change requested by James.

- Bundle: `{r['candidate']}`
- SHA256: `{r['candidate_sha256']}`
- CRC: `{r['candidate_crc']}`
- Installed: `{install['installed_bundle']}`
- Rollback: `{install['backup']}`
- Viewer: `B:/GitHub repo/ccl_5AT/reviews/5AT Interactive 3D Review/review129.html`
- [Matched native comparisons](comparisons.html), [as-built routing](routing-as-built.html), [original routing proposal](routing-overlay.html).

## Completed scope and retained construction

| Request | Result |
|---|---|
| I01 routing | Labelled proposal preceded modelling; as-built diagram records sources, destinations, support and concealed continuation. Routing is an engineering interpretation, not recovered prototype detail. |
| I02 fountain/valves | Fixed bonnet/gland, feet and compact connection details; accepted handwheel shapes, positions and capped manifold ends retained. |
| I03 water glasses | Paired upper/lower connections, drain bodies/unions and supported continuations. Rejected long exposed drain crossed COMP ON; both now turn behind backhead cladding below the glasses and continue concealed below floor. Controls and captions were not moved. |
| I04 oil/steam/ignition | Short supported service connections and protected entries to concealed equipment; no decorative loops. |
| I05 cabinet | Returns, latch, hinge pins, fixed duct/terminal detail and complete short connections; existing native door parent and switchgear preserved. |
| I06 seven levers | Selective grip/end and metal-junction refinement on the recovered visuals; no blanket bevel/weighted-normal pass. Operating geometry and grab envelopes retained. |
| I07 instruments | Near case/bezel silhouettes, restrained retention/fixings and readable lower-LOD representation. Artwork, needles and calibration unchanged. |
| I08 fuel/warnings | Modest pointer thickness, spindle cap and lens retention; native gauge and emission paths retained. |
| I09 switches/labels | Fixed mounting collars and restrained fixings; original knobs/captions/spacing retained. Corrected drain leaves COMP ON readable. |
| I10 liner | Restrained cover strips and attachment detail on accepted surfaces; no dimensional or layout change. |
| I11 floor | Threshold/access-cover treatment; accepted walking plane and material retained. No new footrests. |
| I12 seats | Deferred by explicit user decision to a separately reviewed restoration; no seat or bracket geometry introduced. |
| I13 doors/windows | Small attachment, latch/hinge, stop and drainage detail follows existing moving parents; native travel values preserved. |
| I14 rear door/hatch | Small attachment/trim detail; accepted glazing, aperture, headroom and moving structure retained. |
| I15 lamps | Seated/supporting hardware and short conduit/entry detail; native lighting and battery gating preserved. |
| I16 fire window | Retaining/fixing detail around the accepted sealed assembly; aperture, throat, glass and combustion treatment retained. |
| I17 extinguisher/toolbox | Retaining pin, strap buckle and nozzle-end refinement; toolbox latch/hinge/bracket fixings. Accepted body, hose route, lid and footprints retained. |
| I18 vestibule | Oil-master gland/pipe entry, handbrake-column collar/base and lamp conduit; cubby, ladder, gangway and passage retained. |
| E01 cleanup | Heater zero normals repaired; collapsed fairing faces removed; overlapping nose/swoosh skins replaced with coplanar paint patches preserving silhouette and UV0 paint identity. |
| E02 body assembly | Band closures, handrail feet, deflector pads, lamp/attachment and service retention details on the existing streamlined body. |
| E03 running gear | Bounded wheel-rim smoothing (within profile clearance), rod-cover fixings, brake-hanger pin retention and pullrod adjuster/locknuts. Existing crossheads, guides, springs, brakes and drains retained. |
| E04 tender | Open helical springs at near LODs, distant spring representation retained; real slotted louver blades on battery doors; ladder feet and axlebox covers. Existing filler and damper structures retained. |
| E05 connections | Supported entries and collars; existing native flexible/coupled equipment retained and articulation fixture checked. |
| E06 references | Current upper/lower guide arrangement is consistent with later Wardale alligator-guide discussion; clearance cutback retained. Official register lists tender end drawings, but retrieval failed; no invented end framing. |

## Import repair

CP127 removed eight locomotive charging-port references without changing explosion-material group lengths. CCL expected 413 targets but had 405. This predates Strong AO. Editor materialSwaps was also stale (408), so it was not used to regenerate the groups.

The repair reconstructs boundaries from the pinned pre-removal CP124 serialization and removes exactly the CP127 receipt IDs. The resulting flat list must equal all 405 current references in order. The counts-only pilot repaired the crash (405/405), but the native destruction check then exposed three CP124 black tread caps missing from the runtime list. These three existing registrations are copied from their proven editor group. Final serialization is 408/408: group 1 becomes 134 and group 24 becomes 0. All 405 surviving references retain their order; materials and geometry are untouched. The tender is unchanged. The native test invokes the installed `ModelProcessor.HandleCustomSerialization`, reproduces the original exception as a negative control, then validates repaired exported prefab roots. Unity Editor OnValidate otherwise rewrites these arrays to stale 408/408 values while loading; the fixture therefore restores raw exported fields from a hash-associated snapshot before calling CCL. This is a method-level validation, distinct from complete live startup.

## Validation and resource costs

Geometry was independently reloaded and checked for finite data, zero normals and collapsed faces. Face-orientation comparison found no newly opposed faces. The geometry-only stage changes 206 visual meshes; 9,743 other objects were byte exact. Final staging additionally changes explicit private AO maps/material bindings, visual mesh references, preload entries and the explosion target/count fields on one proxy. Its receipt records these exceptions; it does not claim every non-mesh object remains byte exact.

All twelve fresh AO chart regions derive from the corrected geometry hash. Coverage gates require no unbaked receiver area; bounded local repairs are separately recorded with CPU visibility calibration and preserve the original GPU outputs. Four existing private AO texture IDs are reused. Original source meshes/collider data and non-AO texture/paint streams are preserved through final AO staging; visual AO seam clones are explicitly recorded.

Native evidence covers built-in DVRT New and DVRT paints, optional liveries, clay, normal/fallback views, every LOD and mechanism samples; exported control travel, gauge zero/middle/full, MAIN switching, lamp disconnect/broadcast, articulation, repaint/wet/emission/AO contracts and native destruction/repair. Final visual review and browser checks are separate gates. Browser AO Off/Normal/Strong controls use the same final bake; default is Strong.

| Native normal LOD | Triangles before → after | Vertices submitted before → after | Renderers before → after | Materials before → after |
|---|---:|---:|---:|---:|
'''
for row in cost['native_lods']:
 a=row['baseline'];b=row['candidate'];text+=f"| {row['lod']} | {a['triangles']:,} → {b['triangles']:,} | {a['submittedVertices']:,} → {b['submittedVertices']:,} | {a['renderers']} → {b['renderers']} | {a['materials']} → {b['materials']} |\n"
text+='\nComplete serialized resource deltas (all states, retained source meshes and AO clones; not simultaneous draw cost):\n\n'
for k,v in cost['serialized']['delta'].items():text+=f'- {k}: {v:+,}\n'
text+='\n[Detailed cost report](../../build_out/polish129_ao_final/final-costs.json). No measured frame-time or VR performance claim.\n\n## Evidence and limits\n\n'
for folder,file in checks:text+=f'- [{folder}]({folder}/{file})\n'
text+='''- [Visual review](visual-final-review.json)
- [Browser validation](viewer_final/browser-validation.json)
- [Stage receipt](../../build_out/polish129_ao_final/candidate-receipt.json)
- [Installation receipt](../../build_out/polish129_ao_final/installation-receipt.json)

Static Editor checks exercise the native methods named above. They are not proof of a full live driving session, saved-vehicle migration, continuous-motion clearance, VR comfort or measured runtime performance. Retained distant approximations and pre-existing intentional internal/two-sided faces are not claimed as newly modelled fine detail. The inaccessible tender-end elevation remains a reference limitation. No new runtime DLL, shader architecture, control system or public release package was introduced.
'''
(P/'FINAL_REPORT.md').write_text(text,encoding='utf-8')
runtime=P/'runtime-startup-validation.json'
if runtime.exists():
 live=read(runtime);assert live['status']=='passed_live_CCL_startup_registration' and live['candidate_sha256']==r['candidate_sha256']
 text+='\nActual game startup also passed: both locomotive and tender were finalized and registered by CCL, with the previous explosion-import and unknown-livery errors absent. [Fresh runtime log evidence](runtime-startup-validation.json). This does not extend to a driving session or save migration.\n'
 (P/'FINAL_REPORT.md').write_text(text,encoding='utf-8')
print('Final report written with verified receipts')
