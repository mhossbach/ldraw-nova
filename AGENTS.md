# LDraw Nova with brick knowledge

Choose the mode from the user's goal. Run commands from the repository root. Uppercase arguments stand for your inputs. Use English for project records. Preserve evidence and treat the supplied parts database and connector library as read-only.

## BUILD MODE

For a construction task, build the requested model with Nova. Use the [construction index](knowledge/construction/README.md) when a relevant geometry or connection problem arises. Use the [validation index](knowledge/validation/README.md) to interpret warnings, conflicting checks or uncertain support. The [examples and results](knowledge/evidence.csv) are evidence and guidance. They impose no mandatory design, part choice or experimental quota. Some examples intentionally fail.

Inspect the actual parts, validate the new assembly and render as appropriate. Distinguish geometric fit, connector recognition and simulated stability. Report important uncertainties. A request to improve or debug a specific model stays in Build mode unless the user asks for exploration.

## PLAY MODE

For “play with bricks”, a timed or counted research request, or an invitation to continue investigating a construction problem, follow the [play workflow](docs/play-with-bricks/README.md). Start a new session without overwriting earlier ones. Reuse and challenge prior findings. Preserve successes, failures and inconclusive results. Ignore color and commercial availability unless requested.

Start at least 5% of experiments, rounded up, with independent reproducible random assortments of 3–8 parts. Log seeds, selection and auxiliary parts. In timed sessions monitor elapsed wall-clock time and reserve time for review and reporting.

After every play session, review and update both guides and indices and the [changelog](knowledge/CHANGELOG.md). Consolidate related findings and qualify earlier claims. Report the findings and knowledge changes. Ask the user whether to commit. **Never commit or push automatically after play.** Commit only with explicit follow-up approval and push only when separately authorized.

## Installation and data

Clone the operational branch with the field guides and small example models.

```sh
git clone --branch experiment/play-with-bricks-knowledge --single-branch --depth 1 https://github.com/mhossbach/ldraw-nova.git
```

Install LeoCAD separately for rendering. On macOS, Linux or Windows under WSL2, `./setup.sh --check` checks prerequisites; `./setup.sh` installs the local tools and dependencies. `./ldraw-agent doctor` reports the resolved paths and tool versions. See [local setup](docs/setup.md) for display requirements and the [quick start](README.md#get-started) for checkout-local paths. Check that doctor resolves this checkout's library, database, shadows and tools. Use a writable cache for MuJoCo.

Open the linked Markdown guides directly. Use the case key or a part number to search the shared CSV. Run `.venv/bin/python knowledge/check.py` after editing the knowledge collections. The [archive inventory](knowledge/archives.md) explains what stays outside Git.

| Resource | Contents |
| --- | --- |
| `data/ldraw/` | Official library installed by setup: `parts/` contains part geometry, `p/` primitives, and `LDConfig.ldr` the colour definitions. `--library`, `LDRAW_DIR` and `LDRAWDIR` override the checkout default, in that order. |
| `data/ldraw-info.db` | Supplied SQLite metadata: part identifiers, descriptions, categories and cached dimensions. It also contains historical model-description indices, not model geometry. Treat the database as read-only. |
| `data/categories/` | Symbolic part and colour names and category tables. |
| `data/offLibShadow/` | LDCad shadow metadata for connector positions, axes and profiles. Nova uses it by default; external tools can take an explicit shadow path. |
| `ldraw_tools/data/` | Machine-readable plan schemas, part profiles, port tables and other tool data. |

`./ldraw-agent search parts 'QUERY'` searches part metadata. `part CODE`, `dimensions CODE` and `colours QUERY` report connector geometry, cached dimensions and colour codes respectively. These are subcommands of `./ldraw-agent`.

## Assembly formats

LDraw uses LDU (20 per stud pitch); negative Y is up. Brick and plate body heights are 24 and 8 LDU respectively; bounds may include projecting geometry. Part origins are part-specific. A type-1 record is `1 colour x y z a b c d e f g h i reference`: translation in LDU and a row-major 3×3 transform from local to parent coordinates. Nova assembly placements require proper rotations, not scaling or reflection. Colour 16 inherits the parent colour; 24 is for edges. In a multipart document (MPD), `0 FILE name` starts a named section; the first section is the root. Preserve source author and licence notices. The searchable [LDraw specification](docs/ldraw-specs.pdf) and [shadow reference](docs/LDCad-Shadow-library.pdf) define the underlying formats.

Assemblies can be supplied as LDraw text or as JSON plans. A version-1 plan has an `author` and an ordered `sections` array. Each section has a unique `.ldr` name, a `description` and `steps` containing placements. A part placement identifies the reference (`ref`), colour (`colour`) and placement (`id`); `at` specifies a translation. For other placement forms, transforms and constraints, see the [plan schema](ldraw_tools/data/plan.schema.json).

## Operations

| Command | Result |
| --- | --- |
| `./ldraw-agent build PLAN --output FILE.mpd --report REPORT.json` | Resolve a JSON plan, check it and write an MPD. A failed check writes a draft rather than replacing a passing output. `--no-lint` omits design suggestions. |
| `./ldraw-agent inspect FILE.mpd` | List installed occurrences, contacts and overlap candidates. `connectors FILE.mpd --occurrence INDEX` lists one occurrence's world-space connectors. |
| `./ldraw-agent validate FILE.mpd --geometry` | Check source, references, transforms and geometry; diagnostics distinguish errors from warnings. |
| `./ldraw-agent lint FILE` | Analyse a plan or MPD for consolidation and plate projections without editing the input. |
| `./ldraw-agent render FILE.mpd --outdir DIR --views home top front` | Write LeoCAD images and a parts list. `bin/ldraw-xray --help` lists section, cutaway and board operations. |
| `./ldraw-agent review FILE.mpd --mujoco --outdir DIR` | Run integrated checks including the MuJoCo hold test and collect results. `--no-render` omits normal previews. |
| `bin/ldraw-mujoco check FILE.mpd --library data/ldraw --shadow data/offLibShadow` | Run the standalone checker for interference, support and stability under simulated gravity. |

`./ldraw-agent --help` and `./ldraw-agent COMMAND --help` show arguments. Other interfaces include `bom`, `snap`, `cad-check`, `glb`, LSynth (`bin/lsynth --help`), and the [local viewer](model-selector/README.md). Checks report only the geometry, connector metadata and simulation conditions they cover; an unreported contact is not proof of a physical connection.
