# Nova design lint: integrated technical review for Carlos

**The linter identifies situations worth investigating. It does not decide whether a construction is acceptable.** Consolidation and plate screening share the original validated assembly. Neither edits the model, changes validation nor starts a simulation.

`integration/design-lint-optimizer` starts at `081ca623`. It incorporates [Carlos's optimizer from anteloc/ldraw-nova](https://github.com/anteloc/ldraw-nova/commit/9a0887a8e16b59989c573203d8927b452d9bdd58) via `79fcda43`, preserving the original Git attribution. `3df420b8` distinguishes conditional savings in build summaries and tests mixed runs. The [shadow investigation](design-lint-connectors.md) is separate: **`5c4ddd22` is not included**.

## Responsibilities

| Owner | What it does | What it does not establish |
|---|---|---|
| [Design lint](../../ldraw_tools/design_lint.py) | Compares reviewed runs, sampled pairs and plain stacks, selects a disjoint batch and measures plate projections during assembly and at completion. | Whether to remove a seam, add a support or run a test. |
| [Nova framework](../../ldraw_tools/cantilever_fixture.py) | Provides matched contacts, occurrence paths, box proxies, fixture-relative return paths, local extraction and [review identity](../../ldraw_tools/cantilever_review.py). | Which part is held or whether a graph path is strong enough. |
| [Optional MuJoCo probe](../../ldraw_tools/cantilever_probe.py) | Applies specified loads to a chosen fixture; reports motion, rotation, separation, release and comparisons with supplied limits. | Actual clutch force, safe handling or physical acceptance. The normal rigid-link gravity hold is a different test. |
| [Agent](../agent/cards/review.md#review-cantilever-warnings) | Checks intent, assembly access and use. Chooses whether to investigate, the case, backing, force and tolerances, whether a physical test is needed, and whether to keep the construction. | A finding count is not a quality target. A decoration or temporary projection can be kept without a simulation. |

## One assembly, two independent analyses

`lint_checked` passes the successful validation snapshot to `evaluate_rules`. The rules share installed occurrences, section paths, local steps and contacts. When automatic build validation skipped matching, the first rule needing it completes the index once. Explicit `--contacts none` withholds contact-dependent assessments. A consolidation budget does not limit plate screening. Trial poses never replace the original scene.

### Consolidation

1. [Run discovery](../../ldraw_tools/lint_runs.py) groups section-local rows and enumerates contiguous windows of two to four reviewed plain bricks, plates, tiles, five straight slope families and the 11477/15068 curved family. The historical pair iterator filters the same discovery, not a second algorithm. [Catalogue lookup](../../ldraw_tools/lint_catalogue.py) adds uncovered lateral pairs and full-footprint stacks of identical plain bricks or plates. Horizontal splits follow complementary measured widths, while origins stay on a half-stud lattice; a projecting clip does not have to end on pitch. Stack members follow the section-local down axis. The [offline generator](../../scripts/lint_pairs.py) is not a runtime dependency.
2. Check authorship, step, colour, dependencies, occupied sites, endpoint poses and collision evidence across every installed copy. Only a verified stack can remove full internal stud interfaces. Compare outside contacts, including contacts between simultaneous replacements, without discarding connections to other copies. [Appearance checks](../../ldraw_tools/lint_appearance.py) compare admitted exterior profiles and studs, then sample visibility of removed seams. `low_risk` is visual, not mechanical. A visible seam can be deliberate.
3. [Selection](../../ldraw_tools/lint_selection.py) chooses disjoint edits by weighted interval scheduling within rows and priority across intersecting rows. The joint check compares simultaneous replacements, including contacts between new parts. Conflicts remove a lower-priority candidate and trigger reselection. Neither a global optimum nor a source rebuild is implied.
4. `accepted` means the scoped geometric checks passed; `conditional` requires additional review. **Both** can be selected. `optimization.recommended` lists one-based candidate numbers, not occurrence indices. For each selection, estimated savings are `(member count − 1) × installed copies`. Do not total overlapping proposals. The agent decides whether to preserve seams, module boundaries, strength, assembly sequence and function. Rebuild and inspect any chosen edits.

[Current comparison, illustrated controls and regeneration](../../bench/design-lint/expansion.md): **1,290 alternatives**, 200 disjoint selections, an estimated **372 fewer parts** including 284 conditional savings. Against the [initial catalogue at `9c65ec17`](../../bench/design-lint/pairs.md) (1,234 alternatives, 185 selections, 342 estimated savings), all 15 additional selections are stacks with visible seams. They account for 30 estimated savings, not a mandate to remove brick courses. Compare the installed sites even when the catalogue layouts match, and inspect recesses, underside detail and future use of unoccupied connectors. Lint never chains edits. A separate benchmark rebuilds direct selections in memory before looking again.

[Pre-catalogue baseline](../../bench/design-lint/integration.md): **1,052 alternatives** (225 accepted, 723 conditional, 99 rejected, five unassessed). The 171 disjoint selections estimate **328 fewer installed parts**, of which **240** come from 134 conditional edits. The five unassessed proposals are wider Boombox slopes. The [frozen rectangular ledger](../../bench/design-lint/design-lint-revised.md) reproduced byte-for-byte (489 pairs: 113 accepted, 339 conditional, 37 rejected). The [runtime and memory comparison](../../bench/design-lint/integration.md#runtime-and-peak-memory) uses the same shadows for both parent implementations and the integration.

<details><summary>Illustrated pair controls from the frozen ledger</summary>

![Support and separation examples](../../bench/design-lint/design-lint-policy-support.webp)

</details>

### Plate screening and optional investigation

**Plate geometry retained and simplified.** Map actual matched seats on both faces into the plate frame. At each direct contact change, take the convex hull of nominal pitch cells. Report occupied connectors, face and grade counts, edge confinement, rows, area outside the hull, maximum projection, empty strips and later seat centres outside the previous hull. One occurrence with any positive projection yields one finding. Section steps are local and same-step placements unordered. Completion adds cross-section contacts. Check coverage before interpreting silence. [Algorithm and units](cantilever.md) · [CLI contract](../agent/reference/cli.md#design-lint)

**Removed from lint:** the composite score, `--cantilever-score`, branch ranking and presumed attachment roots. The former maximum mixed area, lever ratios and insertion geometry. A small earlier fitting could appear to carry most of a ship. Instead, `--cantilever-index N` can expose a fully seated plate for inspection without creating a finding. A bridge can have no projection and still have a gap. A cap can fill a contact hull without providing reinforcement.

**Moved to optional investigation:** choose physical mounts first. The framework can then remove the target vertex and trace routes back to those mounts, including later braces. For large assemblies, [local extraction](cantilever-local.md) retains the branch on the chosen side of a backing and refuses oversized bypasses. The ship comparison uses a free backing and a separately declared rigid jig; neither represents a hand by default.

**Preserved reviews:** `--cantilever-review RECORD` checks the connected geometry and step evidence and displays a matching review separately, without suppressing or changing findings. Version 2 records hashed the former presentation, so its reconstruction is confined to explicit compatibility checks. New version 3 records include the selected case, mounts, loads, limits, solver settings and rationale in the cache key. A geometry match is not consent to reuse a different load. `within_limits` and `limits_exceeded` describe the experiment only. Acceptance requires explicit agent authorization; potential seats remain inconclusive.

The whole-model `review` cache is distinct. Carlos's `workflow.shadow_fingerprint` includes nested `.dat` paths, sizes and modification times (or archive content hashes). It invalidates cached reviews on ordinary subpart changes but cannot detect directory edits preserving both size and timestamp.

## SS Nomadic: physical observation versus digital evidence

The builder reported inadequate support under two original tan 2×4 plates at printed step 10. **Both appear in the simplified screen**, MPD step 17, lines 406 and 408. Each had two lower seats and 2,400 of 3,200 LDU² outside the contact hull. A was attached along an edge; B was one row inward. Both have zero completed projection, so a final-only screen would miss them.

| Measurement, A / B | Original | Revision 1 | Revision 2A |
|---|---:|---:|---:|
| Maximum projection at installation (LDU) | 60 / 40 | 0 / 20 | 0 / 20 |
| Farthest later seat beyond preceding hull (LDU) | 50 / 30 | 0 / 10 | 0 / 10 |
| All plate findings (all temporary) | 4 | 5 | 8 |
| Plates withheld near incomplete evidence | 24 | 22 | 21 |
| Consolidation alternatives / unassessed, including catalogue | 57 / 9 | 19 / 8 | 18 / 8 |
| Estimated parts saved / conditional portion | 27 / 25 | 4 / 2 | 4 / 2 |

![Nomadic attachment rows and later seat positions](../../bench/design-lint/nomadic-steps.webp)

The supplied `models/rev1/` file is **Revision 2, variant A**, verified against archive hashes. Actual R1 installs posts and plates together; R2A separates the steps. Both now show the same improvement on A and B despite different total counts. The local experiments reproduced 72 loaded trials and 36 controls. They suggest reduced movement with the posts, not verified physical strength. Neither revision was physically tested here. [Case study, hashes, all findings and replay](../../bench/design-lint/nomadic.md)

## Reproduce without the private ship files

Follow [setup](../setup.md). Run from the repository root. Stop after `screen.json` for geometry alone. The subsequent example explicitly chooses a clamped base and a tiny display load, not a specification for ordinary handling.

```sh
./ldraw-agent doctor
out=$(mktemp -d)
./ldraw-agent lint examples/building-fittings/porch/scene.plan.json > "$out/porch.json"
.venv/bin/python - "$out" <<'PY'
import gzip, json, sys
from pathlib import Path
out = Path(sys.argv[1])
porch = json.loads((out/'porch.json').read_text())
print(porch['counts'])  # 10 accepted, 4 rejected
print(porch['optimization']['recommended'], porch['optimization']['parts_saved'])  # [11, 13] 4
cases = json.load(gzip.open('bench/design-lint/cantilever-evidence.json.gz'))
(out/'end.json').write_text(json.dumps(cases['end']['fixture']))
PY
./ldraw-agent lint "$out/end.json" > "$out/screen.json"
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

```sh
export OPENBLAS_NUM_THREADS=1
.venv/bin/python -m pytest -q -rs tests/test_design_lint.py tests/test_lint_runs.py tests/test_lint_catalogue.py tests/test_lint_expansion.py \
  tests/test_cantilever.py tests/test_cantilever_boundary.py tests/test_cli_reference.py \
  tests/test_report.py tests/test_validation.py tests/test_mujoco_review.py tests/test_review.py \
  tests/test_bench.py::test_entry_document_required_reading_stays_under_budget
.venv/bin/python -m pytest -q --durations=20  # includes all 15 differentials
```

Ubuntu 26.04 on WSL2, CPython 3.12.12, pyldraw3 1.7.0, shared official library and shadow data, ldraw-mujoco 0.5.0 / MuJoCo 4.1.0. Required agent reading: 5,729 estimated tokens against a 6,000 budget. See the [expansion regression record](../../bench/design-lint/expansion.md#regression-and-review-evidence) for the current split runs. The following table preserves the earlier integration baseline.

| Run | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Previous simplified-screen full run, before the last inset control | 893 | 59 | 1 |
| Integrated full run, before the mixed-run test and summary split | 912 | 60 | 2 |
| Final regression rerun excluding the unchanged differential suite | 898 | 60 | 2 |
| All differential cases in the full run, including Boombox and Copper Bean | 15 | 0 | 0 |
| Original focused integration run (before catalogue tests) | 157 | 0 | 1 |

**Not a green suite.** Both integrated runs retained the 59 known failing IDs, predominantly Technic connectivity, placement and authoring. The only additional failure, `tests/test_model_selector.py::test_library_environment_precedence`, compared a resolved library symlink against the literal worktree path. It failed on both `081ca623` and the integration with symlinked `data/ldraw`. With a local library directory, all three selector tests passed on both. No selector code or expectation was changed. The skips were the absent sibling `LegoTechnicSimulation` checkout and a 1×4 slope conflict fixture requiring deferred shadow data. A mixed plate/slope control independently verifies reselection on the existing data. Compare failing IDs with `awk '/^FAILED / {print $2}' RUN.log | LC_ALL=C sort`, not just totals.

[Seven example plans and controlled trials](../../bench/design-lint/cantilever.md): 91 eligible plates, 22 with a projection, only five still projecting at completion. All 14 historical reviews verified against freshly generated reports; 403 loaded trials replayed exactly. No existing model was edited.

## Questions for review

- Should estimates also separate visible seams from unknown visibility? What extra build time is acceptable for dense models?
- Which repeated or temporary observations should an agent group together without hiding assembly evidence?
- When does a route around a plate justify a local test? What boundary sensitivity would invalidate that reduction?
- Which use should the first measurements represent: seating, display or handling? A separation force is not stiffness. Measure both before fitting a model, and keep Nomadic for validation. [Literature and units](design-lint-research.md) · [Home protocol](cantilever-calibration.md)
