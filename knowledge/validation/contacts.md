# Confirmed false matches

[Validation index](README.md) · [Recorded outcomes](../evidence.csv) · [Selected report fields](records/contacts.json)

These cases have an independent geometric reason to reject a reported mate. They establish the output discrepancy. The layer responsible for creating it remains unisolated.

## Rounded plate over a single stud

**Symptom.** In [the 16 LDU case](../examples/s2/18-stem16.mpd), Nova confirmed the 3005 stud and 66792 central socket with zero residual distance. The importer also reported a stud joint. One cluster held, with no reported interference even at 0.1 LDU.

**Contradiction.** The 1 × 1 brick is at (10, 0, 10). Its stud top is Y = −4. The plate is at (0, −16, 0). The central socket mouth from the inherited 68869 data is at local Y = 8, hence world Y = −8. The stud cannot reach it. At X = 10.1, Z = 10.25 the recorded ceiling was Y = −12. That leaves 8 LDU to the ceiling and 4 to the mouth.

![Measured section at the two placements](records/section.png)

**Control.** In [the 8 LDU case](../examples/s2/18-stem8.mpd) the stud met the ceiling along the measured line. Nova reported no match, the importer left a loose cluster and the hold failed. The same pattern occurred with a 2 × 2 center support. The section establishes contact along a line. Retention remains unknown. A full-width base can meet the deeper feet and needs separate review.

**Action.** Use the socket’s local plane at the intended support footprint. Check [saved section segments](records/sections.json) against the face coordinates. The mismatch is consistent with confusing overall depth and seat height. That explanation is unproven. The saved shadow position itself says 8.

## Pin ending at the bore entrance

**Symptom.** The importer reported four pin contacts and one cluster for [30632 against 32316](../examples/s2/12-gap20.mpd). Nova found no joint, warned `technic.invalid_seating` and returned `checks_passed: true`. The hold failed.

**Contradiction.** The two projecting pins cover Z = 0…20. The receiving beam centered at 30 covers 20…40. The intersection has zero length. The same outcome occurred with [a second grille](../examples/s2/11-step60.mpd) whose bores started at 20. Importer contact counts cannot turn end contact into engagement.

| Control | Recorded outcome |
|---|---|
| [Beam centered at 10](../examples/s2/12-gap0.mpd) | 20 LDU overlap of the axial intervals. Two Nova matches, one cluster. |
| [Beam centered at 31](../examples/s2/12-out1.mpd) | 1 LDU of air. Both tools lost the attachment. The importer found a floating cluster. |

**Action.** Along the common axis calculate `min(end₁,end₂) − max(start₁,start₂)` for the projecting shaft and usable bore. Reject nonpositive engagement. Positive length still requires compatible profiles, sufficient insertion and unobstructed shoulders. This is an import-stage discrepancy, before dynamics.

## Identical fingers in the same space

**Symptom.** [Two opposing 2452 leaves](../examples/s1/09-same.mpd) earned one confirmed primitive hinge record in Nova, one imported hinge and a successful hold. The separate interference stage failed with 1.99 LDU penetration.

**Contradiction.** Both three-finger patterns occupy the same intervals on the common axis. The reported Nova features are both `h2`. In the [2452 plus 4276b control](../examples/s1/09-mate.mpd) the two-finger `h1` fills alternate intervals. The match, material check and hold then agree.

**Action.** Compare occupied intervals and gaps before accepting the hinge. The identical-leaf case also records a rejected shadow feature. The surviving primitive match is visible in the report. Whether the rejection caused the false pairing is unknown.

## Axle records without a shaft

**Confirmed false match.** The [empty sandwich](../examples/s3/07-empty1.mpd) contains 32184 and two 6632 links. Nova gives four confirmed axle records. The importer gives twelve and one cluster. Neither interface contains a shaft.

**Independent check.** On X, the core spans −10…10. The cheeks span −20…−10 and 10…20. With no overlap beyond the common plane there is no insertion. Nova pairs the block’s two keyed holes with male features named `axlehol4@R3/axlehol4` and `axlehol4@R8/axlehol4`. The library names this primitive “Technic Axle Hole Open One Side”. This identifies the offending records. The precise cause of the classification and the importer’s internal rule remain unknown.

**Control.** [Add two 4519 shafts](../examples/s3/01-clock0.mpd). Six shaft-to-part records join the four spurious ones. In the [three-layer stack](../examples/s3/02-layers3.mpd) instances 3 and 6 start at absolute X = 30. Nova still pairs them with both shafts, whose bounds end at 29.5. The [longer shafts](../examples/s3/02-long.mpd) reach 39.5. Both stacks give 50 confirmed records. This extends the zero-insertion warning to confirmed Nova axle records.

**Action.** Require a real projecting member and positive engagement at every intended layer. Remove hole-to-hole edges from your assessment even when clearance and connectivity both pass.

## An importer bridges a butt joint

In the [two-sided rack](../examples/s3/42-rack0.mpd), occurrences 0, 2 and 3 end at or before X = 20. Occurrences 1, 4 and 5 begin there or later. The opposed pin tips meet at the seam. No part traverses it. Nova reports two groups. The importer reports 20 matches and a single main cluster. This confirms a support discrepancy. The specific inferred edge is unknown.

[Adding a center pin](../examples/s3/42-through.mpd) puts a continuous shaft through both beams at Y = Z = 0. Nova now reports one confirmed group. Both versions moved. A change in connectivity alone cannot predict a hold.
