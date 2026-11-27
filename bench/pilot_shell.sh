#!/bin/bash
# Claude's Bash launcher; duplicate its two byte streams *before* CLI abbreviation.
# Do not change the working directory, commands, environment, output or exit code.
kind=bash; app=/bin/bash
if [[ ${0##*/} == ldraw-agent ]]; then
    kind=nova; app=/arm/.ldraw-agent-original
elif [[ $1 == --version ]]; then exec /bin/bash "$@"; fi
s=$(mktemp -d "/capture/$kind.XXXXXXXXXX") || exit 1
checkpoint() {
    if [[ $kind == nova ]]; then
        /runtime/.venv/bin/python /arm/.observe/hook.py "$1" "${s##*/}" "${@:2}"
    fi
}
checkpoint NovaStart "$@"
printf '%s\0' "$@" > "$s/argv.nul"
date -u +%s.%N > "$s/start"
exec {out}> >(tee -p "$s/stdout.bin"); po=$!
exec {err}> >(tee -p "$s/stderr.bin" >&2); pe=$!
"$app" "$@" >&$out 2>&$err
rc=$?
exec {out}>&- {err}>&-
wait "$po" && wait "$pe" && printf '%s\n' "$rc" > "$s/exit" && mv -T "$s" "$s.done"
checkpoint NovaEnd "$@"
exit "$rc"
