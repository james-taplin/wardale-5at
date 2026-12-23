# 5AT Cab Probe 0.1.0 temporary diagnostic

This records evidence around the 5AT cab escape and cab-association faults. It
does not fix movement and is not a release dependency. No Harmony patches,
physics casts, movement corrections, input changes or collider changes are made.
It adds two ordered observation components and a read-only contact callback.

## Install and use

1. Close Derail Valley. Install `5AT Cab Probe 0.1.0.zip` through Unity Mod Manager
   as a separate mod. Enable it and start the game normally.
2. Enter the Wardale 5AT. No activation key or settings are needed. The probe
   records only while associated with PROTO5AT and for five seconds after leaving.
3. First reproduce the stationary driver-side front corner by the window and
   backhead. Note whether F4 closes, then step away in another direction. A loss
   of the reported car while still in the cab automatically marks a capture,
   even at rest. Parent attachment is recorded separately.
4. If testing at speed, keep the doors/windows as you normally would and note
   whether the escape followed a hitch. A loss of attachment at 80 km/h or above
   automatically marks a capture after at least half a second of stable cab
   attachment. An intentional exit can also produce a capture: the probe records
   a candidate loss and does not infer its cause.
5. Press **Ctrl Shift F9** immediately after any other suspicious event, or while
   the whistle remains partly open after releasing its key. Keep playing for
   at least **three seconds** so the post-event tail completes. If you have already
   fallen out, the manual key is available within the five-second scope tail.
6. The Player.log will announce the saved capture. Send the entire new
   `Mods\5ATCabProbe\Logs` folder together with Player.log and DVPerfProbe.log.
   Each capture has one metadata JSON and two compressed CSV files. Keep all
   three files together. The CSVs are gzip-compressed to limit disk use; no
   extraction is needed before sending them.

There is a 30 second cooldown and a maximum of six captures per game session.
The folder accepts at most 24 captures. Archive or remove old captures yourself
if that limit is reached; the probe never deletes evidence. Disable/remove this
temporary mod after the investigation. Do not package it with the locomotive.

## Evidence collected

- A bounded 8192 sample numeric ring at early Update and late LateUpdate, plus a
  bounded 2048 entry ring of real `OnControllerColliderHit` contacts. This gives
  about 68 seconds at 60 fps or 17 seconds at 240 fps before ring overwrite,
  including the 3 second post-event tail. It does not guarantee a fixed duration.
- Player/car/parent IDs, player and capsule state/velocity, actual current and
  latched walking axes, desired movement, ground ID, car transform/body and
  interior transform/body poses, `syncColliders`, native origin shift and frame
  delta. It preserves car tracking briefly after `PlayerManager.Car` becomes null.
  If a save loads with that association already missing, LastLoco is used only
  when the player's actual parent belongs to that exact 5AT interior; manual
  capture then remains available without scanning nearby locomotives.
- Both cab doors, rear door and two window sliders: transform/body/local poses,
  control values and closed-pose reference, body sleeping/kinematic state and
  solid collider state. Authored closed poses come from the registered external
  prefab when accessible; a fallback observed pose is explicitly labelled.
- Physical whistle value/hinge/spring target/sleeping state, Horn overrider ID,
  value and neutral-at-zero flag, actual HornIncremental axis/buttons and scroll
  state. Extra private scroll details and door/window/LOD/collider identities
  are read only once when a capture is dumped.
  Missing hinge/body/Horn references are retried on the cached whistle control
  for at most 30 early updates after binding, because native initialization can
  yield before constructing the joint. Presence flags and NaN fields identify
  missing components separately from a closed whistle.
- Dump-only contact collider tags, layer names and native walkable-layer/tag
  classification, with the resolved `CharacterReparentTarget` component ID,
  hierarchy path, train flag and target Transform ID/path. These identify which
  actual contact could retain or release the player's parent; they do not infer
  that a layer or missing target caused the fault.

The steady sample path performs no text formatting, disk writes, global scene
search or reflection. It uses preallocated numeric buffers. Reference searches
and private-field lookup occur only when binding a target car or making a dump.
Formatting and compressed disk writes run on a worker after the post-tail;
Unity object metadata is copied on the main thread first. That snapshot can
itself create a short diagnostic hitch after the event, identified by the dump.

Execution order is requested through Unity's `DefaultExecutionOrder` attributes
at -32000 for Update and +32000 for LateUpdate. This is not a player-loop hook and
does not establish absolute order against another mod with explicit earlier or
later order. Actual in-game overhead, native callback delivery and diagnostic
usefulness remain unmeasured until a live run. The included selftest validates
bounded ring storage, triggers, cooldown and output cap only.

Source and build outputs live separately in `Mods (code)\5ATCabProbe`. Only the
DLL, Info.json and this README belong in the installed diagnostic folder.
