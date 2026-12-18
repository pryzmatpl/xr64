#!/usr/bin/env python3
"""Render the published XR64 die and derive its counts sidecar.

One script, one die: the pictures and the numbers come from the SAME layout
database, so a caption cannot carry a number another die owns.

    python3 xr64-die-shots.py <die.gds> <out-dir> [--prefix <name>]

Outputs, all derived from the die that was read:

    <prefix>-die.png       the whole die as the metal stack
    <prefix>-core.png      a zoom of the standard-cell array, as a routing view
    <prefix>-counts.json   what the pictures were drawn from

The counts sidecar records the digest of the die it was drawn from, so a
reader can prove the picture and the geometry are the same thing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

import klayout.db as db
import klayout.lay as lay

# The IHP SG13G2 layers, in the GDS numbering the flow's own converter writes.
# The colours are the ones `harden/def2gds.py` uses.
METALS = {
    (8, 0): 0x4A7FD4,  # Metal1
    (10, 0): 0x4AA9D4,  # Metal2
    (30, 0): 0x43C2C2,  # Metal3
    (50, 0): 0x4ECF9C,  # Metal4
    (67, 0): 0x8FCE53,  # Metal5
    (126, 0): 0xD4B24A,  # TopMetal1
}
VIAS = {
    (19, 0): 0x9AA4B2,  # Via1
    (29, 0): 0x9AA4B2,  # Via2
    (49, 0): 0x9AA4B2,  # Via3
    (66, 0): 0x9AA4B2,  # Via4
    (125, 0): 0xD4B24A,  # TopVia1
}
OTHER = {
    (6, 0): 0x9AA4B2,  # Cont
}

# The layers that carry the routing, in the order a reader wants them.
ROUTING_LAYERS = [
    ("Metal1", (8, 0)),
    ("Metal2", (10, 0)),
    ("Metal3", (30, 0)),
    ("Metal4", (50, 0)),
    ("Metal5", (67, 0)),
    ("TopMetal1", (126, 0)),
    ("TopMetal2", (138, 0)),
]

LAYER_NAMES = {
    (8, 0): "Metal1",
    (10, 0): "Metal2",
    (30, 0): "Metal3",
    (50, 0): "Metal4",
    (67, 0): "Metal5",
    (126, 0): "TopMetal1",
    (138, 0): "TopMetal2",
    (19, 0): "Via1",
    (29, 0): "Via2",
    (49, 0): "Via3",
    (66, 0): "Via4",
    (125, 0): "TopVia1",
    (6, 0): "Cont",
}


def sha256_of(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def count_shapes(layout: db.Layout, cell: db.Cell) -> dict:
    """Count the shapes per layer, in the layout's own database."""
    counts: dict[str, int] = {}
    for layer_index in layout.layer_indices():
        info = layout.get_info(layer_index)
        key = (info.layer, info.datatype)
        name = LAYER_NAMES.get(key)
        if name is None:
            continue
        total = 0
        for _ in layout.begin_shapes(cell, layer_index).each():
            total += 1
        if total:
            counts[name] = total
    return dict(sorted(counts.items()))


def count_instances(layout: db.Layout, cell: db.Cell) -> dict:
    """Count the cell references under the top cell, and the distinct masters.

    `each_inst()` yields plain Python iteration objects in this KLayout build
    (they have no `at_end()`), so this walks them with `for`.
    """
    instances = 0
    masters = set()
    for inst in cell.each_inst():
        instances += 1
        master = inst.cell
        # `inst.cell` is a PROPERTY in this KLayout build; in others it is a
        # method. Accept both, so the script is not tied to one build.
        name = master.name if hasattr(master, "name") else master().name
        masters.add(name)
    return {"instances": instances, "distinctMasters": len(masters)}


def style_view(view: lay.LayoutView, solid: set) -> None:
    layers = view.begin_layers()
    while not layers.at_end():
        properties = layers.current()
        key = (properties.source_layer, properties.source_datatype)
        if key in METALS:
            properties.frame_color = METALS[key]
            properties.fill_color = METALS[key]
            properties.transparent = key not in solid
            properties.visible = True
            properties.width = 1
            properties.dither_pattern = 4 if key in solid else 1
        elif key in VIAS:
            properties.frame_color = VIAS[key]
            properties.fill_color = VIAS[key]
            properties.transparent = True
            properties.visible = True
            properties.width = 1
            properties.dither_pattern = 1
        elif key in OTHER:
            properties.frame_color = OTHER[key]
            properties.fill_color = OTHER[key]
            properties.transparent = True
            properties.visible = True
            properties.width = 1
        else:
            properties.visible = False
        layers.next()


def render_die(gds_path: str, out_path: str, size: int) -> None:
    view = lay.LayoutView()
    view.load_layout(gds_path, 0)
    view.set_config("background-color", "#0a0c10")
    view.set_config("grid-visible", "false")
    view.set_config("text-visible", "false")
    style_view(view, set(METALS))
    view.max_hier()
    view.save_image_with_options(out_path, size, size, 1, 2, 0, db.DBox())
    print(f"wrote {out_path}")


def render_zoom(gds_path: str, out_path: str, box: tuple[float, float, float, float], size: int) -> None:
    view = lay.LayoutView()
    view.load_layout(gds_path, 0)
    view.set_config("background-color", "#0a0c10")
    view.set_config("grid-visible", "false")
    view.set_config("text-visible", "false")
    style_view(view, set(METALS))
    view.max_hier()
    view.zoom_box(db.DBox(*box))
    view.save_image(out_path, size, size)
    print(f"wrote {out_path}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gds")
    parser.add_argument("out_dir")
    parser.add_argument("--prefix", default="routed")
    parser.add_argument("--size", type=int, default=2400)
    parser.add_argument("--zoom-size", type=int, default=2400)
    parser.add_argument(
        "--zoom-width-um",
        type=float,
        default=40.0,
        help="the width of the zoom window, in micrometres",
    )
    args = parser.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)

    layout = db.Layout()
    layout.read(args.gds)
    top = layout.top_cell()
    if top is None:
        raise SystemExit("the layout has no top cell")

    bbox = top.dbbox()
    width_um = bbox.width()
    height_um = bbox.height()
    if width_um <= 0 or height_um <= 0:
        raise SystemExit("the top cell has an empty bounding box")

    # The zoom window: a square in the middle of the die, over the
    # standard-cell array, so the picture shows routing and not a pad ring.
    span = min(width_um, height_um)
    zoom_w = args.zoom_width_um
    centre_x = bbox.left + width_um / 2.0
    centre_y = bbox.bottom + height_um / 2.0
    zoom = (
        centre_x - zoom_w / 2.0,
        centre_y - zoom_w / 2.0,
        centre_x + zoom_w / 2.0,
        centre_y + zoom_w / 2.0,
    )

    die_png = os.path.join(args.out_dir, f"{args.prefix}-die.png")
    core_png = os.path.join(args.out_dir, f"{args.prefix}-core.png")
    render_die(args.gds, die_png, args.size)
    render_zoom(args.gds, core_png, zoom, args.zoom_size)

    per_layer = count_shapes(layout, top)
    instances = count_instances(layout, top)

    counts = {
        "schemaVersion": "xr64.die-shots/v1",
        "source": {
            "gds": os.path.basename(args.gds),
            "bytes": os.path.getsize(args.gds),
            "sha256": sha256_of(args.gds),
        },
        "die": {
            "topCell": top.name,
            "widthUm": round(width_um, 3),
            "heightUm": round(height_um, 3),
            "widthMm": round(width_um / 1000.0, 4),
            "heightMm": round(height_um / 1000.0, 4),
            "bbox": {
                "left": round(bbox.left, 3),
                "bottom": round(bbox.bottom, 3),
                "right": round(bbox.right, 3),
                "top": round(bbox.top, 3),
            },
        },
        "cells": {
            "cellsInLayout": layout.cells(),
            "topCellInstances": instances["instances"],
            "distinctMasters": instances["distinctMasters"],
        },
        "shapesByLayer": per_layer,
        "rendered": {
            "die": os.path.basename(die_png),
            "core": os.path.basename(core_png),
            "dieSize": args.size,
            "coreSize": args.zoom_size,
            "zoomBoxUm": {
                "left": round(zoom[0], 3),
                "bottom": round(zoom[1], 3),
                "right": round(zoom[2], 3),
                "top": round(zoom[3], 3),
            },
        },
    }
    counts_path = os.path.join(args.out_dir, f"{args.prefix}-counts.json")
    with open(counts_path, "w") as handle:
        json.dump(counts, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(f"wrote {counts_path}")
    print(json.dumps(counts["die"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
