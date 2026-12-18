# Third-party components in the XR64 toolchain

**Why this file exists.** The design in this repository is Apache-2.0, and
the flow that produced it runs on a toolchain that is not. The licences of
those tools are facts about the toolchain, not about the design, and they
belong in writing rather than in a reviewer's head.

**What this file does *not* claim.** It does not claim that the design
infringes anything. Whether a given distribution is compliant is a legal
question, and this file is the engineering input to it, not the answer.

---

## The design

| Component | Licence | Notes |
| --------- | ------- | ----- |
| The XR64 design — RTL, flow scripts, constraints, generators | **Apache-2.0** | `LICENSE`, `NOTICE` |
| The PhotonIP device pipeline that generated it | **Apache-2.0** | The design is a *generated artefact*; the generator is Apache-2.0 too, so a third party can regenerate it from the spec |
| `photonip_rv64_core`, `photonip_rv64_m_unit` | **Apache-2.0** | Generated reference core. **Not** PicoRV32 — see the note below |

### A note on the CPU core

The hardening flow's templates ship a PicoRV32-derived file
(`PICORV32-LICENSE`, ISC, © 2015-2021 Claire Xenia Wolf) for *other* device
profiles. **The XR64 does not use it.** The XR64's CPU is
`photonip_rv64_core`, a generated single-issue RV64IM + Zicsr core written
for this design and licensed Apache-2.0 — the contract is 64-bit, and
PicoRV32 is a 32-bit core.

If you swap the core, the licence travels with it and `ip-manifest.json`
must be updated. The manifest is the record of that decision.

---

## The digital toolchain

These run **inside the pinned container image**, never on a user's host. The
container is `ghcr.io/tinytapeout/openlane2:ihp-v3.0.0.dev23`, digest
`sha256:0f09f8ac9da2c6a31595c8eb07de27844a2efd8a172ee28fe9b52ae2b86c9035`.

| Component | Version used | Licence | How it enters |
| --------- | ------------- | ------- | ------------- |
| Yosys | `0.46+e97731b9dda91fa5fa53ed87df7c34163ba59a41` | **ISC** | `scripts/synth.sh` — synthesis |
| OpenROAD | `87af90f72f3f9be1fdfa1d886f0dd8d8b8f34694` | BSD-3-Clause (tools) | `scripts/place.tcl`, `route.tcl`, `detail.tcl`, `finish.tcl` — place, route, STA |
| KLayout | `0.29.10` | **GPL-3.0** | `scripts/assemble.py`, `scripts/def2gds.py` — GDS stream-out; also the DRC engine |
| TritonRoute | bundled with OpenROAD | BSD-3-Clause | detailed routing |
| Icarus Verilog | bundled with the image | GPL-2.0 | `tb/` — the RTL simulation |

**KLayout is GPL-3.0.** That is a fact about the tool, not an accident. It
runs as a separate process against files on disk; it is not linked into the
design. A user who needs a differently-licensed layout engine can substitute
one — the GDS is the interface.

---

## The PDK

| Component | Version | Licence |
| --------- | ------- | ------- |
| IHP-Open-PDK, `ihp-sg13g2` | commit `5e6d592e4002946a4616f798c357f0f3c06cf3b6` | **Apache-2.0** per-file headers |

**The PDK is not redistributed in this repository.** It is downloaded and
indexed by commit, and mounted read-only into the container. The commit is
recorded in `flow/hardening-plan.json` and in `reports/toolchain.json`, so a
replay uses the same bits.

This is a deliberate policy, not an omission: a design that requires a
foundry NDA to reproduce, simulate or check is a commercial engagement, not
an open-silicon release.

---

## The benchmark

| Component | Licence | Use |
| --------- | ------- | --- |
| XRBench (MLSys 2023, arXiv:2211.08675) | per the authors' release | **Referenced, not redistributed.** The workload is cited and the per-layer MAC counts are *derived* from the benchmark's published MAESTRO layer dimensions. |

No XRBench source, model or data file is copied into this repository.

---

## The flow's own libraries

| Component | Licence |
| --------- | ------- |
| Python standard library | PSF |
| `json`, `hashlib`, `re`, `pathlib`, `subprocess` (stdlib only) | PSF |

The flow scripts use **only** the Python standard library, plus KLayout's
`klayout.db` module inside the container. There is no pip dependency to
resolve, no lockfile to drift, and no transitive licence to audit.

---

## How to check this inventory yourself

```bash
# The toolchain the flow actually used, measured:
cat reports/toolchain.json

# The PDK commit the design was checked against:
python3 -c "import json;print(json.load(open('flow/hardening-plan.json'))['pdk']['pdkCommit'])"

# The tool versions, measured against the pins:
python3 scripts/verify_toolchain.py
```

`verify_toolchain.py` exits **non-zero** if a measured version differs from
the pin, and writes what it measured to `reports/toolchain.json` either way.
A build that claims one toolchain and uses another cannot be replayed, so
that is a gate rather than a report.
