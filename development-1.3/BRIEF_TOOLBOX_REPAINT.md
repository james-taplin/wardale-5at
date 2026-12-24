# Brief for Dad's Toolbox: loaded doors and controls keep the old paint

24 December 2026. Written from the Wardale 5AT session. Nothing in Toolbox, Skin Manager or the 5AT was changed for it.

## What goes wrong

Stand beside a CCL locomotive and use the sand can, or pick Primer on the radio. The body changes. The doors and outside controls stay in the old colour until you walk away far enough for them to unload and come back. Going from Primer to any other paint or skin fails the same way.

## Why the Toolbox fix does not help

**Toolbox has no code for this case.** Its three skin fixes do other jobs:

- **Skin damage** (`src/SkinDamageFix.cs`) stops Skin Manager repainting an exploded vehicle. For a healthy one it returns true and Skin Manager carries on as before.
- **Skin registration** (`src/SkinRegistrationFix.cs`) makes sure skins packed inside a vehicle mod get loaded. It also ignores any mod that has its own `EntryMethod`. The 5AT is the only installed CCL vehicle pack with skins inside it, and it has one, so this fix currently acts on none of them.
- **Automatic primer** (`src/AutomaticPrimerFix.cs`) only affects which paint a new vehicle gets.

## The cause, in Skin Manager 4.4.1

1. When a cab or a set of doors loads, `TrainCarPatches.BeforeInitializePaint` destroys its `TrainCarPaint` parts. Those hold the only list of which surfaces take which material.
2. The first paint still works, because the parts last until the end of that frame.
3. On a later repaint, `TrainCarPaintPatches.ApplyAllCCLSubstitutions` finds `paintCabExterior`, `paintCabInterior`, `paintEIExterior` and `paintEIInterior` gone and skips them. Only the body gets its new material.
4. Skin Manager then lays textures on the loaded parts, looking each material up **by name** in `CarMaterialData`. That list is made from the vehicle's original materials. A replacement material with a name of its own is not in it, so the surface is left alone.

Step 4 is why it looks random. The 5AT's DVRT and DVRT New materials share the original's name, so they update. Its Primer materials are called `SOL_Sandblasted_engine` and `SOL_Sandblasted_tender`, so anything going to or from Primer sticks.

## Measured

Offline, using the installed game code, Skin Manager and Toolbox DLLs on the 5AT with its doors and cab loaded. The yardstick is the same vehicle loaded fresh in the new paint.

| Repaint | Loaded parts | Skin Manager alone | With Toolbox | With the lists kept |
|---|---|---|---|---|
| Any change to or from Primer | Engine doors and controls | 12 of 36 wrong | 12 of 36 wrong | 0 |
| Any change to or from Primer | Tender doors and controls | 21 of 21 wrong | 21 of 21 wrong | 0 |
| DVRT New and two texture skins, in any order | Engine and tender | 0 | 0 | 0 |

The body was right every time. The 5AT's cab interior was too, because its Primer material keeps the original's name. Another pack's cab could stick.

## Why Toolbox's own tests pass

`RepaintPanels` in `tests/UnityFixture/Assets/Editor/NativeSkinRegistrationChecks.cs` builds a panel from the vehicle's original material and calls the texture step directly. It never repaints through `ReapplyThemes` after the paint parts are gone, and never uses a replacement material with a different name.

## What a fix needs to do

Keep each loaded part's lists before they are lost, then use them on every repaint. The "lists kept" column does this. The Fell 10100 already has a working version for itself only: `OnPartLoaded`, `OnRepaint` and `Coat` in `CCL_FELL/Session 20 Rebuild/runtime/FellPaint.cs`.

- Copy the lists in a prefix on `TrainCar.InitializeObjectPaint`, for anything other than the car body.
- Swap the materials in a prefix on `ReapplyThemes`, before Skin Manager lays its textures.
- Cover `loadedInterior`, `loadedExternalInteractables` and `loadedDummyExternalInteractables`, and match inside and outside paint separately.
- Check `isExploded` in the new prefix itself. Do not count on the skin damage fix to stop it.
- Forget lists whose part has been unloaded.
- The Fell will then be painted twice with the same result, which is harmless.

## Done when

- A new test loads a part, removes its paint parts, repaints to and from a material with a different name, and fails on today's DLL.
- The same test passes with the fix, and the scorched look of an exploded vehicle still survives a repaint.
- James sees doors and controls change at once in the game.

## Not checked

- None of this was run in the game.
- Only the 5AT was measured. From the code, any CCL pack whose replacement materials have their own names is affected. The game's own locomotives should not be, because Skin Manager changes their textures without swapping materials.
- Versions: Skin Manager 4.4.1, CCL 3.1.12, Toolbox DLL installed 19 December 2026. The damage and registration fixes are the same in Toolbox's current source (`4a1a96e`).
