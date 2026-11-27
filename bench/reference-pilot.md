# Reference pilot — operator protocol (approval required before --execute)

**Current four-slot launch:** use [Pi / ChatGPT OAuth, Astra High](pi-pilot.md). The Opus/API launcher and release requirements below are historical for this block; do not mix protocols or use its launch commands.

**Question:** does access to Nova's reference-analysis workflow improve the *finished registered LEGO surface* under a fixed budget? Not a tool-invocation test. Eight attempts, not eight successful deliveries. No Haiku, calibration ramp, ordinary controls or extra retries in this pilot. Do not start the larger experiment on the strength of two repeats.

The [operator-only qualitative protocol](pilot-usage.md) adds passive recording and retrospective coding. No prompt, Shape implementation, camera, station, quantitative criterion or blind rating changes.

## Freeze and run order

`reference_pilot.py` pins the pre-feature and feature revisions, a dated Opus ID (`claude-opus-4-5-20251101`), `--effort high`, one job at a time, 4 CPUs, 8 GiB memory, 45 minutes and USD 6 per attempt. One fresh process/container, private HOME, cache and task dir per slot. Both arms have the same dependency image (including Shape's numerical libraries), official parts, examples, renderer, tool permissions, OBJ, prompt and path. Only the exported toolkit revision and its corresponding instructions differ. Agents may inspect the OBJ themselves; neither may implement a replacement comparator. Measure intent-to-treat, not just agents who elect to use Shape.

| Slots | Repetition | First matched pair | Second matched pair |
|---|---:|---|---|
| 1–4 | 1 | Palm rest: without, with | Cable cradle: with, without |
| 5–8 | 2 | Palm rest: with, without | Cable cradle: without, with |

Four balanced attempts: **USD 24**, 180 worker-minutes. All eight: **USD 48 total**, 360 worker-minutes. These are inference ceilings under enforced per-token/account quotas, not predictions or infrastructure costs. No spillover of unused budget. Stop after four only for operational/budget reasons decided independently of the scores; do not peek and stop for efficacy. Do not replace failures for free.

## Operator/worker boundary

`bench/run.py` is not the pilot launcher: a git worktree, `--add-dir`, and a prompt prohibition are **not a sandbox**. The pilot exports an allowlist from each pinned commit, no `.git`, tests, benchmark, operator filesystem, previous deliveries, scores or key. The shared image contains only provisioned dependencies and admitted reference-library/teaching assets, not the toolkit implementation or evaluator. The only writable host mounts are this slot's fresh delivery (nested OBJ read-only) and ephemeral recorder mailbox. No previous run or archived evidence is mounted. The host captures full stream-json including partial messages and stderr outside the worker. Identical passive CLI wrappers/hooks record raw tool results and revision boundaries; frozen Nova modules are untouched. No Docker socket, host HOME, X11 socket, shared writable cache, other worker or remote MCP. Local Xvfb for rendering.

On a dedicated non-root **Linux Docker** operator host, use a clean checkout containing both pinned commits. Use Python 3.12+. Plan and read the exact prompts without credentials or Docker:

```sh
python3 bench/reference_pilot.py --dry-run > /tmp/reference-pilot-plan.json
jq -r '.jobs | unique_by(.case)[] | .prompt' /tmp/reference-pilot-plan.json
```

Build a **single** worker image. Stage a fresh, audited context from the frozen commit; never use `docker build .` on an operator checkout. Do not add local results, evaluator code or secrets. Confirm data/examples are identical between the two refs. Pin the CLI version and retain the resulting image **ID**, package/doctor inventory and official library bytes for the whole pilot. A second build downloading `complete.zip` is not an identical library.

```sh
set -eu
BASE=4070dfeab438a75719a9777b49be52a38c654f2b
FEATURE=0d484541d4e30fe4befed7968970dbde234f2339
git diff --exit-code "$BASE" "$FEATURE" -- scripts/setup-tools.sh data examples
CTX=$(mktemp -d)
git -c core.autocrlf=false archive "$FEATURE" pyproject.toml uv.lock scripts/setup-tools.sh data examples | tar -xf - -C "$CTX"
docker build --build-arg CLAUDE_VERSION=2.1.50 -t nova-pilot-runtime -f bench/pilot-runtime.Dockerfile "$CTX"
IMAGE=$(docker image inspect -f '{{.Id}}' nova-pilot-runtime)
R="$HOME/nova-pilot-results"     # new, outside any checkout; operator only
mkdir -p "$R"; git rev-parse HEAD > "$R/scorer.commit"
```

**Required network/billing gate, not provisioned by this repository:** on an isolated host provision `docker network create --internal nova-pilot-internal` and attach **only** an audited stateless Anthropic Messages gateway container named `model-gateway`, port 8080. Only the gateway has provider egress. Block host/metadata/LAN services and external DNS forwarding; do not put results, Docker or a general HTTP proxy on this network. Confirm reachability policy from a disposable probe. No web, retrieval, Files API or access to prior conversations via the gateway. Use one fresh short-lived gateway token per slot, each allowing only the exact model, with an enforced cumulative USD 6 limit inclusive of all requests, and an overall USD 24/48 limit. Separate provider credential stays on the gateway. The CLI budget flag alone is not a provider-side hard spending limit. Confirm model availability/effort support on the authorized account; no alias, silent fallback or unilateral version change. If these prerequisites cannot be met, **stop**. No paid worker may run on the general worktree runner instead.

Run both free Docker preflights. `--offline-preflight` uses `--network none` and does **not** authorize a paid run. The required `--preflight` repeats the same checks with the intended internal network and sole gateway peer. No provider token or inference: the pinned CLI replays hard-coded tool calls against a local loopback SSE fixture, including an over-budget synthetic receipt. Check that archived raw bytes, overwritten files and failed calls are recoverable; fixture usage is not billed usage. The in-container GNU watchdog and the independent operator timeout both apply. CLI auxiliary model IDs and wire `output_config.effort` are pinned too; inspect the gateway request audit in real runs. Check the JSON doctor output for numerical dependencies, official library and render tools, verify the rendered brick, expected Shape CLI presence/absence, and record CLI versions. Archive the image/manifest, network audit and authorization outside worker reach. Failed or missing preflight, dirty scorer or changed runtime = no launch. Use the same scorer revision for all offline steps.

```sh
for mode in offline-preflight preflight; do
  for i in 1 2; do python3 bench/reference_pilot.py --"$mode" --slot "$i" --runtime "$IMAGE" --results "$R"; done
done
# Then complete the live-release gate below BEFORE executing a slot.
# ONLY after approval, in a non-agent terminal. The following directory contains
# the eight separately quota-limited gateway tokens; it is never mounted in workers.
: "${PILOT_TOKEN_DIR:?operator-only directory of per-slot gateway tokens}"
for i in 1 2 3 4; do
  ANTHROPIC_API_KEY="$(cat "$PILOT_TOKEN_DIR/$i")" python3 bench/reference_pilot.py --execute --slot "$i" --runtime "$IMAGE" --results "$R"
done
# If authorized for eight, continue with exactly the same command for i in 5 6 7 8.
```

### Required live release (not needed for offline checks)

A provider catalogue/HTTP 401 is **not** an entitlement test. On the approved operator account query model metadata (GET only, no generated tokens). Keep the provider credential off the worker. Check lifecycle/retirement date and actual routing on that account; no fallback. Test the real gateway with a **non-billing stub upstream using the production quota policy**: allowlisted model only; reject missing/wrong/spent token and over-cap request *before* forwarding; reserve worst-case cost including concurrent/in-flight/retried/cache/auxiliary requests, reconcile actual usage; reject slot 5 at the four-slot ceiling. Check that no endpoint except the permitted inference route, host/LAN/metadata, other container, DNS or general egress route exposes outside data. Record actual commands, policies, tested identities, outcomes, date and reviewer in `$R/gateway-audit.txt` (no tokens). If a hard bound cannot be demonstrated, do not sign. CLI `--max-budget-usd` may only stop **after** a response crosses the cap. Runner requires sign-off and matching evidence; the JSON file itself enforces no billing policy.

```bash
umask 077
# Run only on the operator host with a real, authorized credential (not a gateway token).
printf 'header = "x-api-key: %s"\n' "${OPERATOR_ANTHROPIC_KEY:?}" | curl -fsS -K - \
  -H 'anthropic-version: 2023-06-01' https://api.anthropic.com/v1/models/claude-opus-4-5-20251101 > "$R/model-metadata.json"
jq -e '.id == "claude-opus-4-5-20251101"' "$R/model-metadata.json" >/dev/null
# After reviewing actual evidence and approving four slots only:
test -s "$R/gateway-audit.txt"
jq -n --arg image "$IMAGE" --arg gateway "$(docker inspect -f '{{.Id}}' model-gateway)" \
  --arg a "$(sha256sum "$R/gateway-audit.txt" | cut -d' ' -f1)" --arg m "$(sha256sum "$R/model-metadata.json" | cut -d' ' -f1)" \
  '{image:$image,gateway:$gateway,slots:4,total_usd:24,slot_usd:6,effort:"high",audit_sha256:$a,metadata_sha256:$m}' > "$R/live-release.json"
```

## Frozen measurements and interpretation

Only the unique top-level `ai-*.mpd` is measured; neither an agent-supplied spec, target file, plan, selected images nor a shape bundle is ground truth. Verify ordinary library parts, no target embedded as a custom mesh, connected build and final delivery compliance. For source coordinates `(a,b,c)`, model position is `(200a,−200c,200b)` LDU; no fitted alignment. The 512×448 LDU windows, basis and corner are fixed in `shape_score.evaluation_spec`. Compare 256×224 pixel centres at pitch 2 LDU. Record every view separately:

- **Co-primary quantities: silhouette IoU and mean absolute ray-depth error**, on *elevation, quarter and top*. No weighted score or pooling of pixels/cameras. Top reveals the recess behind the shoulder. Diagnostics: opposite quarter, both axial ends, and base (underside sockets are intentionally not solid). Recheck all three primary views at pitch 1 and at pitch 2 with a fixed quarter-pixel shift along both lateral axes. Use sensitivity to flag unstable ordering, not choose a more favourable result.
- Let B, M, E be shared, reference-only and model-only pixels. IoU=B/(B+M+E); missing/excess projected areas=M·pitch², E·pitch² in LDU², not volumes. Mean |d|, linear P90/P95 of |d|, signed mean and median are calculated on B only; d=candidate minus reference along each ray in LDU. Emit counts. No common hit → undefined depth, not zero. Out of frame, ambiguous/missing delivery and incomplete model are not successes. A valid partial model can have measurements; still count it as incomplete. Do not refit or impute.
- Keep three fixed vertical 3×3 patches per case; nine hits required, median height including studs within **8 LDU** of reference. Report each expected/observed height. Fixed patch centres, evaluation views and operator reference sheets are **not worker inputs**.
- Unit = one attempted model. Show all eight slots including completion, actual assistant model ID, cost, static checks and every metric. Within each brief report both repeats, range, and paired **with − without** differences separately for each view/endpoint. Inspect sign consistency and grid sensitivity. Two repeats do not estimate a reliable IQR/significance threshold. Mixed signs, opposite metric movements, missing pairs, protocol violations, worsening blind ratings or completion are reasons **not** to infer a gain. No hypothesis test, automatic acceptance or extrapolation to other models. The pilot can justify refining the larger design, not a claim of efficacy.

## Offline scoring and blind review

On the **operator** checkout at `scorer.commit`, provision Nova incl. `--extra shape` and render tools. Use the identical library: e.g. `CID=$(docker create "$IMAGE"); docker cp "$CID:/runtime/data/ldraw" "$R/scoring-library"; docker rm "$CID"; export LDRAW_DIR="$R/scoring-library"`. Match the worker renderer/version or freeze a specified single scoring renderer for every sheet. No agent on this machine sees the results. Failed attempts have a run record, **no automatic retry**; quarantine unsafe artifacts. Audit official part use, CLI verdict, stderr, gateway spend, exact model and effort separately from model quality. Missing checkout/library/renderer or a scorer exception = infrastructure failure: freeze the repair and rescore *all* arms. Do not count it as a quality zero.

```sh
P=.venv/bin/python
rerate() {
  for f in "$R"/slot-*/run.json; do
    test -f "$f" || continue
    "$P" bench/score.py run "${f%/*}" --brief "$(jq -r .brief "$f")"
  done
}
rerate
# New directories only. Give the independent reviewer ONLY the anonymous PNGs,
# blank rubric, corresponding subject names and same neutral reference pictures/briefs.
B="$R/blind"; SHARE="$R/reviewer-packet"; test ! -e "$B"; mkdir "$SHARE"
"$P" bench/score.py sheets "$R" --out "$B"
cp "$B/rubric.json" "$SHARE/"
for s in "$B"/model-*; do
  test -d "$s" || continue
  id=${s##*/}; mkdir "$SHARE/$id"; cp "$s"/{home,front,right,top}.png "$SHARE/$id/"
  run=$(jq -r --arg id "$id" '.[$id]' "$B/key.json"); jq -r .case "$run/run.json" > "$SHARE/$id/subject.txt"
done
# Reviewer has NO key, run directories, numerical scores, BOMs, timings, arm IDs or transcripts.
# Collect signed/frozen rubric.json BEFORE opening comparison tables. Use RUBRIC.md's five 1–5 dimensions.
cp "$SHARE/rubric.json" "$B/rubric.json"
"$P" bench/score.py unblind "$B"       # require pending=0 for rateable models
rerate                                  # incorporate blind ratings without changing the MPDs
"$P" bench/score.py table "$R" > "$R/ordinary.md"
"$P" bench/pilot_table.py "$R" > "$R/per-attempt.csv"  # all slots, all views, sensitivity, stations and rubric
```

The same two offline rating stages are available as `bash bench/pilot-assess.sh prepare "$R"`, then **after** independent rating `bash bench/pilot-assess.sh finish "$R"`. The latter also verifies sealed evidence and writes private, linked qualitative indexes; human coding follows [pilot-usage.md](pilot-usage.md). If continuing to eight, do not unblind/analyse interim results to change the remaining runs. Use fresh directories and the combined blind set for the final assessment.

Use Bash for the operator commands. Keep proxy/image credentials, reference surveys, raw results, keys, calibration and assessment outside Git. No paid trial is implied by a successful dry-run.
