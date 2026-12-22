# Consolidation discovery: offset pairs and plain stacks

**Final scope for this milestone.** Compared with [schema 1 at `9c65ec17`](pairs.md), the [generator](../../scripts/lint_pairs.py) retained every previous horizontal pose and added **23 lateral combinations in 108 poses and 17 vertical combinations**. The seven original inputs gained 15 disjoint stack suggestions, estimating another 30 parts saved. **Every added selection has a visible seam and is conditional.** Keeping deliberate courses of bricks may be the right decision.

![Examples of projected geometry, windows, hole patterns, and stacked bricks and plates](expansion.webp)

*LeoCAD via Xray, temporary comparison assemblies, independently fitted panels. The red inequality is a negative control. Colours illustrate shape, not production availability.*

## Survey scope

The [shipped catalogue](../../ldraw_tools/data/lint-pairs.json) is generated offline. Ordinary lint reads it once per process. The catalogue contains local poses and evidence, not a replacement policy. Existing reviewed 2–4 member rows take precedence for already covered pairs. No new optimizer, structural test or implicit application of edits is involved.

| Stage | Initial | Final |
|---|---:|---:|
| Library entries | 25,235 | 25,235 |
| Selected by name and code | 1,207 | 1,300 |
| Rasterized | 929 | 1,164 |
| Horizontal source orientations | 3,362 | 4,656 |
| Silhouette hits / depth survivors / verified before deduplication | 27,901 / 2,923 / 2,507 | 40,798 / 3,096 / 2,676 |
| Horizontal source-pair / target combinations, ignoring pose | 341 | 364 |
| Relative horizontal poses | 1,381 | 1,489 |
| Matching / different / incomplete horizontal layouts | 190 / 1,177 / 14 | 215 / 1,260 / 14 |
| Stack templates | 0 | 17 |
| Participating codes | 179 | 206 |

Count a vertical combination separately from a lateral one. A stack template fixes the source, target, layer count and local lift, not every symmetry-equivalent yaw as another rule. There are **381 combinations** across the two modes. A catalogue-wide count is not an installed opportunity count.

- Codes must match `\d+[a-z]?`. Exact first words: Brick, Plate, Tile, Slope, Wedge, Wing, Bracket, Panel, Arch and Window. Also admit descriptions starting `Technic Brick `, not all Technic parts. The additions are 49 windows and 44 Technic bricks. Printed/sticker suffixes, separate systems such as Duplo, prefixed aliases, assemblies and functional states are not admitted just because their bounds fit. This is a naming filter, not a guarantee that every face is undecorated.
- Of 25,235 top-level entries, 14,237 fail the code test and another 9,698 fail the description test. Expand inherited-colour triangle and quad geometry through type-1 references. A missing dependency, empty face set or fixed-colour surface withholds the mesh. The six withheld here are fixed-colour `6156`, `7049a/b/c`, `75545`, `90754`; none is a rasterizer failure.
- Require a positive sampling canvas with X and Z at least 20 LDU and at most **480 × 80 × 480 LDU** in X/Y/Z, including studs and protrusions. Another 17 entries fail the narrow/empty test and 113 fail the size cap in this order. The original survey's 278 omissions included 143 too tall, 14 too long, 90 with fractional horizontal extrema, 25 without a pitch-multiple width and six fixed-colour meshes. The earlier coverage probes found no additional size-only combinations by raising the limits above this envelope.

## Horizontal discovery

The old width filter conflated the join plane, the stud grid and the outermost point of a projection. Now:

1. Use a 1 LDU sampling canvas around the faces. Near-integer bounds still use 0.05 LDU; otherwise extend the canvas outwards, **not** the mesh. Part origins retain their measured offsets in that canvas. First-hit depth tolerance remains 0.25 LDU.
2. Index all four proper yaw views by cross-section, canvas width and packed silhouettes. Consider only complementary indexed widths summing to the target's width. Two target axes suffice. Express both source origins in the target frame and require offsets on the 10 LDU half-stud lattice, accommodating centred odd/even widths. The cut itself need not be an integer number of studs from a bounding edge.
3. Preserve the half-image depth filters and full axial composition, abutting-face witness, rim, raised-detail and limited seam-fill checks [described in the initial study](pairs.md#how-discovery-works). No part-specific exception or global tolerance increase. Runtime placement checks remain 0.0001 LDU and 0.000001 per matrix element. Reversed identical members only share a target pose when the corresponding half-turn preserves all six maps, origin and complete interfaces.

The 23 additions comprise 17 size-dependent combinations, three window/Technic combinations and three offset cases. Of the 108 new poses, 25 have matching and 83 different raw layouts. Raw feature counts do not measure installed engagements. Examples:

| Sources → target | What the comparison sees |
|---|---|
| `24307 + 24299 → 51739` | True outer width 77 LDU; ±38.5 extremities. The canvas is 78 wide, cut at 39. Origins 19 and 59 are 40 apart. The 77-wide shape is not resized. |
| `3024 + 60897 → 78256` | The clip points outwards. Canvas split 20 + 34, origins 20 apart. On a `3023a` rail both sites remain. A `3023b` rail can still require collision-envelope review; matching sites alone are insufficient. |
| `21445 + 21445 → 4600` | 34 + 34, outward wheel pins and a single symmetry-deduplicated target. The test checks four occupied stud sites, not installed wheels. |
| `2377 + 2377 → 4863` | Two plane windows. A moulded divider and a construction seam need not be aesthetically equivalent. |
| `6541 + 6541 → 32000`; `6541 + 32000 → 5565` | Aligned Technic holes. Raw connector layouts can depend on yaw. Occupied non-stud interfaces are withheld; a match here does not validate a pin or axle. |
| `3700 + 3700` vs `3701` | Rejected by the geometry search: the third hole changes the front and rear. |
| `4460b + 4460b → 3684a`; `3028 + 3028 → 3026` | Three-high 75° slopes and a 6 × 24 plate, previously outside the envelope. |

## Vertical discovery and assessment

`design.merge-stack` is deliberately narrow. Start with a reviewed plain source mould, **repeat that same code** on the very same footprint at 8 LDU (plate) or 24 LDU (brick) increments. Index targets by footprint and exact overall height including the top studs. Consider ordinary brick profiles and plain two- or three-high brick descriptions, including “without Understud”, not side-stud, patterned or axle-holder variants. Compare the projected triangle union at the actual lift offsets: the buried studs overlap the body bounds. Require matching top and four sides, allowing a different underside inside an unchanged rim. Do not concatenate vertically disjoint bounding boxes.

- Ten three-plate templates give one regular brick, including `3 × 3023b → 3004`. Two two-brick templates give `2 × 3004 → 3245a` or `3245c`. Five three-brick templates include `3 × 3005 → 14716`. The catalogue records all 17 raw feature layouts as different, including buried features.
- [Lookup](../../ldraw_tools/lint_catalogue.py) follows the top member's **local** down axis. A complete stack can itself be mounted sideways. Each next level must be unique at the expected pose. Only verified source yaw symmetries are allowed. A quarter-turn of a 1 × 2 plate is not a stack match. The target uses the top pose but the first authored ID. Sample seam visibility around the four edges of each removed layer.
- [Assessment](../../ldraw_tools/design_lint.py) requires one step, compatible colour and bindings, and ordinary unambiguous seats. For each installed copy, require exactly the full footprint's number of stud seats at each adjacent interface, in both directions, and no non-adjacent internal contacts. Missing or unexpected evidence gives `unverified_stack_interface`. Count `internal_seats_removed` once by grade, not at both endpoints. Potential internal evidence keeps the caveat. Only these within-copy seats can disappear. Never discard a link just because two candidates or copies are being changed together.
- Compare the remaining **external** peer identities, positions, axes and grades. Keep component, competition, stationary-neighbour and collision checks. For verified plain stacks only, trial collision bodies use the contiguous rectangular lift height when the target lacks a regular profile. This compares like bodies rather than treating the upper studs as new rectangular material. The global registry and original scene are unchanged. In the negative `3 × 3004 → 22886` rail fixture the target loses two observed external sites, so that proposal is rejected despite matching the outline.
- [Selection](../../ldraw_tools/lint_selection.py) treats each catalogue candidate as an individual competing row, reusing source disjointness, priority, joint contacts and collision checks. Combined trials repeat the same internal/external distinction and remap seats between replacements. Individual and combined trials never change the plate screen. `sampled_exterior` and `stack_interfaces_removed` require review; removing a seam is not an automatic improvement.

## Practical opportunities

The [source census](../design_lint_survey.py) screened 228 example plans for new combinations. It used explicit section-local `at` poses, including repetitions, and skipped 15 indirect entries. It found 2,370 overlapping possibilities in 37 files: 1,134 cross steps, 80 more cross colours, 648 more involve repeats, leaving **508 direct same-step, same-colour poses in 25 files**. Of these, 500 are stacks and eight lateral. This first pass does not resolve bindings, evaluate installed copies or select edits. The following measurements do.

| Frozen input | Alternatives | Accepted | Conditional | Rejected | Unassessed | Selected | Savings (conditional subset) | Previous savings |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Porch | 32 | 10 | 16 | 6 | 0 | 10 | 20 (16) | 4 |
| Battlement | 8 | 0 | 4 | 0 | 4 | 2 | 3 (3) | 3 |
| Market stall | 19 | 1 | 10 | 8 | 0 | 7 | 11 (10) | 3 |
| Boarding stairs | 0 | 0 | 0 | 0 | 0 | 0 | 0 (0) | 0 |
| Pickup | 53 | 6 | 11 | 31 | 5 | 8 | 11 (7) | 11 |
| Boombox | 71 | 0 | 30 | 15 | 26 | 23 | 23 (23) | 23 |
| Copper Bean | 1,107 | 208 | 709 | 127 | 63 | 150 | 304 (225) | 298 |
| **Total** | **1,290** | **225** | **780** | **187** | **98** | **200** | **372 (284)** | **342** |

Across 1,658 occurrences, the additional 56 alternatives are four rejected long-plate pairs and 52 stacks (22 different steps, 30 conditional). The 15 chosen stacks are eight porch, four market stall and three Copper Bean edits. Fourteen are `3 × 3005 → 14716`; the other is `3 × 3003 → 30145`. These would remove 28 potential and eight confirmed internal seats. All 15 have visible seams. Including the previous selections, 173 of 200 are visible, 26 unknown and one low-risk. These are **estimated** savings, not a recommended redesign.

- **Boombox:** all four 6 × 24 plate proposals preserve their final occupied sites but join separate assemblies at the relevant step. No added savings.
- **Courier Jet:** two of four window pairs retain six external seats per pair and enter the selection with potential-contact and overlap caveats. Two cross assembly boundaries. Two three-plate stacks also enter. Estimated savings rise from 1 to 7.
- **Stadium:** 20 → 48 estimated savings. Ten selected stacks include four edits that each affect two installed copies. Of 670 stack alternatives, 640 are derived placements, eight differ in colour and 22 are conditional. Do not rewrite repetitions from the expanded occurrences.
- **Source rebuilds:** direct selected batches rebuilt in memory with untouched poses checked: porch 36 → 16, battlement 25 → 22, market stall 33 → 22, pickup 129 → 118, Boombox 392 → 369, Courier Jet 46 → 39, Stadium 1,494 → 1,446. No joint MPD source rebuild is claimed. No input files were edited.
- **SS Nomadic:** original / actual R1 / R2A produce 57 / 19 / 18 alternatives and 27 / 4 / 4 estimated savings. Candidate lists, optimization and cantilever reports are identical to `9c65ec17`. All 14 original `32803` targets again match the installed position, orientation and colour in both revisions. See [archive identity and local experiments](nomadic.md).

## Runtime and memory

The 434,985-byte catalogue (SHA-256 `6d4124f690720581845e4a97402aa9ef3fc27b930c86de2f1167e27d0791bfc3`) regenerated byte-identically under hash seeds 41 and 53 in 27.43 and 26.60 s, both at 610 MiB peak RSS. The [previous study](pairs.md) measured 396,789 bytes, approximately 22 s and 500 MiB. The offline timings are not included in ordinary lint.

Fresh processes, three alternating runs per configuration, pinned to one CPU, `OPENBLAS_NUM_THREADS=1`, original shadow tree `a4a5fb7d`, 10,000-candidate budget, no report file. Regression processes were active on this WSL2 host; treat medians as descriptive. Candidate calls count native pair comparisons inside individual assessments. No individual fallback was observed in these 18 measurements. These are milestone timings at `211947c7`, not a new speed comparison after cleanup.

| Input | Version | Seconds, run order | Median s | Median peak MiB | Candidate calls |
|---|---|---|---:|---:|---:|
| Copper Bean | `9c65ec17` | 27.64, 24.69, 25.45 | 25.45 | 433.28 | 19,274 |
| | expanded | 25.82, 26.31, 26.53 | 26.31 | 434.44 | 19,565 |
| Original Nomadic | `9c65ec17` | 4.99, 4.54, 4.57 | 4.57 | 140.08 | 1,253 |
| | expanded | 4.75, 4.59, 4.77 | 4.75 | 140.12 | 1,253 |
| Stadium | `9c65ec17` | 9.82, 9.87, 9.72 | 9.82 | 158.30 | 904 |
| | expanded | 10.67, 10.43, 11.03 | 10.67 | 166.20 | 1,668 |

The [benchmark harness](../design_lint.py) now separates joint evaluation (`joint`) from `baseline` and individual `candidate` work. Previously, calls outside individual assessments were attributed to the baseline, including joint checks. `full_trials` now includes full joint queries, and `fallbacks` excludes intentional reference runs. To verify the distinction on the porch, run `python -m bench.design_lint examples/building-fittings/porch/scene.plan.json --count-features` and repeat with `--reference` and `--force-fallback`. The indexed run made 97 baseline, 324 candidate and 57 joint pair comparisons. The other modes each made 33 full trials (32 candidates plus one joint query); only the forced run counted 33 fallbacks. The three lint reports were identical.

## Regression and review evidence

Milestone measurements at `211947c7` on Ubuntu 26.04 WSL2, CPython 3.12.12, pyldraw3 1.7.0, existing shadows. See [current regression checks](../../docs/maintainers/design-lint-review.md#regression-checks) for the independent review baseline.

| Run | Passed | Failed | Skipped | Seconds |
|---|---:|---:|---:|---:|
| [Focused command](../../docs/maintainers/design-lint-review.md#regression-checks), including all 12 [expansion controls](../../tests/test_lint_expansion.py) | 183 | 0 | 1 | 91.33 |
| Indexed vs full differential suite | 15 | 0 | 0 | 599.94 |
| Remaining suite, local LDraw directory | 925 | 59 | 2 | 353.76 |

The last two rows are disjoint; do not add the focused subset again. **The suite is not green.** All 59 failing pytest IDs were present in the earlier integration, mostly Technic, placement and authoring. The previous symlink-specific `test_library_environment_precedence` difference is absent with a local library. No new failing ID. Skips: optional external simulator checkout and the 1×4 slope shadow. The differential suite uses bounded repository cases, not full reference matching of every corpus proposal. Installed positive fixtures also compare whole reports against the full matcher, including interacting stacks in repeated, rotated modules.

The frozen 489 rectangular pairs reproduced byte-for-byte. All 70 reviewed size combinations and every one of the 1,381 historical horizontal records remain present. On the seven frozen inputs, two additional plans and three ship editions, reviewed rectangular and slope candidates matched the baseline after removing selection annotations and numbering and normalizing checkout paths. The 12 complete cantilever objects matched exactly. Every nonempty selection passed the joint check, with disjoint IDs and independently counted savings.

All 14 historical reviews still bound to freshly screened geometry. Replayed 403 controlled loaded trials and all three editions' 72 loaded trials and 36 unloaded controls; findings, selected plates, fixture bodies and experiment outputs matched the archives. This verifies software behaviour, **not physical calibration**.

## Replay

Use the configured virtual environment and the same library, pyldraw3 1.7.0 and unchanged shadows. From the root:

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
export out
git show 9c65ec17:ldraw_tools/data/lint-pairs.json > "$out/before.json"
for seed in 41 53; do
  PYTHONHASHSEED=$seed python -m scripts.lint_pairs "$out/$seed.json"
  cmp "$out/$seed.json" ldraw_tools/data/lint-pairs.json
done
python -m bench.design_lint_survey "$out/before.json"
python -m pytest -q tests/test_lint_expansion.py tests/test_lint_catalogue.py tests/test_lint_runs.py tests/test_design_lint.py
python -m pytest -q tests/test_design_lint_differential.py --durations=6
python - <<'PY'
import gzip, json, os, subprocess, sys
from pathlib import Path
out = Path(os.environ['out'])
a = json.loads((out/'before.json').read_bytes())
b = json.loads((out/'41.json').read_bytes())
assert all(r in b['pairs'] for r in a['pairs'])
inputs = [m['input'] for m in json.load(gzip.open('bench/design-lint/design-lint-policy-evidence.json.gz'))['models']]
inputs += ['examples/courier-jet/scene.plan.json', 'examples/stadium/stadium.plan.json']
for i, path in enumerate(inputs):
    report = out/f'final-{i}.json'
    subprocess.run([sys.executable, '-m', 'bench.design_lint', path, '--max-candidates', '10000', '--report', report], check=True)
    r = json.loads(report.read_bytes())
    selected = [c for c in r['candidates'] if c.get('selected')]
    ids = [(c['section'], p.get('id', p.get('line'))) for c in selected for p in c['placements']]
    opt = r['optimization']
    assert r['validation']['checks_passed'] and not r['budget_exhausted']
    assert len(ids) == len(set(ids)) and (not selected or opt['combined']['status'] == 'checked')
    assert sum((len(c['placements'])-1)*c['affected_copies'] for c in selected) == opt['parts_saved']
    print(path, r['rules']['design.merge-stack'], len(selected), opt['parts_saved'])
    if path.endswith('.json') and selected:
        subprocess.run([sys.executable, '-m', 'bench.design_lint_rebuilds', path, report, '--recommended'], check=True)
PY
python -m bench.design_lint_ledger "$out" > "$out/ledger.csv"
cmp "$out/ledger.csv" bench/design-lint/design-lint-revised-candidates.csv
```

For the private ships, use the [three-edition replay](nomadic.md) and [pose comparison](pairs.md#replay). [Mechanical replay](cantilever.md) does not require the private models. For timing run `python -m bench.design_lint MODEL --max-candidates 10000` separately at both revisions. See the [technical overview](../../docs/maintainers/design-lint-review.md) and [CLI interpretation](../../docs/agent/reference/cli.md#design-lint).

This closes the planned discovery scope. No arbitrary relative rotations, diagonal or interlocking joins, arbitrary mixed stacks, path planning or decoration equivalence. Sampling can miss hidden cavities and small details; the optimizer does not certify inventory, strength or buildability. **The linter supplies observations. The agent decides whether to keep the construction, investigate or edit.**
