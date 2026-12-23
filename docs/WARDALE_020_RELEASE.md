# Wardale 5AT 0.2.0

Historical release note: 0.2.0 was installed at checkpoint 42, replacing 0.1.28 with a verified backup. Check HANDOFF.md for the current release. The original staging evidence below belongs to checkpoint 41. Do not install both versions together: both deliberately retain the
same pack, vehicle and livery IDs.

## Included changes

- In-game engine name: **Wardale 5AT**.
- In-game tender name: **Wardale 5AT Tender**.
- Two native CCL vehicle catalogue pages, attached directly to the corresponding
  engine and tender variants. The consist labels are 1/2 and 2/2.
- Abstracted power/supply diagrams use vanilla CCL technology icons and wheel
  groups: engine 4-6-0, with three powered axles and a pivoting leading bogie;
  tender two unpowered two-axle bogies. Engine rear and tender front use a drawbar.
- Capacities and base masses reflect the serialized mod. Dimensions use coupling
  planes for operational length and model meshes for width and height.
- Claude's pending 0.1.29 feedwater change is included: 120 C instead of 105 C,
  a small exhaust-heat credit. No water recovery is simulated. No further power,
  adhesion, braking, damage, battery or fuel tuning was introduced here.

Hauling limits, purchase price and performance scores have not been established
by driving trials. The pages hide load/price fields and leave the score bars
unrated. The real 5AT remained an unbuilt design; the catalogue explicitly labels
this as a proposed design/game adaptation.

## How the catalogue is packaged

Each CCL `CustomCarVariant.CatalogPage` references a `CatalogPage` ScriptableObject.
Its `DiagramLayout` points to a prefab containing native `BogieLayout` and
`TechnologyIcon` components. The page contains dimensions, roles, consist label,
technology entries and localized page name. Technology text is registered in the
pack's `ExtraTranslations` asset. All those assets and their references are
exported into **ccl_bundle** with the existing car pack. CCL reconstructs the
pages using the game's catalogue layout when importing the vehicles.

No full-page PNG/PDF, runtime DLL, separate catalogue mod or extra installation
step is required. The source authoring addition is
`unity_src/Editor/Proto5ATCatalogue.cs`; the normal build invokes it before export.
Its validation reopens the exported bundle and checks names, page references,
translation keys, diagram components and retained IDs.

## Installing later

1. Close Derail Valley.
2. Back up the entire installed `Mods/PROTO 5AT` folder outside `Mods`.
3. Replace that folder's contents with the contents of this release's
   `Wardale 5AT` folder. Keeping the installed folder name is fine: the mod's
   Info.json ID remains PROTO5AT. Remove the old files as part of replacement;
   do not create a second installed copy with the same ID.
4. Leave the separate `5AT_Exterior_Liveries_4K` skin package in place.
5. Start the game, confirm CCL loads both cars and check the catalogue names,
   two pages, icons, diagram and text. Spawn a fresh engine and tender to check
   coupling, resource supply, normal boiler operation, controls and lighting.
6. After a save backup, check an existing engine/tender and its skin assignment.

To roll back, close the game and restore the backed-up 0.1.28 folder contents.
The release itself does not modify saves or install the Wardale_Brakes companion.

## Acceptance limits

Validation completed: 1,329 build gates, 32 exported catalogue checks, 38 native
power checks, 87 native physics/thermal checks, 50 auxiliary checks and 70
firing/water checks; all passed (1,606 checks total).

The historical 17 t/h heat-balance test initially failed its old water-level
assumption after the 120 C change. The revised bench retains that workload and
accounts for actual safety-valve steam loss: 290.657 kg vented over 30 minutes,
with boiler water dropping from 5,000 to 4,709.314 kg. A second workload, derived
independently from the installed native steam tables, uses 17,487.45 kg/h steam
demand and matched feed. It ends at 21.905 bar absolute with 5,000 kg boiler water,
zero safety-valve loss, 8,743.722 kg feedwater used and unchanged 0.455333 L/s oil
consumption. This confirms the extra heat and mass balance; it does not credit
recovered water or raise the locomotive's traction power calibration.

Build and native simulation checks are recorded next to the staged package.
Those checks do not establish in-game rendering, driving, perceived cab sound,
save migration or crash behaviour. In-game acceptance remains necessary before
treating 0.2.0 as a gameplay-tested release.
