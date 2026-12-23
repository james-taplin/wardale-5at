using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using System.Threading.Tasks;
using DV.CabControls;
using DV;
using DV.Simulation.Controllers;
using DV.Interaction.Inputs;
using DV.KeyboardInput;
using UnityEngine;
using UnityModManagerNet;

namespace FiveATCabProbe
{
    public struct PanelPose
    {
        public int Id, Flags, ColliderId;
        public float Value;
        public Vector3 Position, BodyPosition, LocalPosition, ClosedWorldPosition, Velocity;
        public Quaternion Rotation, BodyRotation, LocalRotation, ClosedWorldRotation;
    }
    public struct FrameSample
    {
        public int Frame, Phase, Flags, ParentId, CarId, ReportedCarId, PreviousGroundId, Hits;
        public float Time, Delta, SpeedKph, Height, Radius, Skin;
        public Vector3 Player, PlayerLocal, CapsuleVelocity, DesiredMove, Origin;
        public Quaternion PlayerRotation;
        public Vector2 InputAxes, LatchedAxes;
        public Vector3 CarPosition, BodyPosition, InteriorPosition, InteriorBodyPosition, BodyVelocity;
        public Quaternion CarRotation, BodyRotation, InteriorRotation, InteriorBodyRotation;
        public PanelPose LeftDoor, RightDoor, RearDoor, LeftSlider, RightSlider;
        public int WhistleFlags, HornId;
        public float WhistleValue, HornValue, WhistleHingeAngle, WhistleSpringTarget, HornAxis;
    }
    public struct HitSample
    {
        public int Frame, ColliderId, Layer, RigidbodyId, Flags;
        public float Time, MoveLength;
        public Vector3 Point, Normal, Direction, Origin;
    }

    internal sealed class PanelBinding
    {
        internal Transform Transform;
        internal Rigidbody Body;
        internal ControlImplBase Control;
        internal Collider Solid;
        internal bool AuthoredKnown;
        internal Vector3 ClosedLocalPosition;
        internal Quaternion ClosedLocalRotation;
        internal string Name;
        internal PanelPose Read()
        {
            if (!Transform) return default(PanelPose);
            var parent = Transform.parent;
            var pose = new PanelPose { Id = Transform.GetInstanceID(), Flags = 1 | (Transform.gameObject.activeInHierarchy ? 2 : 0) | (AuthoredKnown ? 4 : 0),
                Position = Transform.position, Rotation = Transform.rotation, LocalPosition = Transform.localPosition, LocalRotation = Transform.localRotation,
                Value = Control ? Control.Value : float.NaN,
                ClosedWorldPosition = parent ? parent.TransformPoint(ClosedLocalPosition) : ClosedLocalPosition,
                ClosedWorldRotation = parent ? parent.rotation * ClosedLocalRotation : ClosedLocalRotation,
                ColliderId = Solid ? Solid.GetInstanceID() : 0 };
            if (Solid) pose.Flags |= (Solid.enabled ? 8 : 0) | (Solid.isTrigger ? 16 : 0) | (Solid.gameObject.activeInHierarchy ? 32 : 0);
            if (Body) { pose.Flags |= 64 | (Body.isKinematic ? 128 : 0) | (Body.IsSleeping() ? 256 : 0); pose.BodyPosition = Body.position; pose.BodyRotation = Body.rotation; pose.Velocity = Body.velocity; }
            return pose;
        }
    }

    internal sealed class Session
    {
        //8192 edge samples=about68s at60fps or17s at240fps; independent2048contact ring.
        internal readonly NumericRing<FrameSample> Frames = new NumericRing<FrameSample>(8192);
        internal readonly NumericRing<HitSample> Contacts = new NumericRing<HitSample>(2048);
        internal readonly CaptureGate Gate = new CaptureGate();
        private static readonly FieldInfo InteriorField = typeof(TrainCar).GetField("interiorPhysics", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
        private readonly UnityModManager.ModEntry owner;
        private readonly string output;
        private readonly Dictionary<int, Collider> colliders = new Dictionary<int, Collider>(256);
        private TrainCar car;
        private Transform interior, player;
        private Rigidbody body;
        private TrainCarInteriorPhysics interiorPhysics;
        private CustomFirstPersonController fps;
        private CharacterController capsule;
        private ContactObserver contactObserver;
        private ControlImplBase whistle;
        private HingeJoint whistleHinge;
        private Rigidbody whistleBody;
        private HornControl horn;
        private MouseScrollKeyboardInput whistleScroll;
        private int missingWhistleChecks;
        private readonly PanelBinding[] panels = new PanelBinding[5];
        private bool stopped, recording, limitReported;
        private float scopeUntil;
        private Vector3 previousOrigin;
        private int hitCount, diskCount;
        private Task writer;
        private string writingPath;
        internal bool Recording => recording && !stopped;
        internal Session(UnityModManager.ModEntry entry)
        {
            owner = entry; output = Path.Combine(entry.Path, "Logs");
            if (Directory.Exists(output)) diskCount = Directory.GetFiles(output, "*-frames.csv.gz").Length;
        }
        private static bool IsTarget(TrainCar candidate)
        {
            return candidate && candidate.carLivery && candidate.carLivery.parentType && candidate.carLivery.parentType.id == "PROTO5AT";
        }
        private static int Id(UnityEngine.Object item) => item ? item.GetInstanceID() : 0;
        internal void EarlyUpdate()
        {
            if (stopped) return;
            try
            {
                PollWriter();
                float now = Time.realtimeSinceStartup;
                var reported = PlayerManager.Car;
                TrainCar candidate = IsTarget(reported) ? reported : null;
                // A save can load with the player already in the problematic
                // corner and Car null. LastLoco is used only when the player's
                // actual parent is that exact5AT interior, never by proximity.
                if (!candidate && (!car || now > scopeUntil) && IsTarget(PlayerManager.LastLoco))
                {
                    var last = PlayerManager.LastLoco;
                    var p = PlayerManager.PlayerTransform;
                    var parent = p ? p.parent : null;
                    if (parent && last.interior && (parent == last.interior || parent.IsChildOf(last.interior))) candidate = last;
                }
                if (candidate)
                {
                    scopeUntil = now + 5;
                    if (candidate != car || PlayerManager.PlayerTransform != player) Bind(candidate, true);
                    else if (candidate.interior != interior) Bind(candidate, false);
                }
                recording = car && player && now <= scopeUntil;
                if (!recording) return;
                RefreshMissingWhistleParts();
                bool manual = Input.GetKeyDown(KeyCode.F9) && (Input.GetKey(KeyCode.LeftControl) || Input.GetKey(KeyCode.RightControl)) &&
                              (Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift));
                var sample = Capture(0, reported);
                Frames.Add(sample);
                var local = sample.PlayerLocal;
                bool inCab = Math.Abs(local.x) < 1.9f && local.z > -5.7f && local.z < -2.1f && local.y > .5f && local.y < 4.7f;
                bool ready = !fps || !fps.provider || fps.provider.IsGameLoaded;
                if (ready && Gate.Observe(now, inCab, (sample.Flags & 2) != 0, reported == car, sample.SpeedKph,
                                          fps && fps.isRepositioning, manual))
                    owner.Logger.Log("Capture marked reason=" + Gate.Reason + "; collecting3s post-tail. This is a loss candidate, not a cause diagnosis.");
            }
            catch (Exception error) { Fault(error); }
        }
        internal void LateUpdate()
        {
            if (stopped || !recording) return;
            try
            {
                var sample = Capture(1, PlayerManager.Car);
                Frames.Add(sample);
                var local = sample.PlayerLocal;
                bool inCab = Math.Abs(local.x) < 1.9f && local.z > -5.7f && local.z < -2.1f && local.y > .5f && local.y < 4.7f;
                bool ready = !fps || !fps.provider || fps.provider.IsGameLoaded;
                if (ready && Gate.Observe(Time.realtimeSinceStartup, inCab, (sample.Flags & 2) != 0, PlayerManager.Car == car, sample.SpeedKph,
                                 fps && fps.isRepositioning, false))
                    owner.Logger.Log("Capture marked after LateUpdate reason=" + Gate.Reason + "; collecting3s post-tail.");
                if (Gate.Ready(Time.realtimeSinceStartup)) Dump(false);
            }
            catch (Exception error) { Fault(error); }
        }
        private void Bind(TrainCar target, bool clear)
        {
            if (contactObserver) { contactObserver.Owner = null; UnityEngine.Object.Destroy(contactObserver); }
            car = target; body = car.rb; interior = car.interior; player = PlayerManager.PlayerTransform;
            interiorPhysics = InteriorField?.GetValue(car) as TrainCarInteriorPhysics;
            if (!interiorPhysics) interiorPhysics = car.GetComponent<TrainCarInteriorPhysics>();
            fps = player ? player.GetComponent<CustomFirstPersonController>() : null;
            capsule = fps && fps.capsule ? fps.capsule : player ? player.GetComponent<CharacterController>() : null;
            if (player) { contactObserver = player.gameObject.AddComponent<ContactObserver>(); contactObserver.Owner = this; }
            if (clear) { Frames.Clear(); Contacts.Clear(); colliders.Clear(); Gate.ResetAttachment(); hitCount = 0; }
            previousOrigin = WorldMover.currentMove;
            // All searches and private reflection happen at target binding or a
            // dump, never in normal samples or contact callbacks.
            var all = new List<Transform>();
            if (interior) all.AddRange(interior.GetComponentsInChildren<Transform>(true));
            all.AddRange(car.GetComponentsInChildren<Transform>(true));
            var whistleTransform = all.Find(t => t && t.name.IndexOf("whistle", StringComparison.OrdinalIgnoreCase) >= 0 && t.GetComponent<ControlImplBase>());
            whistle = whistleTransform ? whistleTransform.GetComponent<ControlImplBase>() : null;
            whistleHinge = whistleTransform ? whistleTransform.GetComponent<HingeJoint>() : null;
            whistleBody = whistleTransform ? whistleTransform.GetComponent<Rigidbody>() : null;
            whistleScroll = whistleTransform ? whistleTransform.GetComponent<MouseScrollKeyboardInput>() : null;
            horn = car.SimController?.controlsOverrider?.Horn;
            missingWhistleChecks = 0;
            GameObject authored = null;
            var variantType = car.carLivery.GetType();
            var externalField = variantType.GetField("externalInteractablesPrefab", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            if (externalField != null) authored = externalField.GetValue(car.carLivery) as GameObject;
            Transform[] authoredTransforms = authored ? authored.GetComponentsInChildren<Transform>(true) : new Transform[0];
            string[] names = { "Openable door_L", "Openable door_R", "Openable rear_door", "Openable side_window_L", "Openable side_window_R" };
            for (int i = 0; i < panels.Length; i++)
            {
                Transform mount = all.Find(t => t && t.name == names[i]);
                Transform moving = i < 3 ? mount : mount ? mount.Find("Slider") : null;
                if (!moving) { panels[i] = null; continue; }
                Transform prototype = Array.Find(authoredTransforms, t => t && t.name == names[i]);
                if (i >= 3 && prototype) prototype = prototype.Find("Slider");
                var binding = new PanelBinding { Transform = moving, Body = moving.GetComponent<Rigidbody>(), Control = moving.GetComponent<ControlImplBase>(),
                    Name = names[i], AuthoredKnown = prototype, ClosedLocalPosition = prototype ? prototype.localPosition : moving.localPosition,
                    ClosedLocalRotation = prototype ? prototype.localRotation : moving.localRotation };
                var solids = moving.GetComponentsInChildren<Collider>(true);
                binding.Solid = Array.Find(solids, c => c && c.gameObject.layer == 11 && !c.isTrigger);
                panels[i] = binding;
            }
            owner.Logger.Log("Bound PROTO5AT id=" + car.GetInstanceID() + "; frame ring8192, contact ring2048; panel bindings=" + Array.FindAll(panels, p => p != null).Length + ". No correction applied.");
        }
        private void RefreshMissingWhistleParts()
        {
            // Lever.Initialize yields a frame before creating its joint/body.
            // Retry only missing references on the already cached control,
            // at most30early updates after binding; no hierarchy or scene scan.
            if (missingWhistleChecks >= 30 || (whistleHinge && whistleBody && horn)) return;
            missingWhistleChecks++;
            if (whistle)
            {
                if (!whistleHinge) whistleHinge = whistle.GetComponent<HingeJoint>();
                if (!whistleBody) whistleBody = whistle.GetComponent<Rigidbody>();
            }
            if (!horn && car) horn = car.SimController?.controlsOverrider?.Horn;
        }
        private FrameSample Capture(int phase, TrainCar reported)
        {
            var origin = WorldMover.currentMove;
            var parent = player ? player.parent : null;
            bool attached = parent && ((interior && (parent == interior || parent.IsChildOf(interior))) || parent == car.transform || parent.IsChildOf(car.transform));
            var sample = new FrameSample { Frame = Time.frameCount, Phase = phase, Time = Time.realtimeSinceStartup, Delta = Time.unscaledDeltaTime,
                Flags = (reported == car ? 1 : 0) | (attached ? 2 : 0), ParentId = Id(parent), CarId = Id(car), ReportedCarId = Id(reported),
                SpeedKph = car.GetForwardSpeed() * 3.6f, Player = player.position, PlayerRotation = player.rotation,
                PlayerLocal = car.transform.InverseTransformPoint(player.position), Origin = origin, Hits = hitCount,
                CarPosition = car.transform.position, CarRotation = car.transform.rotation };
            if (origin != previousOrigin) sample.Flags |= 4;
            previousOrigin = origin;
            if (capsule) { sample.Flags |= (capsule.enabled ? 8 : 0) | (capsule.isGrounded ? 16 : 0) | (capsule.detectCollisions ? 32 : 0) | ((int)capsule.collisionFlags << 16);
                sample.CapsuleVelocity = capsule.velocity; sample.Height = capsule.height; sample.Radius = capsule.radius; sample.Skin = capsule.skinWidth; }
            if (fps) { sample.Flags |= (fps.enabled ? 64 : 0) | (fps.isRepositioning ? 128 : 0) | (fps.m_Jumping ? 256 : 0) | (fps.IsClimbingLadders ? 512 : 0);
                sample.DesiredMove = fps.DesiredMove; sample.LatchedAxes = fps.m_Input; sample.PreviousGroundId = Id(fps.previousGround);
                var input = fps.Locomotion;
                if (input) { sample.InputAxes = input.speed; sample.Flags |= (input.JumpRequested ? 1024 : 0) | (input.CrouchRequested ? 2048 : 0) | (input.RunRequested ? 4096 : 0); } }
            if (body) { sample.BodyPosition = body.position; sample.BodyRotation = body.rotation; sample.BodyVelocity = body.velocity; }
            if (interior) { sample.InteriorPosition = interior.position; sample.InteriorRotation = interior.rotation; }
            if (interiorPhysics) { sample.Flags |= (interiorPhysics.enabled ? 8192 : 0) | (interiorPhysics.syncColliders ? 16384 : 0);
                var rb = interiorPhysics.interiorRb; if (rb) { sample.InteriorBodyPosition = rb.position; sample.InteriorBodyRotation = rb.rotation; } }
            sample.LeftDoor = panels[0]?.Read() ?? default(PanelPose); sample.RightDoor = panels[1]?.Read() ?? default(PanelPose);
            sample.RearDoor = panels[2]?.Read() ?? default(PanelPose); sample.LeftSlider = panels[3]?.Read() ?? default(PanelPose); sample.RightSlider = panels[4]?.Read() ?? default(PanelPose);
            sample.HornId = Id(horn); sample.HornValue = horn ? horn.Value : float.NaN;
            sample.WhistleValue = whistle ? whistle.Value : float.NaN;
            sample.WhistleFlags = (horn && horn.neutralAt0 ? 1 : 0) | (whistleBody && whistleBody.IsSleeping() ? 2 : 0) | (whistleScroll && whistleScroll.IsScrollingInProgress ? 4 : 0) |
                (whistle ? 32 : 0) | (whistleHinge ? 64 : 0) | (whistleBody ? 128 : 0) | (horn ? 256 : 0) | (whistleScroll ? 512 : 0);
            sample.WhistleHingeAngle = float.NaN; sample.WhistleSpringTarget = float.NaN;
            if (whistleHinge) { sample.WhistleHingeAngle = whistleHinge.angle; sample.WhistleSpringTarget = whistleHinge.spring.targetPosition; }
            var keyboard = InputManager.NewPlayer;
            if (keyboard != null) { sample.HornAxis = keyboard.GetAxis(InputManager.Actions.HornIncremental); sample.WhistleFlags |= (keyboard.GetButton(InputManager.Actions.HornIncremental) ? 8 : 0) | (keyboard.GetNegativeButton(InputManager.Actions.HornIncremental) ? 16 : 0); }
            return sample;
        }
        internal void Hit(ControllerColliderHit hit)
        {
            if (!Recording || hit == null || !hit.collider) return;
            var collider = hit.collider;
            int id = collider.GetInstanceID();
            if (colliders.Count < 256 && !colliders.ContainsKey(id)) colliders.Add(id, collider);
            Contacts.Add(new HitSample { Frame = Time.frameCount, Time = Time.realtimeSinceStartup, ColliderId = id,
                Layer = collider.gameObject.layer, RigidbodyId = Id(collider.attachedRigidbody), Flags = (collider.enabled ? 1 : 0) | (collider.isTrigger ? 2 : 0),
                Point = hit.point, Normal = hit.normal, Direction = hit.moveDirection, MoveLength = hit.moveLength, Origin = WorldMover.currentMove });
            hitCount++;
        }
        private void Dump(bool truncated)
        {
            if (writer != null && !writer.IsCompleted) return;
            if (diskCount >= 24 || Gate.Dumps >= CaptureGate.SessionLimit) { if (!limitReported) { limitReported = true; owner.Logger.Warning("Probe capture limit reached; remove/archive Logs to collect further diagnostics."); } Gate.Complete(Time.realtimeSinceStartup); return; }
            var frames = Frames.Snapshot(); var contacts = Contacts.Snapshot();
            string stamp = DateTime.UtcNow.ToString("yyyyMMdd-THHmmss-fffZ", System.Globalization.CultureInfo.InvariantCulture);
            string prefix = Path.Combine(output, "5at-cab-" + stamp);
            string metadata = Metadata.Build(this, car, player, capsule, panels, colliders, whistle, whistleScroll, horn, Gate.Reason, Gate.TriggerTime, truncated, frames.Length, contacts.Length);
            writingPath = prefix; diskCount++; Gate.Complete(Time.realtimeSinceStartup);
            writer = Task.Run(() => DumpWriter.Write(prefix, metadata, frames, contacts));
        }
        private void PollWriter()
        {
            if (writer == null || !writer.IsCompleted) return;
            if (writer.IsFaulted) owner.Logger.Error("Cab probe dump failed: " + writer.Exception?.GetBaseException().Message);
            else owner.Logger.Log("Cab probe capture saved: " + writingPath + "-metadata.json plus frames/contacts CSV gzip files");
            writer = null;
        }
        internal void Stop()
        {
            if (stopped) return;
            if (Gate.Pending && car && player) { try { Dump(true); } catch (Exception error) { owner.Logger.Warning("Final truncated probe dump failed: " + error.Message); } }
            stopped = true; recording = false;
            if (contactObserver) { contactObserver.Owner = null; UnityEngine.Object.Destroy(contactObserver); }
            if (writer != null) { try { writer.Wait(1000); } catch { } }
        }
        private void Fault(Exception error)
        {
            owner.Logger.Error("Cab probe disabled after an observation fault; no repeated exception storm: " + error);
            stopped = true; recording = false; if (contactObserver) contactObserver.Owner = null;
        }
    }
}
