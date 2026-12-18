#!/usr/bin/env python3
"""Write the stitch's outcome: a stitched die, or an explicit failure.

## Why this script exists

The partitioned flow cuts a die into pieces, routes each piece, and
stitches them back together. The stitch routes the **boundary** -- the
nets that cross a cut -- and that pass is the only thing that makes the
die whole.

So there are exactly two honest outcomes, and the run must land on one
of them:

1. **A stitched die.** `top_stitched.def` exists, the manifest says
   `"boundaryRouted": true`, and the die is a routed die.
2. **An explicit failure.** The stitch did not run, or failed, or the
   boundary did not route. The manifest names the stage that failed, its
   exit code and the boundary's state -- and the die is NOT described as
   stitched, routed or complete.

The failure branch is not an apology. It is the result, and it is the
result the flow is expected to produce on a design whose partitioned P&R
does not complete: the precedent on this host (`int8npu-fit`) reached
routed partitions and never produced a stitched GDS.

## What this writes

`harden/reports/stitch-manifest.json` -- the manifest the tape-out gate
reads. It is the SAME file the flow has always written, extended with
the failure detail, so the gate and the report read one record rather
than two that can disagree.

The state crosses from the container as **WORDS**, not as JSON: the
container has no python3, and a JSON string written in Tcl has to
survive two languages' quoting rules. The words are read here, and the
JSON is written here, where the quoting is Python's problem.

## Usage

    STITCH_BOUNDARY_STATE=routed STITCH_PARTITION_COUNT=3 \
    STITCH_EXIT_CODE=0 python3 write-stitch-manifest.py OUT

    STITCH_BOUNDARY_STATE=failed STITCH_PARTITION_COUNT=3 \
    STITCH_EXIT_CODE=1 STITCH_FAILED_STAGE=stitch \
    STITCH_REASON="the container exited 1" \
    python3 write-stitch-manifest.py OUT
"""
import json
import os
import sys

SCHEMA_VERSION = "photonip.stitch-manifest/v1"


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: write-stitch-manifest.py OUT", file=sys.stderr)
        return 2
    out_path = argv[1]

    state = os.environ.get("STITCH_BOUNDARY_STATE", "unknown")
    try:
        partition_count = int(os.environ.get("STITCH_PARTITION_COUNT", "0"))
    except ValueError:
        partition_count = 0
    exit_code_raw = os.environ.get("STITCH_EXIT_CODE")
    try:
        exit_code = int(exit_code_raw) if exit_code_raw is not None else None
    except ValueError:
        exit_code = None
    failed_stage = os.environ.get("STITCH_FAILED_STAGE") or None
    reason = os.environ.get("STITCH_REASON") or None

    # "routed" is the ONLY state that makes the die a routed die.
    #
    # "absent" is not a synonym for "routed": a boundary that did not
    # exist and a boundary that failed to route are different facts, and
    # the manifest keeps them apart. "failed" is the state for a stitch
    # that ran and did not route the boundary.
    routed = 1 if state == "routed" else 0

    manifest = {
        "schemaVersion": SCHEMA_VERSION,
        "boundaryRouted": bool(routed),
        "boundaryState": state,
        "partitionCount": partition_count,
        "routedDie": bool(routed),
    }

    # The failure detail, when there is one.
    #
    # It is ADDITIVE: a successful stitch carries no failure block, and
    # a failed one carries it. A reader can therefore tell the two apart
    # by the presence of the block alone, without parsing prose.
    if state != "routed" or (exit_code is not None and exit_code != 0):
        manifest["failure"] = {
            "stitched": False,
            "failedStage": failed_stage,
            "exitCode": exit_code,
            "reason": reason,
        }
        manifest["routedDie"] = False

    # The manifest is written ATOMICALLY: a reader that finds a
    # half-written manifest reads a manifest that says nothing, which is
    # a different claim from "the stitch did not route".
    tmp_path = out_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")
    os.replace(tmp_path, out_path)

    print(
        f"MANIFEST: {out_path} ({state}, {partition_count} partitions"
        + (f", exit {exit_code}" if exit_code is not None else "")
        + ")"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
