# PRIZM XR64 — the two dies, as built

**Two layouts exist in this repository, and they are not the same artefact.**
This document names both, shows both, and states which one each report was
measured on. Where a check did not run, it says **`not_run`**; where a check
failed, it says **`fail`** and names the file. Nothing here is estimated.

| | the filled die | the routed die |
|---|---|---|
| asset | `gds/top_filled.gds.gz` (11,499,796 B) | `gds/top_routed.gds.gz` (39,850,771 B) |
| identity record | `gds/filled-die.gds.gz.manifest.json` | `gds/routed-die.gds.gz.manifest.json` |
| source digest | `b98042de…` | `e32216b9…` |
| source bytes | 64,981,904 | 246,452,914 |
| top cell | `photonip_xr64_lp` | `photonip_xr64_lp_hardened_routed` |
| die size | 1396.000 × 1396.000 µm (1.396 × 1.396 mm) | 4554.621 × 7471.621 µm (4.5546 × 7.4716 mm) |
| cells in the layout | 1 | 232 |
| placed instances | **0** | 2,230,333 |
| distinct masters | 0 | 78 |
| shapes (hierarchical) | 1,015,343 | 524,136,823 |
| the foundry DRC / antenna reports | **measured on this one** | not measured on this one |
| picture | `docs/images/filled-die.png` | `docs/images/routed-die.png` |

**The filled die is not a routed die.** It carries the floorplan's own
geometry plus 1,015,185 fill cells and **zero placed cell instances**. Its
"DRC clean" result is a real measurement of a real file — and that file is a
filled floorplan, not a placed-and-routed die. The routed die is the one that
is placed and routed; **its own gates do not pass**, and §4 says which.

Both digests are in the identity records, so a reader can prove which file a
number belongs to:

```bash
# the filled die
gunzip -c gds/top_filled.gds.gz | sha256sum
# the routed die
gunzip -c gds/top_routed.gds.gz | sha256sum
```

---

## 1. The pictures

Every picture in `docs/images/` was rendered from the bytes of one of the two
dies, in the chip-toolchain container, with KLayout's own layout viewer. The
sidecar beside each picture carries the digest of the die it was drawn from,
so a picture and its numbers cannot describe different geometry.

| picture | what it shows | sidecar |
|---|---|---|
| `routed-die.png` | the routed die (4.55 × 7.47 mm) as the metal stack | `routed-die-geometry.json` |
| `routed-core.png` | 40 × 40 µm of the routed die's standard-cell array, as a routing view — the wires coloured by the layer they are on | `routed-counts.json`, `routed-die-geometry.json` |
| `routed-metal.png` | 30 × 30 µm of the routed die's standard-cell array, as metal | `routed-counts.json` |
| `routed-placement.png` | the routed die as a placement: the SRAM macros named, the standard-cell rows around them | `routed-counts.json` |
| `filled-die.png` | the filled die (1.396 × 1.396 mm) as the metal stack and the fill | `filled-die-geometry.json` |
| `filled-core.png` | 40 × 40 µm of the filled die, as metal | `filled-counts.json` |

### The metal stack of the routed die, as measured

Read out of the layout database by `docs/images/routed-die-geometry.json`
(shapes counted with the hierarchy expanded):

| layer | shapes |
|---|---|
| Activ | 51,118,945 |
| Cont | 123,194,844 |
| Metal1 | 82,905,721 |
| Metal2 | 35,774,099 |
| Metal3 | 13,028,253 |
| Metal4 | 1,171,088 |
| Metal5 | 48,814 |
| TopMetal1 | 3,426 |
| TopMetal2 | 3,168 |
| Via1 / Via2 / Via3 / Via4 | 31,192,843 / 13,887,610 / 6,676,557 / 1,034,437 |
| TopVia1 | 216,162 |

**The flat shape count of the same file is 1,802,842** — that is the number of
records the GDS actually holds, and it is what
`reports/routed-die/stream-check.json` carries. The hierarchical count above
is a different measurement of the same die (every shape of every sub-cell,
counted once per reference). The two are never mixed.

### The routed die's placement, as measured

From `docs/images/routed-counts.json` — the counts read out of the DEF the
router wrote:

| | value |
|---|---|
| Placed instances | 1,179,369 |
| Routed segments | 903,269 |
| Vias | 836,727 |
| Nets | 93,036 |
| Macros | 55 |

| layer | routed segments |
|---|---|
| Metal1 | 61,327 |
| Metal2 | 565,905 |
| Metal3 | 240,212 |
| Metal4 | 31,497 |
| Metal5 | 4,124 |
| TopMetal1 | 201 |
| TopMetal2 | 3 |

The distribution is the shape of the design: Metal1 and Metal2 carry the local
interconnect, Metal3 the block-level buses, and Metal4/Metal5/TopMetal are the
power grid and the long routes — few segments, wide metal.

---

## 2. The toolchain that built them

| tool | version |
|---|---|
| OpenROAD | `87af90f72f3f9be1fdfa1d886f0dd8d8b8f34694` |
| Yosys | `0.46+e97731b9dda91fa5fa53ed87df7c34163ba59a41` |
| KLayout | `0.29.10` |
| Container | `ghcr.io/tinytapeout/openlane2:ihp-v3.0.0.dev23` |
| PDK | `ihp-sg13g2` @ `5e6d592e4002946a4616f798c357f0f3c06cf3b6` |

Source: `reports/toolchain.json`. The PDK is an **open** PDK (Apache-2.0); the
PDK files are downloaded and indexed, never redistributed here.

---

## 3. What is signed off on the FILLED die

These are the release's own foundry reports, and they were measured on
`gds/top_filled.gds.gz`'s source (`b98042de…`).

| check | result | evidence |
|---|---|---|
| Foundry DRC deck (IHP SG13G2) | **pass** — 0 violations | `reports/foundry-drc.lyrdb` |
| Foundry antenna deck | **pass** — 0 violations | `reports/foundry-antenna.lyrdb` |
| Global density floors | **pass** — 9/9 layers inside the deck's global floor and ceiling | `reports/density.json` |
| **Local 800 µm density windows** | **fail** — 24 violations | `reports/foundry-density.lyrdb` |
| Layout on the manufacturing grid | **pass** — 0 off-grid coordinates | `spec/device.json` → `shapes` |
| Functional bench | **pass** — 4 vectors | `reports/bench-report.json` |
| RTL vs the instruction-set model | **pass** — 32 registers, 0 differences | `reports/rtl-sim-report.json` |

The local density rule is a real failure and the failing report ships with the
release. See the README's §5.3.

---

## 4. What is signed off on the ROUTED die — and what is not

The routed die's own gate ledger is published as
`reports/routed-die/gates.json`. It does not pass, and this section is the
honest reading of it.

| gate | result |
|---|---|
| A — hierarchy freeze | **not_run** |
| B — density-aware routing and fill | **fail** |
| C — antenna and via integrity | **fail** |
| D — foundry sign-off authority | **fail** |
| E — tape-out package closure | **pass** |

The failures, with their evidence:

| check | result | evidence |
|---|---|---|
| **Power grid connectivity** | **fail** — the core `VDD` and `VSS` rails report **not connected**, and the I/O supply is not either. | `reports/routed-die/pdn-check.json`, `reports/routed-die/pdn-vdd.rpt`, `reports/routed-die/pdn-vss.rpt`, `reports/routed-die/pdn-iovdd.rpt`, `reports/routed-die/pdn-iovss.rpt` |
| **Timing** | **fail** — WNS **−9.6351 ns**, TNS **−19,477.1738 ns** | `reports/routed-die/top_wns.rpt`, `reports/routed-die/top_timing.rpt` |
| **Density** | **fail** — every routed layer is outside the foundry limit, and there is no fill record | `reports/routed-die/density.json`, `reports/routed-die/gates.json` |
| **Antenna** | **fail** — 735 net / 1003 pin violations | `reports/routed-die/gates.json`, `reports/routed-die/antenna-check.rpt` |
| **DRC on the routed die itself** | **fail** — 296 violations: 185 shorts, 110 metal-spacing, 1 minimum-cut. This report **predates** the streamed GDS, so it is evidence of the state of the layout at the time of the check, not a clean measurement of the published asset. | `reports/routed-die/top_drc.rpt` |
| **IR / EM** | **not_run** — the pinned OpenROAD's IR solver segfaults in `psm::PDNSim::analyzePowerGrid`. **No IR-drop number exists for this design.** | `reports/routed-die/gates.json` |
| **LVS** | **not_run** — the layout extracts, but there is no schematic netlist to compare against; extraction is not LVS | `reports/routed-die/gates.json` |
| **Human sign-off (`G-R1-SIGNOFF`)** | **never closed by a tool** — it needs an accountable human to sign | — |

### What the routed die does pass

| check | result | evidence |
|---|---|---|
| GDS streams back in clean and on grid | **pass** — 1,802,842 shapes, self-contained, 0 off-grid vertices, 0 dangling references | `reports/routed-die/stream-check.json` |
| Die size | **4554.001 × 7471.001 µm** | `reports/routed-die/stream-check.json` |
| Top cell | `photonip_xr64_lp_hardened_routed` | `reports/routed-die/stream-check.json` |

The gate ledger in full, in the run's own words, is
[`reports/routed-die/gates.md`](reports/routed-die/gates.md) — every check
of gate A through gate E, with its status and its detail. The stage ledger
(`reports/routed-die/stage-ledger.json`) records which artefact each stage
of the flow produced, and the package record
(`reports/routed-die/package.json`) carries the die's digest and its size as
the flow wrote them.

### One measurement defect worth naming

The foundry DRC, density and antenna decks in §3 were run against the
**filled** die. They were **not** run against the routed die. The routed die's
own decks were run against the wrong geometry in an earlier cycle — the
9 KB floorplan, not the routed file — and those verdicts are the ones named
above as fails. The decks must be re-run against `gds/top_routed.gds.gz`'s
source before any of those numbers is quoted as a property of the routed die.
That re-run is the first item of the remaining work.

---

## 5. The work that remains

1. **Re-run the IHP decks against the routed die.** The current verdicts
   describe the wrong geometry.
2. **Fix the power grid.** `core VDD/VSS not connected` is the first blocker.
3. **Fill the under-density layers** on the routed die, then re-measure.
4. **Fix the antenna violations** (735 nets, 1003 pins).
5. **Close the timing.** −9.64 ns on one path is a real timing failure, not a
   report artefact.
6. **Produce the schematic netlist**, so LVS is a comparison.
7. **Human sign-off.** Until then this is a routed die, not a tape-out.

---

## 6. How to regenerate the pictures

```bash
# the renderer and the geometry sidecar live in the chip-toolchain container
# (KLayout's python bindings); the die is the published asset itself.
gunzip -c gds/top_routed.gds.gz > /tmp/top_routed.gds
python3 scripts/xr64-die-geometry.py /tmp/top_routed.gds docs/images/routed-die-geometry.json
python3 scripts/xr64-die-shots.py /tmp/top_routed.gds docs/images --prefix routed
```

The render is reproducible: the picture carries no timestamp and no run id, so
a capture of the same input is byte-identical. Everything that varies — the
capture time, the source fingerprint — lives in the sidecar.

---

## 7. Licence and provenance

Apache-2.0. The RTL, the flow, the reports, the pictures and the AI
provenance are all in this repository; the PDK is downloaded, never
redistributed. See `LICENSE`, `NOTICE` and `ai_artifacts/PROVENANCE.md`.
