# Cantilever screening: which projections deserve a closer look?

**The original overlap is detectable.** Two `3020` plates shifted by three pitches share two seats at the short edge. The second plate has **75% outside the attachment hull**, 60 LDU (24 mm) of projection, or **7.5 body thicknesses**. A new seat on the opposite stud row is 50 LDU (20 mm) beyond the previous hull. No load or risk score is inferred. Both the original placement and several deliberately different support arrangements pass ordinary build checks.

![Three plate attachment patterns, a return path added under an end post, and the simulated tower response](cantilever.svg)

[Design and algorithm](../../docs/maintainers/cantilever.md) · [Run and reuse a probe](../../docs/agent/reference/cli.md#cantilever-screening) · [Raw fixtures, scenes and results (gzip JSON)](cantilever-evidence.json.gz)

## What belongs to which check?

- **A — direct geometry.** An end row covers 800 of 3,200 square LDU. Adding a cap at the other end fills the hull, but does not prove reinforcement. Lint retains the earlier projection and the two new seat centres outside the preceding hull. Middle rows leave two 20 LDU projections. Both end rows leave a 40 LDU internal strip but no projection. None of these measurements predicts bending.
- **B — framework paths.** Add a far post in step 3, then bridge the bottoms of the posts in step 4. The plate's direct contacts do not change in step 4, so lint has nothing new to report. Given the original post as an explicit mount, the fixture tool finds a new path around the plate at step 4. A strap above the plate can also close a path. A path does not establish force capacity.
- **C — selected experiment.** Five `3003` bricks over a fully seated plate give zero projection. There is no automatic tower warning. Use `--cantilever-index 1` on this fixture to inspect it anyway. The branch reaches 128 LDU from the reference plane. Peak simulated displacement was 2.91 mm at five bricks versus 0.09 mm at one.
- **Agent decision.** A 0.01 N display-fixture case met its explicitly authorized limits. Keep its review for the same conditions. That says nothing about play or insertion pressure. An intentional decoration can also be kept without a simulation.

## Controlled MuJoCo experiment

These are **sensitivity experiments**, not measured LEGO properties. The standard `ldraw-mujoco` 0.5.0 hold importer joins confirmed stud attachments rigidly, with no clutch limit. It cannot answer how far a particular stud interface opens. This separate experiment uses MuJoCo 4.1.0 from the same installation. It does not replace interference checking, support checking, or the whole-model gravity hold.

| Fixture or stage | Force | Peak motion, mm | Rotation, deg | Max seat separation, mm | Interpretation |
|---|---:|---:|---:|---:|---|
| Two offset 2×4 plates, plate 1 clamped | 0.10 N | 5.281 | 10.68 | 0.320 | Simulated concern; no release |
| Same end row on a clamped 1×2 brick | 0.01 N | 0.573 | 1.16 | 0.035 | **Reviewed and accepted** for this small display-fixture load only |
| Same brick fixture | 0.10 N | 5.281 | 10.68 | 0.320 | Simulated concern; no release |
| Same brick fixture | 0.30 N | 10.030 | 20.31 | 0.727 | Both sites released under either normal direction |
| End post, before lower bridge | 0.10 N | 7.658 | 19.03 | 0.381 | Exploratory, dependent post |
| End post, completed lower bridge | 0.10 N | 2.137 | 4.29 | 0.137 | Smaller response, still inconclusive |
| Top strap, completed upper return | 0.10 N | 2.830 | 5.69 | 0.178 | Exploratory, smaller than before installation |
| Tower, completed | 0.10 N | 2.913 | 4.14 | 0.143 | Simulated concern, no release |

These are archived version 2 experiments, retained for comparison and replay. Maxima are taken separately across handling cases, including the branch extremity when present. The new tip cap's two **pre-installation presses** each moved the loading point 3.97 mm with 9.37° rotation at 0.10 N; the completed assembly's handling maximum was 6.24 mm. Potential seats make this comparison inconclusive. The [evidence](cantilever-evidence.json.gz) contains 403 loaded trials plus unloaded controls. `through_step: null` denotes the completed model; a press on step *k* runs through *k−1*. A record also contains site-specific opening and release indices into that stage's `links`.

**Declared criteria for these examples:** no released seat, no loss of attachment, at most 1 mm point displacement, 5° loaded-body rotation and 0.25 mm seat displacement. These are example design tolerances, not certification criteria. A valid in-limit run needs a recorded reason to be accepted. Potential seats remain exploratory even if within limits. The historical `confirmed_mechanical_concern` means a breach **inside the stated simulation**, not confirmation of a physical defect. New records say `limits_exceeded` or `within_limits` unless inconclusive or explicitly accepted.

**Assumptions and sensitivities**

1. These historical fixtures clamped prior direct mates, not the plate. New probes require the agent to specify mounts and case explicitly. Isolate the stud-connected component; rebuild section-local prefixes independently. No gravity, table, hand, contact collision, sliding friction or interference. Bodies are rigid boxes (profile body where available, otherwise oriented bounds) at an assumed effective density of 400 kg/m³. Approximate corners may be empty space. No material bending or plastic failure is modeled.
2. Four soft point constraints per seat at radius 1.6 mm, positive `solref` time constant 2 ms and damping ratio 1. This is solver compliance, **not** a measured spring constant. No Coulomb friction law; constraints resist shear. Disable the seat when any patch point opens 0.5 mm along the current stud axis. This hypothetical clutch rule ignores shear-only release and re-engagement. Monitor Euclidean separation independently, including compression. A lost path to all clamps ends the trial.
3. Unloaded control followed by independent resets. Ramp each world-fixed force over 10 ms and hold for 30 ms, sampling every 0.2 ms. Apply at a body-following point. Test ±X, ±Y, ±Z in the original plate frame, and the insertion normal for each exposed new seat. Neither actual human loads nor their distribution are known.
4. **Sensitivity check:** at 0.10 N, varying only the time constant from 1 to 2 to 4 ms produced 1.37, 5.28 and 10.08 mm on the end fixture. Only the last released. Calibrate mass, clutch and stiffness against physical samples before using absolute displacement or failure numbers. A new fixture, load, tolerance or compliance hypothesis requires a new review.

## Existing examples: screen before editing

Seven passing `examples/**/scene.plan.json` plans, 91 eligible plates. No source model was changed. The `10226-socket-wing` plan failed baseline assembly checks including `assembly.nonrigid` and `assembly.library_internal`; excluded, not counted as clean.

| Example | Eligible | Projection at any stage | Still projecting at completion | Prior score ≥2 (historical) |
|---|---:|---:|---:|---:|
| `30050-micro-shuttle` | 12 | 4 | 4 | 7 |
| `4915-tractor-unit` | 6 | 0 | 0 | 1 |
| `building-fittings/porch` | 4 | 2 | 0 | 2 |
| `building-fittings/battlement` | 5 | 0 | 0 | 0 |
| `archive/building-atlas/details/market-stall` | 11 | 2 | 1 | 0 |
| `archive/vehicle-atlas/pickup` | 51 | 14 | 0 | 8 |
| `21319-patterned-floor` | 2 | 0 | 0 | 0 |
| **Total** | **91** | **22** | **5** | **18** |

| Shuttle | Tractor |
|---|---|
| ![Existing shuttle view](../../examples/30050-micro-shuttle/renders/home.png) | ![Existing tractor view](../../examples/4915-tractor-unit/renders/home.png) |
| Occurrence 7: one new off-hull seat in step 6. Pre-press displacement 0.044 mm; completed handling 1.91 mm. | Occurrence 18: zero final plate projection, but the branch extends 28 LDU beyond the hull. Exploratory releases in later stages. |

Both pictured experiments include potential seats and are exploratory. The tractor's branch is no longer a plate finding. The pickup now shows 14 section-only projections; none persists at completion. Review repeated modules and the actual build order before deciding whether to do anything. These counts are not an accuracy measure. The new screen includes small projections and omits branch-only warnings, so it is neither a stricter nor a looser version of the former threshold.

## Reproduction and regression

Run `./setup.sh --yes` in a supported checkout. Run `pytest` through `.venv/bin/python -m pytest -q tests/test_cantilever.py` and use the [CLI procedure](../../docs/agent/reference/cli.md#cantilever-screening) with the example names above. To replay a controlled case, extract e.g. `pair.fixture` from the gzip JSON as a plan, lint it and probe index 1. Each archived entry includes its original version 2 `cantilever` screen and `records`; standalone records can be passed back to `--cantilever-review`. Keep the original conditions and version binding. Do not treat checksums as signatures.

The [technical review](../../docs/maintainers/design-lint-review.md#regression-checks) records current regression results against master. To check all 14 review bindings and replay the 403 loaded trials with the original solver version, run from the repository root. One record has no trials because there was no justified mount. Exact floating-point equality is a same-toolchain check; inspect differences before drawing conclusions on other platforms.

```sh
bin/uv-tools/ldraw-mujoco/bin/python - <<'PY'
import gzip, json, tempfile
from pathlib import Path
from ldraw_tools.cantilever_probe import experiment
from ldraw_tools.cantilever_review import apply_review

records = trials = 0
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'review.json'
    for name, entry in json.load(gzip.open('bench/design-lint/cantilever-evidence.json.gz')).items():
        screen = entry['cantilever']
        for record in entry['records']:
            path.write_text(json.dumps(record), encoding='utf-8')
            apply_review(screen, path)
            assert screen['review_match'] == 'current', name
            records += 1
            if 'stages' in record:
                finding = next(f for f in screen['findings'] if f['index'] == record['index'])
                stages = experiment(screen['probe_scene'], finding, record['conditions'])
                assert stages == record['stages'], name
                trials += sum(len(stage['trials']) for stage in stages)
assert (records, trials) == (14, 403)
print(records, 'current records;', trials, 'loaded trials reproduced')
PY
```
