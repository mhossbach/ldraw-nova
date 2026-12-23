# Reading and replaying the cases

[Validation index](README.md) · [Case ledger](../evidence.csv)

Both guides use one [ledger](../evidence.csv). The initial release preserves 67 Session 01, 129 Session 02 and 227 Session 03 trials. Each row includes a case ID such as `s3/24-opposed`, a description, the distinct part IDs and a SHA-256 digest. The `fixture` path is relative to `knowledge/`. Original MPDs are byte-for-byte copies including comments that mention the source journals. The ledger gives the outcomes without those journals. For full historical exports see [archive provenance](../archives.md).

## Interpret the fields

| Ledger columns | Meaning |
|---|---|
| `nova_pass`, `diagnostics` | Nova verdict and distinct severity/code pairs. Warning-only results can pass. |
| `confirmed`, `potential`, `confirmed_groups`, `optimistic_groups` | Nova contact records and component counts without and with potential connections. Counts are not unique joints. |
| `import_confirmed`, `unlinked`, `support` | Separate importer match count, zero-based unlinked occurrence IDs and counts of support cluster types. |
| `pairs`, `max_ldu`, `fine_pairs`, `fine_max_ldu` | Material pairs and maximum reported depths at thresholds 0.5 and 0.1 LDU. Blank pair count means no such run. Blank depth means none reported. |
| `held`, `held_s`, `check_pass` | Default hold, reported time and overall standalone verdict. The sessions used all stages even after a failure. |

For example, in `s1/12-flush` two axle records describe one rim and one axle. In `s2/10-upright` Nova counted 18 matches and the importer counted 26 for the same nine parts. Count distinct part pairs and inspect feature IDs when evaluating redundancy.

## Replay a saved placement

These commands are for a future agent with the same checkout tools and data. From the checkout root choose a linked fixture and write reports to a fresh directory. The collections were compiled from the original records.

```bash
model=knowledge/examples/s2/18-stem16.mpd
work=$(mktemp -d)
./ldraw-agent validate "$model" --geometry --detail full --report "$work/nova.json"
bin/ldraw-mujoco check "$model" --library data/ldraw --shadow data/offLibShadow --all --output-dir "$work/default"
```

For a recorded fine comparison, use the same checker command with `--tolerance 0.1` and a different output directory. Run the commands separately if a failed check stops your shell. Some fixtures intentionally return failure. Inspect the files even then. Check for changed part libraries or connector versions before diagnosing a difference.

## Independent evidence

- [Contact excerpts](records/contacts.json) include feature data, diagnostics, support counts and hold measurements from 15 early cases. [Session 03 excerpts](records/session03.json) include all new fixtures, plus the fine pairs where checked. A null fine result means no repeat. Checkout paths are relative to the repository root. [Section coordinates](records/sections.json) are XY segments at Z = 10.25. The session recursively transformed part faces of types 3 and 4, omitted lines and compared their intersections at X = 10.1. The section only establishes geometry at the sampled plane.
- [Pin sweep](records/pins.csv) uses zero-based pin position `i` and bank number `b`. At Z = −40 + 20i the stock pin was first turned −90° about Z, then 4.5° × (5b + i) about world Y. Blank depths mean no pair reported at 0.1 LDU.
- [Friction sweep](records/gravity.csv) used the three loaded bin scenes. For each row the session loaded a fresh generated `scene.xml`, selected the hinge containing `92926` in its name and set only its `dof_frictionloss`. It stepped from rest for one second at the scene timestep, recording that hinge’s peak absolute and final signed angle in degrees. This differs from the default whole-body displacement test.
