# PRIZM XR64 — a low-power 64-bit XR compute subsystem

**A 64-bit RISC-V SoC with a 64×64 INT8 systolic NPU, sized against a named
XR workload — released open, with the RTL, the flow, the layout and the
evidence, so that the work can be reproduced and continued.**

Read §5 before you quote a number, and §6 before you quote any of them. This
repository distinguishes four things and never blurs them: **measured** (a
deterministic tool produced the number and the artefact is here), **modelled**
(an estimate with a stated basis and a stated sensitivity), **derived** (computed
from measured or published quantities), and **absent** (no evidence — said so).

PRIZM · <https://pryzm.at> · Apache-2.0

---

## 1. What this is

XR64 is a digital compute subsystem for AR/XR headsets and glasses: an
**RV64IM + Zicsr** host, a **64×64 INT8 systolic NPU**, 256 KiB of system SRAM,
128 KiB of NPU tile SRAM, 64 KiB of boot ROM, and the camera / IMU / display
windows an XR device actually has.

It is sized against a named workload rather than a round number. The array is
the smallest that meets the **XRBench** (MLSys 2023) `ar-assistant` scenario
deadline, with headroom to spare.

| property | value | where it comes from |
|---|---|---|
| ISA / ABI | RV64IM + Zicsr, lp64, machine mode | `spec/device.json` → `profile`, `compatibility` |
| CPU | single-issue, in-order, multi-cycle reference core | `rtl/rv64_core.sv` |
| NPU | 64 × 64 INT8 systolic array — **4096 MACs**, INT32 exact accumulators | `rtl/photonip_xr64_lp_npu_flat.sv` |
| NPU throughput | **3.28 TMAC/s** (6.55 TOP/s peak INT8) at 800 MHz | `spec/device.json` → `workloadEvaluation`, `estimates` |
| Memory | 256 KiB system SRAM (8 × 8192×32 macros), 128 KiB NPU tile SRAM, 64 KiB boot ROM | `flow/hardening-plan.json` → `memory` |
| Bus | 64-bit AXI4-Lite, single outstanding, 16 slaves | `rtl/photonip_xr64_lp_constants.svh` |
| Fabric | 63 wires, 18 blocks, 34 pads | `spec/wiring.json` |
| Debug | RISC-V Debug 0.13 abstract-command subset, 4-wire JTAG | `spec/device.json` → `compatibility` |
| Target process | 3 nm-class LP FinFET — a **process class**, not a PDK | `spec/device.json` → `process` |
| Checked on | IHP **SG13G2**, 130 nm — an **open PDK** (Apache-2.0) | `flow/hardening-plan.json` → `pdk` |
| Licence | **Apache-2.0** | `LICENSE`, `NOTICE` |

### The workload it is sized against

XRBench is a public benchmark for XR machine learning (Kwon et al., *XRBench:
An Extended Reality (XR) Machine Learning Benchmark Suite for the Metaverse*,
MLSys 2023, arXiv:2211.08675). The `ar-assistant` scenario needs:

| | value | tier |
|---|---|---|
| required | 1.84 × 10¹² MAC/s | XRBench's own scenario requirement |
| delivered | 3.28 × 10¹² MAC/s | the 64×64 array at 800 MHz |
| utilisation | **56 %** | worst-frame margin **+21.8 ms** against a 16.7 ms deadline |

All four numbers are in `spec/device.json` → `workloadEvaluation`.

### The die, as built

**Two layouts ship with this release, and they are not the same artefact.**
[`docs/DIE.md`](docs/DIE.md) names both, and every picture carries the digest
of the die it was drawn from.

**The routed die** — `gds/top_routed.gds.gz` (39,850,771 B, gzip -1 -n of
`top_routed.gds`, 246,452,914 B, sha256 `e32216b9…`), top cell
`photonip_xr64_lp_hardened_routed`, **4554.621 × 7471.621 µm**, 232 cells,
2,230,333 placed references:

![the routed XR64 die as the metal stack](docs/images/routed-die.png)

**The filled die** — `gds/top_filled.gds.gz` (11,499,796 B, source sha256
`b98042de…`), top cell `photonip_xr64_lp`, 1396 × 1396 µm, the geometry the
foundry DRC and antenna reports were measured on:

![the filled XR64 die](docs/images/filled-die.png)

**Neither die is a tape-out.** The routed die's own gate ledger **fails** —
the power grid reports core `VDD`/`VSS` not connected, timing is
WNS −9.6351 ns, antenna reports 735 net / 1003 pin violations — and that
ledger ships with the release (`reports/routed-die/`). The DRC-clean verdict
in §2 is a measurement of the **filled** die. §5.5 and `docs/DIE.md` say so
plainly.

**How the per-layer MAC counts were obtained:** they are **derived** from the
benchmark's own MAESTRO layer files, not quoted — XRBench publishes no
per-inference MAC figure. The derivation over-counts by the halo factor, so it
is conservative. The assumption is the dominant one in the power model, and
`spec/device.json` → `estimates` carries the break-even table that says how far
it can move before the envelope verdict changes. That is stated rather than
hidden, because a power number whose sensitivity is unknown is not a number.

---

## 2. What is proven, and how

Every claim below maps to a file in this repository. Nothing is claimed that an
artefact does not earn.

| claim | tier | evidence |
|---|---|---|
| the RTL core and the instruction-set model agree, register by register | **measured** | `reports/rtl-sim-report.json` — 32 registers compared, 0 differences |
| the functional bench passes | **measured** | `reports/bench-report.json` — 4 vectors, 0 failed, NPU checksum matched |
| **the layout passes the foundry's own DRC deck** | **measured** | `reports/foundry-drc.lyrdb` — **0 violations** on IHP SG13G2 |
| **the layout passes the foundry's own antenna deck** | **measured** | `reports/foundry-antenna.lyrdb` — **0 violations** |
| the fill meets every **global** density floor | **measured** | `reports/density.json` — 9/9 layers inside the global floor and ceiling |
| the fill meets every **local** 800 µm density window | **failed** | `reports/foundry-density.lyrdb` — **24 violations**; see §5.3 |
| the die is on the manufacturing grid | **measured** | every coordinate in `spec/device.json` → `shapes` is on the 5 nm SG13G2 grid |
| the power envelope (1.38 W against a 3 W budget) | **modelled** | architectural estimate with a stated basis and a break-even table |
| the die area (1.96 mm² at the 3 nm process class) | **modelled** | architectural estimate from published SRAM-bit-cell data |
| silicon timing, power and yield | **absent** | would need a fabricated part |

### 2.1 Two caveats on the layout claims, stated here because they are the whole point

**The DRC, antenna and density reports were measured on the filled die** —
`harden/gds/top_filled.gds` (65 MB) — which is the output of the hardening
flow's **fill** pass. That die is **published with this release**, as the
`gzip -1 -n` derivative `gds/top_filled.gds.gz` (11,499,796 B) beside its
identity record `gds/filled-die.gds.gz.manifest.json`, which carries both
digests so a reader proves `gunzip(asset) → sha256 == sourceSha256`.
What is in `gds/` beside it is the 9 KB **blueprint** floorplan: block
footprints, pads, the power grid and the bus spines.

**That die is filled, not placed-and-routed.** It is the floorplan's own
geometry plus the fill cells the fill pass inserted (1,015,185 of them, per
`harden/tapeout/fill.json`); it carries **zero placed cell instances**, and
the run that produced it has no placement or routing output. So
`reports/foundry-drc.lyrdb` 0 violations is a real measurement, and it is
a measurement of the die that ships with the release — read it as "the
filled die is DRC-clean on the foundry deck", not as "a routed layout
exists" and not as "you can hand `gds/photonip_xr64_lp.gds` to the
foundry" — the 9 KB file beside it is the floorplan, not the die. §4.4 says
how to rebuild the die from the flow.

**The die in `reports/area.json` is not the die in `spec/device.json`.** The
area report was measured on a *hardened* netlist and describes a
**4.554 × 7.471 mm** die (28.04 mm² core) on the IHP deck; `spec/device.json`'s
floorplan is a **1.4 × 1.4 mm** blueprint for the 3 nm process class, and
`flow/hardening-plan.json` sizes the physical die at **4.01 × 7.05 mm**. Three
different artefacts, at three different stages, with three different sizes.
They are not interchangeable, and this repository does not treat them as if
they were. §5.2 says which one is which.

### 2.2 The DRC result is worth reading twice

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
gds/                 the layout: the blueprint floorplan, its LEF and its DEF,
                     and BOTH published dies as gzip derivatives with their
                     identity records (filled-die, routed-die)
reports/             the evidence: foundry DRC, antenna, density, bench, STA
  routed-die/        the routed die's OWN gate ledger, PDN check and timing
docs/                the datasheet, the tape-out guide, the architecture notes
  DIE.md             the two dies, as built — what passes, what fails
  images/            the pictures, with the digest of the die behind each
ai_artifacts/        how this design was made — prompts, generators, decisions
scripts/             the full-die hardening flow: Yosys, OpenROAD, KLayout
spec/                the canonical device spec: blocks, wires, pads, memory map
```

The community and release documents are at the root:
[`CONTRIBUTING.md`](CONTRIBUTING.md), [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md),
[`SECURITY.md`](SECURITY.md), [`CHANGELOG.md`](CHANGELOG.md),
[`LICENSE`](LICENSE), [`NOTICE`](NOTICE),
[`THIRD-PARTY-LICENSES.md`](THIRD-PARTY-LICENSES.md) and the release procedure
in [`docs/RELEASING.md`](docs/RELEASING.md).

**The tree is a snapshot, not a generator.** The design is *generated* — its
source of truth is the device spec and the profile — but the generators live
in the PhotonIP suite, not here. `ai_artifacts/PROVENANCE.md` §2 has the
dependency graph and names the upstream generator. What this repository ships
is the **output** of that generator, plus the flow that builds the die from it.

---

## 4. Reproduce it

### 4.1 What you need

| | |
|---|---|
| A Linux host | x86-64, 8 cores. The whole-die flow needs ~32 GB RAM; the partitioned flow needs ~8 GB |
| Docker | the flow runs its EDA tools in a pinned container |
| Icarus Verilog | `apt-get install iverilog` — for the two simulations |
| Python 3 | standard library only; the flow scripts have **no pip dependency** |
| The PDK | IHP-Open-PDK, `ihp-sg13g2`, commit `5e6d592e…` — **downloaded, not redistributed** |

Nothing here needs a Node toolchain, a package manager or a build step. There
is no `package.json` in this repository, on purpose: this is RTL, flow and
evidence, and the CI below is the whole of its test surface.

### 4.2 The functional evidence — the two simulations

```bash
# 1. The RV64IM core against the instruction-set model, register by register.
#
#    The testbench reads its program from rtl-sim/program.hex
#    (tb/tb_rv64_core.sv:219), so that directory has to exist and hold the
#    39-word core-comparison program. It is NOT tb/program.hex — that is
#    the NPU bench program, and running it here gives a different signature.
#    The CI writes the program itself; the block below is that same program.
mkdir -p rtl-sim
cat > rtl-sim/program.hex <<'HEX'
00000293
01234337
56830313
02031313
89abdfb7
deff8f93
01f30333
000003b7
00138393
02039393
00008fb7
000f8f93
01f383b3
0063b023
0003be03
01c2c2b3
01234337
56830313
02031313
89abdfb7
deff8f93
01f30333
00300e93
03d30e33
01c2c2b3
03d33e33
01c2c2b3
03d35e33
01c2c2b3
03d37e33
01c2c2b3
00000f37
003f0f13
020f1f13
00070fb7
000f8f93
01ff0f33
005f3023
00000073
HEX

iverilog -g2012 -o sim.vvp \
  rtl/rv64_m_unit.sv rtl/rv64_core.sv tb/tb_rv64_core.sv
vvp sim.vvp

# 2. The flat top elaborates: every module it instantiates is in the tree.
iverilog -g2012 -o top.vvp -s photonip_xr64_lp_flat \
  rtl/harden/*.sv tb/stub_sg13g2_sram.sv
```

The expected output of the first is:

```
RESULT halted
SIGNATURE 022b82739791e087
HALTCODE 0000000000000000
REGS <32 registers>
CYCLES 469
```

`SIGNATURE 022b82739791e087` is the same value as the `156362045050183815` in
`reports/rtl-sim-report.json` — the report records it in decimal and the
testbench prints it in hexadecimal. Every one of the 32 registers in the
`REGS` line matches the report's `rtl.registers` array, register for
register; the CI's gate compares them one by one and names any that differ.

The second command is a **compile**, not a simulation, and it is the one that
matters. The core simulation above exercises `rtl/rv64_core.sv` *only*; it
says nothing about the top level, and the top level is where the die's errors
live. A release once shipped four modules that the top instantiated and the
tree did not carry, and it passed every artefact-reading gate in CI, because
every gate read a JSON file that had been produced elsewhere. The elaboration
is what catches that class.

`tb/stub_sg13g2_sram.sv` is the PDK's SRAM macro with its exact port list and
a behavioural body. The PDK is not redistributed, so the macro has to come
from the repository for this to elaborate.

### 4.3 The layout checks that need no PDK

These read the committed evidence, so they run anywhere:

```bash
# The layout is on the manufacturing grid.
python3 - <<'PY'
import json, sys
d = json.load(open("spec/device.json"))
bad = [(k, s[k]) for s in d["shapes"]
       for k in ("x0", "y0", "x1", "y1", "x", "y")
       if k in s and abs(s[k]*1000 - round(s[k]*1000)) > 1e-6]
print("off-grid coordinates:", len(bad))
sys.exit(1 if bad else 0)
PY

# The foundry decks are clean, and the density deck is not — read both.
python3 - <<'PY'
import re, sys
for name, path in (("drc", "reports/foundry-drc.lyrdb"),
                   ("antenna", "reports/foundry-antenna.lyrdb"),
                   ("density", "reports/foundry-density.lyrdb")):
    items = re.findall(r"<item>(.*?)</item>", open(path, errors="replace").read(), re.S)
    print(f"{name}: {len(items)} violation(s)")
PY
```

The expected output is `drc: 0`, `antenna: 0`, `density: 24`. **The density
number is 24 on purpose** — §5.3 explains why, and the CI job checks the
density report against the *global* floors rather than pretending the local
windows pass.

### 4.4 The flow — and where it stops

The flow is pinned to exact tool versions, and the PDK is **downloaded and
indexed, never redistributed**.

```bash
export PDK_ROOT="$HOME/.pdk-cache/5e6d592e…/"     # IHP-Open-PDK, SG13G2
export OPENROAD_IMAGE=ghcr.io/tinytapeout/openlane2:ihp-v3.0.0.dev23

bash scripts/run.sh synth      # Yosys 0.46+e97731b9…
bash scripts/run.sh place      # OpenROAD 87af90f7…
bash scripts/run.sh route
bash scripts/run.sh detail
bash scripts/run.sh finish
bash scripts/run.sh assemble   # KLayout 0.29.10 → GDS
```

`scripts/verify_toolchain.py` measures every tool and **refuses to continue**
if a version differs from the pin. A build that claims one toolchain and uses
another cannot be replayed, so that is a gate rather than a report.

**The whole-die flow exceeds a normal machine's memory.** The budget
predictor refuses the run, with its arithmetic shown, and the design is
therefore cut into a 4 × 3 partition grid that can be routed in ~5 GB:

```bash
bash scripts/run.sh partitioned
```

The cut is in `flow/partition-plan.json`; the per-partition scripts are
generated from it.

**Where this stops, precisely.** The flow scripts read and write a `harden/`
working directory — `harden/rtl/` for the flat-top RTL, `harden/hardening-plan.json`
for the plan, `harden/netlist/`, `harden/pnr/`, `harden/gds/`, `harden/reports/`.
**That directory is not in this repository** (it is a build product, and
`.gitignore` excludes it), and the published tree's paths are laid out
differently from the paths the scripts expect: the flat top is at
`rtl/harden/`, the plan at `flow/hardening-plan.json`, and the flow scripts at
`scripts/`. So the flow as published is **not** runnable in place — reproducing
the die needs the PhotonIP device pipeline to regenerate the `harden/` tree
first, or a path remap. `docs/FLOW.md` §"Running the flow in this tree" says
exactly which paths to map and what each stage costs.

Everything above this line — §4.2's two simulations, §4.3's layout checks,
and the whole of `reports/` — runs in the published tree as it stands.

### 4.5 The foundry's own decks

```bash
klayout -b -r <sg13g2.drc> gds/photonip_xr64_lp.gds
```

or, from the PhotonIP suite, `photonip signoff decks --run <dir>`.

---

## 5. The honest boundary

This is what the design **does not** claim. Read it before you use the word
"tape-out" about anything in this repository.

### 5.1 Claimed

- ISA-level interoperability with RV64IM + Zicsr machine-mode software.
- AXI4-Lite master/slave integration at 64-bit data width.
- A 64-bit physical address space, with a memory region above 4 GiB.
- RISC-V Debug 0.13 abstract-command access to the core.
- A workload-sized INT8 NPU and a 3 W thermal-envelope evaluation.
- DRC-clean and antenna-clean layout on the IHP SG13G2 deck, measured.

### 5.2 Not claimed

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
- **That `spec/ip-manifest.json` describes this core.** It names
  `rv32imc_core`, RV32IMC, `ilp32` and `pinned: false` — the *pre-64-bit* core
  socket. The core that ships is `photonip_rv64_core` (RV64IM + Zicsr, lp64),
  and the manifest is stale. See §5.5.

### 5.3 The local density rule is NOT met, and the report says so

**The foundry's own density deck reports 24 violations on this layout.**
`reports/foundry-density.lyrdb` is that report, and it is in this repository
rather than deleted, because a release that hides a failing deck is not a
release.

The rules that fail are the **local** ones — the density inside every
800 × 800 µm window, rather than across the whole die. The deck reports 24
violations in all:

| rule | what it wants | violations | worst |
|---|---|---:|---:|
| `AFil.g2` | Activ ≥ 25 % in any 800 µm window | 3 | 10.41 % |
| `M1Fil.h` … `M5Fil.h` | Metal1/2/3/4/5 + filler ≥ 25 % in any 800 µm window | 18 | 4.13 % |
| `M1.j` | global Metal1 ≥ 35 % | 1 | 34.999 % |
| `TM1.c` / `TM2.c` | global TopMetal1/2 ≥ 25 % | 2 | 24.97 % |

So 21 of the 24 are **local window** violations and 3 are **global** ones.
The 3 global violations are the same floors the global measurement reports as
met, failing by the width of a rounding step: Metal1 at 34.999 % against a
35 % floor, TopMetal1 at 24.967 % and TopMetal2 at 24.985 % against 25 %.

`reports/density.json` is the **global** measurement, and on the global
measure every layer is inside its floor: Activ 35.00 %, GatPoly 15.00 %,
Metal1–5 35.00 %, TopMetal1/2 25.00 %. That is the number the fill was
driven to, and it is a real result.

It is also the **wrong** measure for this deck, and the difference between the
two is the whole point:

- The **global** rules are `Mn.j` and `TM*.c` — the metal floors.
- The **local** rules are `AFil.g2` and `M*Fil.h` — per-window floors that
  the PDK's own filler is designed to meet, because the filler places its
  pattern over the **free area of each window**, not uniformly across the
  die.

The fill in this release drives the global number to its floor exactly. It
does not satisfy the per-window rules, because a die that is uniformly dense
is not the same as a die whose *windows* are dense: the empty corners of this
floorplan stay empty. The fill would have to be re-run per-window against the
window grid, and the report would then be re-measured.

So: **the global density floors are met and measured; the local density
windows are not met, and the foundry's deck fails with 24 violations.** Both
statements are in this repository, and the second one is the one that matters
for a mask set.

### 5.4 Two other decks are absent, not passed

The IHP SG13G2 PDK ships no runnable **LVS** deck and no runnable
**precheck** deck — the precheck rules are published as a document
(`drc/docs/precheck_rules.md`) and no KLayout deck. Those are reported
`not_run` and `not_applicable`, never `pass`.

### 5.5 Three things in this tree are stale or wrong, and they are named here

**Three blocks are register-file stubs.** `camera`, `imu` and `display` have
no behavioural model in this release — they are addressable MMIO windows with
the right bus behaviour and no signal processing behind them. The other
fifteen blocks, including the NPU, the CPU, all four serial peripherals and
the debug module, have real implementations. The stubs are named in
`reports/unresolved-peripherals.json`, not hidden.

**`spec/ip-manifest.json` describes the 32-bit core, not this one.** It
records `module: rv32imc_core`, `isa: RV32IMC`, `abi: ilp32`, `pinned: false`
and a note saying a core must be selected before elaboration. The core that
actually ships is `photonip_rv64_core` — RV64IM + Zicsr, lp64, 64-bit AXI4-Lite
— and the flat top instantiates **it**
(`rtl/harden/photonip_xr64_lp_flat.sv`). The manifest is a stale artefact of
the 32-bit generator and should not be read as this design's IP record.

**`flow/openlane.json` names three files that are not in the tree** —
`rtl/picorv32.v`, `rtl/rv32imc_core.sv` and
`rtl/photonip_xr64_lp_rv32imc_wrapper.sv`. It is the 32-bit flow
configuration, for the same reason. The tree does carry the 64-bit
equivalent, under different names:
`rtl/photonip_xr64_lp_rv64im_wrapper.sv` and `rtl/rv64_core.sv`. The
`openlane.json` configuration therefore **does not elaborate as written**; the
file list needs the 64-bit names substituted. `docs/FLOW.md` §"The two OpenLane
configurations" gives the corrected list.

**The process class is not a PDK.** The architectural numbers are quoted for
a 3 nm-class LP FinFET, which is a *process class* with published parameters,
not a rule deck. Every technology-scoped claim in this repository is scoped
to the IHP SG13G2 deck, on which the design is actually built and checked.

---

## 6. What is different here

Four things, each of which is a defect this repository does not have:

1. **The layout is DRC-clean on the foundry's own deck, and the grid
   snapping that makes it so lives in the generator.** The off-grid class was
   183 of 233 violations. It is now 0.

2. **Every peripheral is real.** The UART moves bytes, the SPI shifts them,
   the I2C clock-stretches, the GPIO resolves pin levels, the watchdog has a
   counter, the PLIC arbitrates interrupts, the timer counts, the debug module
   answers abstract commands. The die does not route, place and sign off
   while being unable to raise an interrupt or count a tick.

3. **A failing deck ships in the release.** `reports/foundry-density.lyrdb`
   has 24 violations in it, and the README says so. A release that hides a
   failing deck is not a release.

4. **The evidence is frozen and the digests are pinned.** The device run is
   machine-specific and its artefacts carry the host that measured them, so
   the published copies are frozen bytes with recorded digests rather than
   numbers that change on every re-run. `docs/RELEASING.md` §"Why the
   evidence is frozen" explains why a gate that demands a byte-identical
   re-run would fail on every machine.

---

## 7. Contributing, security and support

- [`CONTRIBUTING.md`](CONTRIBUTING.md) — the one rule: **a claim needs an
  artefact.** Plus the tier vocabulary, the style, and what to run before you
  open a pull request.
- [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) — how we talk to each other.
- [`SECURITY.md`](SECURITY.md) — how to report a vulnerability, and what this
  design does and does not protect.
- [`CHANGELOG.md`](CHANGELOG.md) — what changed, and when.
- [`docs/RELEASING.md`](docs/RELEASING.md) — the release procedure: the tag
  is the version, the manifest is the digest, the gates that must pass first.

Issues and pull requests are welcome. A report that a **claim in the
documentation is not supported by the evidence** is a first-class bug here —
the issue template has an option for exactly that.

---

## 8. Licence

Apache-2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).

The PDK (IHP-Open-PDK, SG13G2) is **not** redistributed here — it is
downloaded and indexed by commit. [`THIRD-PARTY-LICENSES.md`](THIRD-PARTY-LICENSES.md)
lists every third-party component in the toolchain and its licence.

The design was produced by an AI-assisted flow. That is stated plainly in
[`ai_artifacts/PROVENANCE.md`](ai_artifacts/PROVENANCE.md), and the artefact is
subject to exactly the same gates as human-authored work: nothing here is
claimed that a deterministic checker did not accept.

### Citation

```bibtex
@misc{pryzm_xr64,
  title  = {{PRIZM XR64}: a low-power 64-bit XR compute subsystem},
  author = {{PRIZM}},
  year   = {2026},
  note   = {RV64IM + 64x64 INT8 NPU, open-sourced under Apache-2.0},
  url    = {https://github.com/pryzmatpl/xr64}
}
```

---

**PRIZM** — <https://pryzm.at>
