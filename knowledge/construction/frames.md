# Frames and spans

[Construction index](README.md) · [Recorded outcomes](../evidence.csv)

## Fix two parallel members and keep a transverse hole free

On a stock 73507 beam running along Z, the center bore is along X. Even pitch offsets also take X pins. Odd offsets take Y pins.

1. Place 15459 arms at X = ±20 with origins at Y = Z = 0. Run two 77765 pins along X through Z = 0 and −40. [This fork](../examples/s1/13-span40.mpd) uses three 20 LDU layers per pin. Moving the second pin to −20 or −60 passed through solid plastic despite hitting the hole center.
2. To add a second axis, put two 32316 beams at (0, ±20, −20) and another 77765 at (0, 0, −20) turned −90° about Z. [Crossarms turned 90° around Y](../examples/s1/14-cross90.mpd) fit. Parallel and 45° poses also cleared.

**Geometry strong · Mechanics supported.** Six pin records in the fork and nine with the second pair of beams. All cited clear poses held. No continuous sweep or load rating was tested.

## Repeat a stepped connection without loose pins

Grille 30632 has built-in pins at X = ±20, Y = 0, projecting over Z = 0…20. Its parallel bores are at Y = −24 over Z = −40…−20. Translate each copy by **(0, 24, 40)** from the previous one. The receiving bores now cover exactly the preceding projecting tips.

**Geometry strong · Mechanics unresolved.** [Four-grille chain](../examples/s2/11-chain.mpd) gave six matches and cleared. A Z advance of 20 collided and 60 left zero insertion, despite an imported connection. The clear assembly moved.

**Alternative.** To terminate the pair in a beam, center 32316 or [73507](../examples/s2/12-roll0.mpd) at (0, 0, 10). Turn +90° about Y then +90° about world X. On the alternating beam an extra 90° local roll changes which holes face the pins and produced two collisions. Both clear beam poses also moved.

## Brace a six by eight pitch rectangle

Use center distances and hole axes together. Doubling 3–4–5 gives a ten-pitch diagonal and even offsets compatible with the alternating beam. Use five 73507 beams.

| Members | Origins | Rotation |
|---|---|---|
| Two side rails | (±60, 0, 0) | +90° about Z so the holes at Z = ±80 are vertical |
| Two crosspieces | (0, −20, ±80) | +90° about Y so the holes at X = ±60 are vertical |
| Diagonal | (0, 20, 0) | +36.86989765° about Y, taking local +Z to (0.6, 0, 0.8) |

At (±60, 0, ±80) put four 77765 pins turned −90° about Z. The diagonal joins the corners with X and Z of like sign. One pin section remains exposed at the other two corners.

**Geometry strong · Mechanics supported.** The [straight pin orientation](../examples/s1/15-brace.mpd) gave ten matches and held. A 1° diagonal error moved each end about 1.75 and caused two clashes. The exact version had fine flags of 0.11 at both ends. [Rotating only the two diagonal pins](../examples/s1/15-split.mpd) −4.06505° around world Y cleared both thresholds. The [pin sweep](../validation/clearance.md#angle-dependent-residuals) supports digital tolerance sensitivity. A physical pin-angle requirement remains unproven.

## Locate a straight cord by its ends

The end studs of 76384 lie at local X = ±100. Use **200 LDU between centers** despite the 11L description. On 47116 choose anchors (−90, 0, −70) and (30, 0, 90). Place the cord at their midpoint in XZ, Y = −8, with Y rotation −53.13010235°. The local X direction becomes (0.6, 0, 0.8).

**Geometry qualified · Mechanics limited.** [Diagonal](../examples/s2/20-diagonal0.mpd) matched both ends but one showed 0.11 LDU at the fine threshold. The [ten-pitch straight row](../examples/s2/20-row0.mpd) cleared both. On pads six by seven pitches apart the second end overshot by 15.61. A rigid one-ended import still held. No slack, tension or bending behavior was measured.

## Support a wide panel with four short feet

22578 has through holes on Y centered at Y = 14. Use the four XZ combinations (±80, 0) and (±80, −200). At each put 3673 at Y = 24 turned 90° around Z. Put 32184 at Y = 34 turned 90° around X, optionally followed by 90° about world Y. The pin center lies at the interface, 10 from either bore center.

**Geometry strong · Mechanics supported.** [Four feet](../examples/s3/05-feet90.mpd) held in either heading with eight records. One lower foot moved. Above the panel at X = −80, Z = 0, put the pin at Y = 4 and the block at −6. Only the [X-running arm](../examples/s3/04-side1turn90.mpd) cleared. The Z arm penetrated 4.06. For the terminal use 3001 at (0, −24, 0) or shift +20 on Z for a half-supported cover. A −20 shift hit despite matching four studs.

## Join raised bays across an odd tile repeat

Use the deck 4093c at the origin. For each bay center X = −120, 0, 120, set two 39266 walls at (X−10, −48, −50) and (X+10, −48, 50). Put 3958 at (X, −56, 0). The ±10 offsets register odd-length walls on the even deck. Moving Z to ±40 misregistered both wall interfaces.

Place three 80677s at local X = −40, 0, 40 and world Y = −64, Z = 0. Start the outer bays at 0°, 180°, 0° about Y. Start the middle bay at 180°, 0°, 180°. Add 3710 ties at (±60, −64, ±50). The clear outer strips let a tie cross each seam with four contacts.

**Geometry qualified · Mechanics limited.** [Repeated identical triplets](../examples/s3/50-tiles120.mpd) hit at both seams by 2.33. [Alternating bays with ties](../examples/s3/50-tie120z50.mpd) cleared and held. At Z = ±30 the ties hit the lobes. At 140 bay spacing identical triplets cleared without ties. Nova still separates the walls from the deck, even with the successful upper ties. The importer joined all 23 pieces. Verify that lower interface before using this as a structural span.
