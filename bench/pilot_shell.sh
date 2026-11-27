#!/bin/bash
# Claude's Bash launcher; duplicate its two byte streams *before* CLI abbreviation.
# Do not change the working directory, commands, environment, output or exit code.
if [[ $1 == --version ]]; then exec /bin/bash "$@"; fi
s=$(mktemp -d /capture/bash.XXXXXXXXXX) || exit 1
printf '%s\0' "$@" > "$s/argv.nul"
date -u +%s.%N > "$s/start"
exec {out}> >(tee -p "$s/stdout.bin"); po=$!
exec {err}> >(tee -p "$s/stderr.bin" >&2); pe=$!
/bin/bash "$@" >&$out 2>&$err
rc=$?
exec {out}>&- {err}>&-
wait "$po" && wait "$pe" && printf '%s\n' "$rc" > "$s/exit" && mv -T "$s" "$s.done"
exit "$rc"
