# Pivots and suspension

[Construction index](README.md) · [Recorded outcomes](../evidence.csv)

## Fold two plates about a handle

With 60478 at the origin, its handle runs along Z through (30, 2, 0). Face clip 63868 toward it at (60, 0, 0) turned 180° around Y. Rotate the entire clip plate about that line. Keep the pivot fixed while changing both origin and orientation.

**Geometry strong at the cited forward poses · Mechanics supported forward, unresolved in reverse.** From straight, negative Z rotations of [90°](../examples/s1/07-fold90.mpd), 120° and [130°](../examples/s1/07-fold130.mpd) cleared and held. At 140° the clip still matched but material overlapped. In reverse, [positive 90°](../examples/s2/03-reverse90.mpd) cleared both thresholds, 120° flagged at 0.1 and 130° collided at default. All reverse poses moved. These snapshots leave the end stops unknown.

## Choose complementary hinge fingers

Mate a three-finger 2452 with two-finger 4276b. For a Z pivot at the origin set 2452 at (−20, −4, 0), Y rotation −90°, and 4276b at (30, −4, 0), Y rotation 180°. Use the centers of the rounded knuckles for clearance studies. The 17 and 27 offsets from the part summaries produced an overlap at 90°.

**Geometry strong flat · Mechanics supported flat, unresolved folded.** [Flat pair](../examples/s1/09-mate.mpd) and tilts to 0.1°, 1° and 2° about negative Z held. At 5° the match disappeared. The bare 105° pose cleared, but [adding tooth 61406](../examples/s1/10-swing105.mpd) interfered with the fixed leaf. At 120° the leaves themselves hit. Do not infer a working travel range.

**Alternatives.** Keep 4276b fixed. [Long bar 4319](../examples/s2/04-long0.mpd) at (−10, −4, 0), turned −90° about Y, held flat. Short bar 2433 at (−36, 0, 0), turned −90° about Z, cleared flat but moved. Two identical 2452 leaves and a 2452 facing bucket 784 both collided. Check which intervals contain fingers as well as the axis.

## Carry a plate on a narrow bar

Reserve space at the ends. Turn 4319 +90° about Y at (0, −4, 0), putting its shaft on X. Use two 63868 clips at (10, −2, 30) and (110, −2, 30), each turned +90° about Y. Bridge the studs with 3795 at (60, −10, 30).

**Geometry strong · Mechanics supported.** [Centered clip span](../examples/s2/05-start10.mpd) gave two clip and four stud contacts. With separation fixed at 100, starting at 0, 20 or 30 instead of 10 hit an end feature. Sliding under load remains untested.

## Suspend a bin without relying on hinge friction

Bin 92926 has parallel Z handles at X = ±30, Y = 10. Put 63868 clips at (±60, 8, 0), turning the positive-X clip 180° about Y. Solve bridge clearance independently of the six-pitch center spacing.

- **Compact cover.** With 713b centered at (0, −8, 10), use outward-facing 60478 spacers at (±60, 0, 0). [One plate of relief](../examples/s1/08-lift8.mpd) worked with the bin on the floor. Four timers also worked at 40 relief.
- **Free suspension.** A 2445 bridge at 8 relief still hit the lip by 2.19. Stack two 3023b at each clip at Y = 0 and −8. Center 2445 at (0, −16, 10). [Three courses of 3003](../examples/s2/01-legs3-rise16.mpd) at X = ±100, Z = 10 and Y = −8, 16, 40 leave 16 under the bin. Two courses leave the piers short of the floor.

**Geometry strong for these layouts · Mechanics limited.** [Five-course piers and two bricks under the bin](../examples/s2/02-both.mpd) held. So did either single clip at default friction. In the [zero-friction runs](../validation/records/gravity.csv), one clip allowed nearly 80° peak rotation versus 0.353° for both in the first simulated second. Use both to constrain rotation. Some spacer contacts were potential and the simulator models the second handle with a loop constraint. No physical capacity was established.

## Put two clips on a short shaft

The 47994 clips lie at (−30, ±10, 0) along Y, each 8 wide. Cover the full interval −14…14. Put 57467 at X = −30, Z = 0. Its 44-long stem extends from origin Y minus 44 to origin Y. Full coverage therefore requires origin Y between 14 and 30.

**Geometry strong at sampled full seats · Mechanics limited.** At 14, 20 and [30](../examples/s3/38-tail30.mpd) both clips registered and cleared. Only 30 held. At 10 one jaw has partial coverage. At 34 material collided by 2.38 despite two records. For two brackets use an 80-long 30374 at Y = −40. [Opposed clips 50 apart](../examples/s3/41-bands50.mpd) span 78 between outer edges. At 60 separation the end clips overhang. Both moved.

**Mounting option.** The two integral pins project 20 along +X at Y = ±20. On [limb 50922](../examples/s3/39-left40.mpd) turn the bracket and harpoon +90° around X and translate by (−10, −60, −40). This seats the outer holes of a three-hole row. Shifting Z to −50 collided by 4.34 despite more matches. **Geometry qualified · Mechanics unresolved.**

## Join two balls while clearing both stems

Use 2739a along Z. Its socket centers are (0, 0, 0) and (0, 0, 100). Both openings run through Y. Aim the stems through them. For 3731s with balls on local (0, 4, −40), place one at (0, 40, −4) with X(90°) Y(180°), the other at (0, 40, 104) with X(−90°).

**Geometry strong · Mechanics supported for this pose.** [Perpendicular stems](../examples/s3/47-post90.mpd) and 75° tilts cleared both thresholds and held. At 60° two 0.12 flags appeared. [Axial stems](../examples/s3/44-ends100.mpd) hit twice by 1.34. Rolling the link alone failed to clear them. This result does not transfer to socket 3613, which interfered with both tested radius-8 ends.

**Alternative with through holes.** Stack 4262 at Y = 0 and 8. At (±50, 0, 0) turn 2736 +90° around Z. Put the link at (−50, −12, 0) turned +90° around Y. [Two layers](../examples/s3/45-link2.mpd) cover 16 of about 17 shaft LDU and held. A third extends beyond the shaft. **Geometry qualified · Mechanics limited.** Axle retention in these round holes is unproven.
