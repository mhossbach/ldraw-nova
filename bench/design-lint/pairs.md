# Finding two-part replacements from the LDraw library

**Historical schema 1 study at `9c65ec17`.** The [final bounded expansion](expansion.md) supersedes the dimensions, cut restrictions, catalogue statistics and timings below. Use this revision for the original figures. The current generator also finds plain stacks, and the replay commands use the catalogue of the checked-out revision.

**The offline survey recovered all 70 reviewed pair-size combinations and found 271 more source/target combinations.** That is coverage of a positive control, not a precision estimate. In the seven-model study, only 14 of 182 additional proposals entered the joint selection. All 14 need review. On the original SS Nomadic, the optimizer independently selected all 14 inverted-curve replacements found in both revised ships.

The [generator](../../scripts/lint_pairs.py) knows neither the models nor the reviewed equivalences. It proposes poses, not edits. The [lookup](../../ldraw_tools/lint_catalogue.py) supplies those poses to [the existing optimizer](../../ldraw_tools/design_lint.py). No model, shadow, connector registry, mechanical test or plate-screen rule changed. The comparison point is `4bf9817a` on the same branch, with the [original shadows](../../docs/maintainers/design-lint-connectors.md) (`a4a5fb7d`).

![Four pairs and their alternatives, plus a same-size masonry negative control](pairs.webp)

*LeoCAD views of temporary comparison assemblies, rendered through Xray. Each panel uses an independent fit. The first four rows use poses from the generated catalogue. The last target was deliberately tried and rejected. Colours illustrate the shapes, not catalogue availability.*

## How discovery works

1. **Bound the survey.** Start with numeric codes with at most one trailing letter in the Brick, Plate, Tile, Slope, Wedge, Wing, Bracket, Panel and Arch description groups. This is a broad cost filter, not a rule relating two names. Recursively transform type-1 references and triangulate type-3/4 faces. Ignore linework; skip missing or explicitly coloured face geometry. Require near-integral horizontal bounds (0.05 LDU), horizontal extents at least 20 and at most 320 LDU, rounded vertical span at most 64 LDU and at least one horizontal extent divisible by 20. This is not the entire library.
2. **Rasterize once.** For each orthogonal projection, sample both first-hit depths at 1 LDU pixel centres, using triangle intersections, not bounding boxes, vertices or a filled volume. Rotate arrays and reference origins for the four proper yaw poses. In the canonical frame the pair abuts along X; Y increases downward. A pose stores `[code, quarter_turns, origin_xyz]` in LDU. The origin is the part's actual LDraw reference point, not necessarily its centre.
3. **Index instead of enumerating every pair against every target.** Hash the cross-section dimensions, width and packed hit masks of the upper, front and rear maps, omitting narrow end bands. For each target and each 20 LDU split look up its two subimages independently. Two target axes suffice because both sources may rotate. Reject each side by depth before expanding the surviving Cartesian product. Cost depends on map sizes, splits and bucket occupancy; repeated plain rectangles still make dense buckets.
4. **Compare the union.** Concatenate front, back, top and bottom maps. Compose the two axial views by minimum depth, including the offset of the farther part. Require an actual sampled abutment and compare exposed depths within 0.25 LDU. Allow a changed recessed region on only one of the upper/lower maps, not its perimeter. Guard the upper surface against raised changes relative to the rim. A separate narrow seam test allows a filled edge break within 2 LDU of the join and the map edge only if the target continues **both** shoulders; finite setbacks are limited to 1 LDU. This recovered grooved tiles and small slopes without accepting arbitrary relief along a seam. The witnesses are boundary samples, not attachment points.
5. **Compare connector records in the same frame.** Transform positions and axes, round to three decimals, and compare multisets of kind, role, position, axis and profile, preserving duplicates. Report `matching`, `different` or `incomplete`, and counts removed/added. These are raw features, not physical studs or measured clutch. Coverage takes precedence over apparent equality. Compare relative poses in either source order. Collapse target yaw symmetries only with complete metadata and equivalent origin, six depth maps and interfaces. Keep genuinely different installed orientations and alternate moulds.

### Survey results

| Stage | Count |
|---|---:|
| Library entries → scoped → rasterized | 25,235 → 1,207 → 929 |
| Source orientations with pitch-aligned width | 3,362 |
| Silhouette pair hits → depth survivors → verified poses | 27,901 → 2,923 → 2,507 |
| Distinct relative pose rules after deduplication | **1,381** |
| Matching / different / incomplete layouts | 190 / 1,177 / 14 |
| Unordered source codes plus target, ignoring pose | **341** (149 identical-source, 192 mixed) |
| Distinct source / target codes; union | 127 / 132; 179 |

Of the 127 source codes, 81 were not in the reviewed families. Targets by pose: 647 brick, 489 plate, 139 tile, 101 slope, three bracket and two wedge. Of 1,381 pose rules, 1,380 have lower-face differences and one has upper-face differences. Another measurement, the seam correction, is nonzero for 149. Demanding identical internal structures would lose many plausible candidates. Conversely, a changed underside may be visible, affect accessibility or interfere with another part. The data is **not** a list of verified drop-in replacements.

### Controls and newly discovered examples

[Automated controls](../../tests/test_lint_catalogue.py) derive expected sizes from the reviewed profiles and compare unordered source codes plus target, not every possible yaw. They recover 16/16 brick, 26/26 plate and 13/13 tile combinations. For the 31°, 45°, 33°, 18°, 65° and curved slope families the counts are 4/4, 4/4, 4/4, 1/1, 1/1 and 1/1. This includes combinations whose connector data prevents use. A smaller independent generation test reverses the input order, checks an exact interface match (`3795` pair → `2445`), tolerates edge breaks (`3070b` pair → `3069b`, `54200` pair → `85984`) and rejects a relief change and opposing curves. Two `3005` bricks match `3004` but **not** the same-size masonry brick `98283`.

| Other examples | Observation |
|---|---|
| `7891` + `7891` → `18671` or `73562` | Brackets. Two alternatives compete for one pair. In a repeated, rotated module one selected source edit covers two installed copies. |
| `50956` + `3298` → `42060`; `50955` + `3298` → `42061` | Opposite handed wedges and an unlike slope. Quarter-turn alignment matters. On a `3710` rail the first replacement retains four occupied sites. Add a `3024` stud under the join and the target engages a fifth site: **rejected**, `occupied_sites_changed`. |
| `11211` + `11211` → `30414` | Side-stud brick; selected on Copper Bean, with changed connector records. |
| `2420` + `3023b` → `73831` | Plate with a cutout. Catalogue hit, not a claim about any installed assembly. |
| `2310` pair → `32802` | Partial interfaces. Incomplete evidence is not a match. The installed fixture remains unassessed. Wider `7825`/`7835` slopes also have partial data on these shadows. |

## Runtime and authority

Ordinary lint reads the [generated JSON](../../ldraw_tools/data/lint-pairs.json) once per process. It does **not** read or rasterize the catalogue meshes. Within each section, [reviewed runs](../../ldraw_tools/lint_runs.py) retain their order and priority. A reviewed pair occupies both source IDs, suppressing catalogue duplicates and other mould variants for that pair. Larger windows remain available. A catalogue-only target can still fill a missing reviewed size.

For other pairs, index placements by code and position. Apply the first source's observed transform to the stored relative pose, query the expected neighbouring cells, then check the actual offset and full orientation. The installed section may itself be rotated. The comparison uses proper rotations, not reflection. Convert the target and seam witnesses back to section and installed coordinates. Reuse the first **authored** member's ID, even when the stored left member comes second.

`design.merge-catalogue` candidates carry `discovery` measurements. The reader version and local geometry/connector fingerprints must agree with the catalogue. The fingerprint covers the expanded point stream, connector coverage and feature records, not a full hash of every original face, line or material. Regenerate on library, reader or shadow changes. A mismatch can withhold an old candidate but cannot discover a new one. Partial coverage or stale evidence cannot enter the selection.

The original step, colour, component, source dependency, contact, stationary-site and collision checks still apply to **every** copy. `matching` does not waive them; `different` need not change an occupied site. Even a passing catalogue trial has `sampled_exterior`, hence is at most `conditional`. Visibility is sampled separately. Inspect unused interfaces, later attachments, intended patterns, mould availability in colour and any source remapping before deciding. Keep intentional seams. A budget can leave proposals unassessed; it does not cap plate screening.

Catalogue pairs enter [the same selection](../../ldraw_tools/lint_selection.py) as individual competing rows. Reviewed rows retain interval scheduling. Shared source IDs exclude overlaps, and the combined trial checks simultaneous replacements and can trigger reselection. Cross-row priorities are greedy, **not** maximum matching. Only selected edits count toward estimated savings. They do not authorize edits, establish structural strength or imply that all combinations of the alternatives work.

## Seven-model comparison

The [pre-catalogue baseline](integration.md) had 1,052 alternatives, 171 selected edits and 328 estimated savings. The same 1,658 occurrences now have 1,201 supported source occurrences instead of 1,172. Supported means eligible for discovery, not necessarily adjacent or assessed. The frozen 489-pair CSV compares byte-for-byte. Across the seven models and three ships, every previous candidate retained its trial evidence and decision when compared without selection annotations and numbering. The complete `cantilever` objects matched exactly.

| Model | New pairs | All alternatives | Accepted | Conditional | Rejected | Unassessed | Selected | Savings (conditional subset) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Porch | 2 | 16 | 10 | 0 | 6 | 0 | 2 | 4 (0) |
| Battlement | 4 | 8 | 0 | 4 | 0 | 4 | 2 | 3 (3) |
| Market stall | 0 | 11 | 1 | 2 | 8 | 0 | 3 | 3 (2) |
| Boarding stairs | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) |
| Pickup | 10 | 53 | 6 | 11 | 31 | 5 | 8 | 11 (7) |
| Boombox | 40 | 67 | 0 | 30 | 11 | 26 | 23 | 23 (23) |
| Copper Bean | 126 | 1,079 | 208 | 703 | 105 | 63 | 147 | 298 (219) |
| **Total** | **182** | **1,234** | **225** | **750** | **161** | **98** | **185** | **342 (254)** |

Of the new pairs, 93 remained unassessed due to a new or increased collision envelope, **not** proven penetration. Separate assemblies at the construction step ruled out 58, observed components another two and differing steps another two. Just 27 reached conditional status. Of the 14 selected, 13 have different recorded interfaces, one matching. Eleven have a visible seam and three have unknown visibility. None is a low-risk visual change.

Boombox adds ten `87079` pairs → `1751`, one `3008` pair → `2465` and one `3068b` + `3069b` → `26603`. Copper Bean adds the side-stud brick and a `3034` pair → `3035`. Checked source disjointness, selection numbers, savings and joint trial status for every nonempty batch. Only direct JSON plans were also rebuilt in memory; **no joint source rebuild** of Copper Bean's 147 edits was attempted.

## SS Nomadic

The [three archive hashes](nomadic.md#evidence-and-revision-identity) were verified independently. The supplied file under `models/rev1/` is R2A, not actual R1. These ships were validation inputs only. No names, positions or part-number equivalences from them are in the generator.

![Two upper depth maps, differing samples and the original ship's competing and selected pairs](nomadic-pairs.webp)

In canonical LDU the two `24201` origins are `(10,4,10)` and `(30,4,10)`, the `32803` origin `(20,4,10)`. The surfaces abut at 327 sampled positions. The curved underside agrees within tolerance; 186 upper samples differ inside the rim. The target retains the source feature multiset and adds two receptacle records. This is why an exact mesh or connector equality test would miss this case.

At step 4 in `nomadic.ldr`, the two rows of 15 dark-red pieces give **28 overlapping pairs**, not 28 savings. Four occupied sites are retained in each trial. The selected 14 target poses are at X = ±30, Y = 16, Z = 150 through 390 in increments of 40. The complete position, rotation and colour-320 multiplicities match all 14 `32803` placements in **each** revision. All 14 selected seams are visible, all retain an overlap caveat and the two at Z = 350 also have potential contact evidence. The joint trial across all original selections checked 144 occupied sites. Neither revision offers a further `32803` replacement.

| Ship | New pairs | All alternatives | Accepted / conditional / rejected / unassessed | Selected | Savings (conditional subset) |
|---|---:|---:|---:|---:|---:|
| Original | 33 | 57 | 2 / 39 / 7 / 9 | 27 | 27 (25) |
| R1 | 4 | 19 | 2 / 2 / 7 / 8 | 4 | 4 (2) |
| R2A | 4 | 18 | 2 / 2 / 6 / 8 | 4 | 4 (2) |

This validates a geometric correspondence, not a mechanical explanation for the [separate deck-support issue](nomadic.md). The ship models are not redistributed.

## Would repeated passes help?

**Sometimes, but not as a replacement for direct runs.** The [benchmark only](../design_lint_rebuilds.py) rebuilds direct selections in memory, verifies every surviving ID, colour and pose, then runs lint again on the new assembly. It checks the supplied first selection against a fresh report, stops on source dependencies and requires strictly fewer installed parts each round. No report from the previous geometry is reused for a decision. This deliberately exercises conditional edits as hypotheses, not design approvals.

- Porch 36 → 32, battlement 25 → 22 and market stall 33 → 30 had no further selections.
- Pickup 129 → 118 → 117 and Boombox 392 → 369 → 365 exposed **five more** estimated savings on pass two; no third selection. These are not included in 342. No MPD rewriting or automatic remapping is part of this experiment.
- Eight single bricks on a plate give 9 → 3 → 2 installed parts. By contrast a 3+2+3 row has no available five-stud intermediate on either side. The direct three-part run still finds an eight-stud target. Pair-only iteration would stop too early.

Keep ordinary lint single-pass. Rebuild after a chosen edit, compare renders and rerun lint if helpful. A fixed point under this selection order is not proof of minimum part count. Do not optimize through intentional seams, module boundaries or missing connector evidence.

## Cost and reproducibility

Ubuntu 26.04 under WSL2, CPython 3.12.12, NumPy 2.5.2, pyldraw3 1.7.0, unchanged project library and shadows. Two generation runs with different hash seeds took 21.66 and 22.03 seconds with 500 MiB peak RSS. The catalogue is 396,789 bytes, SHA-256 `cf2d9452f474df0bfd2112ceebc2aeaabe7a8480180ea7fd60e44e05d2e77244`. Times and paths do not enter the output.

Fresh processes, same benchmark command and 10,000-candidate budget, three runs in alternating configuration order. Candidate calls are instrumented native pair-matcher calls inside individual trials. No trial fell back to the full matcher in any of the twelve runs.

| Input / version | Seconds, in run order | Median seconds | Median peak MiB | Candidate calls |
|---|---|---:|---:|---:|
| Copper Bean, `4bf9817a` | 26.67, 31.76, 29.33 | 29.33 | 346.27 | 15,300 |
| Copper Bean, catalogue | 33.22, 36.54, 33.93 | 33.93 | 432.29 | 19,274 |
| Original Nomadic, `4bf9817a` | 5.88, 4.48, 5.07 | 5.07 | 130.81 | 458 |
| Original Nomadic, catalogue | 5.37, 4.83, 4.79 | 4.83 | 139.85 | 1,253 |

The first baseline run overlapped a separate rebuild study. Three samples are descriptive, not a speed guarantee. Do not infer a Nomadic speedup. Copper Bean adds about 86 MiB median peak RSS; compact JSON grows from 9.58 to 13.55 MB, much of the added detail in per-site evidence. Profile evidence retention and dense candidate trials before extending the survey or raising routine budgets.

### Regression checks

- All 15 indexed/full differential cases passed (613.61 s), including complete report comparisons with the existing per-model budgets of 100 proposals, or 25 for Copper Bean. These are **not** full-reference rechecks of all 1,234 alternatives. The unrestricted study above used the indexed matcher. The wedge fixture separately verifies a changed engagement with both matchers.
- The broad run excluding those differentials gave 910 passed, 60 failed, two skipped (364.27 s), before the final wedge and iteration tests. Comparing failing node IDs to the [integration baseline](../../docs/maintainers/design-lint-review.md) gave the same 59 pre-existing failures. The library-symlink assertion disappeared with a local library. The extra `test_regex_export_and_ignore_rule` invoked `git check-ignore` in a non-Git test copy and received exit 128. It passed in the worktree and again with Git metadata in the test copy. No production or test workaround was added.
- Final overlapping focused run: **188 passed, one skipped** (94.51 s), including all 14 catalogue controls, the above environment-sensitive tests, CLI reference, reading budget, report, review and cantilever tests. The wider slope fixture requires the deferred shadow data. The broad suite also skips an optional external simulation checkout. The suite is not green; no new implementation-related failure was identified.
- A third generation in the local-library test copy took 21.53 seconds and reproduced the committed bytes. Private MPD hashes and the shadow tree remained unchanged.

### Replay

From the configured repository root after `./ldraw-agent doctor`, with the project virtual environment active:

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
export out
for seed in 1 2; do
  PYTHONHASHSEED=$seed python -m scripts.lint_pairs "$out/pairs-$seed.json"
  cmp "$out/pairs-$seed.json" ldraw_tools/data/lint-pairs.json
done
sha256sum "$out/pairs-1.json"
python -m pytest -q tests/test_lint_catalogue.py tests/test_lint_runs.py tests/test_design_lint.py
python -m pytest -q tests/test_design_lint_differential.py
```

Regenerate to a temporary path and inspect changes before updating the shipped catalogue. Use the same library and shadow revisions for comparisons. The following replays the frozen inputs, verifies source disjointness and runs the iterative controls without editing any source file:

```bash
python - <<'PY'
import gzip, json, os, subprocess, sys
from pathlib import Path
out = Path(os.environ['out'])
models = json.load(gzip.open('bench/design-lint/design-lint-policy-evidence.json.gz'))['models']
for i, model in enumerate(models):
    path = model['input']
    saved = out / f'final-{i}.json'
    subprocess.run([sys.executable, '-m', 'bench.design_lint', path, '--max-candidates', '10000',
                    '--report', saved], check=True)
    r = json.loads(saved.read_bytes())
    chosen = [c for c in r['candidates'] if c.get('selected')]
    keys = [(c['section'], p.get('id', p.get('line'))) for c in chosen for p in c['placements']]
    opt = r['optimization']
    assert len(keys) == len(set(keys))
    assert sorted(opt['recommended']) == [c['number'] for c in chosen]
    assert not chosen or opt['combined']['status'] == 'checked'
    assert sum((len(c['placements'])-1)*c['affected_copies'] for c in chosen) == opt['parts_saved']
    print(path, r['rules']['design.merge-catalogue'], len(chosen), opt['parts_saved'])
    if path.endswith('.json') and chosen:
        subprocess.run([sys.executable, '-m', 'bench.design_lint_rebuilds', path, saved,
                        '--recommended', '--iterate'], check=True)
PY
python -m bench.design_lint_ledger "$out" > "$out/ledger.csv"
cmp "$out/ledger.csv" bench/design-lint/design-lint-revised-candidates.csv
```

For timing use `python -m bench.design_lint MODEL --max-candidates 10000` in a fresh process without report serialization. With access to the private archive set `SHIP` to `nomadic-1912/` and run:

```bash
python - <<'PY'
from collections import Counter
import os
from pathlib import Path
from ldraw_tools.common import get_parts, jsonable
from ldraw_tools.design_lint import lint, validate_ldraw
root, parts = Path(os.environ['SHIP']), get_parts()
r = lint(root/'origin/ai-ss-nomadic.mpd', parts)
curves = [c for c in r['candidates'] if c['replacement']['ref'] == '32803.dat']
poses = Counter((tuple(t['at']), tuple(map(tuple, t['matrix'])), t['colour'])
                for c in curves if c.get('selected') for t in [c['replacement']])
assert len(curves) == 28 and poses.total() == 14
for name in ('rev1/ai-ss-nomadic.mpd', 'rev2/models/A-original/ai-ss-nomadic-original.mpd'):
    model, _ = validate_ldraw(root/name, parts)
    actual = Counter((tuple(jsonable(o.position)), tuple(map(tuple, o.matrix.rows)), o.colour.code)
                     for o in model.iter_occurrences() if o.part_code == '32803')
    assert poses == actual
    revised = lint(root/name, parts)
    assert not any(c['replacement']['ref'] == '32803.dat' for c in revised['candidates'])
    print(name, actual.total(), revised['counts'])
PY
```

## Limits and next checks

- Six axial first hits miss oblique undercuts, sub-grid relief, hidden cavities, markings and material differences. A nominal underside or recess may be exposed in the finished model. Printed parts and variants outside the scope are not surveyed. No colour inventory, production era or physical fit is certified.
- The bounded search excludes many valid joins: stacking, non-pitch splits, arbitrary angles, nested or interlocking bounds, unequal cross sections, some offset or mirrored moulds and shapes outside the size limits. A missing rule is not evidence that no equivalent exists.
- More connector records can mean duplicate or misclassified features. Investigate [shadow differences](../../docs/maintainers/design-lint-connectors.md) independently. Prioritize an expert audit of changed undersides, ambiguous brackets and the 93 enlarged collision envelopes. Distinguish actual penetration from conservative bounds before relaxing a check.
- The reviewed positive set and targeted negatives are not an exhaustive ground truth. Measure false positives on a separately labelled sample before treating any new family as reviewed. Preserve both long runs and explicit manual review.
