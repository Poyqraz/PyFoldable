# Second CT4 print: where the resistance can come from (hypotheses, not findings)

**Observation, statement and hypothesis are kept apart.** The record is `observation.json`. The owner says: the second
print is CT4, it was opened **by hand**, closing feels more difficult, roughness is suspected. The photographs (not seen
by the author of this note: the files were not found on this machine) are described in the task text as showing
different surface quality on opposite faces and irregular features around some holes and edges. Nothing was
measured. No cause is established below; each line says what would tell it apart on the bench.

## The contact surfaces of CT4 (from its CAD, joint `3294b58688e6`)

| Surface pair | Nominal relation | How it can resist a hand fold |
|---|---|---|
| Printed pin (Ø4.70 / 4.80 / 4.90, the one fitted is unknown) in three Ø5.20 holes: two cheeks, one tongue | 0.15 to 0.25 mm radial clearance | a ridge at a seam or at the crown of a horizontally printed hole; an oval hole that pinches at some angles; a pin with its own layer steps |
| Tongue faces (2.4 mm thick) between the cheeks' slot faces (slot 2.9 mm) | 0.25 mm each side | one face printed over support and rough; local warp; elephant foot at the edge that stood on the bed |
| Pin head and clip on the cheeks' outer faces | axial play set by the pin's groove | a clip or head that compresses the stack: friction on both outer faces, rising with clip force |
| Stop tail's flank on its wall, tail root in its pocket (radial gap 0.3 mm) | contact only in the open pose | breakaway from a seated stop; a tail that wedges; support residue in the pocket |
| Outer blade's shoulder around the cheek discs (radial gap 0.3 mm), face gap 0.3 mm | no contact | residue or warp closing the gap over part of the travel |
| Blade edges at the fold end | contact ends the fold | reached early if the edge geometry differs from CAD |

## Why closing could feel harder than opening (each is a hypothesis)

1. **The slot mouth on the fold side.** In the CT4 kit's issued pose the printed parts stand on the fold-side edge
   flat (how this second print was actually oriented is not known; the form asks). In that pose this is where the
   first layers are (elephant foot) and, in the reference slicing, where an outer brim runs between the cheeks. Folding moves the blade toward that edge, opening moves it away: residue or a narrowed mouth there would
   resist closing more than opening. *Tells it apart:* the resistance grows toward the folded end and a feeler finds
   the slot narrower at that mouth (form G3, Y2).
2. **Breakaway from the seated stop.** In the open pose the tail's flank lies on its wall. Leaving a seated,
   possibly rough flank needs a breakaway force that arriving does not. *Tells it apart:* the difficulty is in the
   first degrees from fully open and nowhere else (form T-rows at 0 to 5°).
3. **Different faces.** If one tongue face was printed over support and the other was a free wall, the rough face
   rubs on one cheek. This resists both directions, but the hand's push direction can press the blade onto the rough
   or the smooth side. *Tells it apart:* contact-transfer marks on one cheek only, and a change when the blade is held
   toward the other cheek (form R2, R3).
4. **The retainer.** A clip that closes the stack turns every face into a rubbing face. *Tells it apart:* the
   resistance falls when the clip is removed with the assembly supported (form P4).
5. **Holes.** A crown ridge or an oval hole binds at particular angles in both directions. *Tells it apart:* the pin
   alone, tried in each hole, turns unevenly (form P2).
6. **How the hand acts.** Opening and closing by hand use different grips, lever arms and gravity directions. Part of
   the difference may not be in the specimen at all. *Tells it apart:* the same lever and the same direction of
   gravity for both directions (form T, orientation noted).

Roughness is a plausible contributor, not an established single cause. A crack or a layer separation is not
diagnosed from photographs.

## What this must not be used for

- It is not a test of A1 or of any revision of the 660 mm rotor.
- No friction coefficient, torque or fold angle follows from it. The dynamics note uses assumed friction ranges and
  says so; this observation calibrates nothing.
- A short specimen has another mass, inertia and aerodynamic load than a complete outer blade: its behaviour in the
  hand does not validate self-deployment or self-closing of a rotor.

## What it asks of the next design (requirements, each traced to a hypothesis above)

| Requirement | From | In this record |
|---|---|---|
| The slot mouth on the fold side is not built on the bed with a brim inside it | 1 | the clevis is sliced without a brim; the slot mouth is inspected in the G-code |
| Sliding faces are designated: the tongue is guided by lands around the pin, not by whole faces | 3 | annular face lands on the cheeks (`face_land_mm`), 0.15 mm relief outside them |
| The working stop flank prints on its own layers | 2 | the tongue's pose is chosen for it; the cost is said |
| Tightening closes a metal stack and does not clamp printed faces | 4 | sleeve longer than the knuckle, washers on the sleeve's ends, shim rings for the play |
| Bores can be cleaned and are measured in two directions before anything else | 5 | bore crown stays an open point; the form measures it |
| Clearances are measured, then changed one at a time | all | the bench form; no global enlargement of gaps |
