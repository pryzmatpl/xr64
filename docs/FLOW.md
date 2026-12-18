# The XR64 flow

The scripts in this directory are the physical flow: Yosys for synthesis,
OpenROAD for placement, routing and STA, KLayout for the GDS stream-out and
for the foundry's own DRC deck.

They are **generated** from the device spec, and they are the same scripts
the design was built with. `flow/hardening-plan.json` is the contract they
read: the die, the macros, the pins, the memory and the partition cut.

---

## The stages

| Stage | What it does | Produces |
|---|---|---|
| `verify` | measures every tool against the pin | `reports/toolchain.json` |
| `synth` | Yosys: RTL → gates | `harden/netlist/top_netlist.v` |
| `measure` | sizes the die from the *synthesised* netlist | `reports/area.json` |
| `padframe` | builds the I/O ring and the package | `reports/padframe.json` |
| `place` | OpenROAD: floorplan, place, CTS, power grid | `harden/pnr/top_placed.odb` |
| `route` | global route | `harden/pnr/top_routed.odb` |
| `detail` | detailed route (TritonRoute) | `harden/pnr/top_detail.def` |
| `finish` | filler, fill, final DEF | `harden/pnr/top_final.def` |
| `signoff` | STA over `typ`, `slow`, `fast` | `reports/top_timing.rpt` |
| `assemble` | KLayout: DEF → GDS | `harden/gds/top_routed.gds` |
| `partitioned` | cut the die, route each part, stitch | the same, for a big die |

---

## Two ways to run it

### Whole die

```bash
bash scripts/run.sh all
```

The die is 4.01 × 7.05 mm. The router's peak memory is roughly **300 GB** —
the budget predictor refuses it on a normal machine, with its arithmetic
shown, and that refusal is a **gate**, not a warning.

### Partitioned

```bash
bash scripts/run.sh partitioned
```

The design is cut into a grid of partitions, each placed and routed
independently, and the boundary is stitched. The cut is in
`flow/partition-plan.json`; at the default edge it is **4 × 3** partitions of
1.16 × 1.63 mm, about **5 GB** of peak memory each.

The trade is a boundary: the partitions that touch carry the crossing nets,
and the stitch has to route them. The plan records how many crossings there
are (`boundaryCrossings` in the plan) and the budget prices the stitch
separately.

---

## The budget is a gate

```bash
python3 scripts/budget.py --plan flow/hardening-plan.json
```

It prints the estimated wall time, the estimated peak memory, the basis of
the estimate, and a verdict:

```
P&R budget for a 28.27 mm2 die with 393926 cells:
  estimated wall time   380.1 h (the most expensive stage, 375.8 h)
  estimated peak memory 301119 MB of 33797 MB
  basis                 extrapolated - area x19.6 (quadratic in the routing term)
  VERDICT               REFUSED - the flow is predicted to need about 301119 MB
                        and the machine has 33797 MB
```

That refusal is why the partitioned flow exists. It is not an obstacle to
work around — it is the design telling you which flow to use.

---

## The toolchain check is a gate

```bash
python3 scripts/verify_toolchain.py
```

```
  yosys      container  0.46+e97731b9dda91fa5fa53ed87df7c34163ba59a41 (pinned 0.46+…) ok
  openroad   container  87af90f72f3f9be1fdfa1d886f0dd8d8b8f34694 (pinned 87af90f…) ok
  klayout    container  0.29.10 (pinned 0.29.10) ok
  container  image      sha256:0f09f8ac… (pinned sha256:0f09f8ac…) ok
```

It exits **non-zero** on a mismatch and writes what it measured to
`reports/toolchain.json` either way. A build that claims one toolchain and
uses another cannot be replayed, so this is a gate and not a report.

---

## The PDK is mounted, not redistributed

```bash
export PDK_ROOT=/path/to/IHP-Open-PDK
```

The container mounts it at `/pdk`. The commit is recorded in
`flow/hardening-plan.json` under `pdk.pdkCommit`, so a replay uses the same
bits.

**Never copy PDK files into this repository.** A design that needs a
foundry NDA to reproduce is a commercial engagement, not an open-silicon
release.

---

## Running the flow in this tree

**Read this before you run anything.** The flow scripts read and write a
`harden/` working directory, and **this repository does not contain one** — it
is a build product, and `.gitignore` excludes it. The published tree's layout
also differs from the layout the scripts expect:

| the scripts expect | this tree has |
|---|---|
| `harden/rtl/*.sv` (the flat top) | `rtl/harden/*.sv` |
| `harden/hardening-plan.json` (the plan) | `flow/hardening-plan.json` |
| `harden/partition-plan.json` | `flow/partition-plan.json` |
| `harden/constraints/top.sdc` | `flow/top.sdc` |
| `harden/synth.sh`, `harden/<script>.py`, `harden/<stage>.tcl` | `scripts/` |
| `harden/netlist/`, `harden/pnr/`, `harden/gds/`, `harden/reports/` | created by the flow; git-ignored |

So **the flow as published is not runnable in place.** There are two ways to
reproduce the die, and they are not equivalent:

**Option A — regenerate the `harden/` tree (the supported path).** The
`harden/` layout is what the PhotonIP device pipeline emits when it generates
the device. Run the pipeline for the `photonip.xr64.lp` profile and it writes
`harden/rtl/`, `harden/hardening-plan.json`, `harden/partition-plan.json` and
`harden/constraints/top.sdc` — and the flow scripts then run unchanged. This
is the path the reports in `reports/` were produced by.

**Option B — remap the paths.** Create a `harden/` working directory and
populate it from this tree:

```bash
mkdir -p harden/rtl harden/constraints
cp rtl/harden/*.sv          harden/rtl/
cp flow/hardening-plan.json  harden/hardening-plan.json
cp flow/partition-plan.json  harden/partition-plan.json
cp flow/top.sdc              harden/constraints/top.sdc
cp scripts/*.py scripts/*.sh scripts/*.tcl harden/
```

Then `bash scripts/run.sh …` works, with two caveats: `scripts/verify_toolchain.py`
and `scripts/budget.py` resolve the plan relative to their own location, so
they find `harden/hardening-plan.json` once the copy above is in place; and
the flow still needs the PDK mounted and the pinned container.

**What this costs.** The whole-die flow needs roughly **300 GB** of peak
memory, which the budget predictor refuses on a normal machine, with its
arithmetic shown. The partitioned flow needs about **5 GB** per partition.
See §"The budget is a gate" below.

### The two OpenLane configurations

`flow/openlane.json` is the **32-bit** flow configuration, and it does not
elaborate as written: three of its `VERILOG_FILES` are not in this tree.

| `flow/openlane.json` names | in this tree? | the 64-bit equivalent |
|---|---|---|
| `rtl/picorv32.v` | **no** | — |
| `rtl/rv32imc_core.sv` | **no** | `rtl/rv64_core.sv` (+ `rtl/rv64_m_unit.sv`) |
| `rtl/photonip_xr64_lp_rv32imc_wrapper.sv` | **no** | `rtl/photonip_xr64_lp_rv64im_wrapper.sv` |
| the other eight entries | yes | unchanged |

The corrected list, for the 64-bit core that actually ships:

```json
"VERILOG_FILES": [
  "dir::rtl/photonip_xr64_lp_constants.svh",
  "dir::rtl/photonip_xr64_lp_pkg.sv",
  "dir::rtl/photonip_xr64_lp_axi_if.sv",
  "dir::rtl/photonip_xr64_lp_axi_memory.sv",
  "dir::rtl/photonip_xr64_lp_axi_regfile.sv",
  "dir::rtl/photonip_xr64_lp_npu_flat.sv",
  "dir::rtl/photonip_xr64_lp_npu.sv",
  "dir::rtl/rv64_m_unit.sv",
  "dir::rtl/rv64_core.sv",
  "dir::rtl/photonip_xr64_lp_rv64im_wrapper.sv",
  "dir::rtl/photonip_xr64_lp_crossbar.sv",
  "dir::rtl/photonip_xr64_lp.sv"
]
```

**And the socket has no provider.** `rtl/photonip_xr64_lp_rv64im_wrapper.sv`
instantiates `rv64im_core`, and **no module by that name exists in this
tree** — the reference core's module name is `photonip_rv64_core`. The
readable reference SoC under `rtl/` therefore does not elaborate as a whole:
the wrapper is a **socket** for an externally selected core, and the socket's
port list is the integration contract.

The flat top does not have that problem. `rtl/harden/photonip_xr64_lp_flat.sv`
instantiates `photonip_rv64_core` directly, and every module the flat top
instantiates **is** in `rtl/harden/` — which is why the CI elaborates the flat
top and not the readable reference SoC.

`flow/openlane-npu.json` — the block-level NPU configuration — names one file,
`rtl/photonip_xr64_lp_npu_flat.sv`, which is in the tree. **That one is
correct**, and it is the configuration that can be run without an external
core.

### The evidence is frozen

The reports under `reports/` are **frozen bytes**, not regenerated numbers,
and the release procedure pins their digests. The reason is in
[`RELEASING.md`](RELEASING.md) §"Why the evidence is frozen": the device run
is machine-specific and its artefacts carry the host that measured them, so a
gate that demanded a byte-identical re-run would fail on every machine.

The practical consequence for this document: **the flow's outputs are not
regenerated by the flow above**, they are the outputs of the run the evidence
came from. If you re-run the flow, you get a *new* die, and the reports in
`reports/` will not match it until they are re-measured and re-published.

---

## Two scripts worth reading

### `padframe.py` — the I/O ring and the package

It builds the pad ring's geometry, places the cells on the four die edges,
connects their terminals to the top-level nets, emits the package pinout and
the bond map, and writes the per-partition landing pins.

It reads the tie-high net **out of the synthesised netlist**, because a net
that a tie cell drives is the only honest way to tie an enable high — an
invented net name would be a signal with no driver.

### `measure_area.py` — the die is sized by the design, not by an estimate

The die is measured from the **synthesised netlist** and the library, not
from the spec's floorplan. The spec's floorplan is a floor — it has to hold
the fixed macros — and the design that was actually synthesised is bigger.

That is why the physical die is 28.3 mm² when the architectural estimate for
the 3 nm process class says 1.96 mm²: different processes, and the physical
one is bound to the deck that has rule files.

---

## The stage ledger

Every stage records its exit code and the digests of its artefacts in
`harden/reports/stage-ledger.json`. A stage counts as passed only if its
own exit code was zero **and** its artefacts are still on disk, verified by
digest.

A ledger that says a stage passed but whose output was deleted is not a
passed stage — and a re-run resumes from the ledger rather than restarting.
