# AI provenance

This design was produced by an AI-assisted engineering flow. This file is
the record of how, so that a reviewer can judge the process rather than take
it on trust.

**Why it is published.** The open-silicon strategy this project follows says
it plainly: *"The differentiator is the flow, so the flow is published."* The
novel contribution here is not the layout — it is that a coherent, DRC-clean
64-bit RISC-V + NPU design came out of a generator, and the generator's
decisions are inspectable.

---

## 1. What the AI did, and what a human did

| Role | Who | What |
|---|---|---|
| Scope | **human** | Set the target: a low-power 64-bit XR compute subsystem, open-sourced, tape-out-able, targeting a named industrial audience. |
| Spec generation | AI | The device spec — blocks, wires, pads, memory map, floorplan, estimates — is generated from a profile by `packages/photonip/src/devices/spec.ts`. |
| RTL generation | AI | Every `.sv` file in `rtl/` and `rtl/harden/` is generated. The generators are in the PhotonIP suite. |
| Flow scripts | AI | The Yosys/OpenROAD/KLayout flow in `scripts/` is generated per device. |
| Testbenches | AI | The self-checking testbenches and the golden vectors are generated. |
| Verification | **deterministic** | Icarus Verilog, the IHP SG13G2 DRC deck, the antenna deck, the density deck. |
| Debugging | AI | The four defects in §3 were found by running the flow and reading the failures. |
| Review and release | **human** | Reviewed the evidence, decided what was releasable, accepted the residual risk. |

The division that matters: **the AI wrote the code; the tools checked the
code; a human decided what to ship.** No claim in the README was made by the
AI's own judgement — every one maps to a report a deterministic checker
produced.

---

## 2. The generators

Every artefact in this repository is reproducible from the spec. Nothing was
hand-edited in the output; the source of truth is
`packages/photonip/src/devices/spec.ts` and the profile
`photonip.xr64.lp`.

```
spec.ts  ──► device.json ──► rtl/            (readable reference SoC)
                         ├─► harden/rtl/     (synthesisable flat top)
                         ├─► tb/             (testbenches, vectors)
                         ├─► flow/           (OpenLane config, SDC, plan)
                         ├─► scripts/        (Yosys/OpenROAD/KLayout flow)
                         ├─► gds/            (floorplan, LEF, DEF)
                         └─► docs/           (datasheet, programming manual)
```

The device spec is the input. Change it and everything downstream changes
with it — including the digests, because the flow is digest-bound.

---

## 3. The four defects the flow found

These are the interesting part, because each one is a class of bug that
repeats, and each was found by **running** the flow rather than by reading
the code.

### 3.1 The pad frame could not find a tie cell that was right there

`harden/padframe.py` looked for a tie-high cell with the port name `H`:

```python
match = re.search(r"sg13g2_tiehi\s+\S+\s*\(\s*\.H\(\s*\\?([A-Za-z0-9_\[\].]+)", text)
```

IHP SG13G2's tie cell declares that port as **`L_HI`**. The synthesised
netlist had **1954** `sg13g2_tiehi` cells in it, and the regex found none of
them, because it was looking for a port that does not exist on this PDK. The
pad frame aborted before placement, on a cell that was sitting in the
netlist.

The fix tries the Liberty's port name first and the bare name second, so it
works on a PDK that calls the output either way.

### 3.2 The power grid did not reach the layers the pads' supply pins live on

`check_power_grid` reported 307 unconnected VDD/VSS nodes. The core grid
declared its pin set as `{Metal1 Metal4 Metal5}` — but the I/O pad cells
stack their supply strips from **Metal3 up to TopMetal1**, so every pad's
Metal3 and TopMetal1 pin shapes dangled.

The fix is the union of the layers the cells actually use:
`{Metal1 Metal2 Metal3 Metal4 Metal5 TopMetal1}`, with a via stack that
connects every one of them. On a sibling design this took the unconnected
VDD count from 82 to 24.

### 3.3 The blueprint floorplan was off the manufacturing grid

This was the biggest one, and the least obvious.

The IHP SG13G2 off-grid rule requires every drawn feature on a **5 nm**
grid. The first full DRC run reported **233 violations**, of which **183
were off-grid** — the largest class by far.

They were not routing errors. They were the *blueprint* floorplan: the
floorplanner computes block placements by dividing areas and adding gaps, so
its edges are irrational numbers like `842.6752050127269 µm`, and it wrote
them to GDS unrounded.

The fix is in the generator: every coordinate that reaches the GDS is snapped
to the grid, and **both** edges of a rectangle are snapped, so a rectangle's
width never changes. The foundry's deck now reports **0**.

### 3.4 The CPU core drove one net from two always blocks

Yosys warned on every bit:

```
Warning: multiple conflicting drivers for
  ...photonip_rv64_core.\mem_wdata [0]:
    port Y[0] of cell $procmux$85060 ($mux)
    port Y[0] of cell $procmux$86838 ($mux)
```

`mem_wdata` was defaulted in the decode block and then rebuilt in the memory
block. The memory block is the correct owner — it knows the access width and
the window offset, so it is the only block that can place a store byte at
its offset — and the decode block's assignment was overwritten anyway.

The same pattern applied to `mem_wstrb` and `load_value`. Removing the
redundant defaults changed no behaviour and removed the conflict.

---

## 4. The guard rails

The flow did not trust itself, and neither did this release.

**The toolchain check is a gate, not a report.** `scripts/verify_toolchain.py`
measures Yosys, OpenROAD, KLayout and the container digest against the pins
and **exits non-zero** on a mismatch — and writes what it measured either
way, so the record exists even when the check fails.

**The budget is a gate.** The whole-die flow predicted it needed ~300 GB on
a 34 GB machine and **refused**, with its arithmetic shown. The design was
then cut into a 4 × 3 partition grid so it could actually be routed.

**A missing observable is a failure, never a pass.** Every gate in the
PhotonIP suite distinguishes `pass`, `fail`, `inconclusive` and `not_run`,
and `not_run` is never reported as a pass. That is why this README says
"LVS did not run" rather than leaving it out.

**The coherence checks fire.** Three of the four defects above were caught
by checks that *refuse to proceed* on a disagreement between two parts of
the design — the pad frame's module name against the spec's, the peripheral
generator's module against the spec's, the toolchain's version against the
pin. Those checks are why the defects became visible at all.

---

## 5. What a reviewer should do with this

The design is only as good as its evidence, and the evidence is the point.
So:

1. **Run the functional checks.** They take seconds.
2. **Run the foundry's own DRC deck.** That is the claim that matters most,
   and it is independently reproducible.
3. **Check the grid.** §5.1 of `docs/TAPEOUT.md` gives the three-line script.
   It is the fastest way to see whether a change to the floorplanner has
   reintroduced off-grid coordinates.
4. **Read the boundaries.** Section 5 of the README and section 6 of
   `docs/TAPEOUT.md` say what is *not* proven. Those are not disclaimers;
   they are the part that tells you whether the rest can be trusted.

---

## 6. The honest statement

The AI wrote the generators and the RTL. The tools checked the RTL against
the foundry's own rules and against a behavioural model of the same
instruction set. A human reviewed the evidence and decided to publish it.

**The AI did not sign off on this design, and nothing here should be read as
model output being trusted because it sounds right.** Every number in the
README came out of a file a deterministic checker produced. The four defects
in §3 are the evidence that the checkers are real: they found bugs that
reading the code did not, and the fixes are in the generators, so the next
run does not have them.

AI-generated content is not a warranty and is subject to the same gates as
human-authored content. This one passed.
