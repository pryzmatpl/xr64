# Releasing XR64

The release procedure for `github.com/pryzmatpl/xr64`. It is written to be
executed by a person or an agent without asking follow-up questions.

- **Repository:** <https://github.com/pryzmatpl/xr64>
- **Licence:** Apache-2.0
- **The tag IS the version.** `v0.3.0` is revision 0.3.0. There is no version
  string anywhere else that can disagree with it.

---

## 1. What a release is

A release is a **digest-addressed artefact**. The tag names a commit; the
release manifest lists the SHA-256 and the byte size of every file in it. A
release that shipped different files than the repository would be a release
that could not be verified, so the manifest is built from the tagged tree and
published with the release.

**The release ladder.** The PhotonIP open-silicon strategy defines four
states, and a revision says which one it is:

| state | what it means | XR64 at `v0.3.0` |
|---|---|---|
| `blueprint-complete` | the spec, the reference package, the bench, the floorplan and the GDS/LEF/DEF are reproducible from the committed generator | **this revision** |
| `local-verified` | local preconditions pass: wiring, functional bench, a local DRC subset, package completeness, manifest digests | not reached |
| `tapeout-ready` | every applicable signoff gate passes with independent evidence | **not reached** |
| `released` | a digest-addressed, immutable release package with human approval | the tag, not the signoff |

`v0.3.0` publishes the `blueprint-complete` rung. **Do not describe a
`blueprint-complete` revision as tape-out-ready** — the density deck fails
with 24 violations, LVS has not run, and there is no fabricated part. The
release workflow's own notes say so, and the README's §5 says so.

`v0.3.0` publishes **two** dies: the filled one and the placed-and-routed
one. The routed die's own gates do not pass, and its ledger ships with the
release. Publishing it is not a sign-off claim; the ladder is unchanged.

---

## 2. Why the evidence is frozen

The published reports are **frozen bytes**, not regenerated numbers. This is
deliberate, and it is the one decision in the release that needs explaining.

The XR64 device run directory is git-ignored, machine-specific and about 11 GB.
Its artefacts carry the host that measured them. Measured directly from the
run and from the published copies:

| artefact | the machine-specific value | the run | the published copy |
|---|---|---|---|
| `flow/hardening-plan.json` | `"concurrency"` | 1 | 4 |
| `flow/hardening-plan.json` | `"availableMemoryMb"` | 10 160 | 36 014 |
| `reports/bench-report.json` | `"elapsedMs"` | 5 | 3 |
| `reports/drc-report.json` | `"checkedAt"` | `10:56:09` | `10:40:36` |

A gate that demanded "re-run the flow and compare the bytes" would therefore
fail **on every machine and on every re-run**, because a timing and a
timestamp are never reproducible. A gate that cries wolf is a gate that gets
deleted, and a deleted gate is worse than no gate.

So the evidence is frozen, and the **digests are pinned** instead. The export
manifest records the SHA-256 of every published file, and the drift gate proves
nobody edited them since. What the frozen bytes cannot do is be *re-derived*;
what they can do is be *verified*. That is the trade, and it is stated here so
nobody reads "frozen" as "stale".

**The provenance is not lost.** The export map records where each frozen file
came from — the run path it was copied from — so "measured where, and when?"
still has an answer. The generator's own source is the device spec and the
profile; [`ai_artifacts/PROVENANCE.md`](../ai_artifacts/PROVENANCE.md) §2 has
the dependency graph.

---

## 3. Prerequisites

| Need | Why |
|---|---|
| `git` with push access to `github.com/pryzmatpl/xr64` | the tag and the branch |
| The `gh` CLI, authenticated | creating the release and uploading assets |
| `GITHUB_TOKEN` with `contents: write` | supplied by Actions; a local run needs a PAT |
| Python 3 | the release's own checks are standard-library only |
| Icarus Verilog | the CI's two simulations |
| Docker | only for the EDA flow — **not** for a release |

**No credential is ever read from a file inside the repository.** GitHub
credentials come from the environment only.

---

## 4. The gates

Run these in order. **Any non-zero exit stops the release.**

| # | Command | Correct result |
|---|---|---|
| 1 | The core simulation (README §4.2 — it needs `rtl-sim/program.hex`) | exit 0, `SIGNATURE 022b82739791e087`, 32 registers matching the report |
| 2 | `iverilog -g2012 -o top.vvp -s photonip_xr64_lp_flat rtl/harden/*.sv tb/stub_sg13g2_sram.sv` | exit 0, the flat top elaborates |
| 3 | The grid check (README §4.3) | `off-grid coordinates: 0` |
| 4 | The foundry deck read (README §4.3) | `drc: 0`, `antenna: 0`, `density: 24` |
| 5 | The artefact-integrity job | every required artefact is present |
| 6 | The licence job | `LICENSE`, `NOTICE` and `THIRD-PARTY-LICENSES.md` are present |
| 7 | The credential scan | no credential-shaped literal |
| 8 | The CI run on the tag's commit | green |

**Gate 4 is expected to print `density: 24`.** That is the failing local
density deck, and it ships on purpose. The CI's density job checks the
**global** floors — `reports/density.json`, 9/9 layers inside the deck's
window — and does not pretend the local windows pass. A release that changed
that number to 0 would be a release that had deleted the evidence.

---

## 5. The procedure

### 5.1 Prepare

```bash
git fetch origin
git checkout main
git pull --ff-only
```

The working tree must be clean. Uncommitted changes are not released — they
are a side artefact, and the release manifest is built from the **committed**
tree.

### 5.2 Update the changelog

Add the revision to [`CHANGELOG.md`](../CHANGELOG.md) under a new heading,
and move the `[Unreleased]` link to compare against the new tag.

```markdown
## [0.2.0] — 2026-XX-XX

...

[Unreleased]: https://github.com/pryzmatpl/xr64/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/pryzmatpl/xr64/releases/tag/v0.2.0
```

### 5.3 Commit and tag

```bash
git add CHANGELOG.md
git commit -m "docs(xr64): the 0.2.0 changelog"
git tag -a v0.2.0 -m "PRIZM XR64 v0.2.0"
git push origin main
git push origin v0.2.0
```

**The tag name is checked.** The release workflow refuses a tag that is not
`vMAJOR.MINOR.PATCH`, because a tag that is not a version cannot be the
version.

### 5.4 Let the release workflow run

The push of the tag triggers `.github/workflows/release.yml`. It:

1. checks the tag is `vMAJOR.MINOR.PATCH`;
2. checks the required artefacts are present;
3. checks the foundry decks are clean — **the DRC and antenna decks only**;
   the density deck is deliberately not a release blocker, because it fails
   and that failure is documented;
4. checks the layout is on the manufacturing grid;
5. builds `RELEASE-MANIFEST.json` from `git ls-files`, with the SHA-256 and
   the size of every file, plus the tag and the commit;
6. publishes the release with the manifest, the GDS and the key reports as
   assets.

Watch it. The workflow's own release notes list what was **not** closed at the
tag — LVS, multi-corner STA, IR/EM, gate-level and post-layout simulation,
package qualification, yield and security — and that list is part of the
release, not an appendix to it.

### 5.5 Verify the release

```bash
gh release view v0.2.0
gh release download v0.2.0 --pattern RELEASE-MANIFEST.json
```

Then check the manifest against the tree:

```bash
python3 - <<'PY'
import hashlib, json, os, subprocess
manifest = json.load(open("RELEASE-MANIFEST.json"))
bad = []
for path, entry in manifest["files"].items():
    if not os.path.isfile(path):
        bad.append((path, "missing")); continue
    with open(path, "rb") as h:
        digest = hashlib.sha256(h.read()).hexdigest()
    if digest != entry["sha256"]:
        bad.append((path, "digest differs"))
print("files:", manifest["fileCount"], "| mismatches:", len(bad))
for p, why in bad[:10]:
    print("  ", why, p)
raise SystemExit(1 if bad else 0)
PY
```

---

## 6. What is in the release assets

| Asset | What it is |
|---|---|
| `RELEASE-MANIFEST.json` | the digest of every file in the tag — the artefact's identity |
| `gds/photonip_xr64_lp.gds` | the **blueprint floorplan** (9 KB), not the filled die |
| `gds/top_filled.gds.gz` | the **filled die** — the floorplan's geometry plus 1,015,185 fill cells, **not** placed-and-routed — the one the DRC, antenna and density reports were measured on — at `gzip -1 -n` |
| `gds/filled-die.gds.gz.manifest.json` | the filled die's identity: compressed digest, source digest, and what the asset does not establish |
| `gds/top_routed.gds.gz` | the **placed-and-routed die** — top cell `photonip_xr64_lp_hardened_routed`, 4554.621 × 7471.621 µm, 232 cells, 2,230,333 placed references — at `gzip -1 -n`. Its own gates do not pass, and it says so. |
| `gds/routed-die.gds.gz.manifest.json` | the routed die's identity: compressed digest, source digest, and what the asset does not establish |
| `reports/foundry-drc.lyrdb` | the foundry DRC report — 0 violations |
| `reports/foundry-antenna.lyrdb` | the foundry antenna report — 0 violations |
| `reports/density.json` | the **global** density measurement — 9/9 layers inside the window |
| `reports/bench-report.json` | the functional bench — 4 vectors, all passed |
| `reports/rtl-sim-report.json` | the core-versus-model comparison — 32 registers, 0 differences |

**The filled die ships with this release.** It is the die the DRC, antenna
and density reports describe: `harden/gds/top_filled.gds` (64,981,904 B,
sha256 `b98042de…`, top cell `photonip_xr64_lp`), compressed with
`gzip -1 -n` to 11,499,796 B and attached as `gds/top_filled.gds.gz`.
`gds/filled-die.gds.gz.manifest.json` carries both digests, so a reader
proves `gunzip(asset) → sha256 == sourceSha256`; the release workflow proves
the same thing before it uploads anything.

It is published as a **release asset and a tree file together** — the
compressed derivative is under GitHub's 100 MiB per-file limit, so it can
travel with the tag, and a reader who has the tag has the die.

The filled die is **not** a tape-out: no foundry sign-off, no human
`SignoffRecord`, no silicon; LVS has not run; and the foundry's own density
deck fails the local 800 µm windows with 24 violations. The `gds/` file
beside it in the tree, `gds/photonip_xr64_lp.gds`, is still the 9 KB
floorplan.

**It is not placed-and-routed either.** It is a **filled** die: the 9,216 B
floorplan's own geometry plus the fill cells the fill pass inserted
(1,015,185 of them, across 9 layers — `harden/tapeout/fill.json` records
both the input and the output). It carries **zero placed cell instances**,
and the run that produced it has no placement or routing output at all.
`reports/readiness.json` says the same thing in the tree's own words: "GDS
is a floorplan with block footprints, pads, power grid and bus spines; it is
not placed-and-routed." The DRC and density numbers above are real
measurements **of this filled die** — they say the filled die is clean on
the foundry deck, not that a routed layout exists.

**The ROUTED die is a different geometry, and it is published too.**
`gds/top_routed.gds.gz` is the **placed-and-routed** layout: top cell
`photonip_xr64_lp_hardened_routed`, 4554.621 × 7471.621 µm, 232 cells,
2,230,333 placed references, source `harden/gds/top_routed.gds`
(246,452,914 B, sha256 `e32216b9…`), compressed with `gzip -1 -n` to
39,850,771 B. `gds/routed-die.gds.gz.manifest.json` carries the same two-way
digest binding, so a reader proves the asset is that die.

It is published **as a routed layout whose own sign-off has not passed**, and
its evidence ships with it: `reports/routed-die/gates.md` (A not_run, B fail,
C fail, D fail, E pass), `reports/routed-die/pdn-check.json` (core `VDD` and
`VSS` **not connected**), `reports/routed-die/top_wns.rpt` (WNS −9.6351 ns),
`reports/routed-die/top_drc.rpt` (296 violations), and
`reports/routed-die/antenna-check.rpt` (735 net / 1003 pin violations).

The DRC, antenna and density verdicts above were measured on the **filled**
die. They are **not** measurements of the routed die, and the two are never
conflated. `docs/DIE.md` states which report belongs to which die.

**One more routed file exists and is still not published.** The run corpus
holds a second routed layout,
`runs/four-chip-showcase/xr64-64/gds/top_routed.gds` (347,747,722 B, sha256
`d92051af…`) — a different file from the same run, with a different top
structure. It is not published, because no report in this release describes
it and it would attach a die the evidence does not cover.

---

## 7. The publication scope

The published tree is an **allow-list**, not an ignore-list. A file is
published because somebody decided it should be, and a file that nobody
decided about is a finding rather than a silent inclusion.

**Allowed at the root:** `.gitignore`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`,
`CHANGELOG.md`, `LICENSE`, `NOTICE`, `README.md`, `SECURITY.md`,
`THIRD-PARTY-LICENSES.md`.

**Allowed as directories:** `.github/`, `ai_artifacts/`, `docs/`, `flow/`,
`gds/`, `reports/`, `rtl/`, `scripts/`, `spec/`, `tb/`.

**Denied at any depth, even where an allow rule would admit them:** `runs/`,
`harden/netlist/`, `.odb`, `*.mapped.v`, `top_*.json`, caches, private inputs,
credentials, `.env*`, SQLite databases, `.vvp`/`.vcd`, and any file over
100 MiB — GitHub's hard per-file limit.

Deny wins over allow. The scope check prints file **names** only, never a
match value, so its output is safe to paste into a ticket.

---

## 8. The upstream contract

This repository is a **published snapshot**. The implementation is canonical in
the PhotonIP suite and the snapshot is generated from it, and the relationship
is checked by a drift gate: every published file is classified as `canonical`
(byte-identical to a tracked source), `evidence` (a frozen run artefact,
pinned by digest), `metadata` (authored for the publication) or `mirror` (a
declared second view of one artefact).

The consequence for a release: **a change made here is a change to the
snapshot, not to the source.** It will be overwritten by the next export. The
upstream procedure — the export, the drift gate and the manifest — lives with
the implementation, and the release here is the published side of it.

Two rules follow:

- **Do not hand-edit a file that is classified as `canonical` or `evidence`.**
  Change the generator, or change the spec.
- **A new file must be classified.** An unclassified file fails the drift
  gate.

---

## 9. A correction is a release

If a claim in the published documentation is wrong, the correction is a
release, not a quiet edit. The release notes of this project have historically
said the wrong thing plainly and then corrected it plainly, and the changelog
records both.

That is the standard, and it is why the failing density report ships in the
release instead of being deleted from it.
