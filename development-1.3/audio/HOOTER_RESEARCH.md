# Hooter: what real ones do (25 December 2026)

James chose voice A, British, on 25 December 2026; it is the hooter now in the source.

**Kinds.** A hooter is one wide, long bell with one note. Britain: Caledonian, then Stanier's LMS engines. America: Norfolk & Western's freight
engines, "noted for the squeaks and chirps produced when blown" (Wikipedia, Steam whistle). A forum post, seen only in a search summary, calls the two nearly the same in pitch.
No measured pitch or recording of a Stanier or N&W hooter was found: the measurements below are from other single-note steam whistles.

**Measured** in the browser from Wikimedia Commons recordings, none kept or used in the mod: `WWS SteamWhistle.ogg` (Prussian P8),
`Suling Tunggal.wav`, `WWS TractionEngineWhistle.ogg`. Echo at the recording place is part of these figures.

| | 1.3.0 hooter | Real |
|---|---|---|
| Wobble of the note | 2 cents | 6 to 20 cents |
| Unsteadiness of main tone / overtones | 6% / 7% | 16 to 40% / 26 to 60% |
| Overtones move | almost with the note | mostly on their own |
| Second overtone (2x) against the note | -27 dB | -15 to -25 dB |
| Steam, 4 to 8 kHz, against the note | -36 dB | -20 to -30 dB |
| Start | full pitch at once | P8 slides 745 to 830 Hz over about .4 s; traction engine squeaks at 2x just before it speaks |
| End | stops | sinks 30 to 60 cents while fading |

**Why it sounded flat.** 93% of the sound was one steady tone. Echo and reverb show up on sounds that change or are broad; a steady tone hides its own echo.

**Game.** `LayeredAudio` gives every layer its own volume curve and pitch curve; layers restart from the beginning of their clip when they rise above .01.
So `hooter_voices.py` uses four layers (steam, note, over, speak) and pitch from pressure times pull. Keep zero inertia and the reader order: pitch first, volume second.
Earlier decision kept: one note, never a chord.

`python hooter_voices.py OUT` writes the clips and `choose_hooter.html`.
