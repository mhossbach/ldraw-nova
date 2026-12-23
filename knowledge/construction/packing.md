# Packing and small bores

[Construction index](README.md) · [Recorded outcomes](../evidence.csv)

## Pack two lobed elements closer than their width

Two 35473 flowers each span 74. Choose the arrangement by the space available and how much attachment evidence you need.

| Target | Placement and evidence | Confidence |
|---|---|---|
| Keep both on four studs | On 713b place upright centers at (−40, −16, −20) and (20, −16, 20). This gives a [three-by-two pitch stagger](../examples/s1/03-shift40.mpd). At the same 60 X spacing, Z differences of 0 and 20 still collided despite eight contacts. | **Geometry strong · Mechanics supported.** Eight contacts, clear at both thresholds, held. |
| Keep one straight row | On 6576 place 23945 stems at (±30, −40, −10). Center flowers at Y = −56, same XZ as the stems. [Turn both +27° about Y](../examples/s2/15-turn27-27.mpd). Equal turns of 26°, 28° and 40° also cleared both thresholds. | **Geometry qualified · Mechanics limited.** Held as one cluster, but Nova matched only the two stem bases. |

Turning just one flower 45° left 0.73 LDU interference. Equal turns at 24° still collided. At 25° and 45° the petals passed the default check but flagged at 0.1. At 30° and 35° the fine flags were at the stems. Keep both headings equal in the compact row. See [repetition tests](#repeat-a-lobed-pair-across-a-seam). The evidence does not establish a continuous range.

## Stack lobes around a common center

Use the vertical pitch of the body instead of its full stud-inclusive bounds. Put four flowers at Y = 0, −16, −32, −48 and turn them about Y by 0°, 45°, 90°, 135°. [The bare stack](../examples/s1/04-no-rod.mpd) held with three imported stud contacts. Nova found none.

**Geometry qualified · Mechanics limited.** At pitch 16 adding an 80 LDU bar 30374 through the centers left it unlinked, even after making the lower end flush (`s1/04-flush`). With the bar, 12 pitch collided and 20 separated all five pieces. Do not count the bar as a retaining shaft.

## Select insertion depth by the full profile

Use receiver origin Y = 0 and stud mouth Y = −4. The following coordinates specify the **inserted tip**. For upright 30374 the part origin is tip Y minus 80. For 57525 use −90° around X with the tail at the specified Y.

| Insert and goal | Tested clearance and limits | Confidence |
|---|---|---|
| Radius-4 bar through an open stud | Tip Y = 0 cleared flower 35473, timer 23945 and hilt 61199. At +6 only [the flower](../examples/s1/05-petal-deep.mpd) cleared. The timer narrows to radius 3.5 and the hilt closes at the stud base. | **Clearance only · Mechanics unresolved.** Two clusters in all six `s1/05` cases. |
| Stepped dart tail as a short insert | In [35473 at +3](../examples/s1/06-petal-back.mpd) or 0 the pose cleared and held. At +6 the shoulder region interfered by 1.04 despite a Nova pin match. Timer and hilt cleared at 0 only among those depths. | **Geometry qualified · Mechanics limited.** Simulator-only attachment for the clear flower poses. |

## Seat a fine peg without burying the shoulder

Small flower 3742 has a radius-2 passage from Y = −4 to +2. Place plume 87693 upright with its shoulder at Y = −4. Its 6 LDU peg fills that length. Placing the shoulder at the flower body plane instead gave 2.39 LDU interference.

**Geometry strong · Mechanics supported.** [Top entry](../examples/s2/16-mouth.mpd) matched, cleared and held. To expose the flower stud, [insert from below](../examples/s2/16-reverse.mpd) at Y = 2 with a 180° X turn. That version accepted a 3005 above in the geometry but moved in both global orientations. **Reverse mounting has unresolved mechanical validity.**

## Repeat a lobed pair across a seam

Use the **ordered pair of headings** along each direction. A heading that works beside a copy of itself may fail beside another successful heading.

- **Flowers at 60.** On 4093c, set seven 23945s at X = 10 + 60i for i = −3…3, Y = −40, Z = 30. Center 35473s at Y = −56. [All 27°](../examples/s3/48-equal.mpd) or all 40° cleared and held. [Mixing the two](../examples/s3/48-mixed.mpd) gave six 1.66 collisions. **Geometry qualified · Mechanics limited.** The importer matched 14 joints and Nova only the seven bases. This extends the earlier pair result with the same uncertainty about the center seat.
- **Splat tiles at 40.** On a flat stud field put 80677 tiles 40 apart along X, Y = −8 relative to the stud seats. Of all 16 ordered quarter-turn pairs only [0° then 180°](../examples/s3/33-0at180.mpd) and its reverse cleared. For an unchanged heading, [offset the middle of three by 40 along Z](../examples/s3/34-step40.mpd). A 20 offset was insufficient. **Geometry strong · Mechanics supported** for these fixed layouts.
- **Three rows.** On 743 turned −90° around Z use X = −40, 0, 40 and Z = −60, 0, 60. Use Y = −17 and the same 0°, 180°, 0° triplet in each row. [Nine tiles](../examples/s3/49-step60turn0.mpd) held. Each corner gets three matches and each other tile four. At 40 between rows, equal, reversed and quarter-turned outer rows all collided. **Geometry strong · Mechanics supported** at the tested 60 pitch.

For an odd number of tiles per module, [reverse the middle module](frames.md#join-raised-bays-across-an-odd-tile-repeat) to continue the alternation.
