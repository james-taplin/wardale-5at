using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using FiveATCabProbe;

var results = new List<object>();
int failures = 0;
void Check(bool good, string name) { results.Add(new { passed = good, check = name }); if (!good) failures++; }

var ring = new NumericRing<int>(3);
ring.Add(1); ring.Add(2); Check(string.Join(",",ring.Snapshot()) == "1,2", "Ring keeps initial chronological order");
ring.Add(3); ring.Add(4); ring.Add(5); Check(string.Join(",",ring.Snapshot()) == "3,4,5" && ring.Count == 3, "Overflow overwrites oldest samples and remains bounded");
var copied = ring.Snapshot(); ring.Add(6); Check(string.Join(",",copied) == "3,4,5", "Dump snapshot is independent of continued sampling");
ring.Clear(); Check(ring.Count == 0 && ring.Snapshot().Length == 0, "Clear resets bounded history");
for(int i=0;i<1000;i++) ring.Add(i);
long before = GC.GetAllocatedBytesForCurrentThread();
for(int i=0;i<100000;i++) ring.Add(i);
long added = GC.GetAllocatedBytesForCurrentThread()-before;
Check(added == 0, "100000 warmed numeric ring writes allocate zero managed bytes");

var gate = new CaptureGate();
Check(!gate.Observe(0,true,true,true,100,false,false), "Stable first attachment does not trigger");
Check(!gate.Observe(.3,true,false,false,100,false,false), "Unstable initial attachment does not arm before .5s");
gate = new CaptureGate(); gate.Observe(0,true,true,true,100,false,false); gate.Observe(1,true,true,true,100,false,false);
Check(gate.Observe(1.1,true,false,false,100,false,false) && gate.Reason == 6, "High-speed car and parent loss produce independent flags");
Check(!gate.Ready(4.09) && gate.Ready(4.1), "Dump waits for the complete3s post-tail");
Check(!gate.Observe(2,true,true,true,100,false,true), "Pending capture ignores repeat/manual triggers");
gate.Complete(4.1);
Check(!gate.Observe(10,true,true,true,100,false,true), "Cooldown suppresses a repeat manual dump");
Check(gate.Observe(34.11,true,true,true,100,false,true) && gate.Reason == 1, "Manual capture works after30s cooldown");

gate = new CaptureGate(); gate.Observe(0,true,true,true,0,false,false); gate.Observe(1,true,true,true,0,false,false);
Check(gate.Observe(1.1,true,true,false,0,false,false) && gate.Reason == 2, "Stationary reported-car loss is captured while parent remains attached");
gate = new CaptureGate(); gate.Observe(0,true,true,true,100,false,false); gate.Observe(1,true,true,true,100,false,false);
Check(gate.Observe(1.1,true,false,true,100,false,false) && gate.Reason == 4, "Parent-only high-speed loss is captured independently of reported car");
gate = new CaptureGate(); gate.Observe(0,true,true,true,0,false,false); gate.Observe(1,true,true,true,0,false,false);
Check(!gate.Observe(1.1,true,false,true,0,false,false), "Stationary parent-only change with valid car is not automatically labelled a failure");
gate = new CaptureGate(); gate.Observe(0,true,true,true,100,false,false); gate.Observe(1,true,true,true,100,false,false);
Check(!gate.Observe(1.1,true,false,false,100,true,false), "Known repositioning suppresses automatic loss capture");
gate.ResetAttachment(); Check(!gate.Observe(2,true,false,false,100,false,false), "Attachment reset does not create an old-car loss trigger");

gate = new CaptureGate();
for(int i=0;i<CaptureGate.SessionLimit;i++) { double t=i*40; Check(gate.Observe(t,true,true,true,0,false,true), "Manual session capture"+i); gate.Complete(t+3); }
Check(!gate.Observe(1000,true,true,true,0,false,true), "Six-dump session cap prevents unbounded output");

var report = new { status="Unity-independent ring/trigger tests only; runtime observation overhead and native callback/order acceptance unmeasured", checks=results.Count,failures,numericRingWriteAllocatedBytes=added,results };
string json = JsonSerializer.Serialize(report,new JsonSerializerOptions { WriteIndented=true });
if(args.Length>0) File.WriteAllText(args[0],json);
Console.WriteLine($"{results.Count} checks; {failures} failures; numeric writes allocated {added} bytes");
return failures==0 ? 0 : 1;
