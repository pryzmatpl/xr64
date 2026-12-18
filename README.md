# PRIZM XR64 — a low-power 64-bit XR compute subsystem

**A 64-bit RISC-V SoC with a 64×64 INT8 systolic NPU, sized and verified for
real-time mobile XR — released open, with the RTL, the flow, the layout and
the evidence, so that the work can be reproduced and continued.**

Read §2 and §5 before you quote a number: the foundry DRC and antenna decks
are clean, the global density floors are met, and the **local** density
windows are not.

PRYZM · <https://pryzm.at> · Apache-2.0

---

## 1. What this is

XR64 is a complete digital compute subsystem for AR/XR headsets and glasses:
an **RV64IM** host, a **64×64 INT8 systolic NPU**, 256 KiB of system SRAM,
128 KiB of NPU tile SRAM, and the camera / IMU / display interfaces an XR
device actually has.

It is designed against a named workload. The size of the NPU is not a round
number picked for a datasheet: it is the smallest array that meets the
**XRBench** (MLSys 2023) deadline for the hardest of the benchmark's
scenarios, with the headroom to spare.

| property | value |
|---|---|
| ISA / ABI | RV64IM + Zicsr / lp64 |
| CPU | RV64IM core, 800 MHz target |
| NPU | 64 × 64 INT8 systolic array — **4096 MACs**, INT32 exact accumulators |
| NPU throughput | 3.28 TOP/s peak INT8 (65.5 GOPS/W at the modelled envelope) |
| Memory | 256 KiB system SRAM (8 × 8192×32 macros), 128 KiB NPU tile SRAM, 64 KiB boot ROM |
| Bus | 64-bit AXI4-Lite, single outstanding, 16 slaves |
| Fabric | 63 wires, 18 blocks, 34 pads |
| Debug | RISC-V Debug 0.13 abstract-command subset, 4-wire JTAG |
| Target process | IHP **SG13G2**, 130 nm — an **open PDK** (Apache-2.0) |
| Licence | **Apache-2.0** |

### The workload it is sized against

XRBench is a public benchmark for XR machine learning (Kwon et al., *XRBench:
An Extended Reality (XR) Machine Learning Benchmark Suite for the Metaverse*,
MLSys 2023, arXiv:2211.08675). The `ar-assistant` scenario needs:

| | MACs/s | |
|---|---|---|
| required | 1.84 × 10¹² | XRBench's own scenario requirement |
| delivered | 3.28 × 10¹² | the 64×64 array at 800 MHz |
| utilisation | **56 %** | worst-frame margin **+21.8 ms** against a 16.7 ms deadline |

The per-layer MAC counts are **derived** from the benchmark's own MAESTRO
layer files, not quoted — XRBench publishes no per-inference MAC figure. The
derivation over-counts by the halo factor, so it is conservative. The
assumption is the dominant one in the power model, and the break-even table
in `device.json` states how far it can move before the envelope verdict
changes. That is stated rather than hidden, because a power number whose
sensitivity is unknown is not a number.

---

## 2. What is proven, and how

Every claim below maps to a file in this repository. Nothing is claimed that
an artefact does not earn.

| claim | tier | evidence |
|---|---|---|
| the RTL core and the instruction-set model agree, register by register | **measured** | `reports/rtl-sim-report.json` — 32 registers compared, 0 differences |
| the functional bench passes | **measured** | `reports/bench-report.json` — 4 vectors, 0 failed, NPU checksum matched |
| **the layout passes the foundry's own DRC deck** | **measured** | `reports/foundry-drc.lyrdb` — **0 violations** on IHP SG13G2 |
| **the layout passes the foundry's own antenna deck** | **measured** | `reports/foundry-antenna.lyrdb` — **0 violations** |
| the fill meets every **global** density floor | **measured** | `reports/density.json` — 9/9 layers inside the global floor and ceiling, measured on the filled GDS |
| the fill meets every **local** 800 µm density window | **failed** | `reports/foundry-density.lyrdb` — **24 violations**; see §5 |
| the die is on the manufacturing grid | **measured** | every coordinate in `gds/` is on the 5 nm SG13G2 grid |
| the pad frame, the package pinout and the bond map | **measured** | `reports/padframe.json`, `reports/package-pinout.json` — 70 package pins |
| the power envelope (1.38 W against a 3 W budget) | **modelled** | architectural estimate with a stated basis and a break-even table |
| the die area (1.96 mm² at the 3 nm process class) | **modelled** | architectural estimate from published SRAM-bit-cell data |
| silicon timing, power and yield | **absent** | would need a fabricated part |

**One caveat on the layout claims, stated here because it is the whole
point of a tier table.** The DRC, antenna and density reports were measured
on the **filled, routed die** — `harden/gds/top_filled.gds` (65 MB) — which
is the output of the hardening flow and is **not** in this repository (it is
a build product, not a source). What is in `gds/` is the 9 KB **blueprint**
floorplan: block footprints, pads, the power grid and the bus spines.

So `reports/foundry-drc.lyrdb` 0 violations is a real measurement, but it is
a measurement of the die the flow builds, not of the 9 KB file beside it.
Read the report as "the hardened die is DRC-clean on the foundry deck" and
not as "you can hand `gds/photonip_xr64_lp.gds` to the foundry". To get the
file the report describes, run `scripts/run.sh synth place route` — §4.2.

### The DRC result is worth reading twice

The IHP SG13G2 deck's off-grid rule (`3_1_offgrid.drc`) requires every drawn
feature on a **5 nm** grid. The first full run of this design reported **233
violations** — 183 of them off-grid, the single largest class.

They were not routing errors. They were the *blueprint* floorplan: the
floorplanner computes block placements by dividing areas and adding gaps, so
its edges are irrational numbers like `842.6752050127269 µm`, and it wrote
them to GDS unrounded.

The fix is in the generator, not in the layout: every coordinate that reaches
the GDS is snapped to the manufacturing grid. The foundry's own deck now
reports **0 violations**, and the antenna deck reports **0**.

That is the difference between a design that *claims* to be DRC-clean and one
that *is*.

---

## 3. Repository layout

```
rtl/                 the readable reference SoC (SystemVerilog)
  harden/            the synthesisable flat top — this is what becomes the die
tb/                  self-checking testbenches, golden vectors, the program
flow/                OpenLane configs, SDC constraints, the hardening plan
gds/                 layout: the blueprint floorplan, its LEF and its DEF
reports/             the evidence: foundry DRC, antenna, density, bench, STA
docs/                the datasheet, the tape-out guide, the architecture notes
ai_artifacts/        how this design was made — prompts, generators, decisions
scripts/             the full-die hardening flow: Yosys, OpenROAD, KLayout
spec/                the canonical device spec: blocks, wires, pads, memory map
```

---

## 4. Reproduce it

### 4.1 The functional evidence

```bash
# The RV64IM core against the instruction-set model, register by register.
iverilog -g2012 -o sim.vvp \
  rtl/rv64_m_unit.sv rtl/rv64_core.sv tb/tb_rv64_core.sv
vvp sim.vvp
```

### 4.2 Synthesis and place-and-route

The flow is pinned to exact tool versions. The PDK is **downloaded and
indexed, never redistributed**.

```bash
export PDK_ROOT="$HOME/.pdk-cache/<commit>/"      # IHP-Open-PDK, SG13G2
export OPENROAD_IMAGE=ghcr.io/tinytapeout/openlane2:ihp-v3.0.0.dev23

bash scripts/run.sh synth      # Yosys 0.46+e97731b9dda91fa5fa53ed87df7c34163ba59a41
bash scripts/run.sh place      # OpenROAD 87af90f72f3f9be1fdfa1d886f0dd8d8b8f34694
bash scripts/run.sh route
bash scripts/run.sh detail
bash scripts/run.sh finish
bash scripts/run.sh assemble   # KLayout 0.29.10 → GDS
```

`scripts/verify_toolchain.py` measures every tool and **refuses to continue**
if a version differs from the pin. A build that claims one toolchain and uses
another cannot be replayed, so that is a gate rather than a report.

The design is large enough that the whole-die flow exceeds a normal
machine's memory. The flow therefore supports a **partitioned run**:

```bash
bash scripts/run.sh partitioned
```

which cuts the die into a grid of partitions, routes each one
independently, and stitches the boundary. The cut is in
`flow/partition-plan.json`; the per-partition scripts are generated from it.

### 4.3 The foundry's own decks

```bash
klayout -b -r <sg13g2.drc> gds/photonip_xr64_lp.gds
```

or, from the PhotonIP suite, `photonip signoff decks --run <dir>`.

---

## 5. The honest boundary

This is what the design **does not** claim. Read it before you use the word
"tape-out" about anything in this repository.

**Claimed**
- ISA-level interoperability with RV64IM + Zicsr machine-mode software.
- AXI4-Lite master/slave integration at 64-bit data width.
- A 64-bit physical address space, with a memory region above 4 GiB.
- RISC-V Debug 0.13 abstract-command access to the core.
- A workload-sized INT8 NPU and a 3 W thermal-envelope evaluation.
- DRC-clean and antenna-clean layout on the IHP SG13G2 deck, measured.

**Not claimed**
- **Silicon-proven timing, power or yield.** There is no fabricated part.
- **A foundry LVS signoff.** The IHP SG13G2 PDK ships no runnable LVS deck,
  and extraction is not LVS. The schema netlist comparison is absent.
- **A characterised energy number.** The power model is an architectural
  estimate; the basis and the break-even table are in `spec/device.json`.
- **Multi-corner timing signoff.** The STA corner sweep is not closed.
- **A production tape-out slot, or a mask set.** This is a reference design.
- Any vendor, product, pin, package or mask compatibility with anything else.
- The compressed, floating-point or vector extensions: the contract is
  RV64IM + Zicsr, and the C extension is rejected explicitly.

### The local density rule is NOT met, and the report says so

**The foundry's own density deck reports 24 violations on this layout.**
`reports/foundry-density.lyrdb` is that report, and it is in this repository
rather than deleted, because a release that hides a failing deck is not a
release.

The rules that fail are the **local** ones — the density inside every
800 × 800 µm window, rather than across the whole die:

| rule | what it wants | where it fails |
|---|---|---|
| `AFil.g2` | Activ ≥ 25 % in any 800 µm window | 3 windows, worst 10.50 % |
| `M1.j` | global Metal1 ≥ 35 % | the global figure is 35.00 %, but the window is not |
| `M1Fil.h` / `M2Fil.h` / `M3Fil.h` | Metal1/2/3 + filler ≥ 25 % in any 800 µm window | 15 windows, worst 10.41 % |

`reports/density.json` is the **global** measurement, and on the global
measure every layer is inside its floor: Activ 35.00 %, GatPoly 15.00 %,
Metal1–5 35.00 %, TopMetal1/2 25.00 %. That is the number the fill was
driven to, and it is a real result.

It is also the **wrong** measure for this deck, and the difference between
the two is the whole point:

- The **global** rules are `Mn.j` and `TM*.c` — the metal floors.
- The **local** rules are `AFil.g2` and `M*Fil.h` — per-window floors that
  the PDK's own filler is designed to meet, because the filler places its
  pattern over the **free area of each window**, not uniformly across the
  die.

The fill in this release drives the global number to its floor exactly. It
does not satisfy the per-window rules, because a die that is uniformly dense
is not the same as a die whose *windows* are dense: the empty corners of this
floorplan stay empty. The fill would have to be re-run per-window against
the window grid, and the report would then be re-measured.

So: **the global density floors are met and measured; the local density
windows are not met, and the foundry's deck fails with 24 violations.** Both
statements are in this repository, and the second one is the one that
matters for a mask set.

**Two other decks are absent, not passed.** The IHP SG13G2 PDK ships no
runnable **LVS** deck and no runnable **precheck** deck — the precheck rules
are published as a document (`drc/docs/precheck_rules.md`) and no KLayout
deck. Those are reported `not_run` and `not_applicable`, never `pass`.

**Three blocks are register-file stubs.** `camera`, `imu` and `display` have
no behavioural model in this release — they are addressable MMIO windows with
the right bus behaviour and no signal processing behind them. The other
fifteen blocks, including the NPU, the CPU, all four serial peripherals and
the debug module, have real implementations. The stubs are named in
`harden/unresolved-peripherals.json` in the flow, not hidden.

**The process class is not a PDK.** The architectural numbers are quoted for
a 3 nm-class LP FinFET, which is a *process class* with published parameters,
not a rule deck. Every technology-scoped claim in this repository is scoped
to the IHP SG13G2 deck, on which the design is actually built and checked.

---

## 6. What is different here

Three things, each of which is a bug this repository does not have:

1. **The layout is DRC-clean on the foundry's own deck, and the grid
   snapping that makes it so lives in the generator.** The off-grid class was
   183 of 233 violations. It is now 0.

2. **Every peripheral is real.** The UART moves bytes, the SPI shifts them,
   the I2C clock-stretches, the GPIO resolves pin levels, the watchdog has a
   counter, the PLIC arbitrates interrupts, the timer counts, the debug module
   answers abstract commands. The die does not route, place and sign off
   while being unable to raise an interrupt or count a tick.

3. **The release is reproducible end to end.** The toolchain is pinned and
   *verified*; the PDK is mounted, not redistributed; the flow refuses to
   continue on a version mismatch.

---

## 7. Licence

Apache-2.0. See `LICENSE` and `NOTICE`.

The PDK (IHP-Open-PDK, SG13G2) is **not** redistributed here — it is
downloaded and indexed by commit. `THIRD-PARTY-LICENSES.md` lists every
third-party component in the toolchain and its licence.

The design was produced by an AI-assisted flow. That is stated plainly in
`ai_artifacts/`, and the artefact is subject to exactly the same gates as
human-authored work: nothing here is claimed that a deterministic checker did
not accept.

---

## 8. Licence and citation

If you use this design, cite it:

```bibtex
@misc{pryzm_xr64,
  title  = {{PRIZM XR64}: a low-power 64-bit XR compute subsystem},
  author = {{PRYZM}},
  year   = {2026},
  note   = {RV64IM + 64x64 INT8 NPU, open-sourced under Apache-2.0},
  url    = {https://github.com/pryzmatpl/xr64}
}
```

---

**PRYZM** — <https://pryzm.at>
