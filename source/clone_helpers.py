# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Copy verified production helpers into the runnable Wave 65 lexical author."""
import ast
from pathlib import Path
here=Path(__file__).resolve().parent
skin=here.parents[1]/"anatomy-wave64"/"skin-five-layer-r2"/"author.py"
ankle=here.parents[1]/"anatomy-wave59"/"limb-ankle-subtalar-r2"/"author.py"

def items(path):
    source=path.read_text(encoding="utf-8-sig")
    return {node.name:ast.get_source_segment(source,node) for node in ast.parse(source).body if isinstance(node,ast.FunctionDef)}

adapted=items(skin)
gold=items(ankle)
copy_names="""heartbeat package_dir assemble_vibe compile_mesh file_bank preflight run_native_source sha pin
write_text write_json fmt vibe_sections loft_invoke identity_from_10d gpu_busy native read_label
rdf_header sparql_read read_cbor verify_hmc_members mesh_sections reopen_overlay preview_overlay
verify_overlay validate_overlay mesh_surface topology_probe section_bytes""".split()
text="\n\n".join(adapted[name] for name in copy_names)
text=text.replace("anatomy-wave64-","anatomy-wave65-").replace("integument-author","patella-variant-author")
text=text.replace("arrectorPiliRigLimitsRad","accessoryCentreRigLimitsRad").replace("32+3*64+16","32+64+16")
text=text.replace("No cortical bone or donor measurement is represented.","No cortical density measurement is attributed to this illustrative bone.")
text=text.replace("No donor mass is attributed to this teaching patch.","No donor mass is attributed to the illustrative composite.")
text=text.replace("Static smooth muscle attachment.","Static bipartite registration without an actuator.")
text=text.replace("Measured native teaching patch depth","Measured native superior–inferior composite extent")
text=text.replace('delays = (0, 120, 180)', 'delays = (0, 12, 30)')
with (here/"author.py").open("a",encoding="utf-8") as output:
    output.write("\n\n"+text+"\n")
