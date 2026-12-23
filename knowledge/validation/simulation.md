# What a simulated hold establishes

[Validation index](README.md) · [Recorded outcomes](../evidence.csv)

## A loose part can pass

**Method limitation.** The stored five-second test allows 2 mm of displacement. It checks motion under a particular imported scene, including contact with the floor. Examine `import.json → connections` and `check.json → stages.support` before using the hold.

- [Bar resting in a flower](../examples/s1/05-petal.mpd) passed overall. The importer found no connector, support reported one main and one loose cluster, and maximum motion was about 0.54 mm. No demonstrated grip.
- [Raised short-span cord](../examples/s2/20-short8.mpd) passed with one cluster. Three stud records represent two pads on the base and only one attached cord end. The 200 LDU endpoint span overshoots the target by 15.61. The stock straight part is a rigid surrogate. Verify **both** ends.
- [Filled cap](../examples/s2/17-fill2.mpd) and [empty cap](../examples/s2/17-fill0.mpd) both held. Only the filled case offers the inner pair of seats. Require each intended connection independently.

## A connected assembly can move

[Horizontal wheel and beam](../examples/s1/11-round.mpd) had three Nova matches, one cluster and no reported interference. It crossed the motion limit after 1.58 seconds. [Rim down](../examples/s1/11-rim-down.mpd) and [beam down](../examples/s1/11-beam-down.mpd) held after rotating the entire group ±90° around Z. The local fit stayed the same.

**Action.** Identify the supported surfaces and read `hold.moved_parts`, `held_s` and numerical warnings. A displacement report alone does not distinguish rolling, tipping, settling and separation. If a joint was never imported, motion does not test its real retention.

## Friction can hide a missing restraint

The [left](../examples/s2/02-left.mpd), [right](../examples/s2/02-right.mpd) and [both](../examples/s2/02-both.mpd) loaded bin assemblies all passed the ordinary hold. The recorded follow-up measured peak absolute joint excursion during the first second from rest, with only hinge friction loss changed in memory.

| Hinge friction loss, N·m | One clip, either side | Two clips |
|---:|---:|---:|
| 0.01 | 0.0161° | 0.0156° |
| 0.001 | 18.2392° | 0.0842° |
| 0.0001 | 73.6929° | 0.3272° |
| 0 | 79.8845° | 0.3531° |

**Finding.** The two-clip import includes an equality constraint closing the loop. It constrained rotation even without hinge friction. At zero friction one clip ended near −4.39° despite the nearly 80° peak. Use [peak and final measurements](records/gravity.csv) for the appropriate question. The default friction is uncalibrated. These numbers do not predict a physical swing.

## Limits inherited from the saved scenes

The importer treats mated studs and keyed axles as rigid with no clutch limit. Hinges, clips and pins use joint friction. Slide hints are ignored. Collision hulls omit studs and fill cavities. Some parent or overlapping attached-body contacts are excluded. Mass and inertia are estimates.

Consequently the hold cannot certify that a joint snaps together, flexes safely, slides, survives pull-out or travels continuously. Keep material sampling, connector matching, support and dynamics as separate results.

## Compare support changes at fixed local engagement

On [both feet forward](../examples/s3/24-forward.mpd) and [opposed feet](../examples/s3/24-opposed.mpd) the blade assembly gives 12 Nova matches, 20 importer matches, one main cluster and no reported interference at either threshold. Only the opposed stance held. Both feet pointing backward also moved at 0.06 s. This isolates stance as a useful design variable for these placements. The test does not establish resistance to a side load.

A second trap is the unit being held. The [fixed gear square](../examples/s3/32-loop45.mpd) is rigidly attached to a common plate. A successful hold here supports a static decoration. It says nothing about a free gear train. Use separate bearing, clearance and travel evidence for working mechanisms.
