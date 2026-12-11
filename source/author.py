# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Wave 65 P6 native model. Wave 59 ankle template stages, with Wave 64 split-pass packaging."""
from datetime import datetime, timezone
from hashlib import sha256
from math import cos, pi, sin, sqrt, exp
from pathlib import Path
from struct import unpack_from
from time import sleep
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict, Counter
import io
import json
import os
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SYNTH = Path(r"C:\github\synth\target-prod\debug\synth.exe")
SYNTH_SHA = "8f482ddbda9bf10644d927b88e6f6a25159f6f4ace2f8bcd087a06382a177e04"
JOB = "VAR-BONE-JOINT"
PRODUCER = "w65-p6-adipose-and-patella-variants"
NS = "https://schema.qualiadb.org/medical-atlas#"
ASSET_IRI = "urn:qualia:anatomy:medical-atlas:variant:adult-reference:adult-subcutaneous-adipose-retinacula-cutis-lobules-and-bipartite-patella-saupe-iii-skl2:r2"
SLUG = ASSET_IRI.split(":")[-2]
RUN = os.environ.get("PATELLA_CANDIDATE", "canonical")
WALL = ASSET_IRI + "#occupied-teaching-assembly"
EXTERIOR = ASSET_IRI + "#technical-exterior"
RIGHTS = "Copyright (c) 2026 Timothy Charles Holborn"
LICENSE = "CC BY-NC-ND 4.0"
LICENSE_IRI = "https://creativecommons.org/licenses/by-nc-nd/4.0/"
HEADER = f"# {RIGHTS}\n# {LICENSE} {LICENSE_IRI}\n"
VAULT_FMA = Path(r"C:\github\ontology\biomedical\FMA\fma.q42")
VAULT_UBERON = Path(r"C:\github\ontology\biomedical\uberon\uberon.q42")
NAMED_CAVITY_FRAGMENTS = ("#bipartite-patellar-synchondrosis-cleft", "#retinaculum-cutis-interlobular-cleft")
CAVITIES = [ASSET_IRI + fragment for fragment in NAMED_CAVITY_FRAGMENTS]
TISSUES = ("synchondrosis", "septum_mid")
PLANES = (
    ("coronal-saupe-iii-patella", (0, 0, 1, -0.0006), 0, "Coronal Saupe III patella and occupied synchondrosis"),
    ("axial-patellofemoral-facet", (0, 1, 0, -0.0104), 0, "Axial patellofemoral facets at the synchondrosis"),
    ("sagittal-adipose-septa", (1, 0, 0, -0.00024), 1, "Sagittal retinacular septum within superficial adipose"),
)
SOURCES = (
    ("https://pmc.ncbi.nlm.nih.gov/articles/PMC7016494/", 2019,
     "MRI cohort of 61 bipartite patellae, 59 superolateral. Mean fragment height 14.0 mm (8–34 mm), mean bone separation 2.2 mm (0.6–5.6 mm). Cartilage was one observed interface signal phenotype."),
    ("https://pubmed.ncbi.nlm.nih.gov/19954912/", 2009,
     "MRI of 25 asymptomatic subjects. Mean fragment transverse diameter 12.8 mm, mean axial separation 1.46 mm, overlying articular cartilage intact. This teaching model instantiates the occupied cartilage-positive anatomy."),
    ("https://pmc.ncbi.nlm.nih.gov/articles/PMC7930759/", 2021,
     "Dissection, histology and ultrasound trace superficial fascia to the patella and show subdermal fat lobules encased by superficially branching collagen septa."),
    ("https://pubmed.ncbi.nlm.nih.gov/26796341/", 2016,
     "Comparative adult specimens distinguish subcutaneous knee adipose from the infrapatellar fat pad. This package shows a superficial cutaneous patch."),
)
OVERLAY_INPUTS = (
    ("source.vibe","vibe","authoring/source.vibe"), ("element.n3","n3","semantics/element.n3"),
    ("element.q42","q42","semantics/element.q42"), (f"{SLUG}.q42","q42",f"semantics/{SLUG}.q42"),
    ("element.shacl.ttl","ttl","semantics/element.shacl.ttl"), ("element.shex","shex","semantics/element.shex"),
    ("partonomy-rules.n3","n3","semantics/partonomy-rules.n3"), ("rights/authorship.n3","n3","rights/authorship.n3"),
    ("manifest.q42.yaml","yaml","manifest.q42.yaml"), ("species.md","md","species.md"),
)
# x lateral, y superior, z posterior, all geometrical inputs expressed in millimetres.
# q grows toward the superolateral pole. u runs from superomedial to inferolateral.
PATELLA = {
    "main_body": (
        (-25.9, 0, 0.45, 0, .4), (-25.4, 0, 2.1, -.15, 1.2),
        (-24, -.6, 5.3, -.25, 2.5), (-21, -1.0, 9.1, -.4, 4.3),
        (-17, -.7, 13.1, -.48, 6.0), (-12, .25, 17, -.45, 7.15),
        (-6, 1.2, 20.4, -.28, 8.15), (0, 1.7, 21.5, -.1, 8.65),
        (5, 1.4, 20.3, .1, 8.25), (9, 1.0, 17.2, .12, 7.25),
        (11.2, .6, 14, .05, 6.45), (12.1, .5, 12.2, 0, 5.9),
        (12.45, .46, 10.75, 0, 5.6), (12.645, .44, 10.35, 0, 5.45),
    ),
    "synchondrosis": (
        (12.655,.44,10.35,0,5.45),(12.88,.42,10.26,0,5.41),
        (13.38,.31,10.03,0,5.20),(13.76,.22,9.83,0,5.08),
        (14.20,.16,9.60,0,4.89),(14.645,.1,9.43,0,4.77),
    ),
    "accessory": (
        (14.655,.10,9.43,0,4.77), (15.15,.06,9.40,0,4.76),
        (16.2,-.07,9.15,.08,4.72), (17.65,-.35,8.25,.22,4.56),
        (19.2,-.54,6.84,.16,4.12),(20.45,-.60,5.37,0,3.63),
        (21.4,-.59,3.74,-.25,2.88),(22.08,-.52,2.20,-.37,1.95),
        (22.44,-.47,1.20,-.45,1.1),(22.58,-.45,.50,-.5,.47),
    ),
}

def patella_ring(q, u0, width, z0, height):
    points = []
    for i in range(72):
        angle = 2*pi*i/72
        c, s = cos(angle), sin(angle)
        u = u0 + width*c*(1 + 0.042*cos(3*angle) - 0.024*sin(5*angle))
        # The posterior surface has broad flattened facets with a rounded vertical crest.
        x, y = (q + u)/sqrt(2), (q - u)/sqrt(2)
        if s >= 0:
            z = z0 + height*(s**0.5)*(0.80 + 0.20*exp(-((x-1.8)/3.2)**2) + .07*c)
        else:
            z = z0 + height*s*(.94 + .05*cos(3*angle))
        # Common osseous contact planes incline slightly through anteroposterior depth.
        q_local = q + .10*z
        points.append(((q_local+u)/sqrt(2)/1000, (q_local-u)/sqrt(2)/1000, z/1000))
    return points

FAT_PORTS = (
    ("medial_outer_lobule", -22.0, -13.8, -.3, 6.1, 4.3),
    ("medial_inner_lobule", -12.60, -.66, 1.4, 5.6, 4.0),
    ("lateral_inner_lobule", .66, 11.3, .0, 6.4, 4.6),
    ("lateral_outer_lobule", 12.50, 21.4, -.8, 5.45, 3.8),
)
SEPTA = (("septum_medial",-13.8,-12.6),("septum_mid",-.66,.66),("septum_lateral",11.3,12.5))

def fat_ring(x, y0, ry, rz, lobulation=1.0):
    ring = []
    for i in range(56):
        a = -2*pi*i/56
        c, s = cos(a), sin(a)
        contour = .065*cos(3*a+.06*x)+.052*sin(5*a)
        outline = 1 + lobulation*contour + (1-lobulation)*.035*cos(4*a)
        y = -30.2+y0+ry*c*outline
        z = -14.7+rz*s*outline
        # In X, septa traverse depth obliquely and flare at the superficial/deep ends.
        plane_x = x + .048*(z+14.7) + .043*(y+30.2)
        ring.append((plane_x/1000,y/1000,z/1000))
    return ring

def fat_geometry():
    groups = {}
    for i,(label,x0,x1,y0,ry,rz) in enumerate(FAT_PORTS):
        stations = ((.0,.70),(.08,.86),(.20,.99),(.36,1.11),(.53,1.08),(.70,1.15),(.86,.99),(.95,.85),(1,.70))
        groups[label] = []
        for fraction,scale in stations:
            blend = min(1.0, min(fraction,1-fraction)*6.0)
            x = x0+.012+(x1-x0-.024)*fraction
            if (i == 0 and fraction == 0) or (i == 3 and fraction == 1):
                groups[label].append(fat_ring(x,y0,ry*.58,rz*.63))
            else:
                close_ry = 4.32 if fraction < .5 else 4.50
                groups[label].append(fat_ring(x,.4+(y0-.4)*blend,
                                              close_ry+(ry*scale-close_ry)*blend,
                                              4.85+(rz*scale-4.85)*blend,blend))
    for label,a,b in SEPTA:
        groups[label] = [fat_ring(a+(b-a)*f, .4,4.5*(.98+.02*cos(pi*f)),4.85,0.0)
                         for f in (0,.18,.37,.60,.83,1)]
    return groups

def sections_geometry():
    return {**{part:[patella_ring(*row) for row in data] for part,data in PATELLA.items()},
            **fat_geometry()}

def extraction_geometry(tissue):
    if tissue == "synchondrosis":
        mid = 13.65
        return [patella_ring(mid+(q-mid)*.59, u, width*.72, z, height*.68)
                for q,u,width,z,height in PATELLA[tissue]]
    return [fat_ring(x,.4,3.20,3.48,0.0) for x in (-.44,-.30,-.13,.13,.30,.44)]

DISSECTIONS = {
    "synchondrosis": "central-fibrocartilage-excision",
    "septum_mid": "central-retinacular-septum-excision",
}
SECTION_AREAS_MM2 = {
    "coronal-saupe-iii-patella": (39.09603,16.55133),
    "axial-patellofemoral-facet": (25.01536,9.98008),
    "sagittal-adipose-septa": (66.48624,34.93077),
}
EXTRACTED_VOLUME_MM3 = (83.96655,30.73903)

def rig_invoke():
    names = ["main-body", "accessory", NAMED_CAVITY_FRAGMENTS[0][1:], "subcutaneous-patch",
             NAMED_CAVITY_FRAGMENTS[1][1:]]
    parents = ("", "parent: 0,", "parent: 0,", "parent: 0,", "parent: 3,")
    lengths = (.043,.013,.002,.042,.00132)
    joints = [
        f'''{{iri: "{ASSET_IRI}#{name}", {parent} swing_twist_rad: [0,0,0,0],
          solver_regime: 0, cortical_bmd_mg_cm3: 0, trabecular_bv_tv: 0, bone_length_m: {length},
          segment_mass_kg: 0, epistemic_tier: 6, observation_method: 0, confidence_q8: 170,
          flags: 0, provenance_assertion_idx: 0}}'''
        for name,parent,length in zip(names,parents,lengths)
    ]
    return ('let rigged = capability.invoke("hypermedia.kinetics.compile_skl2_rig", '
            '{source: sealed.asset, joints: [' + ",".join(joints) + ']});')

def overlay_vibe(mode):
    geometry = sections_geometry()
    rows = [HEADER.replace("# ", "// "), 'requires [capability("capability.invoke")];']
    dissection = mode.startswith("excise:")
    if dissection:
        mode = mode.partition(":")[2]
    if mode in TISSUES:
        geometry = {mode:geometry[mode]}
    rows.extend(loft_invoke(part,vibe_sections(rings)) for part,rings in geometry.items())
    entries = {}
    if mode in ("probe","primary"):
        rows.append(assemble_vibe("wall_mesh",geometry.keys()))
    if mode == "probe":
        views = {"wall_mesh":"occupied-entire-model", "patella_in_situ":"occupied-patella",
                 "patella_dissection":"saupe-iii-bone-footprint-exposure",
                 "adipose_in_situ":"occupied-superficial-adipose",
                 "adipose_dissection":"adipose-midseptum-footprint-exposure"}
        rows += [
            assemble_vibe("patella_in_situ", PATELLA.keys()),
            assemble_vibe("patella_dissection", ("main_body","accessory")),
            assemble_vibe("adipose_in_situ",fat_geometry().keys()),
            assemble_vibe("adipose_dissection",[key for key in fat_geometry() if key != "septum_mid"]),
        ]
        views.update({part:part.replace("_","-") for part in geometry})
        for i,(part,key) in enumerate(views.items()):
            rows.append(compile_mesh(f"leaf_{i}",part+".mesh" if part in views and part not in geometry else part,key))
            entries[f"{key}.10d"] = f"leaf_{i}"
    else:
        primary = mode == "primary"
        mesh = "wall_mesh.mesh" if primary else mode
        wall = WALL if primary else CAVITIES[TISSUES.index(mode)]
        lumen = EXTERIOR
        if dissection:
            rows.append(loft_invoke("extracted_core",vibe_sections(extraction_geometry(mode))))
            rows.append('let remaining_tissue = capability.invoke("hypermedia.manifold.boolean_3d", {op: "difference", a: '+mode+', b: extracted_core});')
            rows.append(compile_mesh("extracted_leaf","extracted_core",DISSECTIONS[mode]+"-extracted-tissue"))
            entries[f"dissection/{DISSECTIONS[mode]}-extracted-tissue.10d"] = "extracted_leaf"
            mesh = "remaining_tissue"
            lumen,wall = wall,ASSET_IRI+"#retained-peripheral-"+mode.replace("_","-")
        refinement = ", refinement_bounds: [[0.002,0.001,-0.005],[0.018,0.017,0.005]]" if dissection and mode == "synchondrosis" else ""
        rows.append(f'''let sealed = capability.invoke("hypermedia.manifold.seal_sdf_brick_10d", {{
            mesh: {mesh}, entity_iri: "{ASSET_IRI}", wall_iri: "{wall}", lumen_iri: "{lumen}",
            resolution: {56 if primary else 48}, padding: 0.003, narrow_band_voxels: 4.0{refinement}
        }});''')
        if primary:
            entries["pre-rig-primary.10d"] = "sealed.asset"
            rows.append(rig_invoke())
            entries[f"{SLUG}.10d"] = "rigged.container_10d"
            entries[f"{SLUG}.sdfb"] = "sealed.field"
        else:
            tag = NAMED_CAVITY_FRAGMENTS[TISSUES.index(mode)][1:]
            if dissection:
                tag = DISSECTIONS[mode]
            entries[f"{tag}.10d"] = "sealed.asset"
            entries[f"{tag}.sdfb"] = "sealed.field"
            for i,(key,plane,tissue,_) in enumerate(PLANES):
                if TISSUES[tissue] != mode:
                    continue
                rows.append(f'''let cut_{i} = capability.invoke("hypermedia.manifold.configure_interactive_cutaway", {{
                    source: sealed.asset, plane_abcd: [{",".join(map(fmt,plane))}]
                }});''')
                section_key = key + "-teaching-"+DISSECTIONS[mode] if dissection else key
                entries[f"sections/{section_key}.json"] = f"cut_{i}.descriptor"
    vibe = file_bank(rows,entries)
    preflight(vibe)
    return vibe,entries

def probe():
    folder = package_dir()/"geometry-probe"
    vibe,_ = overlay_vibe("probe")
    export = run_native_source(folder,vibe)
    inspect_probe(export)
    for key in ("occupied-entire-model","occupied-patella","occupied-superficial-adipose",
                "saupe-iii-bone-footprint-exposure","adipose-midseptum-footprint-exposure"):
        out = folder/(key+"-preview")
        if not out.exists():
            native(folder,["preview","--asset",export/f"{key}.10d","--out",out],folder/f"{key}-preview.log",gpu=True)


def heartbeat():
    folder = HERE / RUN
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"heartbeat.txt").write_text(HEADER+datetime.now(timezone.utc).isoformat()+"\n",encoding="utf-8")

def package_dir():
    return HERE/RUN

def assemble_vibe(name, keys):
    parts = ",".join(f'{{key: "{key}", mesh: {key}}}' for key in keys)
    return f'let {name} = capability.invoke("hypermedia.manifold.sweep_assembly_profile", {{title: "{name}", parts: [{parts}]}});'

def compile_mesh(variable, mesh, entity):
    return f'let {variable} = capability.invoke("hypermedia.manifold.compile_10d", {{mesh: {mesh}, entity_iri: "{ASSET_IRI}#{entity}"}});'

def file_bank(rows, entries):
    return "\n".join(rows) + "\nlet mut asset = {files: [\n" + ",\n".join(
        f'{{key: "{key}", resource: {handle}}}' for key,handle in entries.items()
    ) + "\n]};\n"

def preflight(vibe):
    forbidden = r'seal_leaf_assembly_10d|compile_vertebrate_anatomy_10d|import_mesh|fovea_cutter|op\s*:\s*"union"|scale\s*:\s*\[\s*-1'
    if re.search(forbidden,vibe) or re.search(r'anatomy-wave65-[^/"]*\.q42',vibe):
        raise ValueError("Generated Vibe failed native operation and locality preflight")

def run_native_source(folder,vibe):
    write_text(folder/"source.vibe",vibe)
    preflight((folder/"source.vibe").read_text(encoding="utf-8"))
    hmc = folder/"source-leaf.hmc"
    if not hmc.exists():
        native(folder,["produce","--profile","files","--quality-profile","production16",
            "--source",folder/"source.vibe","--out",hmc,"--export-dir",folder/"export"],
            folder/"produce.log")
    return folder/"export"

def sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()

def pin(path, expected=None):
    actual = sha(path)
    if expected and actual != expected:
        raise SystemExit(f"digest mismatch {path}\n expected {expected}\n actual   {actual}")
    return {"path": Path(path).as_posix(), "sha256": actual, "bytes": Path(path).stat().st_size}

def write_text(path, text, overwrite=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        prior = path.read_text(encoding="utf-8")
        if prior != text and not overwrite:
            raise SystemExit(f"refusing to overwrite differing {path}")
        if prior == text:
            return pin(path)
    path.write_text(text, encoding="utf-8", newline="\n")
    return pin(path)

def write_json(path, doc, overwrite=False):
    return write_text(path, json.dumps(doc, indent=2, ensure_ascii=False) + "\n", overwrite=overwrite)

def fmt(value):
    text = f"{value:.9f}".rstrip("0").rstrip(".")
    if text == "-0":
        return "0"
    return text

def vibe_sections(rings):
    rows = []
    for ring_pts in rings:
        body = ",".join("[" + ",".join(fmt(axis) for axis in point) + "]" for point in ring_pts)
        rows.append("[" + body + "]")
    return ",\n".join(rows)

def loft_invoke(name, sections, interpolation="cubic"):
    return f"""let {name} = capability.invoke("hypermedia.manifold.loft", {{
    sections: [
{sections}
    ],
    interpolation: "{interpolation}",
    samples: 2,
    caps: true
}});"""

def identity_from_10d(path):
    data = Path(path).read_bytes()
    if data[:6] != b"10d\0\2\0":
        raise SystemExit(f"not a v2 10d: {path}")
    table, count = unpack_from("<II", data, 56)
    sections = {}
    for j in range(count):
        row = table + 24 * j
        kind = data[row]
        offset, size = unpack_from("<II", data, row + 4)
        sections[kind] = data[offset : offset + size]
    mid = sections.get(15, b"")
    fields = {}
    for j in range(112, len(mid), 48):
        kind = unpack_from("<H", mid, j + 8)[0]
        section = unpack_from("<I", mid, j + 20)[0]
        offset, size = unpack_from("<QQ", mid, j + 28)
        fields.setdefault(kind, []).append(sections.get(section, b"")[offset : offset + size])
    holo = fields.get(0x306, [b""])[0]
    sdfb = fields.get(0x307, [b""])[0]
    cbld = fields.get(0x305, [b""])[0]
    mesh = sections.get(1, b"")
    mesh_vertices = unpack_from("<I", mesh, 4)[0] if len(mesh) >= 12 else 0
    mesh_triangles = unpack_from("<I", mesh, 8)[0] if len(mesh) >= 12 else 0
    blob = data
    return {
        "sha256": sha256(data).hexdigest(),
        "archetype_entity_id": mid[16:32].hex() if len(mid) >= 32 else None,
        "bytes": len(data),
        "typed": {f"0x{kind:03x}": len(payloads) for kind, payloads in sorted(fields.items())},
        "section_types": {f"0x{kind:02x}": len(payload) for kind, payload in sorted(sections.items())},
        "has_sdfb": 0x307 in fields or 24 in sections,
        "has_holo": 0x306 in fields and holo[:4] == b"HOLO",
        "has_cbld": 0x305 in fields,
        "has_aref": 0x301 in fields,
        "has_iovr": 0x302 in fields,
        "has_inst": 0x303 in fields,
        "has_skl2": 0x10 in sections,
        "holo_magic": holo[:4].decode("ascii", errors="replace") if holo else None,
        "sdfb_magic": sdfb[:4].decode("ascii", errors="replace") if sdfb else (
            sections.get(24, b"")[:4].decode("ascii", errors="replace") if 24 in sections else None
        ),
        "cbld_magic": cbld[:4].decode("ascii", errors="replace") if cbld else None,
        "inline_mesh": 1 in sections,
        "mesh_vertex_count": mesh_vertices,
        "mesh_triangle_count": mesh_triangles,
    }

def gpu_busy(text):
    lowered = (text or "").lower()
    return any(
        token in lowered
        for token in (
            "gpu busy",
            "gpu is busy",
            "device busy",
            "resource busy",
            "slot busy",
            "in use by another",
            "vk_error_device_lost",
            "vk_not_ready",
            "failed to create device",
            "queue is busy",
        )
    )

def native(cwd, args, log=None, timeout=3600, check=True, gpu=False):
    heartbeat()
    if sha(SYNTH) != SYNTH_SHA:
        raise SystemExit("synth.exe digest is not 0.0.41.21")
    env = os.environ.copy()
    env["SYNTH_INPUT_ROOT"] = r"C:\github"
    env["SYNTH_OUTPUT_ROOT"] = str(HERE)
    command = [str(SYNTH), *map(str, args)]
    delays = (0, 12, 30) if gpu else (0,)
    last = None
    for attempt, delay in enumerate(delays):
        heartbeat()
        if delay:
            sleep(delay)
        if log is None:
            result = subprocess.run(
                command, cwd=cwd, env=env, timeout=timeout, capture_output=True, encoding="utf-8"
            )
            text = (result.stdout or "") + "\n" + (result.stderr or "")
        else:
            log.parent.mkdir(parents=True, exist_ok=True)
            mode = "wb" if attempt == 0 else "ab"
            with log.open(mode) as handle:
                if attempt:
                    handle.write(f"\n--- GPU retry after {delay}s ---\n".encode("utf-8"))
                result = subprocess.run(
                    command, cwd=cwd, env=env, timeout=timeout, stdout=handle, stderr=subprocess.STDOUT
                )
            text = log.read_text(encoding="utf-8", errors="replace") if result.returncode else ""
        last = result
        if result.returncode == 0:
            return result
        if not gpu or not gpu_busy(text) or attempt == len(delays) - 1:
            if check:
                raise subprocess.CalledProcessError(result.returncode, command, output=text)
            return result
    return last

def read_label(vault, iri, label):
    query = ("SELECT ?p ?label WHERE { "
             f"<{iri}> ?p ?label }}")
    result = native(HERE,["sparql","--vault",vault,"--query",query,"--format","json","--limit",180])
    bindings = json.loads(result.stdout).get("bindings",[])
    labels = [str(row["?label"]).removesuffix("@en") for row in bindings
              if str(row.get("?p","")).endswith(("#label","preferred_name","hasExactSynonym"))]
    if label.casefold() not in {x.casefold() for x in labels}:
        raise ValueError(f"Missing {label} at {iri}: {labels}")
    return {"vault":pin(vault),"iri":iri,"requiredLabel":label,"returnedLabels":labels}

def rdf_header():
    return HEADER + f"""@prefix a: <{NS}> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix fma: <http://purl.org/sig/ont/fma/> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
"""

def sparql_read(folder,vault,query):
    native_result = native(folder,["sparql","--vault",vault,"--query",query,"--format","json","--limit",1000])
    result = json.loads(native_result.stdout)
    return result.get("bindings",[])

def read_cbor(stream):
    # QBDL v1 writes a definite-length CBOR footer.
    def take(count):
        data = stream.read(count)
        if len(data) != count:
            raise ValueError("Truncated CBOR footer")
        return data

    header = take(1)[0]
    kind, extra = divmod(header, 32)
    if extra >= 28:
        raise ValueError("Unsupported CBOR header")
    value = extra if extra < 24 else int.from_bytes(take(1 << (extra - 24)), "big")
    if kind == 0:
        return value
    if kind == 1:
        return -1 - value
    if kind == 2:
        return take(value)
    if kind == 3:
        return take(value).decode("utf-8")
    if kind == 4:
        return [read_cbor(stream) for _ in range(value)]
    if kind == 5:
        return {read_cbor(stream): read_cbor(stream) for _ in range(value)}
    if kind == 7 and extra in (20, 21, 22):
        return {20: False, 21: True, 22: None}[extra]
    raise ValueError("Unsupported CBOR type in package index")

def verify_hmc_members(bundle, export, names):
    """Verify native bundle contents against their indexed and exported bytes."""
    verified = {}
    with bundle.open("rb") as stream:
        header = stream.read(64)
        version, flags, count, start, size, total = unpack_from("<HHIQQQ", header, 4)
        if header[:4] != b"QBDL" or version != 1 or total != bundle.stat().st_size or start+size != total:
            raise RuntimeError(f"Invalid QBDL bundle structure: {bundle}")
        stream.seek(start)
        index = io.BytesIO(stream.read(size))
        rows = read_cbor(index)
        entries = {row["key"]:row for row in rows}
        if count != len(entries) or index.tell() != size:
            raise RuntimeError(f"Invalid QBDL member index: {bundle}")
        for name in names:
            key = "outputs/" + name
            row = entries[key]
            offset,length = row["offset"],row["length"]
            if offset < 64 or offset%(4096 if flags & 1 else 64) or offset+length > start:
                raise RuntimeError(f"Invalid QBDL member extent: {key}")
            stream.seek(offset)
            data = stream.read(length)
            digest = sha256(data).hexdigest()
            if digest != bytes(row["sha256"]).hex() or digest != sha(export/name):
                raise RuntimeError(f"QBDL member digest mismatch: {key}")
            verified[key] = digest
    return verified

def mesh_sections(path):
    """Read canonical quantized vertices and the native index buffer."""
    data = path.read_bytes()
    table, count = unpack_from("<II",data,56)
    start, length = next(
        unpack_from("<II", data, table+24*i+4) for i in range(count)
        if data[table+24*i] == 1
    )
    mesh = data[start:start+length]
    flags, verts, tris = unpack_from("<H2xII",mesh,0)
    positions = [unpack_from("<3H",mesh,40+6*i) for i in range(verts)]
    face_format = "<3H" if flags & 1 else "<3I"
    width = 6 if flags & 1 else 12
    faces = [unpack_from(face_format,mesh,40+6*verts+width*j) for j in range(tris)]
    mins = unpack_from("<3f",mesh,12)
    maxs = unpack_from("<3f",mesh,24)
    return positions, faces, mins, maxs

def reopen_overlay():
    heartbeat()
    folder = package_dir()
    hmc = folder / f"{SLUG}.hmc"
    strict = folder / "strict" / f"{SLUG}.hmc"
    export = folder / "strict" / "export"
    present = folder / "strict" / f"{SLUG}.html"
    strict.parent.mkdir(exist_ok=True)
    if not strict.exists():
        if export.exists() or present.exists():
            raise SystemExit(f"create-only refuse {strict} or {export} or {present}")
        native(
            folder,
            ["produce", "--reopen", hmc, "--out", strict, "--export-dir", export, "--present", present],
            folder / f"{RUN}-reopen.log",
            timeout=1800,
            gpu=True,
        )
    return sha(hmc) == sha(strict), strict

def preview_overlay():
    heartbeat()
    folder = package_dir()
    out = folder / "preview"
    leaf = folder / "export" / f"{SLUG}.10d"
    if out.exists():
        return out
    native(
        folder,
        [
            "preview",
            "--asset",
            leaf,
            "--out",
            out,
            "--hmc",
            folder / f"{SLUG}.hmc",
            "--asset-key",
            f"outputs/{SLUG}.10d",
        ],
        folder / f"{RUN}-preview.log",
        timeout=900,
        gpu=True,
    )
    return out

def verify_overlay():
    folder = package_dir()
    log = folder / f"{RUN}-verify.log"
    native(folder, ["verify-outputs", folder / "export"], log, timeout=180, check=False)
    return log

def validate_overlay(leaf):
    folder=package_dir()
    _,_,lower,upper=mesh_sections(leaf)
    extent=upper[1]-lower[1]
    data,shapes=folder/"element.n3",folder/"element.shacl.ttl"
    manifest=folder/"manifest.q42.yaml"
    strata=dict(re.findall(r"^  (L[0-6]): (.+)$",manifest.read_text(encoding="utf-8"),re.M))
    leaf_ref={"source_id":ASSET_IRI,"kind":"q42_assertion"}
    rig=section_bytes(leaf,0x10)
    joints=unpack_from("<H",rig,8)[0]
    def unknown(name,reason,unit):
        return {"name":name,"value":{"status":"unknown","reason":reason},
                "qudt_unit":f"http://qudt.org/vocab/unit/{unit}","claim_basis":"Unknown"}
    fields=[
        {"name":"height_or_length_m","value":extent,"qudt_unit":"http://qudt.org/vocab/unit/M",
         "claim_basis":"Derived","references":[leaf_ref]},
        unknown("body_mass_kg","No donor mass is attributed to the illustrative composite.","KiloGM"),
        unknown("cortical_bmd_g_cm3","No cortical density measurement is attributed to this illustrative bone.","GM-PER-CentiM3"),
        {"name":"kinematic_solver_regime","value":{"encoded":0,"joints":joints},
         "claim_basis":"Derived","references":[leaf_ref]},
        {"name":"joint_swing_twist_limits","value":{"accessoryCentreRigLimitsRad":list(unpack_from("<4f",rig,32+64+16)),
         "scope":"Static modeled registration and teaching limits"},"qudt_unit":"http://qudt.org/vocab/unit/RAD",
         "claim_basis":"ModelAssumption","references":[leaf_ref]},
        {"name":"musculotendon_actuation_pathways","value":{"status":"inapplicable","reason":"Static bipartite registration without an actuator.",
         "encodedPathways":unpack_from("<H",rig,14)[0]},"claim_basis":"Described","references":[leaf_ref]},
        {"name":"multiscale_strata_l0_l6","value":strata,"claim_basis":"Derived","references":[leaf_ref]},
    ]
    ledger=folder/"model-parameter-ledger.json"
    write_json(ledger,{"copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,
                       "subjectClass":"HumanAnatomy","heightScope":"Measured native superior–inferior composite extent",
                       "bindings":[pin(p) for p in (leaf,data,shapes,manifest)],"fields":fields})
    arguments={"subject_class":"HumanAnatomy","asset_10d_path":str(leaf),"fields":fields,
               "data_ttl":data.read_text(encoding="utf-8"),"shapes_ttl":shapes.read_text(encoding="utf-8")}
    messages=[
        {"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"patella-variant-author","version":"1"}}},
        {"jsonrpc":"2.0","method":"notifications/initialized"},
        {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"synth_validate_model","arguments":arguments}},
    ]
    pin(SYNTH,SYNTH_SHA)
    env=dict(os.environ,SYNTH_INPUT_ROOT=r"C:\github",SYNTH_OUTPUT_ROOT=str(HERE))
    result=subprocess.run([str(SYNTH),"mcp"],cwd=HERE,env=env,input="\n".join(map(json.dumps,messages))+"\n",
                          capture_output=True,encoding="utf-8",timeout=180,check=True)
    row=next(item for line in result.stdout.splitlines() if line.startswith("{")
             if (item:=json.loads(line)).get("id")==2)
    response=row["result"]
    content=response.get("structuredContent") or json.loads(response["content"][0]["text"])
    receipt=folder/"native-model-validation.json"
    write_json(receipt,{"copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,
                        "parameterLedger":pin(ledger),"nativeValidation":content})
    assert content["status"]=="pass" and content["populated_required"]==7 and content["shacl_extension_validation"]["conforms"],content["qudt_and_citation_violations"]
    return receipt

def mesh_surface(path):
    quantized,faces,lo,hi = mesh_sections(path)
    points = [tuple(a+(b-a)*q/65535 for q,a,b in zip(p,lo,hi)) for p in quantized]
    return [tuple(points[i] for i in tri) for tri in faces]

def topology_probe(path, expected_negative=0, expected_positive=1):
    vertices,faces,lo,hi = mesh_sections(path)
    counts = Counter()
    signs = Counter()
    adjacent = defaultdict(set)
    degenerate = 0
    for f in faces:
        triangle = [vertices[i] for i in f]
        if len(set(triangle))<3:
            degenerate += 1
            continue
        for a,b in zip(triangle,triangle[1:]+triangle[:1]):
            edge = tuple(sorted((a,b)))
            counts[edge] += 1
            signs[edge] += 1 if a<b else -1
            adjacent[a].add(b)
            adjacent[b].add(a)
    unseen = set(adjacent)
    components = []
    lookup = {}
    while unseen:
        root = unseen.pop()
        stack = [root]
        component = [root]
        index = len(components)
        lookup[root] = index
        while stack:
            point=stack.pop()
            fresh = adjacent[point]&unseen
            stack.extend(fresh)
            component.extend(fresh)
            lookup.update((p,index) for p in fresh)
            unseen.difference_update(fresh)
        bounds = [[lo[a]+(hi[a]-lo[a])*func(q[a] for q in component)/65535 for a in range(3)]
                  for func in (min,max)]
        components.append({"vertices":len(component),"boundsM":bounds,"signedVolumeMm3":0.0,
                           "openEdges":0,"nonmanifoldEdges":0,"windingDefects":0})
    for (a,b),count in counts.items():
        comp = components[lookup[a]]
        comp["openEdges"] += count==1
        comp["nonmanifoldEdges"] += count>2
        comp["windingDefects"] += signs[(a,b)]!=0
    for a,b,c in mesh_surface(path):
        q = tuple(round((v-u)*65535/(w-u)) for v,u,w in zip(a,lo,hi))
        cross = (b[1]*c[2]-b[2]*c[1], b[2]*c[0]-b[0]*c[2], b[0]*c[1]-b[1]*c[0])
        components[lookup[q]]["signedVolumeMm3"] += 1e9*sum(x*y for x,y in zip(a,cross))/6
    negative = sum(c["signedVolumeMm3"]<0 for c in components)
    strict = len(components)==expected_positive+expected_negative and negative==expected_negative and degenerate==0 and all(
        not(c["openEdges"] or c["nonmanifoldEdges"] or c["windingDefects"]) for c in components)
    return {"triangles":len(faces),"degenerateTriangles":degenerate,"components":components,
            "negativeComponents":negative,"pass":strict}

def section_bytes(path, want):
    data = path.read_bytes()
    table,count = unpack_from("<II",data,56)
    for i in range(count):
        row = table+24*i
        if data[row]==want:
            pos,size=unpack_from("<II",data,row+4)
            return data[pos:pos+size]
    raise ValueError(f"Missing 10D section {want}")

# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/

PREVIOUS_SOURCE = Path(r"C:\github\synth\production\anatomy-wave17\variants\right-bipartite-patella\r2\semantics\assembly.n3")
REFERENCES = (
    (VAULT_FMA,"http://purl.org/sig/ont/fma/fma24486","Right patella"),
    (VAULT_UBERON,"http://purl.obolibrary.org/obo/UBERON_0002446","patella"),
    (VAULT_FMA,"http://purl.org/sig/ont/fma/fma74315","Subcutaneous adipose tissue"),
    (VAULT_UBERON,"http://purl.obolibrary.org/obo/UBERON_0002190","subcutaneous adipose tissue"),
)
FRAME = "Adult right local frame in metres, X lateral, Y superior, Z posterior"
SCOPE = ("Population-informed adult teaching anatomy. The adipose patch is a regional inset shown anterior and distal "
         "to the patella in one frame, with illustrative crop boundaries and no donor-specific geometry.")
FUNCTIONAL_SCOPE = "The SKL2 registers a static main body and accessory centre. It has zero excursion and no clinical mechanical parameter claims."

def confirm_identity():
    pin(SYNTH,SYNTH_SHA)
    return [read_label(*row) for row in REFERENCES]

def companion_key(key, i):
    return key + "-teaching-" + DISSECTIONS[TISSUES[i]]

def overlay_n3():
    r = ASSET_IRI
    iri = lambda key:f"<{r}#{key}>"
    rows = [rdf_header(), "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
            "@prefix prov: <http://www.w3.org/ns/prov#> .",
            f'<{r}> a a:HumanAnatomy ; a:atlasJob "{JOB}" ; a:laterality "right" ;'
            f' a:coordinateFrame "{FRAME}" ; a:claimScope "{SCOPE}" ; a:rigScope "{FUNCTIONAL_SCOPE}" ;'
            f' a:hasNamedInterface <{CAVITIES[0]}>, <{CAVITIES[1]}> ;'
            f' dct:rights "{RIGHTS}" ; dct:license <{LICENSE_IRI}> .',
            f'{iri("main-body")} a a:PatellarOssifiedBody ; a:partOf <{r}> ;'
            f' skos:closeMatch <{REFERENCES[0][1]}>, <{REFERENCES[1][1]}> ;'
            f' a:memberKey "outputs/dissection/main-body.10d" ; a:showsPosteriorArticularFacets true .',
            f'{iri("accessory")} a a:AccessoryPatellarOssification ; a:partOf <{r}> ;'
            f' a:classification "Saupe type III" ; a:location "superolateral quadrant" ;'
            f' a:memberKey "outputs/dissection/accessory.10d" .',
            f'{iri("subcutaneous-patch")} a a:SubcutaneousAdiposeInset ; a:partOf <{r}> ;'
            f' skos:closeMatch <{REFERENCES[2][1]}>, <{REFERENCES[3][1]}> ;'
            f' a:anatomicalLayer "Superficial subcutaneous fat external to the knee joint" ;'
            f' a:memberKey "outputs/dissection/occupied-superficial-adipose.10d" .',
            f'<{CAVITIES[0]}> a a:FibrocartilaginousSynchondrosis ; a:partOf <{r}> ;'
            f' rdfs:label "Tissue-filled bipartite patellar synchondrosis" ; a:occupancy "fibrocartilage" ;'
            f' a:contactTissue {iri("main-body")}, {iri("accessory")} ; a:physiologicalOpenLumen false ;'
            f' a:nominalModelThicknessM 0.002 ; a:memberKey "outputs/dissection/synchondrosis.10d" .',
            f'<{CAVITIES[1]}> a a:RetinaculaCutisInterlobularInterface ; a:partOf {iri("subcutaneous-patch")} ;'
            f' rdfs:label "Collagen-filled retinaculum cutis interlobular interface" ; a:occupancy "fibrous septal tissue" ;'
            f' a:contactTissue {iri("medial-inner-lobule")}, {iri("lateral-inner-lobule")} ;'
            f' a:physiologicalOpenLumen false ; a:nominalModelThicknessM 0.00132 ;'
            f' a:memberKey "outputs/dissection/septum-mid.10d" .']
    for key,*_ in FAT_PORTS:
        key = key.replace("_","-")
        rows.append(f'{iri(key)} a a:SubcutaneousAdiposeLobule ; a:partOf {iri("subcutaneous-patch")} ; '
                    f'a:memberKey "outputs/dissection/{key}.10d" .')
    for key in ("septum-medial","septum-lateral"):
        rows.append(f'{iri(key)} a a:RetinaculumCutisSeptum ; a:partOf {iri("subcutaneous-patch")} ; '
                    f'a:memberKey "outputs/dissection/{key}.10d" .')
    for slot,(url,year,claim) in enumerate(SOURCES):
        applies = iri("accessory") if slot < 2 else iri("subcutaneous-patch")
        rows.append(f'{applies} prov:wasDerivedFrom <{url}> . <{url}> dct:date "{year}" ; a:evidenceScope "{claim}" .')
    for key,plane,i,label in PLANES:
        teaching = companion_key(key,i)
        vec = ",".join(map(fmt,plane))
        stem = NAMED_CAVITY_FRAGMENTS[i][1:]
        filled_area,excision_area=SECTION_AREAS_MM2[key]
        rows += [
            f'{iri("section-"+key)} a a:IntactTissueSection ; a:sectionKey "{key}" ;'
            f' a:displayLabel "{label}" ; a:plane "{vec}" ; a:angleDegrees 0 ;'
            f' a:planeOffsetM {fmt(plane[3])} ; a:sectionTissue <{CAVITIES[i]}> ;'
            f' a:teachingCompanion {iri("section-"+teaching)} ; a:sectionTarget <{CAVITIES[i]}> ;'
            f' a:descriptorKey "outputs/sections/{key}.json" ; a:sourceKey "outputs/{stem}.10d" .',
            f'{iri("section-"+teaching)} a a:TeachingExcisionSection ; a:sectionKey "{teaching}" ;'
            f' a:displayLabel "{label}, limited central tissue excision" ; a:plane "{vec}" ;'
            f' a:angleDegrees 0 ; a:planeOffsetM {fmt(plane[3])} ; a:sectionTarget <{CAVITIES[i]}> ;'
            f' a:sectionLumen <{CAVITIES[i]}> ; a:intactSection {iri("section-"+key)} ;'
            f' a:extractedTissueMemberKey "outputs/dissection/{DISSECTIONS[TISSUES[i]]}-extracted-tissue.10d" ;'
            f' a:intactSectionAreaMm2 {filled_area} ; a:excisionSectionAreaMm2 {excision_area} ;'
            f' a:extractedTissueVolumeMm3 {EXTRACTED_VOLUME_MM3[i]} ;'
            f' a:apertureCause "Limited central removal from the parent occupied tissue, leaving its original periphery in frame" ;'
            f' a:physiologicalOpenLumen false ; a:descriptorKey "outputs/sections/{teaching}.json" ;'
            f' a:sourceKey "outputs/{DISSECTIONS[TISSUES[i]]}.10d" .',
        ]
    return "\n".join(rows)+"\n"

def overlay_shacl():
    rows = [rdf_header(),"@prefix sh: <http://www.w3.org/ns/shacl#> .",
            f'a:PackageShape a sh:NodeShape ; sh:targetNode <{ASSET_IRI}> ; sh:property a:Interfaces .',
            'a:Interfaces sh:path a:hasNamedInterface ; sh:minCount 2 ; sh:maxCount 2 ; sh:nodeKind sh:IRI .']
    for i,iri in enumerate(CAVITIES):
        rows.extend([f'a:InterfaceShape{i} a sh:NodeShape ; sh:targetNode <{iri}> ; sh:property a:Occupied{i}, a:Contact{i} .',
                     f'a:Occupied{i} sh:path a:physiologicalOpenLumen ; sh:hasValue false .',
                     f'a:Contact{i} sh:path a:contactTissue ; sh:minCount 2 ; sh:maxCount 2 ; sh:nodeKind sh:IRI .'])
    for i,(key,*_) in enumerate(PLANES):
        rows.extend([f'a:SectionShape{i} a sh:NodeShape ; sh:targetNode <{ASSET_IRI}#section-{key}> ; sh:property a:Tissue{i}, a:Companion{i} .',
                     f'a:Tissue{i} sh:path a:sectionTissue ; sh:minCount 1 ; sh:nodeKind sh:IRI .',
                     f'a:Companion{i} sh:path a:teachingCompanion ; sh:minCount 1 ; sh:nodeKind sh:IRI .'])
    return "\n".join(rows)+"\n"

def overlay_shex():
    return HEADER+f"""PREFIX a: <{NS}>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
<Interface> {{ a:occupancy xsd:string ; a:physiologicalOpenLumen [false] ; a:contactTissue IRI {{2}} }}
<Intact> {{ a:sectionKey xsd:string ; a:sectionTissue @<Interface> ; a:teachingCompanion @<Excised> ; a:plane xsd:string }}
<Excised> {{ a:sectionKey xsd:string ; a:physiologicalOpenLumen [false] ; a:sectionLumen @<Interface> ; a:intactSection @<Intact> ; a:plane xsd:string }}
"""

def overlay_rules():
    return rdf_header()+"""@prefix log: <http://www.w3.org/2000/10/swap/log#> .
{ ?leaf a:partOf ?parent . ?parent a:partOf ?asset . } => { ?leaf a:partOf ?asset . } .
{ ?cut a:intactSection ?intact . ?intact a:sectionTissue ?tissue . } => { ?cut a:excisionTarget ?tissue . } .
{ ?tissue a:contactTissue ?left, ?right . ?tissue a:physiologicalOpenLumen false . } => { ?tissue a:modeledTissueInterface true . } .
"""

def overlay_authorship():
    return rdf_header()+f"""<{ASSET_IRI}> dct:creator <https://www.linkedin.com/in/ubiquitous/> ;
    dct:rights "{RIGHTS}" ; dct:license <{LICENSE_IRI}> ;
    a:humanRightsBasis "UDHR Article 27(2) and ICESCR Article 15(1)(c). Moral and material interests of the author." .
"""

def overlay_manifest():
    sections = []
    for key,plane,i,label in PLANES:
        stem = NAMED_CAVITY_FRAGMENTS[i][1:]
        tag = DISSECTIONS[TISSUES[i]]
        filled_area,excision_area=SECTION_AREAS_MM2[key]
        sections.extend([
            f"  - key: {key}", f"    displayLabel: {label}",f"    plane: [{','.join(map(fmt,plane))}]",
            f"    planeOffsetM: {fmt(plane[3])}", "    angleDegrees: 0",
            f'    tissuePick: "{CAVITIES[i]}"', f"    source: outputs/{stem}.10d",
            f"    descriptor: outputs/sections/{key}.json",
            f"    teachingCompanion: {companion_key(key,i)}",
            f"    teachingSource: outputs/{tag}.10d",
            f"    teachingDescriptor: outputs/sections/{companion_key(key,i)}.json",
            f"    extractedTissue: outputs/dissection/{tag}-extracted-tissue.10d",
            f"    measuredIntactAreaMm2: {filled_area}",
            f"    measuredExcisionAreaMm2: {excision_area}",
            f"    measuredExtractedVolumeMm3: {EXTRACTED_VOLUME_MM3[i]}",
            "    dissection: Limited extraction of the same central tissue with pre-existing peripheral tissue retained",
            "    physiologicalOpenLumen: false",
        ])
    return HEADER+f"""schema: yaml-ld-q42/v2
assetId: "{ASSET_IRI}"
asset_id: "{ASSET_IRI}"
jobId: {JOB}
type: HumanAnatomy
status: engineering-candidate
qualityProfile: production16
frame:
  unit: metre
  axes: [lateral, superior, posterior]
  laterality: right
  scope: {SCOPE}
asset:
  geometry: {SLUG}.10d
  field: {SLUG}.sdfb
  semantics: semantics/element.q42
hmc:
  geometry: outputs/{SLUG}.10d
  field: outputs/{SLUG}.sdfb
  semanticVault: outputs/semantics/{SLUG}.q42
  sections: outputs/sections
  evidence: outputs/dissection
sections:
{chr(10).join(sections)}
strata:
  L0: Native signed distance in one coherent local reference frame
  L1: Static SKL2 main body and accessory centre anchors
  L2: Closed connective tissue partition envelopes and exposed teaching cuts
  L3: Outside geometric scope
  L4: Osseous and fibrocartilage volumes with superficial adipose lobules and fibrous septa
  L5: Outside local anatomy scope
  L6: L6QuantumPhysics
  L6QuantumPhysics: Outside geometric scope
rights:
  copyright: {RIGHTS}
  license: {LICENSE}
  licenseIri: {LICENSE_IRI}
"""

def overlay_species():
    cites = "\n".join(f"- {claim} [{year} primary study]({url})" for url,year,claim in SOURCES)
    return HEADER+f"""
# Adult right Saupe III bipartite patella and superficial adipose inset

{SCOPE} The lateral-superior ossification centre has a rounded peripheral rim and opposed osseous surfaces. The physical resampling clearance is 10 µm at each matched osseous cap and 12 µm across lobule–septum boundaries. These are numerical separations below the nominal field pitch. The bridge between ossification centres occupies the modeled interval with fibrocartilage. The posterior surface curves through the facet crest. The superficial adipose inset shows four asymmetric lobules and three retinacular septa. This analytical patch omits full dermal and deep fascial layers and does not claim donor histometry.

The three exact intact planes pick physical interface tissue. Each corresponding limited central excision shows a bounded teaching aperture in the same native frame. The excision subtracts an actual portion of the modeled occupied cartilage or septum, and uses the unchanged outer surface and native section reconstruction. Complete footprint-exposure views show what the surface looks like when the full interface solid is removed.

{FUNCTIONAL_SCOPE}

{cites}
"""

def prepare_overlay(ontology):
    folder = package_dir()
    docs = {"source.vibe":overlay_vibe("probe")[0],"element.n3":overlay_n3(),
            "element.shacl.ttl":overlay_shacl(),"element.shex":overlay_shex(),
            "partonomy-rules.n3":overlay_rules(),"authorship.n3":overlay_authorship(),
            "rights/authorship.n3":overlay_authorship(),"manifest.q42.yaml":overlay_manifest(),
            "species.md":overlay_species()}
    for key,value in docs.items():
        write_text(folder/key,value)
    write_json(folder/"source-register.json", licensed(
        pinnedExecutable=pin(SYNTH,SYNTH_SHA), ontologyReadback=ontology,
        earlierAtlasReference=pin(PREVIOUS_SOURCE),
        evidence=[{"uri":u,"year":year,"evidenceScope":claim} for u,year,claim in SOURCES]))
    def pred(token):
        return f"<{NS}{token}>"
    query = (f"SELECT ?section ?key ?target ?plane WHERE {{ ?section {pred('sectionKey')} ?key . "
             f"?section {pred('sectionTarget')} ?target . ?section {pred('plane')} ?plane . }}")
    rows = []
    expected = {(name, CAVITIES[i], ",".join(map(fmt,plane))) for key,plane,i,_ in PLANES
                for name in (key,companion_key(key,i))}
    for name in ("element",SLUG):
        vault = folder/f"{name}.q42"
        if not vault.exists():
            native(folder,["compile","--source",folder/"element.n3","--out",vault,"--format","n3"],
                   folder/f"{name}-compile.log")
        sections = sparql_read(folder,vault,query)
        bound = {(r["?key"],r["?target"].strip("<>"),r["?plane"]) for r in sections}
        assert bound == expected, (bound,expected)
        triples = sparql_read(folder,vault,"SELECT ?s ?p ?o WHERE { ?s ?p ?o }")
        rows.append({"vault":pin(vault),"sections":sections,"triples":sorted(json.dumps(r,sort_keys=True) for r in triples)})
    assert rows[0]["triples"] == rows[1]["triples"]
    write_json(folder/"semantic-parity.json",licensed(
        parity=True,namedSectionQuery=query,tripleCount=len(rows[0]["triples"]),graphs=rows))

def licensed(**payload):
    return {"copyright":RIGHTS,"license":LICENSE,"licenseIri":LICENSE_IRI,**payload}

def pass_dir(folder, mode):
    return folder/"section-sources"/mode.replace(":","-")

def produce_overlay():
    folder=package_dir()
    export=folder/"export"
    leaf,field=export/f"{SLUG}.10d",export/f"{SLUG}.sdfb"
    hmc=folder/f"{SLUG}.hmc"
    if hmc.exists():
        return identity_from_10d(leaf),leaf,field,hmc
    inputs = [(filename,kind,key,folder/filename) for filename,kind,key in OVERLAY_INPUTS]
    def add_outputs(mode):
        vibe,entries=overlay_vibe(mode)
        source=pass_dir(folder,mode) if mode!="probe" else folder/"geometry-probe"
        stage=run_native_source(source,vibe)
        output_rows = []
        for key in entries:
            addressed = f"dissection/{key}" if mode=="probe" else key
            output_rows.append((f"native/{addressed}",Path(key).suffix[1:],addressed,stage/key))
        member=f"authoring/{mode.replace(':','-')}.vibe"
        output_rows.append((member,"vibe",member,source/"source.vibe"))
        return output_rows
    modes=("primary",*TISSUES,*("excise:"+name for name in TISSUES),"probe")
    with ThreadPoolExecutor(max_workers=4) as pool:
        for stage in pool.map(add_outputs,modes):
            inputs.extend(stage)
    rows = [f'{{key: "{key}", kind: "{kind}", input: "{handle}"}}' for handle,kind,key,_ in inputs]
    pack=folder/"repack.vibe"
    write_text(pack,HEADER.replace("# ","// ")+"let mut asset = {files: [\n"+",\n".join(rows)+"\n]};\n")
    preflight(pack.read_text(encoding="utf-8"))
    args=["produce","--profile","files","--quality-profile","production16","--source",pack,
          "--out",hmc,"--export-dir",export,"--present",folder/f"{SLUG}.html"]
    for handle,kind,_,source in inputs:
        args += ["--input",handle,kind,source]
    native(folder,args,folder/"repack.log",gpu=True)
    return identity_from_10d(leaf),leaf,field,hmc
# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/

def normalize_plane(raw):
    scale = sqrt(sum(component*component for component in raw[:3]))
    return tuple(component/scale for component in raw)

def triangle_area_mm2(face):
    a,b,c = face
    ab = tuple(b[i]-a[i] for i in range(3))
    ac = tuple(c[i]-a[i] for i in range(3))
    cross = [ab[i]*ac[j]-ab[j]*ac[i] for i,j in ((0,1),(1,2),(2,0))]
    return 5e5*sqrt(sum(component*component for component in cross))

def contact_cap(source, plane, station_mm):
    return [face for face in source
            if all(abs(sum(p[i]*plane[i] for i in range(3))*1000-station_mm)<.002 for p in face)]

def contact_proof(export):
    folder=export/"dissection"
    pairs = (
        ("main-body",12.645,"synchondrosis",12.655,(1/sqrt(2),1/sqrt(2),-.10)),
        ("synchondrosis",14.645,"accessory",14.655,(1/sqrt(2),1/sqrt(2),-.10)),
        ("medial-inner-lobule",-.672+.048*14.7+.043*30.2,
         "septum-mid",-.66+.048*14.7+.043*30.2,(1,-.043,-.048)),
        ("septum-mid",.66+.048*14.7+.043*30.2,
         "lateral-inner-lobule",.672+.048*14.7+.043*30.2,(1,-.043,-.048)),
    )
    proof = []
    for a,station_a,b,station_b,normal in pairs:
        files = [folder/f"{name}.10d" for name in (a,b)]
        slabs = [contact_cap(mesh_surface(file),normal,station) for file,station in zip(files,(station_a,station_b))]
        areas = [sum(map(triangle_area_mm2,cap)) for cap in slabs]
        opposite = [set(tuple(round(v,8) for v in point) for face in cap for point in face) for cap in slabs]
        axis = tuple(value/sum(s*s for s in normal) for value in normal)
        shift = tuple(value*(station_b-station_a)/1000 for value in axis)
        miss = max(min(sqrt(sum((p[i]+shift[i]-q[i])**2 for i in range(3))) for q in opposite[1]) for p in opposite[0])
        match = all(cap for cap in slabs) and max(areas)-min(areas)<.05 and miss<.00001
        proof.append({"neighborFiles":[pin(file) for file in files],"planeNormal":normalize_plane((*normal,0))[:3],
                     "projectedClearanceMicrons":(station_b-station_a)*sqrt(sum(x*x for x in axis))*1000,
                     "adjacentFootprintAreaMm2":areas,"contactTriangles":list(map(len,slabs)),
                     "maximumAlignedVertexErrorMicrons":miss*1e6,"pass":match})
    assert all(row["pass"] for row in proof),proof
    return proof

def posterior_depth(surface, x, y):
    depths=[]
    for a,b,c in surface:
        u = (b[0]-a[0],b[1]-a[1])
        v = (c[0]-a[0],c[1]-a[1])
        det = u[0]*v[1]-u[1]*v[0]
        if abs(det)<1e-15:
            continue
        dx,dy=x-a[0],y-a[1]
        first=(dx*v[1]-dy*v[0])/det
        second=(u[0]*dy-u[1]*dx)/det
        if first>=0 and second>=0 and first+second<=1:
            depths.append(a[2]+first*(b[2]-a[2])+second*(c[2]-a[2]))
    return max(depths)

def mesh_metrics(export,leaf):
    topology=topology_probe(leaf,expected_positive=10)
    assert topology["pass"],topology
    patella=export/"dissection"/"main-body.10d"
    accessory=export/"dissection"/"accessory.10d"
    surf=mesh_surface(patella)
    facet=[{"xMm":x,"yMm":10.4,"posteriorZMm":1000*posterior_depth(surf,x*.001,.0104)} for x in (-5,2,6)]
    accessory_topology=topology_probe(accessory)
    bounds=accessory_topology["components"][0]["boundsM"]
    assert accessory_topology["pass"] and bounds[0][0]>0 and bounds[0][1]>0
    return {"occupiedAssembly":topology,"contactFootprints":contact_proof(export),"axialFacetDepthSamples":facet,
            "accessoryBoundsM":bounds,"accessoryHeightMm":1000*(bounds[1][1]-bounds[0][1]),
            "accessoryWidthMm":1000*(bounds[1][0]-bounds[0][0]),
            "accessorySignedVolumeMm3":accessory_topology["components"][0]["signedVolumeMm3"]}

def inspect_probe(export):
    result=topology_probe(export/"occupied-entire-model.10d",expected_positive=10)
    assert result["pass"],result
    return result

def cavity_iri_gate(leaf, run):
    lexicon = section_bytes(leaf,8)
    iri_hits = {iri:iri.encode("utf-8") in lexicon for iri in CAVITIES}
    sections=[]
    export=package_dir()/"export"
    for key,plane,i,label in PLANES:
        intact_key = NAMED_CAVITY_FRAGMENTS[i][1:]
        excision_key = DISSECTIONS[TISSUES[i]]
        for is_excision,source_key in ((False,intact_key),(True,excision_key)):
            name=companion_key(key,i) if is_excision else key
            descriptor=export/"sections"/f"{name}.json"
            source=export/f"{source_key}.10d"
            raw=json.loads(descriptor.read_text(encoding="utf-8"))
            target_groups=[group for group in raw["pick_groups"] if group["surface_region"]==(2 if is_excision else 1)]
            wall,lumen=raw["cut_wall_triangles"],raw["lumen_triangles"]
            valid = (wall>=200 and ((lumen>=350) if is_excision else lumen==0)
                     and len(target_groups)==1 and target_groups[0]["iri"]==CAVITIES[i]
                     and raw["source_sha256"]==sha(source)
                     and all(abs(x-y)<1e-8 for x,y in zip(plane,raw["plane_abcd"])))
            sections.append({
                "key":name,"rosterSection":key,"type":"teaching-excision" if is_excision else "intact-tissue",
                "displayLabel":label+(", limited central removal" if is_excision else ""),
                "registeredCounterpart":key if is_excision else companion_key(key,i),
                "descriptor":pin(descriptor),"source":pin(source),"sourceMemberKey":f"outputs/{source_key}.10d",
                "plane_abcd":normalize_plane(raw["plane_abcd"]),"angleDegrees":0,"offsetM":plane[3],
                "wall_triangles":wall,"lumen_triangles":lumen,"targetPick":target_groups,
                "sourceShaBound":raw["source_sha256"]==sha(source),"pass":valid})
    return {"primary10dFullIris":iri_hits,"sections":sections,"pass":all(iri_hits.values()) and all(s["pass"] for s in sections)}

def verify_skl2_children(leaf):
    payload=section_bytes(leaf,0x10)
    assert payload[:4]==b"SKL2" and unpack_from("<HxxH",payload,4)==(2,5)
    irises=[ASSET_IRI+"#main-body",ASSET_IRI+"#accessory",CAVITIES[0],ASSET_IRI+"#subcutaneous-patch",CAVITIES[1]]
    records=[]
    for i,(iri,expected_parent) in enumerate(zip(irises,(65535,0,0,0,3))):
        offset=32+64*i
        found_id,parent=unpack_from("<QH",payload,offset)
        expected_id=0xcbf29ce484222325
        for octet in iri.encode("utf-8"):
            expected_id=((expected_id^octet)*0x100000001b3) & ((1<<64)-1)
        expected_id &= (1<<60)-1
        assert (found_id,parent)==(expected_id,expected_parent)
        records.append({"iri":iri,"parentIndex":parent,"semanticHash":f"{found_id:016x}",
                        "swingTwistRad":unpack_from("<4f",payload,offset+16)})
    path = package_dir()/"skl2-cavity-children.json"
    write_json(path,licensed(source=pin(leaf),children=records,pass_=True))
    return path

def bundle_binding(hmc,strict):
    folder=package_dir()
    exported=folder/"export"
    fields={}
    for path in sorted(exported.glob("*.sdfb")):
        embedded=section_bytes(path.with_suffix(".10d"),0x18)
        assert embedded==path.read_bytes()
        fields[path.stem]=sha256(embedded).hexdigest()
    names=[f"{SLUG}.10d",f"{SLUG}.sdfb","semantics/element.q42",f"semantics/{SLUG}.q42",
           "pre-rig-primary.10d"]
    names.extend(p.relative_to(exported).as_posix() for p in (exported/"sections").glob("*.json"))
    names.extend(p.relative_to(exported).as_posix() for p in (exported/"dissection").glob("*.10d"))
    for stem in (*[frag[1:] for frag in NAMED_CAVITY_FRAGMENTS],*DISSECTIONS.values()):
        names.extend((f"{stem}.10d",f"{stem}.sdfb"))
    main=verify_hmc_members(hmc,exported,names)
    replay=verify_hmc_members(strict,folder/"strict"/"export",names)
    assert main==replay
    p=folder/"hmc-member-sha256.json"
    write_json(p,licensed(hmc=pin(hmc),strict=pin(strict),bundleAndExportedMembers=main,
                         replayedMembers=replay,embeddedSdfbSha256=fields,pass_=True))
    return p
# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
from collections import deque
from itertools import product
from functools import lru_cache

def signed_grid(path):
    raw = path.read_bytes()
    version,encoding,count = unpack_from("<HBxI",raw,4)
    assert raw[:4]==b"SDFB" and version in (2,3) and encoding==1
    origin=unpack_from("<3f",raw,12)
    coarse=unpack_from("<3f",raw,24)
    scale=unpack_from("<f",raw,36)[0]
    coarse_size=tuple(n*8 for n in unpack_from("<3I",raw,40))
    records=defaultdict(dict)
    stride=(len(raw)-64)//count
    for i in range(count):
        start=64+i*stride
        x,y,z,level=unpack_from("<IIIB",raw,start)
        records[level].update({(x*8+j%8,y*8+j//8%8,z*8+j//64):value*scale
                               for j,value in enumerate(unpack_from("<512h",raw,start+64))})
    top=max(records)
    factor=2**top
    spacing=tuple(v/factor for v in coarse)
    dimensions=tuple((n-1)*factor+1 for n in coarse_size)
    @lru_cache(maxsize=65536)
    def distance(cell,level=top):
        exact=records[level].get(cell)
        if exact is not None:
            return exact
        if level==0:
            return 32767*scale
        weights=[((p//2,1),) if p%2==0 else ((p//2,.5),(p//2+1,.5)) for p in cell]
        return sum(wx*wy*wz*distance((x,y,z),level-1) for (x,wx),(y,wy),(z,wz) in product(*weights))
    return origin,spacing,dimensions,top,distance

def field_link(path,center,excision=False):
    origin,spacing,dimensions,top,distance=signed_grid(path)
    seed=tuple(round((p-o)/d) for p,o,d in zip(center,origin,spacing))
    sample=distance(seed)
    result={"field":pin(path),"fieldRefinementLevel":top,"gridSpacingM":spacing,"gridDimensions":dimensions,
            "nearestVoxel":seed,"nearestVoxelCenterM":[o+d*s for o,d,s in zip(origin,spacing,seed)],"signedDistanceM":sample}
    if not excision:
        assert sample<0,result
        return result
    assert sample>0,result
    neighbors=tuple(d for mask in product((0,1),repeat=3) if any(mask) for d in (mask,tuple(-v for v in mask)))
    visited={seed}
    queue=deque([seed])
    boundary=[]
    while queue:
        cell=queue.popleft()
        if any(i<=0 or i>=n-1 for i,n in zip(cell,dimensions)):
            boundary.append(cell)
            break
        for offset in neighbors:
            p=tuple(a+b for a,b in zip(cell,offset))
            if p not in visited and distance(p)>0:
                queue.append(p)
                visited.add(p)
    assert not boundary,(path,seed,boundary)
    result.update({"positiveComponentVoxelCount":len(visited),"exteriorConnected":False,"incidentNeighborEdges":len(neighbors),
                   "minimumPositiveDistanceM":min(distance(cell) for cell in visited)})
    return result

def volume_sum(path,positive=1,negative=0):
    state=topology_probe(path,expected_positive=positive,expected_negative=negative)
    assert state["pass"],state
    return sum(row["signedVolumeMm3"] for row in state["components"]),state

def extracted_proof(leaf):
    export=leaf.parent
    proof = []
    centers = [(0.00975,0.00955,0.0),(.00020,-.02980,-.01470)]
    for i,tissue in enumerate(TISSUES):
        intact=export/f"{NAMED_CAVITY_FRAGMENTS[i][1:]}.10d"
        excision=export/f"{DISSECTIONS[tissue]}.10d"
        removed=export/"dissection"/f"{DISSECTIONS[tissue]}-extracted-tissue.10d"
        intact_v,intact_report=volume_sum(intact)
        excision_v,excision_report=volume_sum(excision,negative=1)
        removed_v,removed_report=volume_sum(removed)
        balance=intact_v-excision_v-removed_v
        assert abs(balance)<.02, (intact,excision,removed,balance)
        assert abs(removed_v-EXTRACTED_VOLUME_MM3[i])<.00001
        sections=[]
        for key,plane,which,_ in PLANES:
            if which!=i:
                continue
            a,b,c=(cut_contours(mesh_surface(path),plane) for path in (intact,excision,removed))
            assert not (a["openVertices"] or b["openVertices"] or c["openVertices"])
            assert len(a["outer"])==len(b["outer"])==len(c["outer"])==len(b["cavities"])==1
            aa,ba,ca,bc=(selection[0] for selection in (a["outer"],b["outer"],c["outer"],b["cavities"]))
            assert abs(aa["areaMm2"]-ba["areaMm2"])<.02 and abs(ca["areaMm2"]-bc["areaMm2"])<.02
            expected_filled,expected_aperture=SECTION_AREAS_MM2[key]
            assert abs(aa["areaMm2"]-expected_filled)<.00001 and abs(bc["areaMm2"]-expected_aperture)<.00001
            sections.append({"rosterSection":key,"teachingSection":companion_key(key,i),
                             "intactFilledArea":aa,"carvedOuterArea":ba,
                             "removedTissueArea":ca,"carvedApertureArea":bc})
        proof.append({
            "excision":DISSECTIONS[tissue],"intactLeaf":pin(intact),"teachingLeaf":pin(excision),
            "extractedTissueLeaf":pin(removed),"filledVolumeMm3":intact_v,"remainingVolumeMm3":excision_v,
            "removedVolumeMm3":removed_v,"volumeBalanceErrorMm3":balance,
            "intactTopology":intact_report,"remainingTopology":excision_report,"removedTissueTopology":removed_report,
            "exactCardinalSections":sections,"sharedSeedM":centers[i],
            "primaryFieldAtExcision":field_link(leaf.with_suffix(".sdfb"),centers[i]),
            "intactFieldAtExcision":field_link(intact.with_suffix(".sdfb"),centers[i]),
            "teachingApertureField":field_link(excision.with_suffix(".sdfb"),centers[i],True),
        })
    return proof


def cut_contours(surface, plane):
    """Measure closed cavity contours in the native triangle surface."""
    pivot = max(range(3), key=lambda axis: abs(plane[axis]))
    axes = [axis for axis in range(3) if axis != pivot]
    graph = defaultdict(set)
    for triangle in surface:
        values = [sum(p[i]*plane[i] for i in range(3)) + plane[3] for p in triangle]
        hits = set()
        for i in range(3):
            j = (i + 1) % 3
            if (values[i] < 0) == (values[j] < 0):
                continue
            t = values[i] / (values[i] - values[j])
            hits.add(tuple(round((triangle[i][axis] + t*(triangle[j][axis] - triangle[i][axis])) * 1e8)
                           for axis in axes))
        if len(hits) == 2:
            first, second = hits
            graph[first].add(second)
            graph[second].add(first)
    remaining = set(graph)
    loops = []
    open_vertices = sum(len(neighbors) != 2 for neighbors in graph.values())
    while remaining:
        first = min(remaining)
        stack, component = [first], {first}
        while stack:
            point = stack.pop()
            unseen = graph[point] - component
            component.update(unseen)
            stack.extend(unseen)
        remaining.difference_update(component)
        if len(component) < 3 or any(len(graph[point]) != 2 for point in component):
            continue
        points, visited = [first], {first}
        previous, point = first, min(graph[first])
        while point not in visited:
            points.append(point)
            visited.add(point)
            following, = graph[point] - {previous}
            previous, point = point, following
        if point != first or visited != component:
            raise ValueError("Closed mesh section failed to trace a simple polygon")
        pairs = list(zip(points, points[1:] + points[:1]))
        moments = [(a[0]*b[1]-a[1]*b[0], a, b) for a, b in pairs]
        twice_area = sum(c for c, _, _ in moments)
        if abs(twice_area) < 1:
            continue
        xyz = [0.0, 0.0, 0.0]
        for k, axis in enumerate(axes):
            xyz[axis] = sum(c*(a[k]+b[k]) for c, a, b in moments) * 1e-8 / (3*twice_area)
        xyz[pivot] = -(plane[3] + sum(plane[axis]*xyz[axis] for axis in axes)) / plane[pivot]
        area = abs(twice_area) * 0.5 * 1e-10 / abs(plane[pivot])
        loops.append((points, {"centroidM": xyz, "areaMm2": area}))

    def contains(polygon, point):
        x, y = point
        inside = False
        for p, q in zip(polygon, polygon[1:] + polygon[:1]):
            if (p[1] > y) != (q[1] > y):
                inside ^= x < p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
        return inside

    cavities = [meta for polygon, meta in loops
                if sum(contains(outer, polygon[0]) for outer, other in loops
                       if other["areaMm2"] > meta["areaMm2"]) % 2]
    return {"openVertices": open_vertices, "wallAndCavityContourCount": len(loops), "cavities": cavities, "outer": [meta for _,meta in loops if meta not in cavities]}
# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/

def write_handoff(meta,leaf,field,hmc,match,strict,preview,verify_log,cuts,receipt,cavity_gate):
    folder=package_dir()
    paths=[
        Path(__file__),leaf,field,hmc,strict,verify_log,receipt,PREVIOUS_SOURCE,
        folder/"authoring-provenance.json",folder/"authorship.n3",folder/"source-register.json",
        folder/"semantic-parity.json",folder/"native-model-validation.json",folder/"model-parameter-ledger.json",
        folder/"hmc-member-sha256.json",folder/"skl2-cavity-children.json",folder/"repack.vibe",folder/"repack.log",
    ]
    paths.extend(folder/name for name,_,_ in OVERLAY_INPUTS)
    paths.extend(p for p in (folder/"export").rglob("*") if p.is_file())
    paths.extend(preview.glob("*-view-assumed.png"))
    for mode in ("primary",*TISSUES,*("excise:"+name for name in TISSUES)):
        directory=pass_dir(folder,mode)
        paths.extend(directory/name for name in ("source.vibe","produce.log","source-leaf.hmc"))
    paths.extend(p for p in (folder/"geometry-probe").rglob("*-view-assumed.png"))
    paths.extend(folder/"geometry-probe"/name for name in ("source.vibe","produce.log","source-leaf.hmc"))
    observations = [
        "The intact inline primary contains distinct ossified patellar body, superolateral ossification centre and fibrocartilaginous junction. It also contains four lobules and three septa in a separate superficial adipose teaching inset, anterior and distal in the shared right anatomical frame.",
        "All three exact roster sections pick actual tissue. The three separately named sections show the positive aperture made by a limited central extraction of that tissue at each original plane. They leave peripheral tissue in place and add no caps or collar.",
        "The native cutting shapes are distinct closed solids. Exact area and volume complement measurements link each opened teaching aperture with the matching intact tissue and removed core. The separately scoped 48-grid sources use the primary frame and are identified by their exact native SHA-256.",
        "Cartilage local refinement is enabled only for the teaching excision. The base 48-grid lost the thin retained fibrocartilage continuity in the sampled aperture. The refined indexed decoder returns bounded native picks, with no exterior connection in 14-neighbor signed-field flood.",
        "Both required IRI names denote occupied boundaries in the modeled intact state. Fluid cleft phenotypes in clinical imaging and full fat-pad architecture are outside this teaching geometry.",
        "The accessory centre is entirely in the superolateral quadrant. The posterior facet crest is sampled by the axial plane. Native renders use a single material, with visible low-order faceting and occasional numerical seam stipple. Rotating preview lights and region-specific tissue picks separate adjacent parts.",
        "The native SKL2 registers the two ossification parts and both interfaces. Bone density, patient gait and patellar stress are without modeled diagnostic claims.",
    ]
    write_json(HERE/"producer-handoff.json",licensed(
        job=JOB,assetId=ASSET_IRI,producer=PRODUCER,candidateRun=RUN,
        memberKey=f"outputs/{SLUG}.10d",reopenMatch=match,
        observations=observations,identity=meta,sections=cuts,cavityIriGate=cavity_gate,
        artifacts=[pin(path.resolve()) for path in dict.fromkeys(paths)]))

def main():
    folder=package_dir()
    prepare_overlay(confirm_identity())
    probe()
    meta,leaf,field,hmc=produce_overlay()
    pre_rig=leaf.parent/"pre-rig-primary.10d"
    assert meta["mesh_triangle_count"]>=4500
    assert all(meta[key] for key in ("has_holo","has_sdfb","has_cbld","has_skl2")) and not meta["has_aref"]
    inline_hashes={file.name:sha256(section_bytes(file,1)).hexdigest() for file in (leaf,pre_rig)}
    assert len(set(inline_hashes.values()))==1,inline_hashes
    match,strict=reopen_overlay()
    assert match
    preview=preview_overlay()
    verify_log=verify_overlay()
    validate=validate_overlay(leaf)
    hmc_binding=bundle_binding(hmc,strict)
    rig=verify_skl2_children(leaf)
    gate=cavity_iri_gate(leaf,RUN)
    assert gate["pass"],gate
    measurements=mesh_metrics(leaf.parent,leaf)
    extractions=extracted_proof(leaf)
    golden=HERE.parents[1]/"anatomy-wave59/limb-ankle-subtalar-r2/author.py"
    followup=HERE.parents[1]/"anatomy-wave64/skin-five-layer-r2/author.py"
    write_json(folder/"authoring-provenance.json",licensed(
        stageTemplate=pin(golden),nativeSplitPassPackagingReference=pin(followup),
        author=pin(Path(__file__)),morphisms=["hypermedia.manifold.loft","hypermedia.manifold.sweep_assembly_profile",
        "hypermedia.manifold.boolean_3d difference","hypermedia.manifold.seal_sdf_brick_10d",
        "hypermedia.manifold.configure_interactive_cutaway","hypermedia.kinetics.compile_skl2_rig"]))
    receipt=folder/"verification.json"
    write_json(receipt,licensed(identity=meta,preRigInlineMeshHash=inline_hashes,strictReopen=match,
                cavityIriGate=gate,geometry=measurements,pairedNativeTissueExtraction=extractions,
                nativeOutputVerify=pin(verify_log),nativeModelValidate=pin(validate),
                nativeBundleBinding=pin(hmc_binding),rigRegistration=pin(rig),
                previewReview={
                    "front":"Superior-lateral fragment, shallow occupied strip and row of distinct cropped lobules.",
                    "side":"Posterior articular relief and depth separation between patella and superficial adipose inset.",
                    "threeQuarter":"Intact junction curvature, distinct septal bands, and asymmetric lobule volume.",
                    "openScope":"Cutaway source/plane/lexical registration confirmed in native descriptors. Live Optical click-through requires separate reviewer execution."
                }))
    if RUN=="canonical":
        write_handoff(meta,leaf,field,hmc,match,strict,preview,verify_log,gate["sections"],receipt,gate)

if __name__=="__main__":
    if "--probe" in sys.argv:
        probe()
    else:
        main()
