# Nova design lint: technical review

**Milestone, not a strength certificate.** Validation can pass while a model has an unintended seam or is awkward to assemble. Nova now asks two additional questions: could two parts be replaced without changing observed interfaces, and where might pressing on a part create a long lever? Both checks are read-only. Neither changes the build verdict or selects an automatic repair.

## What is implemented

| Question | Evidence and decision |
|---|---|
| `design.merge-rectangular` | Find plain rectangular bricks, plates or tiles sharing a full edge. Check family, section, step, colour binding, authored dependencies and an available replacement. Overlay every installed copy together. Compare occupied **peer sites**, endpoint poses and collision envelopes. Reject edits joining separate assemblies at that step. A candidate can be `accepted`, `conditional`, `rejected` or `unassessed`. Even an accepted suggestion may erase an intentional seam. |
| `design.cantilever` | For each reviewed plate occurrence, project matched seats on both faces into its own frame. Take the convex hull of nominal stud-pitch cells. Rank the outside area fraction × maximum projection / thickness, branch reach and later off-hull presses. The default review level is 2, not a safety factor. A bridge between end supports is not tested for mid-span bending. |
| Can an attachment reinforce the plate? | Remove the plate from the stud graph. A peer with another path to an earlier direct mount can extend the support region; otherwise it belongs to a dependent branch. The mount is a **hypothesis**, not ground. Without older direct mates only the contact envelope is known. Recheck section-local step changes, compare new seats to the **previous** hull, then evaluate the installed model across sections. No ordering is invented within one step or across separate instruction streams. |

Both rules use the same validated occurrences and full connector snapshot. The indexed path is pinned to pyldraw3 1.7.0; the full matcher remains the comparison path. `counts` and `candidates` are for merges; `cantilever.outcomes` and `cantilever.findings` are separate. Check coverage before interpreting silence. [Implementation](../../ldraw_tools/design_lint.py) · [Plate algorithm](cantilever.md) · [CLI contract](../agent/reference/cli.md#design-lint)

## What the evidence shows

**Consolidation.** In the [seven-model ledger](../../bench/design-lint/design-lint-revised.md), 489 independent proposals gave 113 accepted, 339 conditional and 37 rejected. These are alternatives, not 452 simultaneous edits. Pickup #24 preserves 32 confirmed sites. Porch #4 would join independent groups and is rejected despite preserving all eight sites.

<details><summary>Illustrated merge comparisons: original, proposed and installed views</summary>

![Support and separation examples](../../bench/design-lint/design-lint-policy-support.webp)

</details>

**Assembly.** A builder reported inadequate support for two tan plates on the original SS Nomadic (printed step 10). At the next pressing operation the MPD shows arms of 50 and 30 LDU beyond the support hull. Both were detected. The actual Revision 1 adds posts and reduces these to 0 and 10 LDU. The originally supplied file under `models/rev1/` is **Revision 2, variant A**, verified by archive hashes. R1 places posts and plates together; R2A separates the steps. The same revised seat geometry produces different branch warnings. This is a known limitation, not evidence of a weaker revision. The revisions have not been physically verified here.

![Nomadic support rows and later press points from the digital models](../../bench/design-lint/nomadic-steps.webp)

[All three editions, individual warnings and replayable fixtures](../../bench/design-lint/nomadic.md) · [Controlled cases and threshold sweep](../../bench/design-lint/cantilever.md)

## When to probe, accept or stop

1. Inspect the step and its actual neighbours. Preserve purposeful geometry. Look first at inaccessible off-support presses, exposed tall branches and reported physical difficulty, not just the largest number. A small fitting apparently supporting the whole ship indicates a suspect mount.
2. If the decision warrants it, specify **where the reaction comes from**, force direction and limits before testing. The optional [MuJoCo probe](../../ldraw_tools/cantilever_probe.py) measures relative seat opening, loaded-point motion, rotation and loss of a path to the fixture. This is separate from the ordinary rigid-link gravity hold. The [large-model benchmark](cantilever-local.md) isolates a branch at a deck and compares free and fixed backing. It is not automatic production extraction.
3. Keep an explicitly accepted construction for those conditions. The [review record](../../ldraw_tools/cantilever_review.py) binds the connected geometry, step evidence and solver protocol; its cache key also includes loads, fixture, limits and rationale. Reapply the selected record explicitly. A changed load needs a new record. An unmatched warning remains unreviewed. A simulated limit breach is a concern **within the experiment**; uncertain seats, an unsupported fixture or missing rationale are inconclusive. Never use a record to waive validation. [Agent decision guide](../agent/cards/review.md#review-cantilever-warnings)

**Research boundary.** The probe's four numerical constraints per seat, compliance and opening limit are uncalibrated. They are not four measured friction points. A pull-off force is not stiffness. The next experiments should separate normal, peeling and shear loads, measure rotation and displacement before release, and test predictions on reserved specimens. [Literature and units](design-lint-research.md) · [Home test protocol](cantilever-calibration.md)

## Reproduce from a clean checkout

Follow [setup](../setup.md) on Linux, macOS or WSL2. Run from the root. This example uses a shipped fixture and does not need the Nomadic files. The tiny load and tolerances demonstrate the review workflow, not ordinary handling specifications.

```sh
./ldraw-agent doctor
out=$(mktemp -d)
./ldraw-agent lint examples/building-fittings/porch/scene.plan.json > "$out/porch.json"
.venv/bin/python - "$out" <<'PY'
import gzip, json, sys
from pathlib import Path
out = Path(sys.argv[1])
print(json.loads((out/'porch.json').read_text())['counts'])  # 6 accepted, 4 rejected
cases = json.load(gzip.open('bench/design-lint/cantilever-evidence.json.gz'))
(out/'end.json').write_text(json.dumps(cases['end']['fixture']))
PY
./ldraw-agent lint "$out/end.json" > "$out/screen.json"
record=$(bin/uv-tools/ldraw-mujoco/bin/python -m ldraw_tools.cantilever_probe \
  "$out/screen.json" --index 1 --records "$out/records" --force-n 0.01 \
  --release-mm 0.5 --max-mm 1 --max-deg 5 --max-gap-mm 0.25 \
  --accept-reason 'Display fixture only; motion within the specified limits is acceptable.')
./ldraw-agent lint "$out/end.json" --cantilever-review "$record" > "$out/reviewed.json"
.venv/bin/python -c 'import json,sys; f=json.load(open(sys.argv[1]))["cantilever"]["findings"][0]; print(f["peak_score"], f["review_status"])' "$out/reviewed.json"
```

Expected with the reviewed toolchain: `5.625 reviewed_and_accepted`. The warning remains visible. Run the [regression checks](#regression-checks) separately.

## Regression checks

```sh
.venv/bin/python -m pytest -q tests/test_design_lint.py tests/test_design_lint_differential.py \
  tests/test_cantilever.py tests/test_cantilever_boundary.py tests/test_cli_reference.py \
  tests/test_report.py tests/test_validation.py tests/test_mujoco_review.py
```

**Review run:** Ubuntu 26.04 on WSL2, CPython 3.12.12, pyldraw3 1.7.0, shared official library and shadow data, ldraw-mujoco 0.5.0 / MuJoCo 4.1.0. The focused checks passed (115 in the short run, 15 differential cases in the full run). Required agent reading: 5,750 estimated tokens against a 6,000 budget.

| Full suite, same setup | Passed | Failed | Skipped |
|---|---:|---:|---:|
| `origin/master` at `379be7a4` | 818 | 60 | 1 |
| `feature/design-lint`, milestone on `ebf1dbf5` | 895 | 59 | 1 |

**Not a green suite.** All 59 failing node IDs also failed on master, predominantly Technic connector and authoring tests. The master-only failure was `tests/test_bench.py::test_entry_document_required_reading_stays_under_budget`. An earlier comparison with the unchanged feature tip `ebf1dbf5` also reproduced all 59 failures; that baseline excluded the slow differentials. No new failing ID was observed. To compare full runs, execute the following in each checkout with the same dependencies and data, using a different `run` label for each:

```sh
run=milestone  # or master
.venv/bin/python -m pytest -q --tb=line > "/tmp/$run.log" 2>&1
# Inspect the completion summary; pytest returns 1 on test failures.
tail -1 "/tmp/$run.log"
awk '/^FAILED / {print $2}' "/tmp/$run.log" | LC_ALL=C sort > "/tmp/$run.failed"
# After both runs: diff -u /tmp/master.failed /tmp/milestone.failed
```

**Reproduced evidence.** Fresh indexed reports regenerated the [489-row CSV](../../bench/design-lint/design-lint-revised-candidates.csv) byte-for-byte. The porch reference and indexed reports matched. Four Copper Bean mesh checks found no penetrating pairs above 0.5 LDU. On the separate seven-plan plate corpus, 91 eligible plates produced 18 / 8 / 1 warnings at thresholds 2 / 3 / 4. All 14 stored reviews matched, 403 loaded trials replayed exactly, and the three ship fixtures reproduced 72 loaded trials plus 36 unloaded controls. No existing model was edited.

## Questions for technical review

- Should the UI separate plate projection, press access, branch leverage and an uncertain mount instead of ranking them together? The ship's stern is an example of an inverted load path.
- When should a merge remain conditional even with matching sites, particularly for removable modules, visible seams and potential contacts?
- What evidence is sufficient to choose a backing for a local experiment? Until cut sensitivity and physical tests support it, keep local analysis exploratory and review records explicit.
- Which physical use should the first measurements represent: seating, display or handling? Define loads and tolerances for one use before fitting any parameters.
