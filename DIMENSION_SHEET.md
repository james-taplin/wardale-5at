# 5AT 4-6-0 — Dimension Sheet (v1, checkpoint 1)

Original dimension-sheet scope: **engine only** (body, running gear, cab interior +
controls). The project now also has a tender; use the current `tender.json` and
`HANDOFF.md` for its dimensions and implementation state.

## Source tags
| Tag | Meaning |
|---|---|
| **P** | Wardale, *The Design of the Proposed 5AT* (York paper, 2006) — `reference/Dave_Wardale_York_paper.pdf`, § numbers given |
| **W** | Wikipedia 5AT / BR Standard Class 5 infoboxes |
| **D** | Measured off the Wikipedia elevation drawing (`reference/elevation.png`) at **7.72 mm/px**, ±1.5 % |
| **B** | Inherited from BR Standard 5MT, because P §7.1 says the 5AT copies it |
| **I** | Invented / design choice (no source) |

Scale check: wheel diameters, bogie wheelbase and bogie-pivot→coupled spacing (all **P**) each measure at 7.67–7.78 mm/px on the drawing. `reference/check_overlay.png` draws these numbers back onto the drawing and they line up.

**Coordinates:** X along the loco, **0 = driving (centre) axle**, negative = forward. Heights above rail top. mm throughout.

This is the sheet's longitudinal coordinate, not Blender's lateral X. In the
model scripts, longitudinal `u`/Blender Y is positive forward: `u = -X_sheet`.
Unity uses X right, Y up, Z forward, in metres.

---

## 1. Wheels & axles
| Item | Value | Tag |
|---|---|---|
| Gauge | 1435 | P/W |
| Wheel arrangement | 4-6-0, two outside cylinders | P §7.3 |
| Coupled wheel dia (tread) | 1880 | P §7.1.4 |
| Bogie wheel dia | 914 | P §22.3 |
| Bogie wheelbase | 1905 | P §22.1 |
| Bogie pivot → leading coupled axle | 2629 | P §22.2 |
| Leading coupled axle | X = −2134 (measured −2123; 7′0″) | D |
| Driving axle | X = 0 | — |
| Trailing coupled axle | X = +2578 | D |
| Bogie pivot | X = −4763 | P+D |
| Bogie axles | X = −5715, −3810 | P+D (measured −5720, −3829) |
| Coupled axle centre height | 940 | P (radius) |
| Bogie axle centre height | 457 | P (radius) |
| Coupled wheel type | Bulleid BFB disc-type ("Scullin" preferred) | P §24.2 |
| Tyres | Painting shows polished / white-rimmed tyres | painting |

## 2. Motion (running gear)
| Item | Value | Tag |
|---|---|---|
| Cylinder bore × stroke | 450 × 800 | P §7.9, §7.11 |
| Crank throw (main & coupling) | 400 | P (stroke/2) |
| Cylinder axis | inclined ≈1 in 23, line passes through driving axle centre | D (crosshead pin at 1075 high, X −3150 in drawn pose) |
| Connecting rod length (centres) | ≈3195 | D |
| Connecting rod | I-section, tapers to max depth at middle, ~180 mm deep | P §9.3, §10.2 |
| Coupling rod max depth | ≈190, tapering to ends both ways | P §10.2 |
| Main crankpin dia | 180 (con rod), 190 (coupling) | P §10.1 |
| Other crankpins | 115 | P §10.1 |
| Piston rod / tail rod dia | 90, **tail rods protrude through front cylinder covers** | P §7.11, §9.1 |
| Slidebars | "Alligator" type, supported from frame | P §9.2 |
| Valve gear | Walschaerts, crosshead arm drives union link | P §11, §11.2.4 |
| Valves | twin 175 mm piston valves per cylinder, side by side | P §11.1 |
| Steam lap / exhaust lap / lead | 65 / 18 / 7 (constant) | P §11.1 |
| Max cut-off | 75 % fore gear | P §11.1 |
| Expansion link | lightweight box type, approx X −1700, ~1450 high | P §11.2.3 / D |
| Valve travel, radius rod, link geometry | to be **calculated** from lap/lead/75 % cut-off at build time | I (derived) |
| Brakes | clasp brakes on all coupled wheels, double blocks; bogie braked | P §21 |

## 3. Body
| Item | Value | Tag |
|---|---|---|
| Front buffer face | X ≈ −7250 | D |
| Front of streamlined casing | X ≈ −6680 | D |
| Smokebox front (top casing) | X ≈ −6940 | D |
| Buffer centre height | ≈1004 (drawing) — **use DV standard buffer height** | D / I |
| Max width | ≤ 2667 (8′9″) | B / W |
| Max height | ≤ 3962 (13′0″) | B / W |
| Chimney top | 3914; double chimney in one casing, centred X −5118, ~1.2 m long | D, P §18.2 |
| Chimney height above smokebox | ≈440 | P §18.5 |
| Boiler centreline | 2617 | D |
| Boiler | all-welded, **no rivets**, Belpaire firebox, BR5 size | P §17 |
| Feedwater heater drums | 2 cylinders on top behind chimney, X −4270 … −1760, top 3667 | P §15.1 / D |
| Dome | X −834 … −62, top 3821 | D |
| Running board | ≈2015, high BR-style; streamlined skirt sweeps down to front | D |
| Smoke deflectors | German-type, black | P §18.5, painting |
| Air compressor | under **left** running board | P §23 |
| Feed pump | under **right** running board | P §23 |
| Combustion air preheater | under front of firebox, faces partly forward, ~1 m² | P §16 |
| Frames | welded plate, 32–38 mm | P §19.1 |

## 4. Cab
| Item | Value | Tag |
|---|---|---|
| Cab front (sloped spectacle plates) | X ≈ +2000 at waist → +2420 at roof | D |
| Cab rear | X ≈ +4964 | D |
| Cab roof | 3790 | D |
| Side window (2-pane) | X +2771 … +4061, 2481 … 3146 high | D |
| Door/rear opening | X +4130 … +4740, with small window, handrails at ~+4030 / +4880 | D |
| Cab side sheet bottom | ≈1150 | D |
| Cab floor height | 1350 | **I** |
| Interior layout | traditional steam layout, improved ergonomics | P §24.4 |

## 5. Livery (from the 2011 Robin Barnes painting)
| Part | Colour (approx.) |
|---|---|
| Body, boiler, cab, wheels | deep ultramarine / navy blue, ≈ `#1F2F6B` (lit ≈ `#3A4D69`) |
| Smokebox front, nose, lower front skirt | yellow ≈ `#E6B800` |
| Sweep stripe (nose → running board → cab) | orange-gold ≈ `#E8901C` |
| Chimney, smoke deflectors | black |
| Motion, rods | bright steel |
| Tyre rims | polished steel / white |

---

## 6. Cab controls (proposed, to match DV)
The 5AT is designed for **oil firing** (P §7.4). The sheet assumes oil, so there's no shovel and no firehole firing. *Check how our ALCo 1610 oil-fired conversion handled firing in DV before committing.*

| Control | Type | Notes |
|---|---|---|
| Regulator (throttle) | lever, multiple-valve | P §13 |
| Reverser | screw wheel or lever (DV-style) | I |
| Train brake (auto air) | brake valve handle | P: air brakes |
| Independent brake | handle | P §24.1 |
| Oil burner / fuel valve | valve wheel | replaces shovel |
| Atomiser steam | valve wheel | P §17.2 |
| Blower | valve wheel | |
| Injector / feed pump | valve(s) | P §15: feed pump on right |
| Cylinder cocks | lever | |
| Sander (air) | foot pedal or lever | P §24.1 |
| Whistle | pull cord/lever | |
| Dynamo / turbo-generator | valve | P §24.5 |
| Air compressor | valve | P §23 |
| Blowdown | lever | |
| Headlights | switch | P §24.5 |
| Gauges | boiler pressure, steam chest, brake pipe / reservoir, water glass(es), speedometer | I |

## 7. Decisions & open questions
1. **Fuel: OIL** (decided 2026-10-08). The cab has burner/atomiser controls; no shovel.
2. **Reverser: SCREW WHEEL** (decided 2026-10-08).
3. **Buffers and couplers:** drawing height (≈1004) or DV standard? DV standard is assumed.
4. **Coupled wheelbase:** the measured 7′0″ + 8′5½″ is a little off the BR5 figures I can recall, and I couldn't confirm the real BR5 numbers. The drawing value is used.
