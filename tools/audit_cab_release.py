"""Run the final cab audit against a selected combined release, without editing it."""
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
out = (root / (sys.argv[1] if len(sys.argv)>1 else 'build_out/test21_lights_buzzer')).resolve()
if not out.is_relative_to((root/'build_out').resolve()):
    raise ValueError('Audit target must stay within build_out')
original = root/'tools/audit_cab_materials_bundle.py'
source = original.read_text()
marker = "OUT=ROOT/'build_out/test20_cab_materials'"
if source.count(marker)!=1:
    raise ValueError('Cab audit changed; inspect its output-directory declaration')
# Preserve every geometry, protected-art, texture, material and allowed gameplay
# delta assertion from the cab owner's audit. Only its read-only target changes.
source = source.replace(marker, 'OUT=Path('+repr(str(out))+')')
exec(compile(source,str(original),'exec'),{'__file__':str(original),'__name__':'__main__'})
