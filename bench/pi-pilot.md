# First matched block: Pi, existing ChatGPT login, Astra High

Run from a clean Linux operator checkout (WSL2 works), as a non-root Docker user. Do **not** use `run.py`, the old Opus launcher, a host shell tool, or a mount of your Pi directory. Only Pi on the host authenticates; its clean configuration links to the existing `auth.json`, and its environment is allowlisted. Neither credentials nor the Docker socket, evaluator, other deliveries or transcripts are mounted in the guest. No gateway, paid API key, USD budget or API fallback. The subscription's own limits still apply. Do not pool results with Opus.

| Slot | Subject | Toolkit |
|---:|---|---|
| 1 | Palm rest | without |
| 2 | Palm rest | with |
| 3 | Cable cradle | with |
| 4 | Cable cradle | without |

Same frozen exports, reference bytes, paths, instructions, build resources and task prompts as the first block in [the original protocol](reference-pilot.md), except deletion of the USD clause. New Pi process and private tool container per attempt, 4 CPUs / 8 GiB, network `none`, 45 min wall time; first four only. Both arms use precisely two tools: Bash for reading/editing/building, and an image viewer. Pi 1.6.0 is pinned to `openai/gpt-6.2-astra`, `--thinking high`; the request guard rejects mismatched model/effort. No account entitlement is inferred from an offline preflight.

```bash
# Preparation only. No construction prompt or model generation.
umask 077
export PI_AUTH_FILE="$HOME/.pi/agent/auth.json"  # use actual host login path on WSL
R="$HOME/nova-pi-first-four"                   # new private results, outside the project
python3 bench/pi_pilot.py                        # print exact four prompts/hashes; no workers
python3 bench/pi_pilot.py --check --results "$R" # both arms; local Pi startup, tools, checkpoints & CAD
```

The check writes `freeze.json` only after both probes pass. Use the same Linux checkout, Pi install, image and results directory afterwards. The runtime image ID is pinned in `pi_pilot.py`. A present but unready OAuth login must be fixed on the host, not replaced with an API key.

```bash
# START: run only on explicit operator decision. Stop on any error; no automatic reruns.
for i in 1 2 3 4; do python3 bench/pi_pilot.py --execute "$i" --results "$R" || break; done
```

The private `slot-NN/` holds native Pi JSONL (including partial events and image/tool replies), stderr, run identity, delivery, sealed task revisions and pre-abbreviation Bash/Nova streams. The transcript and hash checkpoints—not hidden reasoning—are the qualitative evidence. A wall timeout can leave partial streams. Changes wholly within a shell process between Nova calls are not guaranteed observable. Keep failures; review gaps before continuing, never replace an attempt. The per-results lock prevents overlapping runs. Pi token telemetry is descriptive; subscription USD is **unavailable**, not 0.

Use the original [scoring and blind packet procedure](reference-pilot.md) and [episode codebook](pilot-usage.md): `bash bench/pilot-assess.sh prepare "$R"`, then independent anonymous ratings and qualitative coding without quantitative outcomes, then `bash bench/pilot-assess.sh finish "$R"`. Scoring requires the configured Shape/CAD environment and same official library as before. `check-*` are never scored. Only transcript/accounting input and the four-row schedule selector differ; the registered geometry, metrics, stations, rubric and interpretation rules do not.
