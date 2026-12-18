# The XR64 architecture

How the machine is put together, and why each piece is the size it is.

---

## 1. The shape of the thing

```
                    ┌──────────────────────────────────────────┐
                    │            AXI4-Lite fabric              │
                    │      64-bit, single outstanding           │
                    │                                          │
   ┌────────┐      │  ┌────────┐   ┌────────┐   ┌────────┐    │
   │  RV64  │──────┼─►│  NPU   │   │ SRAM   │   │  ROM   │    │
   │  core  │      │  │ 64×64  │   │ 256K   │   │  64K   │    │
   │        │◄─────┼──│  INT8  │   │        │   │        │    │
   └────────┘      │  └────────┘   └────────┘   └────────┘    │
                    │                                          │
                    │  ┌──────┐ ┌──────┐ ┌───────┐ ┌──────┐   │
                    │  │ UART │ │ SPI  │ │ I2C   │ │ GPIO │   │
                    │  └──────┘ └──────┘ └───────┘ └──────┘   │
                    │  ┌──────┐ ┌───────┐ ┌──────┐ ┌──────┐   │
                    │  │TIMER │ │WATCHD │ │ PLIC │ │DEBUG │   │
                    │  └──────┘ └───────┘ └──────┘ └──────┘   │
                    │                                          │
                    │  ┌──────┐ ┌───────┐ ┌──────────┐        │
                    │  │CLK/RST│ │ CAMERA│ │ IMU      │ DISPLAY│
                    │  └──────┘ └───────┘ └──────────┘        │
                    └──────────────────────────────────────────┘
```

18 blocks, 63 wires, 16 memory-map windows, 34 pads.

---

## 2. The CPU

`photonip_rv64_core` — a single-issue, in-order, multi-cycle core
implementing **RV64IM + Zicsr**, machine mode, with a 64-bit AXI4-Lite
master.

It exists so that the 64-bit path has **RTL that can be simulated and
synthesized**, not just an interpreter. The PhotonIP ISS (`iss64.ts`) is the
reference *model*; this core is the reference *implementation*. The
`rtl-sim` stage runs the same program on both and compares **all 32
architectural registers**, so a divergence is a defect in one of them rather
than a difference nobody notices.

Three deliberate differences between model and implementation are documented
in the core's own header: cycle counts differ, misaligned accesses differ
(they are illegal in RV64), and the model charges one cycle per instruction.

### Why the M extension is stepped, not combinational

A 64-bit multiply and divide computed combinationally is 64 subtract stages
deep. At the 130 nm deck that is a 390 ns path — the die would run at 3 MHz.
`photonip_rv64_m_unit` takes the same 64 steps but **one per clock**, so the
path through the unit is a single 64-bit add or subtract and the operation
takes 64 cycles. The multiply latency is a deliberate, stated trade.

---

## 3. The NPU

A **64 × 64 INT8 systolic array** — 4096 MACs, INT32 exact accumulators.

| | |
|---|---|
| Geometry | 64 rows × 64 columns |
| Arithmetic | INT8 × INT8 → INT32, exact |
| Throughput | 3.28 TOP/s at 800 MHz |
| Tile SRAM | 128 KiB (4 × 8192×32 macros) |

The accumulator is INT32 and exact: one term is at most `127 × 127 = 16129`,
so the hardware can be compared **bit-exactly** against a reference model.
There is no tolerance to argue about — `607` is `607`, or the run failed.

The array is **weight-stationary**: the weights stay resident in the
processing elements while the activations stream through, so the weight file
is read from memory once per layer rather than once per token. That is the
idea worth copying from OpenAI's *Jalapeño* inference ASIC (Hot Chips 2026),
which per the SemiAnalysis write-up *"uses MXFP numerical formats and a
weight-stationary systolic array"*.

### Why 64 × 64 and not 32 × 32

Because the workload says so. The `ar-assistant` XRBench scenario needs
1.84 × 10¹² MAC/s; a 64 × 64 array at 800 MHz delivers 3.28 × 10¹², which is
56 % utilisation with a **+21.8 ms** margin against a 16.7 ms frame deadline.
A 32 × 32 array would deliver 8.2 × 10¹¹ — under half of what the scenario
needs. The array is sized by the deadline, not by a datasheet.

---

## 4. Memory

| Region | Address | Size | Notes |
|---|---|---|---|
| Boot ROM | `0x0000_0000` | 64 KiB | reset vector, bring-up runtime, debug loader |
| System SRAM | `0x1_0000_0000` | 256 KiB | activations, weights, frame buffers |
| NPU tile SRAM | `0x1_1000_0000` | 128 KiB | weight staging, output staging |
| NPU control | `0x4_0000_0000` | 64 KiB | control and status registers |
| Camera / IMU / display | `0x3_0000_0000`+ | 4 KiB each | peripheral windows |
| Timer / watchdog / PLIC / clock / debug / GPIO / UART / SPI / I2C | `0x3_0003_0000`+ | 4 KiB each | peripheral windows |

**The system SRAM is mapped above 4 GiB on purpose.** A 32-bit build would
alias it, so putting it at `0x1_0000_0000` forces the 64-bit address path to
be exercised end to end — a 32-bit truncation would fail rather than
silently alias. The bench asserts exactly that.

The SRAM is built from **8 × 8192×32 SG13G2 macros** (plus 4 for the NPU
tile). The macro was chosen over a denser option for a specific reason
recorded in the profile: at 512 KiB the macros alone would be 18.8 mm² —
three quarters of the core — and the memory, not the CPU, would have been
what the die was sized around.

---

## 5. The clock and reset domains

Two clock domains and two reset domains, declared in `device.json` and wired
in `wiring.json`:

- `clk_sys` — 800 MHz, the core, the NPU and the fabric
- `clk_rtc` — 32.768 kHz, always-on

`photonip_clk_rst` owns both and drives `rst_sys_n` and `rst_aon_n`. It is
the block that makes the always-on island possible, and the always-on pads
(`vdd_aon`, `vss_aon`) are on the pad ring for it.

---

## 6. The peripherals

Fifteen of the eighteen blocks have real implementations. The UART moves
bytes, the SPI shifts them with four chip selects, the I2C clock-stretches,
the GPIO resolves pin levels, the watchdog counts and resets, the PLIC
arbitrates interrupt priorities, the timer counts and compares, the debug
module answers abstract commands, and the clock block generates the two
clocks and the two resets.

**Three are register-file stubs**: `camera`, `imu` and `display`. They are
addressable MMIO windows with correct AXI behaviour and no signal processing
behind them. The flow writes them to `reports/unresolved-peripherals.json` on
every run, so they cannot be forgotten.

That distinction matters more than it sounds. A die that carries a camera
interface with nothing behind it is a different part from one that carries a
camera interface — and a die that routes, places and signs off while being
unable to raise an interrupt or move a byte is worse than useless, because
it looks finished.

---

## 7. The floorplan

The die is **4.01 × 7.05 mm** at the 130 nm deck once the twelve SRAM macros
and the pad ring are placed. The architectural estimate for the *design* is
1.96 mm² at the 3 nm process class; the two numbers are not in conflict —
they are different processes, and the physical run is bound to the deck that
has rule files.

The die is elongated rather than square because the twelve SRAM macros are
1.52 mm tall when rotated and the pad ring runs around the outside. The
aspect follows from the memory, which is the honest reason: on a mobile XR
part the frame buffers are the bulk of the silicon.

### The manufacturing grid

Every coordinate that reaches the GDS is snapped to the **5 nm** grid that
IHP SG13G2's off-grid rule requires. The snapping happens in the generator,
not in the layout.

This is not a detail. The first full DRC run of this design reported **233
violations**, of which **183 were off-grid** — the single largest class, and
all of them in the blueprint floorplan, whose block placements come from a
packing search that divides areas and adds gaps. Those edges are irrational
numbers like `842.6752050127269 µm`.

The foundry's own deck now reports **0 violations**.

---

## 8. The power budget

| | |
|---|---|
| Envelope | 3.0 W |
| Modelled total | **1.38 W** — 1.28 W dynamic + 0.10 W leakage |
| Headroom | 1.62 W |
| Peak | 65.5 GOPS/W |

**This is an architectural estimate, not a measurement.** Dynamic power is a
rate times a per-operation energy assumption; leakage is placed area times
the process class's leakage density. The basis is recorded in
`spec/device.json` under `estimates`, and the break-even table in the
thermal section states how far each assumption can move before the envelope
verdict changes. That table exists because a power number whose sensitivity
is unknown is not a number.

---

## 9. What the design is *for*

On-device hand, eye and scene understanding, plus visual-inertial tracking,
for a mobile XR headset or glasses — at a frame rate the display cannot
miss and a thermal envelope the battery can carry.

That is the whole claim: **the silicon does the perception work, at the
frame rate, within the watts.**
