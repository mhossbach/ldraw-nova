# Nova design lint: technical review

**The linter identifies situations worth investigating. It does not decide whether a construction is acceptable.** Both rules are read-only and advisory. They use the same validated occurrences and full connector snapshot. Neither alters validation, edits the model or starts a simulation.

## Responsibilities

| Owner | What it does | What it does not establish |
|---|---|---|
| [Design lint](../../ldraw_tools/design_lint.py) | Locates possible rectangular consolidations and measures plate projections during assembly and at completion. | Whether to remove a seam, add a support or run a test. |
| [Nova framework](../../ldraw_tools/cantilever_fixture.py) | Provides matched contacts, occurrence paths, box proxies, fixture-relative return paths, local extraction and [review identity](../../ldraw_tools/cantilever_review.py). | Which part is held or whether a graph path is strong enough. |
| [Optional MuJoCo probe](../../ldraw_tools/cantilever_probe.py) | Applies specified loads to a chosen fixture; reports motion, rotation, separation, release and comparisons with supplied limits. | Actual clutch force, safe handling or physical acceptance. The normal rigid-link gravity hold is a different test. |
| [Agent](../agent/cards/review.md#review-cantilever-warnings) | Checks intent, assembly access and use. Chooses whether to investigate, the case, backing, force and tolerances, whether a physical test is needed, and whether to keep the construction. | A finding count is not a quality target. A decoration or temporary projection can be kept without a simulation. |

## What changed and why

**Plate geometry retained and simplified.** Map actual matched seats on both faces into the plate frame. At each direct contact change, take the convex hull of nominal pitch cells. Report occupied connectors, face and grade counts, edge confinement, rows, area outside the hull, maximum projection, empty strips and later seat centres outside the previous hull. One occurrence with any positive projection yields one finding. Section steps are local and same-step placements unordered. Completion adds cross-section contacts. Check coverage before interpreting silence. [Algorithm and units](cantilever.md) · [CLI contract](../agent/reference/cli.md#design-lint)

**Removed from lint:** the composite score, `--cantilever-score`, branch ranking and presumed attachment roots. The former maximum mixed area, lever ratios and insertion geometry. A small earlier fitting could appear to carry most of a ship. Instead, `--cantilever-index N` can expose a fully seated plate for inspection without creating a finding. A bridge can have no projection and still have a gap. A cap can fill a contact hull without providing reinforcement.

**Moved to optional investigation:** choose physical mounts first. The framework can then remove the target vertex and trace routes back to those mounts, including later braces. For large assemblies, [local extraction](cantilever-local.md) retains the branch on the chosen side of a backing and refuses oversized bypasses. The ship comparison uses a free backing and a separately declared rigid jig; neither represents a hand by default.

**Preserved reviews:** `--cantilever-review RECORD` checks the connected geometry and step evidence and displays a matching review separately, without suppressing or changing findings. Version 2 records hashed the former presentation, so its reconstruction is confined to explicit compatibility checks. New version 3 records include the selected case, mounts, loads, limits, solver settings and rationale in the cache key. A geometry match is not consent to reuse a different load. `within_limits` and `limits_exceeded` describe the experiment only. Acceptance requires explicit agent authorization; potential seats remain inconclusive.

**Consolidation unchanged in scope.** The existing rule checks colour binding, section and step boundaries, dependencies, peer sites, endpoint poses and collisions across installed copies. `accepted` means the proposal met those checks, not that the seam should disappear. No new replacement rule was added. The [seven-model ledger](../../bench/design-lint/design-lint-revised.md) reproduced byte-for-byte: 489 alternatives, 113 accepted, 339 conditional and 37 rejected. Pickup #24 preserves 32 confirmed sites. Porch #4 would join independent groups despite preserving eight sites.

<details><summary>Illustrated merge comparisons</summary>

![Support and separation examples](../../bench/design-lint/design-lint-policy-support.webp)

</details>

## SS Nomadic: physical observation versus digital evidence

The builder reported inadequate support under two original tan 2×4 plates at printed step 10. **Both appear in the simplified screen**, MPD step 17, lines 406 and 408. Each had two lower seats and 2,400 of 3,200 LDU² outside the contact hull. A was attached along an edge; B was one row inward. Both have zero completed projection, so a final-only screen would miss them.

| Measurement, A / B | Original | Revision 1 | Revision 2A |
|---|---:|---:|---:|
| Maximum projection at installation (LDU) | 60 / 40 | 0 / 20 | 0 / 20 |
| Farthest later seat beyond preceding hull (LDU) | 50 / 30 | 0 / 10 | 0 / 10 |
| All plate findings, including temporary projections | 4 | 5 | 8 |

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
print(json.loads((out/'porch.json').read_text())['counts'])  # 6 accepted, 4 rejected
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
.venv/bin/python -m pytest -q tests/test_design_lint.py tests/test_design_lint_differential.py \
  tests/test_cantilever.py tests/test_cantilever_boundary.py tests/test_cli_reference.py \
  tests/test_report.py tests/test_validation.py tests/test_mujoco_review.py \
  tests/test_bench.py::test_entry_document_required_reading_stays_under_budget
```

Ubuntu 26.04 on WSL2, CPython 3.12.12, pyldraw3 1.7.0, shared official library and shadow data, ldraw-mujoco 0.5.0 / MuJoCo 4.1.0. The focused checks passed (115 in the short run, 15 differential cases in the full run). Required agent reading: 5,721 estimated tokens against a 6,000 budget.

| Full suite (`.venv/bin/python -m pytest -q --tb=line`) | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Master `379be7a4`, earlier baseline | 818 | 60 | 1 |
| Previous milestone `ebd7c8ec` | 895 | 59 | 1 |
| Simplified screen | 893 | 59 | 1 |

**Not a green suite.** Sorted failing node IDs matched the previous milestone exactly, predominantly Technic connector and authoring cases. Three obsolete threshold tests were replaced by one replay of all historical reviews. The final focused run also covered an additional inset-row control and the summary hint added after the full run, plus the reading budget. To compare two completed pytest logs, extract each failure list with `awk '/^FAILED / {print $2}' RUN.log | LC_ALL=C sort` and compare the lists, not just the totals.

[Seven example plans and controlled trials](../../bench/design-lint/cantilever.md): 91 eligible plates, 22 with a projection, only five still projecting at completion. All 14 historical reviews verified against freshly generated reports; 403 loaded trials replayed exactly. No existing model was edited.

## Questions for review

- Which repeated or temporary observations should an agent group together without hiding assembly evidence?
- When does a route around a plate justify a local test? What boundary sensitivity would invalidate that reduction?
- Which use should the first measurements represent: seating, display or handling? A separation force is not stiffness. Measure both before fitting a model, and keep Nomadic for validation. [Literature and units](design-lint-research.md) · [Home protocol](cantilever-calibration.md)
