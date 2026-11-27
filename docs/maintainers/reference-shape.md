# Reference measurement internals

Keep shape analysis separate from build, validation and visual review. It observes the first opaque surface in a specified direction; it does not decide whether a model is buildable or faithful.

## Boundaries and invariants

- **Nova adapter:** use the normal parts cache and document-local overlays. Stop at physical occurrences; expand their type-1 children and type-3/4 faces into shared local meshes. Split quads on diagonal 0–2. TEXMAP contributes its primary geometry, not a second fallback surface. Lines, textures and conditional-line control points are not surfaces. Reject assembly faces without a physical owner. Bind `Identity.map` from the same plan build to those occurrences, not to deduplicated triangles.
- **Reference import:** combine the imported surfaces and apply the explicit registration to their vertices. Drop zero-area faces; an entirely empty/degenerate mesh is not a measurement. Rounding-scale departures from orthogonality are corrected by polar decomposition, preserving handedness. Do not fit the target transform to the assembly.
- **Sampling:** a sampler owns the origins, unit directions, layout and indexing. Orthographic presets derive the lateral grid from the *registered reference bounds*, not each model variant. Their near plane clears both projected bounds; shifting along the unit direction changes neither pixel correspondence nor signed depth differences. Keep registration and effective sensors in the manifest. A future cylindrical or free sampler may give every ray a different direction; a non-image sampler will need its own output layout.
- **Intersection:** `cast(Rays) -> Hits` is independent of projection and of Nova. Traverse the instance AABB hierarchy, transform candidate rays to the local part frame and query one Embree BVH per distinct mesh. Do not normalize the local direction: the parameter must still be world distance. Embree selects a facet in float32; refine its plane intersection in float64. Keep the closest two **different instances** per ray; two facets of the same part cannot create ambiguity. Never turn a tied hit into a missing depth.

The absolute tie band of 0.0001 LDU accounts for typical small discrepancies from rounded placement matrices. It is neither an error bound nor a design tolerance. Recomputing a plane distance cannot recover a facet missed at grazing incidence or an edge. Parts are opaque and double-sided. Triangulated approximations, subpixel features and geometry outside a sensor window limit interpretation. Framing warnings compare both AABBs to the forward half-space and finite image window. They are conservative, not point-in-solid or per-triangle visibility tests.

## Resource limits

The adapter admits up to 100,000 instances and four million cached facets (including subprimitives). Reference files are limited to 256 MiB and four million triangles. A spec may request up to 32 views of at most 4,194,304 samples each. Import, acceleration structures and one view's arrays must fit in memory. No GPU, persistent geometry cache or graphics renderer is required.

## Test both installation modes

After normal setup, run these as separate jobs on a platform with Embree wheels. Exact sync without `--extra shape` removes optional measurement packages.

```sh
bin/uv sync --locked --extra test
.venv/bin/python -m pytest -q tests/test_shape*.py tests/test_cli_reference.py
bin/uv sync --locked --extra test --extra shape
.venv/bin/python -m pytest -q tests/test_shape*.py tests/test_cli_reference.py
```

The synthetic prism has independent expected distances and placement paths. A seeded, test-only world-space triangle solve checks ordinary oblique rays; analytical cases cover grazing incidence, shared edges and ties separately. No reference backend ships with the CLI. See the [agent guide](../agent/guides/reference-shape.md) for a smoke test and the [CLI contract](../agent/reference/cli.md#measure-a-registered-surface) for output semantics.
