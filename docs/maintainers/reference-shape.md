# Reference measurement internals (v1)

For installation, a runnable fixture, spec and artifact semantics see the [agent guide](../agent/guides/reference-shape.md). The feature is opt-in; keep it out of `build_checked`, `review` and their pass/fail contracts. A tolerance on numerical ties is not a design tolerance on model fidelity.

## Boundaries

1. `shape/adapter.py` uses the existing plan builder and `Identity.map` **from the same build**, `document.physical_context`, document-local embedded-part lookup, composed `iter_occurrences` transforms and `placement_path`. Expand typed `Part.objects` recursively *inside* each physical leaf: type 3 triangles, type 4 quads split on diagonal 0–2, type 1 subreferences transformed into local coordinates. Type 2/5 lines/control points are not faces. Repeated instances share one local mesh. Never share a part cache keyed only by filename across document overlays. Assembly-level faces without a physical owner and supported detectors of conditional/texture data cause an error, not a false empty region. This is not a general LDraw renderer.
2. `shape/reference.py` imports a local surface with `trimesh` (unprocessed mesh), applies explicit similarity registration and constructs the requested samplers. `shape/core.py` defines neutral meshes, instances, `Rays(N×3 origins, N×3 unit directions)` and `Hits`. No LDraw types enter the intersection engine.
3. `shape/sampling.py` alone generates orthographic rays in **arbitrary orientation**. `shape/backends.py` implements `cast(rays) -> Hits` in sample order. `shape/core.compare` operates sample-wise on paired results; it knows neither rows nor columns. Only collection, display and probe coordinate lookup need the sampler's topology. Add other samplers by defining their origins, unit directions, layout and indexing, **not by adding camera cases in the intersection code**. A cylindrical sampler could emit inward rays with different directions in a batch. A free bundle need not have an image layout; give it a suitable artifact/visualization contract rather than fabricating pixels. No cylindrical, spherical or free-bundle CLI in v1.
4. `shape/workflow.py` prepares both backends once per run, casts identical batches against both, and publishes a complete bundle via a sibling staging directory. No writes to the supplied model, reference, or a pre-existing bundle. Nova may use its normal library/embedded/build caches. `shape probe` reads saved data, verifies array and instance-table hashes and reconstructs hit coordinates; it needs no reference mesh, parts library or intersection backend. Timings live in the CLI summary, not the manifest.

A non-image kernel call (also covered by `test_shape_kernel.py`):

```python
rays = Rays([[0, -4, 0], [0, 8, 0], [3, -2, 0]],
            [[0, 1, 0], [0, -1, 0], [-0.6, 0.8, 0]])
hits = prepared.cast(rays)  # one distance and one owner per input, no camera
```

## Intersection engines and numerical limits

- Default: `embreex.EmbreeScene(robust=True)` and `TriangleMesh`, one committed native BVH per local mesh. Unlike the feasibility lab's projected box rectangles, a median-split hierarchy of **world-space instance AABBs** filters arbitrary ray packets (parallel slab axes handled explicitly). Transform candidate rays into each instance's local frame without renormalizing the transformed direction, so the hit parameter remains a distance in the world frame. Embree picks one facet per owner in float32. Recompute that facet's plane distance in float64. Keep the nearest and second nearest **different** owners, not the two nearest triangles. Ties retain their finite first depth; ID is `-2`. This is not native Embree multilevel instancing, and uses no GPU.
- Optional oracle: `trimesh.ray.ray_triangle.ray_triangle_id` with an R-tree over flat world triangles, all hits including coincident faces, float64 reduction. No spatial deduplication before owner resolution. It is an independent differential check, not a high-throughput backend for dense oblique scenes. Neither engine is exact arithmetic. Do not silently switch algorithms on installation or geometry errors.
- In the lab comparison, single-pass graphics rasterization returned a single winner on coincident faces. Even a two-pass rasterizer with plane-refined depth missed front coverage at four pixels of the real model (4 LDU error, despite the same part ID). That is why this version does not make a Z-buffer the measurement contract or add a graphics dependency.
- Degenerate/unresolved geometry, over-budget expansion and singular or ill-conditioned transforms fail rather than becoming background. Bounds-only fallback would invalidate the measurement. Limits: 100,000 physical instances, four million cached LDraw facets including recursively expanded primitives, four million external faces / 256 MiB reference file, two million *placed* faces for the flat oracle, 32 views, 4,194,304 pixels per view. These are guards, not guarantees on peak RAM; one view's output arrays and external imported mesh must fit in memory. The CLI is for local, trusted model data. Conditional LDraw extensions, non-convex/non-planar quads, material visibility, out-of-frame and subpixel features are not fully modelled. Avoid large origins and grazing rays when decisions depend on sub-LDU differences; float64 refinement cannot restore a facet Embree did not hit.
- Reproducibility: exact model/spec bytes, mesh bytes, derived local triangle hashes, instance transforms, implementation hashes, backend versions and view definitions are recorded. Repeated runs in one environment should reproduce arrays. Absolute provenance paths, line endings, platforms, library versions and floating-point implementations need not produce byte-identical manifests across checkouts. Bundles are not signed or intended as untrusted interchange.

## Regression tests and integration measurements

```sh
uv sync --extra test --extra shape --extra shape-oracle
uv run --no-sync python -m pytest -q tests/test_shape_kernel.py tests/test_shape_inputs.py tests/test_shape_workflow.py
```

With extras absent, core/sampler, input validation, source-map and normal CLI tests still run; optional backend tests skip. Run the suite both with and without extras. Tests include a rotated mathematical prism vs a separately specified open OBJ; overlays, occlusion, repeated modules, STL and PLY registration; non-parallel ray bundles; a shared boundary, coincident/near owners and same-owner diagonal facets; binary arrays, masks, extrema, PNG, immutable output and tamper detection. Include the command-reference test after changing CLI arguments.

Integration run: Windows 11 x86-64 / CPython 3.13.18 and Ubuntu 26.04 **under WSL2** / CPython 3.14.4. With both extras the three shape modules plus CLI-reference, placement, workflow, validation and authoring tests gave **75 passed, 32 skipped** on each OS (the skips are optional integration fixtures). With no extras the three shape modules plus CLI-reference and placement gave **12 passed, 30 skipped** on each. Windows test runs used `PYTHONUTF8=1` for existing documentation generators. The repository's pinned uv 0.9.3 also installed the locked shape + oracle extras on CPython 3.12.12 (Linux); all 25 shape tests passed there. In wider runs, a Windows knowledge-guide test expected forward slashes, and three Linux placement tests with the official library did not resolve Technic ports for pins/axles. The same failures reproduced on the unchanged `4070dfea` sources. The existing CLI colours test also requires a configured parts library. These are not shape test failures. No full-suite or generative-agent quality benchmark is implied.

The real test used the current SS Nomadic **bow/deck-edge prototype**, not a completed ship: `Wangenbug-Deckrand-kurz.ldr`, SHA-256 `16d44d7dbd33533185f1417a27c5507c093bf5e924441f421fed5e77430686db`; official library archive `023083918da2d3697c794fb4267975509584f3611b993095874206a803fa610f`. No third-party model or derived mesh included in this project. 193 physical instances, 49 local meshes, 27,049 local / 75,694 placed triangles. External binary STL from the preceding experiment's frozen nominal geometry, registered with **−2 LDU in Y**. This is a known-offset **instrument test**, not evidence that the ship matches historical plans. The analytic fixture supplies the independent shape oracle.

At 256×128 the top (+Y) view had 7,964 shared hits, zero one-sided hits, 98 ambiguous actual owners. Median delta **+2 LDU**, max departure from +2 **0.000021 LDU** (STL is float32). At `(row 57, col 122)`: reference 12, actual 14, delta +2, physical instance 36, `3035.dat`, source line 95. An oblique view gave 7,521 shared, 190 reference-only, 198 actual-only and 26 ambiguous hits. All nine numeric/mask/ID arrays in both views compared equal across the two test environments, including NaN positions.

| Stage, representative single run, ms | Windows | Linux/WSL2 |
|---|---:|---:|
| Extract actual model (library already open) | 98.6 | 132.1 |
| Prepare reference + actual acceleration structures | 101.8 | 111.9 |
| Cast both surfaces and collect top view | 79.7 | 79.8 |
| Same structures, oblique view | 89.8 | 90.3 |

Times exclude reference file import, process startup, visualization and disk output. Not a scaling guarantee or an OS performance comparison. Future work: additional samplers/coordinate layouts, larger instance counts and memory profiling, possible native instance traversal, persistent content-addressed caches, diagnostics near silhouettes. No automatic part selection, optimization, physical validation or universal fidelity metric.
