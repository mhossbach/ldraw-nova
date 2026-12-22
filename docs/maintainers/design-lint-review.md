# Design lint: review guide for Carlos

**The linter identifies situations worth investigating. It does not decide whether a construction is acceptable.** On a validated assembly it proposes disjoint consolidations and reports plate projections. It never edits the model, changes validation or starts a simulation.

Start with the [public example](#reproduce-without-the-private-ship-files), then the [illustrated catalogue study](../../bench/design-lint/expansion.md) and [plate controls](../../bench/design-lint/cantilever.md). **The full suite is not green:** [59 pre-existing failures](#regression-checks) are tracked by test ID, not skipped.

`integration/design-lint-optimizer` starts at `081ca623`. It incorporates [Carlos's optimizer `9a0887a8`](https://github.com/anteloc/ldraw-nova/commit/9a0887a8e16b59989c573203d8927b452d9bdd58) via `79fcda43`, preserving Git attribution. Review `git diff 379be7a4..HEAD` for the whole branch or `git diff 211947c7..HEAD` for the cleanup alone. The [shadow investigation](design-lint-connectors.md) is separate: `5c4ddd22` is **not** included.

## Responsibilities

| Owner | Responsibility | Boundary |
|---|---|---|
| [Linter](../../ldraw_tools/design_lint.py) | Report measured contacts and projections, consolidation candidates, caveats and estimated savings. | Does not prescribe a fix or judge strength. |
| Nova framework | Supply validated [geometry](../../ldraw_tools/geometry.py), [contact evidence](../../ldraw_tools/lint_scene.py), [fixture extraction](../../ldraw_tools/cantilever_fixture.py) and [review records](../../ldraw_tools/cantilever_review.py). | Does not infer what a builder holds or which attachments carry a load. |
| [Optional MuJoCo probe](../../ldraw_tools/cantilever_probe.py) | Measure motion, rotation, separation and modeled release under specified conditions. | Uncalibrated. Neither this nor the separate rigid-link gravity hold verifies physical clutch strength. |
| [Agent](../agent/cards/review.md#review-lint-suggestions) | Interpret intent, assembly access and use. Decide whether to test, choose loads and supports, retain applicable decisions or rebuild and review an edit. | A finished model can retain findings, visible seams and intentional overhangs. |

## One assembly, two independent analyses

The CLI passes the successful validation snapshot to `lint_checked` → `evaluate_rules`. Both analyses use the original occurrences, section paths, steps and contacts. Above 500 placements, automatic build validation skips matching; lint can obtain contacts once if needed. Explicit `--contacts none` withholds contact-dependent results. `build --no-lint` disables lint. Standalone `lint --max-candidates N` limits consolidation trials only. Check coverage even on exit 0. See the [CLI contract](../agent/reference/cli.md#design-lint).

### Consolidation

| Rule | What is enumerated |
|---|---|
| `design.merge-rectangular` | Section-local straight runs of 2–4 plain bricks, plates or tiles. |
| `design.merge-slope` | Aligned runs in five straight slope families and the 11477/15068 curved family. |
| `design.merge-catalogue` | Additional lateral pairs at stored relative poses. Outer edges can fall off pitch; origins use a half-stud lattice. |
| `design.merge-stack` | Two or three identical plain bricks or three identical plain plates along the top member's local down axis. |

1. [Reviewed runs](../../ldraw_tools/lint_runs.py) take precedence over [catalogue matches](../../ldraw_tools/lint_catalogue.py) for the same pair. The [offline generator](../../scripts/lint_pairs.py) samples six views and compares raw connector layouts. Runtime checks the installed pose, reader version and fingerprints; it never searches library meshes. The shipped catalogue has 1,489 lateral poses and 17 stack templates. Sampling can miss cavities and small details.
2. Both sources feed the **same** assessment. Check step, colour binding, [plan dependencies](../../ldraw_tools/lint_plan.py), assembly components and every installed copy. Only a verified stack may lose its full internal stud interfaces. Compare external peer sites, endpoint poses, grades and collision envelopes. Occupied non-stud interfaces cannot be certified by this check. [Seam visibility](../../ldraw_tools/lint_appearance.py) is approximate; `low_risk` is visual, not mechanical.
3. Carlos's [selector](../../ldraw_tools/lint_selection.py) schedules non-overlapping windows within rows and prioritizes competing rows. A joint check includes contacts between simultaneous replacements; conflicts trigger reselection. This is neither a global optimum nor a source rebuild. Ordinary lint does not iterate edits.
4. `accepted` means scoped checks passed; `conditional` requires extra review. Both can be selected. `optimization.recommended` lists one-based candidate numbers. Count `(members − 1) × installed copies` for disjoint selections only. Check `source_review`, stock, access and intentional seams before deciding. Revalidate the actual source after any edit.

The [indexed matcher](../../ldraw_tools/contact_index.py) relies on pyldraw3 1.7.0's pair-local behavior. Unverified versions, missing frames, unstable ordering or managed Technic ports on changed parts take the full trial path. `reference=True` independently reconstructs the baseline and uses full-scene trials for comparison.

### Plate screening and optional investigation

[`design.cantilever`](../../ldraw_tools/cantilever.py) maps direct seats on both faces of a reviewed plate to clipped stud-pitch cells. At each section-local contact change and at completion it reports their convex hull, area outside it, greatest corner projection, empty strips and attachment distribution. Same-step placements are unordered. Cross-section contacts enter at completion. One occurrence with any positive projection yields one finding. A cap may fill the hull without bracing the plate. A bridge can have no projection and still have a gap. [Definitions and units](cantilever.md)

Use `--cantilever-index N` to inspect a non-projecting plate. No score or assumed root enters routine lint. For a separate investigation, declare mounts and a load case. [Local extraction](cantilever-local.md) retains return paths and refuses oversized branches; the standard probe limits a component to 100 bodies. Check the actual trials: `--case both` can include handling alone when no press qualifies.

`--cantilever-review RECORD` checks the connected geometry and steps, not the intended use. Version 3 records bind case, mounts, loads, limits, solver settings and rationale. The v2 reconstruction and archived load points remain for historical verification and replay only. Potential seats make the probe inconclusive. Reconsider an acceptance when geometry, loads, use or backing change. The separate whole-model `review` cache uses `workflow.shadow_fingerprint`; directory changes preserving both size and timestamp may go undetected.

## Reproduce without the private ship files

Follow [setup](../setup.md). From the repository root, run the public porch and an end-held plate. Stop after `screen.json` for geometry alone.

```sh
set -eu
./ldraw-agent doctor
out=$(mktemp -d)
./ldraw-agent lint examples/building-fittings/porch/scene.plan.json --report "$out/porch.json" > /dev/null
.venv/bin/python - "$out" <<'PY'
import gzip, json, sys
from pathlib import Path
out = Path(sys.argv[1])
porch = json.loads((out/'porch.json').read_text())
assert porch['counts'] == dict(accepted=10, conditional=16, rejected=6, unassessed=0)
selection = porch['optimization']
assert (len(selection['recommended']), selection['parts_saved']) == (10, 20)
print(porch['counts'], len(selection['recommended']), selection['parts_saved'])
cases = json.load(gzip.open('bench/design-lint/cantilever-evidence.json.gz'))
(out/'end.json').write_text(json.dumps(cases['end']['fixture']))
PY
./ldraw-agent lint "$out/end.json" > "$out/screen.json"
```

Optional: in the same shell, test a clamped base under a tiny illustrative display load. The limits and rationale are for this fixture only.

```sh
record=$(bin/uv-tools/ldraw-mujoco/bin/python -m ldraw_tools.cantilever_probe \
  "$out/screen.json" --index 1 --mounts 0 --case handling --records "$out/records" \
  --force-n 0.01 --release-mm 0.5 --max-mm 1 --max-deg 5 --max-gap-mm 0.25 \
  --accept-reason 'Display fixture only; motion within the specified limits is acceptable.')
./ldraw-agent lint "$out/end.json" --cantilever-review "$record" > "$out/reviewed.json"
.venv/bin/python - "$out/reviewed.json" <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))['cantilever']
print(c['findings'][0]['completed']['max_overhang_ldu'], c['review_match'], c['review']['status'])
PY
```

Expected: `60.0 current reviewed_and_accepted`. The measured projection remains visible.

## Regression checks

**940 passed, 59 failed, 2 skipped** across the disjoint broad and differential runs. The [59 failing pytest node IDs](../../bench/design-lint/known-failures.txt) also failed when rerun on the shared base `379be7a4` and match the pre-cleanup milestone `211947c7`. They are evidence for comparison, not an allowlist. No test was marked expected to fail.

| Area | Failures | Examples |
|---|---:|---|
| Technic, checks and ports | 29 | Axle and pin seating, retention, gear checks and reviewed port data |
| Authoring and automatic workflow | 14 | Flex port geometry revisions, contract scope and repeated modules |
| Construction recipes and cards | 9 | Technic assemblies and documented examples |
| Placement, connectivity, mirrors and pneumatic press | 7 | Missing engagements, named ports and joint alignment |

Skips: the optional external `LegoTechnicSimulation` checkout and a wider 1×4 slope fixture needing deferred shadow data. A mixed plate/slope control independently exercises joint conflict recovery. Use a Git checkout with a local `data/ldraw` directory: symlink resolution and missing Git metadata caused separate environment-only failures in earlier runs.

Ubuntu 26.04 WSL2, CPython 3.12.12, pyldraw3 1.7.0, shadow tree `a4a5fb7d`, ldraw-mujoco 0.5.0 / MuJoCo 4.1.0. The focused run overlaps the other two; do not add it to the total.

| Post-cleanup run | Passed | Failed | Skipped | Seconds |
|---|---:|---:|---:|---:|
| Focused checks | 183 | 0 | 1 | 99.44 |
| Indexed versus full reference, including bounded repository cases | 15 | 0 | 0 | 595.68 |
| Remaining repository suite | 925 | 59 | 2 | 372.35 |

The differential cases use candidate budgets (25 for Copper Bean, 100 for Boombox). They do not compare every proposal in the unrestricted benchmark against the full matcher.

```sh
export OPENBLAS_NUM_THREADS=1
.venv/bin/python -m pytest -q -rs tests/test_design_lint.py tests/test_lint_runs.py tests/test_lint_catalogue.py tests/test_lint_expansion.py \
  tests/test_cantilever.py tests/test_cantilever_boundary.py tests/test_cli_reference.py \
  tests/test_report.py tests/test_validation.py tests/test_mujoco_review.py tests/test_review.py \
  tests/test_bench.py::test_entry_document_required_reading_stays_under_budget
.venv/bin/python -m pytest -q tests/test_design_lint_differential.py --durations=8
out=$(mktemp -d)
status=0
.venv/bin/python -m pytest -q --tb=line --ignore=tests/test_design_lint_differential.py > "$out/broad.log" 2>&1 || status=$?
tail -n 1 "$out/broad.log"
awk '/^FAILED / {print $2}' "$out/broad.log" | LC_ALL=C sort > "$out/failed.txt"
diff -u bench/design-lint/known-failures.txt "$out/failed.txt"
# Pytest status 1 still means failures. Check for collection errors and unexpected skips too.
echo "Broad pytest exit: $status"
```

### Behavior compared with `211947c7`

- The [seven-model corpus](../../bench/design-lint/expansion.md#practical-opportunities) retained 1,290 candidates, 200 disjoint selections and 372 estimated savings, 284 conditional. The [489-pair ledger](../../bench/design-lint/design-lint-revised-candidates.csv) and generated catalogue matched byte-for-byte.
- Across those inputs, Courier Jet, Stadium and three SS Nomadic editions, the 3,163 proposals and all plate observations matched. The only JSON difference was removal of a repeated `potential_contact` label in 34 per-copy stack rows. Internal grades and external counts are unchanged. The seven editable plans rebuilt in memory with the expected savings and untouched poses; this is not a source rebuild of the MPDs.
- [Plate controls](../../bench/design-lint/cantilever.md): 91 assessed plates, 22 projections, five persisting at completion. All 14 review bindings and 403 archived loaded trials replayed. [SS Nomadic](../../bench/design-lint/nomadic.md): both reported problem plates still project during installation but not at completion. The three editions retained 27 / 4 / 4 estimated savings. The 72 loaded and 36 unloaded simulations matched the archive. Private model files are not included.

## Historical evidence and future work

- **Earlier experiments:** [rectangular policy and ledger](../../bench/design-lint/design-lint-revised.md), [optimizer before catalogue lookup](../../bench/design-lint/integration.md), [initial pair survey and benchmark-only iteration](../../bench/design-lint/pairs.md). The [original proposal](design-linter.md) includes unimplemented suppression designs; it is not the CLI contract.
- **Open questions:** review sampled recesses, collision envelopes and visible seams against independent models. Qualify the [separate shadow changes](design-lint-connectors.md) before adoption. The [literature review](design-lint-research.md) and [physical calibration protocol](cantilever-calibration.md) describe research, not measured material parameters.
