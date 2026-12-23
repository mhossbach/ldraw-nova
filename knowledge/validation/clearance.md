# Clearance and numerical sensitivity

[Validation index](README.md) · [Recorded outcomes](../evidence.csv)

## Matched joints can coexist with real interference in the model

**Coverage limitation.** Nova’s recorded geometry methods include bounding boxes, oriented separation and selected rectangular body tests. The reports mark physical validity unproven. A box overlap can be an ordinary seated stud. A passing assembly can still have a material collision.

| Case | What the recorded outputs establish | Check first |
|---|---|---|
| [Two flowers](../examples/s1/03-shift20.mpd) | Eight stud matches and a hold. Petals still penetrated 1.98 LDU. | Check neighboring parts that share a support. |
| [Clip at 140°](../examples/s1/07-fold140.mpd) | One clip match and a hold. The plates penetrated 0.64 LDU. [130°](../examples/s1/07-fold130.mpd) cleared both thresholds. | Test the whole moving leaf, including studs and payload. |
| [Wing between plates](../examples/s2/14-double.mpd) | Four confirmed contacts, two 2.48 LDU collisions near the thick root. [Shifting the plates](../examples/s2/14-away115.mpd) kept four contacts and cleared. | Locate the deepest point away from the matched sockets. |
| [Wrong hole direction](../examples/s1/13-span20.mpd) | All parts belonged to one confirmed group. Nova also raised `technic.through_solid` and material interference was 2.86 LDU. | Inspect every occupied hole axis, even when another pin already connects the group. |

**Action.** Use the interference pair IDs and measured coordinates. In these sessions `--all` continued after failure. A later hold cannot rescue a collision. The recorded depth is the deepest sampled point inside material. It is not guaranteed to equal a resolving translation.

## Angle-dependent residuals

**Observed.** Each [five-pin bank](../examples/s2/06-bank00.mpd) has 77765 pins through three layers of 32316 beams. Across [80 recorded angles](records/pins.csv) all default tests passed. At 0.1 LDU the 9° and 13.5° samples in every 22.5° interval flagged the three layers at 0.15, 0.11 and 0.11 LDU. The same two positions always received these angles, so the sweep alone cannot isolate angle.

| Control at 0.1 LDU | Flagged pairs |
|---|---|
| All five at [0°](../examples/s2/07-zero.mpd) or [9°](../examples/s2/07-nine.mpd) | 0 or 15 respectively. The effect followed all positions. |
| Middle layer rotated 9°, central pin at [0°](../examples/s2/07-turn0.mpd), [4.5°](../examples/s2/07-turn45.mpd), [9°](../examples/s2/07-turn90.mpd) | Middle layer only, none, then the outer two layers. |

**Suspected explanation.** Relative orientation matters. The repeating interval is consistent with polygonal facets. The data cannot isolate meshing, surface sampling and modeled pin details. There is no demonstrated real-world requirement to angle a round pin.

**Decision.** Keep center error separate from pin rotation. The [exact diagonal](../examples/s1/15-brace.mpd) had two 0.11 LDU fine flags that disappeared with [pin rotation alone](../examples/s1/15-split.mpd). A [one-degree brace error](../examples/s1/15-one-degree.mpd) moved the hole centers, lost two matches and caused 1.67–1.68 LDU interference at default tolerance. Correct the brace geometry in the latter case.

## Thresholds are not resolution

The material checker used samples roughly 1 LDU apart and face orientation to infer inside versus outside. Thin intersections or inconsistent winding can escape detection. A repeat at 0.1 instead of 0.5 LDU changes the reporting threshold while leaving the sampling distance unchanged.

Read the **identity** of the flagged pair. At equal 25° flower turns the [fine residual](../examples/s2/15-turn25-25.mpd) was between petals. At 30° the two residuals were at flower-to-stem interfaces. At [27°](../examples/s2/15-turn27-27.mpd) neither threshold reported a pair. Those samples support a discrete pose only. Values printed as 0.10 can reflect rounded reports.

## More records can accompany a worse fit

- [Limb, correct row](../examples/s3/39-left40.mpd) gives two pin and two clip records. After [shifting 10](../examples/s3/39-left50.mpd) ten pin records instead of two accompany a 4.34 clash. Several nested primitive paths describe the same pin. Count distinct occupied bores.
- A [single stud under 19729](../examples/s3/46-19729on3005.mpd) clears. [Four apparent sockets](../examples/s3/46-19729on3003.mpd) give four matches and a hold with 0.99 penetration. Inspect inferred `stud4:socket` positions against the surrounding body.
- [Two fixed gears](../examples/s3/30-clock270.mpd) give 18 matches and an `appearance.deep_overlap` warning. [Changing phase](../examples/s3/30-clock90.mpd) retains the count but introduces 2.75 interference. A projected overlap warning cannot select the usable tooth phase.

In Session 03, 52 of 103 default interference cases still held. Among the 124 initially clear cases, seven showed material pairs at 0.1 LDU. Six involved molded pipe pins and one involved two ball ends. These are counts for an intentionally mixed set of successes and controls. They do not estimate general error rates.
