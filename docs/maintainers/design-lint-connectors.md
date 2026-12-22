# Connector review for Carlos: before adopting `5c4ddd22`

`9a0887a8` and `5c4ddd22` differ only by 429 added shadows. The optimizer integration **keeps the earlier dataset**. Across 740 top-level codes reached through the new files and their official type-1 parents, complete metadata increased from 513 to 676. The new `7825s02`/`7835s02` subpart shadows resolve five Boombox assessments. Completeness alone does not validate a mating surface.

## Observations and open checks

- **Mirrored wings.** `parts/s/41770as01.dat` adds a row of four sockets and one offset socket. With pyldraw3 1.7.0 the effective `41770` receptacle count rises from five to six, but the previous local `(10,8,10)` LDU site disappears; `41769` loses `(-10,8,10)`. In the Micro Shuttle, `54384`↔`41769` and `54383`↔`41770` each drop from four confirmed matches to three (whole assembly 91 → 89). This is a position change, not just renumbering. **Open:** inspect the underside and clearance on both hands. The old inferred sites could have been false positives. In each Nomadic edition four matches appear and two disappear elsewhere; the two tan plate observations do not change.
- **Long underside cylinders.** The `wide_underside` rule emits closed-end female `R 6 20` cylinders, e.g. `parts/47115.dat` and `parts/s/579s01.dat`. The pinned reader labels them `pin_hole`. `47115` gains 434 raw pin holes while retaining 655 stud receptacles. Across the 740 codes, 1,309 of 1,350 newly observed pin-hole positions coincide with retained stud receptacles. This does not establish pin access. [Nova's query adapter](../../ldraw_tools/connection_adapter.py) handles only specifically reviewed deep round cavities; it does not rewrite the raw metadata.
- **Derived ports.** For motor cover `579`, raw pin holes rise from four to twelve. Calling [`technic_ports.entry`](../../ldraw_tools/technic_ports.py) changes from no entry to eight derived pin holes, also seen on seven variants. `47115` is not a normal generation candidate. These are in-memory derivations, **not** additions to the committed registry. Check cavity shape, insertion depth and access before regenerating [SNOT and Technic tables](README.md#technic-data). Do not reinterpret all radius-six cylinders as stud sockets.
- **Confirmed pre-existing coverage failure, not a regression:** `43713.dat` remains `partial` with eight `connection.invalid_transform` warnings for `studO` from `p/stud2a.dat:11` (invalid scale or reflection) in both datasets. Two such wedges per ship account for 22 / 20 / 19 withheld plates in the original / R1 / R2A; flexible routes account for two more in each. Trace the inherited transforms before changing either the primitive or reader. The warning confirms rejected connector evidence, not defective solid geometry or an unsupported physical assembly.

## Reproduce without the private models

From a [configured checkout](../setup.md) containing both Git objects, hold the code and official library fixed. Extract each complete shadow tree to a separate temporary directory, never stack them. No table generation is required.

```sh
out=$(mktemp -d)
for rev in 9a0887a8 5c4ddd22; do
  mkdir "$out/$rev"
  git archive "$rev" data/offLibShadow | tar -x -C "$out/$rev"
done
.venv/bin/python - "$out" <<'PY'
from collections import Counter
from pathlib import Path
import sys
from ldraw_tools.builder import load_plan
from ldraw_tools.common import get_parts
from ldraw_tools.technic_ports import entry
from ldraw_tools.workflow import build_checked
for rev in ('9a0887a8', '5c4ddd22'):
    parts = get_parts(shadows=[Path(sys.argv[1])/rev/'data/offLibShadow'])
    snapshots = []
    plan = load_plan(Path('examples/30050-micro-shuttle/scene.plan.json'))
    _, _, report = build_checked(plan, parts, contacts='all', on_connectivity=snapshots.append)
    assert report['checks_passed']
    contacts = snapshots[0].contacts
    pairs = Counter((c.first_occurrence.index, c.second_occurrence.index) for c in contacts)
    print(rev, len(contacts), pairs[48,49], pairs[52,53])
    for code in ('41769', '41770', '47115', '579', '43713'):
        g, m = parts.geometry(code), parts.connection_metadata(code)
        ports = (entry(code, g.description, g.connections) or {}).get('ports', [])
        print(code, m.coverage, Counter(str(f.kind) for f in g.connections),
              'derived pin holes:', sum(p['kind'] == 'pin_hole' for p in ports))
        if code.startswith('417'):
            print([f.position for f in g.connections if str(f.kind) == 'stud_receptacle'])
        if m.diagnostics:
            print(len(m.diagnostics), m.diagnostics[0].message)
PY
```
