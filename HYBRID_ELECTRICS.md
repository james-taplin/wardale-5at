# 5AT auxiliaries and electrics — current status

Current installed test: **1.0-pre5**. [Operation](docs/README_100_PRE.txt) and
[handover](HANDOFF.md), checkpoint 97, are current.

MAIN is the only switchable breaker. Legacy branch-fuse save slots remain;
branch models are static. COMPRESSOR, LUBRICATOR and DYNAMO are steam valves on
the top manifold. BLOWER FANS and the electric starter consume native battery
power. Their physical electrical ratings are unchanged in pre5.

Pre5 changes the existing bounded burner controller: unavailable fan or fuel
allows a ten-second powered attempt with no fuel admission, then lockout.
Native accounting confirms about 2497 J pump work per failed attempt. Dynamo
generation may offset battery depletion, but never removes the attempted load.
Fan loss stops the electric starter while retaining an independently proved,
safe main flame; power, fuel, water, steam quality and flame gates remain.

No automatic restart is added. One BURNER press resets a lockout; another
requests a new start. Main proof may restore only alongside valid native flame,
fuel/steam/control state; an unproved electric start never auto-resumes.

Existing audible start/purge/spark/catch/burning/stop routing and fan curves are
unchanged. Native state/routing checks pass; subjective mix, the reported entry
whoosh and full-world persistence/charging transactions require game acceptance.
See reference/cp97_burner_water/REPORT.md for exact evidence and limits.
