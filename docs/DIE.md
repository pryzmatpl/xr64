# PRIZM XR64 — the die, as built

**Device** `photonip.xr64.lp` · **Process** IHP SG13G2 (130 nm, open PDK) ·
**Die** 4554.001 × 7471.001 µm (4.55 × 7.47 mm) ·
**Top cell** `photonip_xr64_lp_hardened_routed`

> This document describes the **die that was actually built** — the routed
> GDSII shipped as **`gds/top_routed.gds.gz`** (48,379,047 B, sha256
> `6e774ccf…`) and as the release asset of the same name — and every number in
> it is read out of an artefact in this repository. The gzipped die in the tree
> decompresses to the 347,747,722 B original, sha256 `d92051af…`; prove both
> digests yourself with `scripts/verify-routed-die.sh`. Where a check did
> not run, it says **`not_run`**; where a check failed, it says **`fail`** and names the file.
> Nothing here is estimated.

---

## 1. What this die is

The XR64 is a 64-bit RISC-V compute subsystem for AR/XR headsets: an RV64IM
host, a 64 × 64 INT8 systolic NPU, and the SRAM the workload needs. It was
designed as a **reference device** against a named workload, then hardened
through a full physical flow — synthesis, floorplan, placement, global route,
detailed route, power grid, stream-out.

The routed die is the result of that flow. It ships as the release asset
`top_routed.gds.gz` — GitHub rejects a file over 100 MiB in the repository
tree, and the die is 347,747,722 B — and its digest record is
`reports/routed-die-asset.manifest.json` (the same record, byte for byte, as
`gds/routed-die.gds.gz.manifest.json`). It is **placed and routed**:
903,269 routed segments across six metal layers, 836,727 vias, 93,036 nets,
1,179,369 placed instances.

| | value | source |
|---|---|---|
| Die size | 4554.001 × 7471.001 µm | `reports/stream-check.json` |
| Top cell | `photonip_xr64_lp_hardened_routed` | `reports/stream-check.json` |
| Shapes in the streamed GDS | 1,802,842 | `reports/stream-check.json` |
| Cells / references | 232 / 2,232,650 | `reports/stream-check.json` |
| Off-grid vertices | **0** | `reports/stream-check.json` |
| Dangling references | **0** | `reports/stream-check.json` |
| Standard cells | 74,882 | `reports/area.json` |
| Standard-cell area | 1.6484 mm² | `reports/area.json` |
| Macro (SRAM) area | 11.28 mm² | `reports/area.json` |
| Core area | 28.036 mm² | `reports/area.json` |
| Placed instances | 1,179,369 | `docs/images/routed-counts.json` |
| Routed segments | 903,269 | `docs/images/routed-counts.json` |
| Vias | 836,727 | `docs/images/routed-counts.json` |
| Nets | 93,036 | `docs/images/routed-counts.json` |

### The metal stack, as routed

Read out of the DEF that was rendered:

| layer | routed segments |
|---|---|
| Metal1 | 61,327 |
| Metal2 | 565,905 |
| Metal3 | 240,212 |
| Metal4 | 31,497 |
| Metal5 | 4,124 |
| TopMetal1 | 201 |
| TopMetal2 | 3 |

The distribution is the shape of the design: Metal1 and Metal2 carry the
local interconnect, Metal3 the block-level buses, and Metal4/Metal5/TopMetal
are the **power grid and the long routes** — few segments, wide metal.

---

## 2. The toolchain that built it

| tool | version |
|---|---|
| OpenROAD | `87af90f72f3f9be1fdfa1d886f0dd8d8b8f34694` |
| Yosys | `0.46+e97731b9dda91fa5fa53ed87df7c34163ba59a41` |
| KLayout | `0.29.10` |
| Container | `ghcr.io/tinytapeout/openlane2:ihp-v3.0.0.dev23` |
| PDK | `ihp-sg13g2` @ `5e6d592e4002946a4616f798c357f0f3c06cf3b6` |

Source: `reports/toolchain.json`. The PDK is an **open** PDK (Apache-2.0);
the PDK files are downloaded and indexed, never redistributed here.

---

## 3. The pictures

Every picture is rendered from the bytes in `gds/top_routed.gds.gz` and the
placement in the run's DEF — nothing is a mock-up. The captions are **derived
from the counts read out of the rendered file**, so they cannot carry another
device's numbers.

| picture | what it shows |
|---|---|
| `routed-die.png` | the whole die as the metal stack, with the pad ring |
| `routed-metal.png` | 30 × 30 µm of the standard-cell array, as metal |
| `routed-core.png` | 300 × 200 µm of the standard-cell array, as a routing view — the wires coloured by the layer they are on |
| `routed-placement.png` | the whole die as a placement: the SRAM macros named, the standard-cell rows around them |
| `routed-counts.json` | the metadata sidecar: what each picture was drawn from, and what was counted out of it |

Regenerate them:

```bash
bash scripts/photonip-shots/make-routed-shots.sh \
  runs/four-chip-showcase/xr64-64/harden docs/images/photonip-xr64
```

The renderer needs KLayout's Python bindings (`klayout.db`, `klayout.lay`),
which live in the chip-toolchain container.

---

## 4. What is signed off, and what is not

This is the part that matters to anyone deciding whether to trust the die.

### Passes

| check | result | evidence |
|---|---|---|
| GDS streams back in clean and on grid | **pass** — 1,802,842 shapes, self-contained, 0 off-grid vertices, 0 dangling refs | `reports/stream-check.json` |
| Abstract matches the die | **pass** — LEF 4554 × 7471 µm = GDS 4554.001 × 7471.001 µm | `reports/gates.md` |
| Hardening flow executed | **pass** — state `assembled` | `reports/hardening-report.json` |
| Tape-out package closure | **pass** — manifest digest matches the GDS; top cell and die size match | `reports/package.json` |
| Functional bench | **pass** — 4 vectors | `reports/bench-report.json` |
| RTL functional simulation | **pass** | `reports/rtl-sim-report.json` |
| Electrical rule checks (well, latch-up) | **pass** — 4 tables clean | `reports/gates.md` |

### Fails — stated, not softened

| check | result | evidence |
|---|---|---|
| **Power grid connectivity** | **FAIL** — the core `VDD` and `VSS` rails report **not connected**, and the I/O supply is not either. 795 unconnected `VDD` nodes, 782 unconnected `VSS` nodes. | `reports/pdn-check.json`, `reports/pdn-vdd.rpt`, `reports/pdn-vss.rpt` |
| **Antenna** | **FAIL** — 735 net / 1003 pin violations | `reports/antenna-check.rpt` |
| **Timing** | **FAIL** — WNS **−9.6351 ns**, TNS **−19,477.17 ns**. The worst path is `_114938_/Q → _115065_/D`; a second path into the SRAM address port is −0.31 ns. | `reports/top_wns.rpt`, `reports/top_timing.rpt` |
| **Density** | **FAIL** — every routed layer is outside the foundry limit (Metal2 6.24 %, Metal3 9.32 %, Metal4 23.37 %, Metal5 4.65 %, TopMetal1 4.08 %, TopMetal2 2.79 %) and there is no fill record. | `reports/density.json`, `reports/gates.md` |
| **Foundry DRC** | **FAIL** — 233 items: `metal1_drw_Offgrid`, `Slt.c.M1`, `topmetal2_drw_Offgrid`, `Slt.c.M2`, `metal2_drw_Offgrid`, `Slt.c.TM2` | `reports/gates.md` |
| **IR / EM** | **not_run** — the pinned OpenROAD's IR solver segfaults in `psm::PDNSim::analyzePowerGrid`. **No IR drop number exists for this design.** | `reports/gates.md` |

### Not run

| check | why |
|---|---|
| LVS | the layout extracts cleanly with 0 errors, but there is no schematic netlist to compare against — extraction is not LVS |
| Post-synthesis gate-level simulation | no `gate-level.json` |
| Post-layout simulation | no `post-layout.json` |
| Human sign-off (`G-R1-SIGNOFF`) | **no tool can produce this.** It needs an accountable human to sign. |

### One measurement defect worth naming

The foundry DRC, density and antenna decks in this release were run against
the **9 KB floorplan** GDS (`photonip_xr64_lp.gds`, 1396 × 1396 µm, 158
polygons) — **not** the routed die. The deck logs under
`harden/tapeout/decks/*/` say so in their own first line. Those verdicts are
therefore statements about the floorplan, not about the routed die, and
they are listed above as fails on the floorplan they actually measured.

**The decks must be re-run against the routed die (`gds/top_routed.gds.gz`) before any of those
numbers is quoted as a property of the routed die.** That re-run is the first
item of the remaining work, and this document does not pretend otherwise.

---

## 5. The work that remains

1. **Re-run the IHP decks against the routed GDS.** The current verdicts
   describe the wrong geometry.
2. **Fix the power grid.** `core VDD/VSS not connected` is the first blocker.
3. **Fill the six under-density layers**, then re-measure.
4. **Fix the antenna violations** (735 nets, 1003 pins).
5. **Close the timing.** −9.64 ns on one path is a real timing failure, not a
   report artefact.
6. **Produce the schematic netlist**, so LVS is a comparison.
7. **Human sign-off.** Until then this is a routed die, not a tape-out.

---

## 6. Licence and provenance

Apache-2.0. The RTL, the flow, the reports and the AI provenance are all in
this repository; the PDK is downloaded, never redistributed. See `LICENSE`,
`NOTICE` and `ai_artifacts/PROVENANCE.md`.
