# Programming the XR64

How to drive the machine: the boot sequence, the memory map, the NPU's
register window, and the JTAG path.

The authority for every address and register name is
`spec/device.json` — the canonical device spec. This document is the
readable version of it; if the two ever disagree, the spec is right.

---

## 1. The boot sequence

1. **Reset.** `rst_sys_n` and `rst_aon_n` are asserted. The core starts at
   the reset vector in the boot ROM at `0x0000_0000`.
2. **The boot ROM** holds the reset vector, the bring-up runtime and the
   debug loader. It is 64 KiB of aperture; the physical macro is 1 KiB, and
   the rest of the aperture is a **firmware boundary**, not a second macro.
3. **The core** fetches from the boot ROM over AXI and begins execution.
4. **The always-on island** keeps `clk_rtc` (32.768 kHz) and `rst_aon_n`
   alive independently of `clk_sys`, so the always-on state survives a
   system reset.

---

## 2. The memory map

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

### Why the SRAM is above 4 GiB

`0x1_0000_0000` is deliberately past the 32-bit boundary. On a 32-bit build
it would alias, and the aliasing would be invisible. At 64 bits the address
path is exercised end to end, so a truncation **fails** instead of quietly
writing to the wrong place.

The functional bench asserts exactly this: it stores and loads across the
4 GiB boundary and checks the value came back. The bus addresses are
`bigint`, so a truncation would fail the check rather than alias.

---

## 3. The NPU register window

Base address `0x4_0000_0000`. Registers are 32-bit, at 16-byte stride.

| Offset | Name | Access | Meaning |
|---|---|---|---|
| `0x00` | `CTRL` | RW | **bit 0** — start a burst. **bit 1** — clear status and checksum. **bit 2** — start a host-visible DMA. |
| `0x04` | `STATUS` | RO | `1` while a burst is in flight, `0` when idle |
| `0x08` | `VERSION` | RO | `0x0001_0000` |
| `0x0C` | `GEOMETRY` | RO | `(ROWS << 8) \| COLS` — `0x0040_0040` for 64 × 64 |
| `0x10` | `INPUT_ADDR` | RW | where the activations live (in NPU tile SRAM) |
| `0x14` | `WEIGHT_ADDR` | RW | where the weights live |
| `0x18` | `OUTPUT_ADDR` | RW | where the results are written |
| `0x1C` | `DIM_M` | RW | rows |
| `0x20` | `DIM_N` | RW | columns |
| `0x24` | `DIM_K` | RW | the reduction depth |
| `0x28` | `CYCLES` | RO | the cycle count of the last burst |
| `0x2C` | `OPS` | RO | the operation count of the last burst — `dim_m × dim_n × dim_k × 2` |
| `0x30` | `CHECKSUM` | RO | the output checksum of the last burst |
| `0x34` | `DONE` | RO | bit 0 set when the last burst has finished |
| `0x38` | `DMA_ADDR` | RW | the DMA descriptor's address |
| `0x3C` | `DMA_LEN` | RW | the DMA length, in words |
| `0x40` | `DMA_CTRL` | RW | bit 0 — write (result write-back) vs read (prefetch); the rest of the word is the payload |

The DMA descriptor lives at `0x38`–`0x40` and reuses the tile engine's
otherwise-unused registers, so it does not disturb the array's contract.

### The sequence

```
1. Write INPUT_ADDR, WEIGHT_ADDR, OUTPUT_ADDR
2. Write DIM_M, DIM_N, DIM_K
3. Write CTRL bit 0        <- start
4. Poll STATUS until 0     <- or read DONE at 0x34
5. Read CHECKSUM, or read the results from OUTPUT_ADDR
```

**The accumulators are cleared at the start of every burst.** That was a
real bug once: the clear pulse was asserted only when moving to the next
output row, so a new burst began with the previous burst's sums still in
the cells — the output came out **one burst late**. The comment is still in
the RTL, because the next person to touch that logic should know.

### The DMA path

`CTRL` bit 2 starts a host-visible DMA over the NPU's AXI master half. The
descriptor is the three registers at `0x38`–`0x40`: the address, the length
in words, and the direction and payload.

Those three registers are the tile engine's otherwise-unused registers, so
the descriptor does not disturb the array's own contract.

---

## 4. The peripheral windows

Each is 4 KiB and carries a register file. The register names are in the
module's own RTL (`rtl/harden/photonip_uart.sv`, `photonip_spi.sv`,
`photonip_i2c.sv`, `photonip_gpio.sv`, `photonip_watchdog.sv`,
`photonip_plic.sv`, `photonip_timer.sv`, `photonip_clk_rst.sv`,
`photonip_debug.sv`).

| Peripheral | What it does |
|---|---|
| **UART** | 16-byte TX/RX FIFOs, a fractional baud divider, loopback and a DMA-echo mode |
| **SPI** | master, up to four chip selects |
| **I2C** | single master, clock stretching |
| **GPIO** | 64-bit output, direction, pull and capture registers |
| **Watchdog** | a counter and a reset |
| **PLIC** | interrupt priority arbitration |
| **Timer** | 64-bit counter with a compare interrupt |
| **Clock/reset** | generates `clk_sys`, `clk_rtc`, `rst_sys_n`, `rst_aon_n` |
| **Debug** | RISC-V Debug 0.13 abstract commands |

**`camera`, `imu` and `display` are register-file stubs.** They are
addressable and they respond on the bus, but there is no signal processing
behind them. See the datasheet, §5.

---

## 5. Debug and JTAG

Four wires: `jtag_tck`, `jtag_tms`, `jtag_tdi`, `jtag_tdo`.

The debug module implements the **RISC-V Debug 0.13 abstract-command
subset**, reached over the `0x3_0007_0000` window or over JTAG. The probe
map is in `reports/jtag-access.json`; the package-side assignment is in
`reports/package-pinout.json`.

The bench in `tb/` does **not** use JTAG — it drives the AXI registers
directly, so the testbench has no dependency on a debug probe.

---

## 6. Running the bench

The bench program is in `tb/program.asm` (and `tb/program.hex` as machine
code). It is a real RV64IM program, and it exercises the paths that matter:

- a 64-bit store and load **across the 4 GiB boundary** — proving the
  address path is 64-bit all the way;
- `mul`, `mulhu`, `divu` and `remu` — the M extension;
- a NPU burst through its control window, checked against the golden
  vectors in `tb/vectors.json`.

```bash
iverilog -g2012 -o sim.vvp rtl/rv64_m_unit.sv rtl/rv64_core.sv tb/tb_rv64_core.sv
vvp sim.vvp
```

The reference model and the RTL implementation are compared **register by
register** — all 32 of them, not a signature. The expected result is
`match` with an empty `differences` array, in
`reports/rtl-sim-report.json`.

---

## 7. Writing your own program

The contract is RV64IM + Zicsr, machine mode.

**Not implemented, and not to be used:** the compressed (C), floating-point
(F/D) and vector (V) extensions. The instruction-set model **rejects** the
C extension explicitly rather than ignoring it, so a binary that uses it
fails loudly.

Toolchain:

```bash
riscv64-unknown-elf-gcc -march=rv64im_zicsr -mabi=lp64 -nostdlib \
  -T your.ld -o your.elf your.c
riscv64-unknown-elf-objcopy -O verilog --verilog-data-width=4 \
  your.elf your.hex
```

Link the reset vector at `0x0000_0000`, and put the stack and the data
section above `0x1_0000_0000` so the 64-bit path is used.

---

## 8. The authority

Every address, register name and size in this document comes from
`spec/device.json`:

| Field | What it holds |
|---|---|
| `memoryMap` | the 16 windows, their base, size, permissions and description |
| `blocks` | the 18 blocks, their ports, their RTL module and their address |
| `wires` | the 63 fabric connections |
| `pads` | the 34 pads, their side and their kind |
| `clocks`, `resets` | the two clock domains and the two reset domains |

If you change the design, regenerate the spec and re-read this document.
The generators make them agree; a hand edit would not.
