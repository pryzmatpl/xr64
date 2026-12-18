#!/usr/bin/env python3
"""The geometry of a routed GDS, measured — and nothing else.

    python3 xr64-die-geometry.py <gds> <out.json>

The sidecar a picture travels with. It records:

  * the digest and the byte count of the die the picture was drawn from;
  * the top cell's name and its bounding box, in micrometres;
  * the shape count per layer, read out of the layout database;
  * the instance and master counts.

Every number is read from the file, so a picture and its sidecar cannot
describe different dies. Nothing here is typed in by hand.

The reader can therefore prove the binding: `sha256(gds) == sidecar.source.sha256`
and `gunzip(asset) -> sha256 == sidecar.source.sha256` for the published asset.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

import klayout.db as db

# The IHP SG13G2 layer numbers the flow's own converter writes.
LAYER_NAMES = {
    (1, 0): "Activ",
    (1, 22): "ActivFill",
    (5, 0): "Cont",
    (5, 22): "ContFill",
    (6, 0): "Cont",
    (8, 0): "Metal1",
    (8, 22): "Metal1Fill",
    (9, 0): "Via1",
    (10, 0): "Metal2",
    (10, 22): "Metal2Fill",
    (19, 0): "Via1",
    (29, 0): "Via2",
    (30, 0): "Metal3",
    (30, 22): "Metal3Fill",
    (49, 0): "Via3",
    (50, 0): "Metal4",
    (50, 22): "Metal4Fill",
    (66, 0): "Via4",
    (63, 0): "Metal5Label",
    (67, 0): "Metal5",
    (67, 22): "Metal5Fill",
    (125, 0): "TopVia1",
    (126, 0): "TopMetal1",
    (126, 22): "TopMetal1Fill",
    (134, 0): "TopMetal2",
    (134, 2): "TopMetal2",
    (134, 22): "TopMetal2Fill",
    (138, 0): "TopMetal2",
}


def sha256_of(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gds")
    parser.add_argument("out")
    args = parser.parse_args(argv)

    layout = db.Layout()
    layout.read(args.gds)
    top = layout.top_cell()
    if top is None:
        raise SystemExit("the layout has no top cell")
    bbox = top.dbbox()

    per_layer: dict[str, int] = {}
    total = 0
    for layer_index in layout.layer_indices():
        info = layout.get_info(layer_index)
        count = sum(1 for _ in layout.begin_shapes(top, layer_index).each())
        total += count
        if not count:
            continue
        name = LAYER_NAMES.get((info.layer, info.datatype))
        if name is None:
            name = f"layer{info.layer}dt{info.datatype}"
        per_layer[name] = per_layer.get(name, 0) + count

    instances = 0
    masters = set()
    for inst in top.each_inst():
        instances += 1
        master = inst.cell
        name = master.name if hasattr(master, "name") else master().name
        masters.add(name)

    geometry = {
        "schemaVersion": "xr64.die-geometry/v1",
        "source": {
            "gds": os.path.basename(args.gds),
            "bytes": os.path.getsize(args.gds),
            "sha256": sha256_of(args.gds),
        },
        "die": {
            "topCell": top.name,
            "widthUm": round(bbox.width(), 3),
            "heightUm": round(bbox.height(), 3),
            "widthMm": round(bbox.width() / 1000.0, 4),
            "heightMm": round(bbox.height() / 1000.0, 4),
            "bbox": {
                "left": round(bbox.left, 3),
                "bottom": round(bbox.bottom, 3),
                "right": round(bbox.right, 3),
                "top": round(bbox.top, 3),
            },
        },
        "cells": {
            "cellsInLayout": layout.cells(),
            "topCellInstances": instances,
            "distinctMasters": len(masters),
        },
        # The HIERARCHICAL shape count: every shape of every sub-cell, counted
        # once per reference. The FLAT count — the number of records the file
        # actually holds — is 1,802,842 for this die, and it is what
        # `reports/routed-die/stream-check.json` carries. The two are different
        # measurements of the same die and are never mixed.
        "shapesHierarchicalOnTopCell": total,
        "shapesByLayer": dict(sorted(per_layer.items())),
    }

    with open(args.out, "w") as handle:
        json.dump(geometry, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(f"wrote {args.out}")
    print(f"top cell {top.name} · {bbox.width():.3f} x {bbox.height():.3f} um · {total} shapes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
