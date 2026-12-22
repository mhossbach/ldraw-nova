# Run optimization and plate screening on the same assembly

Compare [Carlos's optimizer](https://github.com/anteloc/ldraw-nova/commit/9a0887a8e16b59989c573203d8927b452d9bdd58), the plate screen at `081ca623` and the integration at `3df420b8`. All use the **same** `data/offLibShadow` Git tree (`a4a5fb7d`), without the 429 additions. See the [technical overview](../../docs/maintainers/design-lint-review.md) for the architecture, timings and regression results. The inputs were read-only; rebuilds used in-memory copies.

This is the **pre-catalogue baseline**. Use `4bf9817a` to reproduce the original totals. See [final bounded expansion](expansion.md) for current counts and comparison commands, and [initial pair discovery](pairs.md) for the iterative study.

## Seven consolidation inputs

The per-model alternative counts are not counts of distinct edits. Each selection uses disjoint source placements. Savings include repeated installations of edited sections, not overlapping alternatives. Conditional savings are a **subset**, not an addition.

| Input | Alternatives | Accepted | Conditional | Rejected | Unassessed | Selected edits | Estimated parts saved | Of which conditional |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Porch | 14 | 10 | 0 | 4 | 0 | 2 | 4 | 0 |
| Battlement | 4 | 0 | 4 | 0 | 0 | 2 | 3 | 3 |
| Market stall | 11 | 1 | 2 | 8 | 0 | 3 | 3 | 2 |
| Boarding stairs | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Pickup | 43 | 6 | 11 | 26 | 0 | 8 | 11 | 7 |
| Boombox | 27 | 0 | 13 | 9 | 5 | 11 | 11 | 11 |
| Copper Bean | 953 | 208 | 693 | 52 | 0 | 145 | 296 | 217 |
| **Total** | **1,052** | **225** | **723** | **99** | **5** | **171** | **328** | **240** |

- The [489 rectangular pairs](design-lint-revised-candidates.csv) match the frozen ledger byte-for-byte. Run discovery adds 371 rectangular triples, 173 rectangular quadruples and 19 slope alternatives. The five unassessed Boombox trials lack complete replacement evidence; they are not rejections.
- The selected set contains 37 accepted and 134 conditional edits. Seam sampling classified **147 visible, 23 unknown, one low-risk**. A change may preserve the measured connector geometry yet remove an intentional line. There is no recommendation to remove 328 parts.
- Non-empty selections passed joint checks. The five editable plans above rebuilt with the listed savings and no pose changes to untouched occurrences. Copper Bean is an MPD; this is **not** a joint source rebuild of its 145 edits. The [four historical mesh samples](../design_lint_mesh_review.py) still yielded no penetrating pair above 0.5 LDU; they cover two local pair proposals only.

## Reproduce

After [setup](../../docs/setup.md), activate `.venv` and run the [seven-model ledger commands](design-lint-revised.md#performance-and-verification) beginning with `reports=$(mktemp -d)`. Keep that directory and shell. The ledger intentionally filters rectangular pairs; the saved reports still contain **all** alternatives. Check selections and direct plan rebuilds:

```sh
python - "$reports" <<'PY'
import gzip, json, subprocess, sys
from pathlib import Path
models = json.load(gzip.open('bench/design-lint/design-lint-policy-evidence.json.gz'))['models']
for i, model in enumerate(models):
    path = Path(sys.argv[1])/f'final-{i}.json'
    report = json.loads(path.read_text())
    plan = report['optimization']
    chosen = [c for c in report['candidates'] if c.get('selected')]
    assert sorted(plan['recommended']) == [c['number'] for c in chosen]
    keys = [(c['section'], p.get('id', p.get('line'))) for c in chosen for p in c['placements']]
    assert len(keys) == len(set(keys))
    assert plan['combined']['status'] == ('checked' if chosen else 'no_edits')
    assert plan['parts_saved'] == sum((len(c['placements'])-1)*c['affected_copies'] for c in chosen)
    conditional = sum(c['parts_saved'] for c in chosen if c['status'] == 'conditional')
    print(model['input'], report['counts'], len(chosen), plan['parts_saved'], conditional)
    if chosen and model['input'].endswith('.json'):
        subprocess.run([sys.executable, '-m', 'bench.design_lint_rebuilds', model['input'], path,
                        '--recommended'], check=True)
PY
```

## Runtime and peak memory

Run `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m bench.design_lint MODEL --max-candidates 10000` in each configured checkout. Use `examples/copper-bean/copper-bean.mpd` and the [original ship](nomadic.md). We ran one fresh process at a time after pytest finished, rotating checkout order. Each row includes five wall times (seconds in run order) and median peak RSS. The measurements include library acquisition, validation and report serialization, not a mechanical probe.

| Model / code | Wall times (s) | Median (s) | Median MiB |
|---|---|---:|---:|
| Copper Bean / `081ca623` | 16.94, 9.81, 11.50, 11.42, 10.84 | 11.42 | 218.4 |
| Copper Bean / `9a0887a8` | 34.53, 18.29, 19.04, 22.02, 38.21 | 22.02 | 319.7 |
| Copper Bean / integrated | 79.43, 26.48, 18.51, 22.80, 27.90 | 26.48 | 345.3 |
| Nomadic / `081ca623` | 7.73, 3.49, 5.85, 8.21, 4.26 | 5.85 | 130.2 |
| Nomadic / `9a0887a8` | 6.45, 3.51, 3.57, 4.04, 7.97 | 4.04 | 130.1 |
| Nomadic / integrated | 9.71, 3.82, 3.73, 4.24, 4.12 | 4.12 | 130.7 |

Timings varied substantially. The first integrated Copper Bean run took 79.43 s, including 50.84 s in candidate assessments. We retained it and extended **all** configurations from three to five repeats. No candidate fell back to a full trial. The optimizer and integration made identical candidate-phase matcher calls on every repeat (15,300 on Copper Bean, 458 on Nomadic), versus 6,389 and 379 under pair-only discovery. Copper Bean grew from 429 to 953 alternatives and also reports 124 plate projections. Budget for a larger report and more work on dense assemblies. These measurements do not isolate the cost of either rule or establish a speedup on the ship.

## Independence and boundaries

The comparison used these seven inputs plus Micro Shuttle, Tractor Unit and Patterned Floor from the [seven-plan plate study](cantilever.md), all three [Nomadic editions](nomadic.md), `examples/recipes/roof-slope-row.plan.json` and `strip(13)` in [the run tests](../../tests/test_lint_runs.py). Across all 15 inputs, the integrated `cantilever` objects matched `081ca623` exactly. With that field removed, the other report data matched Carlos's optimizer after normalizing absolute checkout paths and excluding the advisory `action` text. The 13-slope fixture saved six parts in the in-memory rebuild, with 21 wider proposals unassessed. The roof selection saves two on paper but requires preserving authored seats; it was not directly rewritten.

`test_selected_runs_leave_installed_plates_intact` checks an end-held four-plate run alongside a slope pair. The original four plate observations survive both a constrained assessment budget and an injected simultaneous replacement conflict. The optimizer chooses another batch; it does not change the plate screen. This exercises conflict recovery on the existing shadows, independently of the wider-slope test that needs the deferred data.
