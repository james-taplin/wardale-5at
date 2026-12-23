# Export from Blender, copy into PROTO 5AT, run the Unity import check. Usage: bash unity_src/run_check.sh [lines] [blend]
cd "/b/GitHub repo/ccl_5AT"
P="PROTO 5AT"
BLEND="${2:-renders/finish_v1/5AT_running_gear.blend}"
/b/SteamLibrary/steamapps/common/Blender/blender.exe -b "$BLEND" -P blender/export_fbx.py -- "B:/GitHub repo/ccl_5AT/export" 2>&1 | grep -E "EXPORTED|Error|Traceback"
cp unity_src/Editor/*.cs "$P/Assets/5AT/Editor/"
cp export/5AT_loco.fbx export/5AT_tender.fbx "$P/Assets/5AT/Models/"
"/b/Games/Unity 2019.4.40f1/Editor/Unity.exe" -projectPath "B:/GitHub repo/ccl_5AT/PROTO 5AT" -executeMethod Proto5ATImport.Check -logFile "B:/GitHub repo/ccl_5AT/unity_check.log" < /dev/null
echo "unity exit $?"
grep -n "error CS" unity_check.log | head -5
grep -v "^clip\|^materials" unity_import_check.txt | head -${1:-25}
