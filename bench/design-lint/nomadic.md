# SS Nomadic: does the screen catch the physical build problem?

**Both original tan plates warn. Neither warns in the actual Revision 1.** Revision 2, variant A (R2A), retains the added supports but flags both plates again for projecting attachments. Warning count alone would give the wrong verdict. No model, threshold, part list or support heuristic was changed for this comparison.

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

| Plate | File | # / line | Lower rows Z | Outside at placement | Max projection | Longest later press arm | Plate score at placement → peak review score |
|---|---|---|---|---:|---:|---:|---:|
| A, Z 210 | Original | 190 / 406 | 180 | 75% | 60 | 50 | 5.625 → 6.25 |
| A | R1 | 172 / 367 | 180, **240** | 0% | 0 | 0 | 0 → 0 |
| A | R2A | 171 / 417 | 180, **240** | 0% | 0 | 0 | 0 → 3.20 |
| B, Z 370 | Original | 191 / 408 | 380 | 75% | 40 | 30 | 3.75 → 3.75 |
| B | R1 | 173 / 369 | **340**, 380 | 25% | 20 | 10 | 0.625 → 1.25 |
| B | R2A | 172 / 419 | **340**, 380 | 25% | 20 | 10 | 0.625 → 2.50 |

- **Original:** MPD step 17 installs the stacks and plates together. Step 18 adds the transverse strip. Step 19 adds six off-hull seats per plate. The jumper `15573` at Z 240 is 20 mm beyond A's support hull; `3069b` at Z 340 is 12 mm beyond B's. Several tile contacts are potential. The completed contact hull alone scores zero because it includes the caps. That does not prove support.
- **R1:** step 14 installs the posts and plates together; steps 15 and 16 add the strip and upper details. Additional lower rows remove the long arms. B still has two seats 4 mm beyond the hull at Z 400. With no older direct mount the rule uses `contact_envelope_only`; it cannot identify the caps as dependent branches. A has no positive score, B is below the default 2. Neither was skipped for metadata.
- **R2A:** step 31 (page comment 32) installs the posts separately, before the plates at step 33 (page 34). The posts are now older direct mounts. A warns from step 34 because of the transverse fittings. B warns at step 36 (page 37) because of the projecting tiles. The actual pressure geometry did not revert. **Keep the added supports** and physically check the residual end and finger access. This is an assembly-order sensitivity of the heuristic, not a measured difference in strength.

## All other warnings

![Xray highlights of the six original, two R1 and eight R2A warnings](nomadic-findings.webp)

Xray/LeoCAD reported that bounds omit some embedded hull parts. Highlighting locates occurrences; Nova supplies the contact counts. Follow MPD order, not the non-monotonic R2A page comments. The following rows cover every remaining finding; numbers are **# / line / MPD step**.

| Original | R1 | R2A | Peak | Interpretation |
|---|---|---|---:|---|
| 112 / 244 / 11 | 82 / 181 / 8 | 79 / 203 / 18 | 5.59 | Aft `3020` at Z 470. Six lower seats; `87079` presses 10 LDU beyond the hull in steps 12 / 10 / 21. A seven-piece side group reaches 44.72 LDU out. **Plausible handling concern** near the reported stern difficulty, not proof of its cause. Support during installation. |
| 117 / 255 and 118 / 257 / 12 | — | — | 63.20 | Mirrored `3623` strips. The presumed fixed `60897` centre attachment is potential. The rule calls 208 pieces including the hull a dependent branch. **Likely inverted fixture**, not a 208-piece lever. R2A counterparts #89 and #94 have same-step fittings and peak at 1.67 in a score-zero diagnostic run. |
| 194 / 415 / 18 | 176 / 376 / 15 | 175 / 427 / 34 | 3.20 | Transverse `3710` at Z 180, two centre seats on A. `26047` fittings reach 25.61 LDU outside. **Likely intentional**; check one-sided handling. Not independent evidence that A's posts failed. |
| — | — | 15 / 45 and 18 / 51 / 3 | 2.50 | Hull crosspieces `3020` and `3710`. Same-step upper mates extend one pitch; the path changes in step 4 before the underside seats in step 5. **Likely temporary nuisance** if backed. Order within step 3 is unknown. |
| — | — | 170 / 413 / 32 | 2.50 | White `3020` at Z 290 supported at both ends. Lateral trim extends 20 LDU at step 34. **Likely intentional**; avoid lifting by the trim. |
| — | — | 174 / 423 / 33 | 2.50 | Both bottom seats of `3023b` at Z 320 occupied. The projecting strip at step 34 gains another route in step 35. **Transient and uncertain**: all four direct contacts are potential. |

All three passed baseline validation, not a strength test. The archived R1 build report separately records that whole-model interference stopped the final hold. Each file had five incomplete connector occurrences. For original / R1 / R2A respectively: **229 / 211 / 210** occurrences; **62 / 52 / 51** eligible plates; **24 / 22 / 21** withheld near incomplete metadata; **32 / 28 / 22** below threshold; **6 / 2 / 8** warnings. No warning was converted into a mechanical acceptance.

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

The [compressed evidence](nomadic-evidence.json.gz) includes all default warnings, local box fixtures, links, settings, control runs and trials. Replay the local experiments without the private MPDs from the repository root after setup:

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
./ldraw-agent lint "$SHIP/rev1/ai-ss-nomadic.mpd" > "$out/revision1.json"
./ldraw-agent lint "$SHIP/rev2/models/A-original/ai-ss-nomadic-original.mpd" > "$out/rev2a.json"
bin/uv-tools/ldraw-mujoco/bin/python -m bench.nomadic_cantilever \
  "$out/original.json" "$out/rev2a.json" --revision1 "$out/revision1.json" > "$out/study.json"
```

[Benchmark code](../nomadic_cantilever.py). For the pictures run `bin/ldraw-xray render FILE --shadow data/offLibShadow --view home -o OUT` with `--steps 17`, `14` or `36` respectively. For assembled overlays use `--ghost --highlight line:244,255,257,406,408,415`, `line:181,376` or `line:45,51,203,413,417,419,423,427` instead. Use a fresh output directory per render.
