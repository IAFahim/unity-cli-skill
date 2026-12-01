#!/usr/bin/env bash
set -uo pipefail
[ "$#" -ge 2 ] || { echo "usage: unity-batch.sh <project> <compile|EditMode|PlayMode|method:Ns.Class.Method>..." >&2; exit 1; }
project="$(cd "$1" && pwd)" || { echo "no project folder at $1" >&2; exit 1; }
shift
case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*) windows=1; hub="${PROGRAMFILES:-C:/Program Files}/Unity/Hub/Editor"; exe=Editor/Unity.exe ;;
  *) windows=0; hub="$HOME/Unity/Hub/Editor"; exe=Editor/Unity ;;
esac
native() { if [ "$windows" = 1 ]; then cygpath -m "$1"; else printf '%s\n' "$1"; fi; }
version="$(ls -1 "$hub" 2>/dev/null | grep '^7' | sort -V | tail -n 1)"
unity="${UNITY:-$hub/$version/$exe}"
out="${OUT:-/tmp/unity-batch}"; mkdir -p "$out"
[ -x "$unity" ] || { echo "no Unity 7 editor at $unity; run: unity install 7 --yes --accept-eula" >&2; exit 1; }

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

status=0
for op in "$@"; do
  tag="$(basename "$project")-${op//[:.\/]/_}"; log="$out/$tag.log"; xml="$out/$tag.xml"; rm -f "$xml" "$log"
  case "$op" in
    EditMode|PlayMode) "$unity" -batchmode -nographics -projectPath "$(native "$project")" -runTests -testPlatform "$op" -testResults "$(native "$xml")" ${FILTER:+-testFilter "$FILTER"} -logFile "$(native "$log")" ;;
    compile) "$unity" -batchmode -nographics -quit -projectPath "$(native "$project")" -logFile "$(native "$log")" ;;
    method:*) "$unity" -batchmode -nographics -quit -projectPath "$(native "$project")" -executeMethod "${op#method:}" -logFile "$(native "$log")" ;;
    *) echo "unknown op $op" >&2; exit 1 ;;
  esac
  code=$?; [ "$code" -ne 0 ] && status=$code
  errors="$(grep -c 'error CS' "$log" 2>/dev/null || true)"
  counts=""; [ -f "$xml" ] && counts="$(grep -o '<test-run [^>]*' "$xml" | grep -oE '(total|passed|failed|skipped)="[0-9]+"' | tr '\n' ' ')"
  echo "$op exit=$code errorCS=${errors:-0} $counts log=$log"
done
exit $status
