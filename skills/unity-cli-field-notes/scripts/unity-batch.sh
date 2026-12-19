#!/usr/bin/env bash
set -uo pipefail
[ "$#" -ge 2 ] || { echo "usage: unity-batch.sh <project> <compile|EditMode|PlayMode|method:Ns.Class.Method>..." >&2; exit 1; }
project="$(cd -- "$1" && pwd -P)" || { echo "no project folder at $1" >&2; exit 1; }
shift
case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*) windows=1; hub="${PROGRAMFILES:-C:/Program Files}/Unity/Hub/Editor"; exe=Editor/Unity.exe ;;
  *) windows=0; hub="$HOME/Unity/Hub/Editor"; exe=Editor/Unity ;;
esac
native() { if [ "$windows" = 1 ]; then cygpath -m "$1"; else printf '%s\n' "$1"; fi; }
if [ -n "${UNITY:-}" ]; then
  unity=$UNITY
else
  version="$(ls -1 "$hub" 2>/dev/null | grep '^7' | sort -V | tail -n 1)"
  unity="$hub/$version/$exe"
fi
[ -x "$unity" ] || { echo "no Unity 7 editor at $unity; run: unity install 7 --yes --accept-eula" >&2; exit 1; }
python=(python3)
if [ "$windows" = 1 ]; then
  if command -v python >/dev/null 2>&1; then python=(python)
  elif command -v py >/dev/null 2>&1; then python=(py -3)
  fi
fi
if ! "${python[@]}" -c 'import sys; sys.exit(sys.version_info < (3, 6))' 2>/dev/null; then
  echo "Python 3.6 or newer is required to validate Unity results." >&2
  exit 1
fi
scripts="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)" || exit 1
native_project="$(native "$project")" || exit 1

editor_command_lines() {
  if [ "$windows" = 1 ]; then
    powershell.exe -NoProfile -NonInteractive -Command "Get-CimInstance Win32_Process -Filter \"Name='Unity.exe'\" | ForEach-Object { \$_.CommandLine }" 2>/dev/null | tr -d '\r' | tr '\\' '/' | tr '[:upper:]' '[:lower:]'
  else
    pgrep -af '[U]nity/Hub/Editor|Editor/Unity'
  fi
}
editor_has_project_open() {
  local want="$project" lines pattern
  [ "$windows" = 1 ] && want="$(cygpath -m "$project" | tr '[:upper:]' '[:lower:]')"
  lines="$(editor_command_lines)"
  pattern="$(printf '%s' "$want" | sed 's/[][\.*^$+?(){}|]/\\&/g')([\"' /]|\$)"
  grep -qE -- "$pattern" <<<"$lines"
}
if editor_has_project_open; then
  echo "an Editor already has $project open; use the live Editor or a different project" >&2; exit 1
fi

out="${OUT:-/tmp/unity-batch}"
out="$(mkdir -p -- "$out" && cd -- "$out" && pwd -P)" || exit 1
run="$(mktemp -d "$out/run.XXXXXX")" || exit 1
status=0 index=0
for op in "$@"; do
  index=$((index + 1))
  tag="$index-${op//[:.\/]/_}"
  log="$(native "$run/$tag.log")" || exit 1
  xml="$(native "$run/$tag.xml")" || exit 1
  case "$op" in
    EditMode|PlayMode) "$unity" -batchmode -nographics -projectPath "$native_project" -runTests -testPlatform "$op" -testResults "$xml" ${FILTER:+-testFilter "$FILTER"} -logFile "$log" ;;
    compile) "$unity" -batchmode -nographics -quit -projectPath "$native_project" -logFile "$log" ;;
    method:?*) "$unity" -batchmode -nographics -quit -projectPath "$native_project" -executeMethod "${op#method:}" -logFile "$log" ;;
    *) echo "unknown op $op" >&2; exit 1 ;;
  esac
  code=$?
  "${python[@]}" "$scripts/unity-batch-result.py" "$op" "$code" "$log" "$xml"
  valid=$?
  if [ "$code" -ne 0 ]; then status=$code
  elif [ "$valid" -ne 0 ] && [ "$status" = 0 ]; then status=1
  fi
done
exit $status
