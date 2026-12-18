# Security Policy

## Reporting a vulnerability

**Do not open a public issue for a security problem.** Report it privately to
**<agents@pryzm.at>**, with the subject line `security`.

Please include:

- what the issue is, and which file, artefact or flow stage it is in;
- how to reproduce it — the exact commands, and the environment (host,
  container image, PDK commit, tool versions);
- what an attacker or a user could achieve with it.

You will get an acknowledgement. If the report names a specific behaviour you
will get a response that says what happens next.

### What this project can and cannot fix

Be aware of the scope before you report, so the conversation is about the
right thing:

| the report is about | we can |
|---|---|
| A defect in the RTL, the flow scripts, the CI, or the documentation | fix it, and credit you in the changelog unless you prefer otherwise |
| A credential or a private key committed to this repository | remove it and rotate it immediately |
| A weakness in the design's threat model (e.g. the debug module is reachable) | document it, and treat it as a design defect to fix in the next revision |
| A weakness in the **PDK** (IHP-Open-PDK) | not ours to fix — we do not redistribute it, and we will route it upstream |
| A weakness in a **third-party tool** (Yosys, OpenROAD, KLayout, Icarus) | not ours to fix — it is the tool's own issue, and we will route it upstream and pin around it |
| A vulnerability in the design that requires a fabricated part to exploit | not exploitable today — there is no silicon — and it is recorded as a design note for the next revision |

## What this design does and does not protect

XR64 is a **reference design**, published so that the work can be reproduced
and continued. It is not a security-hardened product. Reading this section
before you use it will save you the trouble.

**It is not secure boot.** The boot ROM holds the reset vector, a bring-up
runtime and a debug loader. There is no authenticated firmware, no signature
check and no rollback protection. Anyone with the ability to program the boot
ROM controls the machine.

**The debug module is not locked down by default.** The RISC-V Debug 0.13
abstract-command subset is implemented so that the core is debuggable. The
access policy is a board-level decision this repository does not make for
you: on a real board, hold the debug interface in reset until your own
firmware enables it, and drive it over a physical connection rather than a
network-reachable one.

**The AXI4-Lite fabric has no access control.** Every slave — the SRAM, the
NPU's control window, the peripheral register files — is reachable from the
CPU's bus with no privilege separation, no memory-protection unit and no
peripheral-level permission model. On a real system, the isolation is
firmware's job, and the memory map in [`docs/PROGRAMMING.md`](docs/PROGRAMMING.md)
is where you would put it.

**Three peripherals are addressable stubs.** `camera`, `imu` and `display` have
no behavioural model in this release — they are register-file windows with no
signal processing behind them
([`reports/unresolved-peripherals.json`](reports/unresolved-peripherals.json)).
They are not attack surfaces today, because they do nothing; they will be when
they do.

**The flow runs third-party tools.** Yosys, OpenROAD, KLayout and Icarus
Verilog parse files. A hostile file in the flow's input directory is a
hostile input to those tools. The toolchain is pinned to exact versions and
digests — [`flow/hardening-plan.json`](flow/hardening-plan.json) → `pdk` — and
`scripts/verify_toolchain.py` refuses to continue on a mismatch, but the
pinning fixes *which* tools run, not what they do with untrusted input. Run
the flow on inputs you trust.

**There is no secret material in this repository, and the CI checks that.**
The licence-hygiene job scans the tree for credential-shaped literals on
every pull request, including from forks. If you find any, report it
immediately: a credential in a public repository's history is a credential in
the world.

## Supported versions

This project publishes design revisions, not a maintained software product.
There is no long-term-support branch.

| revision | security fixes |
|---|---|
| The latest tagged release | yes |
| Anything older | no — move to the latest release |

A design revision is not patchable in place in the usual sense: the fixes land
in the generator, and the next regeneration produces a new revision. If you
need a fix and cannot regenerate, ask — that is a conversation worth having.

## Scope of the "supported" set

The version in the top-left of [`CHANGELOG.md`](CHANGELOG.md) is the current
revision. The published CI runs on every pull request and on every push to
the default branch; its jobs are the artefact-integrity check, the layout
grid check, the foundry-deck reads, the functional simulation and the flat-top
elaboration, the licence check and the credential scan.
