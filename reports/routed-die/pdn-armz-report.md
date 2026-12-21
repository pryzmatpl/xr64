# XR64 power-grid ARM Z — reach the pad ring, by probing the tool's own keywords

Measured on the place stage, 20261221T135833Z.

## The defect

ARM X moved the grid (VDD 777 -> 370, VSS 644 -> 304, no new short),
and what is left is the PAD RING's own supply shapes: the grid's extent
is the core area (x 260.160..4293.600 um, y 260.820..7208.460 um), the
die is 4554.001 x 7471.001 um, and EVERY measured pad band is outside the
core area — which is what the 8 PDN-0185 refusals say.

## The keywords, as the TOOL answered

  
  connect_to_pads :: PROBE_ERR=PDN-1022
  connect_to_pad_layers :: PROBE_ERR=PDN-1022
  grid_over_boundary :: PROBE_ERR=STA-0562
  CLOSED [-halo 400] :: CLOSED_ERR=STA-0562
  CLOSED [-area {0 0 4554.001 7471.001}] :: CLOSED_ERR=STA-0562

The help text of this build LISTS -halo and -area, and its parser
REFUSES both (STA-0562). The help is not the contract.

## The trials

| candidate | vdd before | vdd after | vss before | vss after | shorts before | shorts after | pdn-check ok | |
|---|---|---|---|---|---|---|---|---|

| connect_to_pads | 370 | 370 | 304 | 304 | 11 | 11 | false | (fresh=yes) |

## The outcome

- kept: connect_to_pads (-connect_to_pads)
- baseline: vdd=370 vss=304 shorts=11
- best: vdd=370 vss=304 shorts=11
- grid restored at least once: no

The grid before this arm is at harden/pdn.tcl.bak-20261221T135833Z-armz-baseline.
