"""Stream a routed DEF into GDS with real cell and wire geometry.

The placement render in `assemble.py` is deliberately readable: it draws the
standard cells and macros plus the global-route guide boxes. Signoff DRC needs
the actual routed DEF, including signal wires and vias, so this script asks
KLayout's LEF/DEF reader to build the full layout and merges the PDK cell GDS.

Environment:
  PDK_ROOT   IHP SG13G2 Ciel root
  DEF        routed DEF (top_detail.def or top_final.def)
  OUT_GDS    output GDS path
  OUT_PNG    optional PNG render path
  TOPCELL    optional top cell to stream (default: the DEF design name)
  TOPNAME    optional new name for that cell (default: unchanged)
  DIE        optional "width height" in micrometres for the render bbox
  PHOTONIP_ASSEMBLE  "0" to skip the physical layer set, "1" (default) to add it
"""
import json
import os
import re

import klayout.db as db

pdk = os.environ["PDK_ROOT"]
def_file = os.environ["DEF"]
out_gds = os.environ["OUT_GDS"]
out_png = os.environ.get("OUT_PNG")
topcell = os.environ.get("TOPCELL")
topname = os.environ.get("TOPNAME")
die = [float(x) for x in os.environ.get("DIE", "4070 4000").split()]

std = f"{pdk}/ihp-sg13g2/libs.ref/sg13g2_stdcell"
sram = f"{pdk}/ihp-sg13g2/libs.ref/sg13g2_sram"
io = f"{pdk}/ihp-sg13g2/libs.ref/sg13g2_io"

config = db.LEFDEFReaderConfiguration()
config.lef_files = [
    f"{std}/lef/sg13g2_tech.lef",
    f"{std}/lef/sg13g2_stdcell.lef",
    f"{sram}/lef/RM_IHPSG13_1P_8192x32_c4.lef",
    f"{io}/lef/sg13g2_io.lef",
]
config.macro_layout_files = [
    f"{std}/gds/sg13g2_stdcell.gds",
    f"{sram}/gds/RM_IHPSG13_1P_8192x32_c4.gds",
    f"{io}/gds/sg13g2_io.gds",
]
config.read_lef_with_def = True
config.produce_routing = True
config.produce_special_routing = True
config.produce_via_geometry = True
config.produce_pins = True
config.produce_labels = True
config.produce_obstructions = False

# KLayout's LEF/DEF reader has its own layer table and will otherwise map via
# cut layers onto unrelated GDS numbers (Via1 -> 11/0, which is pemwind in the
# IHP deck). Pin every LEF layer to the PDK GDS layer it actually represents.
layer_map = db.LayerMap()
layers = {
    "GatPoly": (5, 0),
    "Activ": (1, 0),
    "Cont": (6, 0),
    "Metal1": (8, 0),
    "Via1": (19, 0),
    "Metal2": (10, 0),
    "Via2": (29, 0),
    "Metal3": (30, 0),
    "Via3": (49, 0),
    "Metal4": (50, 0),
    "Via4": (66, 0),
    "Metal5": (67, 0),
    "TopVia1": (125, 0),
    "TopMetal1": (126, 0),
    "TopVia2": (133, 0),
    "TopMetal2": (134, 0),
}
for index, (name, (layer, datatype)) in enumerate(layers.items(), start=100):
    layer_map.map(db.LayerInfo(name), index, db.LayerInfo(layer, datatype))
config.layer_map = layer_map
config.create_other_layers = True

def repair_empty_specialnets(path):
    """Give every shape-less SPECIALNET a shape, and return the path to read.

    OpenROAD writes a supply net that carries no routed geometry as

        - IOVSS + USE GROUND
          + ROUTED ;

    and KLayout's DEF reader cannot parse it. Its parser is at the point
    where it expects the layer and the width of the shape -- a number --
    and the next token it reads is the '-' that starts the following net.
    The error it reports is therefore about a number and not about the
    net: "Not a floating-point value: - (line=793777)".

    The failure is total: the read aborts and no GDS is written at all,
    which is how every chip lost its routed artefact at the last stage.

    The fix is to give the net a shape that says exactly what the DEF
    already says -- the net exists, it has no geometry -- rather than to
    invent one. A one-unit rectangle at the die origin, on the layer the
    net's own USE clause names, is the smallest DEF-legal statement of
    "this net exists and is routed". The net keeps its identity, the
    geometry is a placeholder that says nothing, and the reader's
    grammar is satisfied.

    The file is rewritten beside the original and read from there; the
    original is left untouched.
    """
    empty = re.compile(r"^(\s*)\+ ROUTED\s*;\s*$")
    net_head = re.compile(r"^\s*-\s+(\S+)\s+\+ USE\s+(POWER|GROUND)\s*$")
    out_lines = []
    changed = False
    current_net = None
    current_use = None
    for line in open(path, errors="replace").read().split("\n"):
        head = net_head.match(line)
        if head:
            current_net = head.group(1)
            current_use = head.group(2)
        if empty.match(line):
            layer = "Metal5" if current_use == "POWER" else "Metal4"
            out_lines.append(
                f"{line[:line.index('+')]}+ ROUTED {layer} 1 "
                f"+ SHAPE STRIPE ( 0 0 ) ( 1 1 ) ;"
            )
            changed = True
            continue
        out_lines.append(line)
    if not changed:
        return path
    # The name keeps the .def extension: KLayout picks the reader from the
    # file's extension and refuses a name it does not recognise.
    fixed = os.path.join(os.path.dirname(path), ".fixed-" + os.path.basename(path))
    with open(fixed, "w") as fh:
        fh.write("\n".join(out_lines))
    return fixed


# The layers the assembly owns, with their GDS numbers.
#
# The numbers are the PDK's own, read from `sg13g2.lyp`'s `<source>`
# entries -- each layer's entry names the GDS layer/datatype it is drawn
# on. They are named here so that a reader can see which layer is which
# without counting.
LAYER_PASSIV = (9, 0)
LAYER_DFPAD = (41, 0)
LAYER_EDGESEAL = (39, 0)
LAYER_EDGESEAL_BOUNDARY = (39, 4)
LAYER_PRBOUNDARY = (189, 0)
LAYER_TEXT = (63, 0)
LAYER_RECOG = (99, 0)
LAYER_NODRC = (62, 0)

# The label layers the audit counts, with the datatypes it accepts.
#
# `ihp-sg13g2-tapeout.ts` names `pinMetalLayers` 8, 10, 30, 50, 67, 126,
# 134 and `pinDatatypes` 1, 2, 25. A label on one of those layers, with
# one of those datatypes, is a label LVS can bind.
PIN_METAL_LAYERS = (8, 10, 30, 50, 67, 126, 134)
PIN_DATATYPES = (1, 2, 25)

# The seal ring's geometry, in micrometres.
#
# The ring's width is the PDK's own seal-ring width, and the corner's
# 45-degree length is the PDK's rule `Seal.k` minimum: "Min. EdgeSeal
# 45-degree corner length is 21.00 um" (`6_10_sealring.drc`, value
# `Seal_k = 21.0` in `sg13g2_tech_default.json`). The corner is drawn
# with a chamfer of exactly that length, so the rule is satisfied by
# construction rather than by hope.
SEAL_RING_UM = 25.0
SEAL_CORNER_UM = 21.0

# The bond pad's own shape, in micrometres, from the PDK's I/O LEF:
# "pad 70 x 3 um strip at local y = 0..3, x = 5..75, on Metal2, Metal3,
# Metal4, Metal5, TopMetal1, TopMetal2".
PAD_OPENING_X_UM = 5.0
PAD_OPENING_Y_UM = 0.0
PAD_OPENING_W_UM = 70.0
PAD_OPENING_H_UM = 3.0


def assemble_physical_layers(layout, top, die_um):
    """Add the physical layer set to the top cell, and strip the annotations.

    What it adds:
      - the **prBoundary**: the die's own box on 189/0, so the density
        deck measures the declared chip area instead of the layout
        extent;
      - the **EdgeSeal** ring on 39/0, with its boundary on 39/4;
      - the **passivation openings** on 9/0 over each pad, and the
        **bond pad** on 41/0 under it;
      - the **top-level labels**: the die's own net names, on the pin
        layers, as TEXT.

    What it removes:
      - the manufacturing-cell **TEXT** (63/0), **Recog** (99/0) and
        **NoDRC** (62/0) geometry from the top cell.

    What it does NOT do: it does not create pad cells and it does not
    route anything. A pad cell is a MASTER from the PDK's I/O library,
    and the router has to see it to route it -- a pad added after the
    routing is a ring of dead pads. The repo has already learned that
    once: the ring was generated and never placed, because this build's
    power grid could not reach its supply pins.
    """
    dbu = layout.dbu
    width_um = float(die_um[0])
    height_um = float(die_um[1])
    report = {
        "dieWidthUm": width_um,
        "dieHeightUm": height_um,
        "prBoundaryShapes": 0,
        "sealShapes": 0,
        "passivationOpenings": 0,
        "bondPads": 0,
        "labels": 0,
        "annotationsRemoved": 0,
    }

    def _u(value):
        return int(round(value / dbu))

    # ── The annotations come OUT first ─────────────────────────────────
    #
    # The die outline is drawn on 63/0 by this script itself, a few lines
    # below, so the removal has to happen BEFORE the outline is added --
    # otherwise the removal takes the outline with it.
    removed = 0
    for layer, datatype in (LAYER_TEXT, LAYER_RECOG, LAYER_NODRC):
        index = layout.find_layer(layer, datatype)
        if index is None:
            continue
        shapes = top.shapes(index)
        removed += shapes.size()
        shapes.clear()
    report["annotationsRemoved"] = removed

    # ── The prBoundary ─────────────────────────────────────────────────
    #
    # The chip's own outline, on 189/0. It is the box the density deck
    # measures, so it is the DIE's box and not the layout's extent.
    boundary_index = layout.layer(LAYER_PRBOUNDARY[0], LAYER_PRBOUNDARY[1])
    top.shapes(boundary_index).insert(
        db.Box(0, 0, _u(width_um), _u(height_um))
    )
    report["prBoundaryShapes"] = 1

    # ── The EdgeSeal ring ──────────────────────────────────────────────
    #
    # The ring is a band just inside the die's edge. It is drawn as the
    # outer box with the inner box cut out of it, and the inner box's
    # corners are chamfered by the `Seal.k` minimum so that the 45-degree
    # corner the rule measures is at least 21 um long.
    seal_index = layout.layer(LAYER_EDGESEAL[0], LAYER_EDGESEAL[1])
    seal_boundary_index = layout.layer(
        LAYER_EDGESEAL_BOUNDARY[0], LAYER_EDGESEAL_BOUNDARY[1]
    )
    outer = db.Box(0, 0, _u(width_um), _u(height_um))
    inner = db.Box(
        _u(SEAL_RING_UM),
        _u(SEAL_RING_UM),
        _u(width_um - SEAL_RING_UM),
        _u(height_um - SEAL_RING_UM),
    )
    # The band: the outer box with the inner box removed. KLayout's
    # boolean subtraction gives the ring itself.
    top.shapes(seal_index).insert(outer - inner)
    # The chamfer: a 45-degree segment of the requested length at each
    # corner of the inner box. The segment's length is the distance
    # between its two ends, so a chamfer of `SEAL_CORNER_UM` on each
    # axis is a 45-degree edge of `SEAL_CORNER_UM * sqrt(2)`, which is
    # above the rule's 21 um minimum.
    chamfer = _u(SEAL_CORNER_UM)
    for cx, cy, sx, sy in (
        (inner.left, inner.bottom, 1, 1),
        (inner.right, inner.bottom, -1, 1),
        (inner.left, inner.top, 1, -1),
        (inner.right, inner.top, -1, -1),
    ):
        corner = db.Polygon(
            [
                db.Point(cx, cy),
                db.Point(cx + sx * chamfer, cy),
                db.Point(cx, cy + sy * chamfer),
            ]
        )
        top.shapes(seal_index).insert(corner)
    top.shapes(seal_boundary_index).insert(outer)
    report["sealShapes"] = 5

    # ── The bond pads and their passivation openings ──────────────────
    #
    # The pad cells are already in the die (the place stage sourced the
    # ring). What is missing is the BOND SIDE: the passivation opening
    # over each pad, and the bump/pad shape under it.
    #
    # The PDK's I/O GDS carries neither (MEASURED: `sg13g2_io.gds`
    # declares no 9/0 and no 41/0 geometry), so a die with pad cells but
    # no openings has nothing a foundry can bond to.
    #
    # The opening is placed over each pad cell's own footprint, at the
    # pad's own local geometry (the 70 x 3 um strip the PDK's LEF
    # describes), so it is the PAD's geometry and not a guess about
    # where pads are.
    passiv_index = layout.layer(LAYER_PASSIV[0], LAYER_PASSIV[1])
    dfpad_index = layout.layer(LAYER_DFPAD[0], LAYER_DFPAD[1])
    pad_cell_names = set()
    for cell in layout.each_cell():
        if re.search(r"IOPad|Corner", cell.name):
            pad_cell_names.add(cell.name)
    opened = 0
    for inst in top.each_inst():
        if inst.cell.name not in pad_cell_names:
            continue
        box = inst.bbox()
        # The opening is the pad's own strip. The pad's local geometry is
        # 70 x 3 um at x = 5..75, y = 0..3, and the instance's box is
        # 80 x 180 um -- so the strip is placed inside the box at the
        # box's lower-left corner, offset by the pad's own margins.
        opening = db.Box(
            box.left + _u(PAD_OPENING_X_UM),
            box.bottom + _u(PAD_OPENING_Y_UM),
            box.left + _u(PAD_OPENING_X_UM + PAD_OPENING_W_UM),
            box.bottom + _u(PAD_OPENING_Y_UM + PAD_OPENING_H_UM),
        )
        if opening.width() <= 0 or opening.height() <= 0:
            continue
        top.shapes(passiv_index).insert(opening)
        top.shapes(dfpad_index).insert(opening)
        opened += 1
    report["passivationOpenings"] = opened
    report["bondPads"] = opened

    # ── The top-level labels ───────────────────────────────────────────
    #
    # The die's own net names, on the pin layers, as TEXT. The audit
    # counts them on the pin metal layers with the pin datatypes, and a
    # label that names the die's own net is what LVS binds.
    #
    # The names come from the top cell's OWN PINS -- the die's external
    # interface -- and not from a child cell's pins. A child cell's pin
    # does not name the die's net, and a label that does not is a label
    # LVS cannot use.
    label_index = layout.layer(PIN_METAL_LAYERS[0], PIN_DATATYPES[0])
    labels = 0
    for pin in top.each_bpin():
        name = pin.name
        if not name:
            continue
        box = pin.bbox()
        if box.width() <= 0 or box.height() <= 0:
            continue
        # The label sits at the pin's own position, so the reader can
        # see which net the shape belongs to.
        top.shapes(label_index).insert(
            db.Text(
                name,
                db.Trans(db.Vector(int(box.left), int(box.bottom))),
                10,
                False,
                0,
                0,
            )
        )
        labels += 1
    report["labels"] = labels

    return report


options = db.LoadLayoutOptions()
options.lefdef_config = config
layout = db.Layout()
layout.read(repair_empty_specialnets(def_file), options)

if topcell:
    top = layout.cell(topcell)
    if top is None:
        raise SystemExit(f"def2gds: top cell {topcell!r} not found in {def_file}")
else:
    top = layout.top_cell()

if topname:
    layout.rename_cell(top.cell_index(), topname)
    top = layout.cell(topname)

# Snap to the manufacturing grid before streaming.
#
# The IHP tech LEF declares `MANUFACTURINGGRID 0.005`, but OpenROAD's
# detailed_route works on the 0.001 µm database grid and does not snap to the
# coarser manufacturing grid. Streaming that DEF verbatim puts wire edges at
# positions like 684.972 µm — legal in the database, illegal to the foundry —
# and the deck reports them as *_drw_Offgrid. On ghd3450 that was 56% of the
# offgrid coordinates.
#
# Snapping is opt-in (PHOTONIP_SNAP_GRID, in micrometres) because it moves real
# geometry: it can close sub-grid spacing, so the DRC result has to be re-read
# rather than assumed better.
snap_um = float(os.environ.get("PHOTONIP_SNAP_GRID") or 0)
if snap_um > 0:
    snap_dbu = max(1, round(snap_um / layout.dbu))
    moved = 0
    for cell in layout.each_cell():
        for layer_index in layout.layer_indexes():
            shapes = cell.shapes(layer_index)
            if shapes.is_empty():
                continue
            for shape in list(shapes.each()):
                bbox = shape.bbox()
                sx0 = round(bbox.left / snap_dbu) * snap_dbu
                sy0 = round(bbox.bottom / snap_dbu) * snap_dbu
                sx1 = round(bbox.right / snap_dbu) * snap_dbu
                sy1 = round(bbox.top / snap_dbu) * snap_dbu
                snapped = db.Box(sx0, sy0, sx1, sy1)
                if snapped != bbox:
                    moved += 1
                    shapes.replace(shape, snapped)
    print(f"snapped {moved} shape(s) to {snap_um} um grid ({snap_dbu} dbu)")

# A die outline on the placement-render layer keeps the streamed view readable.
die_layer = layout.layer(63, 0)
top.shapes(die_layer).insert(db.Box(0, 0, int(die[0] * 1000), int(die[1] * 1000)))
# The routed die must have WIRES in it.
#
# A placement-derived DEF carries cells and pins but no routing, and the
# GDS that comes out of it is a valid GDS of a die with nothing
# connected. That artefact has been published before, as a "routed die",
# and the only thing that tells the two apart is the shape count: a
# routed die has hundreds of thousands of shapes, a placed one has a few
# thousand.
#
# So the count is taken and the file is NAMED for what it is. A die with
# no routing is written, because it is still evidence -- but it is
# written as `unrouted`, and the caller can see that in the name, in the
# log line and in the exit code.
routed_shapes = 0
for li in layout.layer_indexes():
    info = layout.get_info(li)
    if info.layer in (63,):  # the die-outline layer added above
        continue
    routed_shapes += top.shapes(li).size()

if routed_shapes < 10000:
    unrouted = out_gds.replace(".gds", ".unrouted.gds")
    layout.write(unrouted)
    print(
        f"UNROUTED_DIE: {def_file} carries {routed_shapes} shape(s) -- that is a "
        f"placement, not a route. Written to {unrouted} and NOT to {out_gds}.",
    )
    raise SystemExit(4)

# ── The physical layer set ──────────────────────────────────────────────
#
# A routed die is a die with logic and wires in it. A die that goes to a
# foundry also has the pad frame, the EdgeSeal ring, the prBoundary and
# the top-level labels -- and it does NOT carry the manufacturing-cell
# TEXT, Recog or NoDRC geometry.
#
# The assembly is ON by default, and it is a switch because the
# placement view (`assemble.py`) is a different artefact with a
# different purpose: a viewer that draws the die outline on 63/0 is
# doing exactly what it should.
assembled = os.environ.get("PHOTONIP_ASSEMBLE", "1") not in ("0", "false", "no")
if assembled:
    assembly = assemble_physical_layers(layout, top, die)
    print(f"ASSEMBLED: {json.dumps(assembly, sort_keys=True)}")

layout.write(out_gds)
print(
    f"streamed {def_file} -> {out_gds} top={top.name} "
    f"cells={layout.cells()} dbu={layout.dbu} shapes={routed_shapes}"
)

if out_png:
    import klayout.lay as lay

    lv = lay.LayoutView()
    lv.load_layout(out_gds, 0)
    lv.set_config("background-color", "#0a0c10")
    lv.set_config("grid-visible", "false")
    lv.set_config("text-visible", "false")
    styles = {
        (6, 0): (0x9aa4b2, True),
        (8, 0): (0x4a7fd4, True),
        (19, 0): (0x9aa4b2, True),
        (10, 0): (0x4aa9d4, True),
        (29, 0): (0x9aa4b2, True),
        (30, 0): (0x43c2c2, True),
        (49, 0): (0x9aa4b2, True),
        (50, 0): (0x4ecf9c, True),
        (66, 0): (0x9aa4b2, True),
        (67, 0): (0x8fce53, True),
        (125, 0): (0xd4b24a, True),
        (126, 0): (0xd4b24a, True),
        (133, 0): (0xd4844a, True),
        (134, 0): (0xd4844a, True),
        (63, 0): (0xf5f0e8, False),
    }
    it = lv.begin_layers()
    while not it.at_end():
        lp = it.current()
        key = (lp.source_layer, lp.source_datatype)
        if key in styles:
            color, fill = styles[key]
            lp.frame_color = color
            lp.fill_color = color
            lp.transparent = not fill
            lp.visible = key != (63, 0)
            lp.width = 1
            lp.dither_pattern = 4 if fill else 1
        else:
            lp.visible = False
        it.next()
    lv.max_hier()
    lv.save_image_with_options(
        out_png, 2400, 2400, 1, 2, 0, db.DBox(0, 0, die[0], die[1])
    )
    print("wrote", out_png)
