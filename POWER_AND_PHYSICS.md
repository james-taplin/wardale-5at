# 5AT power and physics — current status

Current installed test: **1.0-pre5**. Car mass/friction, cylinder/power envelope,
wheel-slip and sander calibration are retained. Sound, whistle mechanics and
other controls are unchanged from pre4.

Pre5 corrects combustion-air closure with two native multiplier nodes:
actual air = previous final air * D/(.1+.9D), for damper D in 0..1. Fully open
air is exactly preserved; fully closed gives zero. It adds no oxygen or heat.
Native passive/exhaust draught permits modest fan-off main firing with damper
open and enough atomising steam. Atomiser mixing is not a chimney steam jet.
Closed fans and damper extinguish oil flame promptly; boiler stored heat remains.

The [wheel-slip audit](reference/cp95_audio_controls/wheelslip/REPORT.md)
supports retaining current settings: Wardale expected full-regulator/full-forward
starting peaks below dry-rail adhesion. preventWheelslip remains false. Dry
light-engine starts without obvious slip are not by themselves a regression.

The prior [holistic audit](reference/cp94_code_audit/REPORT.md) measured Standard
native working-pressure times of 17m48s at 8% oil feed, 10m07s at 15%, 6m48s at
25% and six minutes at 30%, under its recorded control/bench conditions. These
are not live-game guarantees. Pre5 preserves the valid-start controller trace
and fully-open native airflow; it does not retune startup heat or difficulty.

The electric starter/fan system is a plausible modern/gameplay interpretation,
not a documented complete Wardale cold-start installation. Intended fuel stays
diesel/gas oil. No heavy-oil preheat or refractory heat-storage model is added.
[Checkpoint 97](reference/cp97_burner_water/REPORT.md) records current evidence,
native test boundaries and remaining live-game acceptance.
