# Play with bricks

Use this workflow for exploratory construction. A request for a particular model belongs in [Build mode](../../AGENTS.md#build-mode) unless the user asks for experimental investigation. The goal here is reusable construction knowledge. A failed hypothesis with a useful control is a valid result.

## Start once

Read the [construction](../../knowledge/construction/README.md) and [validation](../../knowledge/validation/README.md) indices and the [changelog](../../knowledge/CHANGELOG.md). Locate relevant claims, counterexamples and open questions. For a continuation, identify the earlier case and the assumption to test. No prior conversation or full archive is required.

Run from the repository root after [setup](../setup.md). Use the installed Python 3.12 environment. Choose **one** start command for the user's request.

| Request | Command |
|---|---|
| Play with bricks for 10 experiments | `S=$(.venv/bin/python docs/play-with-bricks/session.py start --count 10)` |
| Play with bricks for approximately one hour | `S=$(.venv/bin/python docs/play-with-bricks/session.py start --minutes 60)` |
| Continue exploring this construction problem | `S=$(.venv/bin/python docs/play-with-bricks/session.py start)` |

Record the printed directory with `printf '%s\n' "$S"`. Reuse that path across commands, even if the shell loses its variables. The [helper](session.py) checks the ledger, changelog, local sessions and archive numbers before exclusively creating the next directory under `output/play-with-bricks/`. Stop on a failed start and resolve the error. Never write through an empty variable. Leave prior sessions untouched. If two machines independently used the same number, reconcile their IDs and references before sharing changes.

Write the goal, constraints and stopping condition in `$S/journal.md`. For an open continuation choose a bounded set of meaningful questions and state that scope. For timed work include planning time before the helper started. Use actual wall-clock readings before expensive operations, after each experiment and at least every few minutes. For example, run `.venv/bin/python docs/play-with-bricks/session.py status "$S" --completed 3`. Reserve roughly the final quarter for checking evidence, both knowledge reviews and reporting. Increase the reserve for slow renders. For an hour, aim to finish trials around minute 45. Keep investigating while the exploration budget allows. Report actual elapsed time and incomplete checks honestly.

## Random starts

At least **ceil(completed experiments / 20)** must start from separate, freshly sampled assortments. Count construction questions, not variants, renders or repeated validations. For 10 experiments use at least one draw, for 21 use two, for 50 use three. A reliable schedule for any duration is to start experiments 1, 21, 41 and so on with a draw. For a targeted continuation you can distribute draws differently if the final quota is met. Use the actual total if the session grows.

Before choosing the construction idea for a random start, run the following with the current experiment number.

```sh
.venv/bin/python docs/play-with-bricks/session.py draw "$S" 1 --size 6
```

Use 3–8 different parts. The Python helper uses a fresh random seed for each assortment, sampling without replacement from the read-only parts description table ordered by ID. It includes installed numeric IDs with an optional letter suffix and alphabetic titles, excluding sticker, pattern and assembly descriptions. Each exclusive JSON record includes the seed, selected IDs, descriptions, Python version, population count and checksum. To reproduce a selection, call the helper's `sample(seed, size)` with the recorded values and compare the pool checksum. Keep the original list authoritative if the library changed.

Inspect the offered parts before choosing their use. Follow unfamiliar shapes and possible connections. Allow repeats of a part and auxiliary pieces. Log which were used, which were only inspected, and why auxiliaries were added. Do not redraw a difficult assortment. A draw counts only when it leads to an investigated question, even if no viable assembly results.

## Run an experiment

1. Write the question, prior knowledge and prediction. Choose a comparison that could challenge it. Ignore colors, stock, prices and commercial availability unless requested. Contrasting colors can clarify geometry.
2. Inspect candidate parts and connectors with the [Nova commands](../../AGENTS.md#operations). Work in LDU. Change one consequential variable where possible. Build small assemblies first, then combine or generalize results. Follow surprises into new construction questions. Keep validation discrepancies in proportion to the building objective.
3. Give each variant a unique stem such as `03-shift20`. Preserve passing, unsuccessful and inconclusive MPDs under `models/`, illustrations under `images/` and reports under `evidence/`. Keep generators, seeds, commands and relevant tool versions. Preserve failed drafts and failed checks. If no placement is possible, preserve the measurements and reason.
4. Check geometry, connector identities, insertion, nearby material and support. Render interesting variants, including informative failures. Compare against controls. Record which checks ran. An unavailable check is an uncertainty. Never count missing results as passes.
5. In the journal distinguish **prediction**, **observations**, **supported conclusion**, **limitations** and **next question**. Link models and evidence with relative paths. Record how earlier guidance helped or misled. Update the count and clock.

For an existing variant, substitute its stem below. Use a new stem or report directory for every revision. Run commands independently so a negative result does not skip subsequent evidence.

```sh
N=03-shift20
./ldraw-agent validate "$S/models/$N.mpd" --geometry --detail full --report "$S/evidence/$N.json"
bin/ldraw-mujoco check "$S/models/$N.mpd" --library data/ldraw --shadow data/offLibShadow --all --output-dir "$S/evidence/$N"
./ldraw-agent render "$S/models/$N.mpd" --outdir "$S/images/$N" --views home
```

## Close every session

- Reconcile completed questions, variants and actual independent random starts. Finish the journal and an illustrated summary. Keep full original records locally following the [archive policy](../../knowledge/archives.md).
- Review construction separately. Edit the closest problem entry. Compare prior and new controls, revise dimensions and exceptions, merge redundant advice and distinguish geometric and mechanical confidence. Update the [construction index](../../knowledge/construction/README.md).
- Review validation independently. Distinguish demonstrated output contradictions, suspected causes and method limitations. Preserve a minimal replayable case for new claims. Update the [validation index](../../knowledge/validation/README.md). If a review finds no substantive change, record the scope and unchanged conclusion in that index. Do not invent findings.
- Add representative original MPDs and controls under `knowledge/examples/sN/`, where N is the session number without leading zeros. Add corresponding [ledger](../../knowledge/evidence.csv) rows using the [field definitions](../../knowledge/validation/reproduction.md). Use unique case keys, fixture paths relative to `knowledge/` and SHA-256 of the exact MPD bytes. Leave unmeasured values blank. Preserve older rows. Strip machine-specific paths from published excerpts.
- Update the [changelog](../../knowledge/CHANGELOG.md) with a heading like `## Session 04 · Short topic`. Explain revisions, retained evidence, uncertainty and next questions. Run `python3 knowledge/check.py`, verify journal links and check the proposed changes against the user's scope.
- Report the principal findings, failures, time or count, random coverage, record locations and changes to both guides. **Ask whether the user wants to commit the changes. Stop without committing or pushing.** A later commit requires explicit user approval. Pushing requires separate authorization.
