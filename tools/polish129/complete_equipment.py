from author_core import *
from pilot_details import cabinet,grips
from interior_details import all_details
from instruments_controls import remaining_grips,cases,pointer_and_lenses
from tender_details import springs,vestibule,louvers
from flush_skins import merge
from exterior_details import details
stage=Stage(R/'build_out/polish129_waterglass_pilot_v3/Wardale 5AT')
for fn in [cabinet,grips,all_details,remaining_grips,cases,pointer_and_lenses,springs,vestibule,louvers,merge,details]:
    fn(stage);print(fn.__name__,len(stage.edits),flush=True)
stage.export('polish129_geometry_integrated_v3')
