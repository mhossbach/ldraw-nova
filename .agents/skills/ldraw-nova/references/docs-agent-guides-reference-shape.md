# Measure a model against an external surface

Use `shape measure` when a brief supplies an OBJ, STL or PLY surface. It measures the first visible surface along each ray and traces model hits to placements. It does not select parts, register the reference for you, or replace build and visual review.

## Set up and try a known answer

After setup, run `bin/uv sync --locked --extra test --extra shape`. The extra uses CPU Embree; the pinned release has no Linux aarch64 or Windows ARM64 wheel. A later exact sync or setup without `--extra shape` removes it. Normal builds need no shape extra. `doctor.shape_packages_present` reports module presence, not a native engine smoke test.

From the repository root (synthetic parts library for this example only):

```sh
./ldraw-agent --library tests/fixtures/shape/library --no-shadow shape measure tests/fixtures/shape/example.plan.json --reference tests/fixtures/shape/reference.json --outdir output/shape-test
./ldraw-agent shape probe output/shape-test --view top --row 4 --col 15
```

Expect reference 13.75, actual 15.25 and delta **+1.5 LDU**, at `shifted/skin`. A positive delta means farther from the sensor. It does not always mean “too far inside”.

## Fix the registration, then the views

Identify the mesh's up axis, the endpoints of the dimension in the brief, and a datum shared with the model, such as the centre of the base at Y=0. For a known length use `scale = target_mm / (0.4 * source_span)` LDU per source unit; `source_span` is the span of the vertices along the length axis. Do not assume OBJ coordinates are millimetres. Scale the reference, never the bricks.

Save a JSON spec beside the mesh. For example, **if** source axes and datum already match Nova (−Y up) and each source unit should measure 25 LDU:

```json
{
  "version": 1,
  "mesh": "body.stl",
  "source_to_ldu": [[25,0,0,0],[0,25,0,0],[0,0,25,0],[0,0,0,1]]
}
```

The transform multiplies a homogeneous column vector. Use a uniform scale, axis conversion (either handedness) and translation in LDU. Open surfaces and multiple bodies/materials are allowed. Materials do not affect measurement. Relative mesh paths resolve beside the spec.

Omit `views` for top, front (from −Z), right (from +X) and iso (front/right/above). `side` is an alias for right. Image rows point down, as in Nova's review cameras. The **registered reference alone** sets the lateral grid: 256 pixels across its longest projected box dimension plus margin. Use a finer manual pitch for small details on a large target (e.g. 2,000 LDU spans about 7.8 LDU/pixel).

Only the start plane along the viewing direction adapts to the nearer of the reference and model bounds. Across revisions compare the same pixels' deltas, masks and world points, not raw distances from different start planes. To compare absolute depths on a common datum, add `dot(corner, direction)` to each depth. To freeze the whole sensor, copy its manifest `sensor` as a manual view and check the framing warnings on **each** revision. Preset names and manual views may be mixed. A manual view object is:

```json
{"name":"quarter", "kind":"orthographic", "corner":[-200,-120,-80],
 "u":[1,0,0], "v":[0,-0.6,0.8], "direction":[0,0.8,0.6],
 "pitch":1, "width":400, "height":200}
```

Pixel `(row, col)` starts at `corner + pitch*((col+0.5)*u + (row+0.5)*v)` in the model frame. `corner` is the sensor's outer corner; the axes are mutually orthogonal unit vectors. Rays extend forward without a far clip. Give manual views margin and place them outside both surfaces. The manifest stores each effective `sensor` as a reusable manual view object.

## Make and check one revision

1. Measure the first connected draft. Compare `reference_bounds` and `model.bounds` (min, max and size in X,Y,Z LDU) to the brief and intended datum. Fix registration errors before editing placements. Check per-view `warnings`: a box behind/crossing the plane or outside the row/column range means full coverage is not assured. These tests use conservative bounds, not just hits at border pixels. For full comparisons enlarge the manual window or move its plane and remeasure both variants; do not interpret a clipped region as agreement.
2. Open the labelled PNG. Compare depth on the shared scale and look separately at regions with only a reference hit (missing coverage) or only a model hit (extra coverage or incomplete reference). A ray through a gap may see an internal part. Top views include studs, typically 4 LDU proud of the body.
3. Probe a sample, using zero-based array coordinates, not PNG screen coordinates. Extrema are examples, not scores. On a shared hit, inspect the signed distance, both world points, and `placement.plan_path` if the source is a plan. A miss has no responsible actual placement. On an ambiguous hit inspect the two candidate placements: depth is valid, attribution is not unique.
4. Remeasure after a targeted change using the **same** reference and sensors. Use separate output directories to keep both snapshots. If either visible outline meets the frame edge, enlarge the view and remeasure both drafts. Compare neighbouring pixels and another view rather than optimizing a single extremum. Use build and visual review to check the construction itself.

See the [CLI and array contract](../reference/cli.md#measure-a-registered-surface) and [input schema](../../../ldraw_tools/data/shape.schema.json).
