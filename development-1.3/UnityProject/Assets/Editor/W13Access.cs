using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using CCL.Types;
using CCL.Types.Components;
using CCL.Types.Components.Controls;
using CCL.Types.Proxies;
using CCL.Types.Proxies.Controls;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

/// Getting on, off, about and hold of the 5AT, offline. The player walks and climbs by the game's own rules (class taken from the Fell 10100 checks).
/// W13_OUT: report file.  W13_MOD: a built mod folder to test instead of the project.  W13_ONLY: climb, cab, teleport or reach.
public static class W13Access
{
    static readonly StringBuilder log = new StringBuilder(); static int good, bad;
    static void Say(string s) => log.AppendLine(s); static string F(float v, int d = 2) => v.ToString("F" + d); static string F(Vector3 v) => v.ToString("F2");
    static void Test(bool ok, string what, string detail = "") { if (ok) good++; else bad++; Say((ok ? "pass  " : "FAIL  ") + what + (detail == "" ? "" : "   " + detail)); }
    static readonly int[] Solid = { 0, 3, 6, 7, 8, 9, 11 };   // what the player bumps into
    static float Heading(Vector3 d) => Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;

    class World : IDisposable
    {
        public readonly GameObject loco, tender, cab, doors, lids; public readonly GameObject[] parts; public readonly Collider[] all; readonly List<UnityEngine.Object> extra = new List<UnityEngine.Object>();
        public readonly Dictionary<Component, ControlSpecProxy> areas = new Dictionary<Component, ControlSpecProxy>();
        public World(Func<string, GameObject> get)
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); GameObject Put(string n, float z) { var g = UnityEngine.Object.Instantiate(get(n)); g.name = n; g.transform.SetPositionAndRotation(new Vector3(0, 0, z), Quaternion.identity); g.SetActive(true); return g; }
            loco = Put("PROTO5AT_template", 0); cab = Put("PROTO5AT_interior", 0); doors = Put("PROTO5AT_interactables", 0); tender = Put("PROTO5AT_tender_template", -9.8f); lids = Put("PROTO5AT_tender_interactables", -9.8f); parts = new[] { loco, cab, doors, tender, lids };
            foreach (var g in parts) foreach (var c in g.GetComponentsInChildren<MonoBehaviour>(true)) if (c is ICustomSerialized s) s.AfterImport();
            foreach (var body in new[] { loco, tender }) foreach (var (n, layer) in new[] { ("[collision]", 10), ("[walkable]", 11), ("[items]", 12), ("[camera dampening]", 16), ("[bogies]", 10) }) { var t = body.transform.Find("[colliders]/" + n); if (!t) continue; t.gameObject.SetActive(true); foreach (var x in t.GetComponentsInChildren<Transform>(true)) x.gameObject.layer = layer; }
            foreach (var g in new[] { cab, doors, lids }) { foreach (var t in g.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 13; foreach (var l in g.GetComponentsInChildren<InteriorNonStandardLayerProxy>(true)) foreach (var t in l.includeChildren ? l.GetComponentsInChildren<Transform>(true) : new[] { l.transform }) t.gameObject.layer = (int)l.Layer; }
            foreach (var c in Controls) if (c.nonVrStaticInteractionArea) { areas[c.nonVrStaticInteractionArea] = c; c.nonVrStaticInteractionArea.gameObject.SetActive(true); }
            all = parts.SelectMany(g => g.GetComponentsInChildren<Collider>(false)).Where(c => c.enabled).ToArray(); Physics.SyncTransforms();
        }
        public IEnumerable<ControlSpecProxy> Controls => new[] { cab, doors, lids }.SelectMany(g => g.GetComponentsInChildren<ControlSpecProxy>(true));
        public void Only(params int[] layers) { foreach (var c in all) if (c) c.enabled = layers.Contains(c.gameObject.layer); Physics.SyncTransforms(); }
        public GameObject Ground(float y) { var g = new GameObject("ground") { layer = 8 }; var b = g.AddComponent<BoxCollider>(); b.size = new Vector3(200, 1, 200); g.transform.position = new Vector3(0, y - .5f, 0); extra.Add(g); Physics.SyncTransforms(); return g; }
        public void Doors(float v) { foreach (var c in Controls.Where(c => c.name.StartsWith("Openable door_") || c.name.Contains("rear_door"))) Pose(c.gameObject, v); Physics.SyncTransforms(); }
        public void Dispose() { foreach (var o in extra.Concat(parts)) if (o) UnityEngine.Object.DestroyImmediate(o); }
    }
    static readonly Dictionary<int, Quaternion> rest = new Dictionary<int, Quaternion>();
    static void Pose(GameObject g, float v)
    {
        if (!rest.TryGetValue(g.GetInstanceID(), out var r)) rest[g.GetInstanceID()] = r = g.transform.localRotation; var l = g.GetComponent<LeverProxy>(); if (l) g.transform.localRotation = r * Quaternion.AngleAxis(Mathf.Lerp(l.jointLimitMin, l.jointLimitMax, l.invertDirection ? 1 - v : v), l.jointAxis);
    }

    /// <summary>The game's walking and climbing, step for step (CustomFirstPersonController), with the settings saved in the game's own player.</summary>
    class Walker : IDisposable
    {
        const float Slope = 75, Walk = 2, Run = 6, LadderSpeed = .5f, JumpSpeed = 6, Up = 2, Down = 3, Stick = 9, Step = .4f, Radius = .15f, Skin = .08f, Height = 1.62f; const int Ground = 0x911; static readonly Vector3 G = new Vector3(0, -9.81f, 0);
        public readonly Transform t; readonly CharacterController c; readonly BoxCollider touch; readonly BoxCollider[] ladders; readonly HashSet<BoxCollider> inside = new HashSet<BoxCollider>();
        public float yaw, pitch, fastest; public Vector2 input; public bool run, jump, climbing; public int grabs, drops; public string note = ""; Vector3 move, velocity; bool was, jumping; BoxCollider ladder; Transform jumpedFrom; float clock;
        public Walker(params GameObject[] w)
        {
            var g = new GameObject("player") { layer = 9 }; t = g.transform; c = g.AddComponent<CharacterController>(); c.radius = Radius; c.skinWidth = Skin; c.height = Height - 2 * Skin; c.center = new Vector3(0, Height / 2, 0); c.slopeLimit = Slope; c.stepOffset = Step; c.minMoveDistance = 1e-7f;
            var h = new GameObject("touch"); h.transform.SetParent(t, false); touch = h.AddComponent<BoxCollider>(); touch.isTrigger = true; touch.size = new Vector3(.32f, 1.64f, .32f); touch.center = new Vector3(0, .82f, 0); h.layer = 2;
            ladders = w.SelectMany(q => q.GetComponentsInChildren<BoxCollider>(true)).Where(b => b.GetComponent<Ladder>()).ToArray();
        }
        public bool Grounded => c.isGrounded; public Vector3 Look => Quaternion.Euler(pitch, yaw, 0) * Vector3.forward; public int Ladders => ladders.Length;
        public void Place(Vector3 at, float heading, float look = 0) { c.enabled = false; t.position = at; yaw = heading; pitch = look; t.rotation = Quaternion.Euler(0, yaw, 0); c.enabled = true; c.stepOffset = Step; move = velocity = Vector3.zero; was = jumping = climbing = jump = run = false; ladder = null; jumpedFrom = null; inside.Clear(); clock = 0; input = Vector2.zero; fastest = 0; grabs = drops = 0; Physics.SyncTransforms(); for (int i = 0; i < 20; i++) Frame(1 / 60f); fastest = 0; }
        void Shift(Vector3 d, float dt) { var p = t.position; c.Move(d); velocity = (t.position - p) / dt; }
        static float Map(float v, float a, float b, float x, float y) => Mathf.Lerp(x, y, Mathf.InverseLerp(a, b, v));

        public void Frame(float dt)
        {
            for (clock += dt; clock >= .02f; clock -= .02f) Touch(); t.rotation = Quaternion.Euler(0, yaw, 0);
            if (!was && c.isGrounded) { move.y = 0; jumping = false; jumpedFrom = null; } if (!c.isGrounded && !jumping && was) move.y = 0; was = c.isGrounded; float speed = run ? Run : Walk;
            var want = Vector3.ClampMagnitude(t.forward * input.y + t.right * input.x, 1); bool hit = Physics.SphereCast(t.position + Vector3.up * Radius, Radius, Vector3.down, out var h, Radius + Skin, Ground, QueryTriggerInteraction.Ignore); float slope = velocity.y > 0 && hit ? Vector3.Angle(Vector3.up, h.normal) : 0; if (slope > 0 && slope < 90) want *= Mathf.Cos(90 / Slope * slope * Mathf.Deg2Rad);
            move.x = want.x * speed; move.z = want.z * speed;
            if (c.isGrounded && was) move.y = Physics.Raycast(t.position, Vector3.down, c.height / 2 + Skin + c.stepOffset, Ground, QueryTriggerInteraction.Ignore) ? -Stick : G.y * dt * Down; else move += G * (velocity.y > 0 ? Up : Down) * dt;
            if (climbing) move.y = 0; if (climbing && ladder) Climb(dt); if (jump && !jumping) Jump(); jump = false; Shift(move * dt, dt); if (velocity.y < -fastest) fastest = -velocity.y;
        }
        void Jump() { if (climbing) { jumpedFrom = ladder.transform; Drop(); } else if (!c.isGrounded) return; move.y = JumpSpeed; jumping = true; }
        void Drop() { if (climbing) drops++; climbing = false; ladder = null; c.stepOffset = Step; }
        float End(float way) => (ladder.transform.TransformPoint(new Vector3(0, ladder.center.y + ladder.size.y * .5f * way, 0)) - t.position).y * way;
        void Climb(float dt)
        {
            if (move.sqrMagnitude <= 0) return; Vector3 into = ladder.transform.forward, up = ladder.transform.up; bool facing = Vector3.Dot(into, Look) > 0, towards = Vector3.Dot(into, move) > 0; float angle = Vector3.Angle(Look, Vector3.up), wish = (angle > 150 ? -1 : 1) * input.y, soft = Mathf.Clamp01(Mathf.Abs(angle - 150) / 15);
            float top = End(1), bottom = End(-1), near = Mathf.Min(top, bottom), go = 0, left = wish > 0 ? top : bottom, k1 = Map(near, .1f, 0, 1, 0), k2 = Map(top, .1f, 0, 1, 0); c.stepOffset = Mathf.Lerp(Step, .005f, k2);
            bool safe = c.isGrounded || Physics.OverlapSphere(t.position + Vector3.up * (Radius - .02f), Radius - .01f, Ground, QueryTriggerInteraction.Ignore).Length > 0;
            if (!(c.isGrounded & facing) || !(Vector3.Dot(move, into) < 0))
            {
                go = wish * dt * (run ? Run * .7f : Walk) * soft * LadderSpeed; if (go > 0) go = Mathf.Min(go, left);
                if (!safe) { if (left > 0) { float k = Mathf.Lerp(1, .3f, k1); move.x *= k; move.z *= k; if (!towards) { var v = Vector3.ProjectOnPlane(move, ladder.transform.right); v.y = 0; move -= v * k2; } } } else if (!towards) go = 0;
            }
            note = "go " + go.ToString("F4") + " move " + move.ToString("F2") + (safe ? " safe" : "") + (towards ? " towards" : "") + " step " + c.stepOffset.ToString("F3");
            var p = t.position; c.Move(up * go); if (t.position.y == p.y && safe && go < -.001f && End(1) >= .003f && End(1) <= Radius + Skin) { c.Move(-into * .2f * dt); c.Move(up * go); }
        }
        void Touch()
        {
            Physics.SyncTransforms(); foreach (var l in ladders)
            {
                bool now = Physics.ComputePenetration(touch, touch.transform.position - Vector3.up * .001f, touch.transform.rotation, l, l.transform.position, l.transform.rotation, out _, out _);   // areas that just touch still count
                if (now) { inside.Add(l); Stay(l); } else if (inside.Remove(l) && (ladder || climbing)) Drop();
            }
        }
        void Stay(BoxCollider l)
        {
            if (!(input.sqrMagnitude > 0) && !climbing && !jumping) return; if (jumpedFrom && l.transform == jumpedFrom && move.y > .5f) return;
            if (t.position.y < l.transform.position.y) { var m = move; m.y = 0; if (Vector3.Dot(m.normalized, l.transform.forward) < .9f) return; }
            bool had = climbing; ladder = l; climbing = Mathf.Abs(l.transform.up.y) >= .9848f; if (!had) { jumping = false; jumpedFrom = null; if (climbing) grabs++; }
        }
        public void Dispose() { if (t) UnityEngine.Object.DestroyImmediate(t.gameObject); }
    }

    // ------------------------------------------------------------------ ladders
    static bool Up(Walker p, Transform l, float low, float deck, float side, float turn, float look, float fps, bool run, out float time, out string why)
    {
        var into = l.forward; into.y = 0; var aim = Quaternion.Euler(0, turn, 0) * into; var mid = l.TransformPoint(l.GetComponent<BoxCollider>().center); var at = mid + l.right * side - aim * (low > 1 ? .45f : .9f); at.y = low + .02f; p.Place(at, Heading(aim), look); p.input = new Vector2(0, 1); p.run = run; float high = 0; bool done = false; var last = 0f; float shake = 0;
        for (time = 0; time < 9 && !done; time += 1 / fps) { p.Frame(1 / fps); high = Mathf.Max(high, p.t.position.y); shake = Mathf.Max(shake, last - p.t.position.y); last = p.t.position.y; float inward = Vector3.Dot(p.t.position - mid, into); done = p.t.position.y > deck - .06f && (p.Grounded && inward > .05f || inward > .35f); if (time > 2 && (p.t.position - mid).magnitude > 5) break; }
        why = done ? "" : "side " + F(side) + " turn " + turn + " look " + look + " fps " + fps + (run ? " run" : "") + ": highest " + F(high) + ", ended " + F(p.t.position) + " grabs " + p.grabs + " drops " + p.drops; return done;
    }
    static readonly (string how, int face, float look, float key, bool jump)[] Ways = { ("backing down", 1, 0f, -1f, false), ("backing down, looking at the steps", 1, 50f, -1f, false), ("walking off forwards", -1, 0f, 1f, false), ("walking off looking straight down", -1, 80f, 1f, false) };
    static bool Down(Walker p, Transform l, int way, float low, float deck, float side, float fps, out string why)
    {
        var h = Ways[way]; var into = l.forward; into.y = 0; var at = l.position + into * (l.name.StartsWith("Front") ? .36f : .75f) + l.right * side; at.y = deck + .03f; /* the smokebox leaves only a narrow walk */ p.Place(at, Heading(h.face * into), h.look); p.input = new Vector2(0, h.key); bool down = false; for (float t = 0; t < 10 && !down; t += 1 / fps) { p.Frame(1 / fps); down = p.Grounded && p.t.position.y < low + .12f; }
        why = down ? "" : "stayed at " + F(p.t.position) + (p.climbing ? " on the ladder" : ""); return down;
    }
    static void Climb(World w)
    {
        w.Only(Solid); w.Ground(-.25f); w.Doors(1); Physics.SyncTransforms(); var ladders = new[] { w.loco, w.tender }.SelectMany(g => g.GetComponentsInChildren<Ladder>(true)).Select(l => l.transform).ToArray();
        using (var p = new Walker(w.loco, w.tender)) foreach (var l in ladders)
        {
            var box = l.GetComponent<BoxCollider>(); var b = box.bounds; float low = b.min.y > .9f && l.name.Contains("Vestibule") ? 1.4f : -.25f; var into = l.forward; into.y = 0;
            float deck = -9; foreach (float d in new[] { .45f, .6f, .75f, .9f }) if (Physics.Raycast(new Vector3(l.position.x, b.max.y + .5f, l.position.z) + into * d, Vector3.down, out var h, 1.2f, 1 << 11, QueryTriggerInteraction.Ignore)) deck = Mathf.Max(deck, h.point.y);
            int n = 0, ok = 0; float slow = 0; var fails = new List<string>(); foreach (float side in new[] { -.15f, 0, .15f }) foreach (float turn in new[] { -20f, 0, 20f }) foreach (float look in new[] { -30f, 0, 30f }) foreach (float fps in new[] { 30f, 60f, 144f }) foreach (bool run in new[] { false, true }) { if (fps != 60 && look != 0 || l.name.StartsWith("Cab") && l.position.z - l.right.z * -side - (Quaternion.Euler(0, turn, 0) * into).z * .9f > -4.05f) continue;   /* not from behind the open door */ n++; if (Up(p, l, low, deck, side, turn, look, fps, run, out float t, out var why)) { ok++; slow = Mathf.Max(slow, t); } else fails.Add(why); }
            Test(ok == n, l.name + ": climbs up to the deck", ok + " of " + n + ", deck " + F(deck) + ", area top " + F(b.max.y) + ", slowest " + F(slow, 1) + " s"); foreach (var f in fails.Where((_, i) => i % Mathf.Max(1, fails.Count / 4) == 0).Take(4)) Say("        " + f);
            for (int way = 0; way < Ways.Length; way++) { n = ok = 0; float fall = 0; string first = ""; foreach (float side in new[] { -.05f, 0, .05f }) foreach (float fps in new[] { 30f, 60f, 144f }) { n++; if (Down(p, l, way, low, deck, side, fps, out var why)) { ok++; if (way < 2 && p.fastest >= 5 && first == "") first = "fell at side " + F(side) + " fps " + fps; fall = Mathf.Max(fall, p.fastest); } else if (first == "") first = why; } bool gentle = way > 1 || fall < 5; Test(ok == n && gentle, l.name + ": " + Ways[way].how, ok + " of " + n + ", fastest fall " + F(fall, 1) + " m/s " + first); }
        }
    }

    /// What lies behind each ladder: how far out the solid shape and the visible model reach, by height.
    static void Profile(World w)
    {
        w.Only(Solid); w.Doors(1); foreach (var f in new[] { w.loco, w.tender }.SelectMany(g => g.GetComponentsInChildren<MeshRenderer>()).Where(r => r.enabled)) { var m = f.GetComponent<MeshFilter>(); if (!m || !m.sharedMesh || f.name.Contains("LOD1") || f.name.Contains("LOD2") || !f.bounds.Intersects(new Bounds(f.bounds.center, Vector3.one * 50))) continue; var g = new GameObject("seen " + f.name) { layer = 30 }; g.transform.SetPositionAndRotation(f.transform.position, f.transform.rotation); g.transform.localScale = f.transform.lossyScale; g.AddComponent<MeshCollider>().sharedMesh = m.sharedMesh; }
        Physics.SyncTransforms(); foreach (var l in new[] { w.loco, w.tender }.SelectMany(g => g.GetComponentsInChildren<Ladder>(true)).Select(l => l.GetComponent<BoxCollider>()))
        {
            var into = l.transform.forward; into.y = 0; var b = l.bounds; float edge = Vector3.Dot(l.transform.position, into); Say(l.name + "  area " + F(b.min) + " " + F(b.max)); for (float y = b.min.y; y < b.max.y + .5f; y += .08f)
            { string s = "    y " + F(y); foreach (float side in new[] { -.25f, -.1f, .1f, .25f }) { var from = l.transform.position - into * 1f + l.transform.right * side; from.y = y; string One(int mask) => Physics.Raycast(from, into, out var h, 2.6f, mask, QueryTriggerInteraction.Ignore) ? F(edge - 1 + h.distance) : "  -  "; s += "   " + One(1 << 11 | 1) + "/" + One(1 << 30); } Say(s); }
            for (float d = -.4f; d < 1.05f; d += .1f) { var from = l.transform.position + into * d; from.y = b.max.y + .6f; Say("    floor at " + F(edge + d) + ": " + (Physics.Raycast(from, Vector3.down, out var h, 4, 1 << 11 | 1, QueryTriggerInteraction.Ignore) ? F(h.point.y, 3) + " " + h.collider.name : "-") + "   seen " + (Physics.Raycast(from, Vector3.down, out h, 4, 1 << 30) ? F(h.point.y, 3) + " " + h.collider.name : "-")); }
        }
    }

    /// The way out of each cab door: solid shapes in the doorway by height, and what stops a player.
    static void Way(World w)
    {
        w.Only(Solid); w.Ground(-.25f); w.Doors(1); Physics.SyncTransforms(); var l = w.loco.GetComponentsInChildren<Ladder>(true).First(q => q.name == "Front left running board").transform; var into = l.forward;
        using (var p = new Walker(w.loco, w.tender)) foreach (float fps in new[] { 144f, 60f }) { var at = l.position + into * .36f; at.y = 1.91f; p.Place(at, Heading(into), 0); p.input = new Vector2(0, -1); Say("fps " + fps); for (int i = 0; i < 90; i++) { p.Frame(1 / fps); if (i % 4 == 0) Say(p.t.position.ToString("F4") + (p.climbing ? " climbing " : " ") + (p.Grounded ? "grounded " : "") + p.note); }
            foreach (var c in Physics.OverlapCapsule(p.t.position + Vector3.up * .23f, p.t.position + Vector3.up * 1.39f, .24f, 0x911, QueryTriggerInteraction.Ignore)) Say("   near " + c.name); }
    }

    // ------------------------------------------------------------------ moving about
    static void Cab(World w)
    {
        w.Only(Solid); w.Ground(-.25f); w.Doors(0); var stand = w.loco.GetComponentsInChildren<CabTeleportDestinationProxy>(true).Select(d => d.transform).First(); var random = new System.Random(5); var seen = new HashSet<Vector2Int>();
        using (var p = new Walker(w.loco, w.tender))
        {
            var at = stand.position; p.Place(at, stand.eulerAngles.y); Test(Mathf.Abs(p.t.position.y - 1.4f) < .05f && new Vector2(p.t.position.x - at.x, p.t.position.z - at.z).magnitude < .05f, "teleporting in: stands on the cab floor", "aimed " + F(at) + ", feet at " + F(p.t.position)); var b = new Bounds(p.t.position, Vector3.zero); int fell = 0; var outs = new List<string>();
            for (int i = 0; i < 240; i++) { p.yaw = (float)random.NextDouble() * 360; p.input = new Vector2(0, 1); p.run = i % 3 == 0; p.jump = i % 5 == 0; for (int k = 0; k < 40; k++) { p.Frame(1 / 60f); if (p.Grounded && p.t.position.y < 1.6f) { b.Encapsulate(p.t.position); seen.Add(new Vector2Int(Mathf.RoundToInt(p.t.position.x * 10), Mathf.RoundToInt(p.t.position.z * 10))); } } var q = p.t.position; if (q.y < 1.3f || q.y > 2.6f || Mathf.Abs(q.x) > 1.4f || q.z < -5.05f) { fell++; outs.Add(F(q)); p.Place(at, 0); } }
            Test(fell == 0, "walls, floor and closed doors hold the player in", fell + " escapes in 240 walks " + string.Join(" ", outs.Take(5).ToArray())); Say("        room to stand: x " + F(b.min.x) + ".." + F(b.max.x) + ", z " + F(b.min.z) + ".." + F(b.max.z) + ", " + seen.Count + " squares of 10 cm");
            for (int z = -26; z >= -50; z--) { string s = ""; for (int x = -13; x <= 13; x++) s += seen.Contains(new Vector2Int(x, z)) ? "#" : "."; Say("        " + s + "  z " + F(z / 10f, 1)); }
            Test(b.size.x > 1.9f && b.size.z > 1f, "can stand at both sides of the cab");
            // through to the tender and back
            w.Doors(1); int ok = 0, n = 0; string first = ""; foreach (float x in new[] { -.1f, 0, .1f }) foreach (float fps in new[] { 30f, 60f, 144f }) foreach (bool back in new[] { false, true }) { n++; p.Place(new Vector3(x, 1.43f, back ? -5.75f : -4.3f), back ? 0 : 180); p.input = new Vector2(0, 1); bool done = false; for (float t = 0; t < 4 && !done; t += 1 / fps) { p.Frame(1 / fps); done = back ? p.t.position.z > -4.5f : p.t.position.z < -5.6f; } done &= p.t.position.y > 1.2f; if (done) ok++; else if (first == "") first = (back ? "back" : "out") + " ended " + F(p.t.position); }
            Test(ok == n, "walks through the rear door onto the tender and back", ok + " of " + n + " " + first);
        }
    }

    static void Teleport(World w)
    {
        const int mask = 0x911; w.Only(0, 4, 8, 11); w.Ground(-.25f); w.Doors(0); var stop = w.loco.GetComponentsInChildren<CabTeleportDestinationProxy>(true).FirstOrDefault(); Test(stop && stop.transform.IsChildOf(w.loco.transform.Find("[cab]") ?? w.cab.transform), "one place to teleport to, under [cab]"); if (!stop) return;
        foreach (bool open in new[] { false, true })
        {
            w.Doors(open ? 1 : 0); int hits = 0, aims = 0; var blockers = new Dictionary<string, int>(); var centre = new Vector3(0, 2.6f, -3.6f);
            foreach (float far in new[] { 2.2f, 4f, 8f, 20f, 60f }) foreach (float around in Enumerable.Range(0, 11).Select(i => -75f + 15 * i)) foreach (int side in new[] { 1, -1 }) foreach (float eye in new[] { 1.37f, 3f })
            { var from = centre + Quaternion.Euler(0, around, 0) * new Vector3(side * far, 0, 0); from.y = eye; if (Mathf.Abs(from.x) < 1.7f) continue; foreach (float y in new[] { -.6f, 0, .5f }) foreach (float z in new[] { -.7f, 0, .7f }) { var to = new Vector3(side * 1.3f, centre.y + y, centre.z + z) - from; aims++; var h = Physics.RaycastAll(from, to.normalized, 80, mask, QueryTriggerInteraction.Collide).OrderBy(k => k.distance).FirstOrDefault(k => !k.collider.GetComponent<TeleportArcPassThroughProxy>()); if (h.collider && h.collider.GetComponentInParent<CabTeleportDestinationProxy>() == stop) hits++; else { string n = h.collider ? h.collider.name : "nothing"; blockers[n] = (blockers.ContainsKey(n) ? blockers[n] : 0) + 1; } } }
            Test(hits > aims * .97f, "pointing at the cab from outside selects it, doors " + (open ? "open" : "closed"), hits + " of " + aims + (blockers.Count > 0 ? ", otherwise " + string.Join(", ", blockers.OrderByDescending(q => q.Value).Take(4).Select(q => q.Key + " " + q.Value).ToArray()) : ""));
        }
    }

    // ------------------------------------------------------------------ taking hold of controls
    const int Point = 205533185;   // the desktop pointer's layers: 0, 12, 13, 22, 26, 27
    static ControlSpecProxy Pick(World w, Vector3 from, Vector3 to, out string blocked)
    {
        blocked = null; foreach (var h in Physics.RaycastAll(from, (to - from).normalized, 4, Point, QueryTriggerInteraction.Collide).OrderBy(h => h.distance))
        {
            if (h.collider.GetComponent<GrabberRaycastPassThroughProxy>()) continue; var a = h.collider.GetComponentInParent<StaticInteractionAreaProxy>(); if (a && w.areas.TryGetValue(a, out var owner)) return owner;
            var c = h.collider.GetComponentInParent<ControlSpecProxy>(); if (c && (c.colliderGameObjects == null || c.colliderGameObjects.Length == 0 || c.colliderGameObjects.Contains(h.collider.gameObject))) return c; if (!h.collider.isTrigger) { blocked = h.collider.name; return null; }
        }
        return null;
    }
    static IEnumerable<Vector3> Grid(Collider c, int n = 5) { var b = c.bounds; for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) for (int k = 0; k < n; k++) { var p = b.min + Vector3.Scale(b.size, new Vector3((i + .5f) / n, (j + .5f) / n, (k + .5f) / n)); var m = c as MeshCollider; if (m && !m.convex || (c.ClosestPoint(p) - p).sqrMagnitude < 1e-8f) yield return p; } }
    static void Reach(World w)
    {
        w.Only(0, 12, 13, 22, 26, 27); w.Doors(0); var eyes = (from x in new[] { -.85f, -.45f, 0, .45f, .85f } from z in new[] { -3.5f, -3.9f, -4.3f } from y in new[] { 1.4f + 1.37f, 1.4f + .95f } select new Vector3(x, y, z)).ToArray(); var outside = (from s in new[] { -1, 1 } from z in new[] { -4.4f, -6.2f, -9.4f } from y in new[] { 1.1f, 2.8f } select new Vector3(s * 2.1f, y, z)).Concat(new[] { new Vector3(0, 4.6f, -12.6f), new Vector3(0, 2.8f, -5.7f), new Vector3(0, 2.4f, -5.6f) }).ToArray(); int poor = 0;
        foreach (var c in w.Controls.OrderBy(c => c.name))
        {
            var mine = c.nonVrStaticInteractionArea ? c.nonVrStaticInteractionArea.GetComponentsInChildren<Collider>() : new Collider[0]; mine = mine.Concat(c.GetComponentsInChildren<Collider>().Where(q => q.enabled)).ToArray(); if (mine.Length == 0) { Test(false, c.transform.root.name + "/" + c.name + ": has something to take hold of"); poor++; continue; }
            float best = 0; Vector3 where = default; var by = new Dictionary<string, int>(); foreach (var e in c.transform.root == w.cab.transform ? eyes : eyes.Concat(outside)) { int n = 0, ok = 0; foreach (var q in mine.SelectMany(m => Grid(m, 4))) { if ((q - e).magnitude > 2.4f) continue; n++; var got = Pick(w, e, q, out var wall); if (got == c) ok++; else { string k = got ? got.name : wall ?? "nothing"; by[k] = (by.ContainsKey(k) ? by[k] : 0) + 1; } } if (n > 0 && (float)ok / n > best) { best = (float)ok / n; where = e; } }
            Test(best > .5f, c.transform.root.name.Replace("PROTO5AT_", "") + "/" + c.name + ": can be pointed at", F(best * 100, 0) + "% from " + F(where) + (best < .8f ? ", otherwise " + string.Join(", ", by.OrderByDescending(q => q.Value).Take(3).Select(q => q.Key + " " + q.Value).ToArray()) : ""));
        }
    }

    public static void Ladders() { W13Ladders.Apply(); Run(); }
    public static void Run()
    {
        int code = 0; string mod = Environment.GetEnvironmentVariable("W13_MOD"), only = Environment.GetEnvironmentVariable("W13_ONLY") ?? ""; AssetBundle bundle = null;
        try
        {
            Func<string, GameObject> get = n => AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wardale5AT/Content/Prefabs/" + n + ".prefab"); if (!string.IsNullOrEmpty(mod)) { bundle = AssetBundle.LoadFromFile(Path.Combine(mod, "ccl_bundle")); var all = bundle.LoadAllAssets<GameObject>(); var pack = bundle.LoadAllAssets<CustomCarPack>().Single(); var made = pack.Cars.SelectMany(c => c.liveries).SelectMany(v => new[] { v.prefab, v.interiorPrefab, v.externalInteractablesPrefab }).Where(g => g).Concat(all).ToArray(); get = n => made.First(g => g.name == n); }
            Say(string.IsNullOrEmpty(mod) ? "the project's prefabs" : mod); foreach (var (n, part) in new (string, Action<World>)[] { ("climb", Climb), ("cab", Cab), ("teleport", Teleport), ("reach", Reach), ("profile", Profile), ("way", Way) }) if (only == "" && n != "profile" && n != "way" || only == n) { Say("-- " + n); rest.Clear(); try { using (var w = new World(get)) part(w); } catch (Exception e) { bad++; Say("STOPPED " + e); } }
        }
        catch (Exception e) { code = 1; Say("STOPPED " + e); Debug.LogException(e); }
        Say(good + " passed, " + bad + " failed"); File.WriteAllText(Environment.GetEnvironmentVariable("W13_OUT"), log.ToString()); Debug.Log("W13 access: " + good + " passed, " + bad + " failed"); if (bundle) bundle.Unload(true); EditorApplication.Exit(code);
    }
}
