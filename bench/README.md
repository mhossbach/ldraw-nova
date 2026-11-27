# Benchmark

Toolkit changes are accepted or reverted on these numbers. Earlier attempts measured the tooling (test counts, byte equality, word counts) and never the models agents produced, so they could not tell whether a change helped.

## What a run is

One fresh headless agent, one frozen brief from [briefs.json](briefs.json), one model tier, a time and cost budget, and an isolated workspace: a git worktree of the toolkit revision under test, so earlier models in `output/` are invisible. The agent receives the harness prompt plus the brief and follows the [model delivery requirements](../docs/agent/cards/review.md#deliver): timing metrics, visual evidence and `ai-NAME.mpd` (named after the model) with the required metadata. Plans/generators and review bundles remain internal benchmark inputs for scoring, not extra user deliverables.

## Protocol

1. **Baseline first.** Run round 1 (four briefs) with two tiers and two repeats on the current revision before changing anything:

   ```sh
   .venv/bin/python bench/run.py --suite baseline --ref HEAD --model haiku --model opus --repeats 2
   ```

   Run it from a terminal. A session inside Claude Code cannot launch headless workers. Use `--jobs 1`: parallel heavy runs exhausted the usage quota in earlier experiments.
2. **Change, then rerun the same suite** with a new `--suite` name. Without `--ref`, the workspace is HEAD plus the uncommitted working tree.
3. **Score the visuals blind** with [RUBRIC.md](RUBRIC.md).
4. **Compare**:

   ```sh
   .venv/bin/python bench/score.py table output/bench/baseline output/bench/candidate
   ```

Each suite's workspace is a git worktree in the system temp directory with links to `.venv`, `bin/`, the parts library and `.cache`. Remove it with `.venv/bin/python bench/run.py --suite NAME --clean`, which unlinks the shared resources before removing the worktree; results under `output/bench/` stay.

### Technic round

Round 3 holds the Technic suite: the steering chassis and pneumatic lift from round 2, a worm-driven winch crane, a two-cylinder engine, a differential axle and two 15-minute micro briefs (a reduction gearbox and a sprung swing arm). Select it by family; the baseline is the revision before the Technic overhaul:

```sh
.venv/bin/python bench/run.py --suite technic-baseline --ref d1e93d73 --round 3 --family technic --model haiku --model opus --repeats 2 --jobs 1
.venv/bin/python bench/run.py --suite technic-candidate --round 3 --family technic --model haiku --model opus --repeats 2 --jobs 1
.venv/bin/python bench/score.py table output/bench/technic-baseline output/bench/technic-candidate
```

Technic briefs add two check types: `technic` (a count from the build's Technic summary, such as `meshes`) and `no_codes` (diagnostic codes that must not appear, such as `technic.through_solid`). The table adds `ports` (share of placements made with Technic seats or `join`), `meshes`, `seated` (share of pins and axles seated) and `technic_errors`. The baseline revision predates the Technic checks; it is scored by the current toolkit, like every arm.

The two repeats of a brief define its noise band. A change that does not move its target metric beyond that band is reverted, even if every test passes. Round 2 (`--round 2`) adds the Technic steering and pneumatic briefs.

### External reference round

**Next experiment: [isolated eight-run Opus pilot](reference-pilot.md).** It supersedes the larger proposal below for the pilot: two repetitions per arm and case, per-view IoU and shared-hit mean absolute depth error, no aggregate score. Use `python bench/reference_pilot.py --dry-run`; **do not** launch reference workers with the general worktree runner (it exposes the evaluator and shared state).

**Historical larger-round proposal; not authorized for execution.** Use `--round 4 --family reference-mesh --dry-run` to inspect the prompts without starting workers. The runner stages only `target.obj` in each task directory, from the same benchmark checkout for both arms. Reference identity and the required world datum are independent of agent output.

| Brief | What it distinguishes |
|---|---|
| `reference-ramp` | Analytic calibration: a box can have exactly the right AABB yet miss the incline. Use for a free scorer check; not the primary quality experiment. |
| `reference-palm-rest` | A tapered footprint and an asymmetric convex crown. |
| `reference-cable-cradle` | Two changing shoulders with a longitudinal recess. An accurate outline need not imply an accurate channel depth. |

The two primary OBJs have over 800 triangles each, Z up and arbitrary source units. Only the required physical length (128 mm), axes and datum are given, not the slope or cross sections. They are deterministic synthetic surfaces, not private examples. Both arms receive identical bytes. A fixture test checks their bounds, sampling windows and station hits.

**Independent evaluation.** From a frozen scorer checkout (`--extra test --extra shape`), `score.py` measures the single final `ai-*.mpd` at the task root, not an agent-selected bundle, view, spec or plan. `bench/shape_score.py` fixes the registration, manual sensors (including elevation and quarter, 256×224, 2 LDU/pixel) and the station coordinates *before* either arm. No alignment search, per-model framing or use of presets. Do not supply evaluation coordinates to the agents or let them consult benchmark code, earlier transcripts or scores. This is a workflow hold-out, not a secret in the public repository. Pin toolkit/scorer, library, extras and tier versions; retain the model, OBJ and spec hashes in `score.json:shape`.

- For each view separately record **silhouette IoU** = shared hits / union of hits (higher is better). On shared hits only, record median and linear-interpolated 90th percentile of `abs(actual − reference)` in LDU (lower is better). Tied ownership does not invalidate depth. No shared hits → undefined depth statistics, not zero error. IoU and depth must be read together.
- Three fixed 3×3 vertical-ray patches measure median top height above the base, including studs. For the ramp they sample X=20/100/170 LDU at Z=0; the curved cases test the crown or channel and a shoulder. A station passes if every ray hits and the median height differs by at most one plate (8 LDU). Report each target/observed pair, not just a pass count.
- Record missing/invalid delivery, incomplete run, no overlap or model outside the evaluation window explicitly. Do not refit, impute a good depth score or discard these attempts when reporting completion and failure rates. A scorer/environment error requires repair and rescoring *both* arms with the same version. The regular connectivity, build, blind rubric, cost and timing metrics still apply.

**Proposed experiment.** Freeze the baseline (`4070dfea`) and candidate SHAs. For each of the two primary briefs run **5 fresh repetitions per tier** (Haiku, Opus) per arm: 40 paid runs total, at most $240 at the stated caps. The calibration is not a third primary endpoint. Keep the ordinary round-1 control (four non-mesh briefs, two tiers, two repeats per arm) and budget it separately. Keep model/effort, resources and caps matched; alternate frozen arms within each brief/tier block, baseline first, one job at a time. Use a fresh suite/workspace per repetition so prior outputs are not visible. Score visuals blind before opening the key.

The unit of analysis is a delivered model, **not** a pixel or ray. For each run take the equal-view mean IoU and equal-view mean p90; report individual view/station results, every repeat, median and range within each brief/tier. Compare matched brief/tier strata rather than pooling tiers. Proposed decision for discussion: require an improvement beyond the within-arm repeat spread (larger arm IQR) in at least one primary endpoint with no worsening beyond that spread in the other, on both hard briefs; report inconsistent tier effects as inconclusive. Reject a gain bought by more incomplete/invalid models or regressions on the blind/control criteria. Five repeats characterize noise, not a general proof of significance. Freeze the decision rule before spending; neither invocation count nor AABB agreement is evidence of better shape.

## What is measured

| Group | Metrics | Source |
|---|---|---|
| Model | build passes, placements, distinct parts, main connected group share, deep overlaps, bare sideways studs, obstructed glass | delivered MPD, scored with the current toolkit |
| Brief | size, connectivity, required parts, extents, proportions, wheels on one ground plane | `checks` in briefs.json |
| Authoring | share of absolute `at` placements, hand-written matrices, connector placements | delivered plans |
| Cost | turns, prompt tokens, largest context, images opened, tool calls, USD, minutes | stream-json transcript |
| Tools | commands, tool seconds, stdout bytes, failures | `LDRAW_AGENT_TRACE`; revisions before 2026-11-15 (including the `c2068cf2` baseline) do not write it |
| Visual | five rubric dimensions | human, blind |

`bench/reading_cost.py` measures the entry document and the reading it requires before the first part.
