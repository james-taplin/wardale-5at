using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using UnityEngine;
using DV.CabControls;
using DV.KeyboardInput;
using DV.Simulation.Controllers;
using DV;

namespace FiveATCabProbe
{
    internal static class Metadata
    {
        internal static string Quote(string value) => "\"" + (value ?? "").Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", "\\r").Replace("\n", "\\n").Replace("\t", "\\t") + "\"";
        internal static string PathOf(Transform item)
        {
            if (!item) return "<missing>";
            var names = new List<string>();
            for (int i = 0; item && i < 20; i++, item = item.parent) names.Add(item.name);
            names.Reverse(); return string.Join("/", names);
        }
        private static string Vec(Vector3 value) => "[" + value.x.ToString("R", CultureInfo.InvariantCulture) + "," + value.y.ToString("R", CultureInfo.InvariantCulture) + "," + value.z.ToString("R", CultureInfo.InvariantCulture) + "]";
        private static string Rot(Quaternion value) => "[" + value.x.ToString("R", CultureInfo.InvariantCulture) + "," + value.y.ToString("R", CultureInfo.InvariantCulture) + "," + value.z.ToString("R", CultureInfo.InvariantCulture) + "," + value.w.ToString("R", CultureInfo.InvariantCulture) + "]";
        private static string Bool(bool value) => value ? "true" : "false";
        private static string ColliderJson(Collider c)
        {
            if (!c) return "null";
            var body = c.attachedRigidbody;
            // Same ancestor lookup as native CharacterReparenting, performed
            // only for dump metadata. No tags/strings or hierarchy searches are
            // added to the per-frame/contact observation path.
            var reparent = c.GetComponentInParent<CharacterReparentTarget>();
            var target = reparent ? reparent.target : null;
            string tag = c.gameObject.tag;
            string reparentJson = !reparent ? "null" : "{\"componentId\":" + reparent.GetInstanceID() +
                ",\"componentPath\":" + Quote(PathOf(reparent.transform)) + ",\"isTrain\":" + Bool(reparent.isTrain) +
                ",\"targetId\":" + (target ? target.GetInstanceID() : 0) + ",\"targetPath\":" + Quote(PathOf(target)) + "}";
            return "{\"id\":" + c.GetInstanceID() + ",\"path\":" + Quote(PathOf(c.transform)) + ",\"type\":" + Quote(c.GetType().Name) +
                ",\"tag\":" + Quote(tag) + ",\"parentId\":" + (c.transform.parent ? c.transform.parent.GetInstanceID() : 0) +
                ",\"layer\":" + c.gameObject.layer + ",\"layerName\":" + Quote(LayerMask.LayerToName(c.gameObject.layer)) +
                ",\"nativeWalkableByLayerOrTag\":" + Bool(c.gameObject.layer == 11 || tag == "ReparentTarget") +
                ",\"resolvedCharacterReparentTarget\":" + reparentJson + ",\"enabled\":" + Bool(c.enabled) + ",\"active\":" + Bool(c.gameObject.activeInHierarchy) +
                ",\"trigger\":" + Bool(c.isTrigger) + ",\"bodyId\":" + (body ? body.GetInstanceID() : 0) +
                ",\"bodyKinematic\":" + Bool(body && body.isKinematic) + ",\"bodyCollisionMode\":" + Quote(body ? body.collisionDetectionMode.ToString() : "none") +
                ",\"position\":" + Vec(c.transform.position) + ",\"boundsCenter\":" + Vec(c.bounds.center) + ",\"boundsSize\":" + Vec(c.bounds.size) + "}";
        }
        internal static string Build(Session session, TrainCar car, Transform player, CharacterController capsule,
            PanelBinding[] panels, Dictionary<int, Collider> hits, ControlImplBase whistle, MouseScrollKeyboardInput whistleScroll, HornControl horn,
            int reason, double triggerTime, bool truncated, int frames, int contacts)
        {
            // Unity object inspection and bounded reflection happen on the main
            // thread only once after the post-tail. The worker receives text.
            var b = new StringBuilder(32768);
            b.Append("{\n\"schema\":1,\"probe\":\"5ATCabProbe0.1.0\",\"utc\":").Append(Quote(DateTime.UtcNow.ToString("O"))).Append(",\"reasonFlags\":").Append(reason);
            b.Append(",\"triggerRealtime\":").Append(triggerTime.ToString("R", CultureInfo.InvariantCulture)).Append(",\"tailTruncated\":").Append(Bool(truncated));
            b.Append(",\"frames\":").Append(frames).Append(",\"contacts\":").Append(contacts).Append(",\"frameCapacity\":8192,\"contactCapacity\":2048");
            b.Append(",\"units\":\"metres seconds kmh quaternion XYZW origin is WorldMover.currentMove\"");
            b.Append(",\"scope\":\"Read-only observers only no Harmony no movement physics or input correction\"");
            b.Append(",\"ordering\":\"DefaultExecutionOrder -32000 Update and +32000 LateUpdate; not a player-loop hook and not proof of absolute order against a mod with explicit earlier or later order\"");
            b.Append(",\"flags\":\"1sameCar 2parentAttached 4originChanged 8capsuleEnabled 16grounded 32detectCollisions 64fpsEnabled 128repositioning 256jumping 512climbing 1024jumpRequest 2048crouchRequest 4096runRequest 8192interiorPhysicsEnabled 16384syncColliders collisionFlags shifted16\"");
            b.Append(",\"panelFlags\":\"1present 2active 4authoredClosedPoseKnown 8solidEnabled 16solidTrigger 32solidActive 64rigidbodyPresent 128kinematic 256sleeping\"");
            b.Append(",\"reasonFlagsMeaning\":\"1manual 2reportedCarLoss 4parentLoss; automatic loss is a candidate and can include an intentional high-speed exit\"");
            b.Append(",\"whistleFlagsMeaning\":\"1HornNeutralAt0 2physicalRigidbodySleeping 4scrollingInProgress 8HornIncrementalPositive 16HornIncrementalNegative 32physicalControlPresent 64hingePresent 128bodyPresent 256HornPresent 512scrollComponentPresent; missing hinge angle/target are NaN\"");
            b.Append(",\"playerPath\":").Append(Quote(PathOf(player))).Append(",\"parentPath\":").Append(Quote(PathOf(player ? player.parent : null)));
            b.Append(",\"carPath\":").Append(Quote(PathOf(car ? car.transform : null))).Append(",\"interiorPath\":").Append(Quote(PathOf(car ? car.interior : null)));
            b.Append(",\"capsule\":").Append(ColliderJson(capsule));
            b.Append(",\"panels\":[");
            for (int i = 0; i < panels.Length; i++)
            {
                if (i > 0) b.Append(',');
                var p = panels[i]; if (p == null) { b.Append("null"); continue; }
                b.Append("{\"slot\":").Append(i).Append(",\"name\":").Append(Quote(p.Name)).Append(",\"path\":").Append(Quote(PathOf(p.Transform)));
                b.Append(",\"closedPoseSource\":").Append(Quote(p.AuthoredKnown ? "registered variant external prefab" : "observed bind pose fallback may already be open"));
                b.Append(",\"closedLocalPosition\":").Append(Vec(p.ClosedLocalPosition)).Append(",\"closedLocalRotation\":").Append(Rot(p.ClosedLocalRotation));
                b.Append(",\"solid\":").Append(ColliderJson(p.Solid)).Append('}');
            }
            b.Append("],\"contactColliderMap\":["); bool comma = false;
            foreach (var pair in hits) { if (comma) b.Append(','); comma = true; b.Append("{\"observedId\":").Append(pair.Key).Append(",\"snapshot\":").Append(ColliderJson(pair.Value)).Append('}'); }
            b.Append("],\"whistleSnapshot\":{\"physicalPath\":").Append(Quote(PathOf(whistle ? whistle.transform : null))).Append(",\"hornId\":").Append(horn ? horn.GetInstanceID() : 0);
            b.Append(",\"hornPort\":").Append(Quote(horn ? horn.portId : "<missing>")).Append(",\"neutralAt0\":").Append(Bool(horn && horn.neutralAt0));
            if (whistle)
            {
                foreach (var component in whistle.GetComponents<Component>())
                {
                    if (!component) continue;
                    foreach (string name in new[] { "jointLimitMin", "jointLimitMax", "useSteppedJoint", "scrollWheelHoverScroll" })
                    {
                        var field = component.GetType().GetField(name, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
                        if (field == null) continue; object value = field.GetValue(component);
                        if (value is float f) b.Append(',').Append(Quote(name)).Append(':').Append(f.ToString("R", CultureInfo.InvariantCulture));
                        else if (value is bool v) b.Append(',').Append(Quote(name)).Append(':').Append(Bool(v));
                    }
                }
            }
            if (whistleScroll)
            {
                var field = typeof(MouseScrollKeyboardInput).GetField("stateData", BindingFlags.Instance | BindingFlags.NonPublic);
                object state = field?.GetValue(whistleScroll);
                if (state != null) foreach (var part in state.GetType().GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic))
                    b.Append(',').Append(Quote("scroll_" + part.Name)).Append(':').Append(Quote(Convert.ToString(part.GetValue(state),CultureInfo.InvariantCulture)));
            }
            b.Append("},\"windowAndLodSnapshot\":[");
            var roots = new List<Transform>(); if (car) roots.Add(car.transform); if (car && car.interior) roots.Add(car.interior);
            comma = false; int cap = 0;
            foreach (var root in roots)
            {
                foreach (var component in root.GetComponentsInChildren<Component>(true))
                {
                    if (!component || cap >= 128) continue;
                    var type = component.GetType(); string name = type.Name;
                    if (name != "LODGroup" && name != "WindowsBreakingController" && name != "Window" && name != "OpenableControl") continue;
                    if (comma) b.Append(','); comma = true; cap++;
                    b.Append("{\"type\":").Append(Quote(type.FullName)).Append(",\"path\":").Append(Quote(PathOf(component.transform))).Append(",\"active\":").Append(Bool(component.gameObject.activeInHierarchy));
                    if (component is Behaviour behaviour) b.Append(",\"enabled\":").Append(Bool(behaviour.enabled));
                    if (component is LODGroup lod)
                    {
                        b.Append(",\"size\":").Append(lod.size.ToString("R", CultureInfo.InvariantCulture)).Append(",\"levels\":["); bool levelComma = false;
                        foreach (var level in lod.GetLODs()) { if (levelComma) b.Append(','); levelComma = true; b.Append("{\"threshold\":").Append(level.screenRelativeTransitionHeight.ToString("R", CultureInfo.InvariantCulture)).Append(",\"renderers\":[");
                            for (int j = 0; j < level.renderers.Length && j < 64; j++) { if (j > 0) b.Append(','); var renderer = level.renderers[j]; b.Append("{\"id\":").Append(renderer ? renderer.GetInstanceID() : 0).Append(",\"enabled\":").Append(Bool(renderer && renderer.enabled)).Append('}'); } b.Append("]}"); }
                        b.Append(']');
                    }
                    foreach (string fieldName in new[] { "windowsBroken", "simulate" })
                    {
                        var field = type.GetField(fieldName, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
                        if (field != null && field.FieldType == typeof(bool)) b.Append(',').Append(Quote(fieldName)).Append(':').Append(Bool((bool)field.GetValue(component)));
                    }
                    if (name == "OpenableControl") { try { var property = type.GetProperty("IsOpen"); if (property != null) b.Append(",\"isOpen\":").Append(Bool((bool)property.GetValue(component, null))); } catch { b.Append(",\"isOpen\":null"); } }
                    b.Append('}');
                }
            }
            b.Append("]\n}"); return b.ToString();
        }
    }

    internal static class DumpWriter
    {
        private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
        private static void Number(StringBuilder b, int value) { b.Append(',').Append(value); }
        private static void Number(StringBuilder b, float value) { b.Append(',').Append(value.ToString("R", Inv)); }
        private static void Vector(StringBuilder b, Vector3 v) { Number(b,v.x); Number(b,v.y); Number(b,v.z); }
        private static void Rotation(StringBuilder b, Quaternion q) { Number(b,q.x); Number(b,q.y); Number(b,q.z); Number(b,q.w); }
        private static void Panel(StringBuilder b, PanelPose p)
        {
            Number(b,p.Id); Number(b,p.Flags); Number(b,p.ColliderId); Number(b,p.Value);
            Vector(b,p.Position); Rotation(b,p.Rotation); Vector(b,p.BodyPosition); Rotation(b,p.BodyRotation);
            Vector(b,p.LocalPosition); Rotation(b,p.LocalRotation); Vector(b,p.ClosedWorldPosition); Rotation(b,p.ClosedWorldRotation); Vector(b,p.Velocity);
        }
        private static void HeaderVector(StringBuilder b, string name) { b.Append(',').Append(name).Append("X,").Append(name).Append("Y,").Append(name).Append('Z'); }
        private static void HeaderRotation(StringBuilder b, string name) { HeaderVector(b,name); b.Append(',').Append(name).Append('W'); }
        private static void PanelHeader(StringBuilder b, string name)
        {
            b.Append(',').Append(name).Append("Id,").Append(name).Append("Flags,").Append(name).Append("ColliderId,").Append(name).Append("ControlValue");
            HeaderVector(b,name+"Transform"); HeaderRotation(b,name+"TransformRotation"); HeaderVector(b,name+"Body"); HeaderRotation(b,name+"BodyRotation");
            HeaderVector(b,name+"Local"); HeaderRotation(b,name+"LocalRotation"); HeaderVector(b,name+"ClosedWorld"); HeaderRotation(b,name+"ClosedWorldRotation"); HeaderVector(b,name+"BodyVelocity");
        }
        private static StreamWriter Compressed(string path)
        {
            return new StreamWriter(new GZipStream(new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.Read), CompressionLevel.Fastest), new UTF8Encoding(false), 65536);
        }
        internal static void Write(string prefix, string metadata, FrameSample[] frames, HitSample[] hits)
        {
            // Only immutable numeric snapshots/text cross onto this worker. No
            // Unity object access or logger calls occur here.
            Directory.CreateDirectory(Path.GetDirectoryName(prefix));
            File.WriteAllText(prefix + "-metadata.json", metadata, new UTF8Encoding(false));
            var row = new StringBuilder(16384);
            using (var writer = Compressed(prefix + "-frames.csv.gz"))
            {
                row.Append("frame,phase,realtime,unscaledDelta,speedKph,flags,parentId,trackedCarId,reportedCarId,previousGroundId,cumulativeHitCount");
                HeaderVector(row,"player"); HeaderRotation(row,"playerRotation"); HeaderVector(row,"playerLocal"); HeaderVector(row,"capsuleVelocity"); HeaderVector(row,"desiredMove"); HeaderVector(row,"originShift");
                row.Append(",inputX,inputY,latchedInputX,latchedInputY,capsuleHeight,capsuleRadius,capsuleSkin");
                HeaderVector(row,"carTransform"); HeaderRotation(row,"carTransformRotation"); HeaderVector(row,"carBody"); HeaderRotation(row,"carBodyRotation");
                HeaderVector(row,"interiorTransform"); HeaderRotation(row,"interiorTransformRotation"); HeaderVector(row,"interiorBody"); HeaderRotation(row,"interiorBodyRotation"); HeaderVector(row,"carBodyVelocity");
                foreach (string panel in new[] {"leftDoor","rightDoor","rearDoor","leftSlider","rightSlider"}) PanelHeader(row,panel);
                row.Append(",whistleFlags,hornId,physicalWhistleValue,hornValue,whistleHingeAngle,whistleSpringTarget,hornIncrementalAxis");
                writer.WriteLine(row.ToString());
                foreach (var s in frames)
                {
                    row.Clear(); row.Append(s.Frame); Number(row,s.Phase); Number(row,s.Time); Number(row,s.Delta); Number(row,s.SpeedKph); Number(row,s.Flags); Number(row,s.ParentId); Number(row,s.CarId); Number(row,s.ReportedCarId); Number(row,s.PreviousGroundId); Number(row,s.Hits);
                    Vector(row,s.Player); Rotation(row,s.PlayerRotation); Vector(row,s.PlayerLocal); Vector(row,s.CapsuleVelocity); Vector(row,s.DesiredMove); Vector(row,s.Origin);
                    Number(row,s.InputAxes.x); Number(row,s.InputAxes.y); Number(row,s.LatchedAxes.x); Number(row,s.LatchedAxes.y); Number(row,s.Height); Number(row,s.Radius); Number(row,s.Skin);
                    Vector(row,s.CarPosition); Rotation(row,s.CarRotation); Vector(row,s.BodyPosition); Rotation(row,s.BodyRotation); Vector(row,s.InteriorPosition); Rotation(row,s.InteriorRotation); Vector(row,s.InteriorBodyPosition); Rotation(row,s.InteriorBodyRotation); Vector(row,s.BodyVelocity);
                    Panel(row,s.LeftDoor); Panel(row,s.RightDoor); Panel(row,s.RearDoor); Panel(row,s.LeftSlider); Panel(row,s.RightSlider);
                    Number(row,s.WhistleFlags); Number(row,s.HornId); Number(row,s.WhistleValue); Number(row,s.HornValue); Number(row,s.WhistleHingeAngle); Number(row,s.WhistleSpringTarget); Number(row,s.HornAxis);
                    writer.WriteLine(row.ToString());
                }
            }
            using (var writer = Compressed(prefix + "-contacts.csv.gz"))
            {
                row.Clear(); row.Append("frame,realtime,colliderId,layer,bodyId,flags,moveLength"); HeaderVector(row,"point"); HeaderVector(row,"normal"); HeaderVector(row,"direction"); HeaderVector(row,"originShift"); writer.WriteLine(row.ToString());
                foreach (var h in hits) { row.Clear(); row.Append(h.Frame); Number(row,h.Time); Number(row,h.ColliderId); Number(row,h.Layer); Number(row,h.RigidbodyId); Number(row,h.Flags); Number(row,h.MoveLength); Vector(row,h.Point); Vector(row,h.Normal); Vector(row,h.Direction); Vector(row,h.Origin); writer.WriteLine(row.ToString()); }
            }
        }
    }
}
