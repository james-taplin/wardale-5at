# Wardale 5AT — current report entry point

The current project and installed test build is **1.0-pre3 (cp92b)**, handed
back from Claude to Codex on 22 October 2026. The authoritative implementation,
artifact hashes, validation limits and next steps are in
[HANDOFF.md](../HANDOFF.md), checkpoint 94 and the cp92/cp92b implementation record.
Use [README_100_PRE.txt](README_100_PRE.txt) for player operation.

All 36 installed payload files match the pre3 ZIP and manifest. This read-only
verification is not a new installation or a game test. The
[holistic audit](../reference/cp94_code_audit/REPORT.md) found no confirmed
production-code blocker; targeted native checks passed. The installed guide's
startup recipe/timing is stale (8% feed: about 18 minutes in the native Standard
bench; 30%: six minutes). Live driving, sound/glow, station transactions and
complete old-save loading still need acceptance. No beta or tuning change made.

The old report is [historical reference](history/pre100pre3-handover-20261022/5AT_LOCOMOTIVE_REPORT.md).
Its 0.9.5 buffer-based primer and installation statements are superseded.
