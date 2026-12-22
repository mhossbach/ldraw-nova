# SS Nomadic: does the screen catch the physical build problem?

**The simplified screen finds both original tan 2×4 plates.** In both revised editions, A no longer projects and B retains a one-pitch projection. The same seat geometry now gives the same observations despite differences in step grouping. No model was edited and no special case was added to lint.

![Assembly steps and lower support maps for both tan plates](nomadic-steps.webp)

## Evidence and revision identity

**Physical observation.** The builder reported inadequate support under both tan plates at printed booklet step 10 of the original. The archived `rev1/test-build.md` records the addition of eight white `85861` pieces in four two-high posts. It describes Revision 1 as a digital candidate awaiting a second build. It also records a separate difficulty installing the propeller assemblies. Neither a force measurement nor physical validation of the revisions is available. Printed step numbers are not MPD steps.

**Correction to the initial comparison.** The supplied `models/rev1/ai-ss-nomadic-original.mpd` is byte-identical to **R2A**, not R1. The title “Revision 2 | A original” refers to the variant. We compared the original and revised files against the Nomadic project archive and verified both revised hashes in the respective `SHA256SUMS` manifests. Even the original and actual R1 share a title; compare bytes, not names.

| Archive file under `nomadic-1912/` | SHA-256 |
|---|---|
| `origin/ai-ss-nomadic.mpd` | `f36f4c93c0e4e4dfb063abf0b080a19115f832430185391a7e41943574c83863` |
| `rev1/ai-ss-nomadic.mpd` | `95c00e775b6dba49c3e4027b8338f08006f89d177321cf59e0dc63f581248f02` |
| `rev2/models/A-original/ai-ss-nomadic-original.mpd` | `0c7deed9adfd70bf867f8c1ae0464dd20f21b6c291481ea3531809c6a23cd4f4` |

## Which weakness changed?

Match by pose: colour 19 `3020.dat` at `(0, −56, Z)` in `nomadic.ldr`. Each row has two confirmed lower seats at X = ±10. Only A was supported at the extreme end; B's row was one pitch inward. Distances are LDU (0.4 mm each). The pressure arm is the distance from a new seat centre to the **prior pitch-cell hull**, not a measured moment about a known physical pivot. `#` is the expanded occurrence index, followed by the one-based MPD line.

| Plate | Edition | # / line | Lower rows Z | Area outside at placement (LDU²) | Max projection | Farthest later seat beyond prior hull |
|---|---|---|---|---:|---:|---:|
| A, Z 210 | Original | 190 / 406 | 180 | 2,400 (75%) | 60 | 50 |
| A | R1 | 172 / 367 | 180, **240** | 0 | 0 | 0 |
| A | R2A | 171 / 417 | 180, **240** | 0 | 0 | 0 |
| B, Z 370 | Original | 191 / 408 | 380 | 2,400 (75%) | 40 | 30 |
| B | R1 | 173 / 369 | **340**, 380 | 800 (25%) | 20 | 10 |
| B | R2A | 172 / 419 | **340**, 380 | 800 (25%) | 20 | 10 |

- **Original:** MPD step 17 installs the stacks and plates together. Step 18 adds the transverse strip. Step 19 adds six off-hull seats per plate. The jumper `15573` at Z 240 is 20 mm beyond A's support hull; `3069b` at Z 340 is 12 mm beyond B's. Several tile contacts are potential. The completed hull includes the caps and has no projection. A final-only check would miss both original cases. Neither the hull nor the later seat locations tell us how hard the builder pressed.
- **R1:** step 14 installs the posts and plates together; steps 15 and 16 add the strip and upper details. Additional lower rows remove the long arms. B still has two seats 4 mm beyond the hull at Z 400. A has a 40 LDU empty strip between its end rows but no projecting corner. That is not a test for bending.
- **R2A:** step 31 (page comment 32) installs posts separately, before the plates at step 33 (page 34). The corresponding details arrive at steps 34 and 36 (the latter on page 37). The old score treated earlier posts as fixed roots and reported both A and B for attached fittings, even though it reported neither in R1. The new screen treats earlier and same-step mates alike once present, without treating either as fixed.

**Review recommendation:** keep the added supports. Inspect access for supporting the last row of B during installation. A residual 4 mm offset is a reason to look at the instructions, not a reason by itself to redesign.

## Other observed projections

![Highlighted plates with an observed projection in the original, R1 and R2A](nomadic-findings.webp)

Xray/LeoCAD reported that bounds omit some embedded hull parts. Highlighting locates occurrences; Nova supplies the contact counts. The remaining findings all have a maximum projection of 20 LDU and a greatest later seat offset of 10 LDU. Numbers are **# / line / MPD step**.

| Original | R1 | R2A | Direct observations |
|---|---|---|---|
| 2 / 14 / 1 | 2 / 14 / 1 | 2 / 15 / 1 | `3020`, four initial seats; 1,600 LDU² outside. The projection disappears at steps 3 / 2 / 3. |
| 112 / 244 / 11 | 82 / 181 / 8 | 79 / 203 / 18 | Aft `3020`, six lower seats; two later seats outside the preceding hull at steps 12 / 10 / 21. Near the reported stern difficulty, not proof of its cause. |
| — | 90 / 198 and 95 / 208 / 9 | 89 / 227 and 94 / 237 / 20 | Mirrored `3623` strips start with one seat. The projection disappears at step 10 in R1 and step 22 in R2A. |
| — | — | 66 / 165 / 12 | `3021`, four initial contacts, ten at step 13. |
| — | — | 178 / 433 and 179 / 435 / 34 | `3710`, two initial contacts each, four at step 35. |

Every measured projection here is temporary. Original #117/#118 no longer flag: the old rule had treated 208 pieces, including the hull, as hanging from small stern fittings. That was an inferred fixture, not a measurement. Removing it does not establish that those fittings are strong.

All three passed baseline validation, not a strength test. The archived R1 build report separately records that whole-model interference stopped the final hold. Each file had five incomplete connector occurrences. For original / R1 / R2A respectively: **229 / 211 / 210** occurrences; **62 / 52 / 51** eligible plates; **24 / 22 / 21** withheld near incomplete metadata; **34 / 25 / 22** with no projection and **4 / 5 / 8** with projections. The previous score produced 6 / 2 / 8 warnings of different kinds. No warning was converted into a mechanical acceptance.

**Catalogue extension.** The [final pair and stack expansion](expansion.md) reproduced all three cantilever objects, the archived local mechanics and the following counts unchanged. The [offline pair study](pairs.md#ss-nomadic) adds 14 selected inverted-curve pairs on the original and none on the revisions. All 14 replacement poses match both revised editions. Totals are now 57 / 19 / 18 alternatives and 27 / 4 / 4 estimated savings, with no change to plate observations.

**Integrated run comparison before catalogue discovery.** With the original shadows, the optimizer found 24 / 15 / 14 alternatives. Five per edition were unassessed (`incomplete_peer_connectors`). The disjoint selections estimate 13 / 4 / 4 fewer installed parts, including 11 / 2 / 2 from conditional candidates. No replacement was applied. Plate observations, retained bodies and experiment results matched the archive exactly. [Connector investigation](../../docs/maintainers/design-lint-connectors.md) · [Integrated evaluation](integration.md)

## Local MuJoCo experiment — uncalibrated

The ordinary probe refuses components over 100 bodies. Instead of clamping the fragile post tops, we retained all stud paths from each plate back to its `3035` deck, including the posts and trim. The only removed edges are on the deck (36 for A, 50 for B). [Cut selection and limitations](../../docs/maintainers/cantilever-local.md).

| Stage before the press → completed | Full component | A including deck | B including deck |
|---|---:|---:|---:|
| Original, step 18 → final | 197 → 210 | 9 → 15 | 6 → 11 |
| R1, step 15 → final | 179 → 192 | 13 → 19 | 10 → 15 |
| R2A, step 35 → final | 178 → 191 | 13 → 19 | 10 → 15 |

**Simulated peak relative movement (mm), free / fixed.** A hypothetical 0.01 N normal press acts at X ±10, Y −56. The free deck receives an equal, opposite, collinear reaction; the fixed deck represents a hypothetical jig. Neither is a hand model or a guaranteed bound. Completion repeats the same virtual interface load, not an assertion of physical access. R1 and R2A gave identical movement at the sampled stations. Across 72 loaded trials and 36 unloaded controls no modeled seat released.

| Station | Original before | R1 and R2A before | Original final | R1 and R2A final |
|---|---:|---:|---:|---:|
| A, Z 240 | 10.177 / 9.171 | 0.032 / 0.033 | 5.535 / 4.111 | 0.033 / 0.035 |
| B, Z 340 | 6.138 / 6.177 | 0.032 / 0.032 | 4.917 / 3.802 | 0.033 / 0.034 |
| B, Z 400 | 1.942 / 1.945 | 0.060 / 0.059 | 1.485 / 1.148 | 0.061 / 0.062 |

Before the jumper, A's free simulation changed from 23.82° / 0.324 mm peak rotation / patch separation to 0.14° / 0.015 mm. Both boundary choices suggest less motion, but **do not use these numbers to predict physical displacement**. The soft constraints, proxy masses, potential seats and omissions of collisions, friction law, gravity and plate bending matter. See [solver assumptions](cantilever.md#controlled-mujoco-experiment) and [physical calibration](../../docs/maintainers/cantilever-calibration.md).

## Reproduce

The [compressed evidence](nomadic-evidence.json.gz) includes every finding, revised A as a separate `selected` observation, local box fixtures, links, settings, control runs and trials. The 72 loaded trials and 36 controls reproduced the earlier study exactly. Replay the local experiments without the private MPDs from the repository root after setup:

```sh
bin/uv-tools/ldraw-mujoco/bin/python - <<'PY'
import gzip, json, math
from bench.nomadic_cantilever import measure
study = json.load(gzip.open('bench/design-lint/nomadic-evidence.json.gz'))
for edition in ('original', 'revision1', 'rev2a'):
    scene = study[edition]
    for e in scene['experiments']:
        bodies = {b['index']: b for b in scene['bodies'] if b['index'] in e['retained']}
        for case in e['cases']:
            run = measure(bodies, e['links'], e['target'], e['deck'], case['z'], case['fixed_deck'])
            for a, b in zip(run['trials'], case['trials'], strict=True):
                assert a['released_sites'] == b['released_sites']
                for key in ('max_displacement_mm', 'max_rotation_deg', 'max_separation_mm'):
                    assert math.isclose(a[key], b[key], rel_tol=1e-5, abs_tol=1e-7)
    print(edition, 'matches')
PY
```

To regenerate the **screen and cuts** as well, set `SHIP` to the archive directory listed above. The MPDs are not redistributed. With just the originally supplied pair, use their paths for `original.json` and `rev2a.json` and omit the optional `--revision1` argument.

```sh
out=$(mktemp -d)
./ldraw-agent lint "$SHIP/origin/ai-ss-nomadic.mpd" > "$out/original.json"
./ldraw-agent lint "$SHIP/rev1/ai-ss-nomadic.mpd" --cantilever-index 172 > "$out/revision1.json"
./ldraw-agent lint "$SHIP/rev2/models/A-original/ai-ss-nomadic-original.mpd" --cantilever-index 171 > "$out/rev2a.json"
bin/uv-tools/ldraw-mujoco/bin/python -m bench.nomadic_cantilever \
  "$out/original.json" "$out/rev2a.json" --revision1 "$out/revision1.json" > "$out/study.json"
```

[Benchmark code](../nomadic_cantilever.py). For the pictures run `bin/ldraw-xray render FILE --library data/ldraw --shadow data/offLibShadow --view home -o OUT` with `--steps 17`, `14` or `36` respectively. For assembled overlays use `--ghost --highlight line:14,244,406,408`, `line:14,181,198,208,369` or `line:15,165,203,227,237,419,433,435` instead. Use a fresh output directory per render.
