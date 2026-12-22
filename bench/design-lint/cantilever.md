# Cantilever screening: which projections deserve a closer look?

**The original overlap is detectable.** Two `3020` plates shifted by three pitches share two seats at the short edge. The second plate has **75% outside the attachment hull**, 60 LDU (24 mm) of projection, or **7.5 body thicknesses**. A press at the opposite stud row acts 50 LDU (20 mm) beyond the hull. The geometric score is **5.625**. No force estimate enters that score. Both the original placement and several deliberately different support arrangements pass ordinary build checks.

![Three plate attachment patterns, a return path added under an end post, and the simulated tower response](cantilever.svg)

[Design and algorithm](../../docs/maintainers/cantilever.md) · [Run and reuse a probe](../../docs/agent/reference/cli.md#cantilever-screening) · [Raw fixtures, scenes and results (gzip JSON)](cantilever-evidence.json.gz)

## What the warnings mean

- **Geometric true positive:** the test-build pattern above. The occupied row covers 800 of 3,200 square LDU. A new cap on the exposed row does not by itself support the plate. The two pressure witnesses are tested against the *preceding* step. The concern is access for a supporting finger, not inevitable breakage.
- **Negative controls:** the two end rows have a full convex hull, even with nothing in the middle. Support by the middle two rows leaves two 20 LDU projections, scoring 1.25. Neither triggers the default. Neither test rules out bending inside a span.
- **Independent reinforcement:** add a far post in step 3. Removing the plate vertex still isolates that post. In step 4, a bridge across the bottoms of the two posts closes a path back to the original mount. The plate's seats did not change, but its projection score goes from 5.625 to zero. A strap above the plate returning to a separately mounted post also works. A decorative top attachment without this path remains dependent.
- **Vertical case:** five `3003` bricks over a fully seated plate leave zero planar overhang. Their outer end is 128 LDU from the reference plane, over a nominal 40 LDU width: 3.2. The largest simulated displacement at the fifth brick was 2.91 mm versus 0.09 mm at one brick. Rotation of the whole build changes neither measurement frame nor the screen.
- **False positive for a specified use:** the same end-only geometry can be acceptable for a small, defined load. The 0.01 N fixture below met all declared limits. Its review is retained, not an instruction to change the plate. A physical pass under ordinary play or insertion pressure has **not** been established.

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

Maxima are taken separately across handling cases, including the branch extremity when present. The new tip cap's two **pre-installation presses** each moved the loading point 3.97 mm with 9.37° rotation at 0.10 N; the completed assembly's handling maximum was 6.24 mm. Potential seats make this comparison inconclusive. The [evidence](cantilever-evidence.json.gz) contains 403 loaded trials plus unloaded controls. `through_step: null` denotes the completed model; a press on step *k* runs through *k−1*. A record also contains site-specific opening and release indices into that stage's `links`.

**Declared criteria for these examples:** no released seat, no loss of attachment, at most 1 mm point displacement, 5° loaded-body rotation and 0.25 mm seat displacement. These are example design tolerances, not certification criteria. A valid in-limit run needs a recorded reason to be accepted. Potential seats remain exploratory even if within limits. `confirmed_mechanical_concern` means a breach **inside the stated simulation**, not confirmation of a physical defect.

**Assumptions and sensitivities**

1. Clamp the prior direct mounts, not the plate. Isolate the stud-connected component; rebuild section-local prefixes independently. No gravity, table, hand, contact collision, sliding friction or interference. Bodies are rigid boxes (profile body where available, otherwise oriented bounds) at an assumed effective density of 400 kg/m³. Approximate corners may be empty space. No material bending or plastic failure is modeled.
2. Four soft point constraints per seat at radius 1.6 mm, positive `solref` time constant 2 ms and damping ratio 1. This is solver compliance, **not** a measured spring constant. No Coulomb friction law; constraints resist shear. Disable the seat when any patch point opens 0.5 mm along the current stud axis. This hypothetical clutch rule ignores shear-only release and re-engagement. Monitor Euclidean separation independently, including compression. A lost path to all clamps ends the trial.
3. Unloaded control followed by independent resets. Ramp each world-fixed force over 10 ms and hold for 30 ms, sampling every 0.2 ms. Apply at a body-following point. Test ±X, ±Y, ±Z in the original plate frame, and the insertion normal for each exposed new seat. Neither actual human loads nor their distribution are known.
4. **Sensitivity check:** at 0.10 N, varying only the time constant from 1 to 2 to 4 ms produced 1.37, 5.28 and 10.08 mm on the end fixture. Only the last released. Calibrate mass, clutch and stiffness against physical samples before using absolute displacement or failure numbers. A new fixture, load, tolerance or compliance hypothesis requires a new review.

## Existing examples: screen before editing

Seven passing `examples/**/scene.plan.json` plans, 91 eligible plates. No source model was changed. The `10226-socket-wing` plan failed baseline assembly checks including `assembly.nonrigid` and `assembly.library_internal`; excluded, not counted as clean.

| Example | Eligible | Positive score | ≥2 | ≥3 | ≥4 |
|---|---:|---:|---:|---:|---:|
| `30050-micro-shuttle` | 12 | 9 | 7 | 1 | 1 |
| `4915-tractor-unit` | 6 | 1 | 1 | 1 | 0 |
| `building-fittings/porch` | 4 | 4 | 2 | 0 | 0 |
| `building-fittings/battlement` | 5 | 0 | 0 | 0 | 0 |
| `archive/building-atlas/details/market-stall` | 11 | 2 | 0 | 0 | 0 |
| `archive/vehicle-atlas/pickup` | 51 | 14 | 8 | 6 | 0 |
| `21319-patterned-floor` | 2 | 0 | 0 | 0 | 0 |

| Shuttle | Tractor |
|---|---|
| ![Existing shuttle view](../../examples/30050-micro-shuttle/renders/home.png) | ![Existing tractor view](../../examples/4915-tractor-unit/renders/home.png) |
| Occurrence 7: one new off-hull seat in step 6. Pre-press displacement 0.044 mm; completed handling 1.91 mm. | Occurrence 18: zero final plate projection, but the branch extends 28 LDU beyond the hull. Exploratory releases in later stages. |

Both pictured cases include potential seats, so **neither is confirmed**. The porch's occurrence 26 stayed within the example limits (0.602 mm, 2.63°, 0.074 mm), but potential contacts preclude acceptance. A likely nuisance cluster is the pickup: eight section-only warnings with zero completed projection and no prior direct mounts. These are poor reasons to redesign a finished vehicle. Fixture choice is ambiguous; the probe declined to invent a clamp for occurrence 17. These examples do not provide independent physical truth labels or a measured false-positive rate.

**Recommendation:** use 2 for exploratory screening (18 warnings), 3 for a shorter queue (8), and keep lower-scoring off-hull presses visible when reviewing the full evidence. At 4 only one example warning remains: that would drop the tower control and both shuttle step-6 witnesses. Review intentional projections, inaccessible clamps, potential seats and repeated modules before editing. The support graph covers ordinary stud pairs only. Non-stud ties, part flexibility, same-step order, global subassembly timing and the builder's hand can all change the conclusion.

## Reproduction and regression

Run `./setup.sh --yes` in a supported checkout. Run `pytest` through `.venv/bin/python -m pytest -q tests/test_cantilever.py` and use the [CLI procedure](../../docs/agent/reference/cli.md#cantilever-screening) with the example names above. To replay a controlled case, extract e.g. `pair.fixture` from the gzip JSON as a plan, lint it and probe index 1. Each evidence entry includes the shared `cantilever` screen and `records`; standalone records can be passed back to `--cantilever-review`. Keep the original conditions and version binding. Do not treat checksums as signatures.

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
