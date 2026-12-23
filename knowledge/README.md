# Brick knowledge

Choose a starting point by task.

| Task | Reference |
|---|---|
| Find a technique by size, shape, orientation, motion or support | [Construction field guide](construction/README.md) |
| Investigate conflicting contacts, collisions or simulated behavior | [Validation field guide](validation/README.md) |
| Look up a trial, its parts, MPD and recorded results | [Shared ledger](evidence.csv) · [Field definitions and replay](validation/reproduction.md) |
| Find revisions and unanswered questions | [Changelog](CHANGELOG.md) |
| Locate the original galleries and full raw evidence | [Archive inventory](archives.md) |

**Use the closest tested control.** For instance, open [opposed feet](examples/s3/24-opposed.mpd) and [both feet forward](examples/s3/24-forward.mpd). Both passed material sampling. Only the opposed pose held. This supports a specific design choice in a simulated scene. Check new loads and orientations independently.

Read the construction confidence labels and the validation evidence status separately. A clear sampled pose, recognized attachment and simulated hold answer different questions. Negative cases deliberately contain collisions, disconnected pieces or questionable matches. The records use LDraw units (20 per stud, 8 per plate, 24 per brick) and negative Y is up.

Run `python3 knowledge/check.py` from the repository root to verify the included evidence and guide links with the Python standard library. No Nova installation or archived data is needed. For agent instructions see [AGENTS.md](../AGENTS.md).
