# First print of the F1S printed-pin demonstrator: owner feedback (2026-11-26)

These observations belong to one kit and one print:

- **Kit:** `F1S_printed_pin_demo`, kit identity `9b023c27de8a`, design `13in-F1S` (`052b3fe9578c`).
- **Process, as declared before the print:** Bambu Lab P1S, Eco Smart Standard PLA. The settings actually used
  (nozzle, layer, walls, plate, slicer) were not reported.
- **Which package revision was printed** was not stated. The kit identity is the same for every revision of this
  package, and its geometry is the same in every revision within 0.0001 mm.

They are owner-reported observations of a hand-assembled printed-pin joint. They are not measurements, they are
not a trial record, and they are not applied to any design.

The same report is in [first_print_feedback.json](first_print_feedback.json) for the *Prototip* page. The page shows
it under this kit. On the F1S-R1 kit it only names the pin to start with (one notch, Ø3.80), and says that F1S-R1
has no observation of its own.

## What was reported

| Item | Observation | Status |
|---|---|---|
| One-notch pin (nominal Ø3.80 mm) | assembles in the joint and permits rotation by hand | reported by the owner; shown in two videos |
| Three-notch pin (nominal Ø4.00 mm) | did not fit | reported by the owner |
| Two-notch pin (nominal Ø3.90 mm) | result not confirmed | open |
| Printed pin diameters, hole diameters | not measured | open |
| Clip | installed on the pin in both videos | seen in the videos; installation and removal force not reported |
| Stop nose on the distal | attached to the blade by a narrow root | seen in the close-up photo |

## What the media show

- **Two phone videos (11.5 s and 5.2 s):** the assembled pair with a pin and a clip, turned by hand, first on a
  table and then held in the hand. They show that the joint rotates. They do not show the fold angle reached, the
  stop seating, the end play or any contact during the fold.
- **Photo of the distal:** the stop block stands beside the boss and hangs on a thin fin at its base (the part is
  seen in its printed, inverted orientation).
- **Photo of the coupon:** a one-notch pin sits in one coupon hole. Which hole it is cannot be read from the photo.
- **Photo of a pin head:** one notch on the rim.

## How this compares with the model

- **Pin fit.** The joint hole is Ø4.20 mm nominal, so the nominal diametral clearances are 0.40, 0.30 and 0.20 mm for
  the three pins. The Ø4.00 pin not fitting means the printed hole and pin together lost at least 0.20 mm. That is
  an inference from "did not fit"; no diameter was measured.
- **Stop root.** The photo is consistent with the CAD. Measured on the solid, the nose is fused to the distal
  through about 2.1 mm², against the 17.1 mm² the strength check had assumed. The review is in
  [README.md](README.md).

## What is still open for this kit

1. Try the two-notch pin (Ø3.90) in the first-print pair and report whether it enters by hand.
2. Measure the three printed pins and the joint hole with a caliper (two directions each).
3. Report which coupon holes each pin enters.
4. Return `deneme_kaydi.json` from the kit with the settings actually used. Until then no observation is classified.

## Source files (not committed; SHA-256)

| File | SHA-256 |
|---|---|
| `WhatsApp Video 2026-11-26 at 5.46.26 PM.mp4` | `9c17cad840f89b371bdee5b5d2beff37ebf1c15101693bd7e56b1675a11414ac` |
| `WhatsApp Video 2026-11-26 at 5.46.27 PM.mp4` | `786b3f3bbbcefd064aca39d014cff0a662d90b834fc26bc9baeed899b22db945` |
| photo: distal with the stop block | `1d6d0af756314f99ad1af549fdcac7eed58a05b906ddee3a671edb2bf58d5289` |
| photo: coupon with a pin | `054476ea99c538f39e0d68514b360e86c224e000307a7dfb771bae1d11996564` |
| photo: pin head | `f6056c1d29036791cb5797dcf8afe9c9b61c777a6fd04800db545334ae553b57` |

The photo hashes are of the images as received in the review session.
