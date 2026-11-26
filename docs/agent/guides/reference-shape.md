# Measure a model against an external surface

Use `shape measure` when you have a reference mesh **and know its units, scale and datum**. It measures the first surface along each specified ray, not brick connectivity or strength. Run `build`/`review` separately. `shape` never fits the reference to the current model, changes placements, or assigns a fidelity score.

## Install and try a known answer

After local setup, `uv sync --extra shape` installs the CPU measurement extra (add `--extra test` to keep test tools). For the slower independent checker add `--extra shape-oracle` and pass `--backend rtree`. Use `bin/uv` in place of `uv` if using the project-local tool installed by `setup.sh`. Neither extra is needed to build models. No GPU, viewer, network service or API key is used at measurement time.

From the repository root, this small test needs no official parts library:

```sh
./ldraw-agent --library tests/fixtures/shape/library --no-shadow shape measure tests/fixtures/shape/example.plan.json --reference tests/fixtures/shape/reference.json --outdir output/shape-test-01
./ldraw-agent shape probe output/shape-test-01 --view top --row 4 --col 15
```

On Windows use `.\.venv\Scripts\python -m ldraw_tools.cli` instead of `./ldraw-agent`. Use `--library` **before** `shape`, or set `LDRAW_DIR` for real models. With an existing `parts.lst` next to `parts/`, `p/` and `LDConfig.ldr`, `shape measure` reads that library directly. Otherwise it uses Nova's usual library cache; on Windows this requires permission to create symlinks. Do not use the synthetic fixture library for real models.

Expected probe: reference **13.75**, actual **15.25**, delta **+1.5 LDU**; physical instance `2`, plan path `shifted/skin`. Positive means the first actual surface lies farther from this ray's origin. It does **not** universally mean “too far inside”.

## When the brief gives only a mesh and a finished dimension

You do not need a pre-written spec. Identify the up axis and the endpoints the dimension refers to (e.g. overall length including projections, not body diameter). Inspect **the supplied mesh**, not LDraw library `.dat` files. For arbitrary source units and a known target length, use one uniform scale: `scale = target_mm / (0.4 * source_span)` in LDU per source unit. `source_span` is the difference of the extreme vertex projections along the chosen length axis. If either endpoint or the up direction is unclear, resolve it before measuring. Do not assume every OBJ is expressed in mm.

Orient the reference with up along −Y. Choose and record a datum, e.g. the base at `Y=0` and the centre of the overall footprint at `X=Z=0`. Check the transformed extents numerically before building; scale the reference, **never the bricks**. Put the spec in the task workspace. Start with side and top views and an oblique view that separates overhangs or openings. Place their planes outside the whole target with margin. Freeze the spec across iterations. If the silhouette already lies on the image border, enlarge the window and remeasure **both** variants.

On an early draft, probe a shared-hit region and inspect one-sided regions separately. Change an identified placement or explain why the discretization is preferable. Compare the same region and its neighbours after rebuilding; a smaller extremum alone need not mean a better shape. Carry one concrete before/after observation into the normal review. Confirm finished dimensions and the resolved parts palette separately: shape is colour-blind and does not certify either a nominal size or buildability.

## Specify the common frame and views

Pass one local OBJ, STL or PLY mesh through a JSON reference specification. Relative mesh paths resolve beside the spec, not beside the model. Open surfaces are fine. No normals, materials, or watertight solid required. Supply triangulated surfaces; not scenes needing a node transform hierarchy. Example:

```json
{
  "version": 1,
  "mesh": "body.stl",
  "source_to_ldu": [[25,0,0,0],[0,25,0,0],[0,0,25,0],[0,0,0,1]],
  "views": [{
    "name": "quarter", "kind": "orthographic",
    "corner": [-200,-120,-80], "u": [1,0,0], "v": [0,-0.6,0.8],
    "direction": [0,0.8,0.6], "pitch": 1.0, "width": 400, "height": 200
  }]
}
```

`source_to_ldu` multiplies a homogeneous **column vector**: `world = linear @ source + translation`. Use axis conversion, one uniform scale (including unit conversion), and translation in LDU. Axis handedness changes are allowed. The example scale is appropriate for metres at 1:100 **only if** the axes and origin already match. For identity registration use a 4×4 identity, not an omitted transform. Nova uses negative Y up. Check known distances and landmarks; there is no per-view centering or per-variant refit.

For zero-based row `r`, column `c`, origin is `corner + pitch * ((c+0.5)*u + (r+0.5)*v)`. `corner` is the outer corner of the sensor plane, not a look-at target. `u`, `v`, `direction` are mutually orthogonal unit vectors in the **model** frame; they need not coincide with any world axis. Distances are nonnegative LDU from the plane along `direction`, with no far clip. Choose a plane outside the model and include the region of interest in the field of view. Unseen and out-of-frame surfaces have not been assessed. Multiple named views share one registration and prepared scene.

## Read the bundle before changing the plan

1. Use a **new** `--outdir` for each variant. On success stdout identifies `manifest.json`, counts, minimum/maximum signed differences and example pixels (first in row-major order for equal extrema). Extrema only exist for shared hits and are **locations to inspect**, not scores. Exit 0 means measurement completed, even for poor agreement; input/backend errors use the normal CLI error path. No automatic backend fallback.
2. Open the view's PNG: reference/actual depth on a shared scale, signed difference, support masks and coloured instance IDs. Quicklooks are resized; never read numeric depth or exact IDs from colours. Use the original array coordinates with `shape probe`.
3. Probe a pixel from the summary. It gives distances, corresponding world points, owner status and a physical path (`placement_path`, zero-based type-1 ordinals). For an authored plan, also consult `plan_path`, `authored`, `sources` and their JSON pointers. Bare MPDs need not have plan IDs. Numeric IDs are local to this measured snapshot; never join variants by integer alone.
4. Interpret coverage and ownership independently:

   | Sample | Safe interpretation |
   |---|---|
   | Both hit | `delta = actual - reference` along this ray. Inspect neighbouring samples/views before acting. |
   | Only reference hit | No observed actual surface; **no** responsible actual ID. Check construction stage and sensor framing. |
   | Only actual hit | Visible actual geometry outside the sampled reference silhouette, or an incomplete reference. Delta undefined. |
   | Neither | No comparison. |
   | Actual hit, owner `-2` | Actual depth is valid but distinct instances tie within `1e-8 LDU`. Delta is valid if the reference also hit. Do not pick either placement. |

5. A ray through a gap may hit an internal part. This is a depth observation, not proof of a hole. A checked owner (`>=0`) is unique among the hits resolved by this backend and tolerance, **not** a proof against numerical error. All parts are opaque and measured double-sided, including studs, hidden structure that becomes visible, and tessellated details.

## Machine-readable contract (v1)

- `manifest.json`: backend/versions, tie policy, frozen source/model and reference hashes, exact spec including registration/sensors, view names, dimensions, counts, extrema, artifact hashes. `instances.json` binds image IDs to local facet hashes, part codes, world transforms and provenance. Artifacts have ordinal names independent of user-supplied view names.
- `view-NNN.npz`: load with `numpy.load(path, allow_pickle=False)`. All arrays have shape `(height, width)`. `reference`, `actual`, `delta` are float64 LDU (`NaN` = undefined); `instance` is int32 (`-1` = miss, `-2` = ambiguous); `valid_reference`, `valid_actual`, `both`, `reference_only`, `actual_only` are boolean masks. Only compare the two depths on `both`. In probe JSON an undefined depth or point is `null`.
- `view-NNN.png` is for inspection only. Reports are internal analysis artifacts, not default deliverables of a regular Nova model build.

See the [input schema](../../../ldraw_tools/data/shape.schema.json), [analytic fixture](../../../tests/fixtures/shape/reference.json) and [implementation notes](../../maintainers/reference-shape.md).
