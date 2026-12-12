# Comparison table (written by `tools/table.py` from the JSON files of this record)

`physical_qualification` is false: CAD and calculation only. "not evaluated" means exactly that.

| Quantity | B3: baseline (issued record) | T1: tip: numerical correction | T2: tip: printable finish | F100: fold stop at 100 deg | C1: T2 + F100 (selected) | Note |
|---|---|---|---|---|---|---|
| leading edge runs one way to the tip | no | yes | yes | no | yes | a reversal is the hook |
| largest step back of the leading edge [mm] | 0.137 | 0.000 | 0.000 | 0.137 | 0.000 |  |
| leading edge off the defined section at the planform's stations [mm] | 0.300 | 0.058 | 0.058 | 0.300 | 0.058 |  |
| leading edge off the held section outboard of the last station [mm] | 0.771 | 0.012 | no held section | 0.771 | no held section | B3 and T1 hold the 0.98 R section to the tip; T2 and C1 follow the table to the tip radius |
| span whose edges differ from B3 by more than 0.10 mm [share of R] | 0 (B3's tip) | 0.0213 | 0.0220 | 0 (B3's tip) | 0.0220 |  |
| plan area of the outer 10 % of R / B3 | 1 (reference) | 0.9985 | 0.9516 | 1 (reference) | 0.9516 |  |
| outer blade mass - B3 [g] | 0 (reference) | -0.003 | -0.059 | not evaluated | -0.138 | F100's outer blade was not exported: its difference is the bite's volume below at the print density |
| outer blade centre of mass from the pin axis / B3 | 1 (reference) | 0.9992 | 0.9855 | not evaluated | 0.9841 |  |
| outer blade inertia about the pin axis / B3 | 1 (reference) | 0.9984 | 0.9714 | not evaluated | 0.9660 |  |
| rotor polar inertia / B3 | 1 (reference) | 0.9999 | 0.9974 | not evaluated | 0.9952 |  |
| fold end on the nominal solids [deg] | 86.70 | 86.70 | 86.70 | 100.00 | 100.00 | T1 and T2 carry B3's joint (B3's values in every joint row); F100 carries B3's tip (B3's values in every tip row) |
| what ends the fold | first contact of the two fold-side corners (no stop) | first contact of the two fold-side corners (no stop) | first contact of the two fold-side corners (no stop) | designed stop: pad on facet | designed stop: pad on facet |  |
| fold gained over B3's first contact [deg] | 0.00 | 0.00 | 0.00 | 13.30 | 13.30 |  |
| anything else touching before the stop | no stop | no stop | no stop | no | no | the joint built without pad and facet touches later than the stop; that angle is in the private record |
| assumed clearance elsewhere at the fold end [mm] | 0 (contact) | 0 (contact) | 0 (contact) | 0.5 normal distance (designed) | 0.5 normal distance (designed) |  |
| removed from the outer blade [mm3] | 0 | 0 | 0 | 63.8 | 63.8 | the bite; C1 carries F100's joint |
| removed from the inner blade [mm3] | 0 | 0 | 0 | 2.52 | 2.52 | the facet |
| outer blade's section on the shell outside the wall radius / B3 | 1 | 1 | 1 | 0.848 | 0.848 | the load path into the knuckle (a cylindrical cut) |
| plane cuts through the bitten corner, smallest / B3: area, in-plane modulus, out-of-plane modulus | 1, 1, 1 | 1, 1, 1 | 1, 1, 1 | 0.718, 0.592, 0.305 | 0.718, 0.592, 0.305 | the smallest affected sections; a plane there cuts tongue and corner apart, so they are not a beam's sections, but they are what the bite takes most of |
| inner blade's section on that shell / B3 | 1 | 1 | 1 | 0.997 | 0.997 |  |
| plane cuts wholly outside the knuckle's wall circle changed by the bite | no | no | no | no | no |  |
| opening torque at the fold end / B3 (reference speed) | 1 | not evaluated | not evaluated | not evaluated | 0.929 | cycle model, representative cases only |
| work of the opening torque over the fold / B3 | 1 | not evaluated | not evaluated | not evaluated | 1.177 |  |
| largest opening-impact energy / B3 over the cases run | 1 | not evaluated | not evaluated | not evaluated | 1.445 | the deployed stop takes it; impact stress unresolved |
| opens and seats in every case run | yes | not evaluated | not evaluated | not evaluated | yes |  |
| packed size, C1 at 100 deg against B3 at 87 deg [%]: length, width, height | reference | not evaluated | not evaluated | not evaluated | +0.00, -0.26, +1.24 | a separate outcome from the angle gained: the inner blades set the length. B3's row is the earlier record's; the two also differ by the tip. Sizes in millimetres are in the private package |
| the same bodies (C1's) at 100 deg against 87 deg [%]: length, width, height | not evaluated | not evaluated | not evaluated | not evaluated | +0.00, +0.36, +3.77 | what the angle alone changes: against the row above |
| smallest plan box area, the same bodies at 100 deg against 87 deg [%] | reference | not evaluated | not evaluated | not evaluated | +0.52 |  |
| outer blade after SolidWorks re-export: volume ratio, leading edge one way | not evaluated | not evaluated | not evaluated | not evaluated | 1.000001, yes |  |
| aerodynamic effect of the tip | reference | not evaluated | not evaluated | not evaluated | not evaluated | the rotor route's stations end at 0.98 R; the changed region lies outside it |
| structural evidence | no counted contact solution | geometric candidate: no solution | geometric candidate: no solution | geometric candidate: no solution | geometric candidate: no solution | the load-balance gate of the contact model is not repaired; nothing was solved for this record |
