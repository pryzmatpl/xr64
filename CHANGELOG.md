# Changelog

All notable changes to the XR64 open-source release are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses [semantic versioning](https://semver.org/spec/v2.0.0.html).

**A revision is a design revision, not a software release.** The tags are
`vMAJOR.MINOR.PATCH`, and the tag is the version: see
[`docs/RELEASING.md`](docs/RELEASING.md) for what a tag means and what the
release manifest pins.

---

## [0.3.0] — 2026-12-18

The third public revision. It publishes the **placed-and-routed** die beside
the filled one, and it publishes the pictures of both. Every entry below is
about what the release now carries; nothing here claims a sign-off that did
not happen.

### Added

- **The routed die ships with the release, and its own gate ledger ships
  with it.** `gds/top_routed.gds.gz` (39,850,771 B, `gzip -1 -n` of
  `top_routed.gds`, 246,452,914 B, sha256 `e32216b9…`) beside its identity
  record `gds/routed-die.gds.gz.manifest.json`, which carries the compressed
  digest AND the source digest, so a reader proves
  `gunzip(asset) → sha256 == sourceSha256`. It is the **placed-and-routed**
  die: top cell `photonip_xr64_lp_hardened_routed`, 4554.621 × 7471.621 µm,
  232 cells, 2,230,333 placed references.
- **The routed die's own evidence**, published so the claims can be checked:
  `reports/routed-die/` — the gate ledger (`gates.json`: A not_run, B fail,
  C fail, D fail, E pass) and its human-readable form (`gates.md`), the
  power-grid check (`pdn-check.json`: core `VDD`
  and `VSS` **not connected**) with the four unconnected-node reports
  (`pdn-vdd.rpt`, `pdn-vss.rpt`, `pdn-iovdd.rpt`, `pdn-iovss.rpt`), the timing
  (`top_wns.rpt`: WNS −9.6351 ns, TNS −19,477.1738 ns), the density record,
  the DRC report of the routed die itself (`top_drc.rpt`: 296 violations —
  185 shorts, 110 metal-spacing, 1 minimum-cut), the antenna report
  (`antenna-check.rpt`: 735 net / 1003 pin violations), the power report
  (`top_power.rpt`), the timing report (`top_timing.rpt`), the stage ledger
  (`stage-ledger.json`), the package record (`package.json`) and the stream
  check (1,802,842 shapes, 232 cells, 0 off-grid vertices).
- **`docs/DIE.md`** — the two dies, as built. It names both, states which
  one each report was measured on, and gives the passes and the fails with
  the file that carries each one.
- **Pictures of both dies** in `docs/images/`, rendered from the published
  assets in the chip-toolchain container: the routed die as the metal stack
  (`routed-die.png`), 40 × 40 µm of its standard-cell array as a routing view
  (`routed-core.png`), 30 × 30 µm as metal (`routed-metal.png`), the whole
  die as a placement (`routed-placement.png`), and the filled die
  (`filled-die.png`, `filled-core.png`).
- **The sidecars that bind a picture to its geometry**:
  `docs/images/routed-die-geometry.json` and
  `docs/images/filled-die-geometry.json` carry the digest of the die each
  picture was drawn from, its bounding box, its cell and instance counts and
  its per-layer shape counts — all read out of the layout database, none
  typed in. `scripts/xr64-die-shots.py` and `scripts/xr64-die-geometry.py`
  render them.

### Changed

- **The README shows the die.** §1 now carries the routed die and the filled
  die as pictures, with the two digests and the two top cells, and states
  that neither is a tape-out.
- **The release workflow publishes both dies**, each with its own two-way
  digest-binding step, and its release notes say which die the DRC and
  antenna verdicts were measured on.

### Fixed

- **The CI now binds every published die to its identity record**, and every
  picture to a die the release ships. Two new gates: the two-way digest
  binding for both assets, and the sidecar-to-asset check that refuses a
  picture whose sidecar names a geometry the release does not publish.
- **The release published the wrong die, and said so.** The `0.2.0` release
  shipped the **filled** die — 1,015,185 fill cells, **zero** placed cell
  instances — and described it as the "filled, placed-and-routed die". The
  die that is actually placed and routed was never published. `0.3.0`
  publishes it, and the two are never conflated again.

### Known limitations at this revision

- The **routed die's** own gates do not pass: the power grid reports core
  `VDD`/`VSS` **not connected**, timing is WNS −9.6351 ns, six routed layers
  are outside the density limit, and the antenna deck reports 735 net /
  1003 pin violations. Its ledger ships with the release
  (`reports/routed-die/gates.md`).
- The foundry's **DRC, antenna and density verdicts were measured on the
  FILLED die**, not on the routed one. They must be re-run against the
  routed die before they are quoted as properties of it.
- The foundry's **local density windows fail** with 24 violations; the global
  floors are met. Both reports ship.
- **LVS has not run** — the IHP SG13G2 PDK ships no runnable LVS deck.
- **Multi-corner STA is not closed**, and **IR/EM never ran**.
- **There is no fabricated part**, so nothing about silicon timing, power or
  yield is claimed.
- `camera`, `imu` and `display` are register-file stubs.

---

## [0.2.0] — 2026-12-18

The second public revision. Every entry below is a correction to the
`0.1.0` revision, not to anything older.

### Added

- **The release documentation set.** A README rewritten from the artefacts
  rather than from the intent, plus `SECURITY.md`, `CODE_OF_CONDUCT.md`,
  `CHANGELOG.md` and `docs/RELEASING.md`. The README now distinguishes
  *measured*, *modelled*, *derived* and *absent* claims, and it states which
  artefact each claim comes from.
- **`docs/FLOW.md` §"Running the flow in this tree"** and §"The two OpenLane
  configurations" — the path remap the published layout needs, and the
  corrected 64-bit `VERILOG_FILES` list.
- **`docs/FLOW.md` §"The evidence is frozen"** — why the published run
  artefacts are pinned by digest rather than re-derived.
- **The filled die now ships with the release**, as
  `gds/top_filled.gds.gz` (11,499,796 B, `gzip -1 -n`) beside its identity
  record `gds/filled-die.gds.gz.manifest.json`, which carries the compressed
  digest AND the source digest, so a reader proves
  `gunzip(asset) → sha256 == sourceSha256`. The die is the one the DRC,
  antenna and density reports were measured on (`top_filled.gds`,
  64,981,904 B, sha256 `b98042de…`, top cell `photonip_xr64_lp`); it is
  **not** a tape-out, it is not a fresh re-run, and it does not close the
  monorepo-side licence gate L1. It is a **filled** die — the floorplan's
  geometry plus the fill cells the fill pass inserted — and it is **not**
  placed-and-routed: it carries zero placed cell instances, and the run that
  produced it has no placement or routing output. The other candidate die in
  the run corpus
  (`top_routed.gds`, 347,747,722 B, top cell
  `photonip_xr64_lp_hardened_routed`) is a **different design** and is not
  published.

### Changed

- **The README's quick start is now the set of commands that actually run in
  this tree.** The two simulations and the layout checks run as published; the
  full-die flow is stated as not runnable in place, with the reason and the
  remap.
- **The published `scripts/def2gds.py` and `scripts/write-stitch-manifest.py`
  now match the flow that produced the evidence.** `def2gds.py` adds the
  physical layer set — the prBoundary (189/0), the EdgeSeal ring (39/0, 39/4),
  the pad passivation openings (9/0) and bond pads (41/0), and the top-level
  labels — strips the text/Recog/NoDRC annotations, and stops with exit code 4
  writing an `.unrouted.gds` when the DEF carries fewer than 10 000 routed
  shapes. `PHOTONIP_ASSEMBLE=0` turns the assembly off; `PHOTONIP_SNAP_GRID`
  snaps shapes to a manufacturing grid (off by default). `write-stitch-manifest.py`
  now writes an explicit `failure` block whenever the stitch did not route the
  boundary, and writes the manifest atomically.

### Fixed

- **The CI's core-simulation gate was broken two ways, and both were
  measured.** The testbench reads its program from `rtl-sim/program.hex`
  (`tb/tb_rv64_core.sv:219`), and the published tree does not have that
  directory — it ships the NPU bench program at `tb/program.hex` instead. So
  `$readmemh` failed, the core executed an empty ROM, and the simulation
  printed `SIGNATURE 0000000000000000` / `HALTCODE 0000000000000001`. And
  the gate then looked for `PASS` in the output, which the testbench never
  prints: it prints `RESULT`, `SIGNATURE`, `HALTCODE`, `REGS` and `CYCLES`.
  The gate now writes the 39-word core-comparison program, runs the
  simulation, and compares **all 32 registers** against
  `reports/rtl-sim-report.json` — which is the comparison the report itself
  claims. Verified against the pinned container: the simulation reproduces
  the committed report register for register, signature
  `022b82739791e087` (decimal `156362045050183815`), 469 cycles.
- **The density gate's name claimed more than it checked.** It was called
  "The density result is inside every window" and checked the **global**
  coverage. It is now "The GLOBAL density floors are met", and a second gate
  requires the **failing** local density report to be present and non-empty
  — so deleting the evidence cannot turn into a pass.
- **The release notes' density row claimed the local windows passed.** They
  do not: the foundry's own deck fails them with 24 violations. The release
  body now has two density rows, global and local, and the failing report
  ships as a release asset.
- **The README's die-area claim.** It previously presented one area figure.
  There are three: the 1.96 mm² architectural estimate for the 3 nm process
  class, the 1.4 × 1.4 mm blueprint floorplan in `spec/device.json`, and the
  4.554 × 7.471 mm die the hardening flow measured on the IHP deck. The
  README now names all three and says which is which.
- **Two stale paths.** `reports/unresolved-peripherals.json`, not
  `harden/unresolved-peripherals.json`, in `docs/ARCHITECTURE.md` and
  `docs/TAPEOUT.md`.

### Documented, not fixed

These are **defects in the published tree**. They are named here and in the
README rather than hidden, and they are the upstream generator's to fix.

- **`spec/ip-manifest.json` is stale.** It records `rv32imc_core` / RV32IMC /
  `ilp32` / `pinned: false` — the 32-bit core socket — while the core that
  ships is `photonip_rv64_core` (RV64IM + Zicsr, lp64) and the flat top
  instantiates it. The manifest does not describe this design's IP.
- **`flow/openlane.json` names three files that are not in the tree**
  (`rtl/picorv32.v`, `rtl/rv32imc_core.sv`,
  `rtl/photonip_xr64_lp_rv32imc_wrapper.sv`). It is the 32-bit flow
  configuration. The corrected 64-bit list is in `docs/FLOW.md`.
- **The flow scripts expect a `harden/` working directory that the published
  tree does not have.** The flat top is at `rtl/harden/`, the plan at
  `flow/hardening-plan.json` and the scripts at `scripts/`, while
  `scripts/run.sh` reads `harden/rtl/`, `harden/hardening-plan.json` and
  `harden/<script>`. Reproducing the die needs the PhotonIP device pipeline to
  regenerate that tree, or the path remap documented in `docs/FLOW.md`.
- **The readable reference SoC under `rtl/` does not elaborate as a whole.**
  `rtl/photonip_xr64_lp_rv64im_wrapper.sv` instantiates `rv64im_core`, and
  no module by that name exists in the tree — the reference core's module
  name is `photonip_rv64_core`. The socket is a socket: it fixes the
  integration contract for an externally selected core. The flat top under
  `rtl/harden/` has no such gap.

---

## [0.1.0] — 2026-12-18

The first public revision. Everything above is a correction to it, not to
anything older.

### Added

- **The XR64 open release.** The device RTL (the readable reference SoC under
  `rtl/`, the synthesisable flat top under `rtl/harden/`), the self-checking
  testbenches and golden vectors under `tb/`, the OpenLane configurations and
  SDC constraints under `flow/`, the blueprint floorplan with its LEF and DEF
  under `gds/`, the evidence reports under `reports/`, the flow scripts under
  `scripts/`, the canonical device spec under `spec/`, and the documents under
  `docs/` and `ai_artifacts/`.
- **The CI.** Artefact integrity, the manufacturing-grid check, the foundry
  DRC and antenna deck reads, the density read, the functional bench read, the
  RV64IM core simulation, the flat-top elaboration, the module-instantiation
  check, the licence-hygiene job and the credential scan.
- **The tag-driven release workflow.** A release is a digest-addressed
  artefact: `RELEASE-MANIFEST.json` lists the SHA-256 and size of every file
  in the tag.
- **The issue template.** A report that a claim is unsupported by the evidence
  is a first-class option in it.
- **The licence set.** Apache-2.0 `LICENSE`, `NOTICE` and
  `THIRD-PARTY-LICENSES.md`.

### Fixed

- **The release elaborated to nothing.** The top's modules, its port names and
  the density claim were wrong. The flat top now elaborates, and the CI
  elaborates it on every pull request.
- **The NPU's AXI master had its response channels declared backwards.**
- **The headline promised "anyone can tape it out".** It does not, and the
  README now says what it does and does not establish.

### Known limitations at this revision

- The foundry's **local density windows fail** with 24 violations; the global
  floors are met. Both reports ship.
- **LVS has not run** — the IHP SG13G2 PDK ships no runnable LVS deck.
- **Multi-corner STA is not closed.**
- **Power and area are architectural estimates**, not characterised numbers.
- **There is no fabricated part**, so nothing about silicon timing, power or
  yield is claimed.
- `camera`, `imu` and `display` are register-file stubs.

---

[Unreleased]: https://github.com/pryzmatpl/xr64/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/pryzmatpl/xr64/releases/tag/v0.3.0
[0.2.0]: https://github.com/pryzmatpl/xr64/releases/tag/v0.2.0
[0.1.0]: https://github.com/pryzmatpl/xr64/releases/tag/v0.1.0
