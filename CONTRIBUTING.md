# Contributing to XR64

This is an open-silicon release. Contributions are welcome — but read
[`ai_artifacts/PROVENANCE.md`](ai_artifacts/PROVENANCE.md) first if you have
not: this design was produced by an AI-assisted flow, and the rules below
exist because of what that means.

---

## The one rule

**A claim needs an artefact.**

If you write "the design meets the deadline" in a commit message, a README or
a doc, there must be a file in this repository that a third party can open and
check. If there is not, either produce the artefact or remove the claim.

This is not bureaucracy. It is the difference between a design that a foundry
can evaluate and a design that sounds good.

---

## What "tier" means here

Every claim in this repository carries a tier. Use them:

| Tier | Means |
|---|---|
| **measured** | A deterministic tool produced the number, and the artefact is in the repository. |
| **modelled** | The number comes from a model with a stated basis and a stated sensitivity. |
| **derived** | The number is computed from other measured or published quantities. |
| **absent** | There is no evidence. Say so. |

`not_run` is a legitimate result and **must** be reported as `not_run`. It is
never a pass. A deck that could not run is a gap, and gaps are documented, not
papered over.

---

## Style

### Claims, not adjectives

```
✗  "The design is fully DRC-clean and production-ready."
✓  "The IHP SG13G2 DRC deck reports 0 violations
   (reports/foundry-drc.lyrdb, 2026-12-18). LVS has not run: the PDK
   ships no runnable LVS deck."
```

### Report the failure, then the fix

The four defects in [`ai_artifacts/PROVENANCE.md`](ai_artifacts/PROVENANCE.md)
§3 are the model. Each one says what the symptom was, what the mechanism was,
and where the fix lives. A fix in the **generator** is worth ten fixes in the
output, because the output is regenerated.

### Say what a number is not

An area estimate is not an area. A power estimate is not a power. Say which
one you have, every time.

### Name the artefact, not the report

"The die is DRC-clean" is a claim. "`reports/foundry-drc.lyrdb` has 0
violation items" is evidence. The first can be wrong without anything in the
repository noticing; the second cannot.

---

## Before you open a pull request

```bash
# 1. The functional checks.
#
#    The core testbench reads its program from rtl-sim/program.hex — that
#    directory has to exist and hold the 39-word core-comparison program.
#    It is NOT tb/program.hex, which is the NPU bench program. The README
#    §4.2 has the program and the expected output.
mkdir -p rtl-sim && cp <the program from README §4.2> rtl-sim/program.hex
iverilog -g2012 -o sim.vvp rtl/rv64_m_unit.sv rtl/rv64_core.sv tb/tb_rv64_core.sv
vvp sim.vvp
#    expect: RESULT halted / SIGNATURE 022b82739791e087 / HALTCODE 0...0

iverilog -g2012 -o top.vvp -s photonip_xr64_lp_flat \
  rtl/harden/*.sv tb/stub_sg13g2_sram.sv

# 2. The grid. This is the fastest way to catch a floorplanner change.
python3 -c "
import json
d=json.load(open('spec/device.json'))
bad=[(k,s[k]) for s in d['shapes'] for k in ('x0','y0','x1','y1','x','y')
     if k in s and abs(s[k]*1000-round(s[k]*1000))>1e-6]
print('off-grid coordinates:', len(bad))
assert not bad, bad[:10]"

# 3. The CI does the rest — artefact integrity, the foundry decks,
#    density, the licence check and the credential scan.
```

If you change the floorplanner, the RTL or the flow, **re-run the foundry DRC
deck** before you claim anything about the layout. It is the claim that
matters most, and it is the one the CI reads.

---

## Changing the design

The design is **generated**. Its source of truth is the device spec and the
profile, not the files in `rtl/`.

```
spec.ts + the profile
   │
   ├─► device.json ──► rtl/, tb/, flow/, scripts/, gds/, docs/
   │
   └─► hardening-plan.json ──► the flow that builds the die
```

If you edit a generated `.sv` file by hand, the next regeneration will
overwrite it. Change the generator, or change the spec. The generators live
in the PhotonIP suite — this repository ships their **output**.

The flow is **digest-bound**: the manifests record SHA-256 of every base
artefact, so a change to one file is visible in the manifest. Do not
regenerate the manifest to hide a change — that is the one thing you must not
do.

---

## The published tree is a snapshot

This repository is the **published snapshot** of the design, not its source.
The relationship is *generator → snapshot*, and it is checked: every file in
the tree is classified as `canonical` (byte-identical to a tracked source),
`evidence` (a frozen run artefact, pinned by digest), `metadata` (authored
for the publication) or `mirror` (a declared second view of one artefact).

**If you add a file, it must be classified.** An unclassified file is a
finding, not a silent inclusion, and the drift gate fails on it.

---

## Licensing

Your contribution is Apache-2.0, like the rest. If you bring in code from
elsewhere, it carries its own licence and it goes in
[`THIRD-PARTY-LICENSES.md`](THIRD-PARTY-LICENSES.md) with its version and how
it enters the build.

**PDK files are never redistributed.** The IHP PDK is downloaded and indexed
by commit. If your change needs a PDK file, it needs a mount, not a copy.

---

## AI-generated contributions

They are welcome. They are also subject to exactly the same gates as
human-authored work.

The requirement is not "a human wrote it". The requirement is **that it
passes**: the testbench agrees with the model, the foundry deck agrees with
the layout, and the claim in your description maps to an artefact. If an AI
wrote it and the checks pass, it is a contribution.

If AI tooling was involved, say so in the pull request. That is not disclosure
for its own sake — it tells the reviewer where to look hardest.

---

## Reporting a problem

Use the issue template. A report that a **claim in the documentation is not
supported by the evidence** is a first-class bug here, and the template has an
option for exactly that — please use it rather than filing it as "the docs are
wrong".

For a **security** problem, do not open an issue. Read
[`SECURITY.md`](SECURITY.md).

---

## Code of conduct

Be direct, be technical, and argue about the design rather than the person.
The tone of the existing commit history is the standard: precise, evidence
first, and a correction stated as plainly as the original claim.
[`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) sets out what that means in full.
