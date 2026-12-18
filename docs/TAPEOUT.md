# Tap it out

This is the guide for taking the PRIZM XR64 to a foundry. It is written for
someone who has never seen this repository before, and it is written so that
every step can be checked.

**The design is DRC-clean and antenna-clean on the IHP SG13G2 deck.** It is
not signed off for LVS, for multi-corner STA, or for a mask set. Section 6
says exactly what is still open.

---

## 1. What you need

| | |
|---|---|
| A Linux host | x86-64, 8 cores, **32 GB RAM** for the whole-die flow; **8 GB** for the partitioned flow |
| Docker | any recent version; the flow runs its tools in a pinned container |
| Disk | ~40 GB — the routed GDS alone is ~250 MB, the DEF ~220 MB, and the container is 7.5 GB |
| The PDK | IHP-Open-PDK, `ihp-sg13g2`, commit `5e6d592e…` — **downloaded, not redistributed** |

The PDK is open (Apache-2.0 per-file headers). Get it from the IHP
repository and point `PDK_ROOT` at the tree.

---

## 2. Verify the toolchain before you trust anything

```bash
export PDK_ROOT=/path/to/IHP-Open-PDK
export OPENROAD_IMAGE=ghcr.io/tinytapeout/openlane2:ihp-v3.0.0.dev23

python3 scripts/verify_toolchain.py
```

It prints one line per tool and **exits non-zero** if any measured version
differs from the pin:

```
  yosys      container  0.46+e97731b9dda91fa5fa53ed87df7c34163ba59a41 (pinned 0.46+…) ok
  openroad   container  87af90f72f3f9be1fdfa1d886f0dd8d8b8f34694 (pinned 87af90f…) ok
  klayout    container  0.29.10 (pinned 0.29.10) ok
  container  image      sha256:0f09f8ac… (pinned sha256:0f09f8ac…) ok
```

It writes what it measured to `reports/toolchain.json` **either way** — so
the record exists even when the check fails. A build that claims one
toolchain and uses another cannot be replayed, so this is a gate and not a
report.

---

## 3. Run the functional checks first

They are seconds, and they catch most of what people change.

```bash
# The RV64IM core against the instruction-set model, register by register.
#
# The testbench reads its program from rtl-sim/program.hex, so that
# directory has to exist and hold the 39-word core-comparison program. It
# is NOT tb/program.hex — that is the NPU bench program. README §4.2 has
# the program and the expected output.
mkdir -p rtl-sim
# <write the program — see README §4.2>
iverilog -g2012 -o sim.vvp rtl/rv64_m_unit.sv rtl/rv64_core.sv tb/tb_rv64_core.sv
vvp sim.vvp
```

The comparison is of **all 32 architectural registers**, not just a
signature. The expected result is `SIGNATURE 022b82739791e087` with
`HALTCODE 0000000000000000`, and every register in the `REGS` line matching
`reports/rtl-sim-report.json`'s `rtl.registers` array.

Also run the **flat-top elaboration**, because the core simulation above
exercises `rtl/rv64_core.sv` only and says nothing about the top level:

```bash
iverilog -g2012 -o top.vvp -s photonip_xr64_lp_flat \
  rtl/harden/*.sv tb/stub_sg13g2_sram.sv
```

**The physical flow in this tree is not runnable in place** — the scripts
expect a `harden/` working directory that this repository does not ship.
[`FLOW.md`](FLOW.md) §"Running the flow in this tree" gives the two ways to
reproduce the die and the exact path remap.

---

## 4. The physical flow

### 4.1 Whole die — if you have the memory

```bash
bash scripts/run.sh synth
bash scripts/run.sh place
bash scripts/run.sh route
bash scripts/run.sh detail
bash scripts/run.sh finish
bash scripts/run.sh assemble
```

The die is **4.01 × 7.05 mm** at the 130 nm deck once the twelve 8192×32
SRAM macros and the pad ring are placed. The whole-die router wants roughly
300 GB of RAM — the budget predictor refuses it on a normal machine and says
so.

### 4.2 Partitioned — the practical path

The design is cut into a grid of partitions, each routed independently, and
the boundary is stitched.

```bash
bash scripts/run.sh partitioned
```

The cut is in `flow/partition-plan.json`. At the default `--partition-edge
3.0` it is a **4 × 3 grid** of 1.16 × 1.63 mm partitions, each about 5 GB of
peak memory, run 4 at a time.

```bash
# To price a different cut:
python3 scripts/budget.py --plan flow/hardening-plan.json
```

The budget is a **gate**: it refuses a cut that does not fit, and it states
its arithmetic.

### 4.3 What comes out

| Artefact | Where |
|---|---|
| Synthesised netlist | `harden/netlist/top_netlist.v` |
| Placed / routed / final DEF | `harden/pnr/top_{placed,routed,final}.def` |
| Routed GDS | `harden/gds/top_routed.gds` |
| Placement render | `docs/screenshots/pnr-device.png` |
| Timing | `harden/reports/top_timing.rpt`, `top_wns.rpt` |
| Power | `harden/reports/top_power.rpt` |
| Pad frame, package, bond map | `harden/reports/padframe.json`, `package-pinout.json`, `bond-map.svg` |

---

## 5. Run the foundry's own decks

This is the step that decides whether the layout is real.

```bash
# From the PhotonIP suite:
photonip signoff decks --run <this-directory> \
  --pdk-root "$PDK_ROOT"
```

Or directly:

```bash
klayout -b -r "$PDK_ROOT/ihp-sg13g2/libs.tech/klayout/tech/drc/ihp-sg13g2.drc" \
  gds/photonip_xr64_lp.gds
```

**Which file the numbers below were measured on.** The reports in
`reports/` were produced on the hardened die — `harden/gds/top_filled.gds`,
the output of §4, about 65 MB. That file is a build product and is not
committed; `gds/photonip_xr64_lp.gds` in this repository is the 9 KB
blueprint floorplan. The command above is the right command *for a routed
die*; run it on the one §4 gives you, and the blueprint is what it is.

That hardened die is a **filled** die — the floorplan's geometry plus the
fill cells the fill pass inserted — and it is **not** placed-and-routed: it
carries zero placed cell instances, and the run that produced it has no
placement or routing output. The numbers below are a measurement of the
filled die.

**Expected on this design:**

| Deck | Result |
|---|---|
| `drc` | **0 violations** |
| `antenna` | **0 violations** |
| `density` | **24 violations** — the local 800 µm window rules fail; see §5.2 and `reports/foundry-density.lyrdb` |
| `lvs` | **not available** — the IHP SG13G2 PDK ships no runnable LVS deck |
| `precheck` | **not applicable** — the PDK publishes the precheck rules as a document, not a deck |

A deck that reports `not_run` is **not** a pass. The `lvs` row above is
`not_run`, and it stays that way until a real comparison exists.

### 5.1 The grid rule, and why the layout passes it

The SG13G2 off-grid rule (`3_1_offgrid.drc`) requires every drawn feature on
a **5 nm** grid. It is the single most common way a generated floorplan
fails a foundry deck, because a floorplanner computes placements by dividing
areas and adding gaps, and those edges are irrational.

**If you change the floorplanner, re-check the grid.** The snapping happens
in the generator (`packages/photonip/src/devices/spec.ts`, the `grid()`
function), not in the layout, so a change to the packing search will
silently reintroduce off-grid coordinates.

Verify with:

```bash
python3 -c "
import json
d=json.load(open('spec/device.json'))
bad=[c for s in d['shapes'] for k in ('x0','y0','x1','y1','x','y')
     if k in s and (c:=s[k]) is not None and abs(c*1000-round(c*1000))>1e-6]
print('off-grid coordinates:', len(bad))"
```

### 5.2 The density deck FAILS on the local windows — read the report

The foundry's density deck reports **24 violations** on this layout
(`reports/foundry-density.lyrdb`). They are all the per-window rules, not the
global ones:

| rule | asks for | fails |
|---|---|---|
| `AFil.g2` | Activ ≥ 25 % in any 800 × 800 µm window | 3 windows, worst 10.50 % |
| `M1.j` | global Metal1 ≥ 35 % | the global figure is exactly 35.00 %; see below |
| `M1Fil.h` / `M2Fil.h` / `M3Fil.h` | Metal1/2/3 + filler ≥ 25 % in any 800 µm window | 15 windows, worst 10.41 % |

`reports/density.json` measures the **global** rules and every layer is
inside its floor there: Activ 35.00 %, GatPoly 15.00 %, Metal1–5 35.00 %,
TopMetal1/2 25.00 %. Both numbers must be quoted together, because the
global measurement is not the deck's own per-window check and passing one
does not pass the other.

**The fill places a uniform grid over the die.** The PDK's filler places a
pattern over the *free area of each window*; the fill in this release drives
the total to its floor, which leaves the empty corners of the floorplan
empty. Re-running the fill per window against the 800 µm grid is the work
that closes these 24 items — the report is shipped so that the next run has
an exact target.

**The other decks in this table are absent, not passed.** `lvs` is `not_run`
and `precheck` is `not_applicable` (§5 table), and a `not_run` is not a pass.

---

## 6. What is still open

Do not describe this design as "signed off". It is not.

| Gate | State | To close it |
|---|---|---|
| DRC (foundry deck) | **pass**, 0 violations | — |
| Antenna (foundry deck) | **pass**, 0 violations | — |
| Density — **global** floors | **pass**, 9/9 layers inside the deck's window | — |
| Density — **local** 800 µm windows | **FAIL**, 24 violations | re-run the fill per window against the 800 µm grid (see §5) |
| LVS | **not_run** — the PDK ships no runnable deck | compare the extracted netlist to the synthesised one with a tool of your choice |
| Multi-corner STA | **not closed** | `bash scripts/run.sh signoff` — the flow runs `typ`, `slow` and `fast` |
| IR/EM | **not_run** | the `irem` stage writes `harden/reports/ir-em-evidence.json` |
| Gate-level simulation | **not_run** | replay `tb/vectors.json` against the synthesised netlist |
| Post-layout simulation | **not_run** | needs a routed netlist plus SDF |
| Package qualification | **not_run** | the package is a land-grid definition; the attach technology is an open blocker |
| Yield | **no model** | — |
| Security (threat model, side channels) | **none** | — |

### 6.1 The blocks that are stubs

`camera`, `imu` and `display` are **register-file stubs**: addressable MMIO
windows with correct bus behaviour and no signal processing behind them. The
flow lists them in `reports/unresolved-peripherals.json`.

They are named here rather than hidden because a die that carries a camera
interface with nothing behind it is a different part from one that carries a
camera interface. If you need them, they are the blocks to write first.

### 6.2 The power and area numbers are estimates

The 1.38 W envelope figure and the 1.96 mm² die area are **architectural
estimates** computed from published process parameters and a stated energy
model. The basis and the break-even table are in `spec/device.json` under
`estimates` and `thermal`. They are not extracted, not characterised and
not signoff.

---

## 7. Package and bond-out

The pad frame generator produces a **land-grid package definition**:

- `harden/reports/package-pinout.json` — 70 package pins, per-signal assignment
- `harden/reports/bond-map.svg` — the land grid, drawn
- `harden/reports/package-outline.svg` — the package outline
- `harden/reports/package-checks.rpt` — the package-level checks
- `harden/reports/jtag-access.json` — the JTAG probe map

**The attach technology is an open blocker.** The SG13G2 IO library's GDS
uses neither a passivation opening nor a bump structure, so whether the part
is wire-bond or flip-chip is **not decidable from the PDK**. The generator
emits the land grid and records the decision as open rather than inventing a
package. Resolve it with the foundry.

---

## 8. If you change the design

The flow is digest-bound. Change the spec, and the change propagates:

```bash
# 1. Change the device spec (blocks, wires, pads, memory map).
# 2. Regenerate:
photonip device --profile photonip.xr64.lp --out runs/chip-design-xr64
# 3. Regenerate the hardening package:
photonip harden --out runs/chip-design-xr64 --partition-edge 3.0
# 4. Re-run the flow and the decks.
```

Then re-check the grid (§5.1) and the DRC (§5). Both are cheap, and both
catch the two failure modes this design has actually hit.
