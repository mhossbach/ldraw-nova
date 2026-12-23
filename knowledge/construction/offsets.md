# Offsets and opposing faces

[Construction index](README.md) · [Recorded outcomes](../evidence.csv)

## Shift a center by half a pitch in two axes

Choose a corner socket on a square pattern to keep the support on grid. Flower 35473 has bottom seats at local (±10, 16, ±10). For a stud at (−10, −40, 0), place the flower at (0, −56, 10). A neighboring stud at (+10, −40, 0) can occupy the other corner on the same row.

**Geometry strong · Mechanics supported.** [One corner](../examples/s1/02-edge.mpd) and [two corners](../examples/s1/02-corner.mpd) cleared and held. Two corners constrain yaw geometrically. Centering over one stud permits the [rotated layouts](packing.md) but loses Nova recognition of that interface (`s1/02-center`).

## Reverse stud direction across 2 LDU

Use the paired studs on both faces of wing 30231. With the wing at the origin, their XZ centers are (15, 65) and (−25, 145). The seat planes are Y = −1 and +1. Put 3005 bricks at Y = −25 above and Y = +25 below, rotating the bottom bricks 180° around X. Their studs point outward.

**Geometry qualified · Mechanics unresolved.** [Opposed bricks](../examples/s2/13-gap1.mpd) gave four potential matches, one cluster and no sampled collisions, but the pose moved. Offsets of zero intersected all four bricks. ±2 lost the matches. Preserve the 1 LDU face offsets even if the surrounding build uses full plate increments.

## Span two bosses without hitting the hinge

The same bosses are two pitches apart across X and four along Z. Translate a spanning plate by whole pitches to keep its sockets aligned while moving an edge out of the hinge envelope.

Use two 4 × 8 plates 3035 centered at (−15, ±9, 115). Turn the upper plate +90° around Y. For the lower plate first turn 180° about X, then +90° about Y. The near edge sits at Z = 35. Z center 135 also cleared. At 95 the edge reached Z = 15 and each plate collided near Z = 18 despite four confirmed matches. A half-pitch shift across X lost the two matches on a single plate.

**Geometry strong · Mechanics unresolved.** [Shifted plates](../examples/s2/14-away115.mpd) cleared both tolerances. If the footprint is fixed, [add four 3024 spacers](../examples/s2/14-risers.mpd) at Y = ±9 over the bosses and move the plate origins to ±17, Z = 95. That version also cleared, with some potential matches. Both moved in the hold test.

## Keep a pin collar out of a thin plate

Two 32316 beams centered at (±50, 18, 0) line up with 4262 holes at X = ±50. Stack the plates at Y = 0, −8 and so on. Their holes have little room for an enlarged pin shoulder. The [central collar of 3673](../examples/s3/43-laminate2.mpd) at Y = 8 hit the plate by 1.97 on both sides.

Use 77765 turned +90° around Z at (±50, −2, 0) to move the stop to the beam underside at Y = 28. Two and [four layers](../examples/s3/43-smooth4.mpd) cleared. At five, the plate face reached the other end of the 60 span and both tips flagged at 0.51.

**Geometry qualified · Mechanics limited.** The clear variants held as one imported cluster. Nova recorded invalid seating warnings and three optimistic groups. The arrangement demonstrates useful collar clearance. Axial retention needs independent confirmation.
