# Tooth clearance on a stud grid

[Construction index](README.md) · [Recorded outcomes](../evidence.csv)

## Register a diamond of studs with a square

The four studs of 641 are at (±14.14, 0) and (0, ±14.14) in its XY plane. Their seat is Z = −9. A 45° turn around Z brings the components to about ±9.9985. Then turn −90° about X to face up. Set 80677 at (0, −17, 0). Its four sockets at Y = 8 land on the stud plane.

**Geometry strong · Mechanics supported.** [Four-point cap](../examples/s3/28-splat45.mpd) gave four residuals of 0.00214 LDU or less. Zero and 90° lost all four matches and collided. For a larger field use [743 turned −90° about Z](../examples/s3/29-shift60.mpd). At Z = 0 the same tile got four contacts at X = 0, 20, 40 or 60. At 80 only two remained.

## Pack fixed wheels at four pitches

Place four 641s at (±40, 0, ±40) with the **same** 45° then −90° rotations above. Put 3958 at (0, −17, 0). At 80 spacing the teeth interleave across X and Z. Keep the orientation identical through the row, even though the sockets alone allow quarter turns.

**Geometry strong · Mechanics supported for fixed mounts.** The [square](../examples/s3/32-loop45.mpd) held with 16 contacts. Changing the diagonal corners to 135° or −45° caused four collisions. In [one row](../examples/s3/31-row80same.mpd) 60 spacing was too close. At 100 both tested relative headings cleared. The common plate fixes the wheels against rotation.

## Fit unlike teeth at seven pitches

The selected 743 is an alias. Its library transform from 643 is Y(−90°). Keep the reference and the compensating rotation together. Products act right to left.

| Part | Origin | Rotation for the fixed display |
|---|---|---|
| 641 | (0, 0, 0) | X(−90°) Z(45°) |
| 743 | (140, 0, 0) | X(−90°) Z(270°) Y(90°), equivalent to Z(−90°) |
| 2445 | (80, −17, 0) | Identity |

**Geometry strong · Mechanics supported for fixed mounts.** [Both under one plate](../examples/s3/30-clock270.mpd) held. All four sampled large-gear quarter turns gave 18 matches. Only 270° cleared. Tooth phase and socket alignment are separate conditions.

**Clearance only · Mechanics unresolved for motion.** In the [uncapped XY study](../examples/s3/27-pair3.mpd), use Z(a) on 641 and Z(−14a/35) Y(90°) on 743 with the same centers. Nine poses with a = 0…360°/14 in eight equal intervals cleared both checks. An extra half tooth (180°/35) on the large wheel caused penetration in [three controls](../examples/s3/27-wrong2.mpd). At a = 0, 135 spacing also collided. The loose pair supplies no bearings, continuous mesh test or torque evidence.
