# Foundry gates — xr64-64

**Status:** NOT READY — 26 blocker(s), 0 waiver(s)
**Generated:** 2026-12-21T07:01:36.209Z
**Run:** `/home/node/.jaisiu/workspace/jaisiu/runs/four-chip-showcase/xr64-64`

## Gate A — Hierarchy freeze: NOT_RUN

| Check | Status | Detail |
|---|---|---|
| Streamed GDS present | pass | harden/gds/top_routed.gds · 232 cells · photonip_xr64_lp_hardened_routed |
| LEF abstract present | pass | harden/lef/photonip_xr64_lp_flat.lef · photonip_xr64_lp_flat · 4554 × 7471 µm · 40 pin(s) |
| Abstract size matches the hardened die | pass | LEF 4554 × 7471 µm; GDS 4554.001 × 7471.001 µm |
| Abstract exposes the block interface | pass | 40 LEF pin(s) |
| Run started from a decidable request | not_run | no preflight.json — this run was produced before the request preflight existed, so what it was asked to be is not recorded |
| Hardened netlist present | pass | harden/netlist/top_netlist.v |
| RTL functional simulation | pass | pass: rtl-sim-report.json |
| Cocotb block simulation | not_run | not run: this profile has no generated RTL bench for cocotb |

## Gate B — Density-aware routing and fill: FAIL

| Check | Status | Detail |
|---|---|---|
| Activ global density | fail | 0.00 % outside the official limit |
| GatPoly global density | fail | 0.00 % outside the official limit |
| Metal1 global density | fail | 0.00 % outside the official limit |
| Metal2 global density | fail | 0.00 % outside the official limit |
| Metal3 global density | fail | 0.00 % outside the official limit |
| Metal4 global density | fail | 0.00 % outside the official limit |
| TopMetal1 global density | fail | 0.00 % outside the official limit |
| All density windows | fail | 7 density finding(s) across 7 layer(s) |
| Activ filler present | fail | density fails but no fill record |
| GatPoly filler present | fail | density fails but no fill record |
| Metal1 filler present | fail | density fails but no fill record |
| Metal2 filler present | fail | density fails but no fill record |
| Metal3 filler present | fail | density fails but no fill record |
| Metal4 filler present | fail | density fails but no fill record |
| TopMetal1 filler present | fail | density fails but no fill record |
| Fill-aware precheck clean | not_run | the official precheck has no completion line (still running or aborted); partial empty tables are not a pass |

## Gate C — Antenna and via integrity: FAIL

| Check | Status | Detail |
|---|---|---|
| Antenna check after last metal edit | fail | latest log entry is fail — 0 net / 0 pin violation(s); official antenna deck: 75 violation(s) — 'Ant.e_Metal3', 'Ant.e_Metal4', 'Ant.e_Metal5', 'Ant.e_TopMetal1', 'Ant.e_TopMetal2' |
| Via-stack integrity after last metal edit | pass | latest log entry is pass |

## Gate D — Foundry signoff authority: FAIL

| Check | Status | Detail |
|---|---|---|
| Official DRC deck | fail | 2386 item(s) in 1 table(s) — violated: TM2.a, M5.a, TM2.b, M3.b, M2.b, M2.d (+21 more) |
| Official antenna deck | fail | 75 item(s) in 1 table(s) — violated: Ant.e_TopMetal1, Ant.e_TopMetal2, Ant.e_Metal3, Ant.e_Metal5, Ant.e_Metal4 |
| Official density deck | fail | 684 item(s) in 1 table(s) — violated: M5Fil.h, AFil.g, AFil.g2, M1Fil.h, M4Fil.h, M3.j (+8 more) |
| Electrical rule checks (well and latch-up tables) | pass | 4 table(s) clean: latchup, nbulay, nwell, pwellblock |
| LVS against schematic netlist | not_run | layout extracts cleanly with 1 error(s), but no schematic netlist exists to compare against — extraction is not LVS |
| Post-synthesis gate-level simulation | not_run | not run: no gate-level.json; run `photonip signoff simulations --run <dir> --execute` (required by digital block(s): cpu, npu, sram, npu_sram, rom, camera, imu, display, interconnect, timer, watchdog, plic, clock, debug, gpio, uart, spi, i2c) |
| Post-layout simulation | not_run | not run: no post-layout.json; a routed netlist plus SDF simulation has not been run (required by digital block(s): cpu, npu, sram, npu_sram, rom, camera, imu, display, interconnect, timer, watchdog, plic, clock, debug, gpio, uart, spi, i2c) |
| IR/EM integrity | not_run | not run: no harden/reports/ir-em-evidence.json; run the irem stage (required by digital block(s): cpu, npu, sram, npu_sram, rom, camera, imu, display, interconnect, timer, watchdog, plic, clock, debug, gpio, uart, spi, i2c) |
| Multi-corner timing/power | fail | failed: top_timing.rpt, top_wns.rpt |
| GDS streams back in clean and on grid | pass | 1802842 shape(s), self-contained, on grid |

## Gate E — Tapeout package closure: PASS

| Check | Status | Detail |
|---|---|---|
| Tapeout package manifest | pass | photonip.tapeout-package/v1 |
| GDS hash matches the package | pass | manifest e32216b9a3533be7…; file e32216b9a3533be7… |
| Die size matches the package | pass | GDS 4554.001 × 7471.001 µm |
| Top cell matches the package | pass | GDS top photonip_xr64_lp_hardened_routed; manifest photonip_xr64_lp_hardened_routed |
| Layer map covers the streamed layers | pass | 41 layer(s) mapped |
| Package reports are present | pass | 6 report(s) present |

## Gate F — not applicable

this run declares no board — no board.json at its root, so it owes no board check. That is the absence of an obligation, not a pass.

## Simulations

| Simulation | Status | Report |
|---|---|---|
| rtl | pass | rtl-sim-report.json |
| behavioral | pass | bench-report.json |
| corners | fail | top_timing.rpt, top_wns.rpt |
| antenna-via | fail | harden/tapeout/antenna-via-log.json |

