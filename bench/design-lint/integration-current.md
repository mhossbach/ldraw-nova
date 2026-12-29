# Integration check: optional design lint on upstream `10460923`

This branch starts at `anteloc/ldraw-nova` `10460923e881e8c3709911ae29a8a7d5fa63600b`. It ports the bounded replacement rules and plate observations from `mhossbach/ldraw-nova` `aecf5fdf54b0908885ace76e6601db348698f1f3`, not that branch's matcher or its mechanical experiments. The existing optimizer still runs by default. See the [usage and interpretation guide](../../docs/agent/reference/cli.md#optional-consolidation-rules) and the [regenerated catalogue review](catalogue-s4.md).

## Installation and regression environment

On Ubuntu 26.04 / WSL2 x86-64 we ran upstream `./setup.sh --yes` in a separate checkout with the preserved official 2026-11 geometry already extracted. All 37,815 files matched the P0 archive. The complete `data/offLibShadow` tree is still `631a12f0dac200e9b5edb0c4af567377e474cade`. CPython 3.13.9, pyldraw3 1.7.0, NumPy 2.5.2, pytest 9.1.1 and the six separate tool environments matched P0's package versions, including `ldraw-mujoco` 0.5.0 / MuJoCo 4.1.0. No setup, dependency, lock or tool changes. We also built the wheel (`bin/uv build --wheel`), installed it in a temporary target, and loaded all 1,489 lateral poses and 17 stack templates outside the checkout. The wheel check verifies packaging; use the source checkout and setup script for the full Nova toolchain.

## Test results

| Selection | Unmodified P0 | Integration | Comparison |
|---|---:|---:|---|
| Default | 370 passed, 57 failure reports, 1 skipped | 411 passed, 57 failure reports, 1 skipped | Same 39 failing test-function IDs, 18 failed subtest labels and optional sibling-checkout skip. All 41 new defaults passed. |
| `-m exhaustive` | 5 passed, 1 failed | 6 passed, 1 failed | Same `tests/test_technic.py::test_registry_matches_geometry`; full S4 catalogue regeneration passed byte-for-byte. |

Both full selections still exit 1. P0 already had failures in reviewed Technic definitions, named ports, dependent recipes and flex authoring, among others. This is not a fix for those failures, or evidence that other geometry releases will produce the same results. Reproduce in a matching setup with `.venv/bin/python -m pytest -q -ra --tb=short`, then repeat with `-m exhaustive`. For just the new controls: `.venv/bin/python -m pytest -q tests/test_{lint_catalogue,lint_expansion,cantilever,lint_options}.py` (Bash).

- **Roof slope recipe:** default build and `--no-lint` each produced the same 637-byte MPD as P0 (SHA-256 `37f6f741aae36deeaa3c029ac4f80bb218df2d7d35da42a906d4ff8f4c0ecf76`). Five occurrences, 16 contacts, three conditional proposals; selection `[1, 3]`, estimated saving two parts. Build and validation JSON matched after normalizing checkout/output paths. The separate S4 four-slope strip still gave six conditional proposals, none unassessed, and three parts saved.
- **Copper Bean:** default full lint JSON at `--max-candidates 100` was byte-identical to P0: 48 accepted, 36 conditional, 23 rejected, 846 unassessed. Forty selected edits saved an estimated 50 parts.
- **New controls:** stale source or target fingerprints, changed external sites, internal stack seats in repeated/rotated copies, reviewed-rule precedence, indexed/full reference parity, in-memory rebuild, STEP/ROTSTEP history, partial/disabled contacts, interior gaps and budget independence. `build --no-lint` bypasses all new options. Nothing in the port calls a simulator, rewrites input, changes buildability or gates delivery.

## Effect of the opt-ins

Copper Bean, one fresh process per mode, the same limit of 100 assessed proposals. Conditional savings are a **subset** of the total, not additional. Times on a shared host describe these runs only.

| Enabled rules beyond default | Discovered | Selected edits / parts saved | Conditional edits / parts saved | Seconds | Peak RSS (MiB) | Stdout (bytes) |
|---|---:|---:|---:|---:|---:|---:|
| None | 953 | 40 / 50 | 28 / 30 | 13.25 | 226 | 2,396,430 |
| Catalogue | 1,079 | 28 / 38 | 22 / 24 | 14.79 | 237 | 2,806,454 |
| Stacks | 981 | 40 / 50 | 28 / 30 | 14.72 | 227 | 2,423,595 |
| Plate screen | 953 | 40 / 50 | 28 / 30 | 12.18 | 230 | 2,744,562 |
| All three | 1,107 | 28 / 38 | 22 / 24 | 11.13 | 239 | 3,181,455 |

All modes hit the budget; adding a rule changes which proposals get assessed before the cutoff. The screen counted 124 projecting and 94 nonprojecting plates on Copper Bean; the roof had one nonprojecting plate. Removing the `cantilever` field from screen-only output recovered the default parsed report on both fixtures. A projection or a gap describes where matched seats lie, not whether the model will hold. Geometry sampling cannot establish solid equivalence, available colours, strength, or assembly intent. Review any proposed edit yourself and rebuild before delivery.
