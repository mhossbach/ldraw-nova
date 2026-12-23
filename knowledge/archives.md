# Research archive and evidence policy

The operational branch includes [both field guides](README.md), all 423 original trial MPDs, their [outcomes](evidence.csv) and selected measurements. The part library is installed by setup. A fresh checkout needs no session directories. Some comments in the original MPDs refer to journals. Match the filename and session prefix to the ledger for the outcome.

## Original records

The research workstation retains the complete unchanged directories under `output/play-with-bricks/session-NN/`. Verified compressed copies are in **`output/play-with-bricks/archives/` on that workstation**. Both locations are intentionally ignored by Git. The tarballs contain the original journals, scripts, local galleries, renders, reports and simulator inputs. They are not hosted on GitHub. On another machine, obtain the desired tarball from the original workspace and transfer it separately. There is no public download dependency.

| Archive | Files | Bytes | SHA-256 |
|---|---:|---:|---|
| session-01.tar.gz | 444 | 7769002 | `20cba9f48cd992ac946f7f7556aeca30b38d00c15a07bcb6d33509c572acec6d` |
| session-02.tar.gz | 1010 | 22320136 | `80993793fcb54a49b5105ef21ed2e4fbeed83ecd253308b1b57013c1a894382e` |
| session-03.tar.gz | 1766 | 43172717 | `87529ca60a9767f222b065e6c3df96e08dbd5573b2fd24e35ffc0e045f2241d5` |

Verify the digest with `shasum -a 256 session-03.tar.gz` or `sha256sum session-03.tar.gz` before extracting. Use an empty directory to preserve earlier sessions.

```sh
dest=$(mktemp -d)
tar -xzf session-03.tar.gz -C "$dest"
printf '%s\n' "$dest/session-03/index.html"
```

Keep the extracted tree together for its relative links. Raw machine-generated logs can mention the original workstation. Historical publication scripts assume the original layout. Consult the [current replay instructions](validation/reproduction.md) for portable checks.

## Later sessions

Keep full local records even when the user declines a commit. When publishing approved knowledge, retain the smallest informative MPDs, controls and measurements alongside the relevant claims. Store raw scenes, render sets, large logs and redundant exports separately. Document any new archive with location, checksum and access scope. Verify it against the source and preserve the originals. Never publish an archive or replace prior evidence without user authorization.
