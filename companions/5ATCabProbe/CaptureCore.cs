using System;

namespace FiveATCabProbe
{
    // Unity-independent bounded storage and trigger state, shared with selftest.
    public sealed class NumericRing<T> where T : struct
    {
        private readonly T[] items;
        private int next;
        public int Count { get; private set; }
        public int Capacity => items.Length;
        public NumericRing(int capacity) { if (capacity < 1) throw new ArgumentOutOfRangeException(nameof(capacity)); items = new T[capacity]; }
        public void Add(T value) { items[next] = value; next = (next + 1) % items.Length; if (Count < items.Length) Count++; }
        public void Clear() { next = 0; Count = 0; }
        public T[] Snapshot()
        {
            var result = new T[Count]; int first = Count == items.Length ? next : 0;
            for (int i = 0; i < Count; i++) result[i] = items[(first + i) % items.Length];
            return result;
        }
    }

    public sealed class CaptureGate
    {
        public const double TailSeconds = 3;
        public const double CooldownSeconds = 30;
        public const int SessionLimit = 6;
        public double TriggerTime { get; private set; }
        public int Reason { get; private set; } //1manual 2car loss 4parent loss
        public bool Pending { get; private set; }
        public int Dumps { get; private set; }
        private double cooldownUntil;
        private double attachedSince = -1;
        private bool wasAttached;
        private bool wasCar;
        public bool Observe(double now, bool inCab, bool attached, bool sameCar, float speedKph, bool repositioning, bool manual)
        {
            if (attached && sameCar && inCab) { if (attachedSince < 0) attachedSince = now; }
            int loss = (wasCar && !sameCar ? 2 : 0) | (wasAttached && !attached ? 4 : 0);
            bool armed = attachedSince >= 0 && now - attachedSince >= .5;
            // Reported-car loss is now reproduced at rest in the front cab
            // corner. Capture that independently of parent attachment/speed.
            bool request = manual || (armed && loss != 0 && ((loss & 2) != 0 || Math.Abs(speedKph) >= 80) && !repositioning);
            wasAttached = attached; wasCar = sameCar;
            if (!attached || !sameCar) attachedSince = -1;
            if (!request || Pending || now < cooldownUntil || Dumps >= SessionLimit) return false;
            Pending = true; TriggerTime = now; Reason = manual ? 1 : loss; return true;
        }
        public bool Ready(double now) => Pending && now >= TriggerTime + TailSeconds;
        public void Complete(double now) { Pending = false; Dumps++; cooldownUntil = now + CooldownSeconds; }
        public void ResetAttachment() { attachedSince = -1; wasAttached = false; wasCar = false; }
    }
}
