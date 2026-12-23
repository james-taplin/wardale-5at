#!/bin/bash
# Builds, tests and photographs the Wardale 5AT 1.3 source. Run from Git Bash:  tools/w13.sh <step> [arguments]
#   inventory <folder>                 list every object, material and texture of the saved prefabs
#   render <folder> <view>...          pictures; a view is name|camera x,y,z|target x,y,z|field of view|width|height
#   unity <method>                     run one editor method
# Unfinished work goes to $W13_WORK (default: w5at in the temporary folder). Nothing here touches the game's folders.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; PROJECT="${W13_PROJECT:-$HERE/UnityProject}"; WORK="$(cygpath -m "${W13_WORK:-$TEMP/w5at}")"
UNITY="${W13_UNITY:-/b/Games/Unity 2019.4.40f1/Editor/Unity.exe}"; BLENDER="${W13_BLENDER:-/b/SteamLibrary/steamapps/common/Blender/blender.exe}"; GAME="${W13_GAME:-/b/SteamLibrary/steamapps/common/Derail Valley}"
mkdir -p "$WORK/logs"; win() { cygpath -w "$1"; }; step="$1"; shift
unity_() { local log="$WORK/logs/$1.log"; "$UNITY" -batchmode -projectPath "$(win "$PROJECT")" -executeMethod "$1" -logFile "$(win "$log")"; local code=$?; grep -a "error CS\|^W13\|Exception:" "$log" | sort -u | head -${W13_LINES:-30}; return $code; }
case "$step" in
inventory) mkdir -p "$1"; W13_OUT="$(win "$(realpath "$1")")" unity_ W13Look.Inventory ;;
render)    out="$1"; shift; mkdir -p "$out"; q="$PROJECT/ProjectSettings/QualitySettings.asset"; cp "$q" "$WORK/quality.keep"; trap 'cmp -s "$WORK/quality.keep" "$q" || cp "$WORK/quality.keep" "$q"' EXIT; W13_OUT="$(win "$(realpath "$out")")" W13_VIEWS="$(IFS=';'; echo "$*")" unity_ W13Look.Render ;;
unity)     unity_ "$1" ;;
*)         sed -n '2,7p' "${BASH_SOURCE[0]}"; exit 1 ;;
esac
