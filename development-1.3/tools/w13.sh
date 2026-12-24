#!/bin/bash
# Builds, tests and photographs the Wardale 5AT 1.3 source. Run from Git Bash:  tools/w13.sh <step> [arguments]
#   inventory <folder>                 list every object, material and texture of the saved prefabs
#   render <folder> <view>...          pictures; a view is name|camera x,y,z|target x,y,z|field of view|width|height
#   unity <method>                     run one editor method
#   gear <model-exchange> <folder>     make the new shapes in Blender (several jobs at once)
#   runtime <folder>                   compile the 5AT's own library against the installed game
#   build <new folder>                 compile the library, build the mod and leave it unpacked in <new folder>/Wardale 5AT
#   rehearse <mod folder> [name]       load a finished mod with the installed Custom Car Loader and drive it with the game's own simulation code
# Unfinished work goes to $W13_WORK (default: w5at in the temporary folder). Nothing here touches the game's folders.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; PROJECT="${W13_PROJECT:-$HERE/UnityProject}"; WORK="$(cygpath -m "${W13_WORK:-$TEMP/w5at}")"
UNITY="${W13_UNITY:-/b/Games/Unity 2019.4.40f1/Editor/Unity.exe}"; BLENDER="${W13_BLENDER:-/b/SteamLibrary/steamapps/common/Blender/blender.exe}"; GAME="${W13_GAME:-/b/SteamLibrary/steamapps/common/Derail Valley}"
mkdir -p "$WORK/logs"; win() { cygpath -w "$1"; }; step="$1"; shift
unity_() { local log="$WORK/logs/$1${W13_LOG:+.$W13_LOG}.log"; "$UNITY" -batchmode -projectPath "$(win "$PROJECT")" -executeMethod "$1" -logFile "$(win "$log")"; local code=$?; grep -a "error CS\|^W13\|Exception:" "$log" | sort -u | head -${W13_LINES:-30}; return $code; }
case "$step" in
inventory) mkdir -p "$1"; W13_OUT="$(win "$(realpath "$1")")" unity_ W13Look.Inventory ;;
render)    out="$1"; shift; mkdir -p "$out"; q="$PROJECT/ProjectSettings/QualitySettings.asset"; cp "$q" "$WORK/quality.keep"; trap 'cmp -s "$WORK/quality.keep" "$q" || cp "$WORK/quality.keep" "$q"' EXIT; W13_OUT="$(win "$(realpath "$out")")" W13_VIEWS="$(IFS=';'; echo "$*")" unity_ W13Look.Render ;;
unity)     unity_ "$1" ;;
gear)
    # Builds the shapes in several jobs at once and joins their lists: gear <model-exchange> <out>
    mkdir -p "$2"; rm -f "$2"/parts*.json; job() { "$BLENDER" -b --factory-startup -P "$(win "$HERE/model/build.py")" -- "$(cygpath -m "$EX")" "$(cygpath -m "$OUT")" "$@" 2>&1 | grep "^W13\|Error\|line " ; }; EX="$1"; OUT="$2"
    job wheelset_leading & job wheelset_driving & job wheelset_trailing & job bogie_wheelset_1 bogie_wheelset_2 & job tender_wheelset_1 tender_wheelset_2 tender_wheelset_3 tender_wheelset_4 & rods=(); for r in coupling_rod_front coupling_rod_rear connecting_rod crosshead_piston combination_lever radius_rod expansion_link eccentric_rod lifting_link union_link valve_spindle; do rods+=(${r}_L ${r}_R); done; job "${rods[@]}" & job chassis_L & job chassis_R frame:new & job boiler:new boiler:front_lamps boiler:chimney boiler:boiler_fittings boiler:compressor_feedpump & job boiler:boiler & job "boiler:Artwork106 heater casings LOD*" "boiler:Artwork106 heater hardware LOD*" & job cab:new cab:cab_shell & job rails:new & wait
    python -c "import json,glob,sys; d=[json.load(open(f)) for f in sorted(glob.glob(sys.argv[1]+'/parts_*.json'))]; r={k:[x for q in d for x in q[k]] for k in ('meshes','fresh')}; json.dump(r,open(sys.argv[1]+'/parts.json','w'),indent=0); print('W13 meshes',len(r['meshes']),'new',len(r['fresh']))" "$(cygpath -m "$2")" ;;
runtime)
    M="$(cygpath -m "$GAME/DerailValley_Data/Managed")"; NET="/c/Program Files/dotnet"; CSC="$(ls -d "$NET/sdk/"*/Roslyn/bincore/csc.dll | sort -V | tail -1)"; refs=(); for f in mscorlib System System.Core UnityModManager/UnityModManager UnityModManager/0Harmony UnityEngine UnityEngine.CoreModule UnityEngine.AudioModule Assembly-CSharp DV.LayeredAudio DV.NAudio DV.Simulation DV.ThingTypes DV.Utils Newtonsoft.Json netstandard; do refs+=("-r:$M/$f.dll"); done; for f in CCL.Importer CCL.Types; do refs+=("-r:$(cygpath -m "$GAME/Mods/DVCustomCarLoader/$f.dll")"); done
    mkdir -p "$1"; src=(); for f in "$HERE"/Runtime/*.cs; do src+=("$(cygpath -m "$f")"); done; "$NET/dotnet.exe" "$(cygpath -m "$CSC")" -nologo -nostdlib -noconfig -target:library -optimize+ -deterministic+ -langversion:9 "-out:$(cygpath -m "$1")/Wardale5ATPaints.dll" "${refs[@]}" "${src[@]}" ;;
build)
    [ -e "$1/Wardale 5AT" ] && { echo "$1 already holds a build"; exit 1; }; mkdir -p "$1"; bash "$0" runtime "$HERE/Runtime/bin" || exit 1; WARDALE_OUT="$(win "$(realpath "$1")")" unity_ WardaleSourceTools.BuildFromCommandLine; code=$?; rm -f "$1/Wardale 5AT/Wardale 5AT" "$1/Wardale 5AT/"*.manifest "$1/Wardale 5AT/native-core-provenance.json"; ls "$1/Wardale 5AT" 2>/dev/null | tr '\n' ' '; exit $code ;;
rehearse)
    # A small project of its own, because the authoring project holds older CCL files and the installed loader refuses those.
    name="${2:-rehearsal}"; R="$WORK/$name"; mkdir -p "$R/Assets/Bin" "$R/Assets/Editor" "$R/Packages"; cp -r "$PROJECT/ProjectSettings" "$R/"; grep -q LocoResourceReceiver "$R/ProjectSettings/TagManager.asset" || sed -i 's/^  tags:.*/  tags:\n  - LocoResourceReceiver/' "$R/ProjectSettings/TagManager.asset"; cp "$GAME/Mods/DVCustomCarLoader/CCL.Types.dll" "$GAME/Mods/DVLangHelper/DVLangHelper.Data.dll" "$R/Assets/Bin/"; cp "$HERE/checks/W13Rehearsal.cs" "$HERE/checks/W13Drive.cs" "$HERE/checks/W13More.cs" "$R/Assets/Editor/"
    grep -v "collab-proxy\|\.ide\.\|test-framework\|\.xr\..*standalone" "$PROJECT/Packages/manifest.json" > "$R/Packages/manifest.json"
    export W13_MOD="$(win "$(realpath "$1")")" W13_REPORT="$(win "$WORK/$name.txt")"; PROJECT="$R"; W13_LOG="$name" unity_ W13Rehearsal.Run; code=$?; cat "$WORK/$name.txt" | cut -c1-${W13_WIDE:-900}; exit $code ;;
*)         sed -n '2,10p' "${BASH_SOURCE[0]}"; exit 1 ;;
esac
