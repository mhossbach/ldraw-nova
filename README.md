# LDraw Nova · Build and play with bricks

This branch adds reusable construction and validation knowledge to the original Nova environment. The [guide index](knowledge/README.md) and small test assemblies work without the original research workspace.

## Get started

Install LeoCAD for rendering. Follow the [setup instructions](docs/setup.md) for macOS, Linux or Windows under WSL2. On a new machine run the following in a shell.

```sh
git clone --branch experiment/play-with-bricks-knowledge --single-branch --depth 1 https://github.com/mhossbach/ldraw-nova.git
cd ldraw-nova
./setup.sh
export LDRAW_DIR="$PWD/data/ldraw" LDRAWDIR="$PWD/data/ldraw"
export LDRAW_ANNOTATOR_DB="$PWD/data/ldraw-info.db" LDRAW_XRAY_CACHE="$PWD/.cache/ldraw-xray"
./ldraw-agent doctor
.venv/bin/python knowledge/check.py
```

Setup downloads the official parts library and local tools. Set the paths above in each new shell after changing to the checkout directory, especially if switching between clones. If the default cache is read-only, use `export XDG_CACHE_HOME="$PWD/.cache"` in this shell. LeoCAD needs a display. Reading the guides and checking their evidence only requires the checkout and Python 3.9 or later.

**Library compatibility.** Setup uses the latest official library. If a reviewed Technic or flex port is missing, check the [geometry revision guidance](knowledge/validation/recognition.md#missing-ports-after-a-library-update). A successful installation does not guarantee all named ports are accepted.

## Choose a mode

Start a fresh agent in the checkout and have it read [AGENTS.md](AGENTS.md). There is no mode flag to install.

| Goal | Example request | How the agent works |
|---|---|---|
| Build | “Build a freestanding sign with a narrow base.” | Use Nova and consult [construction techniques](knowledge/construction/README.md) and [validation checks](knowledge/validation/README.md) as needed. |
| Play by count | “Play with bricks for 10 experiments.” | Follow the [play workflow](docs/play-with-bricks/README.md) with at least one independent random start. |
| Play by time | “Play with bricks for approximately one hour.” | Track wall time and reserve time to consolidate the evidence. |
| Resume a question | “Continue exploring the opposed blade stand under different support conditions.” | Begin a new session using the [prior evidence](knowledge/evidence.csv) and [open questions](knowledge/CHANGELOG.md). |

Every play session preserves local records and updates both guides. The agent asks before committing. It never commits or pushes automatically. Original research exports are kept separately as described in the [archive inventory](knowledge/archives.md).

The unmodified research baseline is `experiment/play-with-bricks` at `25268252`. This branch can be cloned and used independently.

## Verification

For a quick check after setup, run `bin/ldraw-xray doctor` and inspect its library, error and render fields. Replay a previously recorded passing fixture into a new temporary directory.

```sh
work=$(mktemp -d)
./ldraw-agent review knowledge/examples/s3/24-opposed.mpd --mujoco --views home --outdir "$work/review"
```

The initial clean WSL2 installation passed validation, MuJoCo, LeoCAD rendering and parts-list comparison on this fixture. The guide check verified 423 MPDs. For a detailed comparison see the [test instructions](docs/setup.md#verify-changes-to-setup). The initial test run had 451 passes, 51 failures and one skip. After retrying with local cache and loopback access, 18 failures cleared. The remaining 33 also failed on the original baseline with the same library, including Technic and flex checks. Treat those interfaces as revision-sensitive.
