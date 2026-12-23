# Disputed or missing connections

[Validation index](README.md) · [Recorded outcomes](../evidence.csv)

Treat the following as **suspected coverage or interpretation issues**. The outputs differ, but the sessions did not prove which representation describes physical retention.

## Recognition changes with hinge angle

Keep the 2452 and 4276b round ends concentric. The original fixed leaf is at (−20, −4, 0) and the moving leaf starts at (30, −4, 0). The pivot runs along Z through the origin.

- [2° tilt](../examples/s2/04-small-two.mpd) still matched and held. [5°](../examples/s2/04-plate5.mpd) and [90°](../examples/s1/10-bare90.mpd) cleared the material test but lost recognition in both tools and failed the hold. At 5° the same loss occurred with 2433 and 4319 replacing the fixed leaf.
- The part summaries placed representative points 17 and 27 LDU from the plate centers. The circular ends in the hinge primitives give 20 and 30. [Using 17 and 27 directly at 90°](../examples/s1/10-port90.mpd) gave 3.04 LDU penetration.

**Action.** Distinguish a representative connector point from a rotation axis. Use concentric knuckles for a geometry study and keep the articulated joint unresolved if the importer splits it. The samples bound a change in recognition. The exact angular tolerance and physical stop remain unknown.

## Center seat missing from one graph

On [one centered hourglass](../examples/s1/02-center.mpd), Nova found only the base joint. The importer found two and held. With [one corner socket](../examples/s1/02-edge.mpd), both found two. The center bore of 35473 has a different profile from the four corner sockets.

On [four centered flowers](../examples/s1/04-no-rod.mpd) at 16 LDU pitch, Nova found zero contacts and the importer found three stud joints. [Adding the central bar](../examples/s1/04-pitch16.mpd) did not add an imported attachment. The rod was unlinked.

**Action.** Identify every edge needed in the connection graph. Prefer the corner sockets where feasible. Report the centered seat as simulator-supported with unresolved clutch. A shaft visible through a stack does not establish a load path.

## A deeper placement gains a match and collides

A 57525 dart in 35473 at [tail Y = 6](../examples/s1/06-petal.mpd) received a confirmed Nova pin match from a shadow feature and a Technic override. The interference stage measured 1.04 LDU penetration. At [tail Y = 3](../examples/s1/06-petal-back.mpd) material cleared, the importer still counted a pin and the assembly held, while Nova found no match.

**Action.** Check the complete stepped profile and first projecting material against the receiver mouth at Y = −4. A nominal 7.5 LDU narrow section cannot justify a 10 LDU insertion. Treat the shallower placement as a fit candidate only.

## Internal transform warnings

[Inverted slope with fillers](../examples/s2/17-fill2.mpd) logged `connection.invalid_transform` on the inherited `stud2a.dat` feature. All eight Nova records were potential. The importer counted eight confirmed stud contacts and the pose held. A similar warning points to `h2.dat` on [the flat hinge](../examples/s1/09-mate.mpd), where a primitive match survived.

**Action.** Read the diagnostic path, feature ID, instance coverage and surviving contact sources. Check the MPD placement matrix separately. A rejected nested feature establishes partial connector coverage. It does not by itself show a reflected assembly placement or prove a defect in the metadata. Avoid moving a correctly placed part solely to silence that warning.

## Recognized by one graph only

**Observed differences, unresolved causes.** Check the expected joint pair by pair. A single imported cluster can combine good and uncertain seats.

| Probe | Observations and decision |
|---|---|
| [Wall on deck](../examples/s3/35-wall190.mpd) | 39266 at X = 190 on 4093c has no Nova matches, five imported matches, clear material and a hold. At X = 10 there were only three importer records. On the [tied bays](../examples/s3/50-tie120z50.mpd) Nova joins the upper assembly with potential contacts but leaves the deck separate. Treat support through the wall bottoms as provisional. |
| [Four thin plates](../examples/s3/43-smooth4.mpd) | The stack spans Y = −24…8. The 77765 pins span −32…28, including the beam. Nova warns `technic.invalid_seating`, claiming an overrun, and only connects the pins to beams. Inspect the claimed feature interval separately from part bounds. The importer joins all eight parts. Neither verdict establishes retention. |
| [Molded pipe pin](../examples/s3/16-rear20.mpd) | No port appears on 40620 in the saved part summary. Both graphs miss it. A 0.25 fine interference at the panel leaves the physical fit open. The plain 71137 tail [in a clip](../examples/s3/17-tail20.mpd) clears but also has no match. A cylindrical appearance does not establish a bar interface. |

## Generic ball matches do not settle size or approach

Both systems paired socket 3613, marked radius 8, with [53585](../examples/s3/08-ball53585.mpd), marked radius 13. The pair held with 3.50 LDU interference. Even the [size-8 plate ball](../examples/s3/08-ball3731.mpd) interfered by 1.00. The size mismatch is observable. Whether the matcher omitted a size constraint and whether the smaller socket could flex remain unresolved.

Use a comparable end with a different approach before blaming the sphere. On 2739a two [axial posts](../examples/s3/44-ends100.mpd) clash by 1.34. With fixed centers and [perpendicular posts](../examples/s3/47-post90.mpd) both checks clear. At [60°](../examples/s3/47-post60.mpd) the default passes but both ends flag at 0.12. Each pose held with two matches.

## Missing ports after a library update

**Confirmed environment dependency.** The setup downloads the current official library. Reviewed Technic entries depend on an exact expanded geometry fingerprint. A registry entry can exist and still be unavailable for the installed shape. A flex port can also be rejected on a different revision. This is separate from the nested transform diagnostics above.

During the operational checkout check, the baseline and the knowledge environment both rejected reviewed pin 2780 in the named-frame test. The registry expected a geometry digest starting `8bd50ea5`, while installed geometry gave `e46d072d`. The control beam 32523 matched its registry digest. The flex tests also reported a revision discrepancy for `2797c01-f1.dat`. These are observations for the installed library at verification time. Later releases may differ.

**Action.** Check `./ldraw-agent doctor` for paths carried over from another clone. Inspect `./ldraw-agent part 2780 32523` and any `technic.unreviewed_parts` diagnostics. To check the exact gate on the installed revision, run this from the checkout root after setup.

```sh
.venv/bin/python - <<'PY'
from ldraw_tools.common import get_parts
from ldraw_tools.technic import definition, reviewed
parts = get_parts()
for code in ("2780", "32523"):
    print(code, "registered", reviewed(code), "accepted", definition(parts.geometry(code)) is not None)
PY
```

If a named port is unavailable, record that limitation and inspect actual geometry. Do not infer that the part lacks a physical hole or force a named joint by changing registry data.
