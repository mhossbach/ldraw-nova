# Hubs and axles

[Construction index](README.md) · [Recorded outcomes](../evidence.csv)

## Fit a wheel and one beam on a long round pin

Allocate the pin length by **occupied intervals**. Center end-stop pin 77765 on X = 0 with its axis along X. Put beam 32316 at X = −20 turned −90° about Z and round-bore rim 55981 at X = 10 turned +90° about Y. Keep Y and Z zero. The beam occupies −30…−10 and the rim covers −10…30.

**Geometry qualified · Mechanics limited.** The [horizontal unit](../examples/s1/11-round.mpd) matched three sections and cleared but moved after 1.58 seconds. Turning the whole group ±90° about Z gave two successful vertical holds, including [rim down](../examples/s1/11-rim-down.mpd). The library flags 55981 as needing work. Cross-bore 55982 collided by 2.66 on this pin. Rolling performance is unknown.

## Seat a short keyed axle against a rim

Check the face that approaches the shoulder as well as the keyed overlap. With 32558 at the origin, its axle runs along +Z from 10 to 30. Turn 55982 180° about Y at (0, 0, 30) to bring the flush face against the shoulder. Keep the cross sections aligned.

**Geometry strong · Mechanics supported.** [Flush entry](../examples/s1/12-flush.mpd) and an additional 90° local Z turn cleared and held. A 45° turn clashed by 2.68. With the rim unturned at Z = 10 the same keyed interval matched, yet the recessed side collided by 2.70. On [the blade root](../examples/s2/08-hub55982.mpd), the same flush approach still gave 2.66 LDU interference.

## Fill adjacent axle positions without blocking the next fitting

Use blade 89509’s local coordinates. The four axles project along ±X in rows at Y = 0 and −20, Z = 0. Center 585 bushes at X = ±20 in both rows. Rotate the positive-X bushes +90° about Y and the negative ones −90°. Their 20 LDU diameter fits the 20 center pitch.

**Geometry strong · Mechanics unresolved.** [Four bushes](../examples/s2/09-bushes.mpd) cleared both thresholds. Two neighboring 53585 balls, about 25.6 across, overlapped by 3.33 per side. A ball beside a bush still interfered by 1.58. For ball ends, [use opposite sides and different rows](../examples/s2/09-opposite.mpd), rotating the balls by ∓90° about Z at X = ±20. These example files rotate the entire blade −90° about Z. All moved under gravity.

## Retain two perpendicular pin holes at the same root

Move the supports away from the widening blade. Keep all four bushes in place. Put 32316 spars at (0, 20, ±20) turned +90° about X. Center 77765 pins at (0, 0, 0) and (0, −20, 0), turned −90° about Y. The pins run along Z through both spars and the root.

**Geometry strong · Mechanics unresolved.** [All six mounts in local coordinates](../examples/s2/10-upright.mpd) cleared at default tolerance with 18 contact records. Spar centers at Y = 0 and −20 hit the blade by 0.75 and 1.20 respectively. Upright and side poses moved after 0.14 and 0.02 seconds. This is a compact mounting layout. For a tested freestanding alternative, use the keyed ends below. Assembly order remains untested.

## Stand a blade on its keyed ends

Use the lower pair of blade axles for legs. This changes the load path from the pinned spars above. All coordinates are relative to upright 89509.

1. Keep bushes 585 at (±20, −20, 0), turned +90° about Y. Put two upright 32184 blocks at (±20, 20, 0). Their top holes meet the blade at Y = 0. Turning them upward hit both the blade and bushes.
2. Run 32073 along X at (0, 40, 0). Its nominal interval is −50…50.
3. Mount two more 32184s at (−40, 40, −20) and (40, 40, 20). Turn them −90° and +90° around X respectively. They share the shaft and extend to opposite sides in Z.

**Geometry strong · Mechanics supported.** [Opposed feet](../examples/s3/24-opposed.mpd) held for five seconds. The [same-direction control](../examples/s3/24-forward.mpd) also cleared with 12 contacts but moved at 0.06 s, as did its reverse. Leg-only support moved at 0.49 s. The [pinned stand with wide skis](../examples/s3/13-rail100.mpd) moved at 0.16 s.

**Alternative.** [Four shoes](../examples/s3/25-shoe40.mpd) held with 3707 at the same shaft center. Use X = ±40 for the +Z pair and ±60 for the −Z pair. Moving both pairs 20 farther out also held but left only about half of the outer bores on the shaft. Favor full coverage. No disturbance or strength test was made.

## Sandwich a core while keeping a transverse pin free

32184 has X axle holes at Y = ±20 and a Z center bore. The two end holes of 6632 share that 40 spacing. Rotate each thin link −90° around Z then −90° around X and place it at (X, −20, 0). Use X = ±15, then ±25 and optionally ±35. Put two axles parallel to X through the end holes at Z = 0.

**Geometry qualified · Mechanics limited.** With n layers on each side the nominal length is 20 + 20n. Use [4519 for two](../examples/s3/02-layers2.mpd) or [3705 for three](../examples/s3/02-long.mpd). Axle rolls 0° and 90° cleared with one layer. A 45° roll clashed. The individual stacks moved. [Two cores](../examples/s3/03-offset0.mpd) centered at Z = 0 and 20 held with 3673 through Z centered at 10. Shifting the second core 20 across X hits a perpendicular bore. Ignore [spurious axle records between bare holes](../validation/contacts.md#axle-records-without-a-shaft) when estimating support.
