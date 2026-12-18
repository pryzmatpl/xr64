# PRIZM XR64 — datasheet

**Low-power 64-bit XR compute subsystem.** RV64IM + Zicsr, a 64×64 INT8
systolic NPU, and the camera/IMU/display fabric a mobile XR device needs.

> **Read the boundaries first.** Section 9 says what this datasheet does
> *not* establish. The power and area figures are architectural estimates,
> not measurements, and there is no fabricated part. Everything else is
> backed by a file in `reports/`.

---

## 1. Feature summary

| | |
|---|---|
| **Core** | RV64IM + Zicsr, machine mode, single-issue in-order multi-cycle |
| **ABI** | lp64 |
| **Clock** | 800 MHz (core/NPU/fabric), 32.768 kHz (always-on) |
| **Accelerator** | 64 × 64 INT8 systolic array, INT32 exact accumulators |
| **Memory** | 256 KiB system SRAM, 128 KiB NPU tile SRAM, 64 KiB boot ROM |
| **Bus** | 64-bit AXI4-Lite, single outstanding, 16 slaves |
| **Address space** | 64-bit physical, with a window above 4 GiB |
| **Debug** | RISC-V Debug 0.13 abstract-command subset, 4-wire JTAG |
| **Package** | land-grid definition, 70 package pins |
| **Target PDK** | IHP SG13G2, 130 nm (open PDK, Apache-2.0) |
| **Licence** | Apache-2.0 |

---

## 2. The compute

### 2.1 NPU

| Parameter | Value |
|---|---|
| Array geometry | 64 × 64 = **4096 INT8 MACs** |
| Data path | weight-stationary systolic |
| Operand format | INT8 × INT8 → **INT32, exact** |
| Peak throughput | **3.28 TOP/s** (65.5 GOPS/W at the modelled envelope) |
| Energy per MAC | 0.42 pJ (modelled) |
| Tile SRAM | 128 KiB, 4 × 8192×32 macros |
| Data movement | weights resident in the PEs; activations stream through |

The accumulator is exact, so the hardware is compared **bit-exactly** against
a reference model. There is no tolerance to argue about: `607` is `607`, or
the run failed.

### 2.2 Workload fit

Against **XRBench** (MLSys 2023, arXiv:2211.08675), scenario `ar-assistant`:

| | MAC/s | |
|---|---|---|
| required | 1.84 × 10¹² | the benchmark's own scenario requirement |
| delivered | 3.28 × 10¹² | the 64 × 64 array at 800 MHz |
| utilisation | 56 % | |
| worst-frame margin | **+21.8 ms** | against a 16.7 ms deadline |

The per-layer MAC counts are **derived** from the benchmark's MAESTRO layer
dimensions — XRBench publishes no per-inference figure, and the derivation
over-counts by the halo factor. The derivation is the dominant assumption in
the power model, and the break-even table in `spec/device.json` states how
far it can move before the envelope verdict changes.

---

## 3. Memory map

| Address | Size | Region | Access |
|---|---|---|---|
| `0x0000_0000` | 64 KiB | Boot ROM | RO |
| `0x1_0000_0000` | 512 KiB | System SRAM | RW |
| `0x1_1000_0000` | 128 KiB | NPU tile SRAM | RW |
| `0x3_0000_0000` | 4 KiB | Camera / ISP | RW |
| `0x3_0001_0000` | 4 KiB | IMU / VIO | RW |
| `0x3_0002_0000` | 4 KiB | Display | RW |
| `0x3_0003_0000` | 4 KiB | Timer | RW |
| `0x3_0004_0000` | 4 KiB | Watchdog | RW |
| `0x3_0005_0000` | 4 KiB | PLIC | RW |
| `0x3_0006_0000` | 4 KiB | Clock / reset | RW |
| `0x3_0007_0000` | 4 KiB | Debug | RW |
| `0x3_0008_0000` | 4 KiB | GPIO | RW |
| `0x3_0009_0000` | 4 KiB | UART | RW |
| `0x3_000a_0000` | 4 KiB | SPI | RW |
| `0x3_000b_0000` | 4 KiB | I2C | RW |
| `0x4_0000_0000` | 64 KiB | NPU control and status | RW |

**The system SRAM sits above 4 GiB deliberately.** A 32-bit build would
alias it; putting it at `0x1_0000_0000` forces the 64-bit address path to be
exercised end to end, so a truncation fails loudly instead of silently
aliasing. The functional bench asserts exactly that.

The full map, with every window's description, is in `spec/device.json`
under `memoryMap`.

---

## 4. Clocks, resets and domains

| Signal | Frequency | Domain |
|---|---|---|
| `clk_sys` | 800 MHz | core, NPU, fabric |
| `clk_rtc` | 32.768 kHz | always-on |
| `rst_sys_n` | — | system reset, active low |
| `rst_aon_n` | — | always-on reset, active low |

`photonip_clk_rst` owns both clocks and both resets, and drives the
always-on pads (`vdd_aon`, `vss_aon`) on the pad ring.

---

## 5. Peripherals

| Block | Module | State |
|---|---|---|
| UART | `photonip_uart` | real — 16-byte FIFOs, fractional baud |
| SPI | `photonip_spi` | real — up to four chip selects |
| I2C | `photonip_i2c` | real — single master, clock stretching |
| GPIO | `photonip_gpio` | real — 64-bit output/direction/pull/capture |
| Watchdog | `photonip_watchdog` | real |
| PLIC | `photonip_plic` | real — priority arbitration |
| Timer | `photonip_timer` | real — 64-bit, compare interrupt |
| Clock/reset | `photonip_clk_rst` | real |
| Debug | `photonip_debug` | real — abstract commands |
| **Camera** | register-file stub | **no signal processing** |
| **IMU** | register-file stub | **no signal processing** |
| **Display** | register-file stub | **no signal processing** |

The three stubs are named in `reports/` and in the flow's own
`unresolved-peripherals.json`. They are addressable MMIO windows with
correct bus behaviour and nothing behind them.

---

## 6. Physical

| | Architectural (3 nm class) | Built (SG13G2, 130 nm) |
|---|---|---|
| Die | 1.96 mm² | 4.01 × 7.05 mm = 28.3 mm² |
| Core utilisation | 39.7 % | — |
| Blocks / wires / pads | 18 / 63 / 34 | — |
| Package pins | — | 70 |

The two areas are not in conflict: they are different processes. The
architectural figure is an estimate against a *process class* with published
parameters; the physical figure is the die the 130 nm deck's rules and
memories actually produce.

**Manufacturing grid:** every drawn feature is on the **5 nm** grid that
IHP SG13G2's off-grid rule requires. The foundry's own DRC deck reports
**0 violations** and the antenna deck **0**.

---

## 7. Power and thermal

| | |
|---|---|
| Envelope | 3.00 W |
| Total (modelled) | **1.38 W** |
| — dynamic | 1.28 W |
| — leakage | 0.10 W |
| Headroom | 1.62 W |
| Junction temperature | 59.5 °C (limit 105 °C) |
| Ambient | 25 °C |
| θ_JA | 25 K/W |

**These are architectural estimates.** Dynamic power is a rate times a
per-operation energy assumption; leakage is placed area times the process
class's leakage density. The basis is recorded in `spec/device.json`, and
the corner table states how far each assumption can move before the verdict
changes:

| Corner | Deviation | Total | Junction | In envelope |
|---|---|---|---|---|
| SRAM access energy, low | −20 % | 1.31 W | 57.7 °C | yes |
| SRAM access energy, high | +20 % | 1.45 W | 61.3 °C | yes |
| Leakage density, low | −25 % | 1.38 W | 59.5 °C | yes |
| Leakage density, high | +25 % | 1.38 W | 59.5 °C | yes |
| θ_JA, low | −20 % | 1.38 W | 52.6 °C | yes |
| θ_JA, high | +20 % | 1.38 W | 66.4 °C | yes |
| Combined, low | −25 % | 1.31 W | 51.2 °C | yes |
| Combined, high | +25 % | 1.45 W | 68.5 °C | yes |

All eight corners are inside the envelope and under the 105 °C junction
limit. The full set is in `spec/device.json` under `corners`. Not a thermal
simulation and not a signoff.

---

## 8. Verification status

| Check | Result | Evidence |
|---|---|---|
| RV64IM core vs the instruction-set model | **match**, 32 registers compared, 0 differences | `reports/rtl-sim-report.json` |
| Functional bench | **PASS**, 4 vectors, 0 failed | `reports/bench-report.json` |
| Foundry DRC (IHP SG13G2) | **0 violations** | `reports/foundry-drc.lyrdb` |
| Foundry antenna deck | **0 violations** | `reports/foundry-antenna.lyrdb` |
| Density, 9 layers (global) | **all inside the global floor and ceiling** | `reports/density.json` |
| Density, local 800 µm windows | **24 violations — FAILS** | `reports/foundry-density.lyrdb` |
| Manufacturing grid | **0 off-grid coordinates** | every coordinate in `spec/device.json` |
| Package pinout / bond map | 70 pins | `reports/package-pinout.json` |

---

## 9. What this datasheet does NOT establish

Read this before quoting any number above.

- **No silicon.** There is no fabricated part. Timing, power and yield are
  unproven.
- **The power and area figures are estimates.** Architectural, with a stated
  basis and a break-even table. Not extracted, not characterised, not
  signoff.
- **LVS did not run.** The IHP SG13G2 PDK ships no runnable LVS deck.
  Extraction is not LVS. There is no schematic-netlist comparison.
- **Multi-corner STA is not closed.** The flow runs `typ`, `slow` and `fast`;
  the corner signoff gate is open.
- **IR/EM has not run.** No current-density or electromigration evidence.
- **Gate-level and post-layout simulation have not run.** The functional
  evidence is an ISS plus a behavioural NPU and an RTL-vs-model comparison —
  not a gate-level simulation.
- **No package qualification.** The package is a land-grid definition, and
  the attach technology (wire-bond vs flip-chip) is **not decidable from
  the PDK** — the SG13G2 IO library's GDS uses neither a passivation opening
  nor a bump structure. The flow records this as an open blocker instead of
  inventing a package.
- **No yield model, no security analysis.** No threat model, no
  side-channel work, no lifetime or ageing qualification.
- **The process class is not a PDK.** The architectural numbers are quoted
  for a 3 nm-class LP FinFET. Every technology-scoped claim in this
  repository is scoped to the IHP SG13G2 deck.
- **No vendor, product, pin, package or mask compatibility** with anything
  else. This is a reference design.

---

**PRYZM** · <https://pryzm.at> · Apache-2.0
