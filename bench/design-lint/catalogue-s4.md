# S4 consolidation catalogue: regeneration review

The complete offline search found the **same 1,489 lateral poses and 17 stack templates** as the donor. The connector evidence changed: do not restore the old rows by replacing their hashes. Neither set of templates certifies an installed edit.

## Reproduction

Used the verified P0 extraction of the official 2026-11 ZIP (SHA-256 `5aa29ab0e89f8956922eb3ccee8bdc98b99c1b51f2766ca3419315b9ad210241`), CPython 3.13.9, pyldraw3 1.7.0 and NumPy 2.5.2 on Ubuntu 26.04/WSL2. In an isolated checkout of donor `aecf5fdf54b0908885ace76e6601db348698f1f3`, ran the same generator and geometry with one explicit shadow tree per process. Only scratch caches were writable; the P0 checkout was not used for output. To reproduce from the port with those inputs, run from a fresh checkout:

```sh
export LDRAW_DIR=/path/to/verified/ldraw LDRAW_SHADOW="$PWD/data/offLibShadow" OPENBLAS_NUM_THREADS=1
/usr/bin/time -v python -m scripts.lint_pairs /tmp/lint-pairs.s4.json
cmp /tmp/lint-pairs.s4.json ldraw_tools/data/lint-pairs.json
```

| Shadow Git tree | Output SHA-256 | Wall time | Peak RSS |
|---|---|---:|---:|
| S0 `a4a5fb7d0b517352a955279eb3d5e8f1503770a0` | `6d4124f690720581845e4a97402aa9ef3fc27b930c86de2f1167e27d0791bfc3` (byte-identical to donor) | 24.90 s | 627,388 KiB |
| S4 `631a12f0dac200e9b5edb0c4af567377e474cade` | `bd622dd660067e6f6c9b4bc1a2d95f42dc6b28f296e7d031458107969c008821` (434,951 bytes) | 33.80 s | 624,880 KiB |

Single runs, S4 first with a cold scratch index, not speed comparisons. Of 25,235 library entries, 1,300 were in scope, 1,164 rasterized (6 coloured/unavailable, 17 narrow/empty, 113 over size). Across 4,656 views there were 40,798 silhouette pairs, 3,096 depth survivors and 2,676 verified poses before deduplication.

## What changed

- Compared the full `(left, right, target)` triples including translation and yaw. All 1,489 keys were unique and in the same order: 364 part combinations, no additions, removals or changed poses. Seam witnesses, cut positions, contact sample counts, top/bottom/seam differences and the 99 half-turn targets were identical. All 17 stack records, including their periods and layouts, were identical.
- **9 of 206 fingerprints changed**, touching 46 lateral records. Compared expanded points directly for all nine: identical. On `1751`, `5842`, `6320`, `77842`, `77844`, `7825`, `7835`, `8165`, feature positions were unchanged but socket axes/profiles and provenance changed. On `7126`, coverage went from none to complete with one raw female pin hole. These are pre-adapter features, not counts of usable stud seats.
- Only 35 rows changed fields (`removed`: 35, `added`: 33, `layout`: 6). Matching/different/incomplete went from **215/1,260/14 to 220/1,261/8**. Five slope poses ending in `7825`/`7835` went from incomplete to matching. Two `7126` sources against `37352` went from incomplete to different (2 removed, 6 added); target `7134` still has no coverage and remains incomplete. For 24 poses ending in `6320`, raw mismatches changed but never vanished: e.g. `69729 + 10202` went from 48 removed / 78 added to 0 / 30. The remaining 11 touched rows retained their layout evidence despite changed input fingerprints.

## Controls

`tests/test_lint_catalogue.py` and `tests/test_lint_expansion.py` check reversed-input deterministic generation, the extra-hole negative (`3700 + 3700` is **not** `3701`), changed relief, yaw, stale source **and** target, reviewed-slope precedence and indexed/full installed trials. The `exhaustive` catalogue test repeats the full S4 generation against the shipped bytes.

On the target, `3 × 3004 → 22886` on a centred `3710` rail retains two **potential** external seats, not the donor's two lost sites. Move the rail 10 LDU and it gains a middle seat: rejected. Withhold one trial socket as a separate fault-injection control: one external site lost, four internal seats removed, rejected. Adjacent selected stacks in rotated copies retain their mutual joint. In a separate mixed two-copy plan (inverted `24201` pairs and three-plate `3023b` stacks on rails), full and indexed reports agreed; rebuilding the two recommendations **in memory** took 14 parts to 8, with four untouched rail poses and unchanged source bytes. Six sampled views and apparent support are not a solid-equivalence or physical-strength proof.
